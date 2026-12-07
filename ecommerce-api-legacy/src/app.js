const express = require('express');
const {readConfig} = require('./config');
const {openDatabase} = require('./database');
const {createRoutes, errorHandler} = require('./routes');

async function createApplication({config = readConfig(), seed = true} = {}) {
    const db = await openDatabase({seed});
    const app = express();
    app.use(express.json());
    app.use(createRoutes(db, config));
    app.use(errorHandler);
    return {app, db};
}

async function start() {
    const config = readConfig();
    const {app, db} = await createApplication({config});
    const server = app.listen(config.port, () => {
        console.log(`API LMS na porta ${server.address().port}`);
    });
    server.once('error', () => {
        console.error('Falha ao abrir a porta HTTP.');
        process.exitCode = 1;
        db.close().catch(() => console.error('Falha ao fechar o SQLite.'));
    });
}

if (require.main === module) {
    start().catch(() => {
        console.error('Falha ao iniciar a API LMS.');
        process.exitCode = 1;
    });
}

module.exports = {createApplication};
