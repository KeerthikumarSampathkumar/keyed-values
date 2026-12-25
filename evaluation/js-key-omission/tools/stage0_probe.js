#!/usr/bin/env node
// Stage 0 of the JavaScript key-omission scan (plan v1.0): library probe.
// For each listed memoizer, call memoized(f)(1,2) then (1,3) in the library's documented default form
// and classify: first_arg_only | all_args | other | probe_error.
//
// Usage:
//   node stage0_probe.js --out results/stage0_probe.jsonl            (installs each library with --ignore-scripts)
//   node stage0_probe.js --root DIR --out FILE --no-install           (use libraries already under DIR/node_modules; for tests)
'use strict';
const fs = require('fs');
const path = require('path');
const os = require('os');
const { execFileSync } = require('child_process');
const { pathToFileURL } = require('url');

const LIBS = [
  'lodash.memoize', 'memoizee', 'mem', 'p-memoize', 'fast-memoize', '@formatjs/fast-memoize',
  'nano-memoize', 'moize', 'memoize-one', 'micro-memoize', 'memoizerific',
];

function arg(name, dflt) {
  const i = process.argv.indexOf(name);
  return i === -1 ? dflt : process.argv[i + 1];
}
const NO_INSTALL = process.argv.includes('--no-install');
const OUT = arg('--out', 'stage0_probe.jsonl');

// Resolve a module's callable default export, whatever the module format.
async function load(root, lib) {
  const pkgDir = path.join(root, 'node_modules', lib);
  const pj = JSON.parse(fs.readFileSync(path.join(pkgDir, 'package.json'), 'utf8'));
  let mod;
  try {
    // require first (CommonJS); fall back to import() for ESM-only packages
    mod = require(require.resolve(lib, { paths: [root] }));
  } catch (e1) {
    const { createRequire } = require('module');
    const req = createRequire(path.join(root, 'noop.js'));
    let entry;
    try { entry = req.resolve(lib); } catch (e2) {
      // ESM-only: use the exports/main field
      let m = pj.exports && (pj.exports['.'] || pj.exports);
      if (m && typeof m === 'object') m = m.import || m.default || m.node || Object.values(m)[0];
      if (m && typeof m === 'object') m = m.default || Object.values(m)[0];
      entry = path.join(pkgDir, m || pj.main || 'index.js');
    }
    mod = await import(pathToFileURL(entry).href);
  }
  return { mod, version: pj.version };
}
function callable(mod, names) {
  for (const n of names) if (mod && typeof mod[n] === 'function') return mod[n];
  let m = mod;
  for (let i = 0; i < 3 && m && typeof m !== 'function'; i++) m = m.default;
  return typeof m === 'function' ? m : null;
}

// Documented default form for each library, as a function (memoizedFactory) => memoize(f)
const FORMS = {
  'lodash.memoize': (m) => (f) => callable(m, [])(f),
  'memoizee': (m) => (f) => callable(m, [])(f),
  'mem': (m) => (f) => callable(m, [])(f),
  'p-memoize': (m) => (f) => callable(m, [])(f),
  'fast-memoize': (m) => (f) => callable(m, [])(f),
  '@formatjs/fast-memoize': (m) => (f) => callable(m, ['memoize'])(f),
  'nano-memoize': (m) => (f) => callable(m, [])(f),
  'moize': (m) => (f) => callable(m, [])(f),
  'memoize-one': (m) => (f) => callable(m, [])(f),
  'micro-memoize': (m) => (f) => callable(m, [])(f),
  'memoizerific': (m) => (f) => callable(m, [])(50)(f), // documented form: memoizerific(limit)(fn)
};

function classify(r1, r2) {
  if (!r1 || !r2) return 'other';
  if (r2.b === 2 && r1.b === 2) return 'first_arg_only';
  if (r2.b === 3) return 'all_args';
  return 'other';
}

async function probeOne(root, lib) {
  const row = { lib, class: null, version: null, detail: null };
  try {
    const { mod, version } = await load(root, lib);
    row.version = version;
    let n = 0;
    const f = (a, b) => ({ a, b, call: ++n });
    const memoized = FORMS[lib](mod)(f);
    const r1 = await memoized(1, 2);
    const r2 = await memoized(1, 3);
    row.class = classify(r1, r2);
    row.detail = { second_call_b: r2 && r2.b, calls: n };
  } catch (e) {
    row.class = 'probe_error';
    row.detail = String((e && e.message) || e).slice(0, 300);
  }
  return row;
}

(async () => {
  let root = arg('--root', null);
  const own = !root;
  if (!root) root = fs.mkdtempSync(path.join(os.tmpdir(), 'kv-js-probe-'));
  const lines = [];
  for (const lib of LIBS) {
    if (!NO_INSTALL) {
      try {
        if (!fs.existsSync(path.join(root, 'package.json'))) fs.writeFileSync(path.join(root, 'package.json'), '{"name":"probe","version":"0.0.0","private":true}');
        execFileSync('npm', ['install', '--ignore-scripts', '--no-audit', '--no-fund', '--prefix', root, lib], { stdio: 'pipe', timeout: 120000 });
      } catch (e) {
        lines.push({ lib, class: 'probe_error', version: null, detail: 'install failed: ' + String(e.message).slice(0, 200) });
        continue;
      }
    }
    lines.push(await probeOne(root, lib));
  }
  fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true });
  fs.writeFileSync(OUT, lines.map((l) => JSON.stringify({ ...l, run_utc: new Date().toISOString() })).join('\n') + '\n');
  for (const l of lines) console.log(l.lib.padEnd(26), (l.class || '').padEnd(15), l.version || '');
  if (own) fs.rmSync(root, { recursive: true, force: true });
})();
