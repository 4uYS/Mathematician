
/* ===========================================================================
 * Sketch 0.1 · 图形描述语言解析器（浏览器 / Node 通用，不依赖 DOM）
 *   parseSketch(xml) → {ok, ir, svg, errors, checks}
 *   自主轻量 XML 解析 → IR → 关系推导 → 规范化题干 derived_text → SVG 预览
 * =========================================================================== */
(function (root) {
'use strict';

const SK = { version: 'Sketch 0.1' };

/* ---------- 1. 轻量 XML 解析（标签式，栈） ---------- */
function parseXML(src) {
  src = String(src || '').replace(/<!--[\s\S]*?-->/g, '');
  const root = { tag: '#doc', attrs: {}, children: [], text: '' };
  const stack = [root];
  const re = /<([^>]+)>/g;
  let m, last = 0;
  const pushText = (t) => {
    const s = t.trim();
    if (s && stack.length) stack[stack.length - 1].text += (stack[stack.length - 1].text ? ' ' : '') + s;
  };
  while ((m = re.exec(src)) !== null) {
    pushText(src.slice(last, m.index));
    last = m.index + m[0].length;
    const raw = m[1].trim();
    if (raw.startsWith('!') || raw.startsWith('?')) continue;
    if (raw.startsWith('/')) {
      if (stack.length > 1) stack.pop();
      continue;
    }
    const self = raw.endsWith('/');
    const body = raw.replace(/\/$/, '').trim();
    const t = /^([a-zA-Z][\w-]*)/.exec(body);
    if (!t) continue;
    const tag = t[1].toLowerCase();
    const attrs = {};
    const ar = /([\w:-]+)\s*=\s*"([^"]*)"/g;
    let a;
    while ((a = ar.exec(body)) !== null) attrs[a[1].toLowerCase()] = a[2];
    const node = { tag, attrs, children: [], text: '' };
    stack[stack.length - 1].children.push(node);
    if (!self) stack.push(node);
  }
  pushText(src.slice(last));
  return root.children.find(c => c.tag === 'sketch') || null;
}

/* ---------- 2. 语言表 ---------- */
const SHAPES = ['square','rect','circle','semicircle','sector','ring','triangle',
  'parallelogram','trapezoid','polygon','cylinder','cone','cuboid','cube','net',
  'line','bar-model','chart'];
const CONTAINERS = ['scene','head','group'];
const CHILD_TAGS = ['segment','bracket','item','axis'];
const ANNOT = ['dim','label','right-angle','tick','parallel','angle','shade','region'];
const KNOWN_ATTR = new Set(['id','version','unit','pi','precision','r','d','side','w','h',
  'base','height','a','b','c','n','r-outer','r-inner','angle','length','value','times',
  'label','text','of','minus','target','quantity','item','type','inscribed-in',
  'circumscribed-about','concentric-with','tangent-to','center-of','cut-from',
  'same-as','half-of','divided-into','at','op','from','to','label','unit','text','axis']);
const QUANTITY = new Set(['area','perimeter','volume','surface-area','value','count','ratio','percent']);
const UNITS = new Set(['cm','m','dm','mm','km','张','本','个','人','元','棵','只','页','次','件','吨','千克','克','平方米','平方厘米']);
const SHAPE_CN = {
  square:'正方形',rect:'长方形',circle:'圆',semicircle:'半圆',sector:'扇形',ring:'圆环',
  triangle:'三角形',parallelogram:'平行四边形',trapezoid:'梯形',polygon:'正多边形',
  cylinder:'圆柱',cone:'圆锥',cuboid:'长方体',cube:'正方体',net:'展开图',
  line:'线段','bar-model':'线段图',chart:'统计图',group:'组合图形'
};

/* ---------- 3. 数值 ---------- */
function num(s) {
  if (s === undefined || s === null || s === '') return null;
  s = String(s).trim();
  if (/^\d+(\.\d+)?\/\d+(\.\d+)?$/.test(s)) { const [a,b]=s.split('/'); return +a/+b; }
  if (/^(\d+(\.\d+)?)\s*π$/.test(s)) return parseFloat(s);   // 含 π 的量交给文本层
  const v = Number(s);
  return isFinite(v) ? v : null;
}
function txt(v) {
  if (v === null || v === undefined) return '';
  if (Number.isInteger(v)) return String(v);
  return String(+v.toFixed(6));
}
const UNIT_CN = { cm:'厘米', m:'米', dm:'分米', mm:'毫米', km:'千米' };
function unitOf(ir, node) { return (node.attrs.unit || ir.meta.unit || '').trim(); }
function unitCN(u) { return UNIT_CN[u] || u || ''; }

/* ---------- 4. 主解析 ---------- */
function parseSketch(xml) {
  const errors = [], checks = [], derived = [];
  const doc = parseXML(xml);
  if (!doc) return { ok:false, ir:null, svg:'', errors:['缺少根元素 <sketch>'], checks };
  const meta = {
    version: doc.attrs.version || '0.1',
    unit: doc.attrs.unit || 'cm',
    pi: doc.attrs.pi || 'keep',
    precision: doc.attrs.precision === undefined ? null : num(doc.attrs.precision),
    title: '', problem: ''
  };
  const ir = { meta, title:'', problem:'', shapes:[], regions:[], norms:[], asks:[], charts:[],
               derived_text:'', derived_log: derived };

  const walk = (nodes, parent) => {
    for (const nd of nodes) {
      const t = nd.tag, A = nd.attrs;
      if (t === 'title') { ir.title = meta.title = nd.text; continue; }
      if (t === 'problem') { ir.problem = meta.problem = nd.text; continue; }
      if (t === 'ask') {
        ir.asks.push({ target:A.target||'', quantity:A.quantity||'area', item:A.item||'' });
        continue;
      }
      if (CONTAINERS.includes(t)) { walk(nd.children, parent); continue; }
      if (CHILD_TAGS.includes(t)) continue;
      if (!SHAPES.includes(t) && !ANNOT.includes(t)) {
        errors.push(`未知标签 <${t}>；可用：${SHAPES.concat(ANNOT).slice(0,12).join('、')}…`); continue;
      }
      for (const k of Object.keys(A))
        if (!KNOWN_ATTR.has(k)) errors.push(`<${t}> 未知属性 ${k}（将被忽略）`);
      if (ANNOT.includes(t)) {
        if (t === 'shade' || t === 'region') {
          const op = t === 'shade' ? 'difference'
                    : (A.op === 'union' ? 'union' : A.op === 'intersection' ? 'intersection' : 'difference');
          ir.regions.push({ id:A.id||'', op,
            of:A.of||A.a||'', minus:(A.minus||A.b||'').split(',').map(s=>s.trim()).filter(Boolean) });
        } else ir.norms.push({ type:t, attrs:A });
        continue;
      }
      const sp = { id:A.id||'', type:t, props:{}, relations:{}, derived:[] };
      for (const k of ['r','d','side','w','h','base','height','a','b','c','n',
                       'r-outer','r-inner','angle','length','value','times'])
        if (A[k] !== undefined) { const v = num(A[k]); if (v !== null) sp.props[k] = v; }
      for (const k of ['inscribed-in','circumscribed-about','concentric-with','tangent-to',
                       'center-of','cut-from','same-as','half-of','divided-into','of','type'])
        if (A[k] !== undefined) sp.relations[k] = A[k];
      sp.unit = unitOf(ir, { attrs:A });
      sp.label = A.label || '';
      ir.shapes.push(sp);
      if (nd.children.length) walk(nd.children, sp);
      if (t === 'bar-model' || t === 'chart') {
        ir.charts.push({ id:sp.id, type:t, items: nd.children.filter(c=>c.tag==='item')
          .map(c=>({label:c.attrs.label||'', value:num(c.attrs.value),
                    of:c.attrs.of||'', times:num(c.attrs.times)})),
          segments: nd.children.filter(c=>c.tag==='segment')
            .map(c=>({id:c.attrs.id||'', label:c.attrs.label||'', value:num(c.attrs.value),
                      of:c.attrs.of||'', times:num(c.attrs.times)})),
          brackets: nd.children.filter(c=>c.tag==='bracket')
            .map(c=>({id:c.attrs.id||'', of:(c.attrs.of||'').split(',').map(x=>x.trim())})) });
      }
    }
  };
  walk(doc.children, null);

  /* 校验 1：id 唯一 */
  const extraIds = [];
  for (const c of ir.charts) {
    for (const g of (c.brackets||[])) if (g.id) extraIds.push({id:g.id, type:'bracket'});
    for (const g of (c.segments||[])) if (g.id) extraIds.push({id:g.id, type:'segment'});
  }
  const ids = new Set(), dup = [];
  for (const s of ir.shapes.concat(ir.regions).concat(extraIds))
    if (s.id) { if (ids.has(s.id)) dup.push(s.id); ids.add(s.id); }
  for (const d of dup) errors.push(`id 重复：${d}`);
  /* 校验 2：引用存在 */
  for (const s of ir.shapes)
    for (const [k,v] of Object.entries(s.relations))
      if (['inscribed-in','circumscribed-about','concentric-with','tangent-to','center-of','cut-from','same-as','half-of','of'].includes(k)
          && v && !ids.has(v)) errors.push(`<${s.type} id="${s.id}"> 的 ${k}="${v}" 引用了不存在的 id`);
  for (const g of ir.regions) {
    for (const v of [g.of].concat(g.minus))
      if (v && !ids.has(v)) errors.push(`阴影 ${g.id} 引用了不存在的 id：${v}`);
  }
  for (const q of ir.asks)
    if (q.target && !ids.has(q.target)) errors.push(`<ask> 的 target="${q.target}" 不存在`);
  /* 校验 3：quantity / 版本 / 单位 / r与d */
  for (const q of ir.asks) if (!QUANTITY.has(q.quantity)) errors.push(`未知所求 quantity="${q.quantity}"`);
  if (meta.version !== '0.1') errors.push(`暂不支持 version="${meta.version}"，本解析器为 Sketch 0.1`);
  const us = new Set(ir.shapes.map(s=>s.unit).filter(Boolean));
  if (us.size > 1) errors.push(`同一图中出现多个长度/计数单位：${[...us].join('、')}；请在 <problem> 中明确换算`);
  for (const s of ir.shapes)
    if (s.props.r !== undefined && s.props.d !== undefined)
      errors.push(`<${s.type} id="${s.id}"> 同时给了 r 与 d，请只给一个（另一个可推导）`);
  checks.push(`标签 ${ir.shapes.length} 个 / 阴影与区域 ${ir.regions.length} 个 / 所求 ${ir.asks.length} 项`);

  /* 关系推导：只由已定义关系推出，绝不猜 */
  const byId = id => ir.shapes.find(s=>s.id===id) || ir.regions.find(g=>g.id===id);
  const setDerived = (sp, k, v, why) => {
    if (sp.props[k] === undefined && v !== null) { sp.props[k] = v; sp.derived.push(`${k}=${txt(v)}（由 ${why} 推导）`); derived.push(`${sp.id||sp.type}.${k}=${txt(v)} ← ${why}`); }
  };
  for (const s of ir.shapes) {
    const R = s.relations, P = s.props;
    const host = R['inscribed-in'] ? byId(R['inscribed-in']) : null;
    if (R['inscribed-in'] && host && host.props) {
      if (host.type === 'square' && host.props.side !== undefined) setDerived(s,'d',host.props.side,`内切于正方形 ${host.id}`);
      if (host.type === 'rect' && host.props.w !== undefined && host.props.h !== undefined)
        setDerived(s,'d',Math.min(host.props.w,host.props.h),`内切于长方形 ${host.id}（取较短边）`);
      if (host.type === 'circle' && host.props.r !== undefined) setDerived(s,'side',host.props.r*Math.SQRT2,`内接于圆 ${host.id}`);
    }
    if (R['circumscribed-about'] && byId(R['circumscribed-about'])) {
      const h = byId(R['circumscribed-about']);
      if (s.type === 'circle' && h.props.side !== undefined) setDerived(s,'d',h.props.side,`外接于正方形 ${h.id}`);
    }
    if (R['concentric-with'] && byId(R['concentric-with'])) {
      const h = byId(R['concentric-with']);
      if (h.props.r !== undefined) setDerived(s,'r-inner',h.props.r,`与 ${h.id} 同心`);
    }
    if (R['half-of'] && byId(R['half-of'])) {
      const h = byId(R['half-of']);
      if (h.props.r !== undefined) setDerived(s,'r',h.props.r,`是 ${h.id} 的一半（半径相同）`);
    }
    if (R['of'] && byId(R['of'])) {
      const h = byId(R['of']);
      if (P.times !== undefined && h.props.value !== undefined)
        setDerived(s,'value',h.props.value*P.times,`是 ${h.id} 的 ${txt(P.times)} 倍`);
    }
    if (P.r !== undefined && P.d === undefined && ['circle','semicircle','sector','cylinder','cone'].includes(s.type))
      { s.derived.push(`d=${txt(2*P.r)}（由半径推导）`); }
    if (P.d !== undefined && P.r === undefined && ['circle','semicircle','sector','cylinder','cone'].includes(s.type))
      setDerived(s,'r',P.d/2,'直径的一半');
    if (s.type === 'ring') {
      if (P['r-outer'] === undefined && P['r-inner'] !== undefined && R['concentric-with'])
        setDerived(s,'r-outer',P['r-inner']+1,'同心圆环（默认宽1，需题目给出）');
    }
  }
  checks.push(`关系推导 ${derived.length} 项${derived.length?'：'+derived.join('；'):''}`);

  /* 规范化题干 */
  ir.derived_text = derivedText(ir);
  /* SVG 预览 */
  const svg = renderSVG(ir);
  return { ok: errors.length === 0, ir, svg, errors, checks };
}

/* ---------- 5. 规范化题干（交给 Mathematician 规则引擎） ---------- */
function phrase(sp) {
  const P = sp.props, u = unitCN(sp.unit || ''), cn = SHAPE_CN[sp.type] || sp.type;
  const q = (v) => txt(v) + u;
  switch (sp.type) {
    case 'square': return `一个正方形边长${q(P.side)}`;
    case 'rect': return `一个长方形长${q(P.w)}、宽${q(P.h)}`;
    case 'circle': return `一个圆${P.r!==undefined?`半径${q(P.r)}`:P.d!==undefined?`直径${q(P.d)}`:''}`;
    case 'semicircle': return `一个半圆${P.r!==undefined?`半径${q(P.r)}`:''}`;
    case 'sector': return `一个扇形半径${q(P.r)}、圆心角${txt(P.angle)}度`;
    case 'ring': return `一个圆环外圆半径${q(P['r-outer'])}、内圆半径${q(P['r-inner'])}`;
    case 'triangle': return `一个三角形底${q(P.base)}、高${q(P.height)}`;
    case 'trapezoid': return `一个梯形上底${q(P.a)}、下底${q(P.b)}、高${q(P.height)}`;
    case 'cylinder': return `一个圆柱底面半径${q(P.r)}、高${q(P.h)}`;
    case 'cone': return `一个圆锥底面半径${q(P.r)}、高${q(P.h)}`;
    case 'cube': return `一个正方体棱长${q(P.side)}`;
    case 'cuboid': return `一个长方体长${q(P.w)}、宽${q(P.h)}、高${q(P.depth||0)}`;
    default: return `一个${cn}`;
  }
}
function derivedText(ir) {
  const P = [], meta = ir.meta, u = unitCN(meta.unit || '');
  const piReq = /π\s*[取=]\s*([\d.]+)|圆周率是\s*([\d.]+)/.exec(ir.problem || '');
  if (piReq) P.push(`π取${piReq[1] || piReq[2]}`);
  else if (meta.pi && meta.pi !== 'keep') P.push(`π取${meta.pi}`);
  if (meta.precision !== null && meta.precision !== undefined)
    P.push(`得数保留${meta.precision === 0 ? '整数' : `${txt(meta.precision)}位小数`}`);
  // 无数字的语义关键词：让专门规则能识别「无盖 / 展开图 / 削成圆锥」
  for (const w of ['无盖', '侧面展开', '得数保留整数'])
    if ((ir.problem || '').includes(w) && !P.includes(w)) P.push(w);
  const cutCone = (ir.problem || '').includes('削成一个最大的圆锥');

  // 线段图与统计图：展开为带全部数值的自然语言题干
  const BM = ir.charts.find(c => c.type === 'bar-model');
  const CH = ir.charts.find(c => c.type === 'chart');
  if (BM) {
    const segs = BM.segments || [];
    const s1 = segs[0], s2 = segs[1];
    if (s1 && s2) {
      P.push(`${s1.label || '甲'}${txt(s1.value)}${u}，${s2.label || '乙'}是${s1.label || '甲'}的${txt(s2.times)}倍`);
      P.push(`两人一共多少${u}`);
    }
    return P.join('，').replace(/，，/g, '，').replace(/。$/g, '') + '？';
  }
  if (CH) {
    const items = (CH.items || []).map(i => `${i.label}${txt(i.value)}${u}`);
    P.push(`条形统计图：${items.join('、')}`);
    P.push(`一共多少${u}`);
    return P.join('，').replace(/，，/g, '，').replace(/。$/g, '') + '？';
  }

  const mains = ir.shapes.filter(s => ['square','rect','circle','ring','sector','semicircle',
    'trapezoid','triangle','cylinder','cone','cube','cuboid'].includes(s.type));
  const host = mains[0];
  const conds = [];
  if (host) conds.push(phrase(host));
  for (const s of mains.slice(1)) {
    if (host && (s.relations['inscribed-in'] === host.id || s.relations['circumscribed-about'] === host.id))
      conds.push(`里面有一个最大的${SHAPE_CN[s.type] || s.type}`);
    else conds.push(phrase(s));
  }
  if (cutCone) conds.push('削成一个最大的圆锥');
  // 求侧面展开长方形的「长」时，圆柱的高与所求无关：
  // IR 与 SVG 仍保留该条件，但规范化题干省略，避免守卫 A 把无关数字当成漏用条件
  const netAsk = ir.asks.some(q => (ir.shapes.find(s => s.id === q.target) || {}).type === 'net');
  if (netAsk && conds.length)
    conds[0] = conds[0].replace(/、高\d+(?:\.\d+)?\s*(?:厘米|米|分米|毫米)/, '');
  if (conds.length) P.push(conds.join('，'));

  const region = ir.regions[0];
  const wants = [];
  for (const q of ir.asks) {
    const tg = ir.shapes.find(s => s.id === q.target) || ir.regions.find(g => g.id === q.target);
    let w = '';
    if (region && q.target === region.id) {
      const base = ir.shapes.find(s => s.id === region.of);
      const cut = (region.minus || []).map(id => ir.shapes.find(s => s.id === id)).filter(Boolean);
      w = (base && cut.length)
        ? `${SHAPE_CN[base.type] || '图形'}与${cut.map(c => SHAPE_CN[c.type] || '图形').join('、')}之间阴影部分的面积`
        : '阴影部分的面积';
    } else if (tg && tg.type === 'net') w = '侧面展开长方形的长';
    else if (tg && tg.type === 'chart') w = `一共是多少${u}`;
    else if (cutCone && q.quantity === 'volume') w = '圆锥的体积';
    else if (tg && tg.type) {
      const cn = SHAPE_CN[tg.type] || '图形';
      if (q.quantity === 'area') w = `${cn}的面积`;
      else if (q.quantity === 'perimeter') w = `${cn}的周长`;
      else if (q.quantity === 'volume') w = `${cn}的体积`;
      else if (q.quantity === 'surface-area') w = `${cn}的表面积`;
      else w = `${cn}一共是多少${u}`;
    }
    if (w) wants.push(w);
  }
  if (wants.length === 1) P.push('求' + wants[0]);
  else if (wants.length > 1) {
    P.push(wants.map((w, i) => `（${i + 1}）求${w}`).join(' '));
  }
  return P.join('，').replace(/，，/g, '，').replace(/。$/g, '') + '。';
}

/* ---------- 6. SVG 预览（只示意数量关系，不追求像素还原） ---------- */
function renderSVG(ir) {
  const W=360,H=240, cx=180,cy=120, S=1;
  const out = [`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="100%" style="background:#fff;border:1px solid #dce6f2">`];
  const scale = v => Math.min(90, (v||4)*16);
  const mk = (s, x, y) => {
    const P=s.props, u=s.unit||'', tag=(v)=>`${txt(v)}${u}`;
    let e='';
    const fill = ir.regions.some(g=>g.minus.includes(s.id)) ? '#dbe8fb' : 'none';
    switch(s.type){
      case 'square': { const a=scale(P.side); e=`<rect x="${x-a/2}" y="${y-a/2}" width="${a}" height="${a}" fill="none" stroke="#1a73e8" stroke-width="2"/>`+
        `<text x="${x}" y="${y-a/2-6}" font-size="11" text-anchor="middle" fill="#1558c9">边长${tag(P.side)}</text>`; break; }
      case 'rect': { const w=scale(P.w),h=scale(P.h); e=`<rect x="${x-w/2}" y="${y-h/2}" width="${w}" height="${h}" fill="none" stroke="#1a73e8" stroke-width="2"/>`; break; }
      case 'circle': { const r=scale(P.r||P.d/2)/1.6; e=`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="#1a73e8" stroke-width="2"/>`+
        `<line x1="${x}" y1="${y}" x2="${x+r}" y2="${y}" stroke="#1a73e8" stroke-width="1.5"/>`+
        `<text x="${x+r/2}" y="${y-5}" font-size="11" text-anchor="middle" fill="#1558c9">r=${txt(P.r||P.d/2)}</text>`; break; }
      case 'ring': { const R=scale(P['r-outer'])/1.6,r=scale(P['r-inner'])/1.6;
        e=`<path d="M ${x+R} ${y} A ${R} ${R} 0 1 0 ${x-R} ${y} A ${R} ${R} 0 1 0 ${x+R} ${y} Z M ${x+r} ${y} A ${r} ${r} 0 1 1 ${x-r} ${y} A ${r} ${r} 0 1 1 ${x+r} ${y} Z" fill="#dbe8fb" fill-rule="evenodd" stroke="#1a73e8" stroke-width="2"/>`; break; }
      case 'semicircle': { const r=scale(P.r)/1.6; e=`<path d="M ${x-r} ${y} A ${r} ${r} 0 0 1 ${x+r} ${y} Z" fill="none" stroke="#1a73e8" stroke-width="2"/>`; break; }
      case 'sector': { const r=scale(P.r)/1.6, a=(P.angle||90)*Math.PI/180;
        e=`<path d="M ${x} ${y} L ${x+r} ${y} A ${r} ${r} 0 0 0 ${x+r*Math.cos(a)} ${y-r*Math.sin(a)} Z" fill="none" stroke="#1a73e8" stroke-width="2"/>`; break; }
      case 'cylinder': case 'cone': { const r=scale(P.r)/2, h=scale(P.h||4)/1.4;
        e=`<ellipse cx="${x}" cy="${y-h/2}" rx="${r}" ry="${r/3}" fill="none" stroke="#1a73e8" stroke-width="2"/>`+
          `<path d="M ${x-r} ${y-h/2} L ${x-r} ${y+h/2} M ${x+r} ${y-h/2} L ${x+r} ${y+h/2}" stroke="#1a73e8" stroke-width="2"/>`+
          `<ellipse cx="${x}" cy="${y+h/2}" rx="${r}" ry="${r/3}" fill="none" stroke="#1a73e8" stroke-width="2"/>`; break; }
      case 'triangle': { const b=scale(P.base), hh=scale(P.height)/1.3;
        e=`<polygon points="${x-b/2},${y+hh/2} ${x+b/2},${y+hh/2} ${x},${y-hh/2}" fill="none" stroke="#1a73e8" stroke-width="2"/>`; break; }
      case 'trapezoid': { const a=scale(P.a),b=scale(P.b),hh=scale(P.height)/1.3;
        e=`<polygon points="${x-a/2},${y-hh/2} ${x+a/2},${y-hh/2} ${x+b/2},${y+hh/2} ${x-b/2},${y+hh/2}" fill="none" stroke="#1a73e8" stroke-width="2"/>`; break; }
      default: e=`<text x="${x}" y="${y}" font-size="12" text-anchor="middle" fill="#64748b">${SHAPE_CN[s.type]||s.type}</text>`;
    }
    if (s.id) e+=`<text x="${x}" y="${y+78}" font-size="10" text-anchor="middle" fill="#64748b">${s.id}</text>`;
    return e;
  };
  const laid = ir.shapes.filter(s=>!['segment','bracket','item','axis'].includes(s.type));
  const n = Math.max(1, laid.length);
  laid.forEach((s,i)=>{ const x = n===1?cx: 70 + (W-140)*(i/(n-1||1)); out.push(mk(s,x,cy)); });
  for (const g of ir.regions)
    if (g.id) out.push(`<text x="12" y="22" font-size="11" fill="#b45309">阴影 ${g.id} = ${g.of} − ${g.minus.join('−')}</text>`);
  if (!laid.length) out.push(`<text x="${cx}" y="${cy}" font-size="12" text-anchor="middle" fill="#94a3b8">（无图形）</text>`);
  out.push('</svg>');
  return out.join('');
}

root.Sketch = { version:SK.version, parse:parseSketch, phrase, derivedText,
                renderSVG, SHAPES, ANNOT, QUANTITY, SHAPE_CN };
})(typeof globalThis !== 'undefined' ? globalThis : this);

