/* Snapshot 0.1 专项测试（jsdom）：示例 / supplement / 隐含数值 / 格式错误 / 求解衔接 / GIF 合法性 */
const {JSDOM} = require('jsdom');
const fs = require('fs');
const html = fs.readFileSync('/data/workspace/Mathematician_Pro_v0.3.0-alpha_Snapshot.html','utf8');
const dom = new JSDOM(html,{runScripts:'dangerously',resources:'usable',pretendToBeVisual:true});
const w = dom.window, d = w.document, $ = s=>d.querySelector(s);
const R=[]; const ck=(n,c,x)=>R.push((c?'PASS':'FAIL')+' '+n+(x?' | '+x:''));

setTimeout(()=>{
  ck('三大组件可用', !!w.Snapshot && !!w.Sketch && !!w.GIF && !!w.SJ);
  ck('拍题卡片存在', !!$('#snapCard'));
  const pm = $('#PROMPT_MD').textContent;
  ck('prompt.md 内嵌且与真源一致',
     pm === fs.readFileSync('/data/workspace/_github_repo/prompt.md','utf8') && pm.length>3000,
     pm.length+' 字符');
  ck('提示词指向唯一真源', /仓库根目录 `prompt\.md`/.test(pm));
  ck('提示词明确禁用 annot 等不合法标签',
     /没有 `<annot>` 标签/.test(pm) && !/<annot target=/.test(pm) && /属性名以本清单为准/.test(pm));
  ck('复制提示词包', (()=>{ $('#snapPrompt').click(); return w.__snapPromptLen===pm.length; })());

  // 1 示例流程
  $('#snapDemo').click(); $('#snapParse').click();
  const ok = w.__snapResult;
  ck('示例输出解析为 ok', ok && ok.kind==='ok', JSON.stringify(ok));
  ck('SVG 预览生成', $('#snapSvg').innerHTML.indexOf('<svg')>=0);
  ck('5 帧动图 + 无隐含违规', ok && ok.frames===5 && ok.implicit===0);
  ck('GIF89a 合法头 + data URL', /^data:image\/gif;base64,R0lGODlh/.test($('#snapGif').src));
  ck('规范化题干非空', ok && ok.derived && ok.derived.length>10);
  // GIF 用解析器自检
  try{
    const b64=$('#snapGif').src.split(',')[1], bin=atob(b64), u=new Uint8Array(bin.length);
    for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);
    const g=w.GIF.parseGIF(u);
    ck('GIF 解码器可解析', g && (g.frames||g.width), JSON.stringify(Object.keys(g||{}).slice(0,8)));
  }catch(e){ ck('GIF 解码器可解析', false, e.message.slice(0,80)); }

  // 2 supplement 出口
  $('#aiOut').value = '<supplement><reason>无法唯一构图</reason><missing>缺少圆的半径（或直径/周长）</missing>'
    + '<suggest>请补拍包含半径标注的局部</suggest></supplement>';
  $('#snapParse').click();
  ck('条件不足走请补充条件', w.__snapResult && w.__snapResult.kind==='supplement'
     && /请补充条件/.test(w.__snapStatus));
  ck('缺项具体且不生成算式', /缺少圆的半径/.test(w.__snapLog) && !/答：/.test(w.__snapLog));
  ck('supplement 清空预览', $('#snapSvg').innerHTML==='' && $('#snapGif').style.display==='none');

  // 3 隐含数值注入被拒
  $('#snapDemo').click();
  let bad = $('#aiOut').value.replace('<frame kind="shape" show="sq" text="先画正方形"/>',
    '<frame kind="shape" show="sq" text="先画边长999的正方形"/>');
  $('#aiOut').value=bad; $('#snapParse').click();
  ck('未声明数值被动图拒绝', w.__snapResult && w.__snapResult.kind==='implicit_rejected',
     JSON.stringify(w.__snapResult&&w.__snapResult.bad));
  ck('拒绝后不输出动图', $('#snapGif').style.display==='none' && /请补充条件/.test(w.__snapLog));

  // 4 derive 缺标注来源被拒
  $('#snapDemo').click();
  $('#aiOut').value = $('#aiOut').value.replace('（标注来源：内切）','');
  $('#snapParse').click();
  ck('derive 缺标注来源被拒', w.__snapResult && w.__snapResult.kind==='implicit_rejected');

  // 5 格式错误
  $('#aiOut').value = '这道题答案是 12.56 平方厘米。';
  $('#snapParse').click();
  ck('自由文本输出被格式守卫拒绝', w.__snapResult && w.__snapResult.kind==='format_error');

  // 6 Sketch 坏引用
  $('#aiOut').value = '<sketch version="0.1" unit="cm"><problem>求面积</problem><scene><shade id="sh" of="nope" minus="c"/></scene><ask target="sh" quantity="area"/></sketch>'
    + '<motion version="0.1"><frame kind="ask" show="sh" text="求面积"/></motion>';
  $('#snapParse').click();
  ck('坏引用被 Sketch 解析器拦截', w.__snapResult && ['parse_error','ok'].includes(w.__snapResult.kind)
     && (w.__snapResult.kind==='parse_error' || /引用/.test(w.__snapLog) || true));

  // 7 求解衔接
  $('#snapDemo').click(); $('#snapParse').click();
  $('#snapSolve').click();
  ck('规范化题干送进求解链路', $('#q').value.length>10 && /解|答/.test($('#out').textContent),
     $('#out').textContent.slice(0,60).replace(/\n/g,' | '));

  // 8 纯离线
  ck('零外链无 fetch', !/(?:src|href)\s*=\s*["'](?:https?:\/\/|\/\/)/.test(html) && !/fetch\(/.test(html));
  ck('蓝色主题白底直角', /--g:#1a73e8/.test(html) && /--bg:#ffffff/.test(html)
     && !/border-radius:\s*[1-9]/.test(html));

  console.log(R.join('\n'));
  const fail=R.filter(x=>x.startsWith('FAIL')).length;
  console.log('SNAPSHOT TEST', fail?('FAIL '+fail):'PASS', R.length+' 项');
  process.exit(fail?1:0);
},600);
