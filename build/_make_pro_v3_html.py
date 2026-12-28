# -*- coding: utf-8 -*-
"""第三轮：生成 Mathematician Pro v0.2.0 beta 单文件 HTML（不部署）。
显式注入点 / IR 槽位绑定 / 指代还原 / 百分率守卫 / CI 收敛。"""
import json, hashlib

ENGINE = open('_engine_pro_v3.filled.js', encoding='utf-8').read()
SELFTEST = open('_selftest_v2.json', encoding='utf-8').read()
MANIFEST = json.load(open('_manifest_v3.json', encoding='utf-8'))
# 单一真源强校验：manifest 与实际产物必须一致，否则构建失败（老板第一轮 #7）
EXTRA_RULES = json.load(open('_rules_extra.json', encoding='utf-8'))
assert MANIFEST['rules'] == len(json.load(open('_rules.json', encoding='utf-8'))) + len(EXTRA_RULES['rules'])
assert MANIFEST['selftest'] == json.load(open('_selftest_v2.json', encoding='utf-8'))['total']
assert MANIFEST['engine_sha256'] == hashlib.sha256(ENGINE.encode('utf-8')).hexdigest()[:16]
MANIFEST_JSON = json.dumps(MANIFEST, ensure_ascii=False, separators=(',', ':'))
for x in (ENGINE, SELFTEST, MANIFEST_JSON):
    assert '</script' not in x.lower()

TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>__VERSION__ · 苏教版(2024)小学数学应用题解题专家系统</title>
<style>
:root{--g:#1a73e8;--gd:#1558c9;--gl:#eaf2fe;--ink:#1c2b3a;--sub:#64748b;--line:#dce6f2;--bg:#ffffff;--warn:#b45309}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;font-size:15px;line-height:1.6}
header{background:linear-gradient(135deg,#2f7de1,#1558c9);color:#fff;padding:18px 16px 14px;border-radius:0;box-shadow:0 3px 12px rgba(21,88,201,.18)}
header h1{margin:0;font-size:17px;font-weight:600;letter-spacing:.3px}
header .ver{margin:4px 0 0;font-size:13px;opacity:.95;letter-spacing:.6px}
header p{margin:4px 0 0;font-size:12px;opacity:.9}
.badges{margin-top:9px;display:flex;flex-wrap:wrap;gap:6px}
.badge{background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.28);border-radius:0;padding:2px 9px;font-size:11px}
main{padding:14px;max-width:900px;margin:0 auto}
.card{background:#fff;border:1px solid var(--line);border-radius:0;padding:14px;margin-bottom:12px;box-shadow:0 1px 3px rgba(0,0,0,.03)}
.card h2{font-size:14px;margin:0 0 10px;color:var(--gd);font-weight:600}
.card h2 small{font-weight:400;color:var(--sub);font-size:11px;margin-left:6px}
textarea,input[type=text]{width:100%;resize:vertical;border:1px solid var(--line);border-radius:0;padding:11px;font-size:15px;line-height:1.6;font-family:inherit;background:#fbfdff;color:var(--ink)}
textarea#q{min-height:92px}
textarea.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;min-height:74px}
textarea:focus,input:focus,button:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid #9cc2f5;border-color:transparent}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
button,select{font-family:inherit;font-size:14px;border-radius:0;padding:9px 15px;border:1px solid var(--line);background:#fff;color:var(--ink);cursor:pointer}
button:active{transform:scale(.97)}
.primary{background:var(--g);border-color:var(--g);color:#fff;font-weight:600;flex:1}
.primary:hover{background:var(--gd)}
.ghost{background:var(--gl);border-color:#c9dcf7;color:var(--gd)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.chip{background:var(--gl);border:1px solid #c9dcf7;color:var(--gd);border-radius:0;padding:4px 9px;font-size:12px;cursor:pointer}
label.ck{display:inline-flex;align-items:center;gap:5px;font-size:13px;color:var(--sub)}
pre#out{white-space:pre-wrap;word-break:break-word;border:1px solid var(--line);border-radius:0;background:#fbfdff;padding:13px;margin:0;min-height:60px;font-size:14px;line-height:1.75;font-family:inherit}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin-bottom:10px}
.kv{background:#fbfdff;border:1px solid var(--line);border-radius:0;padding:8px 10px}
.kv b{display:block;font-size:11px;color:var(--sub);font-weight:400}
.kv span{font-size:14px;color:var(--gd);font-weight:600}
.sub{font-size:12px;color:var(--sub)}
.sec{margin:12px 0 5px;font-size:12px;color:var(--gd);font-weight:600;border-left:3px solid var(--g);padding-left:7px}
ul.tight{margin:4px 0;padding-left:20px;font-size:13px}
ul.tight li{margin:2px 0}
.tag{display:inline-block;background:var(--gl);border:1px solid #c9dcf7;color:var(--gd);border-radius:0;padding:1px 7px;font-size:11px;margin:2px 4px 2px 0}
.q{font-size:13px;margin:3px 0;padding:5px 8px;background:#fbfdff;border:1px solid var(--line);border-radius:0}
.q i{color:var(--sub);font-style:normal;margin-right:6px}
.near{border:1px solid #f0d9b5;background:#fffbf3;border-radius:0;padding:8px 10px;margin:5px 0;font-size:12px}
.near b{color:var(--warn)}
.err{border:1px solid #f0c9b5;background:#fff8f3;color:var(--warn);border-radius:0;padding:8px 10px;font-size:12px}
.ok{border:1px solid #c9e3c9;background:#f6fdf6;color:#157347;border-radius:0;padding:8px 10px;font-size:12px}
details{margin-top:8px}
summary{cursor:pointer;font-size:12px;color:var(--gd)}
pre.json{white-space:pre-wrap;word-break:break-all;border:1px solid var(--line);border-radius:0;background:#fbfdff;padding:10px;font-size:11px;max-height:280px;overflow:auto;font-family:ui-monospace,Menlo,Consolas,monospace}
#rulesList{max-height:300px;overflow:auto;margin-top:8px}
.rule-item{border-bottom:1px solid var(--line);padding:6px 4px;font-size:12px}
.rule-item b{color:var(--gd)}
.rule-item span{color:var(--sub)}
#status{font-size:12px;margin-top:8px;color:var(--sub)}
#status.bad{color:var(--warn)}
footer{text-align:center;font-size:11px;color:var(--sub);padding:16px 12px 28px}
</style>
</head>
<body>
<header>
  <h1>苏教版(2024)小学数学应用题解题专家系统</h1>
  <div class="ver">__VERSION__</div>
  <p>数量关系式 → 解 → 答 → 验算｜圆题默认保留 π，题目有要求才取近似值</p>
  <div class="badges" id="badges"></div>
</header>
<main>
  <section class="card">
    <h2>输入题目 <small>Ctrl / ⌘ + Enter 解答</small></h2>
    <textarea id="q" aria-label="输入题目" placeholder="例如：鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？"></textarea>
    <div class="chips" id="examples"></div>
    <div class="row">
      <button class="primary" id="go" aria-label="开始解答">开始解答</button>
      <button id="clear" aria-label="清空全部">清空</button>
    </div>
    <div class="row">
      <select id="mode" aria-label="排版模式">
        <option value="auto">自动排版</option><option value="step">分步列式</option><option value="equation">列方程</option>
      </select>
      <label class="ck"><input type="checkbox" id="answerOnly">只看答句</label>
      <label class="ck"><input type="checkbox" id="hideVerify">隐藏验算</label>
      <label class="ck"><input type="checkbox" id="prune">实验：剔除无关条件（报告显式标注）</label>
    </div>
  </section>

  <section class="card">
    <h2>解答</h2>
    <pre id="out">等待输入题目…</pre>
    <div class="row">
      <button class="ghost" id="copy">复制</button>
      <button class="ghost" id="download">下载 .txt</button>
      <button class="ghost" id="reportDown">导出报告 JSON</button>
    </div>
    <div id="status">Pro v0.2.0：显式 setMatcher 注入、IR 槽位绑定与指代还原，另附可复现的结构化报告。</div>
  </section>

  <section class="card">
    <h2>结构化报告 <small>Pro v0.2.0 · IR / 守卫 / 绑定 / 指代还原 / 追踪</small></h2>
    <div class="grid" id="overview"></div>
    <div id="semantic"><div class="sub">解答后显示分句、量与量纲、锚点、所求语义、守卫、候选与命中追踪。</div></div>
    <details><summary>查看完整可复现报告 JSON（输入哈希 / IR / 全部 meta / 子问题 IR）</summary><pre class="json" id="traceJson">—</pre></details>
  </section>

  <section class="card">
    <h2>批量检测 <small>四轨：统一回归 / 对抗错答 / 人工语序改写 / 书写规范</small></h2>
    <div class="row">
      <button class="ghost" id="selftest">统一回归（__TOTAL__ 题）</button>
      <button class="ghost" id="advTest">对抗错答回归</button>
      <button class="ghost" id="paraTest">语序改写检测</button>
      <button class="ghost" id="lintTest">书写规范 Lint</button>
    </div>
    <pre class="json" id="testOut">尚未运行检测。</pre>
  </section>

  <section class="card">
    <h2>规则库 <small>搜索 / 导出 / RuleLab 校验与回归守卫</small></h2>
    <div class="row">
      <input id="ruleSearch" aria-label="搜索规则" placeholder="搜索规则名 / id / 数量关系式" style="flex:1;min-width:180px;border:1px solid var(--line);border-radius:0;padding:9px 11px;font-family:inherit;font-size:14px">
      <button class="ghost" id="ruleExport">导出规则 JSON</button>
    </div>
    <div class="sub" id="ruleCount"></div>
    <div id="rulesList"></div>
    <details><summary>RuleLab：内存级试加（校验 + 回归守卫 + 自动回滚，不落盘）</summary>
      <textarea class="mono" id="customRule" aria-label="自定义规则 JSON">{"id":"demo_add","name":"演示：求两数之和","model":"总量 = 分量 + 分量","pattern":"(?P<a>\\d+)和(?P<b>\\d+)","expr":"{a}+{b}","answer":"一共{result}。","priority":20}</textarea>
      <div class="row"><button class="ghost" id="addRule">校验并加入内存规则库</button><button class="ghost" id="removeRule">移除自定义规则</button></div>
      <div class="sub" id="customMsg"></div>
    </details>
  </section>

  <section class="card">
    <h2>M1 观测 <small>条件 IR v2 草案 · 旁路只读，不参与求解</small></h2>
    <div class="grid" id="m1overview"></div>
    <div id="m1body"><div class="sub">解答后显示分句、条件量（id / 数值 / 单位 / 量纲 / 角色 / 锚点 / 来源）、所求与未用数字。</div></div>
  </section>

  <section class="card">
    <h2>架构分层 <small>v0.3.0 alpha：M1 双轨观测，legacy 500 条路径保持原样</small></h2>
    <div class="q" id="layers"></div>
    <div class="sub" id="manifestLine"></div>
  </section>
</main>
<footer>__VERSION__ · 离线预览，未部署 · 苏教版 2024 新课标新版教材书写规范 · 规则驱动，不猜测题目条件</footer>

<script>
__ENGINE__
</script>
<script>
const SELFTEST = __SELFTEST__;
const MANIFEST = __MANIFEST__;
const SJ = globalThis.SJ, P = SJ.pro3;
const $ = s => document.querySelector(s);
let LAST = null;
const EXAMPLES = [
  ['圆 · 保留 π','一个圆的半径是3厘米，它的周长是多少厘米？'],
  ['π取3.14','一个圆的半径是2厘米，π取3.14，它的面积是多少平方厘米？'],
  ['解比例','3支钢笔12元，照这样计算，买8支钢笔需要多少元？'],
  ['分小问','一个圆半径3厘米，求周长？面积？'],
  ['去情景','星期天小明和妈妈去超市买东西。苹果每千克6元，买4千克一共多少元？'],
  ['比例尺分小问','港珠澳大桥全长约55千米。学校科技节制作"超级工程"展板，小红在展板上把港珠澳大桥画成一条长22厘米的线段。（1）小红画的这幅图的比例尺是多少？（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？'],
  ['圆锥谷堆三小问','秋天到了，小明家收割了一堆稻谷，堆成了一个近似圆锥形。爸爸用卷尺量了量，这堆稻谷的底面周长是 12.56 米，高是 1.5 米。（1）这堆稻谷的占地面积是多少平方米？（2）如果要在稻谷堆的表面盖上一层防雨布（底面不盖），至少需要多少平方米的防雨布？（得数保留整数）（3）如果每立方米稻谷重 600 千克，这堆稻谷大约重多少千克？'],
  ['鸡兔同笼变式','鸡兔同笼，共有35个头，94只脚，鸡和兔各有多少只？'],
  ['多人行程','环形跑道一周400米，小明每秒跑6米，小华每秒跑4米，两人同时同地反向出发，多少秒后第一次相遇？'],
  ['三人合作','甲、乙、丙三人合做一项工程，甲单独做10天，乙单独做15天，丙单独做30天，三人合作几天完成？'],
  ['用户反馈题','鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？'],
  ['语序改写','周长是多少厘米？一个圆的半径是3厘米。'],
  ['老板实证错答','一个正方形的边长是4厘米，里面有一个圆，求阴影部分的面积。'],
  ['无关条件 + 实验开关','一个圆的半径是3厘米，它的周长是多少厘米？小明今年12岁。'],
  ['老板第三轮实证错答','甲数是80，乙数比甲数少25%，乙数是多少？']
];
function esc(s){ return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;'); }
function kv(k,v){ return '<div class="kv"><b>'+esc(k)+'</b><span>'+esc(v)+'</span></div>'; }
function dl(name, content, mime){
  const b=new Blob([content],{type:mime||'text/plain;charset=utf-8'}), u=URL.createObjectURL(b);
  const a=document.createElement('a'); a.href=u; a.download=name; a.click();
  setTimeout(()=>URL.revokeObjectURL(u),2000);            // 修：Blob URL 未 revoke
}
function toast(msg,bad){ $('#status').textContent=msg; $('#status').className=bad?'bad':''; }
function renderBadges(){
  const m=MANIFEST;
  $('#badges').innerHTML=[
    'WASM 内嵌 '+m.wasm_bytes+' B','规则 '+m.rules+' 条','统一题库 '+m.selftest+' 题',
    'setMatcher 显式注入 · IR 绑定','指代还原 · 百分率守卫','报告 v'+m.report_version,
    m.migration_stage+' 观测 · '+m.codename,'关系式 '+m.relation_count+' / legacy '+m.rules+' 条',
    '纯离线 · 无外部依赖 · 未部署'
  ].map(x=>'<span class="badge">'+esc(x)+'</span>').join('');
  $('#layers').textContent=m.engine_layers.join(' → ');
  $('#manifestLine').textContent='Manifest：'+JSON.stringify(m);
}
function renderExamples(){
  $('#examples').innerHTML='';
  for(const [name,q] of EXAMPLES){
    const b=document.createElement('button'); b.className='chip'; b.textContent=name; b.title=q;
    b.onclick=()=>{ $('#q').value=q; go(); }; $('#examples').appendChild(b);
  }
}
function renderSemantic(r){
  const rep=r.report||{}, ir=rep.ir||{}, ev=rep.evidence||{};
  $('#overview').innerHTML=[
    kv('依据强度',r.ok?(ev.heuristic_score+' · '+ev.basis):'0 · no_rule'),
    kv('所求语义',ir.asked_kind||'—'),kv('语序归一',rep.variant_kind||'—'),
    kv('命中规则',rep.rule||'—'),kv('适配学段',(rep.grades||[]).join(' / ')||'—'),
    kv('输入哈希',rep.input_hash||'—'),kv('归一候选',(rep.candidates||[]).length),
    kv('子问题 IR',(rep.sub_irs||[]).length),kv('槽位绑定',(rep.bindings||[]).length),
    kv('报告版本','v'+(rep.report_version||'—'))
  ].join('');
  let h='<div class="sec">分句与量（量名 / 数值 / 单位 / 量纲 / 角色）</div>';
  for(let i=0;i<(ir.segments||[]).length;i++){
    h+='<div class="q"><i>句'+(i+1)+'</i>'+esc(ir.segments[i])+'</div>';
    for(const q of (ir.quantities||[]).filter(x=>x.seg===i))
      h+='<div class="sub" style="padding-left:16px">· '+esc(q.name)+' ｜ '+esc(q.value)+esc(q.unit)+' ｜ '+esc(q.dim)+' ｜ 角色 '+esc(q.role)+'</div>';
  }
  if((ir.anchors||[]).length){
    h+='<div class="sec">数量关系锚点</div><div>';
    for(const a of ir.anchors) h+='<span class="tag">'+esc(a)+'</span>'; h+='</div>';
  }
  h+='<div class="sec">依据强度（可解释，非统计置信度）</div><ul class="tight">';
  for(const x of (ev.reasons||[])) h+='<li>'+esc(x)+'</li>'; h+='</ul>';
  if((rep.bindings||[]).length){
    h+='<div class="sec">槽位绑定（规则槽位 → IR 条件量）</div>';
    for(const b of rep.bindings)
      h+='<div class="q">'+esc(b.slot)+' = '+esc(b.value)+' ← '+esc(b.source)+
         (b.ir&&b.ir.length?'（'+esc(b.ir.map(x=>x.name+'/'+x.dim+'/'+x.role).join('；'))+'）':'')+
         (b.ambiguous_roles?' <b>角色歧义</b>':'')+'</div>';
  }
  if((rep.restored||[]).length){
    h+='<div class="sec">指代还原（显式记录，不引入新数值）</div>';
    for(const x of rep.restored) h+='<div class="near">'+esc(x.ref)+' → '+esc(x.value)+'：'+esc(x.why)+'</div>';
  }
  h+='<div class="sec">命中依据</div><ul class="tight">';
  h+='<li>已用数字：'+esc((rep.used_digits||[]).join('、')||'—')+'；未用：'+esc((rep.unused_digits||[]).join('、')||'无')+'</li>';
  h+='<li>守卫触发：'+esc([...new Set((rep.guards||[]).map(g=>g.status))].join('、')||'无')+'</li>';
  h+='<li>槽位/语义拒绝：'+esc((rep.rejects||[]).map(x=>x.rule+'（'+x.bad.map(b=>String(b).split(':')[0]).join('，')+'）').join('；')||'无')+'</li>';
  h+='<li>尝试语序：'+esc((rep.tried||[]).map(t=>t.kind+(t.hit?' ✓':'')).join(' → ')||'—')+'</li>';
  h+='<li>追踪记录：'+esc((rep.trace||[]).length)+' 条</li>';
  h+='</ul>';
  if((rep.pruned||[]).length){
    h+='<div class="sec">显式剔除的无关条件（实验开关，绝不静默）</div>';
    for(const p of rep.pruned) h+='<div class="near">剔除「'+esc(p.seg)+'」数字 '+esc((p.digits||[]).join('、'))+'：'+esc(p.why)+'</div>';
  }
  if(!r.ok&&(rep.nearest||[]).length){
    h+='<div class="sec">最接近的规则与缺失条件（语义评分，不猜测答案）</div>';
    for(const n of rep.nearest)
      h+='<div class="near"><b>'+esc(n.id)+'</b> · '+esc(n.name)+' · 匹配度 '+esc(n.score)+
         ' ｜ 所求 '+esc(n.asked_kind)+' / 所答 '+esc(n.answer_kind)+
         '<br>学段：'+esc(n.grade||'—')+' ｜ 需槽位 '+esc(n.need_slots)+' ｜ 已识别条件量 '+esc(n.found_quantities)+
         '<br>缺：'+esc((n.missing||[]).join('；')||'无明确缺失，需人工核对数量关系')+'</div>';
  }
  $('#semantic').innerHTML=h;
  $('#traceJson').textContent=JSON.stringify(rep,null,1);
}
function renderM1(r){
  const o=SJ.m1.observe(r.q||$('#q').value.trim(), r), ir=o.ir;
  $('#m1overview').innerHTML=[
    kv('IR 版本',o.m1_version),kv('迁移阶段',o.migration_stage),
    kv('IR 哈希',o.ir_hash),kv('输入哈希',o.input_hash),
    kv('条件量',o.quantity_count),kv('所求',ir.ask.target+' / '+ir.ask.dim),
    kv('角色',(o.roles||[]).join('、')||'—'),kv('量纲',(o.dims||[]).join('、')||'—'),
    kv('已用数字',(o.used_digits||[]).join('、')||'—'),kv('未用数字',(o.unused_digits||[]).join('、')||'无'),
    kv('决策参与','none（旁路只读）')
  ].join('');
  let h='<div class="sec">条件量（同值数字以 id 区分，source 均为 explicit）</div>';
  for(const q of ir.quantities)
    h+='<div class="q">'+esc(q.id)+' ｜ '+esc(q.value)+esc(q.unit)+' ｜ '+esc(q.dim)+' ｜ 角色 '+esc(q.role)+
       ' ｜ 锚点 '+esc(q.anchor)+' ｜ 句'+esc(q.clause)+' ｜ '+esc(q.source)+'</div>';
  if(!ir.quantities.length) h+='<div class="sub">未识别到显式条件量。</div>';
  h+='<div class="sec">分句</div>';
  for(const c of ir.clauses)
    h+='<div class="q"><i>句'+(c.idx+1)+'</i>'+esc(c.text)+
       (c.anchor?' <span class="tag">'+esc(c.anchor)+'</span>':'')+
       (c.is_question?' <span class="tag">问句</span>':'')+
       (c.is_scene?' <span class="tag">情景</span>':'')+'</div>';
  if((o.scene_dropped||[]).length)
    h+='<div class="sec">观测到的无关情景（仅记录，不剔除）</div><div class="sub">'+esc(o.scene_dropped.join('；'))+'</div>';
  h+='<div class="sec">说明</div><div class="sub">'+esc(o.note)+'；关系式与 EvalIR 协议已在 M1 定义，M2 起接入规划器。</div>';
  $('#m1body').innerHTML=h;
}
function go(){
  const q=$('#q').value.trim();
  if(!q){ $('#out').textContent='请先输入题目。'; toast('请先输入题目。',true); return; }
  const opts={mode:$('#mode').value,answer_only:$('#answerOnly').checked,
              verify:!$('#hideVerify').checked,pruneUnrelated:$('#prune').checked};
  const r=P.solve(q,opts); LAST=r;
  $('#out').textContent=r.text||'（无输出）';
  const ev=r.report?r.report.evidence:{};
  toast(r.ok?('已解答 · 依据强度 '+ev.heuristic_score+'（'+ev.basis+'）· 输入哈希 '+r.report.input_hash)
            :'未覆盖：不猜测条件；请看报告中的语义拒绝与「最接近规则」。',!r.ok);
  renderSemantic(r); r.q=q; renderM1(r); window.__last=r;
}
function resetAll(){
  $('#q').value=''; $('#out').textContent='等待输入题目…';
  $('#semantic').innerHTML='<div class="sub">解答后显示分句、量与量纲、锚点、所求语义、守卫、候选与命中追踪。</div>';
  $('#overview').innerHTML=''; $('#traceJson').textContent='—'; $('#testOut').textContent='尚未运行检测。';
  $('#customMsg').textContent=''; $('#status').className=''; LAST=null; window.__last=null;
  $('#m1overview').innerHTML=''; $('#m1body').innerHTML='<div class="sub">解答后显示分句、条件量（id / 数值 / 单位 / 量纲 / 角色 / 锚点 / 来源）、所求与未用数字。</div>';
  toast('已清空全部面板与状态。');
}
function runSelfTest(){
  const x=P.regression();
  $('#testOut').textContent='[统一回归护栏 · 报告 v'+MANIFEST.report_version+'] '+MANIFEST.version+' · manifest '+MANIFEST.engine_sha256+
    ' / '+MANIFEST.wasm_sha256+' · 规则 '+MANIFEST.rules+' · 题库 '+MANIFEST.selftest+'\n'+
    x.total+' 题：PASS '+x.pass+' / 差异 '+x.wrong+
    (x.bad.length?'\n'+x.bad.map(b=>'· '+b.q+' 期望'+b.expect+' 得'+b.got).join('\n'):'\n全部通过；与 Flash / Python 版结果、答句逐题一致。');
}
function runAdv(){
  const x=P.adversarial();
  $('#testOut').textContent='[对抗错答回归] 老板第一轮实证错答 + 边界用例 '+x.total+' 道：PASS '+x.pass+' / FAIL '+x.fail+'\n'+
    x.recs.map(r=>'· '+(r.ok?'PASS':'FAIL')+' ['+r.kind+'] '+r.why+' → '+(r.rule||'未覆盖')+' '+(r.result||'')).join('\n')+
    '\n硬指标：条件不足必须不猜测；改写命中必须带完整 trace。';
}
function runPara(){
  const x=P.paraphraseCheck();
  let t='[人工语序改写] '+x.total+' 组：PASS '+x.pass+' / 错答 '+x.wrong+' / 经归一命中 '+x.rewritten+'\n';
  for(const r of x.recs) t+='· '+(r.rewritten?'归一':'原序')+' 原'+r.baseline+' → 改写'+r.paraphrase+' '+(r.base_ok&&r.para_ok?'PASS':(r.wrong?'错答':'未覆盖'))+'\n';
  t+='硬指标：错答必须为 0；宁可输出「暂未覆盖」，不给错误解答。';
  $('#testOut').textContent=t;
}
function runLint(){
  let n=0,issues=[],checked=0;
  for(const c of SELFTEST.cases){
    const r=P.solve(c.q); if(!r.ok)continue; checked++;
    let b=[];
    if(!r.multi){
      b=SJ.checkNorms(r.text,'');
      const ans=(r.text.split('\n').filter(x=>x.startsWith('答：'))[0]||''), u=r.unit||'';
      if(u&&!u.includes('|')&&!ans.includes(u)&&!ans.includes('%')&&!ans.includes('π')
         &&!/\d+\/\d+/.test(ans)&&!/几分之几|百分|率|倍|比例尺|比值/.test(c.q)) b.push('答句缺单位 '+u);
      const rule=SJ.rules.find(x=>x.id===r.rule);
      if(rule&&rule.proportion)b.push(...SJ.checkProportionLayout(r.text));
    }else{
      const sp=SJ.splitSubquestions(c.q);
      b=SJ.checkMultiLayout(r.text,sp?sp[1].map(x=>x[0]):[]);
    }
    if(b.length){issues.push('· '+c.q.slice(0,40)+'：'+b.join('，'));n++;}
  }
  $('#testOut').textContent='[书写规范 Lint] 全量 '+checked+' 题，问题 '+n+'\n'+
    (issues.slice(0,10).join('\n')||'苏教版书写规范、解比例五步排版、分小问答句均通过。');
}
function renderRules(){
  const key=$('#ruleSearch').value.trim();
  const arr=SJ.rules.filter(r=>!key||(r.name+' '+r.id+' '+(r.model||'')+' '+(r.grade||'')).includes(key));
  $('#ruleCount').textContent='显示 '+arr.length+' / '+P.ruleCount()+' 条'+
    (P.customRules().length?'（本次会话试加：'+P.customRules().join('、')+'）':'');
  $('#rulesList').innerHTML=arr.slice(0,200).map(r=>'<div class="rule-item"><b>'+esc(r.id)+'</b> '+esc(r.name)+
    ' <span>· '+esc(r.grade||'')+' · p'+esc(r.priority)+'</span><br><span>'+esc(r.model||'')+'</span></div>').join('');
}
$('#go').onclick=go; $('#clear').onclick=resetAll;
document.addEventListener('keydown',e=>{ if((e.ctrlKey||e.metaKey)&&e.key==='Enter'){ e.preventDefault(); go(); } });
$('#copy').onclick=()=>{
  const t=$('#out').textContent;
  if(navigator.clipboard&&navigator.clipboard.writeText){ navigator.clipboard.writeText(t).then(()=>toast('已复制到剪贴板。')).catch(()=>fallbackCopy(t)); }
  else fallbackCopy(t);
};
function fallbackCopy(t){
  const ta=document.createElement('textarea'); ta.value=t; ta.style.position='fixed'; ta.style.opacity='0';
  document.body.appendChild(ta); ta.select();
  try{ document.execCommand('copy'); toast('已复制（兼容模式）。'); }catch(e){ toast('复制失败，请手动选择文本。',true); }
  document.body.removeChild(ta);
}
$('#download').onclick=()=>dl('Mathematician_Pro_v0.2.0_解答.txt',$('#out').textContent);
$('#reportDown').onclick=()=>{ if(LAST&&LAST.report)dl('Mathematician_Pro_v0.2.0_报告.json',JSON.stringify(LAST.report,null,1),'application/json'); };
$('#selftest').onclick=runSelfTest; $('#advTest').onclick=runAdv; $('#paraTest').onclick=runPara; $('#lintTest').onclick=runLint;
$('#ruleSearch').oninput=renderRules;
$('#ruleExport').onclick=()=>dl('Mathematician_Pro_v0.2.0_rules.json',JSON.stringify(SJ.rules,null,1),'application/json');
$('#addRule').onclick=()=>{
  try{ const x=P.addRule($('#customRule').value);
       $('#customMsg').textContent='已加入 '+x.added+'，当前 '+x.ruleCount+' 条；回归守卫核对 '+x.regression_checked+' 题无变化。';
       renderRules(); }
  catch(e){ $('#customMsg').textContent='校验/回归守卫拒绝：'+e.message; }
};
$('#removeRule').onclick=()=>{
  const c=P.customRules();
  try{ for(const id of c.slice())P.removeRule(id); $('#customMsg').textContent='已移除 '+c.length+' 条，回到 '+P.ruleCount+' 条。'; renderRules(); }
  catch(e){ $('#customMsg').textContent='移除失败：'+e.message; }
};
renderBadges(); renderExamples(); renderRules();
$('#q').value='鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？'; go();
</script>
</body>
</html>
'''

html = (TEMPLATE.replace('__ENGINE__', ENGINE).replace('__SELFTEST__', SELFTEST)
        .replace('__MANIFEST__', MANIFEST_JSON)
        .replace('__VERSION__', MANIFEST['version'])
        .replace('__TOTAL__', str(MANIFEST['selftest'])))
out = '/data/workspace/Mathematician_Pro_v0.2.0-beta.html'
open(out, 'w', encoding='utf-8').write(html)
print('生成', out, len(html.encode('utf-8')), '字节', '| manifest', MANIFEST['engine_sha256'])
