'use strict';
// Post-run aid (see PLAN_ADDENDUM2.md). For each V flag in a diff-set file, find the flagged function's line span in V
// and report whether a line the fix changed (diff -U0 of V vs F) falls inside it. Changes no measure; focuses the hand judgement.
// usage: node judge_aid.js RUN_DIR WORK_DIR OUT_CSV
const fs = require('fs');
const path = require('path');
const cp = require('child_process');
const ts = require('typescript');
const { parseCsv, writeCsv } = require('./stage1_cases.js');

function hunks(vf, ff) {
  if (!fs.existsSync(ff)) return { state: 'deleted', hs: [] };
  const r = cp.spawnSync('diff', ['-U0', vf, ff], { encoding: 'utf8', maxBuffer: 1 << 28 });
  const hs = [];
  const re = /^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/gm;
  let m;
  while ((m = re.exec(r.stdout))) {
    const a = +m[1]; const b = m[2] === undefined ? 1 : +m[2];
    hs.push(b === 0 ? [a, a + 1] : [a, a + b - 1]);
  }
  return { state: 'ok', hs };
}

function spans(file) {
  const text = fs.readFileSync(file, 'utf8');
  const f = file.toLowerCase();
  const kind = f.endsWith('.tsx') ? ts.ScriptKind.TSX : /\.(ts|mts|cts)$/.test(f) ? ts.ScriptKind.TS : f.endsWith('.jsx') ? ts.ScriptKind.JSX : ts.ScriptKind.JS;
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, kind);
  const out = [];
  (function visit(n) {
    if (ts.isFunctionDeclaration(n) || ts.isFunctionExpression(n) || ts.isArrowFunction(n) || ts.isMethodDeclaration(n) ||
        ts.isConstructorDeclaration(n) || ts.isGetAccessorDeclaration(n) || ts.isSetAccessorDeclaration(n)) {
      out.push({ name: (n.name && n.name.text) || null, s: sf.getLineAndCharacterOfPosition(n.getStart(sf)).line + 1,
        e: sf.getLineAndCharacterOfPosition(n.getEnd()).line + 1 });
    }
    ts.forEachChild(n, visit);
  })(sf);
  return out;
}

const [run, work, out] = process.argv.slice(2);
const cases = Object.fromEntries(parseCsv(fs.readFileSync(path.join(run, 'cases_final.csv'), 'utf8')).filter((c) => c.status === 'eligible').map((c) => [c.case_id, c]));
const cache = {}; const rows = [];
for (const f of parseCsv(fs.readFileSync(path.join(run, 'flags.csv'), 'utf8'))) {
  if (f.side !== 'V' || f.in_diff !== '1' || !cases[f.case_id]) continue;
  const c = cases[f.case_id];
  const dir = (v) => path.join(work, c.package.replace(/\//g, '__') + '@' + v, 'package', f.file);
  const k = f.case_id + '|' + f.file;
  if (!cache[k]) cache[k] = { h: hunks(dir(c.V), dir(c.F)), sp: spans(dir(c.V)) };
  const { h, sp } = cache[k];
  const line = +f.line;
  // innermost function containing the lookup line with the flagged name (or any if unnamed)
  const cand = sp.filter((s) => s.s <= line && line <= s.e && (s.name === f.function || s.name === null || f.function === '<anonymous>'))
    .sort((a, b) => (a.e - a.s) - (b.e - b.s))[0];
  let changed = '', span = '';
  if (h.state === 'deleted') { changed = 1; span = 'file deleted in fix'; }
  else if (cand) {
    span = `${cand.s}-${cand.e}`;
    changed = h.hs.some(([a, b]) => b >= cand.s && a <= cand.e) ? 1 : 0;
  } else { span = 'not found'; changed = ''; }
  rows.push({ case_id: f.case_id, file: f.file, function: f.function, line: f.line, span, fn_changed_by_fix: changed,
    key: f.key, missing: f.missing });
}
writeCsv(out, rows, ['case_id', 'file', 'function', 'line', 'span', 'fn_changed_by_fix', 'key', 'missing']);
console.log(rows.length, 'flags;', rows.filter((r) => r.fn_changed_by_fix === 1).length, 'in a function the fix changed;', rows.filter((r) => r.fn_changed_by_fix === '').length, 'unresolved');
