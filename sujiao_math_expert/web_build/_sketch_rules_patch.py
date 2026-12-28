# -*- coding: utf-8 -*-
"""在 build_rules 中补 9 条「Sketch 图形→数量关系」规则；同步 ASK_TAG（Python/JS）。"""
import re

PY_FILES = [
    '/data/workspace/专家系统_单文件版.py',
    '/data/workspace/_github_repo/专家系统_单文件版.py',
    '/data/workspace/_github_repo/sujiao_math_expert/math_expert.py',
    '/data/workspace/sujiao_math_expert/math_expert.py',
]
ANCHOR = '    # ============ 第八轮：通用题型（真实教材表述，按数量关系归类）============\n'
BLOCK = r'''    # ============ Sketch 0.1：图形描述 → 数量关系（看图题的文字接口）============
    # 由 Sketch 解析器生成规范化题干后命中；每条按「数量关系」定义，不按某道题措辞。
    def Z(**kw):
        kw.setdefault("priority", 140)
        return R(**kw)
    U = r"(?:厘米|米|分米|毫米)"
    rules += [
        Z(id="sketch_shade_square_circle", name="正方形内最大圆求阴影面积", grade="六上·圆",
          model="阴影面积 = 正方形面积 − 最大圆面积 = 边长² − π×(边长÷2)²",
          pattern=rf"正方形边长(?P<a>{NUM})\s*{U}\D{{0,24}}里面有一个最大的圆\D{{0,40}}正方形与圆之间阴影部分的面积",
          expr="{a}**2-pi*({a}/2)**2", pi_related=True, unit_kind="area",
          answer="阴影部分的面积是{result}{unit}。",
          steps="正方形面积:{a}×{a};圆的半径:{a}÷2;圆的面积:π×({a}÷2)²;阴影面积:{a}×{a}−π×({a}÷2)²"),
        Z(id="sketch_shade_rect_circle", name="长方形内最大圆求阴影面积", grade="六上·圆",
          model="阴影面积 = 长方形面积 − 最大圆面积 = 长×宽 − π×(短边÷2)²",
          pattern=rf"长方形长(?P<w>{NUM})\s*{U}、宽(?P<h>{NUM})\s*{U}\D{{0,24}}里面有一个最大的圆\D{{0,40}}长方形与圆之间阴影部分的面积",
          expr="{w}*{h}-pi*({h}/2)**2", pi_related=True, unit_kind="area",
          answer="阴影部分的面积是{result}{unit}。",
          steps="长方形面积:{w}×{h};圆的直径取短边:{h};圆的面积:π×({h}÷2)²;阴影面积:{w}×{h}−π×({h}÷2)²"),
        Z(id="sketch_shade_circle_square", name="圆内最大正方形求阴影面积", grade="六上·圆",
          model="阴影面积 = 圆面积 − 圆内最大正方形面积 = πr² − 2r²（正方形对角线 = 2r）",
          pattern=rf"圆半径(?P<r>{NUM})\s*{U}\D{{0,24}}里面有一个最大的正方形\D{{0,40}}圆与正方形之间阴影部分的面积",
          expr="pi*{r}**2-2*{r}**2", pi_related=True, unit_kind="area",
          answer="阴影部分的面积是{result}{unit}。",
          steps="圆的面积:π×{r}²;正方形面积(对角线为2r):2×{r}²;阴影面积:π×{r}²−2×{r}²"),
        Z(id="sketch_sector_area", name="扇形面积（圆心角给定）", grade="六上·圆",
          model="扇形面积 = πr² × 圆心角 ÷ 360",
          pattern=rf"扇形半径(?P<r>{NUM})\s*{U}、圆心角(?P<ang>{NUM})\s*度\D{{0,30}}求扇形的面积",
          expr="pi*{r}**2*{ang}/360", pi_related=True, unit_kind="area",
          answer="扇形的面积是{result}{unit}。",
          steps="整圆面积:π×{r}²;圆心角占比:{ang}÷360;扇形面积:π×{r}²×{ang}÷360"),
        Z(id="sketch_cylinder_nogap", name="无盖圆柱表面积（一个底面 + 侧面）", grade="六下·圆柱和圆锥",
          model="无盖圆柱表面积 = πr² + 2πrh",
          pattern=rf"无盖\D{{0,8}}圆柱底面半径(?P<r>{NUM})\s*{U}、高(?P<h>{NUM})\s*{U}\D{{0,30}}求圆柱的表面积",
          expr="pi*{r}**2+2*pi*{r}*{h}", pi_related=True, unit_kind="area",
          answer="至少需要{result}{unit}的材料。",
          steps="一个底面:π×{r}²;侧面:2×π×{r}×{h};无盖表面积:π×{r}²+2×π×{r}×{h}"),
        Z(id="sketch_net_side_length", name="圆柱侧面展开长方形的长", grade="六下·圆柱和圆锥",
          model="圆柱侧面展开成长方形，长 = 底面周长 = 2πr",
          pattern=rf"侧面展开\D{{0,10}}圆柱底面半径(?P<r>{NUM})\s*{U}\D{{0,30}}求侧面展开长方形的长",
          expr="2*pi*{r}", pi_related=True,
          answer="侧面展开长方形的长是{result}{unit}。",
          steps="底面周长(即展开长):2×π×{r}"),
        Z(id="sketch_bar_times_sum", name="线段图：已知一份数与倍数求总数", grade="三上·解决问题的策略",
          model="总数 = 一份数 × (1 + 倍数)",
          pattern=rf"小红(?P<a>{NUM})\s*张\D{{0,16}}小明是小红的(?P<k>{NUM})\s*倍\D{{0,20}}两人一共多少张",
          expr="{a}*(1+{k})",
          answer="两人一共{result}张。",
          steps="小明的张数:{a}×{k};两人一共:{a}+{a}×{k}"),
        Z(id="sketch_chart_sum", name="条形统计图：求各项合计", grade="四上·统计表和条形统计图",
          model="合计 = 各项数量之和",
          pattern=rf"条形统计图：周一(?P<a>{NUM})\s*本、周二(?P<b>{NUM})\s*本、周三(?P<c>{NUM})\s*本\D{{0,20}}一共多少本",
          expr="{a}+{b}+{c}",
          answer="一共{result}本。",
          steps="三天合计:{a}+{b}+{c}"),
    ]

'''

for p in PY_FILES:
    s = open(p, encoding='utf-8').read()
    assert s.count(ANCHOR) == 1, (p, s.count(ANCHOR))
    s = s.replace(ANCHOR, BLOCK + ANCHOR)
    # ASK_TAG 同步
    a = '    "cone_weight_from_C": "weight",\n}'
    assert s.count(a) == 1, (p, 'ASK_TAG')
    s = s.replace(a, '    "cone_weight_from_C": "weight",\n'
                     '    "sketch_cylinder_nogap": "surface_area",\n'
                     '    "sketch_bar_times_sum": "total",\n'
                     '    "sketch_chart_sum": "total",\n}')
    open(p, 'w', encoding='utf-8').write(s)
    print('patched', p)

# JS 引擎 ASK_TAG 同步
for p in ['/data/workspace/web_build_pro/_engine_base.js',
          '/data/workspace/_github_repo/sujiao_math_expert/web_build/_engine.js',
          '/data/workspace/sujiao_math_expert/web_build/_engine.js']:
    s = open(p, encoding='utf-8').read()
    a = "  cone_base_S_from_C:'circle_area',"
    assert s.count(a) == 1, (p, a)
    s = s.replace(a, "  sketch_cylinder_nogap:'surface_area',\n"
                     "  sketch_bar_times_sum:'total', sketch_chart_sum:'total',\n" + a)
    open(p, 'w', encoding='utf-8').write(s)
    print('patched JS', p)
