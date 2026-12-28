// Mathematician Pro v0.0.1 preview + Sketch 0.1 · 真实加载单文件 HTML 的交互断言
const fs = require('fs');
const { JSDOM } = require('jsdom');
const html = fs.readFileSync('/data/workspace/Mathematician_Pro_v0.0.1-preview_Sketch0.1.html', 'utf8');
let fail = 0;
function ck(name, ok, extra) { if (!ok) fail++; console.log((ok ? 'PASS ' : 'FAIL ') + name + (extra ? ' | ' + extra : '')); }
const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'https://localhost/' });
const w = dom.window, d = w.document;
const $ = s => d.querySelector(s);
const click = s => $(s).dispatchEvent(new w.Event('click', { bubbles: true }));
const T = () => $('#out').textContent;

ck('WASM 内核已加载', w.SJ && w.SJ.wasmBytes === 720);
ck('176 条规则', w.SJ && w.SJ.rules.length === 176);
ck('Sketch 0.1 解析器可用', !!(w.Sketch && w.Sketch.parse && w.Sketch.renderSVG));
ck('Pro 语义层可用', !!(w.SJ && w.SJ.pro && w.SJ.pro.solve));
ck('版本标识', html.includes('Mathematician · Pro · v0.0.1 preview') && html.includes('Sketch 0.1'));
ck('蓝色主题 / 白底 / 无圆角', html.includes('--g:#1a73e8') && html.includes('--bg:#ffffff') && html.includes('border-radius:0'));
ck('离线无外链', !/(src|href)\s*=\s*["']https?:\/\//i.test(html));
ck('标注未部署', html.includes('未部署'));
ck('示例按钮 15 个', d.querySelectorAll('#sketchExamples .chip').length === 15, String(d.querySelectorAll('#sketchExamples .chip').length));

// ① 默认示例 G1
ck('G1 校验通过', /校验通过/.test($('#skCheckOut').textContent));
ck('G1 SVG 已渲染', $('#svgBox').innerHTML.includes('<svg'));
ck('G1 规范化题干含中文单位', $('#derived').textContent.includes('边长4厘米'), $('#derived').textContent);
ck('G1 答句 16−4π', /16−4π/.test(T()), T().split('\n').filter(x => x.startsWith('答：'))[0]);
ck('G1 保留 π 说明', T().includes('结果保留 π'));
ck('G1 数量关系式与验算', T().includes('【数量关系式】') && T().includes('【验算】'));
ck('结构化面板含图形清单', $('#semantic').textContent.includes('sketch_shade') || $('#semantic').textContent.includes('正方形'));
ck('IR JSON 可展开', $('#traceJson').textContent.length > 50);

// ② 逐题点示例（15 道）
let good = 0;
for (let i = 0; i < 15; i++) {
  d.querySelectorAll('#sketchExamples .chip')[i].dispatchEvent(new w.Event('click', { bubbles: true }));
  const id = ['G1','G2','G3','G4','G5','G6','G7','G8','G9','G10','G11','G12','G13','G14','G15'][i];
  const exp = ['16−4π','3.44','16π','2π+4','24−4π','9π','69π','8π','18.84','48','80','4π−8','25','54','37.68'][i];
  const ok = T().includes(exp);
  if (ok) good++; else console.log('   题 ' + id + ' 期望 ' + exp + ' 得 ' + T().split('\n').filter(x=>x.startsWith('答：'))[0]);
}
ck('15 道示例逐题答对', good === 15, good + '/15');

// ③ 批量检测
click('#selftest');
ck('一键自检 253/253', /PASS 253/.test($('#testOut').textContent) && !/差异/.test($('#testOut').textContent),
   $('#testOut').textContent.split('\n')[0]);
click('#skTest');
ck('Sketch 15 题检测全通过', /PASS 15 \/ WRONG 0 \/ MISS 0/.test($('#testOut').textContent),
   $('#testOut').textContent.split('\n')[0]);
click('#lintTest');
ck('书写规范 Lint', /问题 0/.test($('#testOut').textContent), $('#testOut').textContent.split('\n')[0]);
click('#paraTest');
ck('语序改写检测错答 0', /错答 0/.test($('#testOut').textContent), $('#testOut').textContent.split('\n')[0]);

// ④ 校验器负例（不猜测条件）
function check(xml) { return w.Sketch.parse(xml); }
let n = check('<sketch version="0.1" unit="cm"><scene><foo id="x"/></scene></sketch>');
ck('负例：未知标签被拒绝', !n.ok && n.errors.some(e => e.includes('未知标签')));
n = check('<sketch version="0.1" unit="cm"><scene><circle id="c" r="2" inscribed-in="zzz"/></scene><ask target="c" quantity="area"/></sketch>');
ck('负例：引用不存在的 id', !n.ok && n.errors.some(e => e.includes('引用了不存在的 id')));
n = check('<sketch version="0.1" unit="cm"><scene><circle id="c" r="2" d="4"/></scene><ask target="c" quantity="area"/></sketch>');
ck('负例：r 与 d 同时给出', !n.ok && n.errors.some(e => e.includes('同时给了 r 与 d')));
n = check('<sketch version="0.1" unit="cm"><scene><square id="a" side="4" unit="cm"/><rect id="b" w="2" h="3" unit="m"/></scene><ask target="a" quantity="area"/></sketch>');
ck('负例：单位混用被拒绝', !n.ok && n.errors.some(e => e.includes('多个长度/计数单位')));
n = check('<sketch version="0.1" unit="cm"><scene><square id="a" side="4"/></scene><ask target="a" quantity="weight"/></sketch>');
ck('负例：未知所求', !n.ok && n.errors.some(e => e.includes('未知所求')));
n = check('<sketch version="0.2" unit="cm"><scene><square id="a" side="4"/></scene></sketch>');
ck('负例：不支持的版本', !n.ok && n.errors.some(e => e.includes('暂不支持 version')));
n = check('<sketch version="0.1" unit="cm"><scene><square id="a" side="4"/><square id="a" side="5"/></scene></sketch>');
ck('负例：id 重复', !n.ok && n.errors.some(e => e.includes('id 重复')));

// ⑤ 页面交互：仅校验 / 分步 / 只看答句
$('#sketch').value = '<sketch version="0.1" unit="cm"><title>测试</title><scene><circle id="c" r="3"/></scene><ask target="c" quantity="perimeter"/></sketch>';
click('#skCheck');
ck('仅校验按钮', /校验通过/.test($('#skCheckOut').textContent) && $('#derived').textContent.includes('半径3厘米'));
click('#skGo');
ck('圆题保留 π', /6π/.test(T()), T().split('\n').filter(x=>x.startsWith('答：'))[0]);
$('#mode').value = 'step'; click('#skGo');
ck('分步列式模式', T().includes('（1）') || T().includes('数量关系式'));
$('#answerOnly').checked = true; click('#skGo');
ck('只看答句', T().trim().startsWith('答：') && T().trim().split('\n').length === 1);
$('#answerOnly').checked = false;

// ⑥ 规则库
ck('规则列表已渲染', d.querySelectorAll('#rulesList .rule-item').length > 100);
$('#ruleSearch').value = 'sketch_'; $('#ruleSearch').dispatchEvent(new w.Event('input', { bubbles: true }));
const sn = d.querySelectorAll('#rulesList .rule-item').length;
ck('规则搜索过滤 Sketch 规则', sn === 8, String(sn));

console.log('\n失败项：' + fail);
process.exit(fail ? 1 : 0);
