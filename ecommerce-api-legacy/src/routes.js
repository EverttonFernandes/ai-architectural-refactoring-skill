const express = require('express');
const controllers = require('./controllers');
const {matchesToken} = require('./credentials');

function requirePermission(expectedToken, otherToken) {
    return (req, res, next) => {
        const token = /^Bearer ([^\s]+)$/i.exec(req.get('Authorization') ?? '')?.[1];
        if (token && matchesToken(token, expectedToken)) return next();
        if (token && matchesToken(token, otherToken)) {
            return next(new controllers.RequestError(403, 'Acesso negado'));
        }
        res.set('WWW-Authenticate', 'Bearer');
        return next(new controllers.RequestError(401, 'Não autenticado'));
    };
}

function handle(operation) {
    return (req, res, next) => Promise.resolve().then(() => operation(req, res)).catch(next);
}

function createRoutes(database, {reportToken, deleteToken}) {
    const router = express.Router();
    router.post('/api/checkout', handle(async (req, res) => {
        const enrollmentId = await controllers.checkout(database, req.body);
        res.json({msg: 'Sucesso', enrollment_id: enrollmentId});
    }));
    router.get('/api/admin/financial-report', requirePermission(reportToken, deleteToken), handle(async (_req, res) => {
        res.json(await controllers.financialReport(database));
    }));
    router.delete('/api/users/:id', requirePermission(deleteToken, reportToken), handle(async (req, res) => {
        await controllers.deleteUser(database, req.params.id);
        res.send('Usuário deletado');
    }));
    return router;
}

function errorHandler(error, _req, res, next) {
    if (res.headersSent) return next(new Error('Falha interna na API.'));
    if (error instanceof controllers.RequestError) return res.status(error.status).send(error.message);
    if (error.type === 'entity.parse.failed' || error instanceof URIError) return res.status(400).send('Bad Request');
    if (error.type === 'entity.too.large') return res.status(413).send('Payload Too Large');
    if (error.status === 415) return res.status(415).send('Unsupported Media Type');
    console.error('Falha interna na API.');
    return res.status(500).send('Erro DB');
}

module.exports = {createRoutes, errorHandler};
