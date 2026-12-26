# Mathematician 命名与版本规范

> 适用对象：苏教版（2024 新课标新版教材）小学数学应用题解题专家系统及其单文件网页版、单文件 Python 版、项目包。

## 0. 当前版本

**Mathematician v0.0.1 preview**

等价于「Mathematician Flash v0.0.1 preview」——通道名在默认展示时可省略。

## 1. 品牌名

- 唯一正式英文名：**Mathematician**（单数、首字母大写、无空格无连字符）
- 禁止写法：Mathematicians、Mathician、Mathematic、MATHEMATICIAN、Mathematician-App
- 中文名只作说明用（「苏教版小学数学应用题解题专家系统」），不作正式产品名
- 不带学科后缀（不写 Mathematician Math / Mathematician Solver）

## 2. 版本号

采用 `vMAJOR.MINOR.PATCH`，`v` 小写，三段数字：

| 段 | 何时递增 | 本项目实例 |
|---|---|---|
| MAJOR | 教材口径或书写规范不兼容变更（换教材版本、排版体系重构） | 换用非苏教版规范 |
| MINOR | 新增规则题型、新增排版能力 | 解比例五步、分小问式答题、比例尺反推 |
| PATCH | 修 bug、正则收紧、答句/单位/舍入微调 | 本次「共享情景反推比例尺」bug |

**阶段后缀**（全小写，空格分隔，只跟在版本号之后）：
`preview` → `alpha` → `beta` → `rc.1` → 正式版（无后缀）

当前 `v0.0.1 preview` 含义：0.x 表示尚未到 1.0 稳定线；第 1 个 PATCH；preview 为公开可试用的最早阶段。

## 3. 发行通道（用户指定的三层）

| 通道 | 代号 | 定位 | 可见性 |
|---|---|---|---|
| 正常版 | **Flash** | 默认交付：单文件即开即用、全量规则、答句/π 策略/解比例/分小问 | 公开 |
| 高级版 | **Pro** | 规则编辑、批量检测、CLI 与溯源导出等进阶能力 | 公开 |
| 隐藏版 | **Next** | 下一版规则与引擎的试验通道 | 隐藏，入口不展示 |

三条硬约束：
1. 三通道共用同一 WASM 内核、同一规则库、同一书写规范；差异只在功能开关。
2. 不得暗示 Pro/Next「算得更准」；圆题默认保留 π、答句格式、四舍五入口径三版一致。
3. Next 只允许出现在 `--trace`、自检报告、内部构建产物中，不进入页头徽章与示例。

## 4. 完整书写顺序

```
Mathematician <Channel> v<MAJOR>.<MINOR>.<PATCH> <stage>
```

规则：
- 品牌 → 通道 → 版本号 → 阶段后缀，顺序不可调换
- 正式展示用空格分隔；**不用连字符、不用下划线**（文件名除外）
- 版本号全局唯一：内核、规则库、UI 共用；规则数量另记为 `rules r107`，不写进版本号
- v 必须小写，不用 `V`、`ver.`、`版本`
- 版本号不带日期戳、不带 commit hash、不带中文

示例：
```
Mathematician Flash v0.0.1 preview
Mathematician Pro v1.0.0
Mathematician Next v1.1.0 alpha
```

## 5. 产物与 UI 命名

- 单文件网页版：`Mathematician_Flash_v0.0.1-preview.html`
- 单文件 Python 版：`Mathematician_Flash_v0.0.1-preview.py`
- 项目包：`Mathematician_v0.0.1-preview.zip`
- 保留现有中文文件名作兼容别名，不强制重命名已有产物
- 页头徽章：`Mathematician · Flash · v0.0.1 preview`（分隔用 `·`）
- 自检报告首行：`Mathematician <Channel> v<...> | rules r<N> | <阶段>`

## 6. 其他版本名（候选池）

### 6.1 阶段名（与 preview 同类）
`alpha`、`beta`、`rc.1`/`rc.2`、`stable`、`lts`（长期维护，只接收 PATCH）、`hotfix`

### 6.2 补充通道名（Flash / Pro / Next 之外的可选发行形态）
| 代号 | 用途 |
|---|---|
| `Core` | 仅 WASM 数值内核 + 推理机，无 UI |
| `Lite` | 离线极简版，去掉检测与规则库浏览 |
| `Edu` | 教材同步版，按册次/单元裁切规则 |
| `Lab` | 规则实验台，可自定义单条规则并即时试跑 |
| `Canary` | 灰度先行构建 |
| `Edge` | 每日构建 |
| `CLI` / `Server` | 命令行版 / 服务版 |

通道名一律首字母大写、单个单词；同一份产物只能挂一个通道名。

### 6.3 内部代号（codename，与 Mathematician 呼应）
用于 MINOR/MAJOR 版本内部指代，**不进入 UI 主标题、不进文件名**：

`Axiom` · `Lemma` · `Theorem` · `Proof` · `Ratio` · `Pi` · `Locus` · `Vector` · `Infinity` · `Euclid` · `Euler` · `Gauss`

建议每个 MINOR 领一个，按上表顺序取用；代号只写在更新日志与内部报告里。

## 7. 演进示例

```
Mathematician Flash v0.0.1 preview   ← 当前
Mathematician Flash v0.1.0 alpha     （接入 Pro 能力开关）
Mathematician Flash v0.2.0 beta      （Next 试验规则回填）
Mathematician Flash v1.0.0 rc.1
Mathematician Flash v1.0.0           ← 正常版正式线
Mathematician Pro   v1.0.0           ← 高级版同版本发布
Mathematician Next  v1.1.0 alpha     ← 隐藏试验线
```

## 8. 升级留痕

每次发版必须同步更新：版本号、页头徽章、自检报告首行、规则数 `r<N>`、自检题数、更新日志中的 codename。规则数变化但版本号未动，视为发版缺陷。
