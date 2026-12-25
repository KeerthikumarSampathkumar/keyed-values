#!/usr/bin/env node
// SENSITIVITY VARIANT of stage2_callsites.js, written AFTER the pre-registered Stage 2 result was seen (see Addendum 2).
// Stage 2 of the JavaScript key-omission scan (plan v1.0): call-site search.
//
// Usage:
//   node stage2_callsites.js --candidates stage1_candidates.jsonl --probe stage0_probe.jsonl --out DIR [--cap 400]
//       fetches each candidate's tarball with `npm pack` (no scripts), extracts, scans, deletes
//   node stage2_callsites.js --dir EXTRACTED_PACKAGE_DIR --name NAME --probe stage0_probe.jsonl --out DIR
//       scans one already-extracted directory (used for tests on made-up fixtures)
'use strict';
const fs = require('fs');
const path = require('path');
const os = require('os');
const { execFileSync } = require('child_process');
const parser = require('@babel/parser');
const traverse = require('@babel/traverse').default;

const LIBS = new Set([
  'lodash.memoize', 'memoizee', 'mem', 'p-memoize', 'fast-memoize', '@formatjs/fast-memoize',
  'nano-memoize', 'moize', 'memoize-one', 'micro-memoize', 'memoizerific',
]);
// Options that choose the cache key (plan: resolver, getKey, cacheKey, normalizer or key option).
const KEY_OPTIONS = new Set(['resolver', 'getKey', 'cacheKey', 'normalizer', 'serializer', 'transformArgs', 'key']);
const EXCLUDE_DIRS = new Set(['node_modules', 'test', 'tests', '__tests__', 'spec', 'specs']);
const EXT = new Set(['.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx']);
const MAX_BYTES = 30 * 1024 * 1024;

function arg(name, dflt) { const i = process.argv.indexOf(name); return i === -1 ? dflt : process.argv[i + 1]; }

function readProbe(file) {
  const cls = {};
  for (const line of fs.readFileSync(file, 'utf8').split('\n').filter(Boolean)) {
    const r = JSON.parse(line); cls[r.lib] = r.class;
  }
  return cls;
}

function walk(dir, out = []) {
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, ent.name);
    if (ent.isDirectory()) { if (!EXCLUDE_DIRS.has(ent.name)) walk(p, out); continue; }
    const ext = path.extname(ent.name);
    if (!EXT.has(ext)) continue;
    if (/\.d\.ts$/.test(ent.name) || /\.min\.js$/.test(ent.name)) continue;
    if (/\.(test|spec)\.[a-z]+$/.test(ent.name)) continue;
    out.push(p);
  }
  return out;
}

function parse(code, file) {
  const isTs = /\.tsx?$/.test(file);
  const tries = isTs ? [['jsx', 'typescript'], ['typescript']] : [['jsx'], ['jsx', 'flow'], ['jsx', 'typescript']]; // SENSITIVITY: flow tried before typescript
  for (const plugins of tries) {
    try { return parser.parse(code, { sourceType: 'unambiguous', plugins, errorRecovery: true, allowReturnOutsideFunction: true }); } catch (e) { /* try next */ }
  }
  return null;
}

function snippet(code, node, max = 300) { return code.slice(node.start, Math.min(node.end, node.start + max)); }

function scanFile(code, file, probe, pkgName) {
  const ast = parse(code, file);
  if (!ast) return { sites: [], parse_error: true };
  const binds = new Map(); // local identifier name -> lib
  const mark = (name, lib) => { if (name) binds.set(name, lib); };

  traverse(ast, {
    ImportDeclaration(p) {
      const lib = p.node.source.value;
      if (!LIBS.has(lib)) return;
      for (const s of p.node.specifiers) mark(s.local.name, lib);
    },
    VariableDeclarator(p) {
      const init = p.node.init;
      if (!init) return;
      let call = init;
      if (call.type === 'MemberExpression') call = call.object; // require('x').default
      // SENSITIVITY: unwrap __importDefault(require('x')) / __importStar(require('x')) / tslib_1.__importDefault(...)
      if (call.type === 'CallExpression' && call.arguments.length === 1 && call.arguments[0].type === 'CallExpression') {
        const c = call.callee, nm = c.type === 'Identifier' ? c.name : (c.type === 'MemberExpression' && c.property.name);
        if (nm === '__importDefault' || nm === '__importStar') call = call.arguments[0];
      }
      if (call.type === 'CallExpression' && call.callee.type === 'Identifier' && call.callee.name === 'require'
          && call.arguments[0] && call.arguments[0].type === 'StringLiteral' && LIBS.has(call.arguments[0].value)) {
        const lib = call.arguments[0].value;
        const id = p.node.id;
        if (id.type === 'Identifier') mark(id.name, lib);
        else if (id.type === 'ObjectPattern') for (const prop of id.properties) {
          if (prop.type === 'ObjectProperty' && prop.value.type === 'Identifier') mark(prop.value.name, lib);
        }
      }
    },
  });
  if (binds.size === 0) return { sites: [], parse_error: false, bound: false };

  const sites = [];
  traverse(ast, {
    CallExpression(p) {
      let callee = p.node.callee, form = 'direct', lib = null, wrappedCall = p.node;
      // SENSITIVITY: (0, X.default)(...) as emitted by the TypeScript compiler
      if (callee.type === 'SequenceExpression' && callee.expressions.length === 2) callee = callee.expressions[1];
      if (callee.type === 'MemberExpression' && callee.object.type === 'Identifier' && binds.has(callee.object.name)
          && callee.property.type === 'Identifier' && (callee.property.name === 'default' || callee.property.name === 'memoize')) {
        lib = binds.get(callee.object.name);
      } else if (callee.type === 'Identifier' && binds.has(callee.name)) {
        lib = binds.get(callee.name);
        // inner call of the curried form memoizerific(50)(fn): the outer call is the site, not this one
        if (lib === 'memoizerific' && p.parent.type === 'CallExpression' && p.parent.callee === p.node) return;
      } else if (callee.type === 'CallExpression' && callee.callee.type === 'Identifier' && binds.get(callee.callee.name) === 'memoizerific') {
        lib = 'memoizerific'; form = 'curried';
      }
      if (!lib) return;
      const line = p.node.loc ? p.node.loc.start.line : null;
      const args = p.node.arguments;
      const fnArg = args[0];
      const opt = args[1];
      let custom = false, customText = null;
      if (form === 'direct' && opt) {
        if (opt.type === 'ObjectExpression') {
          for (const prop of opt.properties) {
            const key = prop.key && (prop.key.name || prop.key.value);
            if (key && KEY_OPTIONS.has(key)) { custom = true; customText = snippet(code, prop); }
          }
        } else if (lib === 'lodash.memoize') { custom = true; customText = snippet(code, opt); } // resolver passed positionally
      }
      const site = { package: pkgName, file, line, lib, lib_class: probe[lib] || 'unknown', form };

      // resolve the wrapped function
      let fnPath = null;
      if (fnArg) {
        if (fnArg.type === 'ArrowFunctionExpression' || fnArg.type === 'FunctionExpression') fnPath = p.get('arguments.0');
        else if (fnArg.type === 'Identifier') {
          const b = p.scope.getBinding(fnArg.name);
          if (b && b.path.isFunctionDeclaration()) fnPath = b.path;
          else if (b && b.path.isVariableDeclarator() && b.path.node.init &&
                   (b.path.node.init.type === 'ArrowFunctionExpression' || b.path.node.init.type === 'FunctionExpression')) fnPath = b.path.get('init');
        }
      }
      if (custom) {
        site.class = 'custom_key';
        site.key_text = customText;
        if (fnPath) fillParams(site, fnPath, code);
        sites.push(site); return;
      }
      if (!fnPath) { site.class = 'unresolved'; site.wrapped = fnArg ? snippet(code, fnArg, 120) : null; sites.push(site); return; }
      fillParams(site, fnPath, code);
      if (!site.multi) { site.class = 'single_param'; sites.push(site); return; }
      if (site.lib_class === 'first_arg_only') site.class = 'default_multiparam';
      else if (site.lib_class === 'all_args') site.class = 'all_args_default';
      else site.class = 'default_not_examined';
      sites.push(site);
    },
  });
  return { sites, parse_error: false, bound: true };
}

function fillParams(site, fnPath, code) {
  const node = fnPath.node;
  const params = node.params.filter((x) => !(x.type === 'Identifier' && x.name === 'this'));
  let usesArguments = false;
  fnPath.traverse({ Identifier(q) { if (q.node.name === 'arguments' && q.isReferencedIdentifier()) usesArguments = true; } });
  const hasRest = params.some((x) => x.type === 'RestElement');
  site.params = params.map((x) => (x.type === 'Identifier' ? x.name : x.type));
  site.multi = params.length >= 2 || hasRest || usesArguments;
  site.uses_arguments = usesArguments;
  site.used_params = {};
  for (const x of params) {
    if (x.type === 'Identifier') {
      const b = fnPath.scope.getBinding(x.name);
      site.used_params[x.name] = !!(b && b.referenced);
    }
  }
  site.fn_start_line = node.loc ? node.loc.start.line : null;
}

function scanDir(dir, name, probe) {
  const files = walk(dir);
  const sites = []; let parseErrors = 0, boundFiles = 0;
  for (const f of files) {
    let code; try { code = fs.readFileSync(f, 'utf8'); } catch (e) { continue; }
    if (!/memoiz|mem\b|moize|require\(|from ['"]/.test(code)) continue; // cheap pre-filter on text
    const r = scanFile(code, path.relative(dir, f), probe, name);
    if (r.parse_error) parseErrors++;
    if (r.bound) boundFiles++;
    sites.push(...r.sites);
  }
  return { files: files.length, parseErrors, boundFiles, sites };
}

(async () => {
  const probe = readProbe(arg('--probe'));
  const OUT = arg('--out', '.');
  fs.mkdirSync(OUT, { recursive: true });
  const siteLog = [], pkgLog = [];
  const oneDir = arg('--dir', null);
  if (oneDir) {
    const name = arg('--name', path.basename(oneDir));
    const r = scanDir(oneDir, name, probe);
    siteLog.push(...r.sites);
    pkgLog.push({ package: name, status: 'scanned', files: r.files, parse_errors: r.parseErrors, sites: r.sites.length, result: r.sites.length ? 'sites_found' : 'no_pattern' });
  } else {
    const cap = parseInt(arg('--cap', '400'), 10);
    const cands = fs.readFileSync(arg('--candidates'), 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)).slice(0, cap);
    for (const c of cands) {
      const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'kv-js-pack-'));
      const row = { package: c.name, rank: c.rank, version: c.version, status: null };
      try {
        let out;
        try {
          out = execFileSync('npm', ['pack', `${c.name}@${c.version}`, '--pack-destination', tmp, '--ignore-scripts', '--json'], { stdio: ['ignore', 'pipe', 'pipe'], timeout: 180000 }).toString();
        } catch (e) { row.status = 'pack_error'; row.reason = String(e.message).slice(0, 200); pkgLog.push(row); continue; }
        const files = fs.readdirSync(tmp).filter((f) => f.endsWith('.tgz'));
        if (!files.length) { row.status = 'pack_error'; row.reason = 'no tarball'; pkgLog.push(row); continue; }
        const tarPath = path.join(tmp, files[0]);
        if (fs.statSync(tarPath).size > MAX_BYTES) { row.status = 'too_large'; pkgLog.push(row); continue; }
        const ex = path.join(tmp, 'x'); fs.mkdirSync(ex);
        execFileSync('tar', ['-xzf', tarPath, '-C', ex], { stdio: 'pipe' });
        const r = scanDir(path.join(ex, 'package'), c.name, probe);
        siteLog.push(...r.sites);
        Object.assign(row, { status: 'scanned', files: r.files, parse_errors: r.parseErrors, sites: r.sites.length, result: r.sites.length ? 'sites_found' : 'no_pattern' });
        pkgLog.push(row);
      } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
    }
  }
  fs.writeFileSync(path.join(OUT, 'stage2_sites.jsonl'), siteLog.map((s) => JSON.stringify(s)).join('\n') + (siteLog.length ? '\n' : ''));
  fs.writeFileSync(path.join(OUT, 'stage2_packages.jsonl'), pkgLog.map((s) => JSON.stringify(s)).join('\n') + '\n');
  const by = {}; for (const s of siteLog) by[s.class] = (by[s.class] || 0) + 1;
  const summary = { run_utc: new Date().toISOString(), packages: pkgLog.length, sites: siteLog.length, by_class: by,
    pkg_status: pkgLog.reduce((a, r) => { const k = r.status === 'scanned' ? r.result : r.status; a[k] = (a[k] || 0) + 1; return a; }, {}) };
  fs.writeFileSync(path.join(OUT, 'stage2_summary.json'), JSON.stringify(summary, null, 2) + '\n');
  console.log(JSON.stringify(summary, null, 2));
})();
