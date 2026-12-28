/* 浏览器端引擎对 1000 道独立题的求解 dump */
require('/data/workspace/web_build_pro/_engine_pro_v3.filled.js');
const fs=require('fs');
const S=globalThis.SJ;
const D=JSON.parse(fs.readFileSync('/data/workspace/web_build_pro/_1000_cases.json','utf8'));
const out=D.cases.map(c=>{
  let r;
  try{ r=S.solve(c.q); }catch(e){ return {id:c.id,ok:false,rule:'',result:'',answer:'',exc:String(e.message).slice(0,80)}; }
  return {id:c.id, ok:!!r.ok, rule:String(r.rule||''), result:String(r.result==null?'':r.result),
          answer:String(r.answer||'')};
});
fs.writeFileSync('/data/workspace/web_build_pro/_1000_js_dump.json',JSON.stringify(out));
console.log('JS dump',out.length,'ok',out.filter(x=>x.ok).length);
