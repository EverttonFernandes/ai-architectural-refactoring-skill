function loadActiveCourse(db, id) {
    return db.get('SELECT id, price FROM courses WHERE id = ? AND active = 1', [id]);
}

function findAccount(db, email) {
    return db.get('SELECT id, pass FROM users WHERE email = ?', [email]);
}

function createAccount(db, name, email, hash) {
    return db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, hash]);
}

async function recordEnrollment(db, accountId, course) {
    const {id: enrollmentId} = await db.run(
        'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [accountId, course.id],
    );
    await db.run(
        "INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, 'PAID')",
        [enrollmentId, course.price],
    );
    await db.run(
        "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))",
        [`Checkout curso ${course.id} por ${accountId}`],
    );
    return enrollmentId;
}

function loadFinancialRows(db) {
    return db.all(`
        WITH first_payment AS (
            SELECT enrollment_id, MIN(id) AS payment_id FROM payments GROUP BY enrollment_id
        )
        SELECT c.id AS course_id, c.title, e.id AS enrollment_id, u.name,
               p.amount AS payment_amount, p.status AS payment_status
        FROM courses AS c
        LEFT JOIN enrollments AS e ON e.course_id = c.id
        LEFT JOIN users AS u ON u.id = e.user_id
        LEFT JOIN first_payment AS f ON f.enrollment_id = e.id
        LEFT JOIN payments AS p ON p.id = f.payment_id
    `);
}

async function deleteUser(db, id) {
    if (await db.get('SELECT 1 FROM enrollments WHERE user_id = ? LIMIT 1', [id])) {
        return 'linked';
    }
    const {changes} = await db.run('DELETE FROM users WHERE id = ?', [id]);
    return changes ? 'removed' : 'missing';
}

module.exports = {loadActiveCourse, findAccount, createAccount, recordEnrollment, loadFinancialRows, deleteUser};
