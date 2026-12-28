'use strict';
// Build the case table (no package source is read; registry version lists only).
// usage: node stage1_cases.js KS_CSV ADVISORY_DB_DIR OUT_CSV
const fs = require('fs');
const path = require('path');
const cp = require('child_process');
const semver = require('semver');

function csvEscape(v) {
  v = String(v == null ? '' : v);
  return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
}
function parseCsv(text) {
  const rows = []; let row = []; let f = ''; let q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) {
      if (ch === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += ch;
    } else if (ch === '"') q = true;
    else if (ch === ',') { row.push(f); f = ''; }
    else if (ch === '\n') { row.push(f); rows.push(row); row = []; f = ''; }
    else if (ch === '\r') { /* skip */ }
    else f += ch;
  }
  if (f.length || row.length) { row.push(f); rows.push(row); }
  const head = rows.shift();
  return rows.filter((r) => r.length === head.length).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i]])));
}

// OSV event rules: is version v affected by affected-entry a?
function isAffected(a, v) {
  if (Array.isArray(a.versions) && a.versions.includes(v)) return true;
  const opt = { includePrerelease: true };
  for (const rg of a.ranges || []) {
    const ev = (rg.events || []).map((e) => {
      if ('introduced' in e) return { k: 'i', ver: e.introduced === '0' ? '0.0.0' : e.introduced };
      if ('fixed' in e) return { k: 'f', ver: e.fixed };
      if ('last_affected' in e) return { k: 'l', ver: e.last_affected };
      return null;
    }).filter(Boolean);
    ev.sort((x, y) => semver.compare(x.ver, y.ver, opt) || (x.k === 'i') - (y.k === 'i'));
    let aff = false;
    for (const e of ev) {
      if (e.k === 'i' && semver.gte(v, e.ver, opt)) aff = true;
      if (e.k === 'f' && semver.gte(v, e.ver, opt)) aff = false;
      if (e.k === 'l' && semver.gt(v, e.ver, opt)) aff = false;
    }
    if (aff) return true;
  }
  return false;
}

// vulnerable version V for fixed version F
function pickV(a, F, versions) {
  const fpre = !!semver.prerelease(F);
  const c = versions.filter((v) => semver.valid(v) && semver.lt(v, F, { includePrerelease: true }) &&
    (fpre || !semver.prerelease(v)) && isAffected(a, v));
  if (!c.length) return null;
  c.sort((x, y) => semver.compare(x, y));
  return c[c.length - 1];
}

function buildCases(ksRows, loadAdvisory, getVersions) {
  const cases = [];
  for (const r of ksRows) {
    if (r.ecosystems !== 'npm') continue;
    const names = new Set(r.packages.split('|').map((s) => s.replace(/^npm:/, '')));
    const adv = loadAdvisory(r.id);
    let any = false;
    for (const a of adv.affected || []) {
      if (!a.package || a.package.ecosystem !== 'npm' || !names.has(a.package.name)) continue;
      const fixed = [];
      for (const rg of a.ranges || []) for (const e of rg.events || []) if ('fixed' in e) fixed.push(e.fixed);
      any = true;
      if (!fixed.length) {
        cases.push({ case_id: `${r.id}|${a.package.name}|none`, advisory: r.id, label: r.label, kind: r.kind,
          omitted: r.omitted, borderline: /borderline/.test(r.note) ? 1 : 0, package: a.package.name,
          F: '', V: '', status: 'ineligible', reason: 'no fixed version' });
        continue;
      }
      for (const F of [...new Set(fixed)].sort()) {
        let V = null; let reason = '';
        if (!semver.valid(F)) reason = 'fixed version not semver';
        else {
          let versions;
          try { versions = getVersions(a.package.name); } catch (e) { versions = null; reason = 'registry error'; }
          if (versions) {
            V = pickV(a, F, versions);
            if (!V) reason = 'no vulnerable version on registry';
          }
        }
        cases.push({ case_id: `${r.id}|${a.package.name}|${F}`, advisory: r.id, label: r.label, kind: r.kind,
          omitted: r.omitted, borderline: /borderline/.test(r.note) ? 1 : 0, package: a.package.name,
          F, V: V || '', status: V ? 'pending' : 'ineligible', reason });
      }
    }
    if (!any) {
      cases.push({ case_id: `${r.id}|?|none`, advisory: r.id, label: r.label, kind: r.kind, omitted: r.omitted,
        borderline: /borderline/.test(r.note) ? 1 : 0, package: '', F: '', V: '', status: 'ineligible',
        reason: 'npm package not found in advisory' });
    }
  }
  cases.sort((x, y) => x.case_id.localeCompare(y.case_id));
  return cases;
}

const COLS = ['case_id', 'advisory', 'label', 'kind', 'omitted', 'borderline', 'package', 'F', 'V', 'status', 'reason'];
function writeCsv(file, rows, cols) {
  fs.writeFileSync(file, cols.join(',') + '\n' + rows.map((r) => cols.map((c) => csvEscape(r[c])).join(',')).join('\n') + '\n');
}

module.exports = { parseCsv, csvEscape, isAffected, pickV, buildCases, writeCsv, COLS };

if (require.main === module) {
  const [ks, adb, out] = process.argv.slice(2);
  const idx = {};
  (function walk(d) {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) walk(p); else if (e.name.endsWith('.json')) idx[e.name.slice(0, -5)] = p;
    }
  })(path.join(adb, 'advisories', 'github-reviewed'));
  const vcache = {};
  const getVersions = (name) => {
    if (!vcache[name]) {
      const o = cp.execFileSync('npm', ['view', name, 'versions', '--json'], { encoding: 'utf8', maxBuffer: 1 << 28 });
      const j = JSON.parse(o);
      vcache[name] = Array.isArray(j) ? j : [j];
    }
    return vcache[name];
  };
  const rows = parseCsv(fs.readFileSync(ks, 'utf8'));
  const cases = buildCases(rows, (id) => JSON.parse(fs.readFileSync(idx[id], 'utf8')), getVersions);
  writeCsv(out, cases, COLS);
  const n = {};
  for (const c of cases) n[c.status] = (n[c.status] || 0) + 1;
  console.log('cases', cases.length, JSON.stringify(n));
}
