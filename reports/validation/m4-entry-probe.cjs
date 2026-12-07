const http = require('node:http');

const listen = http.Server.prototype.listen;
http.Server.prototype.listen = function (port, ...args) {
    if (typeof port !== 'number') return listen.apply(this, [port, ...args]);
    const callback = args.at(-1);
    this.once('listening', () => process.send({port: this.address().port}));
    return listen.call(this, 0, '127.0.0.1', typeof callback === 'function' ? callback : undefined);
};
