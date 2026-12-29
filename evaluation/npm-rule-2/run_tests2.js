'use strict';
// Acceptance tests for R2 and the pipeline pieces, on made-up code and made-up data only. usage: node run_tests2.js
const assert = require('assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { analyzeFiles } = require('./r2.js');
const R1 = require('../npm-static-rule/r1.js');

let pass = 0, fail = 0;
function t(name, fn) {
  try { fn(); pass++; } catch (e) { fail++; console.log('FAIL', name, '\n  ', String(e.message).split('\n')[0]); }
}
const A = (files) => analyzeFiles(files);
const one = (code, f) => A({ [f || 'x.js']: code });
const n = (code) => { const r = one(code); assert.strictEqual(r.status.get('x.js'), 'ok', 'parse'); return r.flags.length; };

// ---- R2 contains R1's behaviour on single functions (local rule) ----
t('local flag', () => {
  const r = one('function h(req){ const k=req.url; const hit=cache.get(k); const a=req.headers.accept; return a }');
  assert.deepStrictEqual(r.flags.map((f) => [f.fn, f.kind, f.missing]), [['h', 'local', ['req.headers.accept']]]);
});
t('local covered by assignment', () => assert.strictEqual(n('function h(req){ const k=req.url+req.headers.accept; cache.get(k); return req.headers.accept }'), 0));
t('no lookup no flag', () => assert.strictEqual(n('function h(req){ return req.headers.accept }'), 0));
t('map is not a cache', () => assert.strictEqual(n('function h(req){ map.get(req.url); return req.headers.accept }'), 0));
t('index lookup', () => assert.strictEqual(n('function h(req){ const v=cache[req.url]; return req.user.id }'), 1));
t('template key covered', () => assert.strictEqual(n('function h(req){ cache.get(`${req.url}:${req.headers.host}`); return req.headers.host }'), 0));
t('whole headers object covers header', () => assert.strictEqual(n('function h(req){ cache.get(JSON.stringify(req.headers)); return req.headers.accept }'), 0));
t('nested function body belongs to the nested function', () => assert.strictEqual(n('function o(req){ cache.get(req.url); const f=()=>req.headers.accept; return f }'), 0));
t('syntax error gives status and no flags', () => { const r = one('function ('); assert.strictEqual(r.status.get('x.js'), 'syntax'); assert.strictEqual(r.flags.length, 0); });

// ---- feature 3: header names kept apart ----
t('different literal headers are different reads', () => assert.strictEqual(n("function h(req){ cache.get(req.headers.get('a')); return req.headers.get('b') }"), 1));
t('same literal header is covered', () => assert.strictEqual(n("function h(req){ cache.get(req.headers.get('a')); return req.headers.get('A') }"), 0));
t('dynamic header name covers literal ones', () => assert.strictEqual(n("function h(req,name){ cache.get(req.headers.get(name)); return req.headers.get('b') }"), 0));
t('header() style getter', () => assert.strictEqual(n("function h(c){ cache.get(c.req.header('x')); return c.req.header('y') }"), 1));
t('missing names the literal', () => {
  const r = one("function h(req){ cache.get(req.url); return req.headers.get('Authorization') }");
  assert.deepStrictEqual(r.flags[0].missing, ['req.headers.get:authorization']);
});
t('non-request getter unaffected', () => assert.strictEqual(n("function h(req){ cache.get(req.url); return config.get('x') }"), 0));

// ---- feature 1: key built by a helper ----
t('helper in same file covers read', () => assert.strictEqual(n('function mk(r){ return r.url + r.headers.accept }\nfunction h(req){ cache.get(mk(req)); return req.headers.accept }'), 0));
t('helper that omits the read still flags', () => assert.strictEqual(n('function mk(r){ return r.url }\nfunction h(req){ cache.get(mk(req)); return req.headers.accept }'), 1));
t('helper called with chain argument renames params', () => assert.strictEqual(n('function mk(h){ return h.accept }\nfunction f(req){ cache.get(mk(req.headers)); return req.headers.accept }'), 0));
t('helper result stored in a variable first', () => assert.strictEqual(n('function mk(r){ return r.headers.host }\nfunction h(req){ const k=mk(req); cache.get(k); return req.headers.host }'), 0));
t('two-level helper', () => assert.strictEqual(n('function inner(r){ return r.headers.host }\nfunction mk(r){ return inner(r)+"x" }\nfunction h(req){ cache.get(mk(req)); return req.headers.host }'), 0));
t('three-level helper is resolved', () => assert.strictEqual(n('function c(r){ return r.url }\nfunction b(r){ return c(r) }\nfunction a(r){ return b(r) }\nfunction h(req){ cache.get(a(req)); return req.headers.host }'), 1));
t('four-level helper is beyond reach and passes as covered (as in R1)', () => assert.strictEqual(n('function d(r){ return r.url }\nfunction c(r){ return d(r) }\nfunction b(r){ return c(r) }\nfunction a(r){ return b(r) }\nfunction h(req){ cache.get(a(req)); return req.headers.host }'), 0));
t('method helper through this', () => assert.strictEqual(n('class K { mk(r){ return r.headers.host } h(req){ cache.get(this.mk(req)); return req.headers.host } }'), 0));
t('helper in another file via require', () => {
  const r = A({ 'a.js': 'const {mk}=require("./b"); function h(req){ cache.get(mk(req)); return req.headers.accept }', 'b.js': 'function mk(r){ return r.url + r.headers.accept }\nmodule.exports={mk}' });
  assert.strictEqual(r.flags.length, 0);
});
t('helper in another file via import', () => {
  const r = A({ 'a.ts': 'import { mk } from "./b"; export function h(req){ cache.get(mk(req)); return req.headers.accept }', 'b.ts': 'export function mk(r){ return r.url + r.headers.accept }' });
  assert.strictEqual(r.flags.length, 0);
});
t('import with .js extension resolves to .ts', () => {
  const r = A({ 'a.ts': 'import { mk } from "./b.js"; export function h(req){ cache.get(mk(req)); return req.headers.accept }', 'b.ts': 'export function mk(r){ return r.url + r.headers.accept }' });
  assert.strictEqual(r.flags.length, 0);
});
t('helper file that omits the read still flags', () => {
  const r = A({ 'a.js': 'const {mk}=require("./b"); function h(req){ cache.get(mk(req)); return req.headers.accept }', 'b.js': 'function mk(r){ return r.url }\nmodule.exports={mk}' });
  assert.strictEqual(r.flags.length, 1);
});
t('unresolvable helper: its arguments count as covered, as in R1', () => {
  const r = A({ 'a.js': 'const {mk}=require("some-package"); function h(req){ cache.get(mk(req)); return req.headers.accept }' });
  assert.strictEqual(r.flags.length, 0);
  assert.strictEqual(R1.analyze('function h(req){ cache.get(mk(req)); return req.headers.accept }', 'x.js').flags.length, 0);
});
t('unresolvable helper with unrelated argument still flags', () => {
  const r = A({ 'a.js': 'const {mk}=require("some-package"); function h(req){ cache.get(mk(req.url)); return req.headers.accept }' });
  assert.strictEqual(r.flags.length, 1);
});
t('recursive helpers terminate', () => assert.strictEqual(n('function a(r){ return b(r) }\nfunction b(r){ return a(r) }\nfunction h(req){ cache.get(a(req)); return req.headers.host }'), 0));

// ---- feature 2: lookup in a helper, reads in the caller ----
t('caller reads a header not in the key', () => {
  const r = A({ 'a.js': 'function getCached(key){ return cache.get(key) }\nfunction handler(req){ const k=req.url; const v=getCached(k); return [v, req.headers.authorization] }' });
  assert.strictEqual(r.flags.length, 1);
  assert.strictEqual(r.flags[0].kind, 'caller');
  assert.strictEqual(r.flags[0].fn, 'getCached');
  assert.ok(r.flags[0].via.startsWith('handler@'));
  assert.deepStrictEqual(r.flags[0].missing, ['req.headers.authorization']);
});
t('caller key includes the header', () => {
  const r = A({ 'a.js': 'function getCached(key){ return cache.get(key) }\nfunction handler(req){ const k=req.url+req.headers.authorization; return getCached(k) }' });
  assert.strictEqual(r.flags.length, 0);
});
t('caller passes the whole request', () => {
  const r = A({ 'a.js': 'function getCached(req){ return cache.get(req.url) }\nfunction handler(req){ return [getCached(req), req.headers.cookie] }' });
  assert.strictEqual(r.flags.length, 1);
});
t('caller in another file', () => {
  const r = A({ 'lib.js': 'function getCached(key){ return cache.get(key) }\nmodule.exports={getCached}', 'app.js': 'const {getCached}=require("./lib"); function handler(req){ return [getCached(req.url), req.cookies.sid] }' });
  assert.strictEqual(r.flags.length, 1);
  assert.strictEqual(r.flags[0].file, 'lib.js');
});
t('two-level caller', () => {
  const r = A({ 'a.js': 'function getCached(key){ return cache.get(key) }\nfunction mid(key){ return getCached(key) }\nfunction handler(req){ return [mid(req.url), req.headers.host] }' });
  assert.strictEqual(r.flags.length, 1);
  assert.strictEqual(r.flags[0].kind, 'caller');
});
t('caller with no request reads gives no flag', () => {
  const r = A({ 'a.js': 'function getCached(key){ return cache.get(key) }\nfunction job(){ return getCached("x") }' });
  assert.strictEqual(r.flags.length, 0);
});
t('local flag takes precedence over caller flag', () => {
  const r = A({ 'a.js': 'function g(req,key){ cache.get(key); return req.headers.a }\nfunction h(req){ return [g(req,req.url), req.headers.b] }' });
  assert.strictEqual(r.flags.length, 1);
  assert.strictEqual(r.flags[0].kind, 'local');
});
t('one flag per function', () => {
  const r = A({ 'a.js': 'function h(req){ cache.get(req.url); cache.get(req.url+"2"); return [req.headers.a, req.query.q] }' });
  assert.strictEqual(r.flags.length, 1);
  assert.deepStrictEqual(r.flags[0].missing, ['req.headers.a', 'req.query.q']);
});
t('flags are sorted by file then line', () => {
  const r = A({ 'b.js': 'function h(req){ cache.get(req.url); return req.headers.a }', 'a.js': 'function k(req){ store.get(req.url); return req.query.q }' });
  assert.deepStrictEqual(r.flags.map((f) => f.file), ['a.js', 'b.js']);
});
t('unreadable file reported and skipped', () => {
  const r = require('./r2.js').analyzePackage(['a.js', 'gone.js'], (p) => (p === 'a.js' ? 'function h(req){ cache.get(req.url); return req.headers.a }' : null));
  assert.strictEqual(r.status.get('gone.js'), 'unreadable');
  assert.strictEqual(r.flags.length, 1);
});
t('result does not depend on file order', () => {
  const o = { 'a.js': 'function getCached(key){ return cache.get(key) }\nmodule.exports={getCached}', 'b.js': 'const {getCached}=require("./a"); function h(req){ return [getCached(req.url), req.cookies.sid] }' };
  const f1 = require('./r2.js').analyzePackage(['a.js', 'b.js'], (p) => o[p]).flags;
  const f2 = require('./r2.js').analyzePackage(['b.js', 'a.js'], (p) => o[p]).flags;
  assert.deepStrictEqual(f1, f2);
});

// ---- relation to R1 on plain single-function code: same verdict (flag or not) ----
t('R2 and R1 agree on a battery of single-function snippets without helpers or literal getters', () => {
  const snippets = [
    'function h(req){ const k=req.url; cache.get(k); return req.headers.accept }',
    'function h(req){ cache.get(req.url+req.headers.accept); return req.headers.accept }',
    'function h(req){ store.has(req.query.id); return req.user.id }',
    'function h(ctx){ memo.get(ctx.params.id); return ctx.session.user }',
    'function h(req){ lruCache.set(req.url, 1); return req.body }',
    'function h(req){ return 1 }',
  ];
  for (const s of snippets) assert.strictEqual(one(s).flags.length > 0, R1.analyze(s, 'x.js').flags.length > 0, s);
});

// ---- pipeline pieces (made-up directories) ----
const RC2 = require('./run_cases2.js');
t('run_cases2 diff and eligibility on made-up package dirs', () => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'r2t-'));
  const mk = (root, files) => { for (const [f, c] of Object.entries(files)) { const p = path.join(root, f); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, c); } return root; };
  const V = mk(path.join(d, 'V'), { 'lib/a.js': 'function h(req){ cache.get(req.url); return req.headers.a }', 'lib/b.js': 'function k(req){ cache.get(req.url); return req.query.q }' });
  const F = mk(path.join(d, 'F'), { 'lib/a.js': 'function h(req){ cache.get(req.url+req.headers.a); return req.headers.a }', 'lib/b.js': 'function k(req){ cache.get(req.url); return req.query.q }' });
  const flags = []; const stat = [];
  const r = RC2.runCase({ case_id: 'X|p|1' }, V, F, flags, stat);
  assert.strictEqual(r.status, 'eligible');
  const v = flags.filter((f) => f.side === 'V').map((f) => [f.file, f.in_diff, f.kind]);
  assert.deepStrictEqual(v, [['lib/a.js', 1, 'local'], ['lib/b.js', 0, 'local']]);
  assert.strictEqual(flags.filter((f) => f.side === 'F').length, 0);
});
t('run_cases2 empty diff is ineligible', () => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'r2t-'));
  const mk = (root) => { fs.mkdirSync(root, { recursive: true }); fs.writeFileSync(path.join(root, 'a.js'), 'x=1'); return root; };
  const r = RC2.runCase({ case_id: 'X' }, mk(path.join(d, 'V')), mk(path.join(d, 'F')), [], []);
  assert.strictEqual(r.status, 'ineligible');
});
t('run_cases2 skips test and node_modules directories and d.ts', () => {
  assert.ok(RC2.analysable('src/a.ts')); assert.ok(!RC2.analysable('test/a.js')); assert.ok(!RC2.analysable('node_modules/x/a.js')); assert.ok(!RC2.analysable('a.d.ts')); assert.ok(!RC2.analysable('a.min.js'));
});

console.log(`${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
