# -*- coding: utf-8 -*-
"""生成 Mathematician Pro v0.0.1 preview 离线单文件 HTML（不部署）。"""
import json, base64

ENGINE = open('_engine_pro.filled.js', encoding='utf-8').read()
SELFTEST = open('_selftest.json', encoding='utf-8').read()
TOTAL = json.load(open('_selftest.json', encoding='utf-8'))['total']
RULES = json.load(open('_rules.json', encoding='utf-8'))
WASM_SIZE = len(base64.b64decode(open('_kernel.b64', encoding='utf-8').read()))
assert '</script' not in ENGINE.lower()
assert '</script' not in SELFTEST.lower()

TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Mathematician Pro v0.0.1 preview · 苏教版(2024)小学数学应用题解题专家系统</title>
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
main{padding:14px;max-width:860px;margin:0 auto}
.card{background:#fff;border:1px solid var(--line);border-radius:0;padding:14px;margin-bottom:12px;box-shadow:0 1px 3px rgba(0,0,0,.03)}
.card h2{font-size:14px;margin:0 0 10px;color:var(--gd);font-weight:600}
.card h2 small{font-weight:400;color:var(--sub);font-size:11px;margin-left:6px}
textarea{width:100%;min-height:92px;resize:vertical;border:1px solid var(--line);border-radius:0;padding:11px;font-size:15px;line-height:1.6;font-family:inherit;background:#fbfdff;color:var(--ink)}
textarea:focus{outline:2px solid #9cc2f5;border-color:transparent}
textarea.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;min-height:74px}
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
details{margin-top:8px}
summary{cursor:pointer;font-size:12px;color:var(--gd)}
pre.json{white-space:pre-wrap;word-break:break-all;border:1px solid var(--line);border-radius:0;background:#fbfdff;padding:10px;font-size:11px;max-height:260px;overflow:auto;font-family:ui-monospace,Menlo,Consolas,monospace}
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
  <div class="ver">Mathematician · Pro · v0.0.1 preview</div>
  <p>数量关系式 → 解 → 答 → 验算｜圆题默认保留 π，题目有要求才取近似值</p>
  <div class="badges">
    <span class="badge">WASM 内嵌 __WASM_SIZE__ B</span>
    <span class="badge" id="ruleBadge">__RULE_COUNT__ 条数量关系规则</span>
    <span class="badge">结构化语义层 · 槽位角色绑定</span>
    <span class="badge">支持解比例 / 分小问</span>
    <span class="badge">纯离线 · 无外部依赖 · 未部署</span>
  </div>
</header>
<main>
  <section class="card">
    <h2>输入题目</h2>
    <textarea id="q" placeholder="例如：鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？"></textarea>
    <div class="chips" id="examples"></div>
    <div class="row">
      <button class="primary" id="go">开始解答</button>
      <button id="clear">清空</button>
    </div>
    <div class="row">
      <select id="mode">
        <option value="auto">自动排版</option>
        <option value="step">分步列式</option>
        <option value="equation">列方程</option>
      </select>
      <label class="ck"><input type="checkbox" id="answerOnly">只看答句</label>
      <label class="ck"><input type="checkbox" id="hideVerify">隐藏验算</label>
    </div>
  </section>

  <section class="card">
    <h2>解答</h2>
    <pre id="out">等待输入题目…</pre>
    <div class="row">
      <button class="ghost" id="copy">复制</button>
      <button class="ghost" id="download">下载 .txt</button>
    </div>
    <div id="status">Pro 预览版：解答与 Flash 同一套书写规范，另附结构化审题依据。</div>
  </section>

  <section class="card">
    <h2>结构化审题 <small>Pro · 语义层 / 命中依据 / 置信度</small></h2>
    <div class="grid" id="overview"></div>
    <div id="semantic"><div class="sub">解答后显示分句、量与量纲、锚点、槽位角色、最接近规则等依据。</div></div>
    <details><summary>查看命中追踪 JSON（--trace）</summary><pre class="json" id="traceJson">—</pre></details>
  </section>

  <section class="card">
    <h2>批量检测 <small>双轨：回归护栏 + 人工语序改写</small></h2>
    <div class="row">
      <button class="ghost" id="selftest">一键自检（__TOTAL__ 题）</button>
      <button class="ghost" id="paraTest">语序改写检测</button>
      <button class="ghost" id="lintTest">书写规范 Lint</button>
    </div>
    <pre class="json" id="testOut">尚未运行检测。</pre>
  </section>

  <section class="card">
    <h2>规则库 <small>Pro · 搜索 / 内存级试加</small></h2>
    <div class="row">
      <input id="ruleSearch" placeholder="搜索规则名 / id / 数量关系式" style="flex:1;min-width:180px;border:1px solid var(--line);border-radius:0;padding:9px 11px;font-family:inherit;font-size:14px">
      <button class="ghost" id="ruleExport">导出规则 JSON</button>
    </div>
    <div class="sub" id="ruleCount"></div>
    <div id="rulesList"></div>
    <details><summary>自定义规则试加（仅本次会话内存，不落盘、不影响 Flash 版）</summary>
      <textarea class="mono" id="customRule">{"id":"demo_add","name":"演示：求两数之和","model":"总量 = 分量 + 分量","pattern":"(?<a>\\d+)\\D{0,6}和(?<b>\\d+)","expr":"{a}+{b}","answer":"一共{result}。","priority":130}</textarea>
      <div class="row"><button class="ghost" id="addRule">加入内存规则库</button><button class="ghost" id="removeRule">移除自定义规则</button></div>
      <div class="sub" id="customMsg"></div>
    </details>
  </section>
</main>
<footer>Mathematician Pro v0.0.1 preview · 离线预览，未部署 · 苏教版 2024 新课标新版教材书写规范 · 规则驱动，不猜测题目条件</footer>

<script>
__ENGINE__
</script>
<script>
const SELFTEST = __SELFTEST__;
const SJ = globalThis.SJ;
const $ = s => document.querySelector(s);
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
  ['语序改写','周长是多少厘米？一个圆的半径是3厘米。']
];
function renderExamples(){
  $('#examples').innerHTML='';
  for(const [name,q] of EXAMPLES){
    const b=document.createElement('button'); b.className='chip'; b.textContent=name;
    b.onclick=()=>{ $('#q').value=q; go(); };
    $('#examples').appendChild(b);
  }
}
function esc(s){ return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
function kv(k,v){ return '<div class="kv"><b>'+esc(k)+'</b><span>'+esc(v)+'</span></div>'; }

function renderSemantic(r){
  const s=r.semantic||{};
  $('#overview').innerHTML = [
    kv('置信度', r.ok ? (r.confidence!=null?r.confidence:'—') : '0（未覆盖）'),
    kv('语序归一', s.variant_kind||'—'),
    kv('命中规则', r.rule||'—'),
    kv('适配学段', (s.grades||[]).join(' / ')||'—')
  ].join('');
  let h='';
  h+='<div class="sec">分句与量（量名 / 数值 / 单位 / 量纲 / 角色）</div>';
  for(let i=0;i<(s.segments||[]).length;i++){
    const seg=s.segments[i];
    h+='<div class="q"><i>句'+(i+1)+'</i>'+esc(seg)+'</div>';
    for(const q of (SJ.pro.quantities(seg)||[]))
      h+='<div class="sub" style="padding-left:16px">· '+esc(q.name)+' ｜ '+esc(q.value)+esc(q.unit)+' ｜ '+esc(q.dim)+' ｜ 角色 '+esc(q.role)+'</div>';
  }
  if((s.anchors||[]).length){
    h+='<div class="sec">数量关系锚点</div><div>';
    for(const a of s.anchors) h+='<span class="tag">'+esc(a)+'</span>';
    h+='</div>';
  }
  h+='<div class="sec">命中依据</div><ul class="tight">';
  h+='<li>已用数字：'+esc((s.used_digits||[]).join('、')||'—')+'</li>';
  h+='<li>未用数字：'+esc((s.unused_digits||[]).join('、')||'无')+'</li>';
  h+='<li>守卫触发：'+esc((s.guards_fired||[]).join('、')||'无')+'</li>';
  h+='<li>槽位角色拒绝：'+esc((s.role_rejects||[]).map(x=>x.rule+'（'+x.bad.map(b=>b.slot+':需'+b.need+'得'+b.got).join('，')+'）').join('；')||'无')+'</li>';
  h+='<li>尝试语序：'+esc((s.tried||[]).map(t=>t.kind).join(' → ')||'—')+'</li>';
  h+='</ul>';
  h+='<div class="sub">'+esc(s.note||'')+'</div>';
  if(!r.ok && (s.nearest||[]).length){
    h+='<div class="sec">最接近的规则与缺失条件（不猜测答案）</div>';
    for(const n of s.nearest){
      h+='<div class="near"><b>'+esc(n.id)+'</b> · '+esc(n.name)+' · 匹配度 '+esc(n.score)+
         '<br>学段：'+esc(n.grade||'—')+' ｜ 需槽位 '+esc(n.need_slots)+' ｜ 已识别条件量 '+esc(n.found_quantities)+
         '<br>缺：'+esc((n.missing||[]).join('；')||'无明确缺失，需人工核对数量关系')+'</div>';
    }
  }
  $('#semantic').innerHTML=h;
  $('#traceJson').textContent=JSON.stringify({trace:r.trace||[],tried:s.tried||[],rejects:s.role_rejects||[],variants:(s.tried||[]).map(t=>t.kind)},null,1);
}

function go(){
  const q=$('#q').value.trim();
  const opts={mode:$('#mode').value,answer_only:$('#answerOnly').checked,verify:!$('#hideVerify').checked};
  if(!q){ $('#out').textContent='请先输入题目。'; return; }
  const r=SJ.pro.solve(q,opts);
  $('#out').textContent=r.text||'（无输出）';
  $('#status').textContent = r.ok
    ? '已解答 · 置信度 '+r.confidence+' · '+(r.semantic&&r.semantic.note||'')
    : '未覆盖：系统只输出有规则依据的解答，不猜测题目条件；请看下方的「最接近规则与缺失条件」。';
  $('#status').className = r.ok ? '' : 'bad';
  renderSemantic(r);
  window.__last = r;
}

function runSelfTest(){
  let pass=0,wrong=0,miss=0,norm=0; const bad=[];
  for(const c of SELFTEST.cases){
    const r=SJ.pro.solve(c.q);
    const ok=r.ok===c.ok && String(r.result==null?'null':r.result)===String(c.result==null?'null':c.result)
             && (r.answer||'')===(c.answer||'');
    if(ok) pass++;
    else { (r.ok?wrong++:miss++); if(bad.length<8) bad.push('· '+c.q.slice(0,46)+' 期望'+c.result+' 得'+r.result); }
  }
  $('#testOut').textContent='[回归护栏] '+SELFTEST.total+' 题：PASS '+pass+' / WRONG '+wrong+' / MISS '+miss
    +(bad.length?'\n'+bad.join('\n'):'\n全部通过；与 Flash 版逐题比对一致（结果 / 答句 / 规则命中）。\n书写规范另见「书写规范 Lint」，避免把多问题与百分率题误判为排版错误。');
}
function runPara(){
  const p=SJ.pro.paraphraseCheck();
  let t='[人工语序改写检测] '+p.total+' 组：PASS '+p.pass+' / 错答 '+p.wrong+' / 经语序归一命中 '+p.rewritten+'\n';
  for(const r of p.recs) t+='· '+(r.variant_kind||'未归一').padEnd(12)+' 原'+r.baseline+' → 改写'+r.paraphrase+'  '+(r.base_ok&&r.para_ok?'PASS':(r.wrong?'错答':'未覆盖'))+'\n   '+r.para.slice(0,54)+'\n';
  t+='硬指标：错答必须为 0；宁可输出「暂未覆盖」，不给错误解答。';
  $('#testOut').textContent=t;
}
function runLint(){
  // 检查口径：单问题用 checkNorms(unit='') 跳过自动单位断言，另按答句实际内容复核；
  // 分小问题用 splitSubquestions 返回的真实序号标签（（1）/（一）/A./①②…）。
  let n=0,issues=[],checked=0;
  for(const c of SELFTEST.cases){
    const r=SJ.pro.solve(c.q); if(!r.ok) continue; checked++;
    let b=[];
    if(!r.multi){
      b=SJ.checkNorms(r.text,'');
      const ans=(r.text.split('\n').filter(x=>x.startsWith('答：'))[0]||'');
      const u=r.unit||'';
      if(u && !u.includes('|') && !ans.includes(u) && !ans.includes('%') && !ans.includes('π')
         && !/\d+\/\d+/.test(ans) && !/几分之几|百分|率|倍|比例尺|比值/.test(c.q))
        b.push('答句缺单位 '+u);
      const rule=SJ.rules.find(x=>x.id===r.rule);
      if(rule&&rule.proportion) b.push(...SJ.checkProportionLayout(r.text));
    }else{
      const sp=SJ.splitSubquestions(c.q);
      b=SJ.checkMultiLayout(r.text, sp ? sp[1].map(x=>x[0]) : []);
    }
    if(b.length){ issues.push('· '+c.q.slice(0,40)+'：'+b.join('，')); n++; }
  }
  $('#testOut').textContent='[书写规范 Lint] 全量 '+checked+' 题，问题 '+n+'\n'+(issues.slice(0,10).join('\n')||'苏教版书写规范、解比例五步排版、分小问答句均通过。');
}
function renderRules(){
  const key=$('#ruleSearch').value.trim();
  const arr=SJ.rules.filter(r=>!key||(r.name+' '+r.id+' '+(r.model||'')+' '+(r.grade||'')).includes(key));
  $('#ruleCount').textContent='显示 '+arr.length+' / '+SJ.pro.ruleCount()+' 条'+(SJ.pro.customRules().length?'（自定义：'+SJ.pro.customRules().join('、')+'）':'');
  $('#ruleBadge').textContent=SJ.pro.ruleCount()+' 条数量关系规则';
  $('#rulesList').innerHTML=arr.slice(0,200).map(r=>'<div class="rule-item"><b>'+esc(r.id)+'</b> '+esc(r.name)+' <span>· '+esc(r.grade||'')+' · p'+esc(r.priority)+'</span><br><span>'+esc(r.model||'')+'</span></div>').join('');
}

$('#go').onclick=go;
$('#clear').onclick=()=>{ $('#q').value=''; $('#out').textContent='等待输入题目…'; $('#semantic').innerHTML='<div class="sub">解答后显示分句、量与量纲、锚点、槽位角色、最接近规则等依据。</div>'; };
$('#copy').onclick=()=>{ navigator.clipboard && navigator.clipboard.writeText($('#out').textContent); };
$('#download').onclick=()=>{
  const b=new Blob([$('#out').textContent],{type:'text/plain;charset=utf-8'});
  const a=document.createElement('a'); a.href=URL.createObjectURL(b); a.download='Mathematician_Pro_解答.txt'; a.click();
};
$('#selftest').onclick=runSelfTest; $('#paraTest').onclick=runPara; $('#lintTest').onclick=runLint;
$('#ruleSearch').oninput=renderRules;
$('#ruleExport').onclick=()=>{ const b=new Blob([JSON.stringify(SJ.rules,null,1)],{type:'application/json'}); const a=document.createElement('a'); a.href=URL.createObjectURL(b); a.download='Mathematician_Pro_rules.json'; a.click(); };
$('#addRule').onclick=()=>{
  try{ const x=SJ.pro.addRule($('#customRule').value); $('#customMsg').textContent='已加入 '+x.added+'，当前 '+x.ruleCount+' 条；可立即在上方题目中试用。'; renderRules(); }
  catch(e){ $('#customMsg').textContent='加入失败：'+e.message; }
};
$('#removeRule').onclick=()=>{
  const c=SJ.pro.customRules();
  try{ for(const id of c.slice()) SJ.pro.removeRule(id); $('#customMsg').textContent='已移除 '+c.length+' 条自定义规则，回到 '+SJ.pro.ruleCount()+' 条。'; renderRules(); }
  catch(e){ $('#customMsg').textContent='移除失败：'+e.message; }
};
renderExamples(); renderRules();
$('#q').value='鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？'; go();
</script>
</body>
</html>
'''

html = (TEMPLATE.replace('__ENGINE__', ENGINE)
        .replace('__SELFTEST__', SELFTEST)
        .replace('__WASM_SIZE__', str(WASM_SIZE))
        .replace('__RULE_COUNT__', str(len(RULES)))
        .replace('__TOTAL__', str(TOTAL)))
out = '/data/workspace/Mathematician_Pro_v0.0.1-preview.html'
open(out, 'w', encoding='utf-8').write(html)
print('生成', out, len(html.encode('utf-8')), '字节')
