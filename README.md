# Mathematician

**Mathematician Pro v0.3.0 alpha · Axiom + Snapshot 0.1**（当前发布版，代号 `Axiom`）

苏教版（2024 新课标新版教材）小学数学应用题解题专家系统。规则驱动，按「数量关系式 → 解 → 答 → 验算」书写；**圆相关题目默认结果保留 π**，仅当题目明确要求时才取近似值。

## 在线访问（GitHub Pages）

**https://4uys.github.io/Mathematician/** — 蓝色主题、白色背景、直角按钮，单文件自包含、断网可用。

旧版回退入口：https://4uys.github.io/Mathematician/flash/ （Flash v0.0.1 preview）。

发布说明见 [RELEASE_v0.3.0-alpha_Snapshot.md](RELEASE_v0.3.0-alpha_Snapshot.md)。

## 快速开始

### 网页版（推荐，离线可用）

浏览器打开 [`index.html`](index.html)：一个 HTML 文件，内嵌 WebAssembly 精确有理数内核、
500 条数量关系规则、Pro 语义层、M1 条件 IR v2 观测、M3 剪枝规格、拍题面板，以及
Sketch 0.1 解析器与 Motion 0.1 GIF 编码器。无外链、无 fetch。

内置示例按钮、自动/分步列式/列方程切换、只看答句、复制下载、规则库搜索、结构化报告、
「一键自检」以及 **AI 拍题** 面板。

### AI 拍题 → Sketch + Motion

1. 页面「AI 拍题」面板用相册或摄像头取图（**图片只留在本机，不上传**）
2. 点「复制提示词包」，把根目录 [`prompt.md`](prompt.md) 连同照片发给任意支持图片输入的 AI
3. 把 AI 返回的 `<sketch>` + `<motion>`（或 `<supplement>`）粘回输入框
4. 点「解析并生成」→ SVG 预览 + 无隐含条件 GIF 动图；可一键把规范化题干送进求解链路

条件不足时只输出「请补充条件」+ 具体缺项；注入未声明数值或 derive 帧缺「标注来源」时动图编译器直接拒绝。
`prompt.md` 是提示词唯一真源，构建时内嵌进单文件 HTML。

### Python 单文件版

```bash
python Mathematician_Pro_v0.2.0-beta.py -q "一个圆的半径是3厘米，它的周长是多少厘米？"
python Mathematician_Pro_v0.2.0-beta.py                 # input() 交互
python Mathematician_Pro_v0.2.0-beta.py --version       # 版本/manifest 摘要
python 专家系统_单文件版.py serve                       # 旧基座网页界面 :8765
```

依赖：`sympy`；其余均为 Python 标准库。

## 核心能力

| 能力 | 说明 |
|---|---|
| 答句 | 每题必有「答：……。」（含单位、冒号句号收尾）；`--answer-only` / 网页「只看答句」 |
| π 策略 | 默认保留 π（`6π`、`16π`）；写明「π取3.14」「精确到十分位」「得数保留整数」才取近似值，ROUND_HALF_UP |
| 书写规范 | 脱式等号对齐每行一步；分步列式求独立中间量；列方程写「解：设…为 x」；单位名称加括号 |
| 解比例 | 六上《比和比例》五步板书：设 → 比例式（∶）→ 乘积相等 → 化简 → `x=…÷…` → 代入检验 → 答 |
| 分小问 | 十余种序号识别、无序号多问句、省略主语追问；自动剥离无关情景；答句按序号汇总 |
| 数值内核 | WASM 精确有理数四则/乘方/比较；π 符号多项式在 JS 层 |
| 拍题 | Sketch 0.1 声明图形 + Motion 0.1 动图（辅助语言，关系类似 HTML/JavaScript） |
| 受控性 | 守卫 A/B（数字用尽 / 所求一致）、守卫 C（所求语义）、守卫 D（小学结果合理性）；错答必须为 0 |

规则库 **500 条**（基础 176 + 扩展 324）；另有 50 条 Relation Spec、8 条布尔剪枝、29 条故障注入用例。

## 验收

```
CI ALL PASS       M1/M2/M3 门 · 浏览器端 Pro CI · Python 版 CI · 扩展用例 · 项目包 Pro CI
CI 1000 PASS      1000 道独立编题：错答 0，答句格式 0 问题
SNAPSHOT TEST PASS 23 项
VERIFY OMNI PASS  8 个模型 / 71 份档案，自检 8/8
```

千道题按教材数量关系人工编制句式、固定种子参数、`fractions.Fraction` 独立精确核算；
出题过程不读取规则库。报告见 [docs/千题验收报告.json](docs/千题验收报告.json)，
试题见 [docs/千道独立试题.json](docs/千道独立试题.json)。

**硬指标**：错答必须为 0，宁可输出「暂未覆盖」。未覆盖题作为后续迁移批次输入。

## 目录结构

```
├── index.html                      发布版单文件网页（Pro v0.3.0 alpha + Snapshot 0.1）
├── prompt.md                       AI 拍题提示词唯一真源
├── RELEASE_v0.3.0-alpha_Snapshot.md
├── flash/index.html                旧 Flash 回退入口
├── 专家系统_单文件网页版.html       旧 Flash 原件
├── Mathematician_Pro_v0.2.0-beta.py  Pro 单文件 Python 版（文件名按规范保持稳定）
├── 专家系统_单文件版.py            Python 基座
├── Mathematician_命名规范.md       品牌/版本/通道命名规范
├── Sketch_语言规范_0.1.md          图形描述语言规范
├── WASM单文件网页版说明.md         网页版架构与验证
├── docs/                          研读笔记、差异表、千题验收、拍题测试
├── build/                         构建器 / CI / 守卫 / 规则库 / 协议单一真源
└── sujiao_math_expert/            完整源码与工具
    ├── app.py / math_expert.py     网页服务 / 专家系统源码
    ├── pro_py.py                  Pro Python 层
    └── test_cases.py              单元测试
```

## 已知边界

- 网页不内嵌大模型、不发外部请求；AI 输出需人工粘贴回来
- SVG 是数量关系示意，不做像素还原；无 canvas 环境 GIF 走纯 JS 栅格降级
- B 轨（Relation Spec / 8 剪枝）尚未接管输出，线上求解仍走 legacy 500 条路径
- `gold_cases` 160 条仍为槽位规格，人工独立核算在后续批次逐批补
