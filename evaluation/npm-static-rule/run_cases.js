'use strict';
// For each pending case: download V and F tarballs, find the diff set, run R1.
// usage: node run_cases.js CASES_CSV WORK_DIR OUT_DIR
const fs = require('fs');
const path = require('path');
const cp = require('child_process');
const crypto = require('crypto');
const { analyze } = require('./r1.js');
const { parseCsv, writeCsv, COLS } = require('./stage1_cases.js');

const EXT = /\.(js|mjs|cjs|jsx|ts|tsx|mts|cts)$/i;
const SKIP_DIR = new Set(['node_modules', 'test', 'tests', '__tests__', 'docs', 'examples', 'fixtures', '__mocks__']);
const MAX_BYTES = 1500000;

function analysable(rel) {
  if (!EXT.test(rel)) return false;
  if (/\.d\.ts$/i.test(rel) || /\.min\.js$/i.test(rel)) return false;
  return !rel.split('/').slice(0, -1).some((s) => SKIP_DIR.has(s));
}

function listFiles(root) {
  const out = new Map(); // rel -> sha256
  (function walk(d, rel) {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      const r = rel ? rel + '/' + e.name : e.name;
      if (e.isDirectory()) walk(p, r);
      else if (e.isFile()) out.set(r, crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'));
    }
  })(root, '');
  return out;
}

// files that differ or exist on one side only, then filtered
function diffSet(filesV, filesF) {
  const s = new Set();
  for (const [k, h] of filesV) if (filesF.get(k) !== h) s.add(k);
  for (const k of filesF.keys()) if (!filesV.has(k)) s.add(k);
  return [...s].filter(analysable).sort();
}

function parseFile(root, rel) {
  const p = path.join(root, rel);
  let st;
  try { st = fs.statSync(p); } catch (e) { return { ok: false, reason: 'unreadable', flags: [] }; }
  if (st.size > MAX_BYTES) return { ok: false, reason: 'toolarge', flags: [] };
  return analyze(fs.readFileSync(p, 'utf8'), rel);
}

function fetchPkg(work, name, ver) {
  const key = name.replace(/\//g, '__') + '@' + ver;
  const dir = path.join(work, key);
  if (fs.existsSync(path.join(dir, '.done'))) return path.join(dir, 'package');
  fs.mkdirSync(dir, { recursive: true });
  const out = cp.execFileSync('npm', ['pack', `${name}@${ver}`, '--pack-destination', dir, '--silent'],
    { encoding: 'utf8', maxBuffer: 1 << 26 }).trim().split('\n').pop();
  cp.execFileSync('tar', ['-xzf', path.join(dir, out), '-C', dir]);
  fs.writeFileSync(path.join(dir, '.done'), '');
  return path.join(dir, 'package');
}

function runCase(c, rootV, rootF, flagsOut, statusOut) {
  const fv = listFiles(rootV); const ff = listFiles(rootF);
  const diff = diffSet(fv, ff);
  if (!diff.length) return { status: 'ineligible', reason: 'empty diff set' };
  const diffInV = diff.filter((f) => fv.has(f));
  if (!diffInV.length) return { status: 'ineligible', reason: 'no diff file in vulnerable version' };
  let bad = 0;
  const parsedV = new Map();
  for (const f of diffInV) {
    const r = parseFile(rootV, f);
    parsedV.set(f, r);
    if (!r.ok) bad++;
    statusOut.push({ case_id: c.case_id, side: 'V', file: f, in_diff: 1, status: r.ok ? 'ok' : r.reason });
  }
  if (bad / diffInV.length > 0.30) return { status: 'ineligible', reason: `parse failures ${bad}/${diffInV.length}` };
  const diffSetFlag = new Set(diff);
  for (const f of diffInV) {
    for (const fl of parsedV.get(f).flags) flagsOut.push({ case_id: c.case_id, side: 'V', file: f, in_diff: 1, function: fl.fn, line: fl.line, key: fl.key, missing: fl.missing.join(' ') });
  }
  for (const f of [...fv.keys()].filter(analysable).sort()) {
    if (diffSetFlag.has(f)) continue;
    const r = parseFile(rootV, f);
    statusOut.push({ case_id: c.case_id, side: 'V', file: f, in_diff: 0, status: r.ok ? 'ok' : r.reason });
    for (const fl of r.flags) flagsOut.push({ case_id: c.case_id, side: 'V', file: f, in_diff: 0, function: fl.fn, line: fl.line, key: fl.key, missing: fl.missing.join(' ') });
  }
  for (const f of diff.filter((x) => ff.has(x))) {
    const r = parseFile(rootF, f);
    statusOut.push({ case_id: c.case_id, side: 'F', file: f, in_diff: 1, status: r.ok ? 'ok' : r.reason });
    for (const fl of r.flags) flagsOut.push({ case_id: c.case_id, side: 'F', file: f, in_diff: 1, function: fl.fn, line: fl.line, key: fl.key, missing: fl.missing.join(' ') });
  }
  return { status: 'eligible', reason: '' };
}

module.exports = { analysable, listFiles, diffSet, parseFile, runCase };

if (require.main === module) {
  const [casesCsv, work, outDir] = process.argv.slice(2);
  fs.mkdirSync(work, { recursive: true }); fs.mkdirSync(outDir, { recursive: true });
  const cases = parseCsv(fs.readFileSync(casesCsv, 'utf8'));
  const flags = []; const stat = [];
  for (const c of cases) {
    if (c.status !== 'pending') continue;
    try {
      const rv = fetchPkg(work, c.package, c.V);
      const rf = fetchPkg(work, c.package, c.F);
      const r = runCase(c, rv, rf, flags, stat);
      c.status = r.status; c.reason = r.reason;
    } catch (e) {
      c.status = 'ineligible'; c.reason = 'download or extract failed: ' + String(e.message).split('\n')[0].slice(0, 120);
    }
    console.log(c.case_id, c.status, c.reason);
  }
  writeCsv(path.join(outDir, 'cases_final.csv'), cases, COLS);
  writeCsv(path.join(outDir, 'flags.csv'), flags, ['case_id', 'side', 'file', 'in_diff', 'function', 'line', 'key', 'missing']);
  writeCsv(path.join(outDir, 'file_status.csv'), stat, ['case_id', 'side', 'file', 'in_diff', 'status']);
}
