'use strict';
// For each pending case: download V and F tarballs, find the diff set, run R2 over the whole package.
// usage: node run_cases2.js CASES_CSV WORK_DIR OUT_DIR
const fs = require('fs');
const path = require('path');
const { analyzePackage } = require('./r2.js');
const RC = require('../npm-static-rule/run_cases.js');
const { parseCsv, writeCsv, COLS } = require('../npm-static-rule/stage1_cases.js');

const cp = require('child_process');
const MAX_BYTES = 1500000;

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
const { analysable, listFiles, diffSet } = RC;

function pkgFiles(root, filesMap) {
  return [...filesMap.keys()].filter(analysable).sort();
}
function runR2(root, files) {
  // files larger than MAX_BYTES count as parse failures ("toolarge") and are not analysed
  const status = new Map(); const ok = [];
  for (const f of files) {
    let st; try { st = fs.statSync(path.join(root, f)); } catch (e) { status.set(f, 'unreadable'); continue; }
    if (st.size > MAX_BYTES) status.set(f, 'toolarge'); else ok.push(f);
  }
  const res = analyzePackage(ok, (r) => { try { return fs.readFileSync(path.join(root, r), 'utf8'); } catch (e) { return null; } });
  for (const [f, s] of res.status) status.set(f, s);
  return { status, flags: res.flags };
}
const row = (c, side, inDiff, fl) => ({ case_id: c.case_id, side, file: fl.file, in_diff: inDiff, function: fl.fn, line: fl.line,
  key: fl.key, missing: fl.missing.join(' '), kind: fl.kind, via: fl.via });

function runCase(c, rootV, rootF, flagsOut, statusOut) {
  const fv = listFiles(rootV); const ff = listFiles(rootF);
  const diff = diffSet(fv, ff);
  if (!diff.length) return { status: 'ineligible', reason: 'empty diff set' };
  const diffInV = diff.filter((f) => fv.has(f));
  if (!diffInV.length) return { status: 'ineligible', reason: 'no diff file in vulnerable version' };
  const rv = runR2(rootV, pkgFiles(rootV, fv));
  let bad = 0;
  for (const f of diffInV) { const s = rv.status.get(f); if (s !== 'ok') bad++; }
  for (const f of diffInV) statusOut.push({ case_id: c.case_id, side: 'V', file: f, in_diff: 1, status: rv.status.get(f) || 'missing' });
  if (bad / diffInV.length > 0.30) return { status: 'ineligible', reason: `parse failures ${bad}/${diffInV.length}` };
  const inDiff = new Set(diff);
  for (const f of [...fv.keys()].filter(analysable).sort()) {
    if (!inDiff.has(f)) statusOut.push({ case_id: c.case_id, side: 'V', file: f, in_diff: 0, status: rv.status.get(f) || 'missing' });
  }
  for (const fl of rv.flags) flagsOut.push(row(c, 'V', inDiff.has(fl.file) ? 1 : 0, fl));
  const rf = runR2(rootF, pkgFiles(rootF, ff));
  for (const f of diff.filter((x) => ff.has(x))) statusOut.push({ case_id: c.case_id, side: 'F', file: f, in_diff: 1, status: rf.status.get(f) || 'missing' });
  for (const fl of rf.flags) if (inDiff.has(fl.file)) flagsOut.push(row(c, 'F', 1, fl));
  return { status: 'eligible', reason: '' };
}

module.exports = { analysable, runCase, fetchPkg };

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
  writeCsv(path.join(outDir, 'flags.csv'), flags, ['case_id', 'side', 'file', 'in_diff', 'function', 'line', 'key', 'missing', 'kind', 'via']);
  writeCsv(path.join(outDir, 'file_status.csv'), stat, ['case_id', 'side', 'file', 'in_diff', 'status']);
}
