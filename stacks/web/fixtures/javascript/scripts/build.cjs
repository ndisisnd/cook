// A Node tool in the older module form: require, module and __dirname are correct here.
const path = require('node:path');

module.exports = { out: path.join(__dirname, 'dist'), quiet: process.env.CI && true };
