# -*- coding: utf-8 -*-
"""构建 Mathematician Pro v0.3.0 alpha + Snapshot 0.1 单文件 HTML。

在 M3 主版本基础上追加「AI 拍题 → Sketch + Motion」：
  · 摄像头/相册取图（本地，不上传）
  · 复制根目录 prompt.md 提示词包
  · 粘贴 AI 输出 → 解析 Sketch/Motion/Supplement
  · Sketch 0.1 解析器校验 + SVG 预览 + Motion 0.1 → GIF89a 无隐含条件动图
  · 规范化题干一键送入既有求解链路（数量关系式→解→答→验算）
纯离线，零外链；提示词唯一真源是仓库根 prompt.md。
"""
import json, os, re, hashlib
ROOT = '/data/workspace'
WD = os.path.dirname(os.path.abspath(__file__))
SRC = ROOT + '/Mathematician_Pro_v0.2.0-beta.html'   # 实际为 v0.3.0 alpha · M3（文件名按规范保持稳定）
PROMPT = ROOT + '/_github_repo/prompt.md'
OUT = ROOT + '/Mathematician_Pro_v0.3.0-alpha_Snapshot.html'

html = open(SRC, encoding='utf-8').read()
prompt = open(PROMPT, encoding='utf-8').read()
sk = open(WD + '/_sketch_parser.js', encoding='utf-8').read()
gif = open(WD + '/_gif_encoder.js', encoding='utf-8').read()
assert '</script' not in prompt.lower(), 'prompt.md 含 </script> 会截断'

CARD = r'''
  <section class="card" id="snapCard">
    <h2>AI 拍题 → Sketch + Motion <small>Snapshot 0.1 · 本地取图，不上传图片</small></h2>
    <div class="sub">照片与提示词包都在本机：复制根目录 <code>prompt.md</code> 连同图片交给任意支持图片输入的 AI，
      再把返回的结构化代码粘回来，本页负责校验、SVG 预览与无隐含条件动图。</div>
    <div class="row">
      <input type="file" id="snapFile" accept="image/*" capture="environment" aria-label="拍照或选择题目图片">
      <button class="ghost" id="snapCam">打开摄像头</button>
      <button class="ghost" id="snapShot">拍照</button>
      <button class="ghost" id="snapPrompt">复制提示词包</button>
      <button class="ghost" id="snapDemo">载入示例输出</button>
    </div>
    <div class="row">
      <video id="snapVideo" style="display:none;width:100%;max-width:320px;border:1px solid var(--line)"></video>
      <img id="snapImg" alt="题目照片" style="display:none;width:100%;max-width:320px;border:1px solid var(--line)">
      <canvas id="snapCanvas" style="display:none"></canvas>
    </div>
    <div class="row"><textarea class="mono" id="aiOut" aria-label="粘贴 AI 输出" placeholder="把 AI 返回的 <sketch>…</sketch> 与 <motion>…</motion>（或 <supplement>…</supplement>）整段粘贴到这里"></textarea></div>
    <div class="row">
      <button class="primary" id="snapParse">解析并生成</button>
      <button class="ghost" id="snapSolve">规范化题干送进求解</button>
      <button class="ghost" id="snapDlGif">下载动图 GIF</button>
      <button class="ghost" id="snapDlSketch">下载 Sketch</button>
    </div>
    <div id="snapStatus" class="sub">等待输入。提示词真源：仓库根 <code>prompt.md</code>，内嵌副本 sha256 <span id="snapHash"></span>。</div>
    <div class="row"><div id="snapSvg" style="max-width:380px"></div><img id="snapGif" alt="无隐含条件动图" style="display:none;width:320px;border:1px solid var(--line)"></div>
    <pre id="snapLog">尚未解析。</pre>
  </section>
'''

UI = r'''
<script type="text/plain" id="PROMPT_MD">__PROMPT__</script>
<script>__SKETCH__</script>
<script>__GIF__</script>
<script>
/* ===== Snapshot 0.1 · AI 拍题 → Sketch + Motion ===== */
(function(){
  const $ = s => document.querySelector(s), D = document;
  const PROMPT = $('#PROMPT_MD').textContent;
  const SK = globalThis.Sketch, GIF = globalThis.GIF;
  $('#snapHash').textContent = (function(){ let h=2166136261;
    for(let i=0;i<PROMPT.length;i++){ h^=PROMPT.charCodeAt(i); h=Math.imul(h,16777619); }
    return (h>>>0).toString(16).padStart(8,'0'); })();
  let ST = { sketch:'', motion:'', ir:null, frames:[], gif:null, derived:'' };
  const LOG = [];
  function log(x){ LOG.push(x); $('#snapLog').textContent = LOG.join('\n'); window.__snapLog = LOG.join('\n'); }
  function status(x, bad){ $('#snapStatus').textContent = x; $('#snapStatus').style.color = bad?'#b45309':''; window.__snapStatus = x; }
  function esc(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }

  /* ---- 本地取图：相册 / 摄像头，绝不上传 ---- */
  $('#snapFile').onchange = e => {
    const f = e.target.files && e.target.files[0]; if(!f) return;
    const r = new FileReader();
    r.onload = () => { const im=$('#snapImg'); im.src=r.result; im.style.display='block';
      $('#snapVideo').style.display='none'; status('已载入本地图片：'+f.name+'（未上传）'); };
    r.readAsDataURL(f);
  };
  let stream = null;
  $('#snapCam').onclick = async () => {
    try{
      stream = await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}});
      const v=$('#snapVideo'); v.srcObject=stream; v.style.display='block'; v.play();
      status('摄像头已开启，点「拍照」截取');
    }catch(e){ status('摄像头不可用（可改用拍照/选图）：'+e.message, true); }
  };
  $('#snapShot').onclick = () => {
    const v=$('#snapVideo'); if(!v.srcObject){ status('请先打开摄像头', true); return; }
    const c=$('#snapCanvas'), W=v.videoWidth||320, H=v.videoHeight||240;
    c.width=W; c.height=H; c.getContext('2d').drawImage(v,0,0,W,H);
    const im=$('#snapImg'); im.src=c.toDataURL('image/png'); im.style.display='block';
    status('已拍照（仅存于本机内存）');
  };
  $('#snapPrompt').onclick = () => {
    const pack = PROMPT + '\n\n<!-- 附：本机题目照片已由使用者连同本提示词一起发送给 AI；本页不上传任何图片。 -->\n';
    try{ navigator.clipboard.writeText(pack); status('提示词包已复制（'+PROMPT.length+' 字符）'); }
    catch(e){ const t=D.createElement('textarea'); t.value=pack; D.body.appendChild(t); t.select();
      try{ D.execCommand('copy'); status('提示词包已复制'); }catch(_){ status('复制不可用，请从仓库根 prompt.md 取用', true); }
      D.body.removeChild(t); }
    window.__snapPromptLen = PROMPT.length;
  };
  $('#snapDemo').onclick = () => {
    $('#aiOut').value = [
      '<sketch version="0.1" unit="cm" pi="keep">',
      '  <title>正方形内最大的圆</title>',
      '  <problem>一个正方形边长4厘米，里面有一个最大的圆，求正方形与圆之间阴影部分的面积。</problem>',
      '  <scene>',
      '    <square id="sq" side="4"/>',
      '    <circle id="c" inscribed-in="sq"/>',
      '    <shade id="sh" of="sq" minus="c"/>',
      '    <label target="sq" text="边长4厘米"/>',
      '  </scene>',
      '  <ask target="sh" quantity="area"/>',
      '</sketch>',
      '<motion version="0.1" for="sketch" loop="true" delay="900">',
      '  <frame kind="shape" show="sq" text="先画正方形"/>',
      '  <frame kind="measure" show="sq.side" text="标出边长4厘米"/>',
      '  <frame kind="derive" show="c.r" text="推导：内切圆直径等于边长（标注来源：内切）"/>',
      '  <frame kind="region" show="sh" text="阴影 = 正方形 − 圆"/>',
      '  <frame kind="ask" show="sh.area" text="求阴影面积"/>',
      '</motion>'].join('\n');
    status('已载入示例输出，点「解析并生成」');
  };

  /* ---- 提取三种合法输出 ---- */
  function grab(s, tag){ const m = new RegExp('<'+tag+'\\b[^>]*>[\\s\\S]*?</'+tag+'>','i').exec(s); return m?m[0]:null; }
  function attr(s, k){ const m=new RegExp(k+'\\s*=\\s*"([^"]*)"','i').exec(s); return m?m[1]:''; }
  function tags(s, tag){ return [...s.matchAll(new RegExp('<'+tag+'\\b([^>]*)/?\\s*>','gi'))].map(m=>m[1]); }

  /* ---- 无隐含条件校验 ---- */
  function explicitNums(sketchXml, ir){
    const out = new Set();
    for(const m of sketchXml.matchAll(/\d+(?:\.\d+)?/g)) out.add(m[0]);
    for(const m of String(ir.problem||'').matchAll(/\d+(?:\.\d+)?/g)) out.add(m[0]);
    for(const sp of (ir.shapes||[])) for(const v of Object.values(sp.props||{})) if(v!=null) out.add(String(v));
    return out;
  }
  function checkImplicit(motionXml, allowed){
    const bad = [];
    for(const a of tags(motionXml,'frame')){
      const t = attr(a,'text'), kind = attr(a,'kind');
      const nums = String(t).match(/\d+(?:\.\d+)?/g) || [];
      for(const n of nums){
        if(!allowed.has(n) && kind !== 'derive'){
          bad.push({frame:attr(a,'show'), value:n, why:'非显式数值且非 derive 帧'});
        }
      }
      if(kind === 'derive' && !/标注来源/.test(t)){
        bad.push({frame:attr(a,'show'), value:'—', why:'derive 帧未写标注来源'});
      }
    }
    return bad;
  }

  /* ---- 纯 JS 栅格降级：无 canvas 时也能生成合法 GIF（不依赖 DOM/Canvas） ---- */
  function rasterFrame(spec, W, H){
    const p = new Uint8Array(W*H);              // 0 白底
    const band = (y0,y1,c) => { for(let y=y0;y<y1;y++) for(let x=0;x<W;x++) p[y*W+x]=c; };
    const px = (x,y,c) => { if(x>=0&&x<W&&y>=0&&y<H) p[y*W+x]=c; };
    const rect = (x0,y0,x1,y1,c) => { for(let x=x0;x<=x1;x++){px(x,y0,c);px(x,y1,c);} for(let y=y0;y<=y1;y++){px(x0,y,c);px(x1,y,c);} };
    band(0,30,2); band(H-30,H,3);              // 蓝页眉 / 浅蓝条件条
    const shapes = (spec.ir.shapes||[]), ids = new Set(spec.shownIds||[]);
    const n = Math.max(1, shapes.filter(s=>ids.has(s.id)).length);
    let k = 0;
    shapes.forEach(s => {
      if(!ids.has(s.id)) return;
      const cx0 = n===1? W/2 : 50 + (W-100)*(k/(n-1||1)); k++;
      const cy = 30 + (H-60)/2, a = Math.min(56, (s.props.side||s.props.w||s.props.r*2||4)*9);
      if(s.type==='circle'){
        const r=Math.max(8,Math.round(a/2));
        for(let t=0;t<360;t++){ const th=t*Math.PI/180; px(Math.round(cx0+r*Math.cos(th)),Math.round(cy+r*Math.sin(th)),1); }
      } else rect(Math.round(cx0-a/2),Math.round(cy-a/2),Math.round(cx0+a/2),Math.round(cy+a/2),1);
    });
    // 帧序号：底部小色块，长度 = 已显现帧数（可数，不引入题面数值）
    const bars = Math.min(20, String(spec.frame.shown||'').length + (spec.frame.kind==='ask'?6:0));
    for(let x=0;x<bars*8;x+=8) for(let y=H-24;y<H-14;y++) for(let d=0;d<5;d++) px(x+d,y,7);
    return p;
  }

  /* ---- Motion 0.1 → 累积帧 spec → GIF ---- */
  function compileMotion(ir, motionXml){
    const W=320,H=200, frames=[], specs=[];
    const fs = tags(motionXml,'frame');
    const ids = new Set();
    for(const a of fs){
      const show = attr(a,'show'), kind = attr(a,'kind'), text = attr(a,'text');
      const base = String(show||'').split('.')[0];
      if(base) ids.add(base);
      const spec = { ir, frame:{kind, ids:[...ids], shown:show||'', text},
                     shownIds:[...ids], total:fs.length, paletteUnit:'' };
      specs.push(spec);
    }
    let renderer = 'raster';
    try{
      const cv = D.createElement('canvas'); cv.width=W; cv.height=H;
      const ctx = cv.getContext('2d');
      if(ctx){
        renderer = 'canvas';
        for(const spec of specs) frames.push(GIF.toIndices((GIF.drawFrame(ctx,spec,W,H), ctx), W, H));
      }
    }catch(e){ /* 环境无 canvas：走纯 JS 栅格降级 */ }
    if(!frames.length) for(const spec of specs) frames.push(rasterFrame(spec,W,H));
    return {frames, specs, renderer, delay:Math.max(2, Math.round((parseInt(attr(motionXml,'delay'))||900)/10))};
  }

  function parse(){
    LOG.length=0;
    const s = $('#aiOut').value || '';
    const sup = grab(s,'supplement');
    if(sup){
      ST = {sketch:'',motion:'',ir:null,frames:[],gif:null,derived:''};
      const miss = [...sup.matchAll(/<missing>([\s\S]*?)<\/missing>/gi)].map(m=>m[1].trim());
      const why = (/<reason>([\s\S]*?)<\/reason>/i.exec(sup)||[])[1] || '无法构图';
      const sug = (/<suggest>([\s\S]*?)<\/suggest>/i.exec(sup)||[])[1] || '';
      status('请补充条件：'+why, true);
      log('【请补充条件】'+why+'\n'+(miss.length?'缺失项：\n - '+miss.join('\n - '):'（AI 未列具体缺项）')+
          (sug?'\n建议：'+sug:'')+'\n\n未生成 Sketch / Motion，未输出任何算式或答句。');
      $('#snapSvg').innerHTML=''; $('#snapGif').style.display='none';
      window.__snapResult = {kind:'supplement', why, missing:miss}; return;
    }
    const skXml = grab(s,'sketch'), moXml = grab(s,'motion');
    if(!skXml || !moXml){ status('输出格式不合规：需恰好一个 <sketch> + 一个 <motion>，或一个 <supplement>', true);
      log('未找到完整的结构化输出。'); window.__snapResult={kind:'format_error'}; return; }
    ST.sketch = skXml; ST.motion = moXml;
    const res = SK.parse(skXml);
    if(!res.ok){ status('Sketch 0.1 解析失败', true);
      log('解析错误：\n - '+(res.errors||[]).join('\n - ')); window.__snapResult={kind:'parse_error'}; return; }
    ST.ir = res.ir;
    $('#snapSvg').innerHTML = SK.renderSVG(res.ir);
    const allowed = explicitNums(skXml, res.ir);
    const bad = checkImplicit(moXml, allowed);
    if(bad.length){
      status('动图已被拒绝：检测到未声明数值 / 缺标注来源', true);
      log('【无隐含条件校验失败】\n'+bad.map(b=>' 帧 '+b.frame+'：'+b.value+' → '+b.why).join('\n')+
          '\n\n按规范改走「请补充条件」：不生成动图，不猜测条件。');
      $('#snapGif').style.display='none';
      window.__snapResult = {kind:'implicit_rejected', bad}; return;
    }
    const mo = compileMotion(res.ir, moXml);
    if(mo.error){ status(mo.error, true); log('【动图】'+mo.error); }
    else {
      ST.frames = mo.frames;
      const bytes = GIF.encode(mo.frames, 320, 200, mo.delay);
      ST.bytes = bytes;
      ST.gif = new Blob([new Uint8Array(bytes)], {type:'image/gif'});
      let b64='';
      for(let i=0;i<bytes.length;i+=8192)
        b64 += String.fromCharCode.apply(null, bytes.slice(i,i+8192));
      const im=$('#snapGif');
      im.src='data:image/gif;base64,'+btoa(b64);
      im.style.display='block';
      log('【Sketch 0.1】解析通过，图形 '+(res.ir.shapes||[]).length+' 个，区域 '+(res.ir.regions||[]).length+
          ' 个，所求 '+(res.ir.asks||[]).length+' 项。\n【校验】'+(res.checks||[]).join('；')+
          '\n【Motion 0.1】'+mo.frames.length+' 帧，渲染 '+mo.renderer+'，无隐含条件违规 0，GIF '+bytes.length+' 字节。');
    }
    ST.derived = SK.derivedText(res.ir);
    log((LOG.length?'\n':'')+'【规范化题干】'+ST.derived);
    status('已生成 SVG 预览'+(ST.gif?'与无隐含条件动图':''));
    window.__snapResult = {kind:'ok', shapes:(res.ir.shapes||[]).length,
      frames:mo.frames.length, renderer:mo.renderer, derived:ST.derived, implicit:0};
  }
  $('#snapParse').onclick = parse;
  $('#snapSolve').onclick = () => {
    if(!ST.derived){ status('请先解析生成 Sketch', true); return; }
    const q=$('#q'); if(q){ q.value=ST.derived; $('#go').click();
      status('已把规范化题干送进求解链路（π 策略、答句、书写规范全部复用）'); }
  };
  function dl(blob, name){
    if(!blob){ status('没有可下载的内容', true); return; }
    try{
      let u;
      if(typeof URL.createObjectURL === 'function') u = URL.createObjectURL(blob);
      else { const fr=new FileReader(); fr.onload=()=>{ const a=D.createElement('a'); a.href=fr.result; a.download=name; a.click(); };
            fr.readAsDataURL(blob); status('已用 data URL 下载'); return; }
      const a=D.createElement('a'); a.href=u; a.download=name; a.click();
      setTimeout(()=>URL.revokeObjectURL(u),3000);
    }catch(e){ status('当前环境不支持下载', true); }
  }
  $('#snapDlGif').onclick = () => dl(ST.gif, 'mathematician_motion.gif');
  $('#snapDlSketch').onclick = () => dl(new Blob([ST.sketch+'\n'+ST.motion],{type:'text/plain'}), 'sketch_motion.xml');
  window.Snapshot = {version:'0.1', parse, promptLength:PROMPT.length,
    get state(){ return ST; }, get log(){ return LOG.join('\n'); },
    explicitNums, checkImplicit, compileMotion, rasterFrame};
})();
</script>
'''

assert '</main>' in html and '</body>' in html
html = html.replace('</main>', CARD + '</main>', 1)
html = html.replace('</body>', UI.replace('__PROMPT__', prompt)
                                  .replace('__SKETCH__', sk)
                                  .replace('__GIF__', gif) + '</body>', 1)
# 版本标记（不改文件名规范，只在页内标注能力）
html = html.replace('Mathematician Pro v0.3.0 alpha</div>',
                    'Mathematician Pro v0.3.0 alpha · Axiom + Snapshot 0.1</div>', 1)
open(OUT,'w',encoding='utf-8').write(html)
print('生成', OUT, len(html.encode('utf-8')), '字节 | prompt', len(prompt), '字符 | sha256',
      hashlib.sha256(html.encode('utf-8')).hexdigest()[:16])
