#!/usr/bin/env node
// Stage 1 of the JavaScript key-omission scan (plan v1.0): metadata screen.
// Reads ranks 1..N of lib/top.js (npm-high-impact, pinned), fetches each package's `latest` manifest,
// and marks a package a candidate if dependencies, optionalDependencies or peerDependencies name a listed library.
//
// Usage: node stage1_screen.js --top PATH/lib/top.js --n 5000 --out DIR
//   env REGISTRY_BASE overrides https://registry.npmjs.org (used only for tests with a local fake registry)
'use strict';
const fs = require('fs');
const path = require('path');

const LIBS = new Set([
  'lodash.memoize', 'memoizee', 'mem', 'p-memoize', 'fast-memoize', '@formatjs/fast-memoize',
  'nano-memoize', 'moize', 'memoize-one', 'micro-memoize', 'memoizerific',
]);
const BASE = process.env.REGISTRY_BASE || 'https://registry.npmjs.org';

function arg(name, dflt) { const i = process.argv.indexOf(name); return i === -1 ? dflt : process.argv[i + 1]; }
const TOP = arg('--top');
const N = parseInt(arg('--n', '5000'), 10);
const OUT = arg('--out', '.');
const CONC = parseInt(arg('--conc', '12'), 10);

async function loadTop(file) {
  const text = fs.readFileSync(file, 'utf8');
  // The file is `export const top = [ 'a', 'b', ... ]`; evaluate only the array literal.
  const m = text.match(/export const top = (\[[\s\S]*?\n\])/);
  if (!m) throw new Error('could not find the top array');
  return JSON.parse(m[1].replace(/'/g, '"').replace(/,\s*\]/, ']'));
}

async function fetchLatest(name) {
  const url = `${BASE}/${name.replace('/', '%2F')}/latest`;
  let lastErr = 'unknown';
  for (let attempt = 0; attempt < 3; attempt++) { // first try plus two retries
    try {
      const res = await fetch(url, { headers: { accept: 'application/json' } });
      if (res.status === 404) return { status: 'not_found' };
      if (!res.ok) { lastErr = 'http_' + res.status; continue; }
      return { status: 'ok', doc: await res.json() };
    } catch (e) { lastErr = 'fetch_error: ' + String(e.message).slice(0, 100); }
    await new Promise((r) => setTimeout(r, 500 * (attempt + 1)));
  }
  return { status: 'failed', reason: lastErr };
}

(async () => {
  const top = (await loadTop(TOP)).slice(0, N);
  fs.mkdirSync(OUT, { recursive: true });
  const rows = new Array(top.length);
  let next = 0;
  async function worker() {
    while (true) {
      const i = next++;
      if (i >= top.length) return;
      const name = top[i];
      const r = await fetchLatest(name);
      const row = { rank: i + 1, name, status: r.status };
      if (r.status === 'ok') {
        const d = r.doc;
        const deps = {};
        for (const k of ['dependencies', 'optionalDependencies', 'peerDependencies']) {
          for (const dep of Object.keys(d[k] || {})) if (LIBS.has(dep)) (deps[dep] = deps[dep] || []).push(k);
        }
        row.version = d.version;
        row.unpacked_size = d.dist && d.dist.unpackedSize;
        row.matches = deps;
        row.candidate = Object.keys(deps).length > 0;
      } else if (r.status === 'failed') row.reason = r.reason;
      rows[i] = row;
    }
  }
  await Promise.all(Array.from({ length: CONC }, worker));
  fs.writeFileSync(path.join(OUT, 'stage1_log.jsonl'), rows.map((r) => JSON.stringify(r)).join('\n') + '\n');
  const cands = rows.filter((r) => r.candidate);
  fs.writeFileSync(path.join(OUT, 'stage1_candidates.jsonl'), cands.map((r) => JSON.stringify(r)).join('\n') + (cands.length ? '\n' : ''));
  const count = (s) => rows.filter((r) => r.status === s).length;
  const summary = {
    run_utc: new Date().toISOString(), top_file: TOP, n_requested: N, n_listed: top.length,
    ok: count('ok'), not_found: count('not_found'), failed: count('failed'), candidates: cands.length,
    by_library: Object.fromEntries([...LIBS].map((l) => [l, cands.filter((r) => r.matches[l]).length])),
  };
  fs.writeFileSync(path.join(OUT, 'stage1_summary.json'), JSON.stringify(summary, null, 2) + '\n');
  console.log(JSON.stringify(summary, null, 2));
})();
