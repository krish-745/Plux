// Apply approved copy rewrites to a checkout, locating each string by content (AST), nearest to its recorded line.
// Usage: node apply.cjs <frontend dir> <edits.json> [--write]
// edits.json: [{id, file, line, kind, before, after}]
const ts = require('/Users/chaitanya/funda-interiit/frontend/node_modules/typescript');
const fs = require('fs'), path = require('path');
const [root, editsPath, mode] = process.argv.slice(2);
const edits = JSON.parse(fs.readFileSync(editsPath, 'utf8'));
const norm = s => s.replace(/\s+/g, ' ').trim();
const byFile = {};
for (const e of edits) (byFile[e.file] ||= []).push(e);
const report = { applied: [], missing: [], skipped: [] };
for (const [rel, list] of Object.entries(byFile)) {
  const f = path.join(root, rel);
  if (!fs.existsSync(f)) { list.forEach(e => report.missing.push([e.id, 'no file'])); continue; }
  let src = fs.readFileSync(f, 'utf8');
  const sf = ts.createSourceFile(f, src, ts.ScriptTarget.Latest, true, f.endsWith('x') ? ts.ScriptKind.TSX : ts.ScriptKind.TS);
  const cands = [];
  const visit = n => {
    let kind = null, text = null;
    if (ts.isJsxText(n)) { kind = 'jsx'; text = norm(n.text); }
    else if (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) { kind = 'lit'; text = norm(n.text); }
    else if (ts.isTemplateExpression(n)) { kind = 'tpl'; text = norm(n.getText().slice(1, -1)); }
    if (kind) cands.push({ n, kind, text, line: sf.getLineAndCharacterOfPosition(n.getStart()).line + 1 });
    ts.forEachChild(n, visit);
  };
  visit(sf);
  const reps = [];
  for (const e of list) {
    const want = e.kind === 'jsx' ? 'jsx' : e.kind === 'tpl' ? 'tpl' : 'lit';
    const hits = cands.filter(c => c.kind === want && c.text === norm(e.before)).sort((a, b) => Math.abs(a.line - e.line) - Math.abs(b.line - e.line));
    if (!hits.length) { report.missing.push([e.id, rel + ':' + e.line, e.before.slice(0, 60)]); continue; }
    const { n } = hits[0];
    let start = n.getStart(), end = n.getEnd(), out;
    if (want === 'jsx') {
      const raw = src.slice(n.pos, n.end); start = n.pos; end = n.end;
      const lead = raw.match(/^\s*/)[0], trail = raw.match(/\s*$/)[0];
      if (/[{}<>]/.test(e.after)) { report.skipped.push([e.id, 'jsx braces']); continue; }
      out = lead + e.after + trail;
    } else if (want === 'tpl') {
      if (e.after.includes('`')) { report.skipped.push([e.id, 'backtick']); continue; }
      out = '`' + e.after + '`';
    } else {
      const q = src[start];
      const inAttr = n.parent && ts.isJsxAttribute(n.parent);
      if (inAttr) {
        if (e.after.includes(q)) { report.skipped.push([e.id, 'quote in attr']); continue; }
        out = q + e.after + q;
      } else if (q === '`') {
        out = '`' + e.after.replace(/\\/g, '\\\\').replace(/`/g, '\\`').replace(/\$\{/g, '\\${') + '`';
      } else {
        out = q + e.after.replace(/\\/g, '\\\\').split(q).join('\\' + q) + q;
      }
    }
    if (reps.some(r => r.start === start)) { report.skipped.push([e.id, 'same node twice']); continue; }
    reps.push({ start, end, out, id: e.id });
  }
  reps.sort((a, b) => b.start - a.start);
  for (const r of reps) { src = src.slice(0, r.start) + r.out + src.slice(r.end); report.applied.push(r.id); }
  if (mode === '--write' && reps.length) fs.writeFileSync(f, src);
}
console.log(`applied ${report.applied.length}, missing ${report.missing.length}, skipped ${report.skipped.length}${mode === '--write' ? '' : ' (dry run)'}`);
report.missing.slice(0, 30).forEach(m => console.log('missing', ...m));
report.skipped.forEach(m => console.log('skipped', ...m));
fs.writeFileSync(editsPath.replace(/\.json$/, '') + '.applied.json', JSON.stringify(report, null, 1));
