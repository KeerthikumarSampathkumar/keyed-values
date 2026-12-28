'use strict';
// Rule R1 (see RULE.md). analyze(text, filename) -> {ok, flags}
const ts = require('typescript');

const CACHE_RE = /cache|memo|lru|store/i;
const METHODS = new Set(['get', 'has', 'peek', 'match', 'set']);
const ROOTS = new Set(['req', 'request', 'ctx', 'context', 'event', 'c']);
const SEGS = new Set(['headers', 'query', 'searchParams', 'cookies', 'params', 'user', 'session', 'body']);

function isFn(n) {
  return ts.isFunctionDeclaration(n) || ts.isFunctionExpression(n) || ts.isArrowFunction(n) ||
    ts.isMethodDeclaration(n) || ts.isConstructorDeclaration(n) ||
    ts.isGetAccessorDeclaration(n) || ts.isSetAccessorDeclaration(n);
}

function chainOf(n) {
  if (!n) return null;
  if (ts.isParenthesizedExpression(n) || ts.isNonNullExpression(n) || ts.isAsExpression(n) ||
      (ts.isTypeAssertionExpression && ts.isTypeAssertionExpression(n)) ||
      (ts.isSatisfiesExpression && ts.isSatisfiesExpression(n))) return chainOf(n.expression);
  if (ts.isIdentifier(n)) return n.text === 'undefined' ? null : n.text;
  if (n.kind === ts.SyntaxKind.ThisKeyword) return 'this';
  if (ts.isPropertyAccessExpression(n)) {
    const base = chainOf(n.expression);
    return base === null ? null : base + '.' + n.name.text;
  }
  if (ts.isElementAccessExpression(n)) {
    const base = chainOf(n.expression);
    if (base === null) return null;
    const a = n.argumentExpression;
    if (a && (ts.isStringLiteral(a) || ts.isNoSubstitutionTemplateLiteral(a))) return base + '.' + a.text;
    return base;
  }
  return null;
}

// collect maximal chains under node; skipFns: do not enter nested functions
function collect(node, out, skipFns, isRoot) {
  function visit(n, top) {
    if (!top && skipFns && isFn(n)) return;
    if (ts.isIdentifier(n) || ts.isPropertyAccessExpression(n) || ts.isElementAccessExpression(n) ||
        n.kind === ts.SyntaxKind.ThisKeyword) {
      const c = chainOf(n);
      if (c !== null) {
        out.add(c);
        if (ts.isElementAccessExpression(n)) {
          // visit computed index expression and any inner element-access indexes
          let cur = n;
          while (cur) {
            if (ts.isElementAccessExpression(cur)) {
              const a = cur.argumentExpression;
              if (a && !(ts.isStringLiteral(a) || ts.isNoSubstitutionTemplateLiteral(a))) visit(a, false);
              cur = cur.expression;
            } else if (ts.isPropertyAccessExpression(cur) || ts.isParenthesizedExpression(cur) ||
                       ts.isNonNullExpression(cur) || ts.isAsExpression(cur)) {
              cur = cur.expression;
            } else break;
          }
        }
        return;
      }
      if (ts.isIdentifier(n)) return;
    }
    ts.forEachChild(n, (ch) => visit(ch, false));
  }
  visit(node, isRoot !== false);
}

function isRequestDerived(chain) {
  const segs = chain.split('.');
  return ROOTS.has(segs[0]) || segs.some((s) => SEGS.has(s));
}

function covered(r, keys) {
  for (const k of keys) {
    if (k === r || r.startsWith(k + '.') || k.startsWith(r + '.')) return true;
  }
  return false;
}

function fnName(n) {
  if (n.name && n.name.text) return n.name.text;
  if (n.name && ts.isComputedPropertyName && n.name && n.name.getText) { try { return n.name.getText(); } catch (e) {} }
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
    for (const el of pat.elements) {
      if (ts.isBindingElement(el)) bindingNames(el.name, out);
    }
  }
}

function analyzeFunction(fn, sf) {
  const body = fn.body;
  if (!body) return null;
  const lookups = [];
  const assigns = new Map(); // name -> [initializer nodes]
  function add(name, node) {
    if (!assigns.has(name)) assigns.set(name, []);
    assigns.get(name).push(node);
  }
  function walk(n) {
    if (isFn(n)) return;
    if (ts.isVariableDeclaration(n) && n.initializer) {
      const names = [];
      bindingNames(n.name, names);
      for (const nm of names) add(nm, n.initializer);
    }
    if (ts.isBinaryExpression(n) && n.operatorToken.kind === ts.SyntaxKind.EqualsToken && ts.isIdentifier(n.left)) {
      add(n.left.text, n.right);
    }
    if (ts.isCallExpression(n) && ts.isPropertyAccessExpression(n.expression) &&
        METHODS.has(n.expression.name.text) && CACHE_RE.test(n.expression.expression.getText(sf)) && n.arguments.length >= 1) {
      lookups.push({ node: n, key: n.arguments[0] });
    }
    if (ts.isElementAccessExpression(n) && CACHE_RE.test(n.expression.getText(sf)) && n.argumentExpression) {
      lookups.push({ node: n, key: n.argumentExpression });
    }
    ts.forEachChild(n, walk);
  }
  walk(body);
  if (!lookups.length) return null;
  const reads = new Set();
  const all = new Set();
  collect(body, all, true, true);
  for (const c of all) if (isRequestDerived(c)) reads.add(c);
  lookups.sort((a, b) => a.node.getStart(sf) - b.node.getStart(sf));
  for (const lk of lookups) {
    const keys = new Set();
    collect(lk.key, keys, false, true);
    for (const k of [...keys]) {
      if (!k.includes('.') && assigns.has(k)) {
        for (const init of assigns.get(k)) collect(init, keys, false, true);
      }
    }
    const missing = [...reads].filter((r) => !covered(r, keys)).sort();
    if (missing.length) {
      const pos = sf.getLineAndCharacterOfPosition(lk.node.getStart(sf));
      return {
        fn: fnName(fn),
        line: pos.line + 1,
        key: lk.key.getText(sf).replace(/\s+/g, ' ').slice(0, 200),
        missing,
      };
    }
  }
  return null;
}

function kindFor(filename) {
  const f = filename.toLowerCase();
  if (f.endsWith('.tsx')) return ts.ScriptKind.TSX;
  if (f.endsWith('.ts') || f.endsWith('.mts') || f.endsWith('.cts')) return ts.ScriptKind.TS;
  if (f.endsWith('.jsx')) return ts.ScriptKind.JSX;
  return ts.ScriptKind.JS;
}

function analyze(text, filename) {
  let sf;
  try {
    sf = ts.createSourceFile(filename, text, ts.ScriptTarget.Latest, true, kindFor(filename));
  } catch (e) {
    return { ok: false, reason: 'exception', flags: [] };
  }
  if (sf.parseDiagnostics && sf.parseDiagnostics.length) {
    return { ok: false, reason: 'syntax', flags: [] };
  }
  const flags = [];
  (function visit(n) {
    if (isFn(n)) {
      const f = analyzeFunction(n, sf);
      if (f) flags.push(f);
    }
    ts.forEachChild(n, visit);
  })(sf);
  flags.sort((a, b) => a.line - b.line || a.fn.localeCompare(b.fn));
  return { ok: true, flags };
}

module.exports = { analyze, chainOf, isRequestDerived, covered };

if (require.main === module) {
  const fs = require('fs');
  const f = process.argv[2];
  console.log(JSON.stringify(analyze(fs.readFileSync(f, 'utf8'), f), null, 1));
}
