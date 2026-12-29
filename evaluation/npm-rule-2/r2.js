'use strict';
// Rule R2 (see RULE2.md). analyzePackage(files, readText) -> {status, flags}
//   files: array of package-relative paths already filtered as analysable
//   readText(rel): file text (string) or null
// Flags: {file, fn, line, key, missing[], kind ('local'|'caller'), via}
const ts = require('typescript');
const path = require('path');

const CACHE_RE = /cache|memo|lru|store/i;
const METHODS = new Set(['get', 'has', 'peek', 'match', 'set']);
const ROOTS = new Set(['req', 'request', 'ctx', 'context', 'event', 'c']);
const SEGS = new Set(['headers', 'query', 'searchParams', 'cookies', 'params', 'user', 'session', 'body']);
const GETTERS = new Set(['get', 'header', 'getHeader', 'getAll', 'has', 'param', 'query', 'cookie', 'getCookie']);
const EXTS = ['.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx', '.mts', '.cts'];
const MAX_DEPTH = 3;      // call levels followed
const MAX_CALLEES = 3;    // candidates kept per call
const MAX_SITES = 8;      // call sites of one function examined
const LRU_FILES = 150;

function isFn(n) {
  return ts.isFunctionDeclaration(n) || ts.isFunctionExpression(n) || ts.isArrowFunction(n) ||
    ts.isMethodDeclaration(n) || ts.isConstructorDeclaration(n) ||
    ts.isGetAccessorDeclaration(n) || ts.isSetAccessorDeclaration(n);
}
function strip(n) {
  while (n && (ts.isParenthesizedExpression(n) || ts.isNonNullExpression(n) || ts.isAsExpression(n) ||
    (ts.isSatisfiesExpression && ts.isSatisfiesExpression(n)) ||
    (ts.isTypeAssertionExpression && ts.isTypeAssertionExpression(n)))) n = n.expression;
  return n;
}
function chainOf(n) {
  n = strip(n);
  if (!n) return null;
  if (ts.isIdentifier(n)) return n.text === 'undefined' ? null : n.text;
  if (n.kind === ts.SyntaxKind.ThisKeyword) return 'this';
  if (ts.isPropertyAccessExpression(n)) {
    const b = chainOf(n.expression);
    return b === null ? null : b + '.' + n.name.text;
  }
  if (ts.isElementAccessExpression(n)) {
    const b = chainOf(n.expression);
    if (b === null) return null;
    const a = n.argumentExpression;
    if (a && (ts.isStringLiteral(a) || ts.isNoSubstitutionTemplateLiteral(a))) return b + '.' + a.text;
    return b;
  }
  return null;
}
function isRequestDerived(chain) {
  const segs = chain.split(/[.:]/);
  return ROOTS.has(segs[0]) || segs.some((s) => SEGS.has(s));
}
function covered(r, keys) {
  for (const k of keys) {
    if (k === r || r.startsWith(k + '.') || r.startsWith(k + ':') || k.startsWith(r + '.') || k.startsWith(r + ':')) return true;
  }
  return false;
}
// maximal chains under node; header-style getters with a string literal give chain:literal
function collect(node, out, skipFns, skip) {
  function visit(n, top) {
    if (skip && skip.has(n)) return;
    if (!top && skipFns && isFn(n)) return;
    if (ts.isCallExpression(n)) {
      const callee = strip(n.expression);
      const cc = callee ? chainOf(callee) : null;
      const a0 = n.arguments[0];
      if (cc && ts.isPropertyAccessExpression(callee) && GETTERS.has(callee.name.text) && isRequestDerived(cc) &&
          a0 && (ts.isStringLiteral(a0) || ts.isNoSubstitutionTemplateLiteral(a0))) {
        out.add(cc + ':' + a0.text.toLowerCase());
        for (let i = 1; i < n.arguments.length; i++) visit(n.arguments[i], false);
        return;
      }
    }
    if (ts.isIdentifier(n) || ts.isPropertyAccessExpression(n) || ts.isElementAccessExpression(n) ||
        n.kind === ts.SyntaxKind.ThisKeyword) {
      const c = chainOf(n);
      if (c !== null) {
        out.add(c);
        if (ts.isElementAccessExpression(n)) {
          let cur = n;
          while (cur) {
            if (ts.isElementAccessExpression(cur)) {
              const a = cur.argumentExpression;
              if (a && !(ts.isStringLiteral(a) || ts.isNoSubstitutionTemplateLiteral(a))) visit(a, false);
              cur = cur.expression;
            } else if (ts.isPropertyAccessExpression(cur) || ts.isParenthesizedExpression(cur) ||
                       ts.isNonNullExpression(cur) || ts.isAsExpression(cur)) cur = cur.expression;
            else break;
          }
        }
        return;
      }
      if (ts.isIdentifier(n)) return;
    }
    ts.forEachChild(n, (ch) => visit(ch, false));
  }
  visit(node, true);
}
function fnName(n) {
  if (n.name && n.name.text) return n.name.text;
  if (n.name && n.name.getText) { try { return n.name.getText(); } catch (e) { /* ignore */ } }
  const p = n.parent;
  if (p) {
    if (ts.isVariableDeclaration(p) && ts.isIdentifier(p.name)) return p.name.text;
    if ((ts.isPropertyAssignment(p) || ts.isPropertyDeclaration(p)) && p.name && p.name.getText) return p.name.getText();
    if (ts.isBinaryExpression(p) && p.operatorToken.kind === ts.SyntaxKind.EqualsToken) return p.left.getText().slice(0, 80);
  }
  return '<anonymous>';
}
function bindingNames(pat, out) {
  if (ts.isIdentifier(pat)) { out.push(pat.text); return; }
  if (ts.isObjectBindingPattern(pat) || ts.isArrayBindingPattern(pat)) {
    for (const el of pat.elements) if (ts.isBindingElement(el)) bindingNames(el.name, out);
  }
}
function kindFor(filename) {
  const f = filename.toLowerCase();
  if (f.endsWith('.tsx')) return ts.ScriptKind.TSX;
  if (f.endsWith('.ts') || f.endsWith('.mts') || f.endsWith('.cts')) return ts.ScriptKind.TS;
  if (f.endsWith('.jsx')) return ts.ScriptKind.JSX;
  return ts.ScriptKind.JS;
}
// own-body walk: callback for every node, not entering nested functions
function walkOwn(body, cb) {
  (function w(n) { if (isFn(n)) return; cb(n); ts.forEachChild(n, w); })(body);
}
function scopeOf(fn, sf) {
  const assigns = new Map(); const lookups = []; const returns = []; const calls = [];
  const add = (nm, node) => { if (!assigns.has(nm)) assigns.set(nm, []); assigns.get(nm).push(node); };
  if (fn.body) {
    if (!ts.isBlock(fn.body)) returns.push(fn.body);
    walkOwn(fn.body, (n) => {
      if (ts.isVariableDeclaration(n) && n.initializer) { const names = []; bindingNames(n.name, names); for (const nm of names) add(nm, n.initializer); }
      if (ts.isBinaryExpression(n) && n.operatorToken.kind === ts.SyntaxKind.EqualsToken && ts.isIdentifier(n.left)) add(n.left.text, n.right);
      if (ts.isReturnStatement(n) && n.expression) returns.push(n.expression);
      if (ts.isCallExpression(n)) {
        calls.push(n);
        if (ts.isPropertyAccessExpression(n.expression) && METHODS.has(n.expression.name.text) &&
            CACHE_RE.test(n.expression.expression.getText(sf)) && n.arguments.length >= 1) lookups.push({ node: n, key: n.arguments[0] });
      }
      if (ts.isElementAccessExpression(n) && CACHE_RE.test(n.expression.getText(sf)) && n.argumentExpression) lookups.push({ node: n, key: n.argumentExpression });
    });
  }
  lookups.sort((a, b) => a.node.getStart(sf) - b.node.getStart(sf));
  const params = fn.parameters.map((p) => (ts.isIdentifier(p.name) ? p.name.text : null));
  return { assigns, lookups, returns, calls, params };
}

function analyzePackage(files, readText) {
  const fileSet = new Set(files);
  const status = new Map();
  const idx = new Map();   // rel -> {byName: Map name->[{file,pos,hasLookup}], imports: Map, defaults: []}
  const lru = new Map();   // rel -> parsed
  const lookupFns = new Map(); // name -> [{file,pos}]

  function parse(rel) {
    if (lru.has(rel)) { const v = lru.get(rel); lru.delete(rel); lru.set(rel, v); return v; }
    const text = readText(rel);
    let sf = null;
    if (text !== null && text !== undefined) {
      try { sf = ts.createSourceFile(rel, text, ts.ScriptTarget.Latest, true, kindFor(rel)); } catch (e) { sf = null; }
    }
    if (!sf || (sf.parseDiagnostics && sf.parseDiagnostics.length)) return null;
    const fns = []; const byPos = new Map();
    (function v(n) {
      if (isFn(n)) { const e = { node: n, pos: n.getStart(sf), name: fnName(n), scope: null }; fns.push(e); byPos.set(e.pos, e); }
      ts.forEachChild(n, v);
    })(sf);
    const entry = { sf, fns, byPos, rel };
    lru.set(rel, entry);
    if (lru.size > LRU_FILES) lru.delete(lru.keys().next().value);
    return entry;
  }
  function scope(entry, e) { if (!e.scope) e.scope = scopeOf(e.node, entry.sf); return e.scope; }

  function resolveSpec(from, spec) {
    if (!spec.startsWith('.')) return null;
    const base = path.posix.normalize(path.posix.join(path.posix.dirname(from), spec));
    const cands = [base];
    const m = /\.(js|mjs|cjs|jsx|ts|tsx|mts|cts)$/i.exec(base);
    const stem = m ? base.slice(0, -m[0].length) : base;
    for (const x of EXTS) cands.push(stem + x);
    for (const x of EXTS) cands.push(base + '/index' + x);
    for (const c of cands) if (fileSet.has(c)) return c;
    return null;
  }

  // pass A: index every file
  for (const rel of files) {
    const p = parse(rel);
    if (!p) { status.set(rel, text0(rel) === null ? 'unreadable' : 'syntax'); continue; }
    status.set(rel, 'ok');
    const byName = new Map(); const imports = new Map(); const defaults = [];
    for (const e of p.fns) {
      const sc = scope(p, e);
      const rec = { file: rel, pos: e.pos, hasLookup: sc.lookups.length > 0 };
      if (!byName.has(e.name)) byName.set(e.name, []);
      byName.get(e.name).push(rec);
      if (rec.hasLookup) { if (!lookupFns.has(e.name)) lookupFns.set(e.name, []); lookupFns.get(e.name).push({ file: rel, pos: e.pos }); }
    }
    (function v(n) {
      if (ts.isImportDeclaration(n) && ts.isStringLiteral(n.moduleSpecifier) && n.importClause) {
        const spec = n.moduleSpecifier.text; const ic = n.importClause;
        if (ic.name) imports.set(ic.name.text, { spec, name: 'default' });
        if (ic.namedBindings) {
          if (ts.isNamespaceImport(ic.namedBindings)) imports.set(ic.namedBindings.name.text, { spec, name: '*' });
          else for (const el of ic.namedBindings.elements) imports.set(el.name.text, { spec, name: (el.propertyName || el.name).text });
        }
      }
      if (ts.isVariableDeclaration(n) && n.initializer) {
        let init = strip(n.initializer); let member = null;
        if (ts.isPropertyAccessExpression(init)) { member = init.name.text; init = strip(init.expression); }
        if (ts.isCallExpression(init) && ts.isIdentifier(init.expression) && init.expression.text === 'require' &&
            init.arguments.length === 1 && ts.isStringLiteral(init.arguments[0])) {
          const spec = init.arguments[0].text;
          if (ts.isIdentifier(n.name)) imports.set(n.name.text, { spec, name: member || '*' });
          else if (ts.isObjectBindingPattern(n.name) && !member) {
            for (const el of n.name.elements) if (ts.isIdentifier(el.name)) imports.set(el.name.text, { spec, name: (el.propertyName && el.propertyName.text) || el.name.text });
          }
        }
      }
      if (ts.isExportAssignment(n) || (ts.isBinaryExpression(n) && n.operatorToken.kind === ts.SyntaxKind.EqualsToken &&
          n.left.getText(p.sf) === 'module.exports')) {
        const ex = strip(ts.isExportAssignment(n) ? n.expression : n.right);
        if (ts.isIdentifier(ex)) defaults.push({ name: ex.text });
        else if (isFn(ex)) defaults.push({ pos: ex.getStart(p.sf) });
      }
      if (ts.isFunctionDeclaration(n) && n.modifiers && n.modifiers.some((m) => m.kind === ts.SyntaxKind.DefaultKeyword) && n.name) defaults.push({ name: n.name.text });
      ts.forEachChild(n, v);
    })(p.sf);
    idx.set(rel, { byName, imports, defaults });
  }
  function text0(rel) { try { return readText(rel); } catch (e) { return null; } }

  // resolve the callee candidates of a call expression: [{file,pos}]
  function resolve(call, rel) {
    const me = idx.get(rel); if (!me) return [];
    const callee = strip(call.expression); if (!callee) return [];
    let out = [];
    const take = (file, name) => { const t = idx.get(file); if (t && t.byName.has(name)) out = out.concat(t.byName.get(name)); };
    if (ts.isIdentifier(callee)) {
      const n = callee.text;
      if (me.byName.has(n)) out = out.concat(me.byName.get(n));
      else if (me.imports.has(n)) {
        const imp = me.imports.get(n); const target = resolveSpec(rel, imp.spec);
        if (target) {
          if (imp.name === 'default' || imp.name === '*') {
            take(target, n);
            const t = idx.get(target);
            if (t) for (const d of t.defaults) { if (d.name) take(target, d.name); else out.push({ file: target, pos: d.pos }); }
          } else take(target, imp.name);
        }
      }
    } else if (ts.isPropertyAccessExpression(callee)) {
      const name = callee.name.text; const b = strip(callee.expression);
      if (b && ts.isIdentifier(b) && me.imports.has(b.text)) {
        const imp = me.imports.get(b.text); const target = resolveSpec(rel, imp.spec);
        if (target) take(target, name);
      } else take(rel, name);
    }
    const seen = new Set(); const uniq = [];
    for (const o of out) { const k = o.file + ':' + o.pos; if (!seen.has(k)) { seen.add(k); uniq.push({ file: o.file, pos: o.pos }); } }
    uniq.sort((a, b) => (a.file < b.file ? -1 : a.file > b.file ? 1 : a.pos - b.pos));
    return uniq.slice(0, MAX_CALLEES);
  }

  // pass B: reverse call index, in three rounds: callers of functions with a cache lookup, then their callers, then theirs
  const callers = new Map(); // 'file:pos' -> [{file,pos(caller fn),callPos}]
  let frontier = lookupFns;  // name -> [{file,pos}]
  for (let round = 0; round < MAX_DEPTH && frontier.size; round++) {
    const next = new Map();
    for (const rel of files) {
      if (status.get(rel) !== 'ok') continue;
      const p = parse(rel); if (!p) continue;
      for (const e of p.fns) {
        const sc = scope(p, e);
        for (const call of sc.calls) {
          const callee = strip(call.expression);
          const nm = callee && (ts.isIdentifier(callee) ? callee.text : ts.isPropertyAccessExpression(callee) ? callee.name.text : null);
          if (!nm || !frontier.has(nm)) continue;
          for (const t of resolve(call, rel)) {
            if (!frontier.get(nm).some((x) => x.file === t.file && x.pos === t.pos)) continue;
            const k = t.file + ':' + t.pos;
            if (!callers.has(k)) callers.set(k, []);
            callers.get(k).push({ file: rel, pos: e.pos, callPos: call.getStart(p.sf) });
            if (!next.has(e.name)) next.set(e.name, []);
            if (!next.get(e.name).some((x) => x.file === rel && x.pos === e.pos)) next.get(e.name).push({ file: rel, pos: e.pos });
          }
        }
      }
    }
    frontier = next;
  }

  function renameChain(c, map) {
    const i = c.search(/[.:]/);
    const head = i < 0 ? c : c.slice(0, i); const rest = i < 0 ? '' : c.slice(i);
    return map.has(head) ? map.get(head) + rest : c;
  }
  // chains that feed expression `expr` in function entry e of file rel
  function keyInputs(expr, rel, e, depth, stack, argMap) {
    const p = parse(rel); const sc = scope(p, e);
    const out = new Set(); const handled = [];   // handled: {call, targets}
    function gather(x) {
      const skip = new Set(); const calls = [];
      (function v(n) { if (isFn(n) && n !== x) return; if (ts.isCallExpression(n)) calls.push(n); ts.forEachChild(n, v); })(x);
      if (depth < MAX_DEPTH) {
        for (const call of calls) {
          const targets = [];
          for (const t of resolve(call, rel)) {
            if (stack.has(t.file + ':' + t.pos)) continue;
            const tp = parse(t.file); if (!tp) continue;
            const te = tp.byPos.get(t.pos); if (!te) continue;
            targets.push({ t, te });
          }
          if (targets.length) {
            handled.push({ call, targets });
            // arguments are replaced by what the helper returns; arguments the helper cannot map are kept as inputs
            for (const a of call.arguments) skip.add(a);
          }
        }
      }
      collect(x, out, false, skip);
    }
    gather(expr);
    for (const k of [...out]) {
      if (!k.includes('.') && !k.includes(':') && sc.assigns.has(k)) for (const init of sc.assigns.get(k)) gather(init);
    }
    for (const { call, targets } of handled) {
      for (const { t, te } of targets) {
        const key = t.file + ':' + t.pos;
        const tsc = scope(parse(t.file), te);
        const map = new Map();
        call.arguments.forEach((a, i) => {
          const pn = tsc.params[i];
          const ac = chainOf(a);
          if (pn && ac !== null) map.set(pn, ac);
          else collect(a, out, false);   // no parameter to map to, or not a plain chain: keep its chains as inputs
        });
        const st2 = new Set(stack); st2.add(key);
        for (const r of tsc.returns) {
          for (const c of keyInputs(r, t.file, te, depth + 1, st2, null)) out.add(renameChain(c, map));
        }
      }
    }
    if (argMap) { for (const c of [...out]) out.add(renameChain(c, argMap)); }
    return out;
  }
  function readsOf(rel, e) {
    const p = parse(rel); const all = new Set();
    if (e.node.body) collect(e.node.body, all, true);
    return [...all].filter(isRequestDerived);
  }
  function missingOf(reads, keys) { return reads.filter((r) => !covered(r, keys)).sort(); }

  function checkUp(rel, e, lk, keys, depth, stack) {
    const sites = (callers.get(rel + ':' + e.pos) || []).slice(0, MAX_SITES);
    for (const s of sites) {
      const cp = parse(s.file); if (!cp) continue;
      const ce = cp.byPos.get(s.pos); if (!ce) continue;
      const sk = s.file + ':' + s.pos; if (stack.has(sk)) continue;
      let call = null;
      (function v(n) { if (call) return; if (isFn(n) && n !== ce.node) return; if (ts.isCallExpression(n) && n.getStart(cp.sf) === s.callPos) call = n; else ts.forEachChild(n, v); })(ce.node);
      if (!call) continue;
      const params = scope(parse(rel), e).params;
      const map = new Map(); const extra = new Set();
      params.forEach((pn, i) => {
        if (!pn || !call.arguments[i]) return;
        const ac = chainOf(call.arguments[i]);
        if (ac !== null) map.set(pn, ac);
        const a = call.arguments[i];
        if (ac === null) { for (const c of keyInputs(a, s.file, ce, 0, new Set(), null)) extra.add(c); }
        else if (ts.isIdentifier(strip(a)) && scope(cp, ce).assigns.has(ac)) {
          for (const c of keyInputs(a, s.file, ce, 0, new Set(), null)) if (c !== ac) extra.add(c);
        }
      });
      const keys2 = new Set([...keys].map((c) => renameChain(c, map)));
      for (const c of extra) keys2.add(c);
      const missing = missingOf(readsOf(s.file, ce), keys2);
      if (missing.length) {
        const pe = parse(rel); const pos = pe.sf.getLineAndCharacterOfPosition(lk.node.getStart(pe.sf));
        return { file: rel, fn: e.name, line: pos.line + 1, key: lk.key.getText(pe.sf).replace(/\s+/g, ' ').slice(0, 200), missing, kind: 'caller', via: ce.name + '@' + s.file };
      }
      if (depth < MAX_DEPTH - 1) {
        const sc2 = scope(cp, ce);
        const heads = new Set(sc2.params.filter(Boolean));
        if ([...keys2].some((c) => heads.has(c.split(/[.:]/)[0]))) {
          const st2 = new Set(stack); st2.add(sk);
          const r = checkUp(s.file, ce, lk, keys2, depth + 1, st2);
          if (r) { r.file = rel; r.fn = e.name; const pe = parse(rel); const pos = pe.sf.getLineAndCharacterOfPosition(lk.node.getStart(pe.sf)); r.line = pos.line + 1; r.key = lk.key.getText(pe.sf).replace(/\s+/g, ' ').slice(0, 200); return r; }
        }
      }
    }
    return null;
  }

  const flags = [];
  for (const rel of files) {
    if (status.get(rel) !== 'ok') continue;
    const p = parse(rel); if (!p) continue;
    for (const e of p.fns) {
      const sc = scope(p, e);
      if (!sc.lookups.length) continue;
      const reads = readsOf(rel, e);
      let flag = null; let paramKey = null;
      for (const lk of sc.lookups) {
        const keys = keyInputs(lk.key, rel, e, 0, new Set([rel + ':' + e.pos]), null);
        const missing = missingOf(reads, keys);
        if (missing.length) {
          const pos = p.sf.getLineAndCharacterOfPosition(lk.node.getStart(p.sf));
          flag = { file: rel, fn: e.name, line: pos.line + 1, key: lk.key.getText(p.sf).replace(/\s+/g, ' ').slice(0, 200), missing, kind: 'local', via: '' };
          break;
        }
        const heads = new Set(sc.params.filter(Boolean));
        if (!paramKey && [...keys].some((c) => heads.has(c.split(/[.:]/)[0]))) paramKey = { lk, keys };
      }
      if (!flag && paramKey) flag = checkUp(rel, e, paramKey.lk, paramKey.keys, 0, new Set([rel + ':' + e.pos]));
      if (flag) flags.push(flag);
    }
  }
  flags.sort((a, b) => (a.file < b.file ? -1 : a.file > b.file ? 1 : a.line - b.line || a.fn.localeCompare(b.fn)));
  return { status, flags };
}

// convenience for tests: analyse an object {rel: text}
function analyzeFiles(obj) {
  const files = Object.keys(obj).sort();
  return analyzePackage(files, (r) => (r in obj ? obj[r] : null));
}

module.exports = { analyzePackage, analyzeFiles, chainOf, isRequestDerived, covered };

if (require.main === module) {
  const fs = require('fs');
  const root = process.argv[2];
  const files = [];
  (function w(d, rel) { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const r = rel ? rel + '/' + e.name : e.name; if (e.isDirectory()) w(path.join(d, e.name), r); else if (/\.(js|mjs|cjs|jsx|ts|tsx|mts|cts)$/i.test(e.name)) files.push(r); } })(root, '');
  const res = analyzePackage(files.sort(), (r) => fs.readFileSync(path.join(root, r), 'utf8'));
  console.log(JSON.stringify(res.flags, null, 1));
}
