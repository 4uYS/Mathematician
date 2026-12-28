# Sketch（草图）0.1 · 图形描述语言规范

> **定位**：一种类似 HTML 的**声明式标记语言**，不是编程语言。
> 用纯文本描述一张图（小学应用题里的图形），让 `Mathematician` 不必"看图"
> 也能拿到图的全部条件：形状、尺寸、位置关系、阴影、所求。
>
> **设计目标**：可写（人能手写）、可读（能渲染成 SVG 核对）、可解（能转成数量关系式与答句）。
> **不做**：自由绘图、坐标精确还原、图像识别、样式美化（Sketch 描述的是数量关系，不是像素）。

---

## 一、语法总览

- UTF-8 纯文本；标签小写、属性小写，形如 `<tag attr="value"/>` 或 `<tag ...>...</tag>`
- 属性一律双引号；注释 `<!-- ... -->`；**无脚本、无循环、无变量、无 CSS**
- 根元素 `<sketch>`，其下按语义分区，顺序不限但建议如下：

```xml
<sketch version="0.1" unit="cm" pi="keep">
  <title>正方形内最大的圆</title>
  <problem>求阴影部分的面积。</problem>
  <scene> ... 图形与关系 ... </scene>
  <ask target="sh" quantity="area"/>
</sketch>
```

| 根属性 | 含义 | 取值 |
|---|---|---|
| `version` | 语言版本 | `0.1` |
| `unit` | 默认长度单位，子标签可覆盖 | `cm` `m` `dm` `mm` `km` |
| `pi` | π 策略；与系统全局口径一致 | `keep`（默认，保留 π）/ `3.14` / 其他近似值 |
| `precision` | 近似结果保留位数 | 整数，`0` 表示保留整数 |

`<title>` 图名；`<problem>` 文字题干（可含「π取3.14」「得数保留整数」等要求，优先于根属性）；
`<scene>` 图形定义；`<ask>` 所求（可多个，对应分小问）。

---

## 二、图形元素（`<scene>` 内）

### 2.1 基本量属性（所有图形通用）

| 属性 | 含义 | 例 |
|---|---|---|
| `id` | 唯一标识，供关系/阴影/所求引用 | `id="sq"` |
| `r` / `d` | 半径 / 直径（二选一，可互相推导） | `r="3"` |
| `side` | 正方形边长 | `side="4"` |
| `w` / `h` | 长方形的长、宽（或水平/竖直尺寸） | `w="6" h="4"` |
| `base` / `height` | 三角形/平行四边形的底与高 | `base="8" height="5"` |
| `a` `b` `c` | 三角形三边 | `a="3" b="4" c="5"` |
| `n` | 等分数 / 份数 / 个数 | `n="4"` |
| `unit` | 覆盖根单位 | `unit="m"` |

数值可写整数、小数、分数（`3/2`）、含 π（`2π`）。**每个几何量都可省略**，由关系推导。

### 2.2 标签表

| 标签 | 含义 | 主要属性 |
|---|---|---|
| `<square/>` | 正方形 | `side` |
| `<rect/>` | 长方形 | `w` `h` |
| `<circle/>` | 圆 | `r` / `d` |
| `<semicircle/>` | 半圆 | `r` / `d` |
| `<sector/>` | 扇形 | `r` `angle`（圆心角，度） |
| `<ring/>` | 圆环 | `r-outer` `r-inner` 或 `R` `r` |
| `<triangle/>` | 三角形 | `base` `height` `a b c` `type="right"` |
| `<parallelogram/>` | 平行四边形 | `base` `height` |
| `<trapezoid/>` | 梯形 | `a`（上底）`b`（下底）`height` |
| `<polygon/>` | 正多边形 | `n` `side` |
| `<cylinder/>` | 圆柱 | `r` `h` |
| `<cone/>` | 圆锥 | `r` `h` |
| `<cuboid/>` | 长方体 | `w` `h` `depth` |
| `<cube/>` | 正方体 | `side` |
| `<net of="id"/>` | 立体图形的展开图 | `of` |
| `<line/>` | 线段（含标注尺寸） | `length` `label` |
| `<bar-model/>` | 线段图（倍数/和差关系） | 见下 |
| `<chart/>` | 统计图 | `type="bar\|line\|pie"` |
| `<group/>` | 组合容器 | `id` |

### 2.3 关系（写在图形标签上的属性）

| 属性 | 含义 |
|---|---|
| `inscribed-in="id"` | 内切于（圆在正方形内、正方形在圆内） |
| `circumscribed-about="id"` | 外接于 |
| `concentric-with="id"` | 同心 |
| `tangent-to="id"` | 相切 |
| `center-of="id"` | 位于中心 |
| `cut-from="id"` | 从某图形中挖去 |
| `same-as="id"` | 与某量相等（配合等长刻痕） |
| `half-of="id"` | 是某图形的一半 |
| `divided-into="n"` | 被平均分成 n 份 |

关系用来**推导省略的几何量**，推导结果写进「审题依据」，不凭空填数。

### 2.4 标注元素

| 标签 | 含义 |
|---|---|
| `<dim target="id" value="4" unit="cm"/>` | 尺寸标注（标在图上、作为条件） |
| `<label target="id" text="4cm"/>` | 文字标注 |
| `<right-angle at="A"/>` | 直角标记 |
| `<tick target="a,b"/>` | 等长刻痕（两线段相等） |
| `<parallel a="id1" b="id2"/>` | 平行标记 |
| `<angle target="id" value="90"/>` | 角度标注 |
| `<shade id="sh" of="sq" minus="c"/>` | 阴影 = of 减 minus（可多个 minus，逗号分隔） |
| `<region id="r" op="union\|difference\|intersection" a="" b=""/>` | 通用区域运算 |

### 2.5 线段图与统计图

```xml
<bar-model id="bm">
  <segment id="s1" label="小红" value="12" unit="张"/>
  <segment id="s2" label="小明" of="s1" times="3"/>
  <bracket id="all" of="s1,s2" label="一共？"/>
</bar-model>

<chart id="ch" type="bar">
  <item label="周一" value="20"/>
  <item label="周二" value="35"/>
  <item label="周三" value="25"/>
  <axis unit="本"/>
</chart>
```

---

## 三、所求 `<ask>`

```xml
<ask target="sh" quantity="area"/>
<ask target="c" quantity="perimeter"/>
<ask target="cyl" quantity="volume"/>
<ask target="ch" quantity="value" item="周二"/>
```

| `quantity` | 含义 |
|---|---|
| `area` | 面积（阴影/组合图形） |
| `perimeter` | 周长（含组合图形外沿） |
| `volume` | 体积 |
| `surface-area` | 表面积（含"无盖"等由 `<problem>` 文字决定） |
| `value` / `count` | 统计图读数、线段图求值 |
| `ratio` / `percent` | 比值、百分率 |

`target` 必须是已定义的 `id`；`ask` 可多个，对应**分小问**，答句按序号汇总。

---

## 四、语义约束（解析器必须校验）

1. `id` 唯一；所有 `of` / `minus` / `target` / `a` `b` 引用必须存在
2. `r` 与 `d` 不同时给出（可推导）；数值必须非负
3. 单位可继承根 `unit`，但**同一 `<sketch>` 内长度单位不一致时报错**（避免"米→厘米"隐式丢失；换算由 `<problem>` 明确要求）
4. 未知标签/属性 → 报错并给出候选，不静默忽略
5. `<ask>` 的 `quantity` 与目标图形类型必须相容（如对 `<circle>` 不能求 `volume`）
6. 推导出的量必须注明来源（`inscribed-in` 等），**不猜测条件**；缺条件时输出「最接近规则与缺失条件」

---

## 五、与 Mathematician 的接口

Sketch 文档经解析器产出 **IR（中间表示，JSON）**：

```
{meta:{version,unit,pi,precision},title,problem,
 shapes:[{id,type,props,derived,relations}],
 regions:[{id,op,operands}], asks:[{target,quantity}],
 norms:[...],                // 尺寸/直角/等长等标注
 derived_text:"..."}         // 规范化文字题干，交给规则引擎
```

`derived_text` 把图形条件改写成系统能读的句子，例如：

> 一个正方形边长4厘米，里面有一个最大的圆，求正方形与圆之间的阴影部分面积。

随后走既有链路：**数量关系式 → 解 → 答 → 验算**，
圆题默认保留 π、`<problem>` 写明要求才取近似值；分小问按序号汇总答句。

解析器同时产出 **SVG 预览**，用于人工核对"我写的 Sketch 是不是我想的那张图"。

---

## 六、完整示例

### 例 1 正方形内最大的圆（阴影面积）

```xml
<sketch version="0.1" unit="cm" pi="keep">
  <title>正方形内最大的圆</title>
  <problem>求阴影部分的面积。</problem>
  <scene>
    <square id="sq" side="4"/>
    <circle id="c" inscribed-in="sq"/>
    <shade id="sh" of="sq" minus="c"/>
  </scene>
  <ask target="sh" quantity="area"/>
</sketch>
```
推导：`c` 内切 → `d = side = 4`，`r = 2`。答：`16−4π` 平方厘米（保留 π）。

### 例 2 圆环与周长（分小问）

```xml
<sketch version="0.1" unit="m" pi="3.14">
  <title>圆形花坛与小路</title>
  <problem>（得数保留两位小数）</problem>
  <scene>
    <circle id="pool" r="5"/>
    <ring id="road" r-inner="5" r-outer="6"/>
  </scene>
  <ask target="road" quantity="area"/>
  <ask target="road" quantity="perimeter"/>
</sketch>
```

### 例 3 线段图（倍数关系）

```xml
<sketch version="0.1" unit="张">
  <title>倍数线段图</title>
  <problem>两人一共多少张邮票？</problem>
  <scene>
    <bar-model id="bm">
      <segment id="s1" label="小红" value="12"/>
      <segment id="s2" label="小明" of="s1" times="3"/>
      <bracket id="all" of="s1,s2"/>
    </bar-model>
  </scene>
  <ask target="all" quantity="value"/>
</sketch>
```
答：48 张。

---

## 七、版本与命名

语言版本独立于系统版本：`Sketch 0.1`，文档根 `version="0.1"`。
承载它的系统按既有命名规范写作
`Mathematician Pro v0.0.1 preview + Sketch 0.1`（通道名不变，能力作为扩展标注）。
后续可演进 `0.2`（坐标系、折线统计图读数、立体展开图折叠），
但**保持"声明式、无脚本、可人工核对"**三条底线。
