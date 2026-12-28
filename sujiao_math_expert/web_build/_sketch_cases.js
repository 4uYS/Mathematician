// 15 道人工图形题：Sketch 源 + 人工核算答案
const SKETCH_CASES = [
{id:'G1', expect:'16−4π', xml:`<sketch version="0.1" unit="cm" pi="keep">
<title>正方形内最大的圆</title><problem>求阴影部分的面积。</problem>
<scene><square id="sq" side="4"/><circle id="c" inscribed-in="sq"/><shade id="sh" of="sq" minus="c"/></scene>
<ask target="sh" quantity="area"/></sketch>`},
{id:'G2', expect:'3.44', xml:`<sketch version="0.1" unit="cm">
<title>正方形内最大的圆（取3.14）</title><problem>π取3.14，求阴影部分的面积。</problem>
<scene><square id="sq" side="4"/><circle id="c" inscribed-in="sq"/><shade id="sh" of="sq" minus="c"/></scene>
<ask target="sh" quantity="area"/></sketch>`},
{id:'G3', expect:'16π', xml:`<sketch version="0.1" unit="m">
<title>圆环</title><problem>求圆环的面积。</problem>
<scene><ring id="road" r-outer="5" r-inner="3"/></scene>
<ask target="road" quantity="area"/></sketch>`},
{id:'G4', expect:'2π+4', xml:`<sketch version="0.1" unit="cm">
<title>半圆</title><problem>求这个半圆的周长。</problem>
<scene><semicircle id="semi" r="2"/></scene>
<ask target="semi" quantity="perimeter"/></sketch>`},
{id:'G5', expect:'24−4π', xml:`<sketch version="0.1" unit="cm">
<title>长方形内最大的圆</title><problem>求长方形与圆之间阴影部分的面积。</problem>
<scene><rect id="rc" w="6" h="4"/><circle id="c" inscribed-in="rc"/><shade id="sh" of="rc" minus="c"/></scene>
<ask target="sh" quantity="area"/></sketch>`},
{id:'G6', expect:'9π', xml:`<sketch version="0.1" unit="cm">
<title>扇形</title><problem>求扇形的面积。</problem>
<scene><sector id="sec" r="6" angle="90"/></scene>
<ask target="sec" quantity="area"/></sketch>`},
{id:'G7', expect:'69π', xml:`<sketch version="0.1" unit="cm">
<title>无盖圆柱笔筒</title><problem>做一个无盖的圆柱形笔筒，至少需要多少平方厘米材料？</problem>
<scene><cylinder id="cyl" r="3" h="10"/></scene>
<ask target="cyl" quantity="surface-area"/></sketch>`},
{id:'G8', expect:'8π', xml:`<sketch version="0.1" unit="dm">
<title>圆柱削圆锥</title><problem>把圆柱削成一个最大的圆锥，圆锥的体积是多少？</problem>
<scene><cylinder id="cyl" r="2" h="6"/></scene>
<ask target="cyl" quantity="volume"/></sketch>`},
{id:'G9', expect:'18.84', xml:`<sketch version="0.1" unit="cm">
<title>圆柱侧面展开图</title><problem>π取3.14，圆柱侧面展开成长方形，长方形的长是多少厘米？</problem>
<scene><cylinder id="cyl" r="3" h="10"/><net id="nt" of="cyl"/></scene>
<ask target="nt" quantity="value"/></sketch>`},
{id:'G10', expect:'48', xml:`<sketch version="0.1" unit="张">
<title>倍数线段图</title><problem>两人一共多少张邮票？</problem>
<scene><bar-model id="bm"><segment id="s1" label="小红" value="12"/><segment id="s2" label="小明" of="s1" times="3"/><bracket id="all" of="s1,s2"/></bar-model></scene>
<ask target="all" quantity="value"/></sketch>`},
{id:'G11', expect:'80', xml:`<sketch version="0.1" unit="本">
<title>条形统计图</title><problem>三天一共多少本？</problem>
<scene><chart id="ch" type="bar"><item label="周一" value="20"/><item label="周二" value="35"/><item label="周三" value="25"/><axis unit="本"/></chart></scene>
<ask target="ch" quantity="value"/></sketch>`},
{id:'G12', expect:'4π−8', xml:`<sketch version="0.1" unit="cm">
<title>圆内最大的正方形</title><problem>求圆与正方形之间阴影部分的面积。</problem>
<scene><circle id="c" r="2"/><square id="sq" inscribed-in="c"/><shade id="sh" of="c" minus="sq"/></scene>
<ask target="sh" quantity="area"/></sketch>`},
{id:'G13', expect:'25', xml:`<sketch version="0.1" unit="cm">
<title>梯形</title><problem>求梯形的面积。</problem>
<scene><trapezoid id="tz" a="4" b="6" height="5"/></scene>
<ask target="tz" quantity="area"/></sketch>`},
{id:'G14', expect:'54', xml:`<sketch version="0.1" unit="cm">
<title>正方体</title><problem>求正方体的表面积。</problem>
<scene><cube id="cb" side="3"/></scene>
<ask target="cb" quantity="surface-area"/></sketch>`},
{id:'G15', expect:'37.68', xml:`<sketch version="0.1" unit="cm">
<title>圆锥</title><problem>π取3.14，求圆锥的体积。</problem>
<scene><cone id="co" r="3" h="4"/></scene>
<ask target="co" quantity="volume"/></sketch>`}
];
if (typeof module !== 'undefined') module.exports = SKETCH_CASES;
