// node tests/parity.mjs : pron.js must give exactly the results of ipa.py (python ipa.py vectors)
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const tables = JSON.parse(fs.readFileSync(new URL('../pron_tables.json', import.meta.url), 'utf8'));
delete tables._comment;
globalThis.PRON_TABLES = tables;
const PRON = require('../pron.js');
const vec = JSON.parse(fs.readFileSync(new URL('./vectors.json', import.meta.url), 'utf8'));
let bad = 0, n = 0;
for (const v of vec) {
  n++;
  const got = v.p !== undefined ? PRON.phrase(v.p, v.d) : PRON.pron(v.f, v.d, v.k);
  const ok = got.r === v.r && got.i === v.i && got.e === v.e && JSON.stringify(got.n) === JSON.stringify(v.n);
  if (!ok) { bad++; if (bad <= 10) console.log('DIFF', JSON.stringify(v.f ?? v.p), v.d, '\n  py:', v.r, v.i, v.n, '\n  js:', got.r, got.i, got.n); }
}
console.log(`${n} vectors, ${bad} differences`);
process.exit(bad ? 1 : 0);
