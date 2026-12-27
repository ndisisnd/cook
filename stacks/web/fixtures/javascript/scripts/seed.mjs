// A Node tool: process is correct here, and not in src/.
import { basename } from 'node:path';

console.log(basename(process.argv[1]));
