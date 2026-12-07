const model = require('./models');
const {transaction} = require('./database');
const {hashPassword, verifyPassword} = require('./credentials');

class RequestError extends Error {
    constructor(status, message) {
        super(message);
        this.status = status;
    }
}

function positiveId(value) {
    if (typeof value !== 'number' && (typeof value !== 'string' || !/^\d+$/.test(value))) return null;
    const id = Number(value);
    return Number.isSafeInteger(id) && id > 0 ? id : null;
}

function hasText(value) {
    return typeof value === 'string' && value.trim().length > 0;
}

function checkout(database, input) {
    if (input === null || typeof input !== 'object' || Array.isArray(input)) {
        throw new RequestError(400, 'Bad Request');
    }
    const {usr, eml, pwd, c_id, card} = input;
    const courseId = positiveId(c_id);
    if (!courseId || ![usr, eml, card].every(hasText) || (pwd !== undefined && !hasText(pwd))) {
        throw new RequestError(400, 'Bad Request');
    }
    return database.use(db => transaction(db, async () => {
        const course = await model.loadActiveCourse(db, courseId);
        if (!course) throw new RequestError(404, 'Curso não encontrado');

        const account = await model.findAccount(db, eml);
        if (account && (!hasText(pwd) || !await verifyPassword(pwd, account.pass))) {
            throw new RequestError(401, 'Não autenticado');
        }
        if (!account && !hasText(pwd)) throw new RequestError(400, 'Bad Request');
        if (!card.startsWith('4')) throw new RequestError(400, 'Pagamento recusado');

        const user = account ?? await model.createAccount(db, usr, eml, await hashPassword(pwd));
        return model.recordEnrollment(db, user.id, course);
    }));
}

function financialReport(database) {
    return database.use(async db => {
        const rows = await model.loadFinancialRows(db);
        const courses = new Map();
        for (const row of rows) {
            if (!courses.has(row.course_id)) {
                courses.set(row.course_id, {course: row.title, revenue: 0, students: []});
            }
            const course = courses.get(row.course_id);
            if (row.enrollment_id === null) continue;
            if (row.payment_status === 'PAID') course.revenue += row.payment_amount;
            course.students.push({student: row.name ?? 'Unknown', paid: row.payment_amount ?? 0});
        }
        return [...courses.values()];
    });
}

async function deleteUser(database, rawId) {
    const id = positiveId(rawId);
    if (!id) throw new RequestError(404, 'Usuário não encontrado');
    const result = await database.use(db => transaction(db, () => model.deleteUser(db, id)));
    if (result === 'missing') throw new RequestError(404, 'Usuário não encontrado');
    if (result === 'linked') throw new RequestError(409, 'Usuário possui matrículas');
}

module.exports = {RequestError, checkout, financialReport, deleteUser};
