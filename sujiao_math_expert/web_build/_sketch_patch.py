# -*- coding: utf-8 -*-
p = '_sketch.js'
s = open(p, encoding='utf-8').read()

# 1. 子标签检查提前（否则被当成未知标签）
a = """      if (CONTAINERS.includes(t)) { walk(nd.children, parent); continue; }
      if (!SHAPES.includes(t) && !ANNOT.includes(t)) {"""
b = """      if (CONTAINERS.includes(t)) { walk(nd.children, parent); continue; }
      if (CHILD_TAGS.includes(t)) continue;
      if (!SHAPES.includes(t) && !ANNOT.includes(t)) {"""
assert s.count(a) == 1
s = s.replace(a, b)
a2 = """      if (CHILD_TAGS.includes(t)) continue;
      const sp ="""
assert s.count(a2) == 1
s = s.replace(a2, """      const sp =""")

# 2. 单位始终附加
a3 = """  const q = (v) => txt(v) + (u && /^[a-z]+$/.test(u) ? '' : u);"""
b3 = """  const q = (v) => txt(v) + u;"""
assert s.count(a3) == 1
s = s.replace(a3, b3)

# 3. 重写 derivedText
start = s.index('function derivedText(ir) {')
end = s.index('/* ---------- 6. SVG 预览')
new = r'''function derivedText(ir) {
  const P = [], meta = ir.meta, u = meta.unit || '';
  const piReq = /π\s*[取=]\s*([\d.]+)|圆周率是\s*([\d.]+)/.exec(ir.problem || '');
  if (piReq) P.push(`π取${piReq[1] || piReq[2]}`);
  else if (meta.pi && meta.pi !== 'keep') P.push(`π取${meta.pi}`);
  if (meta.precision !== null && meta.precision !== undefined)
    P.push(`得数保留${meta.precision === 0 ? '整数' : `${txt(meta.precision)}位小数`}`);
  // 无数字的语义关键词：让专门规则能识别「无盖 / 展开图 / 削成圆锥」
  for (const w of ['无盖', '侧面展开', '削成一个最大的圆锥', '得数保留整数'])
    if ((ir.problem || '').includes(w) && !P.includes(w)) P.push(w);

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
  if (wants.length === 1) P.push((region ? '' : '求') + wants[0]);
  else if (wants.length > 1) {
    P.push(wants.map((w, i) => `（${i + 1}）求${w}`).join(' '));
  }
  return P.join('，').replace(/，，/g, '，').replace(/。$/g, '') + '。';
}

'''
s = s[:start] + new + s[end:]
open(p, 'w', encoding='utf-8').write(s)
print('patched _sketch.js')
