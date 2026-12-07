function readConfig(env = process.env) {
    const port = Number(env.PORT ?? '3000');
    if (!Number.isInteger(port) || port < 0 || port > 65535) {
        throw new Error('PORT inválida.');
    }
    const {LMS_REPORT_TOKEN: reportToken, LMS_DELETE_TOKEN: deleteToken} = env;
    if (reportToken && reportToken === deleteToken) {
        throw new Error('As permissões de leitura e exclusão exigem credenciais distintas.');
    }
    return {port, reportToken, deleteToken};
}

module.exports = {readConfig};
