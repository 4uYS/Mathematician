# -*- coding: utf-8 -*-
"""生成 Mathematician Pro v0.0.1 preview + Sketch 0.1 离线单文件 HTML（不部署）。"""
import json, base64

ENGINE = open('_engine_pro.filled.js', encoding='utf-8').read()
SKETCH_JS = open('_sketch.js', encoding='utf-8').read()
SKETCH_CASES = open('_sketch_cases.js', encoding='utf-8').read()
D = json.load(open('_selftest.json', encoding='utf-8'))
SK = json.load(open('_sketch_baseline.json', encoding='utf-8'))
CASES = [{'q': c['q'], 'result': c['result'], 'answer': c['answer'], 'ok': c['ok'],
          'multi': c.get('multi', False), 'sub_count': c.get('sub_count')} for c in D['cases']]
CASES += [{'q': c['q'], 'result': c['result'], 'answer': c['answer'], 'ok': c['ok'],
           'multi': c.get('multi', False), 'sub_count': c.get('sub_count')} for c in SK]
SELFTEST = json.dumps({'title': 'Mathematician Pro + Sketch 0.1 回归题库',
                       'total': len(CASES), 'cases': CASES},
                      ensure_ascii=False, separators=(',', ':'))
TOTAL = len(CASES)
RULES = json.load(open('_rules.json', encoding='utf-8'))
WASM_SIZE = len(base64.b64decode(open('_kernel.b64', encoding='utf-8').read()))
for x in (ENGINE, SKETCH_JS, SKETCH_CASES, SELFTEST):
    assert '</script' not in x.lower(), '内嵌脚本含 </script，需转义'

TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Mathematician Pro v0.0.1 preview + Sketch 0.1</title>
<style>
:root{--g:#1a73e8;--gd:#1558c9;--gl:#eaf2fe;--ink:#1c2b3a;--sub:#64748b;--line:#dce6f2;--bg:#ffffff;--warn:#b45309}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;font-size:15px;line-height:1.6}
header{background:linear-gradient(135deg,#2f7de1,#1558c9);color:#fff;padding:18px 16px 14px;border-radius:0;box-shadow:0 3px 12px rgba(21,88,201,.18)}
header h1{margin:0;font-size:17px;font-weight:600}
header .ver{margin:4px 0 0;font-size:13px;opacity:.95;letter-spacing:.5px}
header p{margin:4px 0 0;font-size:12px;opacity:.9}
.badges{margin-top:9px;display:flex;flex-wrap:wrap;gap:6px}
.badge{background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.28);border-radius:0;padding:2px 9px;font-size:11px}
main{padding:14px;max-width:880px;margin:0 auto}
.card{background:#fff;border:1px solid var(--line);border-radius:0;padding:14px;margin-bottom:12px;box-shadow:0 1px 3px rgba(0,0,0,.03)}
.card h2{font-size:14px;margin:0 0 10px;color:var(--gd);font-weight:600}
.card h2 small{font-weight:400;color:var(--sub);font-size:11px;margin-left:6px}
textarea{width:100%;resize:vertical;border:1px solid var(--line);border-radius:0;padding:11px;font-size:14px;line-height:1.6;font-family:inherit;background:#fbfdff;color:var(--ink)}
textarea.code{min-height:200px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px}
textarea:focus{outline:2px solid #9cc2f5;border-color:transparent}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
button,select,input[type=text]{font-family:inherit;font-size:14px;border-radius:0;padding:9px 15px;border:1px solid var(--line);background:#fff;color:var(--ink);cursor:pointer}
button:active{transform:scale(.97)}
.primary{background:var(--g);border-color:var(--g);color:#fff;font-weight:600;flex:1}
.primary:hover{background:var(--gd)}
.ghost{background:var(--gl);border-color:#c9dcf7;color:var(--gd)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.chip{background:var(--gl);border:1px solid #c9dcf7;color:var(--gd);border-radius:0;padding:4px 9px;font-size:12px;cursor:pointer}
label.ck{display:inline-flex;align-items:center;gap:5px;font-size:13px;color:var(--sub)}
pre.out{white-space:pre-wrap;word-break:break-word;border:1px solid var(--line);border-radius:0;background:#fbfdff;padding:13px;margin:0;min-height:60px;font-size:14px;line-height:1.75;font-family:inherit}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin-bottom:10px}
.kv{background:#fbfdff;border:1px solid var(--line);border-radius:0;padding:8px 10px}
.kv b{display:block;font-size:11px;color:var(--sub);font-weight:400}
.kv span{font-size:14px;color:var(--gd);font-weight:600}
.sub{font-size:12px;color:var(--sub)}
.sec{margin:12px 0 5px;font-size:12px;color:var(--gd);font-weight:600;border-left:3px solid var(--g);padding-left:7px}
ul.tight{margin:4px 0;padding-left:20px;font-size:13px}
.tag{display:inline-block;background:var(--gl);border:1px solid #c9dcf7;color:var(--gd);border-radius:0;padding:1px 7px;font-size:11px;margin:2px 4px 2px 0}
.q{font-size:13px;margin:3px 0;padding:5px 8px;background:#fbfdff;border:1px solid var(--line);border-radius:0}
.near{border:1px solid #f0d9b5;background:#fffbf3;border-radius:0;padding:8px 10px;margin:5px 0;font-size:12px}
.near b{color:var(--warn)}
.err{border:1px solid #f0c9b5;background:#fff8f3;color:var(--warn);border-radius:0;padding:8px 10px;font-size:12px}
.ok{border:1px solid #c9e3c9;background:#f6fdf6;color:#157347;border-radius:0;padding:8px 10px;font-size:12px}
#svgBox{border:1px solid var(--line);border-radius:0;margin-top:10px;padding:8px;background:#fff}
#svgBox svg{display:block}
details{margin-top:8px}
summary{cursor:pointer;font-size:12px;color:var(--gd)}
pre.json{white-space:pre-wrap;word-break:break-all;border:1px solid var(--line);border-radius:0;background:#fbfdff;padding:10px;font-size:11px;max-height:260px;overflow:auto;font-family:ui-monospace,Menlo,Consolas,monospace}
#rulesList{max-height:240px;overflow:auto;margin-top:8px}
.rule-item{border-bottom:1px solid var(--line);padding:6px 4px;font-size:12px}
.rule-item b{color:var(--gd)}
#status{font-size:12px;margin-top:8px;color:var(--sub)}
#status.bad{color:var(--warn)}
footer{text-align:center;font-size:11px;color:var(--sub);padding:16px 12px 28px}
</style>
</head>
<body>
<header>
  <h1>苏教版(2024)小学数学应用题解题专家系统</h1>
  <div class="ver">Mathematician · Pro · v0.0.1 preview　+　Sketch 0.1</div>
  <p>数量关系式 → 解 → 答 → 验算｜圆题默认保留 π，题目有要求才取近似值</p>
  <div class="badges">
    <span class="badge">WASM 内嵌 __WASM_SIZE__ B</span>
    <span class="badge" id="ruleBadge">__RULE_COUNT__ 条数量关系规则</span>
    <span class="badge">Sketch 0.1 图形描述语言</span>
    <span class="badge">结构化语义层 · 槽位角色绑定</span>
    <span class="badge">纯离线 · 无外部依赖 · 未部署</span>
  </div>
</header>
<main>
  <section class="card">
    <h2>Sketch 图形描述 <small>类 HTML 的声明式标记语言 · 用文本把图画出来</small></h2>
    <textarea class="code" id="sketch" spellcheck="false"></textarea>
    <div class="chips" id="sketchExamples"></div>
    <div class="row">
      <button class="primary" id="skGo">解析并解答</button>
      <button class="ghost" id="skCheck">仅校验</button>
      <button id="skClear">清空</button>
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
    <div id="skCheckOut"></div>
    <div class="sec">图形预览（SVG，由 Sketch 自动渲染，用于人工核对是不是你心中的那张图）</div>
    <div id="svgBox"><div class="sub">等待解析…</div></div>
  </section>

  <section class="card">
    <h2>解答 <small>Sketch → IR → 规范化题干 → 数量关系式 → 解 → 答 → 验算</small></h2>
    <div class="sec">规范化题干（交给规则引擎的文字接口）</div>
    <pre class="out" id="derived" style="min-height:0;font-size:13px">—</pre>
    <div class="sec">解答</div>
    <pre class="out" id="out">等待输入 Sketch…</pre>
    <div class="row">
      <button class="ghost" id="copy">复制</button>
      <button class="ghost" id="download">下载 .txt</button>
    </div>
    <div id="status">Pro 预览版 · 结构化语义层；未覆盖时不猜测条件。</div>
  </section>

  <section class="card">
    <h2>结构化审题 <small>Sketch IR / 关系推导 / 命中依据 / 置信度</small></h2>
    <div class="grid" id="overview"></div>
    <div id="semantic"><div class="sub">解析后显示图形清单、关系推导、量纲角色、锚点、最接近规则等依据。</div></div>
    <details><summary>查看 IR JSON 与命中追踪</summary><pre class="json" id="traceJson">—</pre></details>
  </section>

  <section class="card">
    <h2>批量检测 <small>双轨：回归护栏 + 人工编制图形题</small></h2>
    <div class="row">
      <button class="ghost" id="selftest">一键自检（__TOTAL__ 题）</button>
      <button class="ghost" id="skTest">Sketch 15 题检测</button>
      <button class="ghost" id="lintTest">书写规范 Lint</button>
      <button class="ghost" id="paraTest">语序改写检测</button>
    </div>
    <pre class="json" id="testOut">尚未运行检测。</pre>
  </section>

  <section class="card">
    <h2>规则库 <small>搜索 / 导出</small></h2>
    <div class="row">
      <input type="text" id="ruleSearch" placeholder="搜索规则名 / id / 数量关系式" style="flex:1;min-width:180px">
      <button class="ghost" id="ruleExport">导出规则 JSON</button>
    </div>
    <div class="sub" id="ruleCount"></div>
    <div id="rulesList"></div>
  </section>
</main>
<footer>Mathematician Pro v0.0.1 preview + Sketch 0.1 · 离线预览，未部署 · 苏教版 2024 新课标新版教材书写规范 · 规则驱动，不猜测题目条件</footer>

<script>
__ENGINE__
</script>
<script>
__SKETCH_JS__
</script>
<script>
__SKETCH_CASES__
const SELFTEST = __SELFTEST__;
const SJ = globalThis.SJ, SK = globalThis.Sketch;
const $ = s => document.querySelector(s);
const EXAMPLES = SKETCH_CASES.map(c => [c.id, c.xml]);
function esc(s){ return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
function kv(k,v){ return '<div class="kv"><b>'+esc(k)+'</b><span>'+esc(v)+'</span></div>'; }
function renderExamples(){
  $('#sketchExamples').innerHTML='';
  for(const [name,xml] of EXAMPLES){
    const b=document.createElement('button'); b.className='chip'; b.textContent=name;
    b.onclick=()=>{ $('#sketch').value=xml; go(); };
    $('#sketchExamples').appendChild(b);
  }
}
function renderRules(){
  const key=$('#ruleSearch').value.trim();
  const arr=SJ.rules.filter(r=>!key||(r.name+' '+r.id+' '+(r.model||'')+' '+(r.grade||'')).includes(key));
  $('#ruleCount').textContent='显示 '+arr.length+' / '+SJ.rules.length+' 条';
  $('#rulesList').innerHTML=arr.slice(0,200).map(r=>'<div class="rule-item"><b>'+esc(r.id)+'</b> '+esc(r.name)+' <span>· '+esc(r.grade||'')+' · p'+esc(r.priority)+'</span><br><span>'+esc(r.model||'')+'</span></div>').join('');
}
function renderSemantic(r, parsed){
  const s=r.semantic||{}, ir=parsed.ir||{};
  $('#overview').innerHTML=[
    kv('置信度', r.ok?(r.confidence!=null?r.confidence:'—'):'0（未覆盖）'),
    kv('语序归一', s.variant_kind||'—'),
    kv('命中规则', r.rule||'—'),
    kv('适配学段', (s.grades||[]).join(' / ')||'—')
  ].join('');
  let h='<div class="sec">Sketch 图形清单</div>';
  for(const sh of (ir.shapes||[]))
    h+='<div class="q"><b>'+esc(sh.id||'（无 id）')+'</b> · '+esc(SK.SHAPE_CN[sh.type]||sh.type)+
       ' · '+esc(JSON.stringify(sh.props))+' '+esc(sh.unit||'')+
       (sh.derived&&sh.derived.length?'<br><span class="sub">推导：'+esc(sh.derived.join('；'))+'</span>':'')+'</div>';
  if((ir.regions||[]).length){
    h+='<div class="sec">阴影 / 区域运算</div>';
    for(const g of ir.regions) h+='<div class="q">'+esc(g.id)+'：'+esc(g.op)+'（'+esc(g.of)+' − '+esc((g.minus||[]).join(' − '))+'）</div>';
  }
  if((ir.asks||[]).length){
    h+='<div class="sec">所求</div>';
    for(let i=0;i<ir.asks.length;i++) h+='<div class="q">（'+(i+1)+'）'+esc(ir.asks[i].quantity)+' ← '+esc(ir.asks[i].target)+'</div>';
  }
  h+='<div class="sec">分句与量（量名 / 数值 / 单位 / 量纲 / 角色）</div>';
  for(let i=0;i<(s.segments||[]).length;i++){
    const seg=s.segments[i]; h+='<div class="q"><i>句'+(i+1)+'</i>'+esc(seg)+'</div>';
    for(const q of (SK?[]:[])) {}
    for(const q of (s.quantities||[])) {}
  }
  if((s.anchors||[]).length){
    h+='<div class="sec">数量关系锚点</div><div>';
    for(const a of s.anchors) h+='<span class="tag">'+esc(a)+'</span>'; h+='</div>';
  }
  h+='<div class="sec">命中依据</div><ul class="tight">';
  h+='<li>已用数字：'+esc((s.used_digits||[]).join('、')||'—')+'</li>';
  h+='<li>未用数字：'+esc((s.unused_digits||[]).join('、')||'无')+'</li>';
  h+='<li>守卫触发：'+esc((s.guards_fired||[]).join('、')||'无')+'</li>';
  h+='<li>槽位角色拒绝：'+esc((s.role_rejects||[]).length||'无')+'</li>';
  h+='</ul><div class="sub">'+esc(s.note||'')+'</div>';
  if(!r.ok&&(s.nearest||[]).length){
    h+='<div class="sec">最接近的规则与缺失条件（不猜测答案）</div>';
    for(const n of s.nearest)
      h+='<div class="near"><b>'+esc(n.id)+'</b> · '+esc(n.name)+' · 匹配度 '+esc(n.score)+
         '<br>缺：'+esc((n.missing||[]).join('；')||'需人工核对数量关系')+'</div>';
  }
  $('#semantic').innerHTML=h;
  $('#traceJson').textContent=JSON.stringify({ir:ir,trace:r.trace||[],tried:s.tried||[]},null,1);
}
function go(){
  const xml=$('#sketch').value.trim();
  const p=SK.parse(xml);
  $('#svgBox').innerHTML=p.svg||'<div class="sub">（无预览）</div>';
  $('#skCheckOut').innerHTML = p.ok
    ? '<div class="ok">校验通过 · '+esc(p.checks.join(' ／ '))+'</div>'
    : '<div class="err">校验未通过：'+esc(p.errors.join('；'))+'</div>';
  if(!p.ok){ $('#out').textContent='Sketch 校验未通过，请先修正语法。'; $('#derived').textContent='—'; $('#status').className='bad'; return; }
  const t=p.ir.derived_text;
  $('#derived').textContent=t;
  const opts={mode:$('#mode').value,answer_only:$('#answerOnly').checked,verify:!$('#hideVerify').checked};
  const r=SJ.pro.solve(t,opts);
  $('#out').textContent=r.text||'（无输出）';
  $('#status').textContent=r.ok?('已解答 · 置信度 '+r.confidence+' · '+(r.semantic&&r.semantic.note||''))
    :'未覆盖：系统只输出有规则依据的解答，不猜测题目条件；请看下方的「最接近规则与缺失条件」。';
  $('#status').className=r.ok?'':'bad';
  renderSemantic(r,p);
  window.__last=r;
}
function skCheck(){
  const p=SK.parse($('#sketch').value.trim());
  $('#skCheckOut').innerHTML=p.ok
    ? '<div class="ok">校验通过 · '+esc(p.checks.join(' ／ '))+'</div>'
    : '<div class="err">'+esc(p.errors.join('；'))+'</div>';
  $('#svgBox').innerHTML=p.svg||'';
  $('#derived').textContent=p.ir?p.ir.derived_text:'—';
}
function runSelfTest(){
  let pass=0,fails=[];
  for(const c of SELFTEST.cases){
    const r=SJ.pro.solve(c.q);
    const ok=String(r.result==null?'null':r.result)===String(c.result==null?'null':c.result)
      &&(r.answer||'')===(c.answer||'')&&r.ok===c.ok;
    if(ok)pass++;else if(fails.length<8)fails.push('· '+c.q.slice(0,44)+' 应'+c.result+' 得'+r.result);
  }
  $('#testOut').textContent='[回归护栏] '+SELFTEST.total+' 题（含 15 道 Sketch 图形题）：PASS '+pass
    +(fails.length?' / 差异 '+(SELFTEST.total-pass)+'\n'+fails.join('\n'):'\n全部通过，与 Python 版逐题一致（结果 / 答句 / 规则命中）。');
}
function runSketchTest(){
  let pass=0,wrong=0,miss=0,lines=[];
  for(const c of SKETCH_CASES){
    const p=SK.parse(c.xml);
    if(!p.ok){miss++;lines.push('· '+c.id+' 解析失败：'+p.errors.join('；'));continue;}
    const r=SJ.pro.solve(p.ir.derived_text);
    const ok=r.ok&&(String(r.result)===c.expect||(r.answer||'').includes(c.expect));
    if(ok)pass++;else if(r.ok)wrong++;else miss++;
    lines.push('· '+c.id+' '+(ok?'PASS':r.ok?'WRONG':'MISS')+'  '+esc(r.rule||'—')+'  '+(r.result||'—')+'  应 '+c.expect);
  }
  $('#testOut').textContent='[Sketch 15 题检测] PASS '+pass+' / WRONG '+wrong+' / MISS '+miss+'\n'+lines.join('\n')
    +'\n硬指标：错答必须为 0；圆题默认保留 π，题目写明 π取3.14 才取近似值。';
}
function runLint(){
  let n=0,issues=[];
  for(const c of SELFTEST.cases){
    const r=SJ.pro.solve(c.q);if(!r.ok)continue;
    let b=r.multi?SJ.checkMultiLayout(r.text,(SJ.splitSubquestions(c.q)||[null,[]])[1].map(x=>x[0])):SJ.checkNorms(r.text,'');
    const rule=SJ.rules.find(x=>x.id===r.rule);
    if(!r.multi&&rule&&rule.proportion)b.push(...SJ.checkProportionLayout(r.text));
    if(b.length){n++;if(issues.length<10)issues.push('· '+c.q.slice(0,38)+'：'+b.join('，'));}
  }
  $('#testOut').textContent='[书写规范 Lint] '+SELFTEST.total+' 题，问题 '+n+'\n'+(issues.join('\n')||'苏教版书写规范、解比例五步排版、分小问答句均通过。');
}
function runPara(){
  const p=SJ.pro.paraphraseCheck();
  $('#testOut').textContent='[人工语序改写检测] '+p.total+' 组：PASS '+p.pass+' / 错答 '+p.wrong+' / 经归一 '+p.rewritten
    +'\n'+p.recs.map(r=>'· '+(r.variant_kind||'未归一')+'  '+r.baseline+' → '+r.paraphrase).join('\n');
}
$('#skGo').onclick=go; $('#skCheck').onclick=skCheck;
$('#skClear').onclick=()=>{ $('#sketch').value=''; $('#svgBox').innerHTML='<div class="sub">等待解析…</div>'; };
$('#copy').onclick=()=>{ navigator.clipboard&&navigator.clipboard.writeText($('#out').textContent); };
$('#download').onclick=()=>{ const b=new Blob([$('#out').textContent],{type:'text/plain;charset=utf-8'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='Mathematician_Sketch_解答.txt';a.click(); };
$('#selftest').onclick=runSelfTest; $('#skTest').onclick=runSketchTest;
$('#lintTest').onclick=runLint; $('#paraTest').onclick=runPara;
$('#ruleSearch').oninput=renderRules;
$('#ruleExport').onclick=()=>{const b=new Blob([JSON.stringify(SJ.rules,null,1)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='Mathematician_Sketch_rules.json';a.click();};
renderExamples(); renderRules();
$('#sketch').value=SKETCH_CASES[0].xml; go();
</script>
</body>
</html>
'''

html = (TEMPLATE.replace('__ENGINE__', ENGINE)
        .replace('__SKETCH_JS__', SKETCH_JS)
        .replace('__SKETCH_CASES__', SKETCH_CASES)
        .replace('__SELFTEST__', SELFTEST)
        .replace('__WASM_SIZE__', str(WASM_SIZE))
        .replace('__RULE_COUNT__', str(len(RULES)))
        .replace('__TOTAL__', str(TOTAL)))
out = '/data/workspace/Mathematician_Pro_v0.0.1-preview_Sketch0.1.html'
open(out, 'w', encoding='utf-8').write(html)
print('生成', out, len(html.encode('utf-8')), '字节', '| 自检', TOTAL, '题')
