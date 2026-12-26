// 用 jsdom 真实加载单文件 HTML，验证 WASM 实例化与全部 UI 交互
const fs = require('fs');
const { JSDOM } = require('jsdom');
const html = fs.readFileSync('专家系统_单文件网页版.html', 'utf8');
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true,
                              url: 'file:///data/workspace/专家系统_单文件网页版.html' });
const w = dom.window, d = w.document;
const $ = s => d.querySelector(s);
let fail = 0;
function ck(name, cond, extra) {
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (extra ? ' | ' + extra : ''));
  if (!cond) fail++;
}
function click(s) { $(s).dispatchEvent(new w.MouseEvent('click', { bubbles: true })); }
function setCheck(s, v) { $(s).checked = v; $(s).dispatchEvent(new w.Event('change', { bubbles: true })); }

ck('WASM 引擎已实例化', !!w.SJ && w.SJ.wasmBytes === 720, w.SJ ? w.SJ.wasmBytes + ' B' : 'no SJ');
ck('规则库 168 条', w.SJ && w.SJ.ruleCount === 168, w.SJ ? String(w.SJ.ruleCount) : '');
ck('规则列表已渲染', d.querySelectorAll('#rules .rule-item').length === 168);
ck('示例按钮已渲染', d.querySelectorAll('#examples .example').length === 11);
ck('初始状态提示', /已加载/.test($('#status').textContent), $('#status').textContent);

// ① 圆题保留 π
$('#q').value = '一个圆的半径是3厘米，它的周长是多少厘米？';
click('#go');
let out = $('#out').textContent;
ck('圆题保留 π', out.includes('6π') && out.includes('答：它的周长是6π厘米。'), out.split('\n').filter(x=>x.includes('答')).join(''));
ck('数量关系式/解/验算齐全', out.includes('【数量关系式】') && out.includes('【解】') && out.includes('【验算】'));
ck('答句行高亮', !!d.querySelector('#out .ans'));

// ② π取3.14
$('#q').value = '一个圆的直径是6厘米，π取3.14，它的面积是多少平方厘米？';
click('#go');
out = $('#out').textContent;
ck('π取3.14 近似', out.includes('= 28.26（平方厘米）') && out.includes('答：它的面积是28.26平方厘米。'), out.split('\n').slice(-6).join(' / '));

// ③ 解比例五步
$('#q').value = '解比例 x∶6 = 12∶18';
click('#go');
out = $('#out').textContent;
ck('解比例排版', out.includes('x∶6 = 12∶18') && out.includes('18x = 6×12') && out.includes('x = 72÷18') && out.includes('代入原比例'));
ck('解比例答句', out.includes('答：x的值是4。'));

// ④ 分小问
$('#q').value = '① 每盒6个，4盒一共多少个？ ② 一个圆的半径是3厘米，它的周长是多少厘米？';
click('#go');
out = $('#out').textContent;
ck('分小问汇总答句', out.includes('答：①一共有24个。 ②它的周长是6π厘米。'));
ck('小问识别与情景处理块', out.includes('【小问识别】共 2 问'));
ck('逐问数量关系式', (out.match(/【数量关系式】/g) || []).length === 2);

// ⑤ 只看答句
setCheck('#only', true);
click('#go');
ck('只看答句开关', $('#out').textContent.trim() === '答：①一共有24个。 ②它的周长是6π厘米。', $('#out').textContent.trim());
setCheck('#only', false);

// ⑥ 分步列式
$('#mode').value = 'step';
$('#mode').dispatchEvent(new w.Event('change', { bubbles: true }));
ck('分步列式模式', /（1）/.test($('#out').textContent));
$('#mode').value = 'auto';
$('#mode').dispatchEvent(new w.Event('change', { bubbles: true }));

// ⑦ 规则搜索
$('#rsearch').value = '解比例';
$('#rsearch').dispatchEvent(new w.Event('input', { bubbles: true }));
const n = d.querySelectorAll('#rules .rule-item').length;
ck('规则搜索过滤', n > 0 && n < 168, String(n));
$('#rsearch').value = '';
$('#rsearch').dispatchEvent(new w.Event('input', { bubbles: true }));

// ⑧ 一键自检（238 题）
click('#selftest');
const st = $('#status').textContent;
ck('一键自检 238/238', /238\/238/.test(st) && /全部通过/.test(st), st);
ck('自检报告含 WASM 字节', $('#out').textContent.includes('720 字节') && $('#out').textContent.includes('238 题'));


// ⑤ 第五轮风险项：语义答句、单位换算、π舍入、数字格式、无数字追问
const r5 = [
  ['5 比 3 多多少？', '相差2', '还剩'],
  ['大楼高60米，模型高度与原塔高度的比是1:100，模型高多少厘米？', '60厘米', '0.6'],
  ['比例尺1:1000，实际距离2千米，图上距离多少厘米？', '200厘米', '1/5'],
  ['学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要水多少毫升？', '需要水1000毫升', '消毒水'],
  ['某班男生和女生人数比是4:5，全班45人，女生有多少人？', '女生有25人', '男生有'],
  ['小明把5000元存入银行，年利率2.75%，存3年，到期可得利息多少元？', '412.5元', '825/2'],
  ['一个圆的半径是1厘米，π=3.14，它的面积是多少平方厘米？', '3.14平方厘米', '保留 π'],
  ['一个圆的直径是2厘米，π取3.14，精确到十分位，它的面积是多少平方厘米？', '3.1平方厘米', '3.14平方厘米'],
  ['一个圆半径3厘米，求周长？面积？', '（1）', '暂未覆盖'],
];
for (const [q, must, forbid] of r5) {
  $('#q').value = q; click('#go');
  const o = $('#out').textContent;
  const ansLine = [...d.querySelectorAll('#out .ans')].map(x => x.textContent).join(' / ');
  ck('第五轮 ' + q.slice(0, 20), ansLine.includes(must) && !ansLine.includes(forbid), ansLine);
}

// ⑥ 第六轮 bug：共享情景反推比例尺 + 同一幅图求实际距离
const q6 = '港珠澳大桥全长约55千米。学校科技节制作“超级工程”展板，小红在展板上把港珠澳大桥画成一条长22厘米的线段。（1）小红画的这幅图的比例尺是多少？（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？';
$('#q').value = q6; click('#go');
const o6 = $('#out').textContent;
ck('第六轮 拆为 2 问', /【小问识别】共 2 问/.test(o6) && (o6.match(/【数量关系式】/g) || []).length === 2);
ck('第六轮 比例尺 1∶250000', o6.includes('这幅图的比例尺是1∶250000'), o6.split('\n').filter(x=>x.includes('答')).join(''));
ck('第六轮 实际长度 15 千米', o6.includes('实际长度是15千米'));
ck('第六轮 情景剥离', o6.includes('已去掉无关情景') && o6.includes('学校科技节制作'));
ck('第六轮 比例尺不加单位', !/= 250000（千米）/.test(o6));
const r6 = w.SJ.solve(q6);
ck('第六轮 规则命中', r6.rule === 'scale_from_pair|scale_pair_apply', r6.rule);
ck('第六轮 结果一致', r6.result === '250000|15');
// 带结构标签的输入
$('#q').value = '【题目】【情景】\n港珠澳大桥全长约55千米。学校科技节制作“超级工程”展板，小红在展板上把港珠澳大桥画成一条长22厘米的线段。\n【问题】\n（1）小红画的这幅图的比例尺是多少？\n（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？';
click('#go');
ck('第六轮 带标签输入', $('#out').textContent.includes('这幅图的比例尺是1∶250000') && $('#out').textContent.includes('实际长度是15千米'));

// ⑦ 第七轮 bug：圆锥谷堆三小问（共享情景 + 括号说明后紧跟序号 + 整题 π 口径）
const q7 = '秋天到了，小明家收割了一堆稻谷，堆成了一个近似圆锥形。爸爸用卷尺量了量，这堆稻谷的底面周长是 12.56 米，高是 1.5 米。（1）这堆稻谷的占地面积是多少平方米？（2）如果要在稻谷堆的表面盖上一层防雨布（底面不盖），至少需要多少平方米的防雨布？（得数保留整数）（3）如果每立方米稻谷重 600 千克，这堆稻谷大约重多少千克？';
$('#q').value = q7; click('#go');
const o7 = $('#out').textContent;
ck('第七轮 拆为 3 问', /【小问识别】共 3 问/.test(o7) && (o7.match(/【数量关系式】/g) || []).length === 3);
const r7 = w.SJ.solve(q7);
ck('第七轮 规则命中', r7.rule === 'cone_base_S_from_C|cone_side_S_from_C_h|cone_weight_from_C', r7.rule);
ck('第七轮 结果 12.56|16|3768', r7.result === '12.56|16|3768', r7.result);
ck('第七轮 答句含三问', r7.answer.includes('（1）') && r7.answer.includes('（2）') && r7.answer.includes('（3）') && !r7.answer.includes('暂未覆盖'));
ck('第七轮 无近似毛刺', !/\.0000000005/.test(o7));
ck('第七轮 情景剥离', o7.includes('【情景处理】'));

// ⑨ 第九轮复杂题：多人行程 / 鸡兔同笼变式 / 三所求量
const q9 = '环形跑道一周400米，小明每秒跑6米，小华每秒跑4米，两人同时同地反向出发，多少秒后第一次相遇？';
const r9 = w.SJ.solve(q9);
ck('第九轮 环形相遇规则', r9.rule === 'circle_meet_opposite', r9.rule);
ck('第九轮 环形相遇 40 秒', r9.result === '40' && r9.answer.includes('40秒'), r9.answer);
const q9b = '甲乙丙三人同时从A地出发去B地，AB相距12千米，甲每小时6千米，乙每小时4千米，丙每小时3千米，三人各需多少小时到达？';
$('#q').value = q9b; click('#go');
const o9b = $('#out').textContent;
ck('第九轮 三所求量答句', /甲需要2小时/.test(o9b) && /乙需要3小时/.test(o9b) && /丙需要4小时/.test(o9b));
ck('第九轮 分步列式', o9b.includes('【解】') && o9b.includes('数量关系式'));
const q9c = '鸡兔同笼，共有35个头，94只脚，鸡和兔各有多少只？';
const r9c = w.SJ.solve(q9c);
ck('第九轮 鸡兔同笼两量', r9c.answer.includes('12') && r9c.answer.includes('23'), r9c.answer);
console.log('\n失败项：' + fail);
process.exit(fail ? 1 : 0);
