# -*- coding: utf-8 -*-
"""生成完全自包含的单文件 HTML：内嵌 WASM 二进制 + 168 条规则 + 引擎 + UI + 自检题库。"""
import json, base64, re

ENGINE = open('_engine.filled.js', encoding='utf-8').read()
SELFTEST = open('_selftest.json', encoding='utf-8').read()
SELFTEST_TOTAL = json.load(open('_selftest.json', encoding='utf-8'))['total']
WASM_SIZE = len(base64.b64decode(open('_kernel.b64', encoding='utf-8').read()))
RULE_COUNT = len(json.load(open('_rules.json', encoding='utf-8')))

# 防止内嵌脚本被 HTML 解析器提前截断
assert '</script' not in ENGINE.lower(), '引擎代码含 </script，需要转义'
assert '</script' not in SELFTEST.lower(), '题库含 </script，需要转义'

TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>苏教版(2024)小学数学应用题解题专家系统 · 单文件版</title>
<style>
:root{--g:#1a73e8;--gd:#1558c9;--gl:#eaf2fe;--ink:#1c2b3a;--sub:#64748b;--line:#dce6f2;--bg:#ffffff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;font-size:15px;line-height:1.6}
header{background:linear-gradient(135deg,#2f7de1,#1558c9);color:#fff;padding:18px 16px 14px;border-radius:0;box-shadow:0 3px 12px rgba(21,88,201,.18)}
header h1{margin:0;font-size:17px;font-weight:600;letter-spacing:.3px}
header p{margin:5px 0 0;font-size:12px;opacity:.92}
.badges{margin-top:9px;display:flex;flex-wrap:wrap;gap:6px}
.badge{background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.28);border-radius:0;padding:2px 9px;font-size:11px}
main{padding:14px;max-width:820px;margin:0 auto}
.card{background:#fff;border:1px solid var(--line);border-radius:0;padding:14px;margin-bottom:12px;box-shadow:0 1px 3px rgba(0,0,0,.03)}
.card h2{font-size:14px;margin:0 0 10px;color:var(--gd);font-weight:600}
textarea{width:100%;min-height:96px;resize:vertical;border:1px solid var(--line);border-radius:0;padding:11px;font-size:15px;line-height:1.6;font-family:inherit;background:#fbfdff;color:var(--ink)}
textarea:focus{outline:2px solid #9cc2f5;border-color:transparent}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
button{font-family:inherit;font-size:14px;border-radius:0;padding:9px 15px;border:1px solid var(--line);background:#fff;color:var(--ink);cursor:pointer;transition:.15s}
button:active{transform:scale(.97)}
.primary{background:var(--g);border-color:var(--g);color:#fff;font-weight:600;flex:1}
.primary:hover{background:var(--gd)}
.ghost{background:var(--gl);border-color:#c9dcf7;color:var(--gd)}
select{border:1px solid var(--line);border-radius:0;padding:8px 10px;font-size:14px;background:#fff;color:var(--ink);font-family:inherit}
label.chk{display:inline-flex;align-items:center;gap:5px;font-size:13px;color:var(--sub);white-space:nowrap}
input[type=checkbox]{accent-color:var(--g);width:16px;height:16px}
.examples{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.example{font-size:12px;padding:5px 10px;border-radius:0;background:var(--gl);border:1px solid #cfe0f8;color:var(--gd);cursor:pointer}
#out{background:#fcfdff;border:1px solid var(--line);border-radius:0;padding:12px;min-height:100px;white-space:pre-wrap;word-break:break-word;font-family:"SFMono-Regular",Consolas,"PingFang SC","Microsoft YaHei",monospace;font-size:14px;line-height:1.75}
#out .l{white-space:pre-wrap}
#out .sec{color:var(--gd);font-weight:600;margin-top:8px}
#out .ans{color:#0b57d0;font-weight:600;margin-top:8px}
#out .note{color:var(--sub);font-size:13px}
#out .dim{color:#8a9aad}
.status{font-size:12px;color:var(--sub);margin-top:9px;min-height:18px}
.rules{max-height:260px;overflow:auto;font-size:12px;color:var(--sub);line-height:1.9}
.rule-item{border-bottom:1px dashed #edf2f8;padding:2px 0}
.rule-item b{color:var(--ink);font-weight:600}
details summary{cursor:pointer;color:var(--gd);font-size:14px;font-weight:600}
.tiny{font-size:11px;color:var(--sub)}
footer{text-align:center;font-size:11px;color:#93a2b5;padding:8px 12px 24px}
@media(min-width:700px){header h1{font-size:20px}main{padding:20px}}
</style>
</head>
<body>
<header>
  <h1>苏教版(2024)小学数学应用题解题专家系统</h1>
  <p>数量关系式 → 解 → 答 → 验算　｜　圆题默认保留 π，题目有要求才取近似值</p>
  <div class="badges">
    <span class="badge">WASM 内嵌 __WASM_SIZE__ B</span>
    <span class="badge">__RULE_COUNT__ 条数量关系规则</span>
    <span class="badge">支持解比例 / 分小问</span>
    <span class="badge">纯离线 · 无外部依赖</span>
  </div>
</header>
<main>
  <section class="card">
    <h2>输入题目</h2>
    <textarea id="q" placeholder="例如：星期天小明和妈妈去超市买东西。一箱牛奶56元，一箱矿泉水34元。（1）各买4箱，一共需要多少元？（2）一箱牛奶比一箱矿泉水贵多少元？"></textarea>
    <div class="examples" id="examples"></div>
    <div class="row">
      <button class="primary" id="go">开始解答</button>
      <button id="clear">清空</button>
    </div>
    <div class="row">
      <select id="mode">
        <option value="auto">自动排版</option>
        <option value="comprehensive">脱式计算</option>
        <option value="step">分步列式</option>
        <option value="equation">列方程</option>
      </select>
      <label class="chk"><input type="checkbox" id="only">只看答句</label>
      <label class="chk"><input type="checkbox" id="noverify">隐藏验算</label>
    </div>
  </section>
  <section class="card">
    <h2>解答</h2>
    <div id="out"><span class="dim">输入题目后点「开始解答」，结果会显示在这里。</span></div>
    <div class="row">
      <button class="ghost" id="copy">复制</button>
      <button class="ghost" id="download">下载 .txt</button>
      <button class="ghost" id="selftest">一键自检（__SELFTEST_TOTAL__ 题）</button>
    </div>
    <div class="status" id="status"></div>
  </section>
  <section class="card">
    <details>
      <summary>知识库规则（__RULE_COUNT__ 条）</summary>
      <div class="row"><input id="rsearch" placeholder="搜索规则名 / 学段 / id" style="flex:1;border:1px solid var(--line);border-radius:0;padding:8px 10px;font-size:13px;font-family:inherit"></div>
      <div class="rules" id="rules"></div>
    </details>
  </section>
  <footer>苏教版 2024 新课标新版教材书写规范 · 规则驱动，不猜测题目条件</footer>
</main>

<script id="sj-engine">
__ENGINE__
</script>
<script>
(function(){
'use strict';
var SJ = globalThis.SJ;
var SELFTEST = __SELFTEST__;
var $ = function(s){return document.querySelector(s)};
var lastText = '';

var EXAMPLES = [
  ['圆·保留 π','一个圆的半径是3厘米，它的周长是多少厘米？'],
  ['π取3.14','一个圆的直径是6厘米，π取3.14，它的面积是多少平方厘米？'],
  ['解比例','解比例 x∶6 = 12∶18'],
  ['分小问','① 每盒6个，4盒一共多少个？ ② 一个圆的半径是3厘米，它的周长是多少厘米？'],
  ['去情景','星期天小明和妈妈去超市买东西。一箱牛奶56元，一箱矿泉水34元。（1）各买4箱，一共需要多少元？（2）一箱牛奶比一箱矿泉水贵多少元？'],
  ['两步混合','小明看一本故事书，每天看 9 页，看了 6 天，还剩 18 页没看。这本书一共有多少页？'],
  ['比例尺分小问','港珠澳大桥全长约55千米。学校科技节制作“超级工程”展板，小红在展板上把港珠澳大桥画成一条长22厘米的线段。（1）小红画的这幅图的比例尺是多少？（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？'],
  ['圆锥谷堆三小问','秋天到了，小明家收割了一堆稻谷，堆成了一个近似圆锥形。爸爸用卷尺量了量，这堆稻谷的底面周长是 12.56 米，高是 1.5 米。（1）这堆稻谷的占地面积是多少平方米？（2）如果要在稻谷堆的表面盖上一层防雨布（底面不盖），至少需要多少平方米的防雨布？（得数保留整数）（3）如果每立方米稻谷重 600 千克，这堆稻谷大约重多少千克？'],
  ['鸡兔同笼变式','鸡兔同笼，共有35个头，94只脚，鸡和兔各有多少只？'],
  ['多人行程','环形跑道一周400米，小明每秒跑6米，小华每秒跑4米，两人同时同地反向出发，多少秒后第一次相遇？'],
  ['三人合作','甲、乙、丙三人合做一项工程，甲单独做10天，乙单独做15天，丙单独做30天，三人合作几天完成？']
];
EXAMPLES.forEach(function(e){
  var b=document.createElement('button');b.className='example';b.textContent=e[0];
  b.onclick=function(){$('#q').value=e[1];$('#q').focus()};$('#examples').appendChild(b);
});

function showText(text){
  lastText=text;
  var box=$('#out');box.textContent='';
  String(text).split('\n').forEach(function(line){
    var d=document.createElement('div');d.className='l';d.textContent=line||' ';
    if(/^【/.test(line)) d.className+=' sec';
    else if(/^答：/.test(line)) d.className+=' ans';
    else if(/^【(说明|情景处理|小问识别)/.test(line)) d.className+=' note';
    else if(/^【暂未覆盖|^可先按|^  [①-③]|^系统只/.test(line)) d.className+=' dim';
    box.appendChild(d);
  });
}
function status(msg,good){$('#status').textContent=msg;$('#status').style.color=good===false?'#c5221f':'#64748b'}

function run(){
  var q=$('#q').value.trim();
  if(!q){status('请先输入题目。',false);return}
  var opts={mode:$('#mode').value,answer_only:$('#only').checked,verify:!$('#noverify').checked};
  var r=SJ.solve(q,opts);
  showText(r.text);
  if(r.ok){
    var info='规则：'+(r.multi?r.sub_count+' 个小问 · '+r.rule:r.rule)+'　｜　';
    if(r.result!==undefined) info+='结果：'+r.result;
    status(info,true);
  } else status(r.text.indexOf('暂未覆盖')>=0?'暂未覆盖：系统只输出有规则依据的解答，不猜测题目条件。':'请输入题目。',false);
}
$('#go').onclick=run;
$('#clear').onclick=function(){$('#q').value='';showText('');status('');$('#q').focus()};
$('#q').addEventListener('keydown',function(e){if((e.ctrlKey||e.metaKey)&&e.key==='Enter')run()});
['#mode','#only','#noverify'].forEach(function(s){$(s).addEventListener('change',function(){if($('#q').value.trim())run()})});

$('#copy').onclick=function(){
  if(!lastText){status('还没有解答可复制。',false);return}
  if(navigator.clipboard&&navigator.clipboard.writeText){
    navigator.clipboard.writeText(lastText).then(function(){status('已复制解答。',true)},function(){fallbackCopy()});
  }else fallbackCopy();
};
function fallbackCopy(){
  var t=document.createElement('textarea');t.value=lastText;document.body.appendChild(t);t.select();
  try{document.execCommand('copy');status('已复制解答。',true)}catch(e){status('复制失败，请手动选择文本。',false)}
  document.body.removeChild(t);
}
$('#download').onclick=function(){
  if(!lastText){status('还没有解答可下载。',false);return}
  var b=new Blob([lastText],{type:'text/plain;charset=utf-8'}),a=document.createElement('a');
  a.href=URL.createObjectURL(b);a.download='苏教版应用题解答.txt';a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href)},1000);status('已下载解答。',true);
};

$('#selftest').onclick=function(){
  var pass=0,fails=[],t0=Date.now();
  function norm(x){return x===undefined||x===null?'null':String(x)}
  SELFTEST.cases.forEach(function(c){
    var r=SJ.solve(c.q);
    var ok=norm(r.result)===norm(c.result)&&norm(r.answer)===norm(c.answer)&&norm(r.ok)===norm(c.ok);
    if(c.multi&&r.sub_count!==c.sub_count)ok=false;
    if(ok)pass++;else fails.push({q:c.q,tag:c.tag,want:c.result,got:r.result});
  });
  var lines=['【浏览器端自检】共 '+SELFTEST.total+' 题','',
    'PASS '+pass+' / '+SELFTEST.total+'　耗时 '+(Date.now()-t0)+' ms',
    'WASM 内核：'+SJ.wasmBytes+' 字节（已内嵌，离线运行）',
    '规则库：'+SJ.ruleCount+' 条',''];
  if(fails.length){
    lines.push('未通过 '+fails.length+' 题：');
    fails.slice(0,10).forEach(function(f){lines.push('  · '+f.tag+' 应'+f.want+' 得'+f.got+'：'+f.q.slice(0,36))});
  }else lines.push('与 Python 版专家系统 __SELFTEST_TOTAL__ 道题的结果、答句、规则命中完全一致。');
  showText(lines.join('\n'));
  status('自检完成：'+pass+'/'+SELFTEST.total+(fails.length?'，有 '+fails.length+' 处差异':'，全部通过'),!fails.length);
};

function drawRules(kw){
  var box=$('#rules');box.textContent='';
  kw=(kw||'').trim();
  SJ.rules.forEach(function(r){
    var s=r.id+' · '+r.name+' · '+(r.grade||'');
    if(kw&&s.toLowerCase().indexOf(kw.toLowerCase())<0)return;
    var d=document.createElement('div');d.className='rule-item';d.textContent=s;box.appendChild(d);
  });
}
drawRules('');
$('#rsearch').addEventListener('input',function(e){drawRules(e.target.value)});

status('WASM 内核已加载（'+SJ.wasmBytes+' 字节），'+SJ.ruleCount+' 条规则就绪。',true);
})();
</script>
</body>
</html>
'''

html = (TEMPLATE.replace('__ENGINE__', ENGINE)
        .replace('__SELFTEST__', SELFTEST)
        .replace('__WASM_SIZE__', str(WASM_SIZE))
        .replace('__SELFTEST_TOTAL__', str(SELFTEST_TOTAL))
        .replace('__RULE_COUNT__', str(RULE_COUNT)))
p = '专家系统_单文件网页版.html'
open(p, 'w', encoding='utf-8').write(html)
print('生成', p, len(html.encode('utf-8')), '字节')
# GitHub Pages 入口与单文件产物保持同一内容
open('index.html', 'w', encoding='utf-8').write(html)
print('生成 index.html（Pages 入口副本）', len(html.encode('utf-8')), '字节')
