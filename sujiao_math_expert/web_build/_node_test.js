// 用 Python 版 211 道题的结果作基准，验证浏览器端引擎
require('./_engine.filled.js');
const fs = require('fs');
const SJ = globalThis.SJ;
const base = JSON.parse(fs.readFileSync('_baseline.json', 'utf8'));
let fail = 0; const details = {};
for (const b of base) {
  const r = SJ.solve(b.question);
  const diffs = [];
  for (const k of ['ok', 'rule', 'result', 'answer']) {
    const a = String(b[k] === null ? 'null' : b[k]), c = String(r[k] === undefined || r[k] === null ? 'null' : r[k]);
    if (a !== c) diffs.push(`${k}: 期望[${a}] 实得[${c}]`);
  }
  if (b.multi && (!r.multi || r.sub_count !== b.sub_count)) diffs.push(`multi: ${b.multi}/${b.sub_count} → ${r.multi}/${r.sub_count}`);
  if (diffs.length) {
    fail++;
    (details[b.tag] = details[b.tag] || []).push({ q: b.question.slice(0, 70), diffs });
  }
}
console.log(`总题数 ${base.length}，差异 ${fail}`);
for (const [tag, arr] of Object.entries(details)) {
  console.log(`\n=== ${tag} ${arr.length} 处 ===`);
  for (const d of arr.slice(0, 12)) console.log('  ', d.q, '\n     ', d.diffs.join(' | '));
  if (arr.length > 12) console.log('   ...还有', arr.length - 12);
}
