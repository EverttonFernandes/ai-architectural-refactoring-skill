const assert = require('node:assert/strict');
const {once} = require('node:events');
const {test} = require('node:test');

const {createApplication} = require('../src/app');
const {readConfig} = require('../src/config');
const {verifyPassword} = require('../src/credentials');
const {loadFinancialRows} = require('../src/models');

const reportRoute = '/api/admin/financial-report';
const reportToken = 'synthetic-report-token';
const deleteToken = 'synthetic-delete-token';
const checkout = {
    usr: 'Pedido Sintético', eml: 'user@example.invalid', pwd: 'fixture-password', c_id: 1, card: '4111',
};

async function setup(t, config = {reportToken, deleteToken}) {
    const {app, db} = await createApplication({config, seed: false});
    t.after(() => db.close());
    await db.run("INSERT INTO courses (id,title,price,active) VALUES (1,'Curso de teste',100,1),(2,'Curso vazio',200,1)");
    const server = app.listen(0, '127.0.0.1');
    await once(server, 'listening');
    t.after(() => new Promise(resolve => server.close(resolve)));
    const root = `http://127.0.0.1:${server.address().port}`;

    async function send(method, path, body, token) {
        const headers = {};
        if (body !== undefined) headers['Content-Type'] = 'application/json';
        if (token) headers.Authorization = `Bearer ${token}`;
        return fetch(root + path, {method, headers, body: JSON.stringify(body), signal: AbortSignal.timeout(4000)});
    }
    const buy = (input = checkout) => send('POST', '/api/checkout', input);
    return {db, send, buy};
}

async function state(db) {
    const [totals] = await db.all(`SELECT
        (SELECT COUNT(*) FROM users) AS users,
        (SELECT COUNT(*) FROM enrollments) AS enrollments,
        (SELECT COUNT(*) FROM payments) AS payments,
        (SELECT COUNT(*) FROM audit_logs) AS audits`);
    return totals;
}

test('config keeps default port and rejects equal permission credentials', () => {
    assert.deepEqual(readConfig({}), {port: 3000, reportToken: undefined, deleteToken: undefined});
    assert.throws(() => readConfig({PORT: 'book'}), /PORT inválida/);
    assert.throws(() => readConfig({LMS_REPORT_TOKEN: 'synthetic', LMS_DELETE_TOKEN: 'synthetic'}), /distintas/);
});

test('admin permissions are independent and fail closed when unset', async t => {
    const {send, db} = await setup(t);
    const before = await state(db);
    for (const [method, path, permitted, forbidden, permittedStatus] of [
        ['GET', reportRoute, reportToken, deleteToken, 200],
        ['DELETE', '/api/users/9999', deleteToken, reportToken, 404],
    ]) {
        const anonymous = await send(method, path);
        assert.equal(anonymous.status, 401);
        assert.equal(anonymous.headers.get('www-authenticate'), 'Bearer');
        assert.equal((await send(method, path, undefined, 'fixture-unknown')).status, 401);
        assert.equal((await send(method, path, undefined, forbidden)).status, 403);
        assert.equal((await send(method, path, undefined, permitted)).status, permittedStatus);
    }
    assert.deepEqual(await state(db), before);

    const noTokens = await setup(t, {});
    assert.equal((await noTokens.send('GET', reportRoute, undefined, reportToken)).status, 401);
    assert.equal((await noTokens.send('DELETE', '/api/users/1', undefined, deleteToken)).status, 401);
});

test('checkout verifies existing credentials and stores individually salted scrypt hashes', async t => {
    const {buy, db, send} = await setup(t);
    const other = {...checkout, usr: "Pessoa D'Ávila", eml: 'other@example.invalid'};
    assert.equal((await buy()).status, 200);
    assert.equal((await buy(other)).status, 200);
    const rows = await db.all('SELECT id, pass FROM users ORDER BY id');
    assert.equal(rows.length, 2);
    assert.equal(rows[0].pass.startsWith('scrypt$') && rows[1].pass.startsWith('scrypt$'), true);
    assert.equal(rows[0].pass === rows[1].pass, false);
    assert.equal(await verifyPassword(checkout.pwd, rows[0].pass), true);
    const before = await state(db);
    assert.equal((await buy({...checkout, pwd: 'outra-senha'})).status, 401);
    assert.equal((await buy({...checkout, pwd: undefined})).status, 401);
    assert.deepEqual(await state(db), before);
    assert.equal((await buy()).status, 200);
    const report = await send('GET', reportRoute, undefined, reportToken);
    const payload = await report.text();
    assert.equal(rows.some(user => payload.includes(user.pass)), false);
    assert.equal(payload.includes(checkout.pwd), false);
});

test('invalid types and refused payment preserve database and omit the card from logs', async t => {
    const {buy, db} = await setup(t);
    const records = t.mock.method(console, 'log');
    const before = await state(db);
    for (const input of [[], {...checkout, c_id: true}, {...checkout, c_id: -1},
        {...checkout, pwd: undefined}, {...checkout, card: 41}, {...checkout, eml: {}}]) {
        const result = await buy(input);
        assert.equal(result.status, 400);
        assert.equal(await result.text(), 'Bad Request');
    }
    const refused = await buy({...checkout, card: '5111'});
    assert.equal(refused.status, 400);
    assert.equal(await refused.text(), 'Pagamento recusado');
    assert.deepEqual(await state(db), before);
    assert.equal(records.mock.calls.length, 0);
});

for (const table of ['users', 'enrollments', 'payments', 'audit_logs']) {
    test(`rolls back checkout when inserting into ${table} fails`, async t => {
        const {buy, db} = await setup(t);
        const logger = t.mock.method(console, 'error', () => {});
        await db.run(`CREATE TRIGGER inject_failure BEFORE INSERT ON ${table}
                      BEGIN SELECT RAISE(ABORT, 'synthetic-storage-failure'); END`);
        const before = await state(db);
        const response = await buy();
        assert.equal(response.status, 500);
        assert.equal(await response.text(), 'Erro DB');
        assert.deepEqual(await state(db), before);
        assert.deepEqual(logger.mock.calls.map(call => call.arguments), [['Falha interna na API.']]);
        await db.run('DROP TRIGGER inject_failure');
        assert.equal((await buy()).status, 200);
        assert.deepEqual(await state(db), {users: 1, enrollments: 1, payments: 1, audits: 1});
    });
}

test('concurrent checkouts and authorized deletion leave no orphan or duplicate account', async t => {
    const {buy, db, send} = await setup(t);
    const [first, second] = await Promise.all([buy(), buy()]);
    assert.deepEqual([first.status, second.status], [200, 200]);
    assert.deepEqual(await state(db), {users: 1, enrollments: 2, payments: 2, audits: 2});
    const [user] = await db.all('SELECT id FROM users');
    const [deletion, purchase] = await Promise.all([
        send('DELETE', `/api/users/${user.id}`, undefined, deleteToken),
        buy(),
    ]);
    assert.equal(deletion.status, 409);
    assert.equal(purchase.status, 200);
    assert.deepEqual(await db.all('PRAGMA foreign_key_check'), []);
    assert.deepEqual(await state(db), {users: 1, enrollments: 3, payments: 3, audits: 3});
});

test('financial query is batched and paid retains amount even for a non-PAID status', async t => {
    const {db, send} = await setup(t);
    await db.run("INSERT INTO users (id,name,email) VALUES (1,'Aluno Teste','student@example.invalid')");
    await db.run('INSERT INTO enrollments (id,user_id,course_id) VALUES (1,1,1),(2,1,1),(3,1,1)');
    await db.run("INSERT INTO payments (id,enrollment_id,amount,status) VALUES (1,1,20,'DENIED'),(3,1,999,'PAID'),(2,2,25,'PAID')");
    await db.use(async sql => {
        const calls = [];
        const rows = await loadFinancialRows({
            all(statement) {
                calls.push(statement);
                return sql.all(statement);
            },
        });
        assert.equal(rows.length, 4);
        assert.equal(calls.length, 1);
    });
    const response = await send('GET', reportRoute, undefined, reportToken);
    assert.equal(response.status, 200);
    const report = await response.json();
    const course = report.find(row => row.course === 'Curso de teste');
    assert.equal(course.revenue, 25);
    assert.deepEqual(course.students.map(row => row.paid).sort((a, b) => a - b), [0, 20, 25]);
    assert.deepEqual(report.find(row => row.course === 'Curso vazio'), {course: 'Curso vazio', revenue: 0, students: []});
});

test('financial and checkout reads distinguish storage failure from absent data', async t => {
    const {db, send, buy} = await setup(t);
    t.mock.method(console, 'error', () => {});
    await db.run('ALTER TABLE courses RENAME TO hidden_courses');
    const [checkoutFailure, reportFailure] = await Promise.all([buy(), send('GET', reportRoute, undefined, reportToken)]);
    assert.equal(checkoutFailure.status, 500);
    assert.equal(reportFailure.status, 500);
    assert.equal(await checkoutFailure.text(), 'Erro DB');
    assert.equal(await reportFailure.text(), 'Erro DB');
});
