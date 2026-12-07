const {Database} = require('sqlite3');

const schema = `
    PRAGMA foreign_keys = ON;
    CREATE TABLE users (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE, pass TEXT
    );
    CREATE TABLE courses (
        id INTEGER PRIMARY KEY, title TEXT NOT NULL, price REAL NOT NULL, active INTEGER NOT NULL
    );
    CREATE TABLE enrollments (
        id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
        course_id INTEGER NOT NULL REFERENCES courses(id)
    );
    CREATE INDEX enrollments_by_user ON enrollments(user_id);
    CREATE TABLE payments (
        id INTEGER PRIMARY KEY, enrollment_id INTEGER NOT NULL REFERENCES enrollments(id),
        amount REAL NOT NULL, status TEXT NOT NULL
    );
    CREATE TABLE audit_logs (
        id INTEGER PRIMARY KEY, action TEXT NOT NULL, created_at DATETIME NOT NULL
    );
`;

const demoData = `
    INSERT INTO users (name) VALUES ('Aluno de demonstração');
    INSERT INTO courses (title, price, active)
    VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1);
    INSERT INTO enrollments (user_id, course_id) VALUES (1, 1);
    INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID');
`;

async function openDatabase({seed = true} = {}) {
    const connection = await new Promise((resolve, reject) => {
        const opened = new Database(':memory:', error => error ? reject(error) : resolve(opened));
    });
    const client = {
        run(sql, parameters = []) {
            return new Promise((resolve, reject) => {
                connection.run(sql, parameters, function (error) {
                    if (error) reject(error);
                    else resolve({id: this.lastID, changes: this.changes});
                });
            });
        },
        get(sql, parameters = []) {
            return new Promise((resolve, reject) => {
                connection.get(sql, parameters, (error, row) => error ? reject(error) : resolve(row));
            });
        },
        all(sql, parameters = []) {
            return new Promise((resolve, reject) => {
                connection.all(sql, parameters, (error, rows) => error ? reject(error) : resolve(rows));
            });
        },
        exec(sql) {
            return new Promise((resolve, reject) => connection.exec(sql, error => error ? reject(error) : resolve()));
        },
    };
    let pending = Promise.resolve();
    // Each operation owns the in-memory connection until all its statements finish.
    function use(operation) {
        const result = pending.then(() => operation(client));
        pending = result.catch(() => {});
        return result;
    }
    const close = () => use(() => new Promise((resolve, reject) => {
        connection.close(error => error ? reject(error) : resolve());
    }));

    try {
        await client.exec(schema);
        if (seed) await client.exec(demoData);
    } catch (error) {
        await close();
        throw error;
    }

    return {
        use,
        run: (sql, parameters) => use(db => db.run(sql, parameters)),
        all: (sql, parameters) => use(db => db.all(sql, parameters)),
        close,
    };
}

async function transaction(db, operation) {
    await db.exec('BEGIN IMMEDIATE');
    try {
        const result = await operation();
        await db.exec('COMMIT');
        return result;
    } catch (error) {
        await db.exec('ROLLBACK');
        throw error;
    }
}

module.exports = {openDatabase, transaction};
