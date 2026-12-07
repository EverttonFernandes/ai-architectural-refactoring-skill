const {randomBytes, scrypt, timingSafeEqual} = require('node:crypto');
const {promisify} = require('node:util');

const derive = promisify(scrypt);
const options = {N: 32768, r: 8, p: 3, maxmem: 64 * 1024 * 1024};

async function hashPassword(password) {
    const salt = randomBytes(16);
    const hash = await derive(password, salt, 32, options);
    return `scrypt$${salt.toString('hex')}$${hash.toString('hex')}`;
}

async function verifyPassword(password, encoded) {
    if (typeof encoded !== 'string') return false;
    const fields = /^scrypt\$([a-f0-9]{32})\$([a-f0-9]{64})$/.exec(encoded);
    if (!fields) return false;
    const candidate = await derive(password, Buffer.from(fields[1], 'hex'), 32, options);
    return timingSafeEqual(candidate, Buffer.from(fields[2], 'hex'));
}

function matchesToken(actual, configured) {
    if (!configured) return false;
    const received = Buffer.from(actual);
    const expected = Buffer.from(configured);
    return received.length === expected.length && timingSafeEqual(received, expected);
}

module.exports = {hashPassword, verifyPassword, matchesToken};
