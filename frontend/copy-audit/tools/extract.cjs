const ts = require('/Users/chaitanya/funda-interiit/frontend/node_modules/typescript');
const fs = require('fs'), path = require('path');
const ROOT = '/Users/chaitanya/funda-interiit/frontend';
const entries = process.argv.slice(2).map(p => path.join(ROOT, p));
const seen = new Set(); const queue = [...entries];
function resolve(from, spec) {
  let base;
  if (spec.startsWith('@/')) base = path.join(ROOT, 'src', spec.slice(2));
  else if (spec.startsWith('.')) base = path.resolve(path.dirname(from), spec);
  else return null;
  for (const c of [base, base + '.tsx', base + '.ts', base + '/index.tsx', base + '/index.ts'])
    if (/\.tsx?$/.test(c) && fs.existsSync(c) && fs.statSync(c).isFile()) return c;
  return null;
}
const SKIP_ATTR = /^(className|style|id|key|href|src|type|role|d|viewBox|fill|stroke|xmlns|transform|name|value|htmlFor|tabIndex|data-.*|as|variant|kind|tone|size|mode|place|icon|glyph|ref|lang|dir|target|rel|method|accept|autoComplete|inputMode|width|height|x|y|cx|cy|r|points|strokeWidth|strokeLinecap|strokeLinejoin|clipPath|mask|filter|gradientUnits|offset|stopColor|fillRule|clipRule|preserveAspectRatio|path|to|slot|layoutId|initial|animate|exit|ease|look|shape|side|align|at|from|state|status|moment|feel|mood|motion|order|pos|dock|anchor|axis|variantKey)$/;
const out = [];
const sentence = s => /[A-Za-z]{2,}/.test(s) && (/\s/.test(s) || /^[A-Z][a-z]+[.!?…]?$/.test(s));
const codey = s => /^[a-z0-9_.\-/:#@]+$/.test(s) || /[{}<>=;]|^var\(|px$|^#|rgba?\(|^\.|\.(tsx?|css|png|svg)$|^--/.test(s) || /^[a-z]+([A-Z][a-z]+)+$/.test(s);
while (queue.length) {
  const f = queue.pop(); if (seen.has(f)) continue; seen.add(f);
  if (/\.test\.|\/lab\/|\/wires\/|Admin|DevFeedback|dev-?bar|frontend\/src\/studio\/|dials\.ts|Dial|versions\.ts|Develop\.tsx|adminLab|evalLab/i.test(f)) continue;
  const src = fs.readFileSync(f, 'utf8');
  const sf = ts.createSourceFile(f, src, ts.ScriptTarget.Latest, true, f.endsWith('x') ? ts.ScriptKind.TSX : ts.ScriptKind.TS);
  const rel = path.relative(ROOT, f);
  const add = (node, text, kind) => {
    text = text.replace(/\s+/g, ' ').trim();
    if (!text || !/[A-Za-z]/.test(text)) return;
    const line = sf.getLineAndCharacterOfPosition(node.getStart()).line + 1;
    if (text === 'use client') return; const L = src.split('\n'); out.push({ file: rel, line, kind, text, ctx: L.slice(Math.max(0, line - 3), line + 2).join('\n').slice(0, 600) });
  };
  const visit = n => {
    if ((ts.isImportDeclaration(n) || ts.isExportDeclaration(n)) && n.moduleSpecifier) {
      const r = n.moduleSpecifier.text && resolve(f, n.moduleSpecifier.text); if (r) queue.push(r);
    }
    if (ts.isCallExpression(n) && n.expression.kind === ts.SyntaxKind.ImportKeyword && ts.isStringLiteral(n.arguments[0])) {
      const r = resolve(f, n.arguments[0].text); if (r) queue.push(r);
    }
    if (ts.isJsxText(n)) add(n, n.text, 'jsx');
    else if (ts.isJsxAttribute(n) && n.initializer) {
      const nm = n.name.getText();
      if (!SKIP_ATTR.test(nm)) {
        if (ts.isStringLiteral(n.initializer)) { if (!codey(n.initializer.text)) add(n, n.initializer.text, 'attr:' + nm); }
      }
    } else if ((ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) && !ts.isJsxAttribute(n.parent) && !ts.isImportDeclaration(n.parent) && !ts.isExportDeclaration(n.parent)) {
      const t = n.text;
      if (sentence(t) && !codey(t) && !ts.isElementAccessExpression(n.parent) && !(ts.isCallExpression(n.parent) && /^(console|querySelector|getElementById|addEventListener|removeEventListener|matchMedia|setProperty|getPropertyValue|classList|test|describe|it|expect|cx|clsx|throw)/.test(n.parent.expression.getText().split('.').pop()))) add(n, t, 'str');
    } else if (ts.isTemplateExpression(n)) {
      const t = n.getText().slice(1, -1);
      if (sentence(n.head.text + n.templateSpans.map(s => s.literal.text).join(' ')) && !codey(n.head.text)) add(n, t, 'tpl');
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
}
// skip comments-ish: jsdoc isn't visited. dedupe
const key = new Set(); const res = out.filter(o => { const k = o.file + o.text; if (key.has(k)) return false; key.add(k); return true; });
fs.writeFileSync('/tmp/copyaudit/strings.json', JSON.stringify(res, null, 1));
console.log('files', seen.size, 'strings', res.length);
const byFile = {}; res.forEach(o => byFile[o.file] = (byFile[o.file] || 0) + 1);
Object.entries(byFile).sort((a, b) => b[1] - a[1]).forEach(([f, c]) => console.log(c, f));
