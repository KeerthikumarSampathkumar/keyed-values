'use strict';
// Acceptance tests on made-up code and made-up data only. usage: node run_tests.js [--net]
const assert = require('assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { analyze } = require('./r1.js');
const S1 = require('./stage1_cases.js');
const RC = require('./run_cases.js');

let pass = 0, fail = 0;
function t(name, fn) {
  try { fn(); pass++; } catch (e) { fail++; console.log('FAIL', name, '\n  ', e.message.split('\n')[0]); }
}
const flagsOf = (code, f) => analyze(code, f || 'x.js');
const nFlags = (code, f) => { const r = flagsOf(code, f); assert(r.ok, 'parse'); return r.flags.length; };

// ---------- R1 ----------
t('basic flag', () => {
  const r = flagsOf('function h(req){ const k=req.url; const hit=cache.get(k); const a=req.headers.accept; return a }');
  assert.deepStrictEqual(r.flags.map((f) => [f.fn, f.missing]), [['h', ['req.headers.accept']]]);
});
t('key covers header via assignment', () => assert.strictEqual(nFlags('function h(req){ const k=req.url+req.headers.accept; cache.get(k); return req.headers.accept }'), 0));
t('key covers via destructuring', () => assert.strictEqual(nFlags('function h(req){ const {accept}=req.headers; cache.get(accept); return req.headers.accept }'), 0));
t('no cache lookup', () => assert.strictEqual(nFlags('function h(req){ return req.headers.accept }'), 0));
t('map is not a cache name', () => assert.strictEqual(nFlags('function h(req){ map.get(req.url); return req.headers.accept }'), 0));
t('store counts', () => assert.strictEqual(nFlags('function h(req){ store.get(req.url); return req.headers.accept }'), 1));
t('memo and lru names count', () => {
  assert.strictEqual(nFlags('function h(req){ memoTable.has(req.url); return req.query.q }'), 1);
  assert.strictEqual(nFlags('function h(req){ myLRU.get(req.url); return req.query.q }'), 1);
});
t('index read', () => assert.strictEqual(nFlags('function h(req){ const v=cache[req.url]; return req.user.id }'), 1));
t('template key without header', () => assert.strictEqual(nFlags('function h(req){ cache.get(`${req.url}:x`); return req.headers.host }'), 1));
t('template key with header', () => assert.strictEqual(nFlags('function h(req){ cache.get(`${req.url}:${req.headers.host}`); return req.headers.host }'), 0));
t('prefix: key req.headers covers read', () => assert.strictEqual(nFlags('function h(req){ cache.get(JSON.stringify(req.headers)); return req.headers.accept }'), 0));
t('sibling header not covered', () => assert.strictEqual(nFlags('function h(req){ cache.get(req.headers.accept); return req.headers.host }'), 1));
t('nested function isolation', () => {
  const r = flagsOf('function outer(req){ cache.get(req.url); const f=()=>req.headers.accept; return f }');
  assert.strictEqual(r.flags.length, 0);
});
t('lookup in inner function with read in inner', () => {
  const r = flagsOf('function outer(){ return (req)=>{ cache.get(req.url); return req.headers.accept } }');
  assert.deepStrictEqual(r.flags.map((f) => f.fn), ['<anonymous>']);
});
t('headers.get calls', () => {
  const r = flagsOf("function h(request){ cache.get(request.url); return request.headers.get('x') }");
  assert.deepStrictEqual(r.flags[0].missing, ['request.headers.get']);
});
t('hono style', () => {
  const r = flagsOf("const h = async (c) => { const hit = cache.get(c.req.url); return c.req.header('accept') }");
  assert.deepStrictEqual(r.flags.map((f) => [f.fn, f.missing]), [['h', ['c.req.header']]]);
});
t('optional chaining', () => assert.strictEqual(nFlags('function h(req){ cache.get(req.url); return req?.headers?.x }'), 1));
t('string element access equals dot', () => assert.strictEqual(nFlags("function h(req){ cache.get(req.headers.accept); return req.headers['accept'] }"), 0));
t('computed access cut', () => assert.strictEqual(nFlags('function h(req,n){ cache.get(req.headers); return req.headers[n] }'), 0));
t('syntax error is a parse failure', () => {
  const r = flagsOf('function ( {{{'); assert.strictEqual(r.ok, false);
});
t('typescript file', () => {
  const r = flagsOf('function h(req: Request): string { const x: string = cache.get(req.url) as string; return req.headers.get("a") }', 'a.ts');
  assert(r.ok); assert.strictEqual(r.flags.length, 1);
});
t('tsx file parses', () => assert(flagsOf('const A = () => <div/>;', 'a.tsx').ok));
t('only one level of expansion', () => assert.strictEqual(nFlags('function h(req){ const k1=req.headers.x; const k2=k1; cache.get(k2); return req.headers.x }'), 1));
t('one level expansion works', () => assert.strictEqual(nFlags('function h(req){ const k1=req.headers.x; cache.get(k1); return req.headers.x }'), 0));
t('assignment expansion', () => assert.strictEqual(nFlags('function h(req){ let k; k = req.headers.x; cache.get(k); return req.headers.x }'), 0));
t('first covering lookup does not hide a missing one', () => {
  const r = flagsOf('function h(req){ cache.get(req.headers.x+req.url); lru.set(req.url, 1); return req.headers.x }');
  assert.strictEqual(r.flags.length, 1); assert.strictEqual(r.flags[0].key, 'req.url');
});
t('this.cache and class method', () => {
  const r = flagsOf('class A { run(req){ return this.cache.get(req.path) + req.user.id } }');
  assert.deepStrictEqual(r.flags.map((f) => [f.fn, f.missing]), [['run', ['req.user.id']]]);
});
t('body counts as a read (documented noise)', () => assert.strictEqual(nFlags('function h(res){ cache.get(res.url); return res.body }'), 1));
t('unrelated names not flagged', () => assert.strictEqual(nFlags('function h(a,b){ cache.get(a); return b.foo }'), 0));
t('line and key text', () => {
  const r = flagsOf('\n\nfunction h(req){\n  const v = cache.get(  req.url\n  );\n  return req.cookies.sid\n}\n');
  assert.strictEqual(r.flags[0].line, 4); assert.strictEqual(r.flags[0].key, 'req.url');
});
t('key longer than 200 chars is cut', () => {
  const long = 'a'.repeat(300);
  const r = flagsOf(`function h(req){ cache.get("${long}"); return req.headers.x }`);
  assert.strictEqual(r.flags[0].key.length, 200);
});
t('arrow with expression body', () => assert.strictEqual(nFlags('const h = (req) => cache.get(req.url) || req.query.q'), 1));
t('function without body (overload) ignored', () => assert.strictEqual(nFlags('function f(a: string): void;\nfunction f(a: any) { }', 'a.ts'), 0));

// ---------- stage 1 ----------
const sem = (n) => ({ ranges: [{ type: 'SEMVER', events: n }] });
t('isAffected basic', () => {
  const a = sem([{ introduced: '0' }, { fixed: '2.0.0' }]);
  assert(S1.isAffected(a, '1.9.9')); assert(!S1.isAffected(a, '2.0.0')); assert(!S1.isAffected(a, '2.1.0'));
});
t('isAffected introduced mid', () => {
  const a = sem([{ introduced: '1.5.0' }, { fixed: '2.0.0' }]);
  assert(!S1.isAffected(a, '1.4.0')); assert(S1.isAffected(a, '1.5.0'));
});
t('isAffected two ranges', () => {
  const a = sem([{ introduced: '0' }, { fixed: '1.2.0' }, { introduced: '2.0.0' }, { fixed: '2.3.0' }]);
  assert(S1.isAffected(a, '1.1.0')); assert(!S1.isAffected(a, '1.5.0')); assert(S1.isAffected(a, '2.2.0'));
});
t('isAffected last_affected and versions list', () => {
  assert(S1.isAffected(sem([{ introduced: '0' }, { last_affected: '1.0.5' }]), '1.0.5'));
  assert(!S1.isAffected(sem([{ introduced: '0' }, { last_affected: '1.0.5' }]), '1.0.6'));
  assert(S1.isAffected({ versions: ['3.0.0'] }, '3.0.0'));
});
const VERS = ['1.0.0', '1.1.0', '1.2.0', '2.0.0-rc.1', '2.0.0', '2.1.0', '2.2.0', '3.0.0'];
t('pickV highest affected below F, no prerelease', () => {
  const a = sem([{ introduced: '0' }, { fixed: '2.1.0' }]);
  assert.strictEqual(S1.pickV(a, '2.1.0', VERS), '2.0.0');
});
t('pickV respects introduced', () => {
  const a = sem([{ introduced: '2.0.0' }, { fixed: '2.2.0' }]);
  assert.strictEqual(S1.pickV(a, '2.2.0', VERS), '2.1.0');
});
t('pickV none', () => {
  const a = sem([{ introduced: '2.0.0' }, { fixed: '2.0.0' }]);
  assert.strictEqual(S1.pickV(a, '2.0.0', VERS), null);
});
t('pickV prerelease fixed', () => {
  const a = sem([{ introduced: '0' }, { fixed: '2.0.0-rc.1' }]);
  assert.strictEqual(S1.pickV(a, '2.0.0-rc.1', VERS), '1.2.0');
});
const adv = {
  'GHSA-aaaa': { affected: [{ package: { ecosystem: 'npm', name: 'pkg' }, ranges: [{ type: 'SEMVER', events: [{ introduced: '0' }, { fixed: '2.1.0' }, { introduced: '3.0.0' }, { fixed: '3.1.0' }] }] }] },
  'GHSA-bbbb': { affected: [{ package: { ecosystem: 'npm', name: 'nofix' }, ranges: [{ type: 'SEMVER', events: [{ introduced: '0' }] }] }] },
  'GHSA-cccc': { affected: [{ package: { ecosystem: 'npm', name: 'p1' }, ranges: [{ type: 'SEMVER', events: [{ introduced: '0' }, { fixed: '1.0.0' }] }] },
                           { package: { ecosystem: 'npm', name: 'p2' }, ranges: [{ type: 'SEMVER', events: [{ introduced: '0' }, { fixed: '1.2.0' }] }] }] },
  'GHSA-dddd': { affected: [{ package: { ecosystem: 'PyPI', name: 'x' }, ranges: [] }] },
};
const KS = [
  { id: 'GHSA-aaaa', ecosystems: 'npm', packages: 'npm:pkg', label: 'K', kind: 'leak', omitted: 'header', note: 'borderline thing' },
  { id: 'GHSA-bbbb', ecosystems: 'npm', packages: 'npm:nofix', label: 'S', kind: 'leak', omitted: 'user', note: '' },
  { id: 'GHSA-cccc', ecosystems: 'npm', packages: 'npm:p1|npm:p2', label: 'K', kind: 'poison', omitted: 'query', note: '' },
  { id: 'GHSA-dddd', ecosystems: 'PyPI', packages: 'PyPI:x', label: 'K', kind: 'leak', omitted: 'user', note: '' },
];
const REG = { pkg: VERS, p1: ['0.9.0'], p2: ['1.0.0', '1.1.0'] };
t('buildCases', () => {
  const cs = S1.buildCases(KS, (id) => adv[id], (n) => REG[n] || []);
  assert.strictEqual(cs.length, 5); // aaaa x2 (two fixed events), bbbb x1 (no fix), cccc x2 (p1, p2)
});
t('buildCases detail', () => {
  const cs = S1.buildCases(KS, (id) => adv[id], (n) => REG[n] || []);
  const by = Object.fromEntries(cs.map((c) => [c.case_id, c]));
  assert.strictEqual(by['GHSA-aaaa|pkg|2.1.0'].V, '2.0.0');
  assert.strictEqual(by['GHSA-aaaa|pkg|2.1.0'].borderline, 1);
  assert.strictEqual(by['GHSA-aaaa|pkg|3.1.0'].V, '3.0.0');
  assert.strictEqual(by['GHSA-bbbb|nofix|none'].reason, 'no fixed version');
  assert.strictEqual(by['GHSA-cccc|p1|1.0.0'].V, '0.9.0');
  assert.strictEqual(by['GHSA-cccc|p2|1.2.0'].V, '1.1.0');
  assert(!Object.keys(by).some((k) => k.startsWith('GHSA-dddd')));
});
t('buildCases ineligible when no vulnerable version', () => {
  const cs = S1.buildCases(KS.slice(0, 1), (id) => adv[id], () => ['5.0.0']);
  assert(cs.every((c) => c.status === 'ineligible' && c.reason === 'no vulnerable version on registry'));
});
t('buildCases registry error', () => {
  const cs = S1.buildCases(KS.slice(0, 1), (id) => adv[id], () => { throw new Error('x'); });
  assert(cs.every((c) => c.reason === 'registry error'));
});
t('buildCases sorted', () => {
  const cs = S1.buildCases(KS, (id) => adv[id], (n) => REG[n] || []);
  const ids = cs.map((c) => c.case_id);
  assert.deepStrictEqual(ids, [...ids].sort((a, b) => a.localeCompare(b)));
});
t('csv round trip', () => {
  const tmp = path.join(os.tmpdir(), 'rt' + process.pid + '.csv');
  const rows = [{ a: 'x,y', b: 'q"r', c: 'line1\nline2' }];
  S1.writeCsv(tmp, rows, ['a', 'b', 'c']);
  assert.deepStrictEqual(S1.parseCsv(fs.readFileSync(tmp, 'utf8')), rows);
  fs.unlinkSync(tmp);
});

// ---------- run_cases (fake packages on disk) ----------
function mk(files) {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'fp-'));
  for (const [k, v] of Object.entries(files)) {
    fs.mkdirSync(path.dirname(path.join(d, k)), { recursive: true });
    fs.writeFileSync(path.join(d, k), v);
  }
  return d;
}
const VULN = 'function h(req){ cache.get(req.url); return req.headers.accept }\n';
const FIXD = 'function h(req){ cache.get(req.url+req.headers.accept); return req.headers.accept }\n';
t('analysable filter', () => {
  assert(RC.analysable('lib/a.js')); assert(RC.analysable('src/a.ts')); assert(!RC.analysable('a.d.ts'));
  assert(!RC.analysable('a.min.js')); assert(!RC.analysable('test/a.js')); assert(!RC.analysable('lib/node_modules/x/a.js'));
  assert(!RC.analysable('README.md')); assert(!RC.analysable('docs/a.js')); assert(RC.analysable('lib/tests2/a.js'));
});
t('diffSet', () => {
  const v = new Map([['a.js', '1'], ['b.js', '1'], ['gone.js', '3'], ['x.md', '1']]);
  const f = new Map([['a.js', '2'], ['b.js', '1'], ['new.js', '4'], ['x.md', '2']]);
  assert.deepStrictEqual(RC.diffSet(v, f), ['a.js', 'gone.js', 'new.js']);
});
t('runCase hit and strong hit and noise', () => {
  const V = mk({ 'lib/a.js': VULN, 'lib/noise.js': VULN, 'lib/same.js': 'var x=1\n' });
  const F = mk({ 'lib/a.js': FIXD, 'lib/noise.js': VULN, 'lib/same.js': 'var x=1\n' });
  const flags = [], st = [];
  const r = RC.runCase({ case_id: 'c1' }, V, F, flags, st);
  assert.strictEqual(r.status, 'eligible');
  const vd = flags.filter((f) => f.side === 'V' && f.in_diff === 1);
  const vn = flags.filter((f) => f.side === 'V' && f.in_diff === 0);
  const fd = flags.filter((f) => f.side === 'F');
  assert.deepStrictEqual([vd.length, vn.length, fd.length], [1, 1, 0]);
  assert.strictEqual(vn[0].file, 'lib/noise.js');
});
t('runCase empty diff set', () => {
  const V = mk({ 'lib/a.js': VULN }); const F = mk({ 'lib/a.js': VULN });
  assert.strictEqual(RC.runCase({ case_id: 'c' }, V, F, [], []).reason, 'empty diff set');
});
t('runCase diff only in non-code', () => {
  const V = mk({ 'lib/a.js': VULN, 'README.md': 'a' }); const F = mk({ 'lib/a.js': VULN, 'README.md': 'b' });
  assert.strictEqual(RC.runCase({ case_id: 'c' }, V, F, [], []).reason, 'empty diff set');
});
t('runCase only added files', () => {
  const V = mk({ 'lib/a.js': VULN }); const F = mk({ 'lib/a.js': VULN, 'lib/b.js': FIXD });
  assert.strictEqual(RC.runCase({ case_id: 'c' }, V, F, [], []).reason, 'no diff file in vulnerable version');
});
t('runCase parse failure share over 30%', () => {
  const V = mk({ 'a.js': 'function ( {{', 'b.js': 'function ( {{', 'c.js': VULN });
  const F = mk({ 'a.js': 'x', 'b.js': 'y', 'c.js': FIXD });
  const r = RC.runCase({ case_id: 'c' }, V, F, [], []);
  assert.strictEqual(r.status, 'ineligible'); assert(/parse failures 2\/3/.test(r.reason));
});
t('runCase parse failure share at 30% or less passes', () => {
  const files = { 'bad.js': 'function ( {{' };
  const Ff = { 'bad.js': 'x' };
  for (let i = 0; i < 7; i++) { files['g' + i + '.js'] = VULN + '//' + i; Ff['g' + i + '.js'] = FIXD + '//' + i; }
  const r = RC.runCase({ case_id: 'c' }, mk(files), mk(Ff), [], []); // 1/8 failed
  assert.strictEqual(r.status, 'eligible');
});
t('runCase toolarge counts as failure', () => {
  const big = '//' + 'x'.repeat(1500001);
  const V = mk({ 'a.js': big }); const F = mk({ 'a.js': 'x' });
  const st = [];
  const r = RC.runCase({ case_id: 'c' }, V, F, [], st);
  assert.strictEqual(r.status, 'ineligible'); assert.strictEqual(st[0].status, 'toolarge');
});
t('deleted file can be a hit', () => {
  const V = mk({ 'a.js': VULN, 'b.js': VULN }); const F = mk({ 'b.js': VULN });
  const flags = [];
  const r = RC.runCase({ case_id: 'c' }, V, F, flags, []);
  assert.strictEqual(r.status, 'eligible');
  assert(flags.some((f) => f.file === 'a.js' && f.in_diff === 1 && f.side === 'V'));
});

// ---------- optional network smoke (a tiny package that is not a case) ----------
if (process.argv.includes('--net')) {
  t('npm view and pack plumbing', () => {
    const cp = require('child_process');
    const v = JSON.parse(cp.execFileSync('npm', ['view', 'is-odd', 'versions', '--json'], { encoding: 'utf8' }));
    assert(Array.isArray(v) && v.length > 0);
    const w = fs.mkdtempSync(path.join(os.tmpdir(), 'net-'));
    const root = (function () {
      const c = require('child_process');
      const out = c.execFileSync('npm', ['pack', 'is-odd@' + v[0], '--pack-destination', w, '--silent'], { encoding: 'utf8' }).trim().split('\n').pop();
      c.execFileSync('tar', ['-xzf', path.join(w, out), '-C', w]);
      return path.join(w, 'package');
    })();
    assert(RC.listFiles(root).size > 0);
  });
}

console.log(`pass ${pass} fail ${fail}`);
process.exit(fail ? 1 : 0);
