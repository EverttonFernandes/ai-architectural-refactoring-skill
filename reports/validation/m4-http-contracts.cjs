const assert = require('node:assert/strict');
const {fork} = require('node:child_process');
const {once} = require('node:events');
const path = require('node:path');

const appRoot = path.resolve(process.argv[2]);
const mode = process.argv[3];
assert.ok(['baseline', 'final'].includes(mode));
const baseline = mode === 'baseline';
const readToken = 'fixture-read-permission';
const deleteToken = 'fixture-delete-permission';
const password = 'synthetic-checkout-password';
const checkout = {usr: 'Conta Sintética', eml: 'checkout@example.invalid', pwd: password, c_id: 2, card: '4000'};
let cases = 0;

function readHeader(token) {
    return token ? {Authorization: `Bearer ${token}`} : {};
}

async function request(port, method, resource, code, body, token) {
    const headers = readHeader(token);
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    const response = await fetch(`http://127.0.0.1:${port}${resource}`, {
        method, headers, body: body === undefined ? undefined : JSON.stringify(body),
        signal: AbortSignal.timeout(4000),
    });
    assert.equal(response.status, code, `${method} ${resource}`);
    const mediaType = response.headers.get('content-type')?.split(';')[0];
    const payload = mediaType === 'application/json' ? await response.json() : await response.text();
    const keys = Array.isArray(payload) ? ['array'] : typeof payload === 'object' ? Object.keys(payload).sort() : ['text'];
    console.log(JSON.stringify({method, resource, status: code, mediaType, keys}));
    cases++;
    return payload;
}

async function bootEntry() {
    const child = fork(path.join(appRoot, 'src/app.js'), {
        cwd: appRoot, execArgv: ['--require', path.join(__dirname, 'm4-entry-probe.cjs')],
        stdio: ['ignore', 'ignore', 'ignore', 'ipc'],
        env: {...process.env, LMS_REPORT_TOKEN: readToken, LMS_DELETE_TOKEN: deleteToken},
    });
    try {
        const [{port}] = await once(child, 'message', {signal: AbortSignal.timeout(5000)});
        const report = await request(port, 'GET', '/api/admin/financial-report', 200, undefined, baseline ? undefined : readToken);
        assert.ok(Array.isArray(report) && report.length === 2);
    } finally {
        child.kill();
        if (child.exitCode === null && child.signalCode === null) await once(child, 'exit');
    }
}

function originalApplication() {
    const AppManager = require(path.join(appRoot, 'src/AppManager.js'));
    const express = require(require.resolve('express', {paths: [appRoot]}));
    const manager = new AppManager();
    const app = express();
    app.use(express.json());
    manager.initDb();
    manager.setupRoutes(app);
    const db = {
        run(sql, params = []) {
            return new Promise((resolve, reject) => manager.db.run(sql, params, error => error ? reject(error) : resolve()));
        },
        all(sql, params = []) {
            return new Promise((resolve, reject) => manager.db.all(sql, params, (error, rows) => error ? reject(error) : resolve(rows)));
        },
        close() {
            return new Promise((resolve, reject) => manager.db.close(error => error ? reject(error) : resolve()));
        },
    };
    return {app, db};
}

async function seed(db) {
    for (const command of [
        'DELETE FROM payments', 'DELETE FROM enrollments', 'DELETE FROM users', 'DELETE FROM courses',
        "INSERT INTO courses (id,title,price,active) VALUES (1,'Curso Com Dados',300,1),(2,'Curso Vazio',80,1),(3,'Curso Inativo',99,0)",
        "INSERT INTO users (id,name,email,pass) VALUES (1,'Pessoa Descoberta','one@example.invalid','synthetic-only'),(2,'Pessoa Sem Vínculo','two@example.invalid','synthetic-only'),(3,'Pessoa Pagamento','three@example.invalid','synthetic-only')",
        "INSERT INTO enrollments (id,user_id,course_id) VALUES (1,1,1),(2,3,1),(3,1,1)",
        "INSERT INTO payments (id,enrollment_id,amount,status) VALUES (1,1,90,'PAID'),(3,1,190,'PAID'),(2,2,33,'DENIED')",
    ]) await db.run(command);
}

async function counts(db) {
    const rows = await db.all(`SELECT (SELECT COUNT(*) FROM users) AS users,
        (SELECT COUNT(*) FROM enrollments) AS enrollments,
        (SELECT COUNT(*) FROM payments) AS payments,
        (SELECT COUNT(*) FROM audit_logs) AS audit_logs`);
    return rows[0];
}

function contents(report) {
    assert.equal(report.length, 3);
    for (const course of report) {
        assert.deepEqual(Object.keys(course).sort(), ['course', 'revenue', 'students']);
        for (const student of course.students) {
            assert.deepEqual(Object.keys(student).sort(), ['paid', 'student']);
            assert.equal(typeof student.paid, 'number');
        }
    }
    assert.deepEqual(report.find(course => course.course === 'Curso Vazio').students, []);
    const course = report.find(course => course.course === 'Curso Com Dados');
    assert.equal(course.revenue, 90);
    assert.deepEqual(course.students.map(student => student.paid).sort((a, b) => a - b), [0, 33, 90]);
}

async function matrix() {
    const {app, db} = baseline ? originalApplication() : await require(path.join(appRoot, 'src/app.js')).createApplication({
        config: {port: 0, reportToken: readToken, deleteToken},
        seed: false,
    });
    const capture = [];
    const log = console.log;
    console.log = (...args) => capture.push(args.join(' '));
    let server;
    try {
        await seed(db);
        server = app.listen(0, '127.0.0.1');
        await once(server, 'listening');
        const {port} = server.address();
        const reportPath = '/api/admin/financial-report';
        console.log = log;
        const logs = [];
        function classify(...args) {
            const text = args.join(' ');
            if (text.startsWith('{') && text.includes('"resource":')) return log(...args);
            logs.push(text);
        }
        console.log = classify;
        if (!baseline) {
            await request(port, 'GET', reportPath, 401);
            await request(port, 'GET', reportPath, 403, undefined, deleteToken);
        }
        let report = await request(port, 'GET', reportPath, 200, undefined, baseline ? undefined : readToken);
        contents(report);
        const ordering = [];
        for (let attempt = 0; attempt < 6; attempt++) {
            const probe = await fetch(`http://127.0.0.1:${port}${reportPath}`, {headers: readHeader(baseline ? undefined : readToken)});
            assert.equal(probe.status, 200);
            report = await probe.json();
            contents(report);
            ordering.push(report.map(course => course.course === 'Curso Com Dados' ? 1 : course.course === 'Curso Vazio' ? 2 : 3).join(','));
        }
        log('Financial report course-order observations (fixture IDs):', JSON.stringify(ordering));

        const before = await counts(db);
        assert.deepEqual(before, {users: 3, enrollments: 3, payments: 3, audit_logs: 0});
        assert.equal(await request(port, 'POST', '/api/checkout', 400, {}), 'Bad Request');
        assert.equal(await request(port, 'POST', '/api/checkout', 404, {...checkout, c_id: 999}), 'Curso não encontrado');
        assert.equal(await request(port, 'POST', '/api/checkout', 404, {...checkout, c_id: 3}), 'Curso não encontrado');
        assert.equal(await request(port, 'POST', '/api/checkout', 400, {...checkout, card: '5000', eml: 'denied@example.invalid'}), 'Pagamento recusado');
        assert.deepEqual(await counts(db), {...before, users: baseline ? before.users + 1 : before.users});
        const success = await request(port, 'POST', '/api/checkout', 200, checkout);
        assert.deepEqual(Object.keys(success).sort(), ['enrollment_id', 'msg']);
        assert.equal(success.msg, 'Sucesso');
        const expected = {users: baseline ? 5 : 4, enrollments: 4, payments: 4, audit_logs: 1};
        assert.deepEqual(await counts(db), expected);
        const saved = await db.all('SELECT amount, status FROM payments WHERE enrollment_id = ?', [success.enrollment_id]);
        assert.deepEqual(saved, [{amount: 80, status: 'PAID'}]);
        if (!baseline) {
            await request(port, 'POST', '/api/checkout', 401, {...checkout, pwd: 'wrong-password'});
            await request(port, 'POST', '/api/checkout', 400, {...checkout, card: 4});
            assert.deepEqual(await counts(db), expected);
        }
        await request(port, 'POST', '/api/checkout', 200, {...checkout, c_id: '2'});
        const beforeDelete = await counts(db);
        assert.deepEqual(beforeDelete, {...expected, enrollments: 5, payments: 5, audit_logs: 2});
        if (!baseline) {
            await request(port, 'DELETE', '/api/users/1', 401);
            await request(port, 'DELETE', '/api/users/1', 403, undefined, readToken);
            await request(port, 'DELETE', '/api/users/1', 409, undefined, deleteToken);
            assert.deepEqual(await counts(db), beforeDelete);
        }
        const result = await request(port, 'DELETE', '/api/users/2', 200, undefined, baseline ? undefined : deleteToken);
        assert.equal(result, baseline ? 'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.' : 'Usuário deletado');
        await request(port, 'DELETE', '/api/users/999', baseline ? 200 : 404, undefined, baseline ? undefined : deleteToken);
        assert.deepEqual(await counts(db), {...beforeDelete, users: beforeDelete.users - 1});
        if (baseline) {
            await request(port, 'DELETE', '/api/users/1', 200);
            assert.deepEqual(await counts(db), {...beforeDelete, users: beforeDelete.users - 2});
            report = await request(port, 'GET', reportPath, 200);
            assert.ok(report.some(course => course.students.some(student => student.student === 'Unknown')));
        }
        const cardWasLogged = logs.some(line => line.includes(checkout.card));
        assert.equal(cardWasLogged, baseline);
        log('Payment-field exposure in captured console output:', cardWasLogged);
    } finally {
        console.log = log;
        if (server) await new Promise(resolve => server.close(resolve));
        await db.close();
    }
}

async function main() {
    await bootEntry();
    await matrix();
    console.log(`${cases} HTTP cases, boot and persisted effects validated (${mode}).`);
}
main().catch(error => {
    console.error(error.name, error.message);
    process.exitCode = 1;
});
