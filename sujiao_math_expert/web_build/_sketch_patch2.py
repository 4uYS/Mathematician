# -*- coding: utf-8 -*-
p = '_sketch.js'
s = open(p, encoding='utf-8').read()

# 1. 单位中文映射（规则库按中文单位书写）
a = """function unitOf(ir, node) { return (node.attrs.unit || ir.meta.unit || '').trim(); }"""
b = """const UNIT_CN = { cm:'厘米', m:'米', dm:'分米', mm:'毫米', km:'千米' };
function unitOf(ir, node) { return (node.attrs.unit || ir.meta.unit || '').trim(); }
function unitCN(u) { return UNIT_CN[u] || u || ''; }"""
assert s.count(a) == 1
s = s.replace(a, b)
a = """  const P = sp.props, u = sp.unit || '', cn = SHAPE_CN[sp.type] || sp.type;"""
b = """  const P = sp.props, u = unitCN(sp.unit || ''), cn = SHAPE_CN[sp.type] || sp.type;"""
assert s.count(a) == 1
s = s.replace(a, b)

# 2. 所求句始终带「求」；削圆锥措辞后置并改所求；统计/线段图单位用中文
a2 = """  for (const w of ['无盖', '侧面展开', '削成一个最大的圆锥', '得数保留整数'])
    if ((ir.problem || '').includes(w) && !P.includes(w)) P.push(w);"""
b2 = """  for (const w of ['无盖', '侧面展开', '得数保留整数'])
    if ((ir.problem || '').includes(w) && !P.includes(w)) P.push(w);
  const削 = (ir.problem || '').includes('削成一个最大的圆锥');"""
assert s.count(a2) == 1
s = s.replace(a2, b2)

a3 = """  if (conds.length) P.push(conds.join('，'));

  const region = ir.regions[0];"""
b3 = """  if (削) conds.push('削成一个最大的圆锥');
  if (conds.length) P.push(conds.join('，'));

  const region = ir.regions[0];"""
assert s.count(a3) == 1
s = s.replace(a3, b3)

a4 = """    else if (tg && tg.type === 'chart') w = `一共是多少${u}`;"""
b4 = """    else if (tg && tg.type === 'chart') w = `一共是多少${u}`;
    else if (削 && q.quantity === 'volume') w = '圆锥的体积';"""
assert s.count(a4) == 1
s = s.replace(a4, b4)

a5 = """  if (wants.length === 1) P.push((region ? '' : '求') + wants[0]);"""
b5 = """  if (wants.length === 1) P.push('求' + wants[0]);"""
assert s.count(a5) == 1
s = s.replace(a5, b5)

# 3. 线段图 / 统计图单位也用中文
s = s.replace("""function derivedText(ir) {
  const P = [], meta = ir.meta, u = meta.unit || '';""",
"""function derivedText(ir) {
  const P = [], meta = ir.meta, u = unitCN(meta.unit || '');""")

open(p, 'w', encoding='utf-8').write(s)
print('patched')
