// Tests for stage0_probe.js, stage1_screen.js and stage2_callsites.js, on MADE-UP data only.
// The made-up libraries and fixture files are embedded below and written to a temporary folder at run time,
// so this whole study folder has no sub-folders and can be uploaded as plain files.
'use strict';
const FAKELIBS = {
 "@formatjs/fast-memoize/index.js": "module.exports={memoize:function(f){const c=new Map();return function(...a){const k=JSON.stringify(a);if(c.has(k))return c.get(k);const r=f(...a);c.set(k,r);return r}}}\n",
 "@formatjs/fast-memoize/package.json": "{\"name\":\"@formatjs/fast-memoize\",\"version\":\"9.9.9\",\"main\":\"index.js\"}\n",
 "fast-memoize/index.js": "module.exports=function(f){const c=new Map();return function(...a){const k=JSON.stringify(a);if(c.has(k))return c.get(k);const r=f(...a);c.set(k,r);return r}}\n",
 "fast-memoize/package.json": "{\"name\":\"fast-memoize\",\"version\":\"9.9.9\",\"main\":\"index.js\"}\n",
 "lodash.memoize/index.js": "module.exports=function(f){const c=new Map();return function(...a){if(c.has(a[0]))return c.get(a[0]);const r=f(...a);c.set(a[0],r);return r}}\n",
 "lodash.memoize/package.json": "{\"name\":\"lodash.memoize\",\"version\":\"9.9.9\",\"main\":\"index.js\"}\n",
 "mem/index.js": "export default function mem(f){const c=new Map();return (...a)=>{if(c.has(a[0]))return c.get(a[0]);const r=f(...a);c.set(a[0],r);return r}}\n",
 "mem/package.json": "{\"name\":\"mem\",\"version\":\"9.9.9\",\"type\":\"module\",\"exports\":\"./index.js\"}\n",
 "memoize-one/index.js": "module.exports={default:function(f){const c=new Map();return function(...a){const k=JSON.stringify(a);if(c.has(k))return c.get(k);const r=f(...a);c.set(k,r);return r}}}\n",
 "memoize-one/package.json": "{\"name\":\"memoize-one\",\"version\":\"9.9.9\",\"main\":\"index.js\"}\n",
 "memoizee/index.js": "module.exports=function(f){const c=new Map();return function(...a){const k=JSON.stringify(a);if(c.has(k))return c.get(k);const r=f(...a);c.set(k,r);return r}}\n",
 "memoizee/package.json": "{\"name\":\"memoizee\",\"version\":\"9.9.9\",\"main\":\"index.js\"}\n",
 "memoizerific/index.js": "module.exports=function(limit){return function(f){const c=new Map();return function(...a){const k=JSON.stringify(a);if(c.has(k))return c.get(k);const r=f(...a);c.set(k,r);return r}}}\n",
 "memoizerific/package.json": "{\"name\":\"memoizerific\",\"version\":\"9.9.9\",\"main\":\"index.js\"}\n",
 "micro-memoize/index.js": "module.exports=function(f){return function(a,b){return {a:'weird',b:0,call:0}}}\n",
 "micro-memoize/package.json": "{\"name\":\"micro-memoize\",\"version\":\"9.9.9\",\"main\":\"index.js\"}\n",
 "moize/index.js": "throw new Error('boom')\n",
 "moize/package.json": "{\"name\":\"moize\",\"version\":\"9.9.9\",\"main\":\"index.js\"}\n",
 "nano-memoize/index.js": "module.exports=function(f){const c=new Map();return function(...a){const k=JSON.stringify(a);if(c.has(k))return c.get(k);const r=f(...a);c.set(k,r);return r}}\n",
 "nano-memoize/package.json": "{\"name\":\"nano-memoize\",\"version\":\"9.9.9\",\"main\":\"index.js\"}\n",
 "p-memoize/index.js": "export default function pMemoize(f){const c=new Map();return async (...a)=>{if(c.has(a[0]))return c.get(a[0]);const r=await f(...a);c.set(a[0],r);return r}}\n",
 "p-memoize/package.json": "{\"name\":\"p-memoize\",\"version\":\"9.9.9\",\"type\":\"module\",\"exports\":\"./index.js\"}\n"
};
const FIXTURES = {
 "pkgA/dist/x.min.js": "const memoize = require('lodash.memoize'); module.exports = memoize((a, b) => a + b);\n",
 "pkgA/index.js": "const memoize = require('lodash.memoize');\nconst memoizee = require('memoizee');\nconst mem = require('mem');\nconst memoizerific = require('memoizerific');\nconst micro = require('micro-memoize');\nimport imported from './elsewhere';\n\nmodule.exports.s1 = memoize((a, b) => a + b);                 // 1 default_multiparam (b used)\nfunction one(a) { return a; }\nmodule.exports.s2 = memoize(one);                              // 2 single_param\nmodule.exports.s3 = memoizee((x, y) => x * y);                 // 3 all_args_default\nmodule.exports.s4 = memoize((a, b) => a + b, (a, b) => a);     // 4 custom_key (positional resolver)\nmodule.exports.s5 = memoizee((a, b) => a, { normalizer: (args) => args[0] }); // 5 custom_key\nmodule.exports.s6 = memoize(imported);                         // 6 unresolved\nmodule.exports.s7 = memoize(function () { return arguments[1]; }); // 7 default_multiparam (arguments)\nmodule.exports.s8 = memoize((a, ...rest) => rest.length);      // 8 default_multiparam (rest)\nmodule.exports.s9 = memoize((a, b) => a);                      // 9 default_multiparam (b NOT used)\nmodule.exports.s10 = mem((a, b) => b, { maxAge: 1000 });       // 10 default_multiparam (maxAge is not a key option)\nmodule.exports.s11 = memoizerific(50)((a, b) => a + b);        // 11 all_args_default (curried)\nmodule.exports.s12 = micro((a, b) => a + b);                   // 12 default_not_examined\n",
 "pkgA/lib.test.js": "const memoize = require('lodash.memoize'); module.exports = memoize((a, b) => a + b);\n",
 "pkgA/src/b.ts": "import memoize from 'lodash.memoize';\nimport * as m from 'mem';\nexport const f = memoize((a: number, b: string): string => b + a);   // 13 default_multiparam\nexport const g = m.default((a, b) => b);                              // 14 default_multiparam\n",
 "pkgA/src/local.js": "function memoize(fn) { return fn; }          // local helper, no library bound: must not be a site\nexport const h = memoize((a, b) => a + b);\n",
 "pkgA/test/x.js": "const memoize = require('lodash.memoize'); module.exports = memoize((a, b) => a + b);\n",
 "pkgA/types.d.ts": "const memoize = require('lodash.memoize'); module.exports = memoize((a, b) => a + b);\n",
 "pkgB/index.js": "const x = require('left-pad'); module.exports = x;\n"
};
function materialize(files, root) {
  const fs = require('fs'), path = require('path');
  for (const [rel, text] of Object.entries(files)) {
    const p = path.join(root, rel); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, text);
  }
}
const fs = require('fs'), path = require('path'), http = require('http'), os = require('os');
const { execFileSync, spawn } = require('child_process');
const T = path.resolve(__dirname), TOOLS = T;
let fails = 0, passes = 0;
function ok(cond, msg) { if (cond) { passes++; console.log('PASS', msg); } else { fails++; console.log('FAIL', msg); } }
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'kvjs-test-'));
const jl = (f) => fs.readFileSync(f, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));

// ---- Stage 0 on made-up libraries ----
const fakeRoot = path.join(tmp, 'fakeroot'); fs.mkdirSync(fakeRoot);
materialize(FAKELIBS, path.join(fakeRoot, 'node_modules'));
execFileSync('node', [path.join(TOOLS, 'stage0_probe.js'), '--root', fakeRoot, '--no-install', '--out', path.join(tmp, 's0.jsonl')], { stdio: 'pipe' });
const s0 = Object.fromEntries(jl(path.join(tmp, 's0.jsonl')).map((r) => [r.lib, r.class]));
const want0 = { 'lodash.memoize': 'first_arg_only', 'mem': 'first_arg_only', 'p-memoize': 'first_arg_only', 'memoizee': 'all_args',
  'fast-memoize': 'all_args', '@formatjs/fast-memoize': 'all_args', 'nano-memoize': 'all_args', 'moize': 'probe_error',
  'micro-memoize': 'other', 'memoizerific': 'all_args', 'memoize-one': 'all_args' };
for (const [k, v] of Object.entries(want0)) ok(s0[k] === v, `stage0 ${k} -> ${v} (got ${s0[k]})`);

// ---- Stage 1 against a local fake registry ----
const manifests = {
  'alpha': { version: '1.0.0', dependencies: { 'lodash.memoize': '^4' } },
  'beta': { version: '2.0.0', dependencies: { 'left-pad': '1' } },
  '@sc/gamma': { version: '3.1.0', peerDependencies: { 'memoizee': '*' } },
  'delta': { version: '0.1.0', devDependencies: { 'mem': '*' } },          // dev dependency only: must NOT match
  'eps': { version: '5.0.0', optionalDependencies: { 'moize': '1' } },
  'zeta': { version: '1.2.3', dependencies: { 'mem': '1', 'memoizee': '1' } },
};
let hits = 0, flaky = 0;
const server = http.createServer((req, res) => {
  const name = decodeURIComponent(req.url.replace(/^\//, '').replace(/\/latest$/, ''));
  if (name === 'flaky') { flaky++; if (flaky < 3) { res.statusCode = 500; return res.end('x'); } res.setHeader('content-type', 'application/json'); return res.end(JSON.stringify({ version: '1.0.0' })); }
  if (name === 'down') { res.statusCode = 503; return res.end('x'); }
  hits++;
  if (!manifests[name]) { res.statusCode = 404; return res.end('{}'); }
  res.setHeader('content-type', 'application/json'); res.end(JSON.stringify({ name, ...manifests[name] }));
});
server.listen(0, '127.0.0.1', () => {
  const port = server.address().port;
  const names = ['alpha', 'beta', '@sc/gamma', 'delta', 'eps', 'zeta', 'missing', 'flaky', 'down', 'tail1', 'tail2'];
  fs.writeFileSync(path.join(tmp, 'top.js'), "export const top = [\n" + names.map((n) => `  '${n}',`).join('\n') + "\n]\n");
  const child = spawn('node', [path.join(TOOLS, 'stage1_screen.js'), '--top', path.join(tmp, 'top.js'), '--n', '9', '--out', path.join(tmp, 's1')],
    { env: { ...process.env, REGISTRY_BASE: `http://127.0.0.1:${port}` } });
  child.on('close', () => {
    server.close();
    const log = jl(path.join(tmp, 's1', 'stage1_log.jsonl'));
    const by = Object.fromEntries(log.map((r) => [r.name, r]));
    ok(log.length === 9, `stage1 respects --n 9 (got ${log.length})`);
    ok(by.alpha.candidate === true, 'stage1 alpha is a candidate (dependencies)');
    ok(by.beta.candidate === false, 'stage1 beta is not');
    ok(by['@sc/gamma'].candidate === true, 'stage1 scoped name + peerDependencies');
    ok(by.delta.candidate === false, 'stage1 devDependencies do not count');
    ok(by.eps.candidate === true, 'stage1 optionalDependencies count');
    ok(by.zeta.candidate === true && Object.keys(by.zeta.matches).length === 2, 'stage1 two matches recorded');
    ok(by.missing.status === 'not_found', 'stage1 404 -> not_found');
    ok(by.flaky.status === 'ok', 'stage1 retries twice then succeeds');
    ok(by.down.status === 'failed', 'stage1 persistent 5xx -> failed');
    ok(!by.tail1, 'stage1 does not look past --n');
    const sum = JSON.parse(fs.readFileSync(path.join(tmp, 's1', 'stage1_summary.json')));
    ok(sum.candidates === 4, `stage1 summary candidates = 4 (got ${sum.candidates})`);

    // ---- Stage 2 on fixtures ----
    // the node_modules fixture is created at run time (uploads may drop folders with that name)
    const fx = path.join(tmp, 'fixtures'); materialize(FIXTURES, fx);
    fs.mkdirSync(path.join(fx, 'pkgA', 'node_modules', 'z'), { recursive: true });
    fs.writeFileSync(path.join(fx, 'pkgA', 'node_modules', 'z', 'y.js'), "const memoize = require('lodash.memoize'); module.exports = memoize((a, b) => a + b);\n");
    execFileSync('node', [path.join(TOOLS, 'stage2_callsites.js'), '--dir', path.join(fx, 'pkgA'), '--name', 'pkgA', '--probe', path.join(tmp, 's0.jsonl'), '--out', path.join(tmp, 's2a')], { stdio: 'pipe' });
    execFileSync('node', [path.join(TOOLS, 'stage2_callsites.js'), '--dir', path.join(fx, 'pkgB'), '--name', 'pkgB', '--probe', path.join(tmp, 's0.jsonl'), '--out', path.join(tmp, 's2b')], { stdio: 'pipe' });
    const sites = jl(path.join(tmp, 's2a', 'stage2_sites.jsonl'));
    const at = (file, line) => sites.find((s) => s.file === file && s.line === line);
    const cls = (n) => { const l = FIXTURES['pkgA/index.js'].split('\n').findIndex((x) => x.includes(`module.exports.s${n} =`)) + 1; const s = at('index.js', l); return s && s.class; };
    const exp = { 1: 'default_multiparam', 2: 'single_param', 3: 'all_args_default', 4: 'custom_key', 5: 'custom_key', 6: 'unresolved',
      7: 'default_multiparam', 8: 'default_multiparam', 9: 'default_multiparam', 10: 'default_multiparam', 11: 'all_args_default', 12: 'default_not_examined' };
    for (const [n, c] of Object.entries(exp)) ok(cls(n) === c, `stage2 site s${n} -> ${c} (got ${cls(n)})`);
    const files = new Set(sites.map((s) => s.file));
    ok(files.has('src/b.ts'), 'stage2 reads TypeScript');
    ok(sites.filter((s) => s.file === 'src/b.ts').every((s) => s.class === 'default_multiparam') && sites.filter((s) => s.file === 'src/b.ts').length === 2, 'stage2 TS sites (named default import and namespace .default)');
    ok(![...files].some((f) => /test|\.min\.|\.d\.ts|node_modules/.test(f)), `stage2 excludes test, min, d.ts, node_modules (files: ${[...files].join(', ')})`);
    ok(!files.has('src/local.js'), 'stage2 ignores a local function that merely shares the name');
    const s9 = at('index.js', 22) || sites.find((s) => s.class === 'default_multiparam' && JSON.stringify(s.params) === '["a","b"]' && s.used_params.b === false);
    ok(!!s9 && s9.used_params.a === true && s9.used_params.b === false, 'stage2 records which parameters are read in the body');
    const pb = jl(path.join(tmp, 's2b', 'stage2_packages.jsonl'))[0];
    ok(pb.result === 'no_pattern', 'stage2 pkgB -> no_pattern');
    ok(sites.length === 14, `stage2 total sites = 14 (got ${sites.length})`);
    fs.rmSync(tmp, { recursive: true, force: true });
    console.log(`\n${passes} passed, ${fails} failed`);
    process.exit(fails ? 1 : 0);
  });
});
