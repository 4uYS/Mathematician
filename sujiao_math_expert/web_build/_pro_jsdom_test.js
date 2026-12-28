// Mathematician Pro v0.0.1 preview · 真实加载单文件 HTML 的交互断言
const fs = require('fs');
const { JSDOM } = require('jsdom');
const html = fs.readFileSync('/data/workspace/Mathematician_Pro_v0.0.1-preview.html', 'utf8');
let fail = 0;
function ck(name, ok, extra) { if (!ok) fail++; console.log((ok ? 'PASS ' : 'FAIL ') + name + (extra ? ' | ' + extra : '')); }
const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'https://localhost/' });
const w = dom.window, d = w.document;
const $ = s => d.querySelector(s);
const click = s => $(s).dispatchEvent(new w.Event('click', { bubbles: true }));
const T = () => $('#out').textContent;

ck('WASM 内核已加载', w.SJ && w.SJ.wasmBytes === 720, w.SJ ? String(w.SJ.wasmBytes) : '');
ck('168 条规则', w.SJ && w.SJ.pro.ruleCount() === 168);
ck('Pro 版本标识', html.includes('Mathematician · Pro · v0.0.1 preview'));
ck('结构化语义层可用', !!(w.SJ && w.SJ.pro && w.SJ.pro.normalize && w.SJ.pro.addRule));
ck('蓝色主题 / 白底 / 无圆角', html.includes('--g:#1a73e8') && html.includes('--bg:#ffffff') && html.includes('border-radius:0'));
ck('离线无外链', !/(src|href)\s*=\s*["']https?:\/\//i.test(html));
ck('标注未部署', html.includes('未部署'));
ck('示例按钮 12 个', d.querySelectorAll('#examples .chip').length === 12, String(d.querySelectorAll('#examples .chip').length));

// ① 默认载入的用户反馈题
ck('默认反馈题答句', /兔有8只，鸡有12只/.test(T()), T().split('\n').filter(x => x.startsWith('答：'))[0]);
ck('默认反馈题数量关系式', T().includes('【数量关系式】'));
ck('默认反馈题验算', T().includes('【验算】'));
ck('置信度面板', $('#overview').textContent.includes('0.95'), $('#overview').textContent.slice(0, 80));
ck('结构化分句面板', $('#semantic').textContent.includes('句1') && $('#semantic').textContent.includes('角色'));
ck('量纲与角色已展示', /计数/.test($('#semantic').textContent) && /角色/.test($('#semantic').textContent));
ck('命中依据：已用数字', $('#semantic').textContent.includes('已用数字'));
ck('命中追踪 JSON 可展开', $('#traceJson').textContent.length > 2);

// ② 语序改写（语义层核心）
$('#q').value = '周长是多少厘米？一个圆的半径是3厘米。'; click('#go');
ck('语序改写题答句 6π', /6π/.test(T()), T().split('\n').filter(x => x.startsWith('答：'))[0]);
ck('标注「问句后置」', $('#overview').textContent.includes('问句后置'), $('#overview').textContent.slice(0, 100));
ck('改写命中置信度下降', w.__last && w.__last.confidence < 0.95, String(w.__last && w.__last.confidence));

// ③ 未覆盖时给最接近规则与缺失条件
$('#q').value = '一个正方体盒子棱长4厘米，里面能装多少个棱长2厘米的小方块？'; click('#go');
ck('未覆盖不给错答', !T().includes('答：') || T().includes('暂未覆盖'));
ck('给出最接近规则', $('#semantic').textContent.includes('最接近的规则'), $('#semantic').textContent.slice(-260));

// ④ 批量检测
click('#selftest');
ck('一键自检 238/238', /PASS 238 \/ WRONG 0 \/ MISS 0/.test($('#testOut').textContent), $('#testOut').textContent.split('\n')[0]);
click('#paraTest');
const pt = $('#testOut').textContent;
ck('语序改写检测错答 0', /错答 0/.test(pt) && /经语序归一命中 5/.test(pt), pt.split('\n')[0]);
click('#lintTest');
ck('书写规范 Lint', /问题 0/.test($('#testOut').textContent), $('#testOut').textContent.split('\n')[0]);

// ⑤ 规则库
ck('规则列表已渲染', d.querySelectorAll('#rulesList .rule-item').length === 200 || d.querySelectorAll('#rulesList .rule-item').length === 168,
   String(d.querySelectorAll('#rulesList .rule-item').length));
$('#ruleSearch').value = '鸡兔'; $('#ruleSearch').dispatchEvent(new w.Event('input', { bubbles: true }));
const n = d.querySelectorAll('#rulesList .rule-item').length;
ck('规则搜索过滤', n > 0 && n < 168, String(n));
$('#ruleSearch').value = ''; $('#ruleSearch').dispatchEvent(new w.Event('input', { bubbles: true }));

// ⑥ 内存级规则试加
click('#addRule');
ck('自定义规则加入', w.SJ.pro.ruleCount() === 169 && /已加入 demo_add/.test($('#customMsg').textContent), $('#customMsg').textContent);
$('#q').value = '3和5一共多少？'; click('#go');
ck('自定义规则可即时求解', w.__last.rule === 'demo_add' && /一共8/.test(T()), w.__last.rule);
click('#removeRule');
ck('自定义规则可移除', w.SJ.pro.ruleCount() === 168);

// ⑦ 模式与只看答句
$('#q').value = '一个圆的直径是6厘米，它的面积是多少平方厘米？';
$('#mode').value = 'step'; click('#go');
ck('分步列式模式', T().includes('（1）') && T().includes('数量关系式'));
$('#answerOnly').checked = true; click('#go');
ck('只看答句', T().trim().startsWith('答：') && T().trim().split('\n').length === 1, T().trim());
$('#answerOnly').checked = false;

// ⑧ 解比例与分小问排版保持
$('#q').value = '3支钢笔12元，照这样计算，买8支钢笔需要多少元？'; click('#go');
ck('解比例五步排版', T().includes('解：设') && T().includes('∶') && T().includes('代入原比例'));
$('#q').value = '一个圆半径3厘米，求周长？面积？'; click('#go');
ck('分小问答句', /\（1\）/.test(T()) && /\（2\）/.test(T()) && /答：/.test(T()));

console.log('\n失败项：' + fail);
process.exit(fail ? 1 : 0);
