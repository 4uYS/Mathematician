# Mathematician Pro v0.3.0 alpha · Axiom + Snapshot 0.1

> 发布版 · 2026-12-28 · 在线地址 https://4uys.github.io/Mathematician/
> 通道：Pro（高级版）｜阶段：alpha｜内部代号：Axiom｜能力扩展：Snapshot 0.1

## 这一版是什么

在 `Mathematician Pro v0.3.0 alpha · Axiom`（M0 基线冻结 / M1 条件 IR v2 双轨观测 /
M2 50 条 Relation Spec / M3 8 条布尔剪枝与 FI 29 条故障注入门）之上，补齐并发布：

1. **AI 拍题 → Sketch 0.1 + Motion 0.1**：本地取图（相册或摄像头，图片不上传），
   复制根目录 [`prompt.md`](prompt.md) 提示词包连同照片交给任意支持图片输入的 AI；
   把返回的 `<sketch>` + `<motion>` 粘回页面，即生成 SVG 预览与**无隐含条件** GIF 动图。
   - 条件不足 → 只输出「请补充条件」+ 具体缺项，不猜数值、不生成图
   - 注入未声明数值 / derive 帧缺「标注来源」→ 动图编译器直接拒绝
   - 规范化题干可一键送入既有求解链路，复用数量关系式、脱式、答句、验算与 π 策略
2. **提示词托管到根目录 `prompt.md`**：唯一真源，构建时内嵌进单文件 HTML，页内显示副本哈希。
3. **手写千道试题测验**：1000 道按教材数量关系人工编制句式、固定种子参数、
   `fractions.Fraction` 独立精确核算答案；出题过程不读取规则库、不贴合任何 pattern。
4. **架构级修复（不是补规则）**：千题验收首轮抓出 259 处错答，全部是「规则命中但所答非所问 /
   结果不合小学口径」。新增两道通用布尔守卫：
   - 守卫 C：所求语义细颗粒词表 + `ASK_TAG` 扩充 + `ask_compatible` 相容集扩充
   - 守卫 D：小学结果合理性（负数剩余、非整数车辆/箱数、百分率 >100）直接拒绝
   - 另修 2 处语义抢答：`mul_sub_remain` 加结构互斥，`mul_sub_give` 扩通用量词/动词

## 验收结果

```
CI ALL PASS       （M1/M2/M3 门 · 浏览器端 Pro CI · Python 版 CI · 扩展用例 · 项目包 Pro CI）
CI 1000 PASS      1000 题 · 错答 0 · 答句格式 0 问题
  浏览器端  PASS 438 / MISS 562 / WRONG 0
  Python 版 PASS 448 / MISS 552 / WRONG 0
  项目包版  PASS 448 / MISS 552 / WRONG 0
  跨端差异 16：D_RENDER 6（数值等价写法不同）/ D_COVER 10（JS 未覆盖，已入缺口池）
SNAPSHOT TEST PASS 23 项
VERIFY OMNI PASS   8 个模型 / 71 份档案，自检 8/8
```

**硬指标沿用**：错答必须为 0，宁可输出「暂未覆盖」。MISS 是诚实提示，不算错答；
千题里 552–562 道未覆盖，已作为 M3 后续批次与覆盖缺口池的输入，不临时补贴合措辞的规则。

## 页面与文件

| 路径 | 内容 |
|---|---|
| `index.html` | 发布版单文件网页（蓝色主题 / 白底 / 直角按钮 / 纯离线） |
| `prompt.md` | 拍题提示词唯一真源 |
| `flash/index.html` | 旧 Flash v0.0.1 preview 回退入口 |
| `docs/` | 千题验收报告、拍题说明、差异表与研读笔记 |
| `专家系统_单文件网页版.html` | 旧 Flash 原件 |

## 已知边界（如实）

- 拍照与提示词包在本机完成，网页**不内嵌大模型、不发外部请求**；AI 输出需人工粘贴回来
- SVG 是数量关系示意，不做像素还原；GIF 在真实浏览器用 canvas 渲染，无 canvas 环境走纯 JS 栅格降级
- `gold_cases` 160 条仍是槽位规格，人工独立核算在 M3 每批消费缺口池时逐批补
- B 轨（Relation Spec / 8 剪枝）尚未接管输出，线上求解仍走 legacy 500 条路径
- 10 处 `D_COVER` 与 6 处 `D_RENDER` 已记录待修，不影响错答 0
