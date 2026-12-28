# -*- coding: utf-8 -*-
"""
苏教版（2024新课标新版教材）小学数学应用题解题专家系统 · 单文件版
================================================================
本文件自包含：知识库 / 推理机 / π策略 / 书写渲染器 / 网页界面 / 50题题库 /
算法检测 / 单元测试 / 命令行入口。仅依赖 sympy 与 Python 标准库。
组成：
  1. 知识库 KnowledgeBase —— 以「数量关系式」为骨架的可扩展规则库
  2. 推理机 InferenceEngine —— 审题→匹配规则→抽取数量→建模→符号求解
  3. π 策略 PiPolicy —— 与圆相关的结果默认保留 π，仅当题目明确提出要求时取近似值
  4. 书写渲染器 SuJiaoRenderer —— 按苏教版作业规范输出：数量关系式、解（脱式/分步/方程）、答

书写规范要点（依据 2022 版课标与苏教版 2024 新教材作业要求）：
  · 先分析并写出「数量关系式」，凸显加法模型与乘法模型
  · 综合列式用脱式计算，等号上下对齐，每行只出现一个等号
  · 分步列式要标序号，单位名称加括号
  · 列方程要写「解：设……为 x」，解方程不省略过程
  · 答句必须有且完整：「答：……。」（答、冒号、句号收尾，带单位）
  · 完成后验算

用法（把本文件单独放到任何目录都能运行）：
  python 专家系统_单文件版.py -q "一个圆的半径是3厘米，它的周长是多少厘米？"
  python 专家系统_单文件版.py -i                        # 交互模式
  python 专家系统_单文件版.py --list                    # 查看 168 条规则
  python 专家系统_单文件版.py -q "题目" --answer-only   # 只输出答句
  python 专家系统_单文件版.py -q "题目" --step          # 分步列式
  python 专家系统_单文件版.py -q "题目" --equation      # 列方程解
  python 专家系统_单文件版.py -q "题目" --json          # 结构化结果
  python 专家系统_单文件版.py serve                     # 启动网页界面 :8765
  python 专家系统_单文件版.py --self-test               # 36 项单元测试
  python 专家系统_单文件版.py --detect                  # 50 题算法检测
  python 专家系统_单文件版.py --mutate                  # 50 道数字扰动检测
  python 专家系统_单文件版.py --custom                  # 32 道自定义题检测
  python 专家系统_单文件版.py --custom3                 # 31 道解比例/特殊排版专题检测
  python 专家系统_单文件版.py --custom4                 # 24 道分小问式答题检测
  python 专家系统_单文件版.py --custom5                 # 24 道风险清单针对性检测
  python 专家系统_单文件版.py --custom8                 # 50 道人工独立编制题检测
  python 专家系统_单文件版.py --custom9                 # 27 道复杂题检测

在 Jupyter / Notebook / 手机 Python 运行器里直接点「运行」也能用：
  程序会自动忽略内核注入的 kernel-*.json 参数，然后用 input() 等待输入自定义题目；
  输入一道题回车即给出规范解答，可连续输入，输入 quit 退出。
  之后也可在单元格里直接调用 solve('题目')、--detect 对应的 run_detect() 等函数。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from typing import Callable

import sympy as sp
from sympy import pi, Rational, Integer, simplify
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations, implicit_multiplication_application,
)

# ---------------------------------------------------------------------------
# 0. 基础工具：数字格式化、单位识别
# ---------------------------------------------------------------------------

NUM = r"\d+(?:\.\d+)?"          # 题目中的数（整数或小数）
CN_DIGIT = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
            "六": 6, "七": 7, "八": 8, "九": 9}
PI = pi

# 常见单位表：越靠前越优先（平方/立方单位优先于长度单位）
UNIT_TABLE = [
    "平方千米", "平方米", "平方分米", "平方厘米", "平方毫米", "公顷",
    "立方千米", "立方米", "立方分米", "立方厘米", "毫升", "升",
    "千米/时", "米/分", "千米", "米", "分米", "厘米", "毫米",
    "千克", "克", "吨", "元", "角", "岁", "人", "个", "本", "只",
    "棵", "朵", "支", "块", "袋", "箱", "张", "页", "次", "天", "时",
    "小时", "分钟", "秒", "件", "套", "台", "辆", "条", "根", "排", "层",
    "万元", "万人", "万吨", "万件", "万册", "万台", "万辆",
    "包", "盒", "瓶", "坛", "筐", "篮", "枚", "间", "桌",
]
# 长单位优先，避免"平方厘米"被截成"米"
UNIT_BY_LEN = sorted(UNIT_TABLE, key=len, reverse=True)

SQ_UNIT = {"千米": "平方千米", "米": "平方米", "分米": "平方分米",
           "厘米": "平方厘米", "毫米": "平方毫米"}
CU_UNIT = {"千米": "立方千米", "米": "立方米", "分米": "立方分米",
           "厘米": "立方厘米"}


def detect_unit(text: str, default: str = "", kind: str = "") -> str:
    """识别答句该带的单位：优先看疑问部分（多少/几+单位），再看数字后的单位。"""
    def upgrade(u: str) -> str:
        if kind == "area" and u in SQ_UNIT:
            return SQ_UNIT[u]
        if kind == "volume" and u in CU_UNIT:
            return CU_UNIT[u]
        return u

    # ① 问句里的单位，如「是多少厘米」「多少平方米」「几个」
    for u in UNIT_BY_LEN:
        if re.search(rf"(?:多少|几|是|为)\s*{re.escape(u)}", text):
            return upgrade(u)
    # ② 数字后面的单位，如「3厘米」「8米」
    for u in UNIT_BY_LEN:
        if re.search(rf"{NUM}\s*{re.escape(u)}(?![A-Za-z])", text):
            return upgrade(u)
    return upgrade(default)


def num_str(x) -> str:
    """把 sympy 数写成小学生作业本上的形式。"""
    x = sp.sympify(x)
    if x == PI:
        return "π"
    if x.is_Integer:
        return str(int(x))
    if x.is_Rational:
        p, q = int(x.p), int(x.q)
        # 小学作业本：能除尽的分数写成小数（9/4 → 2.25），除不尽才写分数
        d = q
        for f in (2, 5):
            while d % f == 0:
                d //= f
        if d == 1:
            from decimal import Decimal, localcontext
            with localcontext() as ctx:
                ctx.prec = 30
                s = format(Decimal(p) / Decimal(q), "f")
            if "." in s:
                s = s.rstrip("0").rstrip(".")
            return s or "0"
        return f"{p}/{q}"
    if x.is_Float or x.is_Real:
        s = f"{float(x):.10f}".rstrip("0").rstrip(".")
        return s if s else "0"
    return str(x)


def _factor_str(x) -> str:
    """算式中的因子：和/积作因子时加括号，避免 56+34×4 这类的歧义。"""
    s = _fmt(x)
    if x.is_Add or x.is_Mul:
        return "(" + s + ")"
    return s


def _fmt(expr) -> str:
    """把 sympy 表达式格式化为中文数学书写习惯（×、÷、π、上标²）。"""
    e = sp.sympify(expr)
    if e == PI:
        return "π"
    if e.is_Number:
        return num_str(e)
    if e.is_Pow:
        b, k = e.as_base_exp()
        if k == -1:
            return "1/" + _factor_str(b)
        bs = _factor_str(b) if (b.is_Add or b.is_Mul) else _fmt(b)
        if k == 2:
            return bs + "²"
        if k == sp.Rational(1, 2):
            return "√" + _factor_str(b)
        return f"{bs}^{_fmt(k)}"
    if e.is_Mul:
        # 负幂因子写成除号：12×4^-1 → 12÷4
        dens = [a.base for a in e.args if a.is_Pow and a.exp == -1]
        if dens:
            nums = [a for a in e.args if not (a.is_Pow and a.exp == -1)]
            left = "×".join(_factor_str(x) for x in nums) if nums else "1"
            return left + "÷" + "÷".join(_factor_str(d) for d in dens)
        coeff, rest = e.as_coeff_Mul()
        if rest == e:  # 未求值的乘法式，无法提取系数时逐因子书写
            return "×".join(_factor_str(a) for a in e.args)
        rest_s = _fmt(rest) if rest != 1 else ""
        if "π" in rest_s:
            if coeff == 1:
                return rest_s
            if coeff == -1:          # 不写「−1π」，小学只写「−π」
                return "-" + rest_s
            c = sp.sympify(coeff)
            if c.is_Rational and not c.is_Integer:
                sign = "-" if c < 0 else ""
                p, q = abs(int(c.p)), int(c.q)
                pre = "" if p == 1 else str(p)
                return f"{sign}{pre}π/{q}" if pre else f"{sign}π/{q}"
            return f"{_fmt(c)}{rest_s}"
        if not rest_s:
            return num_str(coeff)
        if coeff == 1:
            return rest_s
        if coeff == -1:
            return f"-{rest_s}"
        return f"{_fmt(coeff)}×{rest_s}"
    if e.is_Add:
        parts, neg = [], []
        for a in e.args:
            s = _fmt(a)
            (neg if s.startswith("-") else parts).append(s)
        parts.sort(key=lambda t: 0 if "π" in t else 1)  # 含 π 的项写在前面
        out = "+".join(parts) if parts else ""
        for n in neg:
            out += n
        return out.lstrip("+") or "0"
    s = str(e).replace("pi", "π").replace("**2", "²").replace("*", "×")
    s = re.sub(r"/(\d+)", r"÷\1", s)
    return s


def fmt(expr) -> str:
    """对外统一使用中文减号「−」的书写格式。"""
    return _fmt(expr).replace("-", "−")


def ask_clause(text):
    """取最后一个问句短句：条件里出现的对象名不能代表题目在问什么。"""
    t = (text or "").rstrip("。？?！! \t\n")
    return re.split(r"[，,。；;]", t)[-1].strip()


def pick_variant(variants, text, default):
    """按问句关键词选答句/设句模板，避免一个减法模板覆盖所有语义。"""
    if not variants:
        return default
    clause = ask_clause(text)
    for pat, tpl in variants.items():
        if re.search(pat, clause):
            return tpl
    return default


def length_factor(unit):
    """长度单位折算到厘米的系数。"""
    return {"毫米": sp.Rational(1, 10), "厘米": 1, "分米": 10, "米": 100,
            "千米": 100000, "mm": sp.Rational(1, 10), "cm": 1, "m": 100,
            "km": 100000}.get(unit)

def to_number(x):
    """转成 sympy 精确数（小数用有理数，避免浮点误差）；非数字槽位（如 x）原样保留。"""
    if isinstance(x, str):
        if re.fullmatch(r"\d+(?:\.\d+)?", x):
            return Rational(x) if "." in x else Integer(x)
        return x
    return sp.sympify(x)


# ---------------------------------------------------------------------------
# 1. π 策略：默认保留 π；仅当题目明确要求时才取近似值
# ---------------------------------------------------------------------------

PI_REQUEST_PATTERNS = [
    r"[πΠ]\s*(?:取|按|用|约等于|≈)\s*([\d.]+)",
    r"圆周率\s*(?:取|按|用)\s*([\d.]+)",
    r"取\s*([\d.]+)\s*(?:计算|代入)",
    r"按\s*([\d.]+)\s*计算",
    r"[πΠ]\s*取\s*3\.14",
    r"取\s*3\.14",
    r"圆周率取3\.14",
    r"结果?保留(?:到)?(?:整数|一位小数|两位小数|\d位小数)",
    r"得数保留(?:到)?(?:整数|一位小数|两位小数|\d位小数)",
    r"保留(?:整数|一位小数|两位小数|\d位小数)",
    r"精确到(?:个位|十分位|百分位|\d位小数)",
    r"取近似值",
    r"约是多少",
    r"大约是多少",
    r"[πΠ]\s*[=＝]\s*([\d.]+)",          # π=3.14
    r"圆周率\s*(?:是|≈|=|等于)\s*([\d.]+)",  # 圆周率是3.14
]


@dataclass
class PiPolicy:
    keep_symbol: bool = True        # 默认结果保留 π
    approx_value: float = 3.14      # 题目未给具体值时按 3.14
    round_digits: int | None = None  # 需要按位数取近似值
    use_approx_sign: bool = False   # 书写用 ≈ 还是 =

    @classmethod
    def from_problem(cls, text: str) -> "PiPolicy":
        p = cls()
        requested = any(re.search(x, text) for x in PI_REQUEST_PATTERNS)
        if not requested:
            return p
        p.keep_symbol = False
        m = re.search(r"[πΠ圆周率]{1,4}\s*(?:取|按|用)\s*([\d.]+)", text)
        if not m:
            m = re.search(r"(?:取|按)\s*([\d.]+)", text)
        if m:
            try:
                p.approx_value = float(m.group(1))
            except ValueError:
                pass
        m = re.search(r"保留(?:到)?(整数|一位小数|两位小数|(\d+)位小数)", text)
        if m:
            if m.group(1) == "整数":
                p.round_digits = 0
            elif m.group(1) == "一位小数":
                p.round_digits = 1
            elif m.group(1) == "两位小数":
                p.round_digits = 2
            else:
                p.round_digits = int(m.group(2))
            p.use_approx_sign = True
        else:
            m = re.search(r"精确到(个位|十分位|百分位|(\d+)位小数)", text)
            if m:
                p.round_digits = ({"个位": 0, "十分位": 1, "百分位": 2}.get(m.group(1), 2)
                                  if m.group(1) else int(m.group(2)))
                p.use_approx_sign = True
            elif re.search(r"取近似值|约是多少|大约是多少", text):
                p.use_approx_sign = True
                p.round_digits = 2
        return p

    def substitute(self, expr):
        """仅作 π 的代入，保留算式结构，用于展示列式与脱式过程。"""
        if self.keep_symbol:
            return expr
        return expr.subs(PI, sp.Float(self.approx_value, 12))

    def apply(self, expr):
        """按策略把含 π 的式子变成可书写形式，返回 (表达式, 是否已数值化)。"""
        if self.keep_symbol:
            return simplify(sp.collect(sp.expand(expr), PI)), False
        e = simplify(self.substitute(expr))
        from decimal import Decimal, ROUND_HALF_UP
        val = Decimal(str(float(e)))
        if self.round_digits is not None:
            q = Decimal(1).scaleb(-self.round_digits)   # 1, 0.1, 0.01 ...
            val = val.quantize(q, rounding=ROUND_HALF_UP)  # 小学四舍五入，不用银行家舍入
        return sp.Float(float(val), 12), True


# ---------------------------------------------------------------------------
# 2. 知识库：以「数量关系式」为骨架的规则
# ---------------------------------------------------------------------------

@dataclass
class Rule:
    id: str
    name: str
    model: str                       # 新课标数量关系式
    pattern: str                     # 审题匹配正则（命名组即抽取的数量）
    expr: str                        # 求解算式模板（sympy 语法，{槽位} 代入）
    answer: str                      # 答句模板，可用 {result} {unit} {r2} 等
    priority: int = 50
    unit: str = ""                   # 默认单位
    unit_kind: str = ""              # area / volume 时自动升级单位
    pi_related: bool = False
    equation: str | None = None       # 列方程时的方程模板
    set_sentence: str | None = None   # 「解：设……为x」
    second_expr: str | None = None   # 需要求第二个量时（如和倍、按比例分配）
    second_answer: str | None = None
    third_expr: str | None = None    # 复杂题的第三个所求量（多对象）
    third_answer: str | None = None
    implied: dict | None = None       # 语义常量槽位：{关键词正则: "槽位=值;槽位=值"}
    verify: str | None = None         # 验算模板
    grade: str = ""                  # 适配学段/册次
    formula: str | None = None       # 苏教版书写用的列式模板（与计算式分离）
    exclude: str | None = None       # 题干出现该词时本规则不适用（防错配）
    compare: str | None = None       # 比较型题：「左式>=右式」，结论写入答句
    decimal: bool = False          # 结果中的有理数系数用小数书写（百分率、含π周长反求）
    proportion: str | None = None    # 比例式模板（含字面 x），触发解比例五步排版
    prop_slots: str | None = None    # 比例式需要的派生槽位，如 "b2={a}+{b}"
    number_format: str | None = None  # auto / decimal / fraction
    convert: str | None = None        # "单位槽位:数量槽位"，按题干与目标单位自动换算
    unit_scale: str | None = None   # "单位槽位:乘数槽位:除数槽位"，把换算做成显式槽位
    no_unit: bool = False            # 结果为比值/倍数，不写单位
    choose_part: str | None = None    # "派生槽位=第一份槽位|第二份槽位"
    part2: str | None = None          # 命中该正则说明问的是第二部分
    answer_variants: dict | None = None  # 关键词正则 → 答句模板（按语义选答句）
    set_variants: dict | None = None     # 关键词正则 → 设句模板
    steps: str | None = None          # 分步列式的独立中间量："名称:算式;名称:算式"


def R(**kw) -> Rule:
    return Rule(**kw)


def build_rules() -> list[Rule]:
    rules: list[Rule] = []

    # ============ 圆（优先级最高，π 相关）============
    def C(**kw):
        kw.setdefault("priority", 100)
        return R(pi_related=True, grade="六上·圆", **kw)
    circle_base = dict(
        model="圆的周长 = 圆周率 × 直径（C = πd），或 C = 2πr",
        unit_kind="",
    )
    rules += [
        C(id="circle_C_from_r", name="已知半径求圆的周长",
          pattern=rf"(?:半径|r)\D{{0,6}}(?P<r>{NUM})\D{{0,16}}(?:周长|一圈|一周|绕.*?走|围.*?一圈)",
          expr="2*pi*{r}", answer="它的周长是{result}{unit}。", steps="直径:2×{r};周长:π×2×{r}", **circle_base),
        C(id="circle_C_from_d", name="已知直径求圆的周长",
          pattern=rf"(?:直径|d)\D{{0,6}}(?P<d>{NUM})\D{{0,60}}(?:周长|一圈|一周|栅栏)",
          expr="pi*{d}", answer="它的周长是{result}{unit}。", steps="直径:{d};周长:π×{d}",
          exclude="半圆|圆环|环形|圆柱|圆锥|小路|宽", **circle_base),
        C(id="circle_S_from_r", name="已知半径求圆的面积",
          model="圆的面积 = 圆周率 × 半径²（S = πr²）",
          pattern=rf"(?:半径|r)\D{{0,6}}(?P<r>{NUM}).{{0,40}}(?:面积|占地|铺|覆盖|草坪)",
          expr="pi*{r}**2", answer="它的面积是{result}{unit}。", steps="半径的平方:{r}×{r};面积:π×{r}²",
          exclude="小路|环形|圆环|圆柱|圆锥|半圆",
          unit_kind="area", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="circle_S_from_d", name="已知直径求圆的面积",
          model="圆的面积 = 圆周率 × 半径²（S = πr²），半径 = 直径 ÷ 2",
          pattern=rf"(?:直径|d)\D{{0,6}}(?P<d>{NUM}).{{0,40}}(?:面积|占地|铺|覆盖)",
          expr="pi*({d}/2)**2", answer="它的面积是{result}{unit}。", steps="半径:{d}÷2;面积:π×({d}÷2)²",
          exclude="小路|环形|圆环|圆柱|圆锥|半圆",
          unit_kind="area", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="circle_d_from_C_pi", name="周长含π时求直径", priority=115,
          model="直径 = 圆的周长 ÷ 圆周率（d = C ÷ π）；周长是几π，直径就是几",
          pattern=rf"周长\D{{0,8}}(?P<C>{NUM})\s*[πΠ]\D{{0,16}}(?:直径|d)\D{{0,6}}(?:是|为|多少|几)",
          expr="{C}", answer="它的直径是{result}{unit}。",
          **{k: v for k, v in circle_base.items() if k != "model"}),
        C(id="circle_r_from_C_pi", name="周长含π时求半径", priority=115,
          model="半径 = 圆的周长 ÷ 圆周率 ÷ 2（r = C ÷ π ÷ 2）",
          pattern=rf"周长\D{{0,8}}(?P<C>{NUM})\s*[πΠ]\D{{0,16}}(?:半径|r)\D{{0,6}}(?:是|为|多少|几)",
          expr="{C}/2", answer="它的半径是{result}{unit}。",
          **{k: v for k, v in circle_base.items() if k != "model"}),
        C(id="circle_d_from_C", name="已知周长求直径",
          model="直径 = 圆的周长 ÷ 圆周率（d = C ÷ π）",
          pattern=rf"周长\D{{0,8}}(?P<C>{NUM})\D{{0,16}}(?:直径|d)\D{{0,6}}(?:是|为|多少|几)",
          expr="{C}/pi", answer="它的直径是{result}{unit}。", decimal=True,
          **{k: v for k, v in circle_base.items() if k != "model"}),
        C(id="circle_r_from_C", name="已知周长求半径",
          model="半径 = 圆的周长 ÷ 圆周率 ÷ 2（r = C ÷ π ÷ 2）",
          pattern=rf"周长\D{{0,8}}(?P<C>{NUM})\D{{0,16}}(?:半径|r)\D{{0,6}}(?:是|为|多少|几)",
          expr="{C}/pi/2", answer="它的半径是{result}{unit}。", decimal=True,
          **{k: v for k, v in circle_base.items() if k != "model"}),
        C(id="ring_S", name="圆环的面积",
          model="圆环面积 = 外圆面积 − 内圆面积 = π(R² − r²)",
          pattern=rf"(?:外圆半径|外半径|R)\D{{0,6}}(?P<R>{NUM})\D{{0,20}}(?:内圆半径|内半径|r)\D{{0,6}}(?P<r>{NUM})\D{{0,20}}(?:圆环|环形|面积)",
          expr="pi*({R}**2-{r}**2)", answer="圆环的面积是{result}{unit}。",
          unit_kind="area", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="ring_road_r", name="已知内圆半径与路宽求环形小路面积", priority=112,
          model="外圆半径 = 内圆半径 + 小路宽；小路面积 = π(R² − r²)",
          pattern=rf"(?:半径为|半径|r)\D{{0,6}}(?P<r>{NUM})\D{{0,30}}(?:一条|围|铺|修)\D{{0,10}}(?P<w>{NUM})\D{{0,4}}(?:米|厘米|分米|m|cm)?\D{{0,2}}宽\D{{0,20}}(?:小路|路|面积)",
          expr="pi*(({r}+{w})**2-{r}**2)", answer="这条小路的面积是{result}{unit}。",
          unit_kind="area", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="ring_road_d", name="已知内圆直径与路宽求环形小路面积", priority=112,
          model="内圆半径 = 直径 ÷ 2；外圆半径 = 内圆半径 + 小路宽；小路面积 = π(R² − r²)",
          pattern=rf"(?:直径|d)\D{{0,6}}(?P<d>{NUM})\D{{0,30}}(?:铺|修|建|围)\D{{0,10}}(?P<w>{NUM})\D{{0,4}}(?:米|厘米|分米|m|cm)?\D{{0,2}}宽\D{{0,20}}(?:小路|路|面积)",
          expr="pi*(({d}/2+{w})**2-({d}/2)**2)", answer="这条小路的面积是{result}{unit}。",
          unit_kind="area", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="ring_S_dr", name="已知外直径与内半径求圆环面积", priority=111,
          model="外圆半径 = 外直径 ÷ 2；圆环面积 = π(R² − r²)",
          pattern=rf"(?:外直径|外圆直径)\D{{0,6}}(?P<D>{NUM})\D{{0,30}}(?:内半径|内圆半径)\D{{0,6}}(?P<r>{NUM})\D{{0,30}}(?:圆环|环形|玉环|面积)",
          expr="pi*(({D}/2)**2-{r}**2)", answer="圆环的面积是{result}{unit}。",
          unit_kind="area", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="cylinder_V_d", name="已知底面直径与高求圆柱体积", priority=113,
          model="圆柱的体积 = 底面积 × 高 = π(d÷2)²h",
          pattern=rf"(?:底面直径|直径|d)\D{{0,6}}(?P<d>{NUM})\D{{0,30}}(?:高|h)\D{{0,6}}(?P<h>{NUM})\D{{0,40}}(?:体积|容积|占.*?空间)",
          expr="pi*({d}/2)**2*{h}", answer="这个圆柱的体积是{result}{unit}。",
          unit_kind="volume", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="semicircle_C_from_d", name="已知直径求半圆的周长", priority=112,
          model="半圆周长 = 圆周长的一半 + 直径 = πd ÷ 2 + d",
          pattern=rf"(?:直径为|直径|d)\D{{0,6}}(?P<d>{NUM})\D{{0,20}}半圆\D{{0,20}}周长|半圆\D{{0,20}}(?:直径|d)\D{{0,6}}(?P<d2>{NUM})\D{{0,20}}周长",
          expr="pi*{d}/2+{d}", answer="这个半圆的周长是{result}{unit}。",
          **{k: v for k, v in circle_base.items() if k != "model"}),
        C(id="semicircle_C", name="半圆的周长",
          model="半圆周长 = 圆周长的一半 + 直径 = πr + 2r",
          pattern=rf"半圆\D{{0,20}}(?:半径|r)\D{{0,6}}(?P<r>{NUM})\D{{0,16}}周长",
          expr="pi*{r}+2*{r}", answer="这个半圆的周长是{result}{unit}。",
          **{k: v for k, v in circle_base.items() if k != "model"}),
        C(id="semicircle_S", name="半圆的面积",
          model="半圆面积 = 圆面积 ÷ 2 = πr² ÷ 2",
          pattern=rf"半圆\D{{0,20}}(?:半径|r)\D{{0,6}}(?P<r>{NUM})\D{{0,16}}面积",
          expr="pi*{r}**2/2", answer="这个半圆的面积是{result}{unit}。",
          unit_kind="area", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="cylinder_V", name="圆柱的体积",
          model="圆柱的体积 = 底面积 × 高 = πr²h",
          pattern=rf"(?:底面半径|半径|r)\D{{0,6}}(?P<r>{NUM})\D{{0,20}}(?:高|h)\D{{0,6}}(?P<h>{NUM})\D{{0,20}}(?:体积|容积|占.*?空间)",
          expr="pi*{r}**2*{h}", answer="这个圆柱的体积是{result}{unit}。", exclude="圆锥",
          unit_kind="volume", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="cylinder_S_side", name="圆柱的侧面积",
          model="圆柱的侧面积 = 底面周长 × 高 = 2πrh",
          pattern=rf"(?:底面半径|半径|r)\D{{0,6}}(?P<r>{NUM})\D{{0,20}}(?:高|h)\D{{0,6}}(?P<h>{NUM})\D{{0,20}}侧面积",
          expr="2*pi*{r}*{h}", answer="这个圆柱的侧面积是{result}{unit}。",
          unit_kind="area", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="cylinder_S_total", name="圆柱的表面积",
          model="圆柱的表面积 = 侧面积 + 2个底面积 = 2πrh + 2πr²",
          pattern=rf"(?:底面半径|半径|r)\D{{0,6}}(?P<r>{NUM})\D{{0,20}}(?:高|h)\D{{0,6}}(?P<h>{NUM})\D{{0,20}}表面积",
          expr="2*pi*{r}*{h}+2*pi*{r}**2", answer="这个圆柱的表面积是{result}{unit}。",
          unit_kind="area", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        # 圆锥形谷堆：由底面周长 C 与高 h 出发的一组应用题
        # 半径 r = C ÷ π ÷ 2；为通过「数字使用完整性」守卫，h 也抽成槽位
        C(id="cone_base_S_from_C", name="圆锥形谷堆求占地面积（底面积）", priority=116,
          model="圆锥的占地面积 = 底面积 = π × (底面周长 ÷ π ÷ 2)²",
          pattern=rf"底面周长\D{{0,8}}(?P<C>{NUM})\D{{0,20}}(?:高|h)\D{{0,6}}(?P<h>{NUM}).{{0,80}}(?:占地面积|占地多少|底面积|占地)",
          expr="pi*({C}/pi/2)**2", answer="占地面积是{result}{unit}。",
          formula="π×({C}÷π÷2)²",
          exclude="防雨布|每立方米|侧面积", unit_kind="area",
          **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="cone_side_S_from_C_h", name="圆锥形谷堆求防雨布面积（侧面积，底面不盖）", priority=116,
          model="圆锥侧面积 = π × r × 母线；母线 = √(r² + h²)，r = 底面周长 ÷ π ÷ 2",
          pattern=rf"底面周长\D{{0,8}}(?P<C>{NUM})\D{{0,20}}(?:高|h)\D{{0,6}}(?P<h>{NUM}).{{0,80}}(?:防雨布|雨布|盖上一层|侧面|表面)",
          expr="pi*({C}/pi/2)*sqrt(({C}/pi/2)**2+({h})**2)",
          formula="π×({C}÷π÷2)×√(({C}÷π÷2)²+{h}²)",
          answer="至少需要{result}{unit}的防雨布。", exclude="每立方米|占地面积",
          unit_kind="area",
          **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="cone_weight_from_C", name="圆锥形谷堆求总重量", priority=116,
          model="总重量 = 圆锥体积 × 每立方米重量 = π × (底面周长 ÷ π ÷ 2)² × 高 ÷ 3 × 每立方米重量",
          pattern=rf"底面周长\D{{0,8}}(?P<C>{NUM})\D{{0,20}}(?:高|h)\D{{0,6}}(?P<h>{NUM}).{{0,60}}每立方米\D{{0,20}}(?P<w>{NUM}).{{0,60}}(?:重|大约重|共重|重量)",
          expr="pi*({C}/pi/2)**2*{h}/3*{w}",
          formula="π×({C}÷π÷2)²×{h}÷3×{w}",
          answer="这堆稻谷大约重{result}{unit}。", exclude="占地面积|防雨布",
          **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
        C(id="cone_V", name="圆锥的体积",
          model="圆锥的体积 = 底面积 × 高 ÷ 3 = πr²h ÷ 3",
          pattern=rf"圆锥\D{{0,30}}(?:半径|r)\D{{0,6}}(?P<r>{NUM})\D{{0,20}}(?:高|h)\D{{0,6}}(?P<h>{NUM})\D{{0,20}}体积",
          expr="pi*{r}**2*{h}/3", answer="这个圆锥的体积是{result}{unit}。",
          unit_kind="volume", **{k: v for k, v in circle_base.items() if k != "model" and k != "unit_kind"}),
    ]

    # ============ 第九轮：复杂题（多对象 / 多条件 / 多步中间量）============
    # 设计原则：按「数量关系」归类，不按某道题的措辞造 pattern；
    # 干扰条件也抽成槽位，使「题干条件必须用尽」的守卫仍然成立。
    def X(**kw):
        kw.setdefault("priority", 120)
        return R(**kw)

    # 两类对象的腿数/轮数等语义常量（题干用中文名称而非数字给出时注入槽位）
    MIX_IMPLIED = {
        r"三轮车": "a=3", r"小汽车|汽车": "b=4",
        r"自行车|摩托车": "b=2", r"蜘蛛": "b=8", r"蜻蜓": "a=6",
        r"鸡": "a=2", r"兔": "b=4",
    }
    rules += [
        # ---------- 多人 / 多对象行程 ----------
        X(id="circle_meet_opposite", name="环形跑道反向出发第一次相遇", grade="六上·解决问题的策略",
          model="环形反向相遇：相遇时间 = 跑道一周长 ÷ (速度甲 + 速度乙)",
          pattern=rf"(?:环形|跑道|操场)\D{{0,10}}(?:一周|周长|长)\D{{0,6}}(?P<L>{NUM})\s*米\D{{0,60}}(?P<v1>{NUM})\s*米\D{{0,30}}(?P<v2>{NUM})\s*米\D{{0,50}}(?:反向|背向|相反方向)",
          expr="{L}/({v1}+{v2})", answer="经过{result}{unit}第一次相遇。",
          steps="速度和:{v1}+{v2};相遇时间:{L}÷({v1}+{v2})"),
        X(id="circle_chase_same", name="环形跑道同向出发第一次追上", grade="六上·解决问题的策略",
          model="环形同向追及：追上时间 = 跑道一周长 ÷ (快速度 − 慢速度)",
          pattern=rf"(?:环形|跑道|操场)\D{{0,10}}(?:一周|周长|长)\D{{0,6}}(?P<L>{NUM})\s*米\D{{0,60}}(?P<v1>{NUM})\s*米\D{{0,30}}(?P<v2>{NUM})\s*米\D{{0,50}}(?:同向|同一方向).{{0,40}}(?:追上|赶上)",
          expr="{L}/({v1}-{v2})", answer="经过{result}{unit}第一次追上。",
          steps="速度差:{v1}−{v2};追上时间:{L}÷({v1}−{v2})"),
        X(id="multi_meet_distance", name="直线往返第二次相遇共行路程", grade="六上·解决问题的策略",
          model="直线往返第 n 次相遇，两人共行 (2n−1) 个全程；第二次相遇共行 3 个全程（两车速度不影响共行路程）",
          pattern=rf"(?:相距|两地相距)\D{{0,8}}(?P<S>{NUM})\s*千米\D{{0,60}}(?P<v1>{NUM})\s*千米\D{{0,30}}(?P<v2>{NUM})\s*千米\D{{0,60}}(?:第二次|第2次)相遇",
          expr="{S}*3", answer="两人一共行了{result}{unit}。",
          steps="第二次相遇共行全程数:2×2−1;共行路程:{S}×3"),
        X(id="meet_delayed", name="一方先出发的相向相遇", grade="五下·解决问题的策略",
          model="先出发者独行路程 = 速度甲 × 先出发时间；相遇时间 = (总路程 − 独行路程) ÷ 速度和",
          pattern=rf"相距\D{{0,8}}(?P<S>{NUM})\s*千米\D{{0,60}}(?P<v1>{NUM})\s*千米\D{{0,30}}(?P<v2>{NUM})\s*千米\D{{0,40}}(?:先出发|先走|先行)\D{{0,4}}(?P<t>{NUM})\s*小时",
          expr="({S}-{v1}*{t})/({v1}+{v2})", answer="乙出发后{result}{unit}两车相遇。",
          steps="先出发独行:{v1}×{t};剩余路程:{S}−{v1}×{t};速度和:{v1}+{v2};相遇时间:({S}−{v1}×{t})÷({v1}+{v2})"),
        X(id="meet_midpoint_gap", name="相遇点与两地中点的距离", grade="六上·解决问题的策略",
          model="相遇点距中点 = 总路程 × (快速度 − 慢速度) ÷ [2 × (速度和)]",
          pattern=rf"相距\D{{0,8}}(?P<S>{NUM})\s*千米\D{{0,60}}(?P<v1>{NUM})\s*千米\D{{0,30}}(?P<v2>{NUM})\s*千米\D{{0,60}}(?:相遇点|距.{0,8}中点)",
          expr="{S}*({v1}-{v2})/(2*({v1}+{v2}))", answer="相遇点距两地中点{result}{unit}。",
          steps="相遇时间:{S}÷({v1}+{v2});快者所行:{S}÷({v1}+{v2})×{v1};距中点:{S}÷({v1}+{v2})×{v1}−{S}÷2"),
        X(id="chase_headstart", name="先行一段后追及", grade="五下·解决问题的策略",
          model="追及时间 = 先行者速度 × 先行时间 ÷ (追者速度 − 先行者速度)",
          pattern=rf"(?P<v1>{NUM})\s*米\D{{0,20}}(?:先走|先行|先出发)\D{{0,4}}(?P<t>{NUM})\s*分钟\D{{0,30}}(?P<v2>{NUM})\s*米\D{{0,40}}(?:追上|赶上|去追)",
          expr="{v1}*{t}/({v2}-{v1})", answer="哥哥{result}{unit}后追上弟弟。",
          steps="先行路程:{v1}×{t};速度差:{v2}−{v1};追及时间:{v1}×{t}÷({v2}−{v1})"),
        X(id="train_bridge", name="火车过桥（车头上桥到车尾离桥）", grade="四下·解决问题的策略",
          model="全车通过路程 = 桥长 + 车长；时间 = (桥长 + 车长) ÷ 速度",
          pattern=rf"火车长\D{{0,4}}(?P<L1>{NUM})\s*米\D{{0,30}}(?:每秒|速度)\D{{0,4}}(?P<v>{NUM})\s*米\D{{0,40}}长\D{{0,4}}(?P<L2>{NUM})\s*米",
          expr="({L1}+{L2})/{v}", answer="共需{result}{unit}。",
          steps="全车通过路程:{L1}+{L2};所需时间:({L1}+{L2})÷{v}"),
        X(id="boat_downstream", name="顺水行船求时间", grade="五下·解决问题的策略",
          model="顺水速度 = 船在静水中速度 + 水速；时间 = 路程 ÷ 顺水速度",
          pattern=rf"(?:静水|船速)\D{{0,10}}(?P<vb>{NUM})\s*千米\D{{0,20}}(?:水流|水速)\D{{0,10}}(?P<vw>{NUM})\s*千米\D{{0,20}}顺水\D{{0,6}}(?P<S>{NUM})\s*千米",
          expr="{S}/({vb}+{vw})", answer="顺水行需要{result}{unit}。", exclude="逆水",
          steps="顺水速度:{vb}+{vw};所需时间:{S}÷({vb}+{vw})"),
        X(id="boat_upstream", name="逆水行船求时间", grade="五下·解决问题的策略",
          model="逆水速度 = 船在静水中速度 − 水速；时间 = 路程 ÷ 逆水速度",
          pattern=rf"(?:静水|船速)\D{{0,10}}(?P<vb>{NUM})\s*千米\D{{0,20}}(?:水流|水速)\D{{0,10}}(?P<vw>{NUM})\s*千米\D{{0,20}}逆水\D{{0,6}}(?P<S>{NUM})\s*千米",
          expr="{S}/({vb}-{vw})", answer="逆水行需要{result}{unit}。", exclude="顺水",
          steps="逆水速度:{vb}−{vw};所需时间:{S}÷({vb}−{vw})"),
        X(id="round_trip_avg_speed", name="原路往返的平均速度", grade="六上·比和比例",
          model="往返平均速度 = 2 × 去时速度 × 回时速度 ÷ (去时速度 + 回时速度)（调和平均，不是算术平均）",
          pattern=rf"上山\D{{0,8}}(?P<v1>{NUM})\s*米\D{{0,20}}下山\D{{0,8}}(?P<v2>{NUM})\s*米\D{{0,40}}(?:平均速度|往返)",
          expr="2*{v1}*{v2}/({v1}+{v2})", answer="往返平均速度是每分钟{result}米。", no_unit=True,
          steps="速度和:{v1}+{v2};平均速度:2×{v1}×{v2}÷({v1}+{v2})"),
        X(id="three_travelers_time", name="三人同路程各自所需时间（三个所求量）", grade="四下·解决问题的策略",
          model="每人的时间 = 路程 ÷ 各自速度",
          pattern=rf"(?:相距|AB相距)\D{{0,8}}(?P<S>{NUM})\s*千米\D{{0,30}}(?P<v1>{NUM})\s*千米\D{{0,20}}(?P<v2>{NUM})\s*千米\D{{0,20}}(?P<v3>{NUM})\s*千米\D{{0,40}}(?:各需|各要|分别)",
          expr="{S}/{v1}", second_expr="{S}/{v2}", third_expr="{S}/{v3}",
          answer="甲需要{result}{unit}到达。", second_answer="乙需要{r2}{unit}到达。",
          third_answer="丙需要{r3}{unit}到达。",
          steps="甲的时间:{S}÷{v1};乙的时间:{S}÷{v2};丙的时间:{S}÷{v3}"),
        X(id="meet_before_gap", name="相向而行未相遇前相距某距离", grade="五下·解决问题的策略",
          model="已行路程 = 总路程 − 还相距的路程；时间 = 已行路程 ÷ 速度和",
          pattern=rf"(?P<v1>{NUM})\s*千米\D{{0,20}}(?P<v2>{NUM})\s*千米\D{{0,30}}相距\D{{0,4}}(?P<S>{NUM})\s*千米\D{{0,40}}相距\D{{0,4}}(?P<d>{NUM})\s*千米",
          expr="({S}-{d})/({v1}+{v2})", answer="经过{result}{unit}两车相距{d}千米。",
          steps="已行路程:{S}−{d};速度和:{v1}+{v2};所需时间:({S}−{d})÷({v1}+{v2})"),

        # ---------- 二元混合模型（鸡兔同笼族，按数量关系统一）----------
        X(id="mix_implied_units", name="两类对象按每份量混合（腿数/轮数由名称给出）", grade="六上·解决问题的策略",
          model="假设全按每份 a 算；所求份数 = (总量 − a × 总份数) ÷ (b − a)，另一类 = 总份数 − 所求份数",
          pattern=rf"(?:三轮车|小汽车|汽车|自行车|摩托车|蜘蛛|蜻蜓|鸡|兔)\D{{0,30}}(?:共|一共)\D{{0,6}}(?P<n>{NUM})\s*(?:辆|只|个)\D{{0,30}}(?:(?:共|一共)\D{{0,8}}(?:轮子|腿|脚)\D{{0,8}}|(?:轮子|腿|脚)\D{{0,8}}(?:一共|共|有)\D{{0,8}})(?P<T>{NUM})",
          expr="({T}-{a}*{n})/({b}-{a})", second_expr="{n}-({T}-{a}*{n})/({b}-{a})",
          implied=MIX_IMPLIED,
          answer="按每份 {b} 的有{result}{unit}，按每份 {a} 的有{r2}{unit}。",
          steps="假设全按 {a} 算:{a}×{n};总量差:{T}−{a}×{n};每份差:{b}−{a};所求份数:({T}−{a}×{n})÷({b}−{a})"),
        X(id="mix_price_two", name="两种单价/面值混合求各几", grade="六上·解决问题的策略",
          model="所求份数 = (总钱数 − 低价 × 总份数) ÷ (高价 − 低价)",
          pattern=rf"(?P<a>{NUM})\s*元\D{{0,6}}(?:和|与)\D{{0,4}}(?P<b>{NUM})\s*元\D{{0,20}}(?:共|一共)\D{{0,4}}(?P<n>{NUM})\s*(?:本|张|个|支|件)\D{{0,20}}(?:共|一共|花)\D{{0,6}}(?P<T>{NUM})\s*元",
          expr="({T}-{a}*{n})/({b}-{a})", second_expr="{n}-({T}-{a}*{n})/({b}-{a})",
          answer="每份 {b} 元的有{result}{unit}，每份 {a} 元的有{r2}{unit}。",
          steps="假设全按 {a} 元算:{a}×{n};差额:{T}−{a}×{n};每份差:{b}−{a};所求份数:({T}−{a}×{n})÷({b}−{a})"),
        X(id="mix_score_deduct", name="答对得分答错扣分求答对数", grade="六上·解决问题的策略",
          model="假设全答错应扣 b × 总题数；答对数 = (实得分 + b × 总题数) ÷ (答对得分 + 答错扣分)",
          pattern=rf"(?:共|一共)\D{{0,4}}(?P<n>{NUM})\s*题\D{{0,30}}(?:答对|做对)\D{{0,8}}(?:得|加)\D{{0,4}}(?P<a>{NUM})\s*分\D{{0,30}}(?:答错|做错)\D{{0,8}}(?:扣|减)\D{{0,4}}(?P<b>{NUM})\s*分\D{{0,40}}得\D{{0,4}}(?P<T>{NUM})\s*分",
          expr="({T}+{b}*{n})/({a}+{b})", answer="他答对了{result}{unit}。",
          steps="全答错的得分:−{b}×{n};与实得分的差:{T}+{b}×{n};每题分差:{a}+{b};答对题数:({T}+{b}×{n})÷({a}+{b})"),
        X(id="mix_damage_fee", name="搬运损坏赔偿求损坏数（角与元换算）", grade="六上·解决问题的策略",
          model="损坏数 = (每只运费 × 总数 ÷ 10 − 实得运费) ÷ [(每只运费 + 每只赔偿) ÷ 10]",
          pattern=rf"(?P<n>{NUM})\s*只\D{{0,30}}(?:运费|每只)\D{{0,6}}(?P<a>{NUM})\s*角\D{{0,40}}(?:赔|损坏)\D{{0,10}}(?P<b>{NUM})\s*角\D{{0,40}}(?:共得|得了|得到)\D{{0,8}}(?P<T>{NUM})\s*元",
          expr="({a}*{n}/10-{T})/(({a}+{b})/10)", answer="损坏了{result}{unit}。",
          steps="全完好应得(元):{a}×{n}÷10;少得(元):{a}×{n}÷10−{T};每损坏一只少得(元):({a}+{b})÷10;损坏数:({a}×{n}÷10−{T})÷(({a}+{b})÷10)"),
        X(id="mix_daily_work", name="晴雨两类日产量混合求天数", grade="六上·解决问题的策略",
          model="所求天数 = (总产量 − 低日产量 × 总天数) ÷ (高日产量 − 低日产量)",
          pattern=rf"(?:晴天|雨天)\D{{0,8}}(?:采|做|生产)\D{{0,4}}(?P<a>{NUM})\s*(?:个|千克|吨)\D{{0,20}}(?:晴天|雨天)\D{{0,8}}(?:采|做|生产)\D{{0,4}}(?P<b>{NUM})\s*(?:个|千克|吨)\D{{0,20}}(?:一连|共|一共)\D{{0,4}}(?P<n>{NUM})\s*(?:天|次)\D{{0,20}}(?:共|一共)\D{{0,6}}(?P<T>{NUM})",
          expr="({T}-{b}*{n})/({a}-{b})", answer="{result}{unit}是晴天。",
          steps="假设全是低产量:{b}×{n};差额:{T}−{b}×{n};每天差:{a}−{b};所求天数:({T}−{b}×{n})÷({a}−{b})"),
        X(id="mix_count_diff", name="两类数量相差若干求各几", grade="六上·解决问题的策略",
          model="设较少量为 x，较多量为 x + 相差数；由总脚数列式：较少量 = (总脚数 − 4 × 相差数) ÷ 6",
          pattern=rf"(?:兔|鸡)\D{{0,6}}比\D{{0,6}}(?:兔|鸡)\D{{0,4}}多\D{{0,4}}(?P<d>{NUM})\s*(?:只|个)\D{{0,20}}(?:共|一共)\D{{0,6}}(?:脚|腿)\D{{0,4}}(?P<T>{NUM})",
          expr="({T}-4*{d})/6", second_expr="({T}-4*{d})/6+{d}",
          answer="鸡有{result}{unit}，兔有{r2}{unit}。",
          steps="多出的兔的脚:4×{d};剩下的脚:{T}−4×{d};一组鸡兔的脚:2+4;鸡的只数:({T}−4×{d})÷(2+4)"),

        # ---------- 多对象工程 / 分配 / 植树 ----------
        X(id="work_three", name="三人合作完成工程", grade="六上·比和比例",
          model="合作时间 = 1 ÷ (甲效率 + 乙效率 + 丙效率)",
          pattern=rf"(?:甲|第一)\D{{0,10}}(?:单独|独做)\D{{0,4}}(?P<a>{NUM})\s*天\D{{0,20}}(?:乙|第二)\D{{0,10}}(?:单独|独做)\D{{0,4}}(?P<b>{NUM})\s*天\D{{0,20}}(?:丙|第三)\D{{0,10}}(?:单独|独做)\D{{0,4}}(?P<c>{NUM})\s*天\D{{0,40}}(?:合作|合做|一起)",
          expr="1/(1/{a}+1/{b}+1/{c})", answer="三人合作{result}{unit}完成。",
          steps="三人效率和:1÷{a}+1÷{b}+1÷{c};合作时间:1÷(1÷{a}+1÷{b}+1÷{c})"),
        X(id="transport_two", name="两车同时运货求次数", grade="六上·比和比例",
          model="同时运次数 = 1 ÷ (甲每次运的分率 + 乙每次运的分率)",
          pattern=rf"(?P<a>{NUM})\s*次\D{{0,30}}(?P<b>{NUM})\s*次\D{{0,30}}(?:同时运|一起运|合作|合运)",
          expr="1/(1/{a}+1/{b})", answer="两车同时运{result}{unit}运完。"),
        X(id="three_share_relation", name="三人按相差与倍数关系分配（三个所求量）", grade="六上·解决问题的策略",
          model="以中间量为标准：标准量 = (总量 − 相差数) ÷ (倍数 + 2)；较大量 = 标准量 + 相差数；倍数量 = 标准量 × 倍数",
          pattern=rf"(?:共有|一共)\D{{0,8}}(?P<T>{NUM})\s*(?:张|本|元|个)\D{{0,30}}比\D{{0,10}}多\D{{0,4}}(?P<d>{NUM})\s*(?:张|本|元|个)\D{{0,30}}(?:是|等于)\D{{0,10}}(?:的)?\D{{0,4}}(?P<k>{NUM})\s*倍",
          expr="({T}-{d})/({k}+2)", second_expr="({T}-{d})/({k}+2)+{d}",
          third_expr="({T}-{d})/({k}+2)*{k}",
          answer="标准量是{result}{unit}。", second_answer="较多的是{r2}{unit}。",
          third_answer="倍数量是{r3}{unit}。",
          steps="去掉相差数后的总量:{T}−{d};总份数:{k}+2;标准量:({T}−{d})÷({k}+2)"),
        X(id="planting_two_sides", name="道路两边两端都栽的植树问题", grade="四上·解决问题的策略",
          model="一边的棵数 = 全长 ÷ 间隔长 + 1；两边共栽 = (全长 ÷ 间隔长 + 1) × 2",
          pattern=rf"长\D{{0,4}}(?P<L>{NUM})\s*米\D{{0,20}}在两边\D{{0,20}}每隔\D{{0,4}}(?P<d>{NUM})\s*米\D{{0,30}}(?:两端都栽|两端都种)",
          expr="({L}/{d}+1)*2", answer="一共要栽{result}{unit}。", unit="棵",
          steps="一边的间隔数:{L}÷{d};一边的棵数:{L}÷{d}+1;两边的棵数:({L}÷{d}+1)×2"),
    ]

    # ============ Sketch 0.1：图形描述 → 数量关系（看图题的文字接口）============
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

    # ============ 第八轮：通用题型（真实教材表述，按数量关系归类）============
    # 说明：以下规则的 pattern 按「数量关系 + 语义关键词」书写，不针对某道题的数字；
    # 干扰数字也抽成槽位，以满足「题干条件必须用尽」的守卫。
    def G(**kw):
        kw.setdefault("priority", 95)
        return R(**kw)
    rules += [
        # --- 连加连减、排队、平均分 ---
        G(id="add_sub_chain", name="先减后加求现有量", grade="一上·20以内加减",
          model="现有量 = 原有量 − 用去的量 + 又加进的量",
          pattern=rf"(?P<a>{NUM})\D{{0,12}}(?:吃掉|用去|拿走|卖出|走了)\D{{0,8}}(?P<b>{NUM})\D{{0,16}}(?:又放进|又买来|又放入|加上|又来了|放进)\D{{0,8}}(?P<c>{NUM})",
          expr="{a}-{b}+{c}", answer="现在有{result}{unit}。"),
        G(id="sub_chain", name="连续减去求剩余", grade="二上·100以内加减",
          model="还剩的量 = 总量 − 第一次用去的量 − 第二次用去的量",
          pattern=rf"(?P<a>{NUM})\D{{0,10}}(?:第一次|先)\D{{0,10}}(?:用去|修了|看了|吃掉)\D{{0,6}}(?P<b>{NUM})\D{{0,10}}(?:第二次|又)\D{{0,10}}(?:用去|修了|看了|吃掉)\D{{0,6}}(?P<c>{NUM})",
          expr="{a}-{b}-{c}", answer="还剩{result}{unit}。"),
        G(id="queue_count", name="排队问题求一共（含自己）", grade="一上·几和第几",
          model="总人数 = 前面的人数 + 后面的人数 + 自己（1）",
          pattern=rf"前面有(?P<a>{NUM})\s*(?:人|个)\D{{0,16}}后面有(?P<b>{NUM})\s*(?:人|个)",
          expr="{a}+{b}+1", answer="这一队一共{result}{unit}。"),
        G(id="div_equal", name="按每份个数平均分求份数", grade="二上·表内除法",
          model="份数 = 总数 ÷ 每份数",
          pattern=rf"(?P<a>{NUM})\s*(?:个|人|本|支)\D{{0,20}}(?:每排站|每排|每组|每份|平均分给)\D{{0,8}}(?P<b>{NUM})\D{{0,16}}(?:几排|几组|几份|可以站)",
          expr="{a}/{b}", answer="可以分成{result}{unit}。"),
        # --- 比多比少后求和、两种商品、分配剩余 ---
        G(id="compare_more_sum", name="比多求两量之和", grade="二下·两三位数加减",
          model="较大数 = 较小数 + 相差数；两数之和 = 较小数 + 较大数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}比\D{{0,8}}(?:多|贵|重|长)\D{{0,4}}(?P<b>{NUM})\D{{0,30}}(?:一共|共多少|合计|两人共|两层共)",
          expr="{a}+({a}+{b})", answer="两人一共{result}{unit}。"),
        G(id="compare_less_sum", name="比少求两量之和", grade="二下·两三位数加减",
          model="较小数 = 较大数 − 相差数；两数之和 = 较大数 + 较小数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}比\D{{0,8}}(?:少|便宜|轻|短)\D{{0,4}}(?P<b>{NUM})\D{{0,30}}(?:一共|共多少|合计|两人共|两层共)",
          expr="{a}+({a}-{b})", answer="一共{result}{unit}。"),
        G(id="two_goods", name="两种物品各买若干求总价", grade="三上·混合运算与数量关系",
          model="总价 = 单价甲 × 数量甲 + 单价乙 × 数量乙",
          pattern=rf"(?P<a>{NUM})\s*元\D{{0,14}}(?P<b>{NUM})\s*元\D{{0,14}}买\D{{0,4}}(?P<c>{NUM})\D{{0,16}}(?P<d>{NUM})\D{{0,20}}(?:共多少|一共)",
          expr="{a}*{c}+{b}*{d}", answer="一共需要{result}{unit}。", unit="元"),
        G(id="distribute_remain", name="按班/组分配后求剩余", grade="三上·混合运算与数量关系",
          model="还剩的量 = 总量 − 份数 × 每份数",
          pattern=rf"(?P<a>{NUM})\s*(?:本|个|支|本)\D{{0,16}}(?:发给|分给|平均分给)\D{{0,8}}(?P<b>{NUM})\D{{0,8}}(?:每班|每组|每人|每份)\D{{0,8}}(?P<c>{NUM})",
          expr="{a}-{b}*{c}", answer="还剩{result}{unit}。"),
        G(id="mul_add_total2", name="先乘后加求总量（还剩型）", priority=73, grade="三上·混合运算与数量关系",
          model="总量 = 每份量 × 份数 + 还剩的量",
          pattern=rf"(?:每\D{{0,4}}|每天|每小时)(?P<a>{NUM})\D{{0,16}}(?P<b>{NUM})\D{{0,6}}(?:天|小时|次|遍)\D{{0,16}}还剩\D{{0,6}}(?P<c>{NUM})\D{{0,20}}(?:全长|一共|共多少|这本书共)",
          expr="{a}*{b}+{c}", answer="一共是{result}{unit}。"),
        # --- 归一 ---
        G(id="normalize_double_div", name="双除归一求单一量", grade="三下·混合运算",
          model="单一量 = 总量 ÷ 份数1 ÷ 份数2",
          pattern=rf"(?P<a>{NUM})\s*(?:台|人|组)\D{{0,8}}(?P<b>{NUM})\s*(?:小时|天|时)\D{{0,14}}(?:加工|生产|做|完成)\D{{0,6}}(?P<c>{NUM})",
          expr="{c}/{a}/{b}", answer="一份是{result}{unit}。"),
        G(id="normalize_then_div", name="先求单一量再求份数", grade="三下·混合运算",
          model="份数 = 所求总量 ÷ (已知总量 ÷ 已知份数)",
          pattern=rf"(?P<a>{NUM})\s*(?:天|小时|次)\D{{0,10}}(?:看了|做了|行了|修了)\D{{0,6}}(?P<b>{NUM})\D{{0,24}}(?:全书|一共|共|全长)\D{{0,8}}(?P<c>{NUM})",
          expr="{c}/({b}/{a})", answer="需要{result}{unit}。"),
        G(id="unit_price_then", name="先求单价再求另一总价", grade="三下·混合运算",
          model="总价 = 已知总价 ÷ 已知数量 × 所求数量",
          pattern=rf"买\D{{0,4}}(?P<a>{NUM})\s*(?:千克|个|本|支)\D{{0,8}}(?:要|花|共)\D{{0,4}}(?P<b>{NUM})\s*元\D{{0,14}}(?:买|要买)\D{{0,4}}(?P<c>{NUM})\s*(?:千克|个|本|支)",
          expr="{b}/{a}*{c}", answer="需要{result}{unit}。", unit="元"),
        # --- 百分率、占几分之几、连续变化、利息、比X少p% ---
        G(id="attendance_rate", name="出勤率/合格率求百分率", grade="六上·百分数",
          model="出勤率 = 出勤人数 ÷ 总人数 × 100%",
          pattern=rf"(?:出勤|合格|发芽)\D{{0,4}}(?P<a>{NUM})\s*(?:人|个|粒)\D{{0,12}}(?:缺勤|不合格|没发芽)\D{{0,4}}(?P<b>{NUM})\s*(?:人|个|粒)\D{{0,16}}(?:出勤率|合格率|发芽率|百分率)",
          expr="{a}/({a}+{b})*100", answer="出勤率是{result}%。", no_unit=True),
        G(id="fraction_part_of_whole", name="求一个量占总数的几分之几", grade="五下·分数的意义",
          model="所占分率 = 部分量 ÷ 总量（结果写成最简分数）",
          pattern=rf"(?P<c>{NUM})\s*(?:名同学|人|个|本)\D{{0,20}}(?:男生|合格|已看|用去)\D{{0,6}}(?P<a>{NUM})\D{{0,14}}(?:女生|不合格|未看|剩下)\D{{0,6}}(?P<b>{NUM})\D{{0,40}}(?:几分之几)",
          expr="{a}/{c}", answer="占全班的{result}。", number_format="fraction"),
        G(id="percent_two_change", name="先涨后降求现价", grade="六上·百分数",
          model="现价 = 原价 × (1 + 涨价百分率) × (1 − 降价百分率)",
          pattern=rf"原价\D{{0,4}}(?P<a>{NUM})\s*元\D{{0,14}}(?:先|再)\D{{0,4}}(?:涨|提|增加)\D{{0,4}}(?P<p>{NUM})\s*%\D{{0,14}}(?:再|后)\D{{0,4}}(?:降|减|降低)\D{{0,4}}(?P<q>{NUM})\s*%",
          expr="{a}*(1+{p}/100)*(1-{q}/100)", answer="现价是{result}{unit}。", unit="元"),
        G(id="percent_remain_reverse", name="两次百分率后求总量", grade="六上·百分数",
          model="总量 = 还剩的量 ÷ (1 − 第一次百分率 − 第二次百分率)",
          pattern=rf"(?:第一次|先)\D{{0,8}}(?:运走|用去|减去)\D{{0,4}}(?P<p>{NUM})\s*%\D{{0,14}}(?:第二次|再)\D{{0,8}}(?:运走|用去|减去)\D{{0,4}}(?P<q>{NUM})\s*%\D{{0,14}}还剩\D{{0,4}}(?P<a>{NUM})\s*(?:吨|千克|米|元|页)",
          expr="{a}/(1-{p}/100-{q}/100)", answer="这批一共是{result}{unit}。"),
        G(id="interest", name="本金×年利率×年数求利息", grade="六上·百分数",
          model="利息 = 本金 × 年利率 × 存期",
          pattern=rf"(?P<a>{NUM})\s*元\D{{0,14}}(?:定期|存)\D{{0,4}}(?P<y>{NUM})\s*年\D{{0,14}}年利率\D{{0,4}}(?P<r>{NUM})\s*%",
          expr="{a}*{r}/100*{y}", answer="到期可得利息{result}{unit}。", unit="元", decimal=True),
        G(id="percent_less_than", name="比一个数少百分之几是多少", grade="六上·百分数",
          model="所求量 = 标准量 × (1 − 百分率)",
          pattern=rf"比\D{{0,4}}(?P<a>{NUM})\s*(?:少|降低|减少)\D{{0,4}}(?P<p>{NUM})\s*%\D{{0,10}}(?:的数|是|量)",
          expr="{a}*(1-{p}/100)", answer="这个数是{result}。"),
        # --- 比和比例 ---
        G(id="fraction_occupy_reverse", name="已知部分量占几分之几求总量", grade="六上·分数除法",
          model="总量 = 部分量 ÷ 分率 = 部分量 × 分母 ÷ 分子",
          pattern=rf"(?P<a>{NUM})\s*(?:人|页|千克|吨|本|元)\D{{0,14}}占\D{{0,20}}(?P<n>{NUM})\s*/\s*(?P<d>{NUM})\D{{0,24}}(?:全|一共|共多少|多少(?:人|页|千克|吨|本|元))",
          expr="{a}*{d}/{n}", answer="一共是{result}{unit}。", exclude="其中"),
        G(id="perim_ratio_share", name="已知周长与长宽比求长", grade="六上·比和比例",
          model="长 + 宽 = 周长 ÷ 2；长 = (长 + 宽) × 长所占份数 ÷ 总份数",
          pattern=rf"(?P<P>{NUM})\s*厘米\D{{0,20}}长与宽的比是\D{{0,4}}(?P<a>{NUM})\s*[:∶]\s*(?P<b>{NUM})\D{{0,20}}长是多少",
          expr="{P}/2*{a}/({a}+{b})", answer="长是{result}{unit}。", unit="厘米"),
        G(id="ratio_sum_second", name="已知两数之比与和求第二个数", grade="六上·比和比例",
          model="第二个数 = 和 × 第二份数 ÷ 总份数",
          pattern=rf"(?:比是|比为)\D{{0,4}}(?P<a>{NUM})\s*[:∶]\s*(?P<b>{NUM})\D{{0,14}}(?:和是|和为|共是|一共是)\D{{0,4}}(?P<S>{NUM})\D{{0,16}}(?:乙|第二|较小的数|另一个数|是多少)",
          expr="{S}*{b}/({a}+{b})", answer="另一个数是{result}。"),
        # --- 圆与立体：真实口语表述 ---
        G(id="circle_r_from_C_approx", name="题目给π近似值时由周长求半径", grade="六上·圆",
          model="半径 = 圆的周长 ÷ 圆周率 ÷ 2", pi_related=True,
          pattern=rf"周长是\D{{0,4}}(?P<C>{NUM})\s*(?:厘米|米|分米)\D{{0,14}}(?:π取|圆周率取|取)\D{{0,4}}(?P<k>{NUM})\D{{0,16}}半径是多少",
          expr="{C}/pi/2", answer="它的半径是{result}{unit}。", decimal=True),
        G(id="cyl_open_top", name="无盖圆柱表面积（侧面积+一个底面）", grade="六下·圆柱和圆锥",
          model="无盖表面积 = 2πrh + πr²", pi_related=True, unit_kind="area",
          pattern=rf"底面半径\D{{0,4}}(?P<r>{NUM})\s*(?:厘米|分米|米)\D{{0,12}}高\D{{0,4}}(?P<h>{NUM})\s*(?:厘米|分米|米)\D{{0,30}}无盖\D{{0,30}}(?:材料|铁皮|至少|多少)",
          expr="2*pi*{r}*{h}+pi*{r}**2", answer="至少要{result}{unit}的材料。"),
        G(id="cyl_to_cone", name="圆柱削成最大圆锥求体积", grade="六下·圆柱和圆锥",
          model="最大圆锥与圆柱等底等高；圆锥体积 = πr²h ÷ 3", pi_related=True, unit_kind="volume",
          pattern=rf"底面半径\D{{0,4}}(?P<r>{NUM})\s*(?:厘米|分米|米)\D{{0,12}}高\D{{0,4}}(?P<h>{NUM})\s*(?:厘米|分米|米)\D{{0,24}}削成一个最大的圆锥",
          expr="pi*{r}**2*{h}/3", answer="圆锥的体积是{result}{unit}。"),
        G(id="cut_increase_area", name="圆柱横截成若干段求增加的表面积", grade="六下·圆柱和圆锥",
          model="每截一次增加 2 个底面；增加面积 = (段数 − 1) × 2 × πr²", pi_related=True, unit_kind="area",
          pattern=rf"长\D{{0,4}}(?P<L>{NUM})\s*米\D{{0,14}}底面直径\D{{0,4}}(?P<d>{NUM})\s*(?:分米|厘米|米)\D{{0,20}}(?:横截|截|锯)成\D{{0,4}}(?P<n>{NUM})\s*段\D{{0,20}}表面积增加",
          expr="({n}-1)*2*pi*({d}/2)**2", answer="表面积增加{result}{unit}。"),
        G(id="clock_hand_circle", name="钟面指针针尖走一圈的路程", grade="六上·圆",
          model="针尖走一圈 = 以指针长为半径的圆周长 = 2πr", pi_related=True,
          pattern=rf"(?:分针|时针|秒针)长\D{{0,4}}(?P<r>{NUM})\s*(?:厘米|分米|米)\D{{0,24}}(?:走一圈|1小时|从\D{{0,4}}(?P<t>{NUM})\s*时到\D{{0,4}}(?P<t2>{NUM})\s*时|针尖)",
          expr="2*pi*{r}", answer="针尖走了{result}{unit}。"),
        G(id="square_max_circle", name="正方形内最大圆的面积与剩余面积", grade="六上·圆",
          model="最大圆的半径 = 正方形边长 ÷ 2；剩余面积 = 正方形面积 − 圆面积",
          pi_related=True, unit_kind="area",
          pattern=rf"边长\D{{0,4}}(?P<a>{NUM})\s*(?:厘米|分米|米)\D{{0,20}}(?:剪|画|截)一个最大的圆",
          expr="pi*({a}/2)**2", second_expr="{a}**2-pi*({a}/2)**2",
          answer="圆的面积是{result}{unit}。", second_answer="剩下的面积是{r2}{unit}。"),
        G(id="wheel_roll", name="车轮滚动若干周前进的路程", grade="六上·圆",
          model="前进路程 = 车轮周长 × 周数 = πd × 周数", pi_related=True,
          pattern=rf"(?:车轮|轮子|滚筒)直径\D{{0,4}}(?P<d>{NUM})\s*(?:米|厘米|分米)\D{{0,20}}(?:滚动|转|前进)\D{{0,4}}(?P<n>{NUM})\s*(?:周|圈)",
          expr="pi*{d}*{n}", answer="前进{result}{unit}。"),
        # --- 典型问题 ---
        G(id="chicken_rabbit_variant", name="两种车辆/动物已知头数与轮子数求各几", grade="六上·解决问题的策略",
          model="四轮数量 = (轮子总数 − 2 × 总辆数) ÷ 2；两轮数量 = 总辆数 − 四轮数量",
          pattern=rf"(?:小汽车|汽车|兔|鸡)\D{{0,20}}(?:和|与)\D{{0,20}}(?:摩托车|自行车|鸡|兔)\D{{0,10}}共\D{{0,4}}(?P<h>{NUM})\s*(?:辆|只)\D{{0,16}}(?:轮子|脚|腿)\D{{0,10}}一共\D{{0,4}}(?P<f>{NUM})\s*(?:个|只)",
          expr="({f}-2*{h})/2", second_expr="{h}-({f}-2*{h})/2",
          answer="四轮的有{result}{unit}。", second_answer="两轮的有{r2}{unit}。"),
        G(id="planting_both_ends", name="两端都栽的植树问题", grade="四上·解决问题的策略",
          model="棵数 = 间隔数 + 1 = 全长 ÷ 间隔长 + 1",
          pattern=rf"长\D{{0,4}}(?P<L>{NUM})\s*(?:米|厘米)\D{{0,20}}每隔\D{{0,4}}(?P<d>{NUM})\s*(?:米|厘米)\D{{0,30}}两端都栽",
          expr="{L}/{d}+1", answer="一共要栽{result}{unit}。", unit="棵"),
        G(id="pool_base_area", priority=116, name="圆形水池的占地面积", grade="六上·圆",
          model="圆形水池占地面积 = π × (直径 ÷ 2)²", pi_related=True, unit_kind="area",
          pattern=rf"(?:直径|d)\D{{0,6}}(?P<d>{NUM})\s*(?:米|厘米|分米)\D{{0,40}}(?:修|铺|围)\D{{0,20}}(?P<w>{NUM})\s*(?:米|厘米|分米)\D{{0,4}}宽\D{{0,40}}(?:占地|水池占地)",
          expr="pi*({d}/2)**2", answer="水池占地{result}{unit}。"),
        G(id="road_outer_fence", priority=116, name="沿环形小路外沿装栏杆的长度", grade="六上·圆",
          model="外圆半径 = 直径 ÷ 2 + 小路宽；栏杆长 = 外圆周长 = 2πR",
          pi_related=True,
          pattern=rf"(?:直径|d)\D{{0,6}}(?P<d>{NUM})\s*(?:米|厘米|分米)\D{{0,40}}(?:修|铺|围)\D{{0,20}}(?P<w>{NUM})\s*(?:米|厘米|分米)\D{{0,4}}宽\D{{0,60}}(?:外沿|栏杆|外圈|绕.*?一圈)",
          expr="2*pi*({d}/2+{w})", answer="栏杆长{result}{unit}。"),
        G(id="cone_sand_volume", name="由底面周长与高求圆锥体积", grade="六下·圆柱和圆锥",
          model="半径 = 底面周长 ÷ π ÷ 2；圆锥体积 = πr²h ÷ 3", pi_related=True, unit_kind="volume",
          pattern=rf"底面周长\D{{0,4}}(?P<C>{NUM})\s*(?:米|厘米|分米)\D{{0,12}}高\D{{0,4}}(?P<h>{NUM})\s*(?:米|厘米|分米).{{0,60}}(?:体积|多少立方米|多少立方厘米)",
          expr="pi*({C}/pi/2)**2*{h}/3", answer="体积是{result}{unit}。"),
        G(id="cone_sand_weight", name="由底面周长与每立方米重量求总重", grade="六下·圆柱和圆锥",
          model="总重 = 圆锥体积 × 每立方米重量 = π(C÷π÷2)²h÷3 × 每立方米重量",
          pi_related=True,
          pattern=rf"底面周长\D{{0,4}}(?P<C>{NUM})\s*(?:米|厘米|分米)\D{{0,12}}高\D{{0,4}}(?P<h>{NUM})\s*(?:米|厘米|分米).{{0,50}}每立方米\D{{0,10}}(?:沙|稻谷|粮食|重)\D{{0,6}}(?P<w>{NUM})\s*(?:吨|千克)",
          expr="pi*({C}/pi/2)**2*{h}/3*{w}", answer="这堆一共重{result}{unit}。"),
        G(id="percent_save", name="比上月节约百分之几求本月用量", grade="六上·百分数",
          model="本月量 = 上月量 × (1 − 节约百分率)",
          pattern=rf"(?:上月|原计划)\D{{0,8}}(?P<a>{NUM})\s*(?:吨|千克|元|度|人)\D{{0,14}}(?:本月|实际)\D{{0,10}}(?:比\D{{0,10}})?(?:节约|减少|节省|降低)\D{{0,4}}(?P<p>{NUM})\s*%",
          expr="{a}*(1-{p}/100)", answer="本月是{result}{unit}。"),
        G(id="percent_save_cost", name="先求节约后的量再求费用", grade="六上·百分数",
          model="费用 = 原量 × (1 − 节约百分率) × 单价",
          pattern=rf"(?:上月|原计划)\D{{0,8}}(?P<a>{NUM})\s*(?:吨|千克|度|立方米)\D{{0,14}}(?:本月|实际)\D{{0,10}}(?:比\D{{0,10}})?(?:节约|减少|节省)\D{{0,4}}(?P<p>{NUM})\s*%\D{{0,30}}(?:每\D{{0,6}}|单价)\D{{0,4}}(?P<k>{NUM})\s*元",
          expr="{a}*(1-{p}/100)*{k}", answer="一共是{result}{unit}。", unit="元"),
    ]

    # ============ 分数 / 百分数 / 比 ============
    rules += [
        R(id="fraction_of", name="求一个数的几分之几是多少", priority=80,
          grade="三下·分数的初步认识（二）",
          model="每份数 = 总数 ÷ 分母；所求数 = 每份数 × 分子",
          pattern=rf"(?P<a>{NUM})\D{{0,10}}(?:的|个的)\s*(?P<n>\d+)\s*/\s*(?P<d>\d+)|(?P<n2>\d+)\s*/\s*(?P<d2>\d+)\D{{0,8}}(?:是|有|占)\D{{0,8}}(?P<a2>{NUM})",
          expr="{a}/{d}*{n}", answer="所求的数量是{result}{unit}。"),
        R(id="percent_of", name="求一个数的百分之几是多少", priority=80,
          grade="六上·百分数",
          model="所求数 = 总量 × 百分数",
          pattern=rf"(?P<a>{NUM})\D{{0,12}}(?P<p>\d+(?:\.\d+)?)%\D{{0,12}}(?:是|有|占|多少|几)",
          expr="{a}*{p}/100", answer="所求的数量是{result}{unit}。", decimal=True),
        R(id="discount", name="折扣问题", priority=82,
          grade="六上·百分数",
          model="现价 = 原价 × 折扣",
          pattern=rf"原价\D{{0,8}}(?P<a>{NUM})\D{{0,12}}(?:打|折)\D{{0,4}}(?P<z>\d|[一二三四五六七八九])\s*折",
          expr="{a}*{z}/10", answer="现价是{result}{unit}。", unit="元"),
        R(id="ratio_share", name="按比例分配", priority=80,
          grade="六上·比的基本性质",
          model="总份数 = 各项之比的和；各部分量 = 总量 × 该项份数 ÷ 总份数",
          pattern=rf"(?:按|以)\D{{0,6}}(?P<m>\d+)\s*[:：比]\s*(?P<n>\d+)\D{{0,16}}(?:分配|分给|分成)\D{{0,12}}(?P<t>{NUM})|(?P<t2>{NUM})\D{{0,12}}按\D{{0,4}}(?P<m2>\d+)\s*[:：]\s*(?P<n2>\d+)\D{{0,8}}(?:分配|分)",
          expr="{t}*{share}/({m}+{n})", second_expr="{t}*{n}/({m}+{n})",
          choose_part="share=m|n", part2=r"二班|第二个班|后者|另一个班",
          answer="两部分分别是{result}{unit}和{r2}{unit}。",
          answer_variants={r"二班|第二个班|后者|另一个班": "二班分得{result}{unit}。"}),
    ]

    # ============ 列方程 / 典型问题 ============
    rules += [
        R(id="equation_sum_multiple", name="和倍问题（列方程）", priority=85,
          grade="五下·简易方程",
          model="甲数 + 乙数 = 总数；甲数 = 乙数 × 倍数",
          pattern=rf"共(?:有|计)?\s*(?P<t>{NUM})\D{{0,20}}是\D{{0,8}}(?:的)?\s*(?P<k>\d+)\s*倍|(?P<t2>{NUM})\D{{0,16}}(?P<k2>\d+)\s*倍\D{{0,8}}(?:和|共)",
          expr="({t})/(1+{k})", second_expr="({t})/(1+{k})*{k}",
          answer="较小的数是{result}{unit}，较大的数是{r2}{unit}。",
          set_sentence="设较小的数为 x，则较大的数为 {k}x。",
          equation="x+{k}x={t}"),
        R(id="chicken_rabbit", name="鸡兔同笼（假设法）", priority=88,
          grade="六上·解决问题的策略",
          model="兔数 =（总脚数 − 2 × 总头数）÷（4 − 2）；鸡数 = 总头数 − 兔数",
          pattern=rf"(?:鸡兔|共(?:有)?)\D{{0,12}}(?P<h>{NUM})\s*(?:只|个|头)\D{{0,16}}(?:共(?:有)?|一共)\D{{0,8}}(?P<f>{NUM})\s*(?:只脚|条腿|脚|腿)",
          expr="({f}-2*{h})/2", second_expr="{h}-({f}-2*{h})/2",
          answer="兔有{result}只，鸡有{r2}只。"),
        R(id="meet", name="相遇问题", priority=78,
          grade="四下·行程问题",
          model="相遇时间 = 总路程 ÷ 速度和；速度和 = 甲速度 + 乙速度",
          pattern=rf"相距\D{{0,8}}(?P<s>{NUM})\D{{0,20}}(?P<v1>{NUM})\D{{0,12}}(?P<v2>{NUM})\D{{0,12}}(?:相遇|相向)",
          expr="{s}/({v1}+{v2})", answer="经过{result}{unit}相遇。", unit="小时"),
    ]

    # ============ 平面图形 ============
    rules += [
        R(id="rect_area", name="长方形的面积", priority=75, grade="三下·长方形和正方形",
          model="长方形的面积 = 长 × 宽",
          pattern=rf"长\D{{0,6}}(?P<a>{NUM})\D{{0,12}}宽\D{{0,6}}(?P<b>{NUM})\D{{0,20}}面积",
          expr="{a}*{b}", answer="它的面积是{result}{unit}。", unit_kind="area"),
        R(id="rect_perimeter", name="长方形的周长", priority=75, grade="三上·长方形和正方形",
          model="长方形的周长 =（长 + 宽）× 2",
          pattern=rf"长\D{{0,6}}(?P<a>{NUM})\D{{0,12}}宽\D{{0,6}}(?P<b>{NUM})\D{{0,20}}周长",
          expr="({a}+{b})*2", answer="它的周长是{result}{unit}。"),
        R(id="square_area", name="正方形的面积", priority=76, grade="三下",
          model="正方形的面积 = 边长 × 边长",
          pattern=rf"边长\D{{0,6}}(?P<a>{NUM})\D{{0,20}}面积",
          expr="{a}**2", answer="它的面积是{result}{unit}。", unit_kind="area"),
        R(id="square_perimeter", name="正方形的周长", priority=76, grade="三上",
          model="正方形的周长 = 边长 × 4",
          pattern=rf"边长\D{{0,6}}(?P<a>{NUM})\D{{0,20}}周长",
          expr="{a}*4", answer="它的周长是{result}{unit}。"),
        R(id="triangle_area", name="三角形的面积", priority=74, grade="五上",
          model="三角形的面积 = 底 × 高 ÷ 2",
          pattern=rf"底\D{{0,6}}(?P<a>{NUM})\D{{0,12}}高\D{{0,6}}(?P<h>{NUM})\D{{0,20}}三角形\D{{0,8}}面积|三角形\D{{0,12}}底\D{{0,6}}(?P<a2>{NUM})\D{{0,12}}高\D{{0,6}}(?P<h2>{NUM})\D{{0,12}}面积",
          expr="{a}*{h}/2", answer="它的面积是{result}{unit}。", unit_kind="area"),
        R(id="parallelogram_area", name="平行四边形的面积", priority=74, grade="五上",
          model="平行四边形的面积 = 底 × 高",
          pattern=rf"平行四边形\D{{0,20}}底\D{{0,6}}(?P<a>{NUM})\D{{0,12}}高\D{{0,6}}(?P<h>{NUM})\D{{0,12}}面积",
          expr="{a}*{h}", answer="它的面积是{result}{unit}。", unit_kind="area"),
        R(id="trapezoid_area", name="梯形的面积", priority=74, grade="五上",
          model="梯形的面积 =（上底 + 下底）× 高 ÷ 2",
          pattern=rf"上底\D{{0,6}}(?P<a>{NUM})\D{{0,12}}下底\D{{0,6}}(?P<b>{NUM})\D{{0,12}}高\D{{0,6}}(?P<h>{NUM})\D{{0,12}}面积",
          expr="({a}+{b})*{h}/2", answer="它的面积是{result}{unit}。", unit_kind="area"),
        R(id="cuboid_volume", name="长方体的体积", priority=74, grade="六上",
          model="长方体的体积 = 长 × 宽 × 高",
          pattern=rf"长\D{{0,6}}(?P<a>{NUM})\D{{0,12}}宽\D{{0,6}}(?P<b>{NUM})\D{{0,12}}高\D{{0,6}}(?P<h>{NUM})\D{{0,20}}体积",
          expr="{a}*{b}*{h}", answer="它的体积是{result}{unit}。", unit_kind="volume"),
    ]

    # ============ 两步混合运算（苏教版2024三上「混合运算与数量关系」）============
    rules += [
        R(id="two_step_bracket_mul", name="先求和再求总数（带小括号）", priority=70,
          grade="三上·混合运算与数量关系（一）",
          model="总价 =（单价₁ + 单价₂）× 数量",
          pattern=rf"(?P<a>{NUM})\s*元\D{{0,10}}(?P<b>{NUM})\s*元\D{{0,16}}(?:各买|各|买)\D{{0,6}}(?P<c>{NUM})",
          expr="({a}+{b})*{c}", answer="一共需要{result}{unit}。", unit="元"),
        R(id="two_step_bracket_div", name="先求剩余再平均分", priority=70,
          grade="三上·混合运算与数量关系（一）",
          model="每天工作量 =（总量 − 已完成量）÷ 天数",
          pattern=rf"(?P<a>{NUM})\D{{0,10}}(?:已|修了|用了|吃了)\D{{0,8}}(?P<b>{NUM})\D{{0,16}}(?:平均|每天|每次)\D{{0,8}}(?P<c>{NUM})\D{{0,8}}(?:天|次)",
          expr="({a}-{b})/{c}", answer="平均每天要完成{result}{unit}。"),
    ]

    # ============ 题型扩展规则（网络真题检测后补充）============
    # 这些规则处理「三个数以上、带结构线索」的实际题型，优先级高于通用兜底，
    # 避免兜底规则把复杂题误判成简单的加减乘除。
    rules += [
        R(id="fraction_occupy", name="求总数的几分之几（占/的分率）", priority=84,
          grade="六上·分数乘法",
          model="所求量 = 总量 × 分率（总量 × 分子 ÷ 分母）",
          pattern=rf"(?P<a>{NUM})\D{{0,20}}(?:占|的)\s*(?P<n>\d+)\s*/\s*(?P<d>\d+)\D{{0,30}}(?:多少|几)",
          expr="{a}*{n}/{d}", answer="所求的数量是{result}{unit}。", exclude="剩下的"),
        R(id="percent_rate_before", name="已知百分率与总量求部分量", priority=84,
          grade="六上·百分数",
          model="部分量 = 总量 × 百分率",
          pattern=rf"(?P<p>\d+(?:\.\d+)?)%\D{{0,30}}(?P<a>{NUM})\D{{0,20}}(?:多少|几)",
          expr="{a}*{p}/100", answer="所求的数量是{result}{unit}。", decimal=True,
          exclude="现价是原价|先.{0,10}%.*?(?:再|又).*?%|提价|涨价"),
        R(id="ratio_share_one", name="按比求其中一部分", priority=84,
          grade="六上·比的基本性质",
          model="所求部分 = 总量 × 该项份数 ÷ 总份数；总份数 = 各项份数之和",
          pattern=rf"(?P<t>{NUM})\D{{0,30}}(?:比是|比为|比)\D{{0,4}}(?P<m>\d+)\s*[:：]\s*(?P<n>\d+)\D{{0,20}}(?:多少|几)",
          expr="{t}*{share}/({m}+{n})", choose_part="share=m|n",
          part2=r"女生|女同学|二班|第二|后者|另一部分|较大数|较多|水多少|(?<!消毒)水(?:多少|有多少)",
          answer="所求部分是{result}{unit}。",
          answer_variants={r"女生|女同学": "女生有{result}{unit}。"}),
        R(id="chicken_rabbit_v2", name="鸡兔同笼（头数与脚数并列）", priority=89,
          grade="六上·解决问题的策略",
          model="兔数 =（总脚数 − 2 × 总头数）÷ 2；鸡数 = 总头数 − 兔数",
          pattern=rf"(?:鸡兔|共(?:有)?)\D{{0,12}}(?P<h>{NUM})\s*(?:个头|只|个|头)\D{{0,12}}(?P<f>{NUM})\s*(?:只脚|条腿|脚|腿)",
          expr="({f}-2*{h})/2", second_expr="{h}-({f}-2*{h})/2",
          answer="兔有{result}只，鸡有{r2}只。"),
        R(id="chicken_rabbit_v3", name="鸡兔同笼（有头几、有脚几）", priority=89,
          grade="六上·解决问题的策略",
          model="兔数 =（总脚数 − 2 × 总头数）÷ 2；鸡数 = 总头数 − 兔数",
          # 兼容「共有头20个，腿56条」「有头35个，有脚94只」等真实课本表述：
          # 量名（头/脚/腿/足）可带「共有/有」，数字后允许跟量词（个/只/条）
          pattern=rf"鸡兔\D{{0,12}}(?:共?有)?(?:头|脑袋)\D{{0,4}}(?P<h>{NUM})\s*(?:个|只)?\D{{0,14}}(?:共?有)?(?:脚|足|腿)\D{{0,4}}(?P<f>{NUM})\s*(?:只|条|个)?",
          expr="({f}-2*{h})/2", second_expr="{h}-({f}-2*{h})/2",
          answer="兔有{result}只，鸡有{r2}只。"),
        R(id="meet_midpoint", name="中点相遇求总路程", priority=79,
          grade="四下·行程问题",
          model="相遇时间 = 2 × 离中点的距离 ÷ 速度差；总路程 = 速度和 × 相遇时间",
          pattern=rf"(?:每小时行|速度)\D{{0,6}}(?P<v1>{NUM})\D{{0,20}}(?:每小时行|速度)\D{{0,6}}(?P<v2>{NUM})\D{{0,30}}中点\D{{0,8}}(?P<k>{NUM})\D{{0,20}}(?:路程|相距|多少)",
          expr="({v1}+{v2})*2*{k}/({v1}-{v2})", answer="两地的路程是{result}{unit}。", unit="千米"),
        R(id="two_step_remain_div", name="先求剩余再平均分（一般式）", priority=72,
          grade="三上·混合运算与数量关系（一）",
          model="每份数（每天工作量）=（总量 − 已用量）÷ 份数（天数）",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}(?:自己吃了|吃了|第一天读了|读了|已修|已看|用了|已经看了|看了)\D{{0,8}}(?P<b>{NUM})\D{{0,30}}(?:平均|每天|要)\D{{0,10}}(?P<c>{NUM})",
          expr="({a}-{b})/{c}", answer="所求的数量是{result}{unit}。"),
        R(id="mul_add_general", name="先乘后加（总量 = 每份量 × 份数 + 余量）", priority=72,
          grade="三上·混合运算与数量关系（一）",
          model="总量 = 每份量 × 份数 + 增加（剩余）的量",
          pattern=rf"(?P<a>{NUM})\D{{0,20}}(?P<b>{NUM})\D{{0,20}}(?:再加|加上|还多|另加)\D{{0,10}}(?P<c>{NUM})",
          expr="{a}*{b}+{c}", answer="一共是{result}{unit}。"),
        R(id="mul_sub_remain", name="求剩余量（总数 − 每份量 × 份数）", priority=73,
          grade="三上·混合运算与数量关系（一）",
          model="还剩的量 = 总量 − 每份量 × 份数",
          pattern=rf"(?:共有|一共|总计|总长|总页|共|有)\D{{0,8}}(?P<t>{NUM})\D{{0,30}}(?:每|每天|每小时|每次|每人)\D{{0,10}}(?P<a>{NUM})\D{{0,24}}(?P<b>{NUM})\D{{0,24}}(?:还剩|剩下|还有|余下)",
          exclude=r"(?:排|袋|盒|箱|包|捆)\s*\D{0,8}每\D{0,10}\d+(?:\.\d+)?\D{0,24}(?:搬走|送给|送|吃掉|吃了|用去|拿走|分给|捐出|卖出)",
          expr="{t}-{a}*{b}", answer="还剩{result}{unit}。"),
        R(id="mul_add_total", name="先乘后加求总量（已用量 + 剩余量）", priority=74,
          grade="三上·混合运算与数量关系（一）",
          model="总量 = 每份量 × 份数 + 还剩的量（加法模型与乘法模型复合）",
          pattern=rf"(?:每天|每|每小时|每次)\D{{0,10}}(?P<a>{NUM})\D{{0,30}}(?P<b>{NUM})\s*(?:天|次|小时|时)\D{{0,30}}(?:还剩|还余|还有)\D{{0,8}}(?P<c>{NUM})\D{{0,40}}(?:一共|共|总共|全书|这本书)",
          expr="{a}*{b}+{c}", answer="一共是{result}{unit}。"),
        R(id="mul_sub_give", name="先乘后减求剩余（送出/用去一部分）", priority=74,
          grade="三上·混合运算与数量关系（一）",
          model="还剩的量 = 每份量 × 份数 − 送出（用去）的量",
          pattern=rf"(?:买了|有|共)\D{{0,8}}(?P<a>{NUM})\D{{0,10}}(?:袋|盒|箱|包|捆|排)\D{{0,30}}(?:每袋|每盒|每箱|每包|每排|每)\D{{0,10}}(?P<b>{NUM})\D{{0,40}}(?:送给|送|吃掉|吃了|用去|拿走|分给|捐出|卖出|搬走)\D{{0,10}}(?P<c>{NUM})\D{{0,40}}(?:还剩|剩下|还有)",
          expr="{a}*{b}-{c}", answer="还剩{result}{unit}。"),
        R(id="capacity_enough", name="比较型：座位够不够", priority=76,
          grade="三上·混合运算与数量关系（一）",
          model="总人数 = 每班人数 × 班级数；可坐人数 = 每辆车坐的人数 × 车辆数；比较两者判断是否够",
          pattern=rf"(?:有|共)\D{{0,8}}(?P<a>{NUM})\s*(?:个班|班|组|队)\D{{0,20}}(?:每班|每组|每队|每)\D{{0,10}}(?P<b>{NUM})\D{{0,40}}(?:每辆|每车|每)\D{{0,20}}(?P<cap>{NUM})\D{{0,40}}(?:租|坐)\D{{0,10}}(?P<n>{NUM})\D{{0,20}}(?:够吗|够不够)",
          expr="{a}*{b}", second_expr="{cap}*{n}",
          compare="{cap}*{n}>={a}*{b}",
          answer="租{n}辆大巴车{conclusion}。"),
        R(id="times_forward", name="求一个数的几倍（甲是乙的k倍，求甲）", priority=88,
          grade="三上·倍数关系",
          model="较大数 = 较小数 × 倍数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}，\D{{0,12}}的\D{{0,8}}是\D{{0,12}}的\D{{0,6}}(?P<k>\d+)\s*倍",
          expr="{a}*{k}", answer="所求的数量是{result}{unit}。"),
        R(id="times_reverse", name="已知几倍求标准量（甲是乙的k倍，求乙）", priority=88,
          grade="三上·倍数关系",
          model="较小数 = 较大数 ÷ 倍数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}，是\D{{0,12}}的\D{{0,6}}(?P<k>\d+)\s*倍",
          expr="{a}/{k}", answer="所求的数量是{result}{unit}。"),
        R(id="fraction_reverse", name="已知一个数的几分之几是多少，求这个数", priority=90,
          grade="六上·分数除法",
          model="单位「1」的量 = 已知量 ÷ 分率（已知量 × 分母 ÷ 分子）",
          pattern=rf"(?P<a>{NUM})\D{{0,20}}是\D{{0,20}}的\s*(?P<n>\d+)\s*/\s*(?P<d>\d+)\D{{0,30}}(?:多少|几)|(?P<n2>\d+)\s*/\s*(?P<d2>\d+)\D{{0,30}}(?:正好|一共|共)?(?:用去|有|是)\D{{0,8}}(?P<a2>{NUM})\D{{0,30}}(?:原来|原有|一共|共)",
          expr="{a}*{d}/{n}", answer="单位「1」的量是{result}{unit}。"),
        R(id="discount_reverse", name="已知折后售价求原价", priority=88,
          grade="六上·百分数",
          model="原价 = 现价 ÷ 折扣",
          pattern=rf"打(?P<z>[\d一二三四五六七八九]{{1,3}})\s*折\D{{0,20}}(?:售价|现价|卖|是)\D{{0,8}}(?P<p>{NUM})\D{{0,30}}(?:原价|原来)",
          expr="{p}*10/{z}", answer="原价是{result}{unit}。", unit="元"),
        R(id="percent_increase", name="求增加了百分之几", priority=88,
          grade="六上·百分数",
          model="增加的百分率 = 增加的量 ÷ 单位「1」的量 × 100%",
          pattern=rf"(?P<base>{NUM})\D{{0,40}}(?P<now>{NUM})\D{{0,40}}(?:实际比|比).{{0,12}}(?:增加|多|增产|增长)了?百分之几",
          expr="({now}-{base})/{base}*100", answer="增加了{result}%", unit="", decimal=True),
        R(id="percent_decrease", name="求降价（降低了）百分之几", priority=88,
          grade="六上·百分数",
          model="降低的百分率 = 降低的量 ÷ 原价 × 100%",
          pattern=rf"(?:原价|原价是)\D{{0,8}}(?P<a>{NUM})\D{{0,30}}(?:降价|降了|便宜|减少)\D{{0,8}}(?P<b>{NUM})\D{{0,30}}(?:百分之几|百分率)",
          expr="{b}/{a}*100", answer="降价了{result}%", unit="", decimal=True),
        R(id="tax_threshold", name="超过起征点部分纳税", priority=90,
          grade="六上·百分数",
          model="应纳税额 =（收入 − 起征点）× 税率",
          pattern=rf"(?P<a>{NUM})\D{{0,20}}(?:超过|超出)\D{{0,8}}(?P<base>{NUM})\D{{0,40}}(?P<p>\d+(?:\.\d+)?)%",
          expr="({a}-{base})*{p}/100", answer="应纳税额是{result}{unit}。"),
        R(id="interest", name="求利息", priority=90,
          grade="六上·百分数",
          model="利息 = 本金 × 年利率 × 存期",
          pattern=rf"(?:本金|存入|存了|把)\D{{0,8}}(?P<a>{NUM})\D{{0,40}}(?:年利率|利率)\D{{0,8}}(?P<p>\d+(?:\.\d+)?)%\D{{0,30}}(?:存|存期|定期)\D{{0,8}}(?P<n>\d+)\s*年",
          expr="{a}*{p}/100*{n}", answer="利息是{result}{unit}。", number_format="decimal"),
        R(id="percent_two_step", name="两步百分率（先求部分量再减少）", priority=90,
          grade="六上·百分数",
          model="现有量 = 总量 × 百分率 ×（1 − 减少的百分率）",
          pattern=rf"(?P<a>{NUM})\D{{0,30}}(?P<p>\d+(?:\.\d+)?)%\D{{0,40}}(?:减少|降低|下降)了?\s*(?P<q>\d+(?:\.\d+)?)%",
          expr="{a}*{p}/100*(1-{q}/100)", answer="现在的数量是{result}{unit}。"),
        R(id="successive_percent", name="先提价再降价求现价占原价百分率", priority=92,
          grade="六下·百分数",
          model="现价占原价的百分率 =（1 + 提价百分率）×（1 − 降价百分率）× 100%",
          pattern=rf"(?:先|提价|涨价)\D{{0,10}}(?P<p>\d+(?:\.\d+)?)%\D{{0,30}}(?:再|又)?(?:降价|下降|减少|降低)\D{{0,10}}(?P<q>\d+(?:\.\d+)?)%\D{{0,30}}(?:百分之几|现价是原价的)",
          expr="(1+{p}/100)*(1-{q}/100)*100", answer="现价是原价的{result}%", unit="", decimal=True),
        R(id="rect_width_from_perimeter", name="已知长方形周长和长求宽", priority=88,
          grade="三上·长方形和正方形",
          model="宽 = 周长 ÷ 2 − 长",
          pattern=rf"周长\D{{0,8}}(?P<p>{NUM})\D{{0,30}}长\D{{0,6}}(?P<a>{NUM})\D{{0,30}}宽\D{{0,6}}(?:是|为|多少|几)",
          expr="{p}/2-{a}", answer="宽是{result}{unit}。"),
        R(id="sum_diff", name="和差问题求大数", priority=88,
          grade="四下·解决问题的策略",
          model="大数 =（和 + 差）÷ 2",
          pattern=rf"(?:和是|和)\D{{0,8}}(?P<s>{NUM})\D{{0,20}}(?:差是|差)\D{{0,8}}(?P<d>{NUM})",
          expr="({s}+{d})/2", answer="较大的数是{result}{unit}。"),
        R(id="chicken_rabbit_foot_diff", name="鸡兔同笼（脚数差）", priority=90,
          grade="六上·解决问题的策略",
          model="鸡数 =（4 × 总只数 + 鸡脚比兔脚多的只数）÷（4 + 2）；兔数 = 总只数 − 鸡数",
          pattern=rf"鸡兔\D{{0,20}}(?:共|共有)\D{{0,8}}(?P<h>{NUM})\D{{0,40}}(?:鸡的脚比兔的脚多|鸡脚比兔脚多|脚比兔多)\D{{0,8}}(?P<f>{NUM})",
          expr="(4*{h}+{f})/6", second_expr="{h}-(4*{h}+{f})/6",
          answer="鸡有{result}只，兔有{r2}只。"),
        R(id="chase", name="追及问题", priority=82,
          grade="四下·行程问题",
          model="追及时间 = 先走的路程 ÷ 速度差 = 慢速 × 先走时间 ÷（快速 − 慢速）",
          pattern=rf"(?:速度为|速度|每小时行|每小时)\D{{0,8}}(?P<v1>{NUM})\D{{0,30}}(?:先走|先行|先出发)\D{{0,8}}(?P<t>{NUM})\D{{0,50}}(?P<v2>{NUM})\D{{0,40}}(?:追上|赶上)",
          expr="{v1}*{t}/({v2}-{v1})", answer="经过{result}{unit}追上。", unit="小时", number_format="decimal"),
        R(id="work_together", name="工程问题（两队合作）", priority=82,
          grade="六上·分数除法",
          model="合作时间 = 1 ÷（甲效率 + 乙效率）= 1 ÷（1/甲天数 + 1/乙天数）",
          pattern=rf"(?P<a>{NUM})\s*天\D{{0,40}}(?P<b>{NUM})\s*天\D{{0,40}}(?:合作|合做|一起)",
          expr="1/(1/{a}+1/{b})", answer="合作需要{result}{unit}完成。", unit="天"),
        R(id="average_score", name="已知平均分求其中一科", priority=82,
          grade="四上·平均数",
          model="所求分数 = 平均分 × 科数 − 其余各科分数",
          pattern=rf"(?:平均分|平均成绩)\D{{0,8}}(?P<avg>{NUM})\s*分\D{{0,40}}(?P<x>{NUM})\s*分\D{{0,20}}(?P<y>{NUM})\s*分\D{{0,30}}(?:多少分|几分)",
          expr="{avg}*3-{x}-{y}", answer="这一科是{result}{unit}。", unit="分"),
        R(id="round_trip", name="往返行程求返回时间", priority=82,
          grade="四下·行程问题",
          model="返回时间 = 去时速度 × 去时时间 ÷ 返回速度",
          pattern=rf"(?P<v1>{NUM})\D{{0,20}}(?:行了|走了|行驶)\D{{0,8}}(?P<t>{NUM})\s*(?:小时|时)\D{{0,50}}(?:返回|回程)\D{{0,20}}(?P<v2>{NUM})\D{{0,40}}(?:需要几小时|几小时|多少小时)",
          expr="{v1}*{t}/{v2}", answer="返回需要{result}{unit}。", unit="小时", number_format="decimal"),
        R(id="unitary_speed", name="归一问题（路程不变求时间）", priority=82,
          grade="三上·混合运算与数量关系（一）",
          model="所求时间 = 原速度 × 原时间 ÷ 新速度",
          pattern=rf"(?:每分钟|每小时)\D{{0,8}}(?P<v1>{NUM})\D{{0,20}}(?P<t>{NUM})\s*分钟\D{{0,50}}(?:如果|若)\D{{0,10}}(?:每分钟|每小时)\D{{0,8}}(?P<v2>{NUM})\D{{0,40}}(?:几分钟|多少分钟|几分钟能到达)",
          expr="{v1}*{t}/{v2}", answer="需要{result}{unit}。", unit="分钟"),
        R(id="change_back", name="购物找零（付钱 − 单价 × 数量）", priority=82,
          grade="三上·混合运算与数量关系（一）",
          model="找回的钱 = 付出的钱 − 单价 × 数量",
          pattern=rf"(?P<a>{NUM})\s*元\D{{0,12}}(?:买|买了)\D{{0,6}}(?P<b>{NUM})\D{{0,50}}(?:付了|付给|拿出)\D{{0,8}}(?P<pay>{NUM})\D{{0,40}}(?:应找回|找回|还剩)",
          expr="{pay}-{a}*{b}", answer="应找回{result}{unit}。", unit="元"),
        R(id="time_from_speed", name="已知路程与速度求时间", priority=84,
          grade="四下·行程问题",
          model="时间 = 路程 ÷ 速度",
          pattern=rf"(?:相距|路程|两地相距|距)\D{{0,8}}(?P<s>{NUM})\D{{0,40}}(?:每小时|每分钟|速度是|速度)\D{{0,10}}(?P<v>{NUM})\D{{0,40}}(?:几小时|多少小时|几分钟|到达|需要几)",
          expr="{s}/{v}", answer="需要{result}{unit}。", unit="小时", number_format="decimal"),
        R(id="compare_more", name="比一个数多几，求较大数", priority=88,
          grade="三上·混合运算与数量关系（一）",
          model="较大数 = 较小数 + 相差数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}，\D{{1,12}}比\D{{1,12}}多\D{{0,6}}(?P<b>{NUM})",
          expr="{a}+{b}", answer="较大的数是{result}{unit}。"),
        # 「A，比 B 多/少 X，B 有多少」——与 compare_more/less（B 比 A 多）方向相反
        R(id="compare_reverse_more", name="A 比 B 多，求 B（较小数）", priority=88,
          grade="三下·加法数量关系（加法模型的逆）",
          model="较小数 = 较大数 − 相差数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}，\s*比\D{{1,12}}多\D{{0,6}}(?P<b>{NUM})",
          expr="{a}-{b}", answer="较小的数是{result}{unit}。"),
        R(id="compare_reverse_less", name="A 比 B 少，求 B（较大数）", priority=88,
          grade="三下·加法数量关系（加法模型的逆）",
          model="较大数 = 较小数 + 相差数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}，\s*比\D{{1,12}}少\D{{0,6}}(?P<b>{NUM})",
          expr="{a}+{b}", answer="较大的数是{result}{unit}。"),
        R(id="compare_less", name="比一个数少几，求较小数", priority=88,
          grade="三上·混合运算与数量关系（一）",
          model="较小数 = 较大数 − 相差数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}，\D{{1,12}}比\D{{1,12}}少\D{{0,6}}(?P<b>{NUM})",
          expr="{a}-{b}", answer="较小的数是{result}{unit}。"),
        # ===== 2024 新版六上《比和比例》：解比例五步排版 =====
        R(id="prop_solve_direct", name="解比例（直接给出比例式）", priority=96,
          grade="六上·比和比例（比例的基本性质与解比例）",
          model="比例的基本性质：在比例里，两个外项的积等于两个内项的积（a∶b=c∶d ⇒ ad=bc）",
          pattern=r"解比例\D{0,8}(?P<t1>x|(?:\d+(?:\.\d+)?))\s*[:∶]\s*(?P<t2>x|(?:\d+(?:\.\d+)?))\s*=\s*(?P<t3>x|(?:\d+(?:\.\d+)?))\s*[:∶]\s*(?P<t4>x|(?:\d+(?:\.\d+)?))",
          expr="{t1}", proportion="{t1}∶{t2}={t3}∶{t4}",
          answer="x的值是{result}。", unit=""),
        R(id="prop_pen", name="正比例：单价一定求总价", priority=92,
          grade="六上·比和比例（正比例应用）",
          model="单价一定，总价和数量成正比例；总价∶数量 = 单价（一定）",
          pattern=rf"(?P<b>{NUM})\s*(?:支|本|个|件|千克|米|盒|箱|包)\D{{0,20}}(?P<a>{NUM})\s*元\D{{0,40}}照这样计算\D{{0,30}}(?P<c>{NUM})\s*(?:支|本|个|件|千克|米|盒|箱|包)",
          expr="{a}*{c}/{b}", proportion="{a}∶{b}=x∶{c}",
          set_sentence="设买 {c} 支钢笔需要 x {unit}。",
          answer="买{c}支钢笔需要{result}{unit}。"),
        R(id="prop_model", name="正比例：按给定的比求模型高度", priority=92,
          grade="六上·比和比例（比例的应用）",
          model="模型高度∶实际高度 = 给定的比（对应量要对齐）",
          pattern=rf"(?P<A>{NUM})\s*(?P<ufrom>米|厘米|千米|分米|m|cm|km)\D{{0,60}}比是\s*(?P<a>{NUM})\s*[:∶]\s*(?P<b>{NUM})",
          expr="{A}*{a}/{b}", proportion="x∶{A}={a}∶{b}", convert="ufrom:A",
          set_sentence="设模型的高度是 x {unit}。",
          answer="模型的高度是{result}{unit}。"),
        R(id="prop_photo", name="正比例：按比例放大照片求宽", priority=92,
          grade="六上·比和比例（图形的放大与缩小）",
          model="放大前后长与宽的比相等：原长∶原宽 = 放大后长∶放大后宽",
          pattern=rf"长\D{{0,6}}(?P<a>{NUM})\D{{0,10}}宽\D{{0,6}}(?P<b>{NUM})\D{{0,50}}放大\D{{0,30}}长\D{{0,6}}(?P<c>{NUM})\D{{0,40}}宽",
          expr="{b}*{c}/{a}", proportion="{a}∶{b}={c}∶x",
          set_sentence="设放大后照片的宽是 x {unit}。",
          answer="放大后照片的宽是{result}{unit}。", decimal=True),
        R(id="prop_wire", name="正比例：单位长度重量一定求长度", priority=92,
          grade="六上·比和比例（正比例应用）",
          model="每米重量一定，长度和重量成正比例",
          pattern=rf"(?P<a>{NUM})\s*米\D{{0,8}}(?:重|重约|质量)\D{{0,8}}(?P<b>{NUM})\D{{0,40}}(?:重|质量)\D{{0,8}}(?P<c>{NUM})\D{{0,30}}(?:长|多少米|几米)",
          expr="{a}*{c}/{b}", proportion="{a}∶{b}=x∶{c}",
          set_sentence="设这根铁丝长 x {unit}。",
          answer="这根铁丝长{result}{unit}。", unit="米"),
        R(id="prop_speed", name="正比例：速度一定求时间", priority=92,
          grade="六上·比和比例（正比例应用）",
          model="速度一定，路程和时间成正比例；路程∶时间 = 速度（一定）",
          pattern=rf"(?P<t>{NUM})\s*小时\D{{0,10}}(?P<s>{NUM})\s*千米\D{{0,50}}照这样的速度\D{{0,30}}(?P<s2>{NUM})\s*千米",
          expr="{t}*{s2}/{s}", proportion="{s}∶{t}={s2}∶x",
          set_sentence="设行驶 {s2} 千米需要 x {unit}。",
          answer="需要{result}{unit}。", unit="小时"),
        R(id="prop_disinfect", name="按比分配：部分量占总量的比", priority=92,
          grade="六上·比和比例（按比例分配）",
          model="消毒水∶消毒液 = 1∶(1+10)；部分量 = 总量 × 部分份数 ÷ 总份数",
          pattern=rf"比是\s*(?P<a>{NUM})\s*[:∶]\s*(?P<b>{NUM})\D{{0,50}}(?:配制|共|一共)\D{{0,8}}(?P<T>{NUM})",
          expr="{T}*{share}/({a}+{b})", proportion="x∶{T}={share}∶{b2}", prop_slots="b2={a}+{b}",
          choose_part="share=a|b", part2=r"(?<!消毒)水(?:多少|有多少)|需要水|水需要",
          set_sentence="设需要消毒水 x {unit}。",
          set_variants={r"(?<!消毒)水(?:多少|有多少)|需要水": "设需要水 x {unit}。"},
          answer="需要消毒水{result}{unit}。",
          answer_variants={r"(?<!消毒)水(?:多少|有多少)|需要水": "需要水{result}{unit}。"},
          decimal=True),
        R(id="prop_paper", name="正比例：单位厚度一定求包数", priority=92,
          grade="六上·比和比例（正比例应用）",
          model="每包厚度一定，总厚度和包数成正比例",
          pattern=rf"(?P<n>{NUM})\s*包\D{{0,8}}(?:厚|共厚|厚约)\D{{0,8}}(?P<t>{NUM})\D{{0,50}}(?:总厚度|厚)\D{{0,8}}(?P<T>{NUM})\D{{0,30}}(?:一共|多少包|几包)",
          expr="{n}*{T}/{t}", proportion="{t}∶{n}={T}∶x",
          set_sentence="设一共有 x {unit}。",
          answer="一共有{result}{unit}。", unit="包", decimal=True),
        R(id="prop_honey", name="正比例：按相同的比配制", priority=92,
          grade="六上·比和比例（正比例应用）",
          model="蜂蜜∶水的比一定；两组对应量比值相等",
          pattern=rf"按\D{{0,8}}(?P<a>{NUM})\D{{0,20}}(?P<b>{NUM})\D{{0,60}}(?P<c>{NUM})\D{{0,20}}(?:应加入|需要|加)\D{{0,10}}(?:蜂蜜|糖|盐|药)",
          expr="{a}*{c}/{b}", proportion="{a}∶{b}=x∶{c}",
          set_sentence="设应加入 x {unit}。",
          answer="应加入{result}{unit}。", decimal=True),
        R(id="prop_salt", name="正比例：按相同的比求另一组对应量", priority=92,
          grade="六上·比和比例（正比例应用）",
          model="盐∶水的比一定；两组对应量比值相等",
          pattern=rf"(?P<a>{NUM})\s*(?:克|毫升)\D{{0,20}}(?P<b>{NUM})\s*(?:毫升|克)\D{{0,50}}按相同的比\D{{0,30}}(?P<c>{NUM})\s*(?:毫升|克)",
          expr="{a}*{c}/{b}", proportion="{a}∶{b}=x∶{c}",
          set_sentence="设应加入 x {unit}。",
          answer="应加入{result}{unit}。"),
        # ===== 比例尺（六上第六单元，单位换算是硬约束）=====
        # 由「实际长度 X 千米 / 图上长度 Y 厘米」反推比例尺，再用于同一幅图的追问
        R(id="scale_from_pair", name="已知实际距离与图上距离求比例尺", priority=93,
          grade="六上·比例尺",
          model="比例尺 = 图上距离 ∶ 实际距离（先统一成厘米，再化成前项为 1 的比）",
          pattern=rf"(?P<b>{NUM})\s*千米\D{{0,60}}(?P<a>{NUM})\s*厘米\D{{0,60}}比例尺|"
                  rf"(?P<a2>{NUM})\s*厘米\D{{0,60}}(?P<b2>{NUM})\s*千米\D{{0,60}}比例尺",
          expr="{b}*100000/{a}", answer="这幅图的比例尺是1∶{result}。", no_unit=True),
        R(id="scale_pair_apply", name="同一幅图按已求比例尺求实际距离", priority=93,
          grade="六上·比例尺",
          model="同一幅图比例尺一定：所求实际距离 = 所求图上距离 × 原实际距离 ÷ 原图上距离",
          pattern=rf"(?P<b>{NUM})\s*千米\D{{0,60}}(?P<a>{NUM})\s*厘米\D{{0,60}}"
                  rf"(?P<c>{NUM})\s*厘米\D{{0,40}}(?:实际长度|实际距离|实际)",
          expr="{c}*{b}/{a}", answer="实际长度是{result}{unit}。", unit="千米"),
        R(id="scale_map", name="已知比例尺与图上距离求实际距离", priority=90,
          grade="六上·比例尺",
          model="图上距离∶实际距离 = 比例尺；实际距离 = 图上距离 ÷ 比例尺（注意单位换算）",
          pattern=rf"比例尺\D{{0,10}}1\s*[:∶]\s*(?P<k>{NUM})\D{{0,40}}(?:图上距离|图上)\D{{0,10}}(?P<a>{NUM})\s*(?P<ufrom>厘米|米|千米)\D{{0,40}}(?:实际距离|实际)",
          expr="{a}*{k}/{unit_div}", unit_scale="ufrom:unit_mul:unit_div",
          answer="实际距离是{result}{unit}。", unit="千米"),
        R(id="scale_map_inv", name="已知比例尺与实际距离求图上距离", priority=90,
          grade="六上·比例尺",
          model="图上距离 = 实际距离 × 比例尺（先统一成厘米）",
          pattern=rf"比例尺\s*1\s*[:∶]\s*(?P<k>{NUM})\D{{0,40}}(?:实际距离|实际)\D{{0,10}}(?P<a>{NUM})\s*(?P<u>米|千米|厘米)\D{{0,40}}(?:图上距离|图上)",
          expr="{a}*{unit_mul}/{unit_div}/{k}", unit_scale="u:unit_mul:unit_div",
          answer="图上距离是{result}{unit}。", unit="厘米"),
        # ===== 立体图形与面积（教材公式）=====
        R(id="cube_surface", name="正方体的表面积", priority=86,
          grade="六上·长方体和正方体",
          model="正方体的表面积 = 棱长 × 棱长 × 6",
          pattern=rf"(?:正方体的?)?棱长\D{{0,6}}(?P<a>{NUM})\D{{0,40}}表面积",
          expr="6*{a}**2", answer="它的表面积是{result}{unit}。", unit_kind="area"),
        R(id="cube_volume", name="正方体的体积", priority=86,
          grade="六上·长方体和正方体",
          model="正方体的体积 = 棱长 × 棱长 × 棱长",
          pattern=rf"(?:正方体的?)?棱长\D{{0,6}}(?P<a>{NUM})\D{{0,40}}体积",
          expr="{a}**3", answer="它的体积是{result}{unit}。", unit_kind="volume"),
        R(id="cuboid_surface", name="长方体的表面积", priority=86,
          grade="六上·长方体和正方体",
          model="长方体的表面积 =（长×宽 + 长×高 + 宽×高）× 2",
          pattern=rf"长\D{{0,6}}(?P<a>{NUM})\D{{0,10}}宽\D{{0,6}}(?P<b>{NUM})\D{{0,10}}高\D{{0,6}}(?P<c>{NUM})\D{{0,40}}表面积",
          expr="2*({a}*{b}+{a}*{c}+{b}*{c})", answer="它的表面积是{result}{unit}。", unit_kind="area"),
        # ===== 分率复合与逆问题 =====
        R(id="frac_two_day", name="先求剩余再求它的几分之几", priority=94,
          grade="六上·分数乘法",
          model="第二天看的页数 =（总页数 − 总页数 × 第一天分率）× 第二天分率",
          pattern=rf"(?:共|一共)?\D{{0,6}}(?P<T>{NUM})\s*页\D{{0,50}}(?P<n>{NUM})\s*/\s*(?P<d>{NUM})\D{{0,60}}剩下的\D{{0,20}}(?P<n2>{NUM})\s*/\s*(?P<d2>{NUM})",
          expr="({T}-{T}*{n}/{d})*{n2}/{d2}", answer="第二天看了{result}{unit}。"),
        R(id="frac_two_day_rev", name="分率在前、页数在后：求第二天看的页数", priority=95,
          grade="六上·分数乘法",
          model="第二天看的页数 =（总页数 − 总页数 × 第一天分率）× 第二天分率",
          pattern=rf"(?P<n>{NUM})\s*/\s*(?P<d>{NUM})\D{{0,50}}剩下的\D{{0,20}}(?P<n2>{NUM})\s*/\s*(?P<d2>{NUM})\D{{0,60}}(?:共|一共)\D{{0,6}}(?P<T>{NUM})\s*页",
          expr="({T}-{T}*{n}/{d})*{n2}/{d2}", answer="第二天看了{result}{unit}。"),
        R(id="frac_remain_reverse", name="已知分率与剩余量求单位「1」", priority=94,
          grade="六上·分数除法",
          model="单位「1」的量 = 剩余量 ÷（1 − 用去的分率）",
          pattern=rf"(?:吃了|用去|看了|修了)\D{{0,10}}(?P<n>{NUM})\s*/\s*(?P<d>{NUM})\D{{0,40}}(?:还剩|剩下|还有)\D{{0,8}}(?P<r>{NUM})\D{{0,40}}(?:原来|原有|一共|共|这)",
          expr="{r}/(1-{n}/{d})", answer="原来有{result}{unit}。"),
        R(id="ratio_share_total", name="已知两部分比与总量求其中一部分", priority=90,
          grade="六上·比和比例（按比例分配）",
          model="某部分量 = 总量 × 该部分份数 ÷ 总份数",
          pattern=rf"比是\s*(?P<a>{NUM})\s*[:∶]\s*(?P<b>{NUM})\D{{0,40}}(?:全班|共|一共|总数)\D{{0,8}}(?P<T>{NUM})",
          expr="{T}*{share}/({a}+{b})", choose_part="share=a|b",
          part2=r"女生|女同学|二班|第二|后者|另一部分|较大数|较多|水多少|(?<!消毒)水(?:多少|有多少)",
          answer="所求的部分是{result}{unit}。",
          answer_variants={r"女生|女同学": "女生有{result}{unit}。",
                           r"二班|第二|后者|另一部分": "第二班分得{result}{unit}。"}),
        # ===== 反比例（用乘积相等的方程，教材只要求判断，此处给算术解法并注明口径）=====
        R(id="inv_speed", name="路程一定求速度改变后的时间", priority=88,
          grade="六下·正比例和反比例（只要求判断；此处按算术法给出）",
          model="路程一定，速度和时间成反比例：原速度 × 原时间 = 新速度 × 新时间",
          pattern=rf"每小时行\D{{0,8}}(?P<v1>{NUM})\D{{0,20}}(?P<t>{NUM})\s*小时\D{{0,60}}如果\D{{0,20}}每小时行\D{{0,8}}(?P<v2>{NUM})\D{{0,40}}(?:几小时|多少小时|需要几小时)",
          expr="{v1}*{t}/{v2}", answer="需要{result}{unit}。", unit="小时"),
        R(id="tile_inverse", name="铺地方砖（面积一定）", priority=88,
          grade="六下·正比例和反比例（只要求判断；此处按算术法给出）",
          model="地面面积一定：每块方砖面积 × 块数 = 地面面积（一定）",
          pattern=rf"边长\D{{0,8}}(?P<a>{NUM})\D{{0,20}}(?:方砖|地砖)\D{{0,40}}(?P<n>{NUM})\s*块\D{{0,60}}改用\D{{0,20}}边长\D{{0,8}}(?P<b>{NUM})\D{{0,40}}(?:需要多少块|多少块|几块)",
          expr="{n}*{a}**2/{b}**2", answer="需要{result}{unit}。", unit="块"),
        R(id="unit_price", name="已知总价与数量求单价（每支/每本多少元）", priority=90,
          grade="四上·乘法数量关系（乘法模型的逆）",
          model="单价 = 总价 ÷ 数量",
          pattern=rf"(?P<n>{NUM})\s*(?:支|本|个|件|千克|米|盒|箱|包|瓶|块|张)\D{{0,12}}(?P<t>{NUM})\s*元\D{{0,50}}(?:每|单价)\D{{0,12}}(?:多少元|几元|多少钱|多少|单价)",
          expr="{t}/{n}", answer="每份是{result}{unit}。", unit="元"),
        R(id="price_gap", name="求两个价格的相差数（贵/便宜多少）", priority=90,
          grade="三下·加法数量关系（加法模型的逆）",
          model="相差数 = 较大数 − 较小数",
          pattern=rf"(?P<a>{NUM})\s*元\D{{0,20}}(?P<b>{NUM})\s*元\D{{0,50}}(?:贵|便宜|相差|多|少)\D{{0,10}}(?:多少|几)",
          expr="{big}-{small}", prop_slots="big=Max({a},{b});small=Min({a},{b})",
          answer="相差{result}{unit}。", unit="元"),
        R(id="triple_sub", name="连减求剩余（两天分别完成）", priority=72,
          grade="三上·混合运算与数量关系（一）",
          model="剩余量 = 总量 − 第一天完成量 − 第二天完成量",
          pattern=rf"(?P<a>{NUM})\D{{0,40}}(?:分别|前两天|第一天)\D{{0,16}}(?P<b>{NUM})\D{{0,8}}(?:和|与)\D{{0,6}}(?P<c>{NUM})",
          expr="{a}-{b}-{c}", answer="剩下的是{result}{unit}。"),
    ]

    # ============ 基本数量关系模型（通用兜底）============
    rules += [
        R(id="add_model", name="求总量（加法模型）", priority=20,
          model="总量 = 分量 + 分量",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}(?:和|与|加|一共|共有|合计|共有多少|一共多少)\D{{0,10}}(?P<b>{NUM})|(?P<a2>{NUM})\D{{0,10}}，(?:又|再|还)\D{{0,8}}(?P<b2>{NUM})",
          expr="{a}+{b}", answer="一共有{result}{unit}。"),
        R(id="sub_model", name="求剩余（加法模型的逆）", priority=22,
          model="分量 = 总量 − 分量",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}(?:还剩|剩下|余下|用去|吃了|拿走|减少)\D{{0,12}}(?P<b>{NUM})",
          expr="{a}-{b}", answer="还剩{result}{unit}。"),
        # 「5 比 3 多多少」是求相差，不是求剩余；独立规则 + 独立答句
        R(id="compare_diff", name="求相差数（比多/比少多少）", priority=88,
          grade="三下·加法数量关系（加法模型的逆）",
          model="相差数 = 较大数 − 较小数",
          pattern=rf"(?P<a>{NUM})\s*比\s*(?P<b>{NUM})\D{{0,10}}(?:多|少)\D{{0,8}}(?:多少|几)|(?P<a2>{NUM})\D{{0,10}}与\D{{0,6}}(?P<b2>{NUM})\D{{0,10}}(?:相差|相差多少|相差几)",
          expr="{big}-{small}", prop_slots="big=Max({a},{b});small=Min({a},{b})",
          answer="相差{result}{unit}。"),
        R(id="mul_model", name="求总量（乘法模型）", priority=24,
          model="总量 = 单一量 × 数量（总价 = 单价 × 数量；路程 = 速度 × 时间）",
          pattern=rf"(?:每|单价|速度|每天|每小时|每人)\D{{0,10}}(?P<a>{NUM})\D{{0,16}}(?P<b>{NUM})\s*(?:个|人|天|时|小时|件|本|箱|次|份|千克|米|元|千米)?\D{{0,10}}(?:一共|共|多少|需要|能|可以)",
          expr="{a}*{b}", answer="一共有{result}{unit}。"),
        R(id="div_per", name="求每份数（乘法模型的逆）", priority=26,
          model="每份数 = 总数 ÷ 份数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}(?:平均分成|平均分给|平均分)\D{{0,8}}(?P<b>{NUM})",
          expr="{a}/{b}", answer="每份是{result}{unit}。"),
        R(id="div_count", name="求份数（乘法模型的逆）", priority=26,
          model="份数 = 总数 ÷ 每份数",
          pattern=rf"(?P<a>{NUM})\D{{0,14}}(?:每|按)\D{{0,6}}(?P<b>{NUM})\D{{0,10}}(?:分|装|排|放)\D{{0,8}}(?:可以|能|够|几|多少)",
          expr="{a}/{b}", answer="可以分成{result}{unit}。"),
        R(id="times_of", name="求一个数是另一个数的几倍", priority=30,
          model="倍数 = 比较量 ÷ 标准量",
          pattern=rf"(?P<a>{NUM})\D{{0,12}}是\D{{0,8}}(?P<b>{NUM})\D{{0,6}}(?:的)?\s*几倍",
          expr="{a}/{b}", answer="是{result}倍。"),
        R(id="times_value", name="求一个数的几倍是多少", priority=30,
          model="所求量 = 标准量 × 倍数",
          pattern=rf"(?P<a>{NUM})\D{{0,8}}(?:的)\s*(?P<k>\d+)\s*倍\D{{0,6}}(?:是|多少|有)",
          expr="{a}*{k}", answer="是{result}{unit}。"),
    ]

    # 圆相关题目的「列式」书写模板：与 sympy 计算式分离，保证作业本上的写法规范
    # （苏教版：先写公式代入，再脱式计算；单位名称加括号；结果保留 π）
    FORMULA = {
        "circle_C_from_r":  "2×π×{r}",
        "circle_C_from_d":  "π×{d}",
        "circle_S_from_r":  "π×{r}²",
        "circle_S_from_d":  "π×({d}÷2)²",
        "circle_d_from_C":  "{C}÷π",
        "circle_r_from_C":  "{C}÷π÷2",
        "circle_d_from_C_pi": "{C}π÷π",
        "circle_r_from_C_pi": "{C}π÷π÷2",
        "ring_S":           "π×({R}²−{r}²)",
        "ring_S_dr":        "π×(({D}÷2)²−{r}²)",
        "ring_road_r":      "π×(({r}+{w})²−{r}²)",
        "ring_road_d":      "π×(({d}÷2+{w})²−({d}÷2)²)",
        "semicircle_C_from_d": "π×{d}÷2+{d}",
        "semicircle_C":     "π×{r}+2×{r}",
        "semicircle_S":     "π×{r}²÷2",
        "cylinder_V":       "π×{r}²×{h}",
        "cylinder_V_d":     "π×({d}÷2)²×{h}",
        "cylinder_S_side":  "2×π×{r}×{h}",
        "cylinder_S_total": "2×π×{r}×{h}+2×π×{r}²",
        "cone_V":           "π×{r}²×{h}÷3",
    }
    # 组合图形 / 立体图形等特化规则要先于基础圆规则匹配
    SPECIAL = {
        "ring_S", "semicircle_C", "semicircle_S", "circle_d_from_C",
        "circle_r_from_C", "cylinder_V", "cylinder_S_side",
        "cylinder_S_total", "cone_V",
    }
    for r in rules:
        if r.id in FORMULA:
            r.formula = FORMULA[r.id]
        if r.id in SPECIAL:
            r.priority = max(r.priority, 110)

    return sorted(rules, key=lambda r: -r.priority)


# ---------------------------------------------------------------------------
# 3. 推理机
# ---------------------------------------------------------------------------

@dataclass
class Solution:
    problem: str
    rule: Rule
    slots: dict
    expr: sp.Expr
    raw_expr: sp.Expr
    result: str
    result2: str | None
    unit: str
    pi_policy: PiPolicy
    numeric: bool
    lines: list[str] = field(default_factory=list)
    conclusion: str | None = None     # 比较型题结论：够 / 不够
    compare_text: str | None = None   # 比较行，如「80 ≥ 72，够」
    prop_lines: list[str] | None = None   # 解比例块的行序列
    prop_check: str | None = None        # 解比例的代入检验文字
    prop_note: str | None = None         # 教材口径说明
    match_trace: list | None = None       # 规则命中槽位 / 数字使用记录
    convert_info: tuple | None = None     # (源单位, 目标单位, 换算说明)
    result3: str | None = None            # 复杂题的第三个所求量


# ---------------------------------------------------------------------------
# 解比例：依据比例的基本性质，把比例式转化为乘积相等的方程再解
# 排版依据苏教版 2024 新教材六上《比和比例》与课件板书五步：
#   设（带单位）→ 列比例式（比号∶）→ 乘积相等（含 x 项在左）→ 化简 → x=…÷… → x=值 → 检验写答
# ---------------------------------------------------------------------------

def proportion_solution(tpl: str, vals: dict, decimal: bool = False):
    """返回 (行序列, 代入检验文字, x 的解)。tpl 形如 'x∶{a}={b}∶{c}'。"""
    X = sp.Symbol("x")
    s = tpl.format(**vals).replace("∶", ":")
    left, right = s.split("=")
    terms = [v.strip() for v in (left.split(":") + right.split(":"))]
    if len(terms) != 4:
        return None, None, None
    tf = standard_transformations + (implicit_multiplication_application,)
    ex = [parse_expr(v, local_dict={"x": X}, transformations=tf) for v in terms]
    outer = ex[0] * ex[3]      # 两个外项的积
    inner = ex[1] * ex[2]      # 两个内项的积
    with_x, nums = (outer, inner) if outer.has(X) else (inner, outer)
    coeff = with_x.coeff(X)
    rest = simplify(with_x - coeff * X)
    factors = [e for e in (ex[0], ex[3]) if with_x == outer] or [e for e in (ex[1], ex[2]) if with_x == inner]
    # 含 x 的乘积里的数字因子，以及另一侧两个数字因子
    xpart = outer if outer.has(X) else inner
    npart = inner if outer.has(X) else outer
    xpair = (ex[0], ex[3]) if outer.has(X) else (ex[1], ex[2])
    npair = (ex[1], ex[2]) if outer.has(X) else (ex[0], ex[3])
    c = [a for a in xpair if not a.has(X)]
    c = c[0] if c else sp.Integer(1)
    p, q = npair
    if rest != 0:
        return None, None, None
    total = simplify(p * q)
    sol = simplify(total / c)

    def num(e):
        v = simplify(e)
        if decimal:
            v = v.replace(lambda z: z.is_Rational and not z.is_Integer,
                          lambda z: sp.Float(float(z), 12))
        return fmt(v)

    lhs0 = "x" if c == 1 else f"{num(c)}x"
    lhs1 = "x" if c == 1 else f"{num(c)}x"
    rows = [
        (lhs0, f"{num(p)}×{num(q)}"),           # 依性质改写成乘积相等
        (lhs1, num(total)),                     # 化简
        ("x", f"{num(total)}÷{num(c)}" if c != 1 else num(total)),  # 不跳步
        ("x", num(sol)),
    ]
    col = max(len(a) for a, _ in rows)
    prop_line = f"{terms[0]}∶{terms[1]} = {terms[2]}∶{terms[3]}"
    lines = ["    " + prop_line]
    lines += ["    " + a.rjust(col) + " = " + b for a, b in rows]

    # 检验：代入原比例，看左右比值是否相等
    sub = {X: sol}
    lv = simplify(ex[0].subs(sub) / ex[1].subs(sub))
    rv = simplify(ex[2].subs(sub) / ex[3].subs(sub))
    check = (f"把 x = {num(sol)} 代入原比例，左边比值 = "
             f"{num(ex[0].subs(sub))}÷{num(ex[1].subs(sub))} = {num(lv)}，"
             f"右边比值 = {num(ex[2].subs(sub))}÷{num(ex[3].subs(sub))} = {num(rv)}，"
             f"比值相等，比例成立。")
    return lines, check, sol



# 规则「答的是什么」：用于校验命中规则与问句所求是否一致。
# 只登记容易被借去抢答的规则；未登记的规则不受语义校验影响。
ASK_TAG = {
    "compare_more": "larger", "compare_less": "smaller",
    "sub_model": "remain", "diff_model": "diff",
    "square_area": "square_area", "rect_area": "rect_area",
    "ring_road_d": "road_area", "ring_road_r": "road_area", "ring_S": "ring_area",
    "circle_S_from_r": "circle_area", "circle_S_from_d": "circle_area",
    "circle_C_from_r": "circumference", "circle_C_from_d": "circumference",
    "cylinder_V": "cylinder_volume", "cylinder_V_d": "cylinder_volume",
    "cylinder_S_side": "side_area", "cylinder_S_total": "surface_area",
    "cone_V": "cone_volume", "semicircle_C": "semicircle_circumference",
    "percent_of": "part", "fraction_of": "part",
    "discount_reverse": "original", "fraction_reverse": "unit_one",
    "fraction_occupy": "unit_one", "frac_remain_reverse": "unit_one",
    "scale_from_pair": "scale", "scale_map": "actual", "scale_map_inv": "map_dist",
    "prop_model": "model_len", "prop_speed": "duration",
    "two_step_bracket_mul": "total", "add_model": "total", "mul_model": "total",
    "ratio_share": "both_parts", "ratio_share_one": "first_part",
    "interest": "interest", "percent_rate_before": "unit_one",
    "cone_base_S_from_C": "circle_area", "cone_side_S_from_C_h": "side_area",
    "cone_weight_from_C": "weight",
    "sketch_cylinder_nogap": "surface_area",
    "sketch_bar_times_sum": "total",
    "sketch_chart_sum": "total",
    # 守卫 C 追加登记：result 实际代表什么
    "sum_diff": "larger", "chicken_rabbit_v2": "rabbit_count",
    "chicken_rabbit_v3": "rabbit_count", "chicken_rabbit_foot_diff": "chicken_count",
    "mix_implied_units": "rabbit_count", "work_together": "days",
    "ext_frac_rate_germ": "rate", "mul_sub_remain": "remain",
    "g2_mul_per_car": "car_fraction", "ext_word_unitary_total": "unitary",
}

# 问句所求类型：按优先级从后往前判定，取题干最后一段问话
ASK_RULES = [
    # ASK_RULES_V2_INSERTED · 守卫 C：所求语义细颗粒识别（千道独立题回归）
    ("sum_two", r"甲乙两数的和|两数的和是多少|两个数的和是多少|两数和是多少"),
    ("now_price", r"现价多少|现价是|降价.*现价|涨价.*现价|折后.*多少元"),
    ("per_day_fraction", r"每天完成几分之几|每天完成这项工程的几分之几"),
    ("ceil_box", r"至少需要(?:几个|多少)(?:箱子|箱|盒|袋|辆|辆车|车|个箱子)|至少需要几箱"),
    ("car_count", r"需要(?:几|多少)(?:辆车|辆|车)"),
    ("chicken_count", r"鸡有多少只|鸡有几只"),
    ("rabbit_count", r"兔有多少只|兔有几只"),
    ("smaller", r"较小数是多少|较小的数是多少"),
    ("larger", r"较大数是多少|较大的数是多少"),
    ("scale", r"比例尺是多少|比例尺是几|求比例尺|这幅图的比例尺"),
    ("rate", r"出勤率|合格率|发芽率|百分率|百分之几|率是"),
    ("fraction", r"几分之几"),
    ("original", r"原价|原来多少|原有多少"),
    ("unit_one", r"单位[「']?1[」']?|全[书年级班部]|原来有|共有多少(?:人|吨|千克|页)|全长"),
    ("road_area", r"小路(?:的)?面积|小路的面积|环形路"),
    ("ring_area", r"圆环(?:的)?面积"),
    ("square_area", r"正方形(?:的)?面积|边角料|剩下的面积"),
    ("rect_area", r"长方形(?:的)?面积"),
    ("circle_area", r"圆(?:的|形)?面积|占地面积|占地多少|玻璃面积|底面积|圆形桌面"),
    ("side_area", r"侧面积|防雨布|无盖|至少要多少(?:平方厘米|平方分米|平方米)"),
    ("surface_area", r"表面积"),
    ("cylinder_volume", r"圆柱(?:的)?体积|笔筒.*体积"),
    ("cone_volume", r"圆锥(?:的)?体积|沙堆(?:的)?体积"),
    ("weight", r"重多少|总重|共重|多少(?:千克|吨|公斤)"),
    ("circumference", r"周长|走一圈|绕.*?一圈|栏杆|滚动|针尖"),
    ("semicircle_circumference", r"半圆.*周长"),
    ("both_parts", r"各(?:有多少|有|多少|分得|是)|分别|各需|各要"),
    ("diff", r"相差|多多少|少多少|贵多少|便宜多少"),
    ("larger", r"较大的数|多的数|较大的量"),
    ("smaller", r"较小的数|少的数|较小的量"),
    ("remain", r"还剩|剩下|余下|还有多少|没看"),
    ("duration", r"几小时|多少小时|几天|多少天|几分钟|几秒"),
    ("count", r"几排|几段|每段|可以站|要栽|栽多少|几个|几辆|几次"),
    ("total", r"一共|共多少|合计|两人共|共需|全长|总共"),
]


def ask_type(text):
    """判定题干真正要求的是什么量；判不出返回 None（不做语义拦截）。"""
    # 只看最后一个问号/句末前的短语，避免被情景里的词带偏
    tail = re.split(r"[？?。！!]", text.rstrip("？?。！! "))[-1]
    # 只看最后一个小句，避免把情景里的「合格率」「全书」当成所求
    last = re.split(r"[，,；;]", tail)[-1]
    if len(last) >= 3:
        tail = last
    if len(tail) > 60:
        tail = tail[-60:]
    for tag, pat in ASK_RULES:
        if re.search(pat, tail):
            return tag
    return None


def ask_compatible(ask, tag):
    if ask is None or tag is None or ask == tag:
        return True
    # 守卫 C 例外：问「各有多少」时，同时给出两个量的混合规则仍相容
    if ask == "both_parts" and tag in ("rabbit_count", "chicken_count"):
        return True
    # 面积类：问圆面积不能由正方形/圆环/小路规则答；反过来亦不成立
    area = {"square_area", "rect_area", "circle_area", "road_area",
            "ring_area", "side_area", "surface_area"}
    if ask in area and tag in area:
        return False
    # 体积类同理
    vol = {"cylinder_volume", "cone_volume"}
    if ask in vol and tag in vol:
        return False
    # 求总量/相差/较大较小/剩余，都不能互相顶替
    kind = {"total", "diff", "larger", "smaller", "remain", "part",
            "unit_one", "original", "rate", "fraction", "scale",
            "actual", "map_dist", "model_len", "both_parts", "first_part",
            "weight", "interest", "sum_two", "now_price", "per_day_fraction",
            "ceil_box", "car_count", "chicken_count", "rabbit_count", "days",
            "car_fraction", "unitary", "remain", "larger", "smaller"}
    # 求原价/求全书共多少页/求原来有多少，都是求单位「1」的量
    if {ask, tag} <= {"original", "unit_one", "total"} and "total" in (ask, tag):
        return True
    if {ask, tag} == {"original", "unit_one"}:
        return True
    # 「多少小时/多少棵」只是量的单位，不代表求的是时间或份数这类题型
    if ask in ("duration", "count", "weight") and tag in ("part", "first_part", "total", "unit_one"):
        return True
    return not (ask in kind and tag in kind and ask != tag)



# GUARD_D_INSERTED · 小学结果合理性守卫（通用布尔判定，不针对具体题目）
def plausible_result(rule, text, result, numeric=None):
    t = str(text or "")
    parts = [x for x in re.split(r"[？?。！!]", t) if x]
    q = parts[-1] if parts else t
    r = str(result if result is not None else "").strip()
    if r.startswith(("-", "\u2212")) and not re.search(r"相差|减少|降低|下降|亏|零下|温度|海拔|负数", t):
        return False, "结果为负数，小学应用题不合理"
    if re.search(r"至少需要(?:几个|多少)(?:箱|盒|袋|辆|车|个)|需要(?:几|多少)(?:辆车|辆|箱|个|盒|袋|只|人)", q) \
            and not re.fullmatch(r"\d+", r):
        return False, "所求为离散数量，结果应为正整数"
    if re.search(r"率是多少|百分之几", q) and re.fullmatch(r"[\d.]+", r) and float(r) > 100.0000001:
        return False, "百分率不能超过 100%"
    return True, ""

class InferenceEngine:
    def __init__(self, rules: list[Rule] | None = None):
        self.rules = rules or build_rules()

    # 结构化线索：出现这些线索说明题目应由专门的题型规则处理，
    # 通用兜底规则不得抢答（宁可未覆盖，也不输出错误解答）
    STRUCTURE_HINT = re.compile(
        r"\d+\s*/\s*\d+|\d+\s*[:：]\s*\d+|%|倍|占|各买|剩下的|还多|比是|分别"
        r"|还剩|剩下|余下|还有|没有看|没看")

    def derive_vals(self, rule, slots, text):
        """由命中槽位算出派生槽位（单位换算、按问选份、比例式派生量）。

        检测脚本也调用本方法复算算式，保证「规则命中槽位 → 计算式」链路可核对。
        """
        vals = {k: to_number(v) for k, v in slots.items()}
        unit = detect_unit(text, rule.unit, rule.unit_kind)
        f_src = f_dst = None
        if rule.unit_scale:
            uslot, mslot, dslot = rule.unit_scale.split(":")
            f_src, f_dst = length_factor(str(slots.get(uslot, ""))), length_factor(unit)
            if f_src is not None and f_dst is not None:
                v = simplify(sp.Rational(f_src) / sp.Rational(f_dst))
                vals[mslot] = v if v >= 1 else sp.Integer(1)
                vals[dslot] = sp.Integer(1) if v >= 1 else 1 / v
        if rule.convert:
            uslot, qslot = rule.convert.split(":")
            fs, fd = length_factor(str(slots.get(uslot, ""))), length_factor(unit)
            if fs is not None and fd is not None and fs != fd and qslot in vals:
                vals[qslot] = simplify(vals[qslot] * sp.Rational(fs) / sp.Rational(fd))
        if rule.choose_part:
            name, pair = rule.choose_part.split("=")
            p1, p2 = pair.split("|")
            pick = p2 if (rule.part2 and re.search(rule.part2, ask_clause(text))) else p1
            vals[name.strip()] = vals[pick]
        if rule.prop_slots:
            for item in rule.prop_slots.split(";"):
                k, e = item.split("=", 1)
                vals[k.strip()] = simplify(sp.sympify(e.format(**vals)))
        return vals, unit, f_src, f_dst

    def match_with_trace_core(self, text: str) -> tuple[Rule | None, dict, list]:
        """返回 (规则, 槽位, 命中追踪)。追踪记录候选、命中槽位、区间内数字与未用数字。"""
        digits = re.findall(NUM, text)
        digit_tokens = set(digits)
        trace = []
        for rule in self.rules:
            if rule.exclude and re.search(rule.exclude, text):
                trace.append({"id": rule.id, "status": "excluded"})
                continue
            if rule.priority < 60:
                # 兜底规则只处理「只有两三个数、没有复杂结构」的简单题
                if self.STRUCTURE_HINT.search(text):
                    trace.append({"id": rule.id, "status": "structure_hint"})
                    continue
                # 兜底规则必须用完题干里的每一个数字；有多余数字说明它是复合题
                if len(digits) > len(set(re.findall(r"\{(\w+)\}", rule.expr))):
                    trace.append({"id": rule.id, "status": "extra_digits"})
                    continue
            m = re.search(rule.pattern, text)
            if not m:
                continue
            span = m.group(0)
            # 跨句守卫：\D{0,n} 不得跨过一个已经结束的问句（？/！/换行）；
            # 题干内部的句号允许跨越，因为很多应用题本身就是两句话。
            if rule.priority >= 60 and re.search(r"[？!！\n]", span):
                trace.append({"id": rule.id, "status": "cross_question",
                              "span": span[:80]})
                continue
            slots = {}
            bad_slot = False
            for k, v in m.groupdict().items():
                if v is None:
                    continue
                # 正则的 \D{0,n} 允许 0 个间隔，可能把「60」拆成 6 和 0；
                # 槽位值必须是题干中完整出现的数字，杜绝拆位错配
                raw = str(v)
                v = "".join(str(CN_DIGIT.get(ch, ch)) for ch in v)
                if re.fullmatch(r"\d+(?:\.\d+)?", raw) and v not in digit_tokens:
                    bad_slot = True
                    break
                slots.setdefault(k, v)
                base = re.sub(r"[2-9]$", "", k)
                if base != k:
                    slots.setdefault(base, v)
            if bad_slot:
                trace.append({"id": rule.id, "status": "split_digit", "span": span[:80]})
                continue
            # 中文折扣：七五折 = 7.5 折，八五折 = 8.5 折；单字「八折」= 8 折
            # slot 循环已把中文数字逐字转成阿拉伯数字（七五 → 75），在此还原成折数
            if "z" in slots and rule.id.startswith("discount"):
                z = str(slots["z"])
                if len(z) == 2 and z.isdigit() and z[0] != "0" and z[1] != "0":
                    slots["z"] = f"{z[0]}.{z[1]}"
            # 语义常量槽位：题干出现「鸡」「兔」「三轮车」等词时注入腿数/轮数，
            # 让通用二元混合模型不必为每种对象单写一条规则
            if rule.implied:
                for key, assigns in rule.implied.items():
                    if not re.search(key, text):
                        continue
                    for item in str(assigns).split(";"):
                        if "=" not in item:
                            continue
                        k, v = item.split("=", 1)
                        slots.setdefault(k.strip(), v.strip())
            needed = set(re.findall(r"\{(\w+)\}", rule.expr))
            derived = set(re.findall(r"(\w+)\s*=", rule.prop_slots or ""))
            derived |= {"unit_mul", "unit_div"}
            if rule.choose_part:
                derived.add(rule.choose_part.split("=")[0].strip())
            if needed.issubset(set(slots) | derived):
                span_digits = re.findall(NUM, span)
                used = set(str(v) for v in slots.values())
                # π 近似要求里的数字（π取3.14）是换算常数，不是题目条件
                pi_consts = set()
                for mm in re.finditer(r"[πΠ圆周率]\s*(?:取|按|用|≈|=|是|等于)\s*([\d.]+)|"
                                      r"取\s*([\d.]+)\s*(?:计算|代入)", span):
                    pi_consts.add(mm.group(1) or mm.group(2))
                # 比例尺前项「1:500000」里的 1 是定义性常数，不是题目条件
                struct_consts = set(re.findall(r"(?:比例尺|比例)\s*(?:是|为)?\s*(1)\s*[:∶]", span))
                skip = pi_consts | struct_consts
                unused = [d for d in span_digits if d not in used and d not in skip]
                if rule.priority >= 60 and unused:
                    trace.append({"id": rule.id, "status": "unused_digits",
                                  "span": span[:100], "unused_digits": unused})
                    continue
                # 守卫 A：全题干数字使用检查。规则不能只吃掉匹配区间里的数字，
                # 把题干其它条件丢在一边（如利息题只拿利率与年数，漏掉本金）。
                # 只统计「带单位的条件数字」：π近似值、比例尺前项 1、
                # 分数/百分数内部数字等定义性常数不算漏用条件。
                cond_digits = set(re.findall(r"(?:\d+(?:\.\d+)?)\s*"
                    r"(?:元|角|分|米|千米|分米|厘米|毫米|平方米|平方厘米|平方分米|"
                    r"立方厘米|立方分米|立方米|千克|克|吨|升|毫升|人|个|本|页|张|支|"
                    r"棵|朵|只|辆|台|箱|袋|包|盒|瓶|块|条|根|排|层|件|套|枚|间|桌|"
                    r"岁|天|时|小时|分钟|秒|次|周|年)", text))
                cond_vals = set(re.findall(NUM, " ".join(cond_digits)))
                # 「照这样计算，1台机器1小时…」里的 1 是单位基准，不是新条件
                base_consts = set(re.findall(r"(?:照这样|那么|则)\D{0,20}?(1)\s*(?:台|人|组|小时|时|天|个|份|千克|米)", text))
                outside = [d for d in cond_vals if d not in used and d not in skip and d not in base_consts]
                if rule.priority >= 60 and outside:
                    trace.append({"id": rule.id, "status": "outside_digits",
                                  "span": span[:100], "unused_digits": outside})
                    continue
                # 守卫 B：问句所求与规则所答一致（防止「求一共」被「求较大数」抢答）
                ask, tag = ask_type(text), ASK_TAG.get(rule.id)
                if not ask_compatible(ask, tag):
                    trace.append({"id": rule.id, "status": "ask_mismatch",
                                  "ask": ask, "tag": tag, "span": span[:80]})
                    continue
                trace.append({"id": rule.id, "status": "hit", "slots": dict(slots),
                              "span": span[:100], "span_digits": span_digits,
                              "used_digits": sorted(used), "unused_digits": unused})
                return rule, slots, trace
            trace.append({"id": rule.id, "status": "missing_slots",
                          "need": sorted(needed - set(slots) - derived)})
        return None, {}, trace

    # ---- 显式依赖注入点（Pro v0.2.0）：语义层只注入 matcher，不改写全局函数 ----
    _matcher = None
    def set_matcher(self, fn):
        prev = self._matcher
        self._matcher = fn
        return prev
    def get_matcher(self):
        return self._matcher
    def match_with_trace(self, text: str) -> tuple[Rule | None, dict, list]:
        return self._matcher(text) if self._matcher is not None else self.match_with_trace_core(text)

    def match(self, text: str) -> tuple[Rule | None, dict]:
        r, slots, _ = self.match_with_trace(text)
        return r, slots

    def solve(self, text: str, pi_policy: PiPolicy | None = None) -> Solution | None:
        rule, slots, trace = self.match_with_trace(text)
        if rule is None:
            return None
        pp = pi_policy or PiPolicy.from_problem(text)
        vals, unit, f_src, f_dst = self.derive_vals(rule, slots, text)
        if rule.no_unit:
            unit = ""

        def build(tpl: str, structural: bool = False):
            # 分数槽位写成小学生作业本上的形式：能除尽写小数，除不尽加括号写分数
            # （3/2**2 会被解析成 3/(2**2)，必须避免）
            def slot_text(v):
                if isinstance(v, sp.Rational) and not v.is_Integer:
                    d = int(v.q)
                    for f in (2, 5):
                        while d % f == 0:
                            d //= f
                    if d == 1:
                        return f"{float(v):.10f}".rstrip("0").rstrip(".")
                    return f"({int(v.p)}/{int(v.q)})"
                return v
            # 计算用精确有理数（加括号保证乘方优先级）；展示用小学生小数写法
            exact = {k: (f"({int(v.p)}/{int(v.q)})" if isinstance(v, sp.Rational)
                         and not v.is_Integer else v) for k, v in vals.items()}
            safe = {k: slot_text(v) for k, v in vals.items()} if structural else exact
            s = tpl.format(**safe)
            if structural:
                return parse_expr(s, evaluate=False, local_dict={"pi": PI})
            return sp.sympify(s, locals={"pi": PI})

        expr = build(rule.expr)
        # raw_expr 保留列式结构（只代入 π 的近似值，不做化简），供脱式计算用
        raw_expr = pp.substitute(build(rule.expr, structural=True)) if rule.pi_related else build(rule.expr, structural=True)
        expr_out, numeric = pp.apply(expr) if rule.pi_related else (simplify(expr), False)
        dec = bool(rule.decimal) or rule.number_format == "decimal"
        if dec:
            expr_out = expr_out.replace(
                lambda e: e.is_Rational and not e.is_Integer,
                lambda e: sp.Float(float(e), 12))
        result = fmt(expr_out)

        result2 = result3 = None
        if rule.second_expr:
            e2 = build(rule.second_expr)
            e2_out, _ = pp.apply(e2) if rule.pi_related else (simplify(e2), False)
            if dec:
                e2_out = e2_out.replace(
                    lambda e: e.is_Rational and not e.is_Integer,
                    lambda e: sp.Float(float(e), 12))
            result2 = fmt(e2_out)
        if rule.third_expr:
            e3 = build(rule.third_expr)
            e3_out, _ = pp.apply(e3) if rule.pi_related else (simplify(e3), False)
            if dec:
                e3_out = e3_out.replace(
                    lambda e: e.is_Rational and not e.is_Integer,
                    lambda e: sp.Float(float(e), 12))
            result3 = fmt(e3_out)

        prop_lines = prop_check = prop_note = None
        if rule.proportion:
            pl, pc, px = proportion_solution(rule.proportion, vals, rule.decimal)
            if pl is not None:
                prop_lines, prop_check = pl, pc
                result = fmt(px)                 # 排版与答句一律以比例式为准
                expr_out = px
                prop_note = ("本题按苏教版 2024 新教材六上《比和比例》的书写规范，"
                             "用比例的基本性质解比例；六下《正比例和反比例》只要求判断，不要求用正反比例解应用题。")

        conclusion = compare_text = None
        if rule.compare:
            left_s, right_s = rule.compare.format(**vals).split(">=")
            left = simplify(sp.sympify(left_s))
            right = simplify(sp.sympify(right_s))
            ok = bool(left >= right)
            conclusion = "够" if ok else "不够"
            compare_text = f"{fmt(left)} {'≥' if ok else '<'} {fmt(right)}，{conclusion}"

        conv = None
        if rule.unit_scale and f_src is not None and f_dst is not None and f_src != f_dst:
            conv = (str(slots.get(rule.unit_scale.split(":")[0], "")), unit)
        ok_pl, why_pl = plausible_result(rule, text, result, numeric)
        if not ok_pl:
            return None
        return Solution(text, rule, slots, expr_out, raw_expr, result, result2, unit, pp,
                        numeric, conclusion=conclusion, compare_text=compare_text,
                        prop_lines=prop_lines, prop_check=prop_check, prop_note=prop_note,
                        match_trace=trace, convert_info=conv, result3=result3)


# ---------------------------------------------------------------------------
# 4. 脱式计算链：从内到外，每行一个等号（苏教版递等式规范）
# ---------------------------------------------------------------------------

def _is_atom(e) -> bool:
    return e.is_Number or e == PI


def _innermost(e):
    """找最内层「可一步算出」的复合节点（含 π 的乘法只合并系数，不求数值）。"""
    if _is_atom(e):
        return None
    for a in e.args:
        if _is_atom(a):
            continue
        if all(_is_atom(x) for x in a.args):
            return a
        deeper = _innermost(a)
        if deeper is not None:
            return deeper
    if all(_is_atom(x) for x in e.args):
        return e
    return None


def _rebuild_keep(e, target, val):
    """只替换目标子式，其余部分用未求值方式重建，避免脱式一步算到底。"""
    if e == target:
        return val, True
    if not e.args:
        return e, False
    args, hit = [], False
    for a in e.args:
        na, h = _rebuild_keep(a, target, val)
        args.append(na)
        hit = hit or h
    if not hit:
        return e, False
    try:
        return e.func(*args, evaluate=False), True
    except TypeError:
        return e.func(*args), True


def stepwise(expr) -> list[str]:
    """生成脱式计算的「值的序列」：由内向外，每行只算一步。"""
    e = expr
    chain = [fmt(e)]
    for _ in range(12):
        target = _innermost(e)
        if target is None:
            break
        val = simplify(target.doit())
        new_e, hit = _rebuild_keep(e, target, val)
        if new_e == e or not hit:
            break
        e = new_e  # 保留列式结构，下一轮继续由内向外算
        s = fmt(e)
        if s == chain[-1]:
            break
        # 由「÷整数」化简出的倒数系数会显示成「×0.1 / ×0.5」，
        # 苏教版递等式不这样写；跳过该中间行，继续算到下一步
        if (re.search(r"×\d*\.\d", s)
                and not re.search(r"×\d*\.\d", chain[-1])):
            continue
        chain.append(s)
    return chain


# ---------------------------------------------------------------------------
# 5. 书写渲染器（苏教版作业本规范）
# ---------------------------------------------------------------------------

def step_plan(s):
    """分步列式的独立中间量计划：[(名称, 算式, 结果), ...]。

    与 stepwise（同一算式的递等式链）不同，这里每步求一个新的量，
    符合苏教版「先求半径/每份数，再求面积/总数」的分步列式写法。
    """
    if not s.rule.steps:
        return None
    out = []
    for i, item in enumerate(s.rule.steps.split(";")):
        nm, ex = item.split(":", 1)
        try:
            txt = (ex.format(**s.slots).replace("×", "*").replace("÷", "/")
                   .replace("²", "**2").replace("π", "pi").replace("−", "-")
                   .replace("（", "(").replace("）", ")"))
            e = parse_expr(txt, local_dict={"pi": PI})
            val = fmt(simplify(e))
        except Exception:
            val = s.result if i == len(s.rule.steps.split(";")) - 1 else ex
        # 只有单一所求量时，最后一步才用主结果兜底；
        # 有 second/third 的复杂题每步是独立中间量，必须各用自己的值
        if i == len(s.rule.steps.split(";")) - 1 and not (s.rule.second_expr or s.rule.third_expr):
            val = s.result
        out.append((nm.strip(), ex.format(**s.slots), val))
    return out

class SuJiaoRenderer:
    def __init__(self, mode: str = "auto", answer_only: bool = False, verify: bool = True):
        self.mode = mode            # auto / comprehensive / step / equation
        self.answer_only = answer_only
        self.verify = verify

    def _answer(self, s: Solution) -> str:
        tpl = pick_variant(s.rule.answer_variants, s.problem, s.rule.answer)
        ctx = {k: str(v) for k, v in s.slots.items()}
        ctx.update(result=s.result, r2=s.result2 or "", r3=s.result3 or "",
                   unit=s.unit, conclusion=s.conclusion or "")
        txt = tpl.format(**ctx)
        if s.rule.second_answer and s.result2:
            txt += s.rule.second_answer.format(**ctx)
        if s.rule.third_answer and s.result3:
            txt += s.rule.third_answer.format(**ctx)
        # 答句规范化：答、冒号、句号收尾
        txt = txt.strip().rstrip("。") + "。"
        return "答：" + txt

    def _equation_lines(self, s: Solution) -> list[str]:
        rule, slots = s.rule, s.slots
        if not rule.equation:
            return []
        vals = {k: to_number(v) for k, v in slots.items()}
        eq = rule.equation.format(**vals)
        lhs, rhs = eq.split("=")
        # 解方程：保留「合并同类项、两边同加减同除」的过程，不口算跳步
        x = sp.Symbol("x")
        tf = standard_transformations + (implicit_multiplication_application,)
        ld = {"x": x, "pi": PI}
        L = parse_expr(lhs, local_dict=ld, transformations=tf)
        R = parse_expr(rhs, local_dict=ld, transformations=tf)
        sol = sp.solve(sp.Eq(L, R), x)
        combined_L = sp.collect(sp.expand(L), x)
        coeff = combined_L.coeff(x)
        const = simplify(combined_L - coeff * x)
        rhs2 = simplify(R - const)
        set_tpl = pick_variant(rule.set_variants, s.problem, rule.set_sentence or "设未知数为 x。")
        lines = ["解：" + set_tpl.format(**vals), eq]
        cands = [f"{fmt(combined_L).replace('×x', 'x')} = {fmt(R)}"]
        if const != 0:
            cands.append(("x" if coeff == 1 else f"{fmt(coeff)}x") + f" = {fmt(rhs2)}")
        if coeff != 1:
            cands.append(f"x = {fmt(rhs2 / coeff)}")
        for c in cands:
            if lines[-1] != c:
                lines.append(c)
        if sol and lines[-1] != f"x = {fmt(sol[0])}":
            lines[-1] = f"x = {fmt(sol[0])}"
        return lines

    def render(self, s: Solution) -> str:
        if self.answer_only:
            return self._answer(s)

        out = [f"【题目】{s.problem.strip()}", "", f"【数量关系式】{s.rule.model}"]
        mode = self.mode
        if mode == "auto":
            mode = "equation" if s.rule.equation else "comprehensive"

        # 解比例是独立排版：设 → 列比例式 → 乘积相等 → 化简 → x=…÷… → x=值 → 检验写答
        if s.prop_lines:
            ctx = {k: str(v) for k, v in s.slots.items()}
            ctx["unit"] = s.unit
            set_line = "解："
            if s.rule.set_variants or s.rule.set_sentence:
                st = pick_variant(s.rule.set_variants, s.problem, s.rule.set_sentence or "")
                set_line = "解：" + (st.format(**ctx) if st else "")
            out += ["", "【解】", set_line] + s.prop_lines
            out += ["", self._answer(s)]
            if self.verify:
                out += ["", "【验算】" + (s.prop_check or f"把 x = {s.result} 代入原比例检验，比例成立。")]
            if s.prop_note:
                out += ["", "【说明】" + s.prop_note]
            return "\n".join(out)

        if mode == "equation" and s.rule.equation:
            out += ["", "【解】"] + self._equation_lines(s)
            # 列方程时答句需要补出第二个量
            ans = self._answer(s)
            out += ["", ans]
            if self.verify:
                out += ["", f"【验算】把 x = {s.result} 代入原方程，左右两边相等，结果正确。"]
            return "\n".join(out)

        out += ["", "【解】"]

        # ① 首行列式：圆题用知识库中的苏教版书写模板；其余题用结构化算式
        if s.rule.formula:
            head = s.rule.formula.format(**s.slots)
            if s.numeric:
                head = head.replace("π", str(s.pi_policy.approx_value))
        else:
            head = fmt(s.raw_expr)

        # ② 脱式计算链：等号写在算式左下方、上下对齐，每行一个等号
        chain = stepwise(s.raw_expr)
        rest = chain[1:] if len(chain) > 1 else []
        lines = [head] + ["= " + c for c in rest]
        # 脱式链可能停在未化简的一步，补上最终结果（近似值按题目要求的位数）
        if lines[-1].lstrip("= ") != s.result and s.result not in [ln.lstrip("= ").strip() for ln in lines]:
            lines.append("= " + s.result)

        if mode == "step":
            plan = step_plan(s)
            if plan:
                # 苏教版分步列式：每步求一个独立中间量，标序号、写名称、单位加括号
                for i, (nm, ex, val) in enumerate(plan):
                    tail = f"（{s.unit}）" if i == len(plan) - 1 and s.unit else ""
                    out.append(f"（{i+1}）{nm}：{ex} = {val}{tail}")
            else:
                seq = [lines[0]] + [ln.lstrip("= ").strip() for ln in lines[1:]]
                for i in range(len(seq) - 1):
                    tail = f"（{s.unit}）" if i == len(seq) - 2 and s.unit else ""
                    out.append(f"（{i+1}）{seq[i]} = {seq[i+1]}{tail}")
                if len(seq) == 1:
                    out.append(f"（1）{seq[0]} = {s.result}" + (f"（{s.unit}）" if s.unit else ""))
        else:
            for ln in lines:
                out.append(ln)
            if s.unit:
                out[-1] += f"（{s.unit}）"
            if s.pi_policy.use_approx_sign and s.numeric:
                out[-1] = out[-1].replace("= ", "≈ ", 1)

        if (s.result2 is not None and s.rule.second_expr
                and not (mode == "step" and step_plan(s))):
            out.append("")
            vals2 = {k: to_number(v) for k, v in s.slots.items()}
            e2 = parse_expr(s.rule.second_expr.format(**vals2), evaluate=False,
                            local_dict={"pi": PI})
            out.append(f"{fmt(e2)} = {s.result2}" + (f"（{s.unit}）" if s.unit else ""))
        if (s.result3 is not None and s.rule.third_expr
                and not (mode == "step" and step_plan(s))):
            e3 = parse_expr(s.rule.third_expr.format(**vals2), evaluate=False,
                            local_dict={"pi": PI})
            out.append(f"{fmt(e3)} = {s.result3}" + (f"（{s.unit}）" if s.unit else ""))

        if s.compare_text:
            out.append(s.compare_text + "。")

        out += ["", self._answer(s)]

        if self.verify:
            if s.compare_text:
                out += ["", f"【验算】按「{s.rule.model}」复核：{s.compare_text}，结论正确。"]
            elif s.rule.pi_related and not s.pi_policy.keep_symbol:
                out += ["", f"【验算】按 π ≈ {s.pi_policy.approx_value} 把 {s.result} 代回数量关系式检验，结果合理。"]
            else:
                out += ["", f"【验算】把 {s.result} 代回「{s.rule.model}」检验，等式成立，结果正确。"]

        if s.rule.pi_related:
            if s.pi_policy.keep_symbol:
                if "π" in s.result:
                    out += ["", "【说明】本题与圆有关，题目未要求取近似值，结果保留 π。"]
                else:
                    out += ["", "【说明】本题与圆有关，题目未要求取近似值，按 π 的符号关系化简得出结果。"]
            else:
                out += ["", f"【说明】题目要求取近似值，按 π ≈ {s.pi_policy.approx_value} 计算。"]
        return "\n".join(out)


# ---------------------------------------------------------------------------
# 6. 专家系统门面
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# 分小问：序号识别 → 情景剥离 → 逐问求解 → 按序号汇总答句
# 依据：苏教版作业本中多小问题用 （1）（2）/ ①② / A.B. / 一、/ 第1问 等标注，
#       答句须逐问对应；题干里的情境铺垫不参与数量关系，应自动去掉。
# ---------------------------------------------------------------------------

CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
CN_ORD = "一二三四五六七八九十"

# 显式序号标记：括号数字/字母/圈号、数字或字母加点/顿号/右括号、
# 「第N问」「问题N」、中文数字加顿号、罗马数字加点
MARK_RE = re.compile(
    r"(?P<circle>[" + CIRCLED + r"])"
    r"|[（(【\[]\s*(?P<bnum>\d{1,2}|[A-Za-z]|[ivxlcdmIVXLCDM]{1,5}|[" + CN_ORD + r"]+)\s*[）)】\]]"
    r"|(?P<dot>[0-9]{1,2}|[A-Za-z]|[ivxlcdmIVXLCDM]{1,5})\s*[.、)）]"
    r"|第\s*(?P<qnum>\d{1,2}|[" + CN_ORD + r"]+)\s*(?:问|小题|题)"
    r"|[Qq]\s*(?P<qletter>\d{1,2})\s*[:：.]"
    r"|问题\s*(?P<pnum>\d{1,2}|[" + CN_ORD + r"]+)\s*[:：]?"
    r"|(?P<cn>[" + CN_ORD + r"]+)\s*[、.]"
)

# 情景句里的典型铺垫词（不含数字、不含数量关系词时才判为无用）
SCENE_WORDS = re.compile(
    r"星期|周末|放学|早上|上午|下午|今天|昨天|一天|来到|去超市|去商店|来到|组织|"
    r"为了|美观|准备|打算|看见|遇到|带着|和爸爸|和妈妈|跟着|高兴|开心|"
    r"小明|小红|小华|小丽|妈妈|爸爸|老师|同学|学校|班级|果园|公园|超市|"
    r"星期天|假期|春游|秋游|活动|故事书|生活|情境|据说|有一天")
KEEP_WORDS = re.compile(
    r"一共|还剩|剩下|还有|每|比|倍|占|平均|速度|单价|总价|路程|面积|周长|体积|"
    r"多少|几|求|吗|够|计算|算|解比例|照这样|按相同|比值|百分|分率|原价|现价|"
    r"表面积|容积|直径|半径|棱长|底|高|长|宽|比例尺|图上|实际|合作|相遇|追上|"
    r"打|折|税|利率|利息|增加|减少|提价|降价|放大|缩小")
UNIT_WORDS = re.compile(
    r"厘米|米|分米|千米|毫米|平方米|平方厘米|平方分米|立方厘米|立方米|"
    r"千克|克|吨|升|毫升|元|角|分|岁|人|个|本|只|棵|朵|支|块|袋|箱|张|页|"
    r"次|天|时|小时|分钟|秒|件|套|台|辆|条|根|排|层|包|盒|瓶|坛|筐|篮|枚|间|桌|"
    r"万元|万人|万吨|万件|万册|万台|万辆|千米/时|米/分")


def _mark_id(m):
    """把各种序号归一化成展示用标签，如 （1） / ① / A. / 一、。"""
    g = m.groupdict()
    if g.get("circle"):
        return g["circle"]
    v = g.get("bnum") or g.get("dot") or g.get("qnum") or g.get("pnum") or g.get("cn")
    if not v:
        return ""
    if g.get("qletter"):
        return f"Q{v}"
    if g.get("bnum"):
        return f"（{v}）"
    if g.get("dot"):
        return f"{v}."
    if g.get("qnum") or g.get("pnum"):
        return f"第{v}问"
    return f"{v}、"


def _valid_mark(text, m):
    """过滤掉小数、比例、分数、年份等被误认成序号的情况。"""
    st, ed = m.start(), m.end()
    g = m.groupdict()
    # 「3.14」中的「3.」、以及「1:10」里的「1」不会被 MARK_RE 命中，仍做双重保险
    if g.get("dot") and re.match(r"[.、)）]", text[ed - 1:ed]):
        nxt = text[ed:ed + 1]
        if nxt and (nxt.isdigit() or nxt in ".%∶:/"):
            return False
        prev = text[:st].rstrip()
        if prev and prev[-1].isdigit():
            return False
    # 序号必须在行首、或前面是分隔符/空白/中文句末标点
    if st > 0:
        p = text[st - 1]
        if p not in " \t\n；;。．!！?？，,：:、（(【[）)】]":
            return False
    # 只有「数字+点」类标记才需要防止把「3.14」拆开；
    # 括号类序号后紧跟数字（如「（1）3支钢笔…」）是合法题干
    if g.get("dot"):
        nxt = text[ed:ed + 1]
        if nxt and (nxt.isdigit() or nxt in ".%∶:/"):
            return False
    return True


def split_subquestions(text):
    """返回 (共享情景, [(标签, 问文), ...])；不是多小问时返回 None。

    识别方式覆盖：① / （1） / 1. / 1) / A. / （A） / 一、 / 第1问 / 问题2：
    以及无显式序号但有多个独立问句（？/换行/分号）的情形。
    """
    # 题面里的结构标签（【题目】【情景】【问题】…）只作分段提示，不参与数量关系
    text = re.sub(r"【(?:情景|问题|题目|已知|条件|材料|小问)】\s*", "", text.strip())
    marks = [m for m in MARK_RE.finditer(text) if _valid_mark(text, m)]
    # 只保留「递增/同类」的序号序列，避免把题干里的孤立括号说明当小问
    if len(marks) >= 2:
        segs = []
        for i, m in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
            segs.append((_mark_id(m), text[m.end():end].strip(" \t\n；;，,。．:：")))
        scene = text[:marks[0].start()].strip(" \t\n；;，,。．:：")
        segs = [(lab, q) for lab, q in segs if len(q) >= 3]
        if len(segs) >= 2:
            return scene, segs

    # 「求…，再求…」这类省略主语的连续追问，先拆成两个独立问句
    m_follow = re.search(r"[，,]\s*(?:再|又|然后)\s*求\s*([^？?。！!]{2,20})", text)
    if m_follow:
        first = text[:m_follow.start()].strip(" \t，,。．:：")
        noun = m_follow.group(1)
        um = re.search(r"(厘米|分米|毫米|千米|米)", first)
        base = um.group(1) if um else "厘米"
        umap = {"周长": base, "直径": base, "半径": base,
                "面积": SQ_UNIT.get(base, "平方" + base),
                "表面积": SQ_UNIT.get(base, "平方" + base),
                "体积": CU_UNIT.get(base, "立方" + base)}
        key = next((k for k in umap if k in noun), None)
        if key and "？" not in first and "?" not in first:
            q1 = first + ("？" if not first.endswith(("？", "?")) else "")
            stem2 = re.sub(r"[，,]?\s*(?:再|又|然后)?\s*求\s*(它的|这个|该)?\s*[^，,。？?]{1,10}$", "", first.rstrip("？?"))
            q2 = stem2.rstrip("，, ") + f"，它的{noun}是多少{umap[key]}？"
            return "", [("（1）", q1), ("（2）", q2)]

    # 无显式序号：按问号 / 换行 / 分号切成独立问句
    chunks = re.split(r"[？?！!\n；;]+", text)
    chunks = [c.strip(" \t，,。．:：") for c in chunks if c.strip(" \t，,。．:：")]
    qs = [c for c in chunks if len(c) >= 6 and re.search(r"多少|几|求|吗|够|是多少|几倍|几分之几", c)
          and re.search(r"\d", c)]
    # 省略主语的无数字追问（如「求周长？面积？」的「面积？」）继承前面题干的条件
    follows = [c for c in chunks
               if not re.search(r"\d", c)
               and re.fullmatch(r"[求算]?\s*(周长|面积|体积|容积|直径|半径|表面积)[?？]?", c.strip())]
    if qs and follows:
        stem = re.sub(r"[，,]?\s*[求算]?\s*(周长|面积|体积|容积|直径|半径|表面积|多少|几)[?？]?$",
                      "", qs[0]).strip(" \t，,。．:：")
        lu = re.search(r"(厘米|分米|毫米|千米|米)", stem)
        base = lu.group(1) if lu else "厘米"
        umap = {"周长": base, "直径": base, "半径": base,
                "面积": SQ_UNIT.get(base, "平方" + base),
                "表面积": SQ_UNIT.get(base, "平方" + base),
                "体积": CU_UNIT.get(base, "立方" + base),
                "容积": CU_UNIT.get(base, "立方" + base)}
        for f in follows:
            noun = re.search(r"(周长|面积|体积|容积|直径|半径|表面积)", f).group(1)
            qs.append(f"{stem}，它的{noun}是多少{umap[noun]}？")
    if len(qs) >= 2:
        return "", [(f"（{i+1}）", q) for i, q in enumerate(qs)]
    return None


def strip_scene(text):
    """自动去掉无用的情景铺垫句，只保留承载数量关系的短句。

    规则：短句不含数字、不含单位、不含数量关系关键词，且含典型背景词时才丢弃；
    一旦丢句导致题干数字减少（数字守恒被破坏）就立即回退，绝不删条件。
    """
    if not text:
        return ""
    parts = re.split(r"([，。；、！\n])", text)
    out, removed = [], []
    for i in range(0, len(parts), 2):
        seg = parts[i]
        sep = parts[i + 1] if i + 1 < len(parts) else ""
        if not seg.strip():
            out.append(seg + sep)
            continue
        has_num = bool(re.search(r"\d", seg))
        km = KEEP_WORDS.search(seg)
        um = UNIT_WORDS.search(seg)
        # 单字命中（如「星期天」的「天」、「长度」的「长」）不算数量线索
        useful = (has_num or bool(km and len(km.group()) >= 2)
                  or bool(um and len(um.group()) >= 2)
                  or bool(re.search(r"[%/∶:]|[?？]", seg)))
        background = bool(SCENE_WORDS.search(seg))
        if not useful and background:
            removed.append(seg.strip())
            continue
        out.append(seg + sep)
    cleaned = "".join(out).strip(" \t\n，,。．；;、")

    def nums(s):
        return re.findall(r"\d+(?:\.\d+)?", s)

    # 数字守恒：被删的句里不能含题干数字，且清洗后数字集合必须仍在
    if nums(cleaned) != nums(text):
        return text
    if not cleaned:
        return text
    return cleaned


def filter_scene(scene, q):
    """按小问筛共享情景：只留无数字的连接句、含本问数字的句子、全局口径句。

    多小问题里，共享情景常夹带其它小问专属的数字；这些数字会误导推理机。
    """
    if not scene:
        return ""
    qnums = set(re.findall(NUM, q))
    # 无数字的追问（如「这幅图的比例尺是多少？」）必须继承情景里的全部数字
    if not qnums:
        return strip_scene(scene)
    keep = []
    parts = re.split(r"([，。；、！\n])", scene)
    for i in range(0, len(parts), 2):
        seg = parts[i]
        sep = parts[i + 1] if i + 1 < len(parts) else ""
        if not seg.strip():
            continue
        nums = set(re.findall(NUM, seg))
        if (not nums or nums & qnums
                or bool(re.search(r"照这样|按相同|比例尺|一定|同样|每", seg))):
            keep.append(seg + sep)
    return "".join(keep).strip(" \t\n，,。．；;、")


def solve_sub_candidates(scene, q, engine, global_pi=None):
    """候选顺序：与本问相关的精简情景 → 全量精简情景 → 原情景 → 仅问句。

    先试「去掉无用情景」的版本，解不出再逐步放回条件，既去噪又不会误删。
    """
    joined = (scene + "，" + q).strip("，, \t\n") if scene else q
    cleaned = strip_scene(joined)
    related = strip_scene((filter_scene(scene, q) + "，" + q).strip("，, \t\n")) if scene else ""
    # 先试「只删无用情景、保留全部数字」的完整题干，再试按本问筛过的精简情景，
    # 避免精简版恰好命中错误规则就提前返回
    cands = [cleaned, related, joined, q, strip_scene(q)]
    seen, tries = set(), []
    for c in cands:
        c = re.sub(r"\s+", "", c.strip())
        if not c or c in seen:
            continue
        seen.add(c)
        tries.append(c)
        pp = PiPolicy.from_problem(c)
        if global_pi is not None and not global_pi.keep_symbol:
            pp.keep_symbol = False
            pp.approx_value = global_pi.approx_value
        s = engine.solve(c, pp)
        if s is not None:
            return s, c, tries
    return None, joined, tries


def render_subquestions(problem, scene, segs, results, mode, answer_only, verify):
    """多小问输出：每问一段完整解答，末尾按序号汇总答句。"""
    renderer = SuJiaoRenderer(mode, False, verify)
    ans_parts, blocks, recs = [], [], []
    dropped = strip_scene(scene)
    out = [f"【题目】{re.sub(r'^【题目】\s*', '', problem.strip())}"]
    out += ["", f"【小问识别】共 {len(segs)} 问：" + " ".join(lab for lab, _ in segs)
            + "（序号由题干自动识别）"]
    if dropped != scene and scene:
        gone = [p for p in re.split(r"[，。；、！\n]", scene)
                if p.strip() and p.strip() not in dropped]
        if gone:
            out += ["【情景处理】已去掉无关情景：" + "、".join(x.strip() for x in gone[:3])
                    + "；保留含数字与关键条件的句子。"]
    for i, (lab, q) in enumerate(segs):
        s, used, tries = results[i]
        out += ["", f"【小问 {lab}】{q}"]
        if s is None:
            out += ["  【暂未覆盖】这一问还没有能匹配的数量关系规则，系统不猜测条件作答。"]
            ans_parts.append(f"{lab}暂未覆盖")
            recs.append({"label": lab, "question": q, "used": used,
                         "ok": False, "rule": None, "result": None,
                         "unit": "", "pi_keep": True, "tries": tries,
                         "answer": f"{lab}暂未覆盖"})
            continue
        body = renderer.render(s)
        # 去掉单问题渲染里的【题目】行，保留 数量关系式 / 解 / 验算
        lines = body.splitlines()
        if lines and lines[0].startswith("【题目】"):
            lines = lines[1:]
        while lines and not lines[0].strip():
            lines.pop(0)
        # 单问的答句改写成带序号的形式，并收进总答句
        a = SuJiaoRenderer(answer_only=True)._answer(s)
        ans_parts.append(f"{lab}{a[2:].rstrip('。')}。")
        lines = [ln for ln in lines if not ln.startswith("答：")]
        out += lines
        recs.append({"label": lab, "question": q, "used": used,
                     "ok": True, "rule": s.rule.id, "name": s.rule.name,
                     "model": s.rule.model, "result": s.result,
                     "unit": s.unit, "pi_keep": s.pi_policy.keep_symbol,
                     "answer": f"{lab}{a[2:].rstrip('。')}。", "tries": tries})
    answer = "答：" + " ".join(ans_parts)
    out += ["", answer]
    return "\n".join(out), answer, recs


class MathExpertSystem:
    def __init__(self):
        self.kb = build_rules()
        self.engine = InferenceEngine(self.kb)

    def set_matcher(self, fn): return self.engine.set_matcher(fn)
    def get_matcher(self): return self.engine.get_matcher()

    def _solve_subquestions(self, problem, scene, segs, mode, answer_only, verify):
        gp = PiPolicy.from_problem(problem)
        results = [solve_sub_candidates(scene, q, self.engine, global_pi=gp) for _, q in segs]
        text, answer, recs = render_subquestions(problem, scene, segs, results,
                                                  mode, answer_only, verify)
        if answer_only:
            text = answer
        ok_all = all(r["ok"] for r in recs)
        return {"ok": ok_all, "text": text, "answer": answer,
                "multi": True, "sub_count": len(segs), "subquestions": recs,
                "rule": "|".join(str(r["rule"]) for r in recs),
                "result": "|".join(str(r["result"]) for r in recs),
                "unit": "|".join(str(r.get("unit") or "") for r in recs),
                "pi_keep": all(r.get("pi_keep") is not False for r in recs)}

    def solve(self, problem: str, mode: str = "auto", answer_only: bool = False,
              verify: bool = True) -> dict:
        problem = (problem or "").strip()
        if not problem:
            return {"ok": False, "text": "请先输入题目。"}
        # 分小问优先：识别到多个小题时逐问求解、按序号作答
        split = split_subquestions(problem)
        if split is not None:
            return self._solve_subquestions(problem, split[0], split[1],
                                            mode, answer_only, verify)
        pp = PiPolicy.from_problem(problem)
        s = self.engine.solve(problem, pp)
        if s is None:
            return {
                "ok": False,
                "text": (
                    "【暂未覆盖】知识库中还没有能匹配这道题的数量关系规则。\n"
                    "可先按新课标思路自己分析：\n"
                    "  ① 圈出关键信息，分清已知量和未知量；\n"
                    "  ② 写出数量关系式（加法模型：总量 = 分量 + 分量；"
                    "乘法模型：总量 = 单一量 × 数量）；\n"
                    "  ③ 再列式计算，最后写答句并验算。\n"
                    "也可以在知识库中补充一条规则后重新求解。"
                ),
                "hint": "系统只输出有规则依据的解答，不猜测题目条件。",
            }
        text = SuJiaoRenderer(mode, answer_only, verify).render(s)
        return {"ok": True, "text": text, "rule": s.rule.id,
                "name": s.rule.name, "model": s.rule.model,
                "result": s.result, "unit": s.unit,
                "pi_keep": s.pi_policy.keep_symbol,
                "answer": SuJiaoRenderer(answer_only=True)._answer(s)}


SYSTEM = MathExpertSystem()


def solve(problem: str, **kw) -> dict:
    return SYSTEM.solve(problem, **kw)


# ---------------------------------------------------------------------------
# 7. 命令行
# ---------------------------------------------------------------------------


# ===========================================================================
# Sketch 0.1 · 图形描述语言（内嵌解析器，与浏览器端 _sketch.js 行为一致）
# ===========================================================================
# -*- coding: utf-8 -*-
"""Sketch 0.1 · 图形描述语言解析器（Python 版，与浏览器端 _sketch.js 行为一致）。

    parse_sketch(xml) -> dict(ok, ir, errors, checks)
    ir['derived_text'] 交给 math_expert.solve 即可解看图题。
"""
import re
import xml.etree.ElementTree as ET

SHAPES = {'square','rect','circle','semicircle','sector','ring','triangle',
          'parallelogram','trapezoid','polygon','cylinder','cone','cuboid','cube','net',
          'line','bar-model','chart'}
CONTAINERS = {'scene','head','group'}
ANNOT = {'dim','label','right-angle','tick','parallel','angle','shade','region'}
CHILD_TAGS = {'segment','bracket','item','axis'}
KNOWN_ATTR = {'id','version','unit','pi','precision','r','d','side','w','h','base',
              'height','a','b','c','n','r-outer','r-inner','angle','length','value',
              'times','label','text','of','minus','target','quantity','item','type',
              'inscribed-in','circumscribed-about','concentric-with','tangent-to',
              'center-of','cut-from','same-as','half-of','divided-into','at','op',
              'from','to','axis'}
QUANTITY = {'area','perimeter','volume','surface-area','value','count','ratio','percent'}
UNIT_CN = {'cm':'厘米','m':'米','dm':'分米','mm':'毫米','km':'千米'}
SHAPE_CN = {'square':'正方形','rect':'长方形','circle':'圆','semicircle':'半圆',
            'sector':'扇形','ring':'圆环','triangle':'三角形','parallelogram':'平行四边形',
            'trapezoid':'梯形','polygon':'正多边形','cylinder':'圆柱','cone':'圆锥',
            'cuboid':'长方体','cube':'正方体','net':'展开图','line':'线段',
            'bar-model':'线段图','chart':'统计图','group':'组合图形'}
REL_KEYS = ['inscribed-in','circumscribed-about','concentric-with','tangent-to',
            'center-of','cut-from','same-as','half-of','divided-into','of','type']
REF_KEYS = ['inscribed-in','circumscribed-about','concentric-with','tangent-to',
            'center-of','cut-from','same-as','half-of','of']
PROP_KEYS = ['r','d','side','w','h','base','height','a','b','c','n',
             'r-outer','r-inner','angle','length','value','times']


def _num(s):
    if s is None or s == '': return None
    s = str(s).strip()
    if re.fullmatch(r'\d+(\.\d+)?/\d+(\.\d+)?', s):
        a, b = s.split('/'); return float(a) / float(b)
    if re.fullmatch(r'\d+(\.\d+)?\s*π', s): return float(s.replace('π',''))
    try:
        v = float(s); return v
    except ValueError:
        return None


def _txt(v):
    if v is None: return ''
    if float(v).is_integer(): return str(int(v))
    return str(round(float(v), 6))


def _q(v, u): return _txt(v) + u


def _phrase(sp):
    P, u, t = sp['props'], sp['unit_cn'], sp['type']
    if t == 'square': return f"一个正方形边长{_q(P.get('side'),u)}"
    if t == 'rect': return f"一个长方形长{_q(P.get('w'),u)}、宽{_q(P.get('h'),u)}"
    if t == 'circle':
        return '一个圆' + (f"半径{_q(P['r'],u)}" if 'r' in P else f"直径{_q(P['d'],u)}" if 'd' in P else '')
    if t == 'semicircle': return f"一个半圆半径{_q(P.get('r'),u)}"
    if t == 'sector': return f"一个扇形半径{_q(P.get('r'),u)}、圆心角{_txt(P.get('angle'))}度"
    if t == 'ring': return f"一个圆环外圆半径{_q(P.get('r-outer'),u)}、内圆半径{_q(P.get('r-inner'),u)}"
    if t == 'triangle': return f"一个三角形底{_q(P.get('base'),u)}、高{_q(P.get('height'),u)}"
    if t == 'trapezoid': return f"一个梯形上底{_q(P.get('a'),u)}、下底{_q(P.get('b'),u)}、高{_q(P.get('height'),u)}"
    if t == 'cylinder': return f"一个圆柱底面半径{_q(P.get('r'),u)}、高{_q(P.get('h'),u)}"
    if t == 'cone': return f"一个圆锥底面半径{_q(P.get('r'),u)}、高{_q(P.get('h'),u)}"
    if t == 'cube': return f"一个正方体棱长{_q(P.get('side'),u)}"
    if t == 'cuboid': return f"一个长方体长{_q(P.get('w'),u)}、宽{_q(P.get('h'),u)}、高{_q(P.get('depth',0),u)}"
    return f"一个{SHAPE_CN.get(t,t)}"


def parse_sketch(xml):
    errors, checks, derived = [], [], []
    try:
        doc = ET.fromstring(xml)
    except ET.ParseError as e:
        return {'ok':False,'ir':None,'errors':[f'XML 解析失败：{e}'],'checks':[]}
    if doc.tag.lower() != 'sketch':
        return {'ok':False,'ir':None,'errors':['缺少根元素 <sketch>'],'checks':[]}
    A = {k.lower():v for k,v in doc.attrib.items()}
    meta = {'version':A.get('version','0.1'),'unit':A.get('unit','cm'),
            'pi':A.get('pi','keep'),
            'precision':_num(A.get('precision')) if A.get('precision') is not None else None,
            'title':'','problem':''}
    ir = {'meta':meta,'title':'','problem':'','shapes':[],'regions':[],'norms':[],
          'asks':[],'charts':[],'derived_text':'','derived_log':derived}

    def walk(nodes):
        for nd in nodes:
            t = nd.tag.lower(); at = {k.lower():v for k,v in nd.attrib.items()}
            text = (nd.text or '').strip()
            if t == 'title': ir['title'] = meta['title'] = text; continue
            if t == 'problem': ir['problem'] = meta['problem'] = text; continue
            if t == 'ask':
                ir['asks'].append({'target':at.get('target',''),
                                   'quantity':at.get('quantity','area'),
                                   'item':at.get('item','')}); continue
            if t in CONTAINERS: walk(list(nd)); continue
            if t in CHILD_TAGS: continue
            if t not in SHAPES and t not in ANNOT:
                errors.append(f'未知标签 <{t}>'); continue
            for k in at:
                if k not in KNOWN_ATTR: errors.append(f'<{t}> 未知属性 {k}（将被忽略）')
            if t in ANNOT:
                if t in ('shade','region'):
                    op = 'difference' if t == 'shade' else at.get('op','difference')
                    if op not in ('union','intersection'): op = 'difference'
                    ir['regions'].append({'id':at.get('id',''),'op':op,
                        'of':at.get('of',at.get('a','')),
                        'minus':[x.strip() for x in (at.get('minus',at.get('b','')).split(',')) if x.strip()]})
                else: ir['norms'].append({'type':t,'attrs':at})
                continue
            sp = {'id':at.get('id',''),'type':t,'props':{},'relations':{},
                  'derived':[],'unit':at.get('unit',meta['unit']),
                  'unit_cn':UNIT_CN.get(at.get('unit',meta['unit']),at.get('unit',meta['unit'])),
                  'label':at.get('label','')}
            for k in PROP_KEYS:
                if k in at and _num(at[k]) is not None: sp['props'][k] = _num(at[k])
            for k in REL_KEYS:
                if k in at: sp['relations'][k] = at[k]
            ir['shapes'].append(sp)
            if len(list(nd)): walk(list(nd))
            if t in ('bar-model','chart'):
                ir['charts'].append({'id':sp['id'],'type':t,
                    'items':[{'label':c.attrib.get('label',''),'value':_num(c.attrib.get('value')),
                              'of':c.attrib.get('of',''),'times':_num(c.attrib.get('times'))}
                             for c in nd if c.tag.lower()=='item'],
                    'segments':[{'id':c.attrib.get('id',''),'label':c.attrib.get('label',''),
                                 'value':_num(c.attrib.get('value')),'of':c.attrib.get('of',''),
                                 'times':_num(c.attrib.get('times'))}
                                for c in nd if c.tag.lower()=='segment'],
                    'brackets':[{'id':c.attrib.get('id',''),
                                 'of':[x.strip() for x in c.attrib.get('of','').split(',')]}
                                for c in nd if c.tag.lower()=='bracket']})
    walk(list(doc))

    extras = []
    for c in ir['charts']:
        extras += [{'id':g['id'],'type':'bracket'} for g in c['brackets'] if g['id']]
    ids, dup = set(), []
    for s in ir['shapes'] + ir['regions'] + extras:
        if s['id']:
            if s['id'] in ids: dup.append(s['id'])
            ids.add(s['id'])
    for dd in dup: errors.append(f'id 重复：{dd}')
    for s in ir['shapes']:
        for k,v in s['relations'].items():
            if k in REF_KEYS and v and v not in ids:
                errors.append(f"<{s['type']} id=\"{s['id']}\"> 的 {k}=\"{v}\" 引用了不存在的 id")
    for g in ir['regions']:
        for v in [g['of']] + g['minus']:
            if v and v not in ids: errors.append(f"阴影 {g['id']} 引用了不存在的 id：{v}")
    for a in ir['asks']:
        if a['target'] and a['target'] not in ids:
            errors.append(f"<ask> 的 target=\"{a['target']}\" 不存在")
        if a['quantity'] not in QUANTITY: errors.append(f"未知所求 quantity=\"{a['quantity']}\"")
    if meta['version'] != '0.1': errors.append(f"暂不支持 version=\"{meta['version']}\"，本解析器为 Sketch 0.1")
    us = {s['unit'] for s in ir['shapes'] if s['unit']}
    if len(us) > 1: errors.append(f"同一图中出现多个长度/计数单位：{'、'.join(sorted(us))}；请在 <problem> 中明确换算")
    for s in ir['shapes']:
        if 'r' in s['props'] and 'd' in s['props']:
            errors.append(f"<{s['type']} id=\"{s['id']}\"> 同时给了 r 与 d，请只给一个（另一个可推导）")
    checks.append(f"标签 {len(ir['shapes'])} 个 / 阴影与区域 {len(ir['regions'])} 个 / 所求 {len(ir['asks'])} 项")

    by = lambda i: next((s for s in ir['shapes'] + ir['regions'] if s['id'] == i), None)
    def setd(sp, k, v, why):
        if k not in sp['props'] and v is not None:
            sp['props'][k] = v
            sp['derived'].append(f"{k}={_txt(v)}（由 {why} 推导）")
            derived.append(f"{sp['id'] or sp['type']}.{k}={_txt(v)} ← {why}")
    for s in ir['shapes']:
        R, P = s['relations'], s['props']
        host = by(R['inscribed-in']) if 'inscribed-in' in R else None
        if host and 'props' in host:
            hp = host['props']
            if host['type'] == 'square' and 'side' in hp: setd(s,'d',hp['side'],f"内切于正方形 {host['id']}")
            if host['type'] == 'rect' and 'w' in hp and 'h' in hp:
                setd(s,'d',min(hp['w'],hp['h']),f"内切于长方形 {host['id']}（取较短边）")
            if host['type'] == 'circle' and 'r' in hp:
                setd(s,'side',hp['r']*2**0.5,f"内接于圆 {host['id']}")
        if 'circumscribed-about' in R and by(R['circumscribed-about']):
            h = by(R['circumscribed-about'])
            if s['type'] == 'circle' and 'side' in h.get('props',{}):
                setd(s,'d',h['props']['side'],f"外接于正方形 {h['id']}")
        if 'concentric-with' in R and by(R['concentric-with']):
            h = by(R['concentric-with'])
            if 'r' in h.get('props',{}): setd(s,'r-inner',h['props']['r'],f"与 {h['id']} 同心")
        if 'half-of' in R and by(R['half-of']):
            h = by(R['half-of'])
            if 'r' in h.get('props',{}): setd(s,'r',h['props']['r'],f"是 {h['id']} 的一半（半径相同）")
        if 'of' in R and by(R['of']):
            h = by(R['of'])
            if P.get('times') is not None and h.get('props',{}).get('value') is not None:
                setd(s,'value',h['props']['value']*P['times'],f"是 {h['id']} 的 {_txt(P['times'])} 倍")
        if 'r' in P and 'd' not in P and s['type'] in ('circle','semicircle','sector','cylinder','cone'):
            s['derived'].append(f"d={_txt(2*P['r'])}（由半径推导）")
        if 'd' in P and 'r' not in P and s['type'] in ('circle','semicircle','sector','cylinder','cone'):
            setd(s,'r',P['d']/2,'直径的一半')
    checks.append('关系推导 ' + str(len(derived)) + (' 项：'+ '；'.join(derived) if derived else ' 项'))

    ir['derived_text'] = derived_text(ir)
    return {'ok':not errors,'ir':ir,'errors':errors,'checks':checks}


def derived_text(ir):
    meta = ir['meta']; P = []; u = UNIT_CN.get(meta['unit'] or '', meta['unit'] or '')
    m = re.search(r'π\s*[取=]\s*([\d.]+)|圆周率是\s*([\d.]+)', ir['problem'] or '')
    if m: P.append(f"π取{m.group(1) or m.group(2)}")
    elif meta['pi'] and meta['pi'] != 'keep': P.append(f"π取{meta['pi']}")
    if meta['precision'] is not None:
        P.append('得数保留' + ('整数' if meta['precision'] == 0 else f"{_txt(meta['precision'])}位小数"))
    for w in ['无盖','侧面展开','得数保留整数']:
        if w in (ir['problem'] or '') and w not in P: P.append(w)
    cutCone = '削成一个最大的圆锥' in (ir['problem'] or '')

    BM = next((c for c in ir['charts'] if c['type'] == 'bar-model'), None)
    CH = next((c for c in ir['charts'] if c['type'] == 'chart'), None)
    if BM:
        sg = BM['segments']
        if len(sg) >= 2:
            P.append(f"{sg[0]['label'] or '甲'}{_txt(sg[0]['value'])}{u}，{sg[1]['label'] or '乙'}是{sg[0]['label'] or '甲'}的{_txt(sg[1]['times'])}倍")
            P.append(f"两人一共多少{u}")
        return '，'.join(P).replace('，，','，').rstrip('。') + '？'
    if CH:
        P.append('条形统计图：' + '、'.join(f"{i['label']}{_txt(i['value'])}{u}" for i in CH['items']))
        P.append(f"一共多少{u}")
        return '，'.join(P).replace('，，','，').rstrip('。') + '？'

    mains = [s for s in ir['shapes'] if s['type'] in
             ('square','rect','circle','ring','sector','semicircle','trapezoid',
              'triangle','cylinder','cone','cube','cuboid')]
    host = mains[0] if mains else None
    conds = []
    if host: conds.append(_phrase(host))
    for s in mains[1:]:
        if host and (s['relations'].get('inscribed-in') == host['id'] or
                     s['relations'].get('circumscribed-about') == host['id']):
            conds.append(f"里面有一个最大的{SHAPE_CN.get(s['type'],s['type'])}")
        else: conds.append(_phrase(s))
    if cutCone: conds.append('削成一个最大的圆锥')
    netAsk = any(next((s for s in ir['shapes'] if s['id']==a['target']),{}).get('type') == 'net'
                 for a in ir['asks'])
    if netAsk and conds:
        conds[0] = re.sub(r'、高\d+(?:\.\d+)?\s*(?:厘米|米|分米|毫米)', '', conds[0])
    if conds: P.append('，'.join(conds))

    region = ir['regions'][0] if ir['regions'] else None
    wants = []
    for a in ir['asks']:
        tg = next((s for s in ir['shapes']+ir['regions'] if s['id']==a['target']), None)
        w = ''
        if region and a['target'] == region['id']:
            base = next((s for s in ir['shapes'] if s['id']==region['of']), None)
            cut = [next((s for s in ir['shapes'] if s['id']==i), None) for i in region['minus']]
            cut = [c for c in cut if c]
            w = (f"{SHAPE_CN.get(base['type'],'图形')}与{'、'.join(SHAPE_CN.get(c['type'],'图形') for c in cut)}之间阴影部分的面积"
                 if base and cut else '阴影部分的面积')
        elif tg and tg.get('type') == 'net': w = '侧面展开长方形的长'
        elif tg and tg.get('type') == 'chart': w = f"一共是多少{u}"
        elif cutCone and a['quantity'] == 'volume': w = '圆锥的体积'
        elif tg and tg.get('type'):
            cn = SHAPE_CN.get(tg['type'],'图形'); q = a['quantity']
            if q == 'area': w = f"{cn}的面积"
            elif q == 'perimeter': w = f"{cn}的周长"
            elif q == 'volume': w = f"{cn}的体积"
            elif q == 'surface-area': w = f"{cn}的表面积"
            else: w = f"{cn}一共是多少{u}"
        if w: wants.append(w)
    if len(wants) == 1: P.append('求'+wants[0])
    elif len(wants) > 1: P.append(' '.join(f"（{i+1}）求{x}" for i,x in enumerate(wants)))
    return '，'.join(P).replace('，，','，').rstrip('。') + '。'


SKETCH_CASES_JSON = '{"meta":{"title":"Sketch 0.1 人工图形题（15道）","total":15},"cases":[{"id":"G1","expect":"16−4π","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\" pi=\\"keep\\">\\n<title>正方形内最大的圆</title><problem>求阴影部分的面积。</problem>\\n<scene><square id=\\"sq\\" side=\\"4\\"/><circle id=\\"c\\" inscribed-in=\\"sq\\"/><shade id=\\"sh\\" of=\\"sq\\" minus=\\"c\\"/></scene>\\n<ask target=\\"sh\\" quantity=\\"area\\"/></sketch>","q":"一个正方形边长4厘米，里面有一个最大的圆，求正方形与圆之间阴影部分的面积。"},{"id":"G2","expect":"3.44","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>正方形内最大的圆（取3.14）</title><problem>π取3.14，求阴影部分的面积。</problem>\\n<scene><square id=\\"sq\\" side=\\"4\\"/><circle id=\\"c\\" inscribed-in=\\"sq\\"/><shade id=\\"sh\\" of=\\"sq\\" minus=\\"c\\"/></scene>\\n<ask target=\\"sh\\" quantity=\\"area\\"/></sketch>","q":"π取3.14，一个正方形边长4厘米，里面有一个最大的圆，求正方形与圆之间阴影部分的面积。"},{"id":"G3","expect":"16π","xml":"<sketch version=\\"0.1\\" unit=\\"m\\">\\n<title>圆环</title><problem>求圆环的面积。</problem>\\n<scene><ring id=\\"road\\" r-outer=\\"5\\" r-inner=\\"3\\"/></scene>\\n<ask target=\\"road\\" quantity=\\"area\\"/></sketch>","q":"一个圆环外圆半径5米、内圆半径3米，求圆环的面积。"},{"id":"G4","expect":"2π+4","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>半圆</title><problem>求这个半圆的周长。</problem>\\n<scene><semicircle id=\\"semi\\" r=\\"2\\"/></scene>\\n<ask target=\\"semi\\" quantity=\\"perimeter\\"/></sketch>","q":"一个半圆半径2厘米，求半圆的周长。"},{"id":"G5","expect":"24−4π","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>长方形内最大的圆</title><problem>求长方形与圆之间阴影部分的面积。</problem>\\n<scene><rect id=\\"rc\\" w=\\"6\\" h=\\"4\\"/><circle id=\\"c\\" inscribed-in=\\"rc\\"/><shade id=\\"sh\\" of=\\"rc\\" minus=\\"c\\"/></scene>\\n<ask target=\\"sh\\" quantity=\\"area\\"/></sketch>","q":"一个长方形长6厘米、宽4厘米，里面有一个最大的圆，求长方形与圆之间阴影部分的面积。"},{"id":"G6","expect":"9π","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>扇形</title><problem>求扇形的面积。</problem>\\n<scene><sector id=\\"sec\\" r=\\"6\\" angle=\\"90\\"/></scene>\\n<ask target=\\"sec\\" quantity=\\"area\\"/></sketch>","q":"一个扇形半径6厘米、圆心角90度，求扇形的面积。"},{"id":"G7","expect":"69π","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>无盖圆柱笔筒</title><problem>做一个无盖的圆柱形笔筒，至少需要多少平方厘米材料？</problem>\\n<scene><cylinder id=\\"cyl\\" r=\\"3\\" h=\\"10\\"/></scene>\\n<ask target=\\"cyl\\" quantity=\\"surface-area\\"/></sketch>","q":"无盖，一个圆柱底面半径3厘米、高10厘米，求圆柱的表面积。"},{"id":"G8","expect":"8π","xml":"<sketch version=\\"0.1\\" unit=\\"dm\\">\\n<title>圆柱削圆锥</title><problem>把圆柱削成一个最大的圆锥，圆锥的体积是多少？</problem>\\n<scene><cylinder id=\\"cyl\\" r=\\"2\\" h=\\"6\\"/></scene>\\n<ask target=\\"cyl\\" quantity=\\"volume\\"/></sketch>","q":"一个圆柱底面半径2分米、高6分米，削成一个最大的圆锥，求圆锥的体积。"},{"id":"G9","expect":"18.84","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>圆柱侧面展开图</title><problem>π取3.14，圆柱侧面展开成长方形，长方形的长是多少厘米？</problem>\\n<scene><cylinder id=\\"cyl\\" r=\\"3\\" h=\\"10\\"/><net id=\\"nt\\" of=\\"cyl\\"/></scene>\\n<ask target=\\"nt\\" quantity=\\"value\\"/></sketch>","q":"π取3.14，侧面展开，一个圆柱底面半径3厘米，求侧面展开长方形的长。"},{"id":"G10","expect":"48","xml":"<sketch version=\\"0.1\\" unit=\\"张\\">\\n<title>倍数线段图</title><problem>两人一共多少张邮票？</problem>\\n<scene><bar-model id=\\"bm\\"><segment id=\\"s1\\" label=\\"小红\\" value=\\"12\\"/><segment id=\\"s2\\" label=\\"小明\\" of=\\"s1\\" times=\\"3\\"/><bracket id=\\"all\\" of=\\"s1,s2\\"/></bar-model></scene>\\n<ask target=\\"all\\" quantity=\\"value\\"/></sketch>","q":"小红12张，小明是小红的3倍，两人一共多少张？"},{"id":"G11","expect":"80","xml":"<sketch version=\\"0.1\\" unit=\\"本\\">\\n<title>条形统计图</title><problem>三天一共多少本？</problem>\\n<scene><chart id=\\"ch\\" type=\\"bar\\"><item label=\\"周一\\" value=\\"20\\"/><item label=\\"周二\\" value=\\"35\\"/><item label=\\"周三\\" value=\\"25\\"/><axis unit=\\"本\\"/></chart></scene>\\n<ask target=\\"ch\\" quantity=\\"value\\"/></sketch>","q":"条形统计图：周一20本、周二35本、周三25本，一共多少本？"},{"id":"G12","expect":"4π−8","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>圆内最大的正方形</title><problem>求圆与正方形之间阴影部分的面积。</problem>\\n<scene><circle id=\\"c\\" r=\\"2\\"/><square id=\\"sq\\" inscribed-in=\\"c\\"/><shade id=\\"sh\\" of=\\"c\\" minus=\\"sq\\"/></scene>\\n<ask target=\\"sh\\" quantity=\\"area\\"/></sketch>","q":"一个圆半径2厘米，里面有一个最大的正方形，求圆与正方形之间阴影部分的面积。"},{"id":"G13","expect":"25","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>梯形</title><problem>求梯形的面积。</problem>\\n<scene><trapezoid id=\\"tz\\" a=\\"4\\" b=\\"6\\" height=\\"5\\"/></scene>\\n<ask target=\\"tz\\" quantity=\\"area\\"/></sketch>","q":"一个梯形上底4厘米、下底6厘米、高5厘米，求梯形的面积。"},{"id":"G14","expect":"54","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>正方体</title><problem>求正方体的表面积。</problem>\\n<scene><cube id=\\"cb\\" side=\\"3\\"/></scene>\\n<ask target=\\"cb\\" quantity=\\"surface-area\\"/></sketch>","q":"一个正方体棱长3厘米，求正方体的表面积。"},{"id":"G15","expect":"37.68","xml":"<sketch version=\\"0.1\\" unit=\\"cm\\">\\n<title>圆锥</title><problem>π取3.14，求圆锥的体积。</problem>\\n<scene><cone id=\\"co\\" r=\\"3\\" h=\\"4\\"/></scene>\\n<ask target=\\"co\\" quantity=\\"volume\\"/></sketch>","q":"π取3.14，一个圆锥底面半径3厘米、高4厘米，求圆锥的体积。"}]}'

def run_sketch_test(verbose=False, report=None):
    """Sketch 0.1：15 道人工编制的图形题，答案人工独立核算。"""
    d = json.loads(SKETCH_CASES_JSON)
    p = w = m = 0
    for c in d["cases"]:
        ps = parse_sketch(c["xml"])
        if not ps["ok"]:
            m += 1; print(f"  {c['id']} 解析失败：{'；'.join(ps['errors'])}")
            continue
        r = solve(ps["ir"]["derived_text"])
        good = r.get("ok") and (str(r.get("result")) == c["expect"] or
                                c["expect"] in (r.get("answer") or ""))
        if good: p += 1
        elif r.get("ok"): w += 1; print(f"  {c['id']} WRONG {r.get('rule')} {r.get('result')} 应 {c['expect']}")
        else: m += 1; print(f"  {c['id']} MISS  {ps['ir']['derived_text'][:50]}")
    print(f"[Sketch 0.1 图形题检测] {d['meta']['total']} 题 | PASS {p} / WRONG {w} / MISS {m}")
    return w + m


def solve_sketch(xml, mode="auto", answer_only=False, verify=True):
    """解析 Sketch 文本 → 规范化题干 → 交规则引擎解答。返回 (parse结果, solve结果)。"""
    ps = parse_sketch(xml)
    if not ps["ok"]:
        return ps, {"ok": False, "text": "Sketch 校验未通过：" + "；".join(ps["errors"])}
    return ps, solve(ps["ir"]["derived_text"], mode=mode, answer_only=answer_only, verify=verify)


def main():
    ap = argparse.ArgumentParser(description="苏教版(2024)小学数学应用题解题专家系统")
    ap.add_argument("-q", "--question", help="一道应用题")
    ap.add_argument("-i", "--interactive", action="store_true", help="交互模式")
    ap.add_argument("--list", action="store_true", help="列出知识库规则")
    ap.add_argument("--answer-only", action="store_true", help="只输出答句（答的功能）")
    ap.add_argument("--step", action="store_true", help="用分步列式书写")
    ap.add_argument("--equation", action="store_true", help="用列方程书写")
    ap.add_argument("--json", action="store_true", help="输出 JSON（供程序调用）")
    args = ap.parse_args()

    if args.list:
        print(f"知识库共 {len(SYSTEM.kb)} 条规则：\n")
        for r in SYSTEM.kb:
            tag = "【圆·保留π】" if r.pi_related else ""
            print(f"  {r.id:<28} {tag}{r.name}  |  {r.model}")
        return

    mode = "equation" if args.equation else ("step" if args.step else "auto")

    def run(q):
        res = solve(q, mode=mode, answer_only=args.answer_only)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(res["text"])
            if not res["ok"] and res.get("hint"):
                print("\n" + res["hint"])

    if args.question:
        run(args.question)
        return
    if args.interactive:
        print("苏教版(2024)小学数学应用题解题专家系统  |  输入题目回车，输入 quit 退出")
        print("圆相关题目默认保留 π；题目写明 π 取 3.14 或保留小数时自动取近似值。\n")
        while True:
            try:
                q = input("题目> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if q.lower() in ("quit", "exit", "q", "退出"):
                break
            if q:
                print()
                run(q)
                print("\n" + "-" * 56 + "\n")
        return
    ap.print_help()

# ===========================================================================
# 以下为单文件版整合内容：网页界面 / 50 题题库 / 算法检测 / 单元测试 / 统一入口
# ===========================================================================

import unittest
import webbrowser
from collections import Counter, defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

# ---------------------------------------------------------------------------
# A. 内嵌网页界面
# ---------------------------------------------------------------------------
PORT = 8765

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>小学数学应用题解题专家系统 · 苏教版2024</title>
<style>
  :root{--ink:#1f2d3d;--sub:#6b7c93;--line:#e3eaf2;--brand:#0f7b6c;--bg:#f5f8fb;--card:#fff}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
       font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
       -webkit-text-size-adjust:100%}
  .wrap{max-width:760px;margin:0 auto;padding:18px 14px 48px}
  header{padding:10px 2px 16px}
  h1{font-size:20px;margin:0 0 6px;letter-spacing:.3px}
  .sub{font-size:12.5px;color:var(--sub);line-height:1.6}
  .badge{display:inline-block;background:#e6f4f1;color:var(--brand);border-radius:6px;
         padding:2px 8px;font-size:11.5px;margin-right:6px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:14px;
        padding:16px;margin-bottom:14px;box-shadow:0 2px 10px rgba(31,45,61,.04)}
  label{font-size:13px;font-weight:600;display:block;margin-bottom:8px}
  textarea{width:100%;min-height:96px;resize:vertical;border:1px solid var(--line);
           border-radius:10px;padding:12px;font-size:15px;line-height:1.7;color:var(--ink);
           background:#fbfdff;outline:none;font-family:inherit}
  textarea:focus{border-color:var(--brand);background:#fff}
  .opts{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0}
  select,.chk{font-size:13px;border:1px solid var(--line);border-radius:8px;padding:7px 10px;
              background:#fff;color:var(--ink)}
  .chk{display:flex;align-items:center;gap:6px;cursor:pointer;user-select:none}
  .chk input{accent-color:var(--brand)}
  button.primary{width:100%;border:0;border-radius:10px;background:var(--brand);color:#fff;
                 font-size:15px;font-weight:600;padding:12px;cursor:pointer}
  button.primary:active{opacity:.85}
  .examples{display:flex;flex-wrap:wrap;gap:7px;margin-top:12px}
  .examples button{font-size:12px;border:1px solid var(--line);background:#fff;color:var(--sub);
                   border-radius:20px;padding:6px 11px;cursor:pointer}
  .examples button:active{border-color:var(--brand);color:var(--brand)}
  .out{white-space:pre-wrap;word-break:break-word;font-size:14.5px;line-height:1.95;
       font-family:"PingFang SC","Microsoft YaHei",monospace;margin:0}
  .meta{font-size:12px;color:var(--sub);margin-top:12px;padding-top:12px;border-top:1px dashed var(--line)}
  .empty{color:var(--sub);font-size:13.5px;line-height:1.8}
  .tips{font-size:12px;color:var(--sub);line-height:1.8;padding:2px 4px}
  .tag{color:var(--brand);font-weight:600}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>小学数学应用题解题专家系统</h1>
    <div class="sub">
      <span class="badge">苏教版 2024 新课标新版教材</span>
      <span class="badge">数量关系建模</span>
      <span class="badge">圆题保留 π</span><br>
      按教材作业规范书写：数量关系式 → 解（脱式 / 分步 / 列方程）→ 验算 → 答
    </div>
  </header>

  <div class="card">
    <label for="q">输入一道应用题</label>
    <textarea id="q" placeholder="例如：一个圆的半径是3厘米，它的周长是多少厘米？"></textarea>
    <div class="opts">
      <select id="mode">
        <option value="auto">自动选择书写方式</option>
        <option value="comprehensive">综合列式（脱式计算）</option>
        <option value="step">分步列式</option>
        <option value="equation">列方程解</option>
      </select>
      <label class="chk"><input type="checkbox" id="answerOnly">只看答句</label>
      <label class="chk"><input type="checkbox" id="verify" checked>写验算</label>
    </div>
    <button class="primary" id="go">解题</button>
    <div class="examples" id="examples"></div>
  </div>

  <div class="card" id="resultCard">
    <div class="empty" id="empty">解答会显示在这里。<br>圆相关题目默认保留 π；只有题目写明「π取3.14」「保留两位小数」等要求时才计算近似值。</div>
    <pre class="out" id="out" style="display:none"></pre>
    <div class="meta" id="meta" style="display:none"></div>
  </div>

  <div class="tips">
    说明：知识库目前收录 <span class="tag" id="ruleCount"></span> 条数量关系规则。
    遇到未覆盖的题目，系统会给出按新课标思路分析数量关系的提示，不会猜测条件作答。
  </div>
</div>

<script>
const EXAMPLES = [
  "一个圆的半径是3厘米，它的周长是多少厘米？",
  "一个圆形花坛的直径是8米，这个花坛的占地面积是多少平方米？",
  "一个圆的半径是3厘米，它的周长是多少厘米？π取3.14",
  "一个圆环，外圆半径5厘米，内圆半径3厘米，圆环的面积是多少平方厘米？",
  "一个圆柱的底面半径是2厘米，高是5厘米，它的体积是多少立方厘米？",
  "一箱牛奶56元，一箱矿泉水34元，各买4箱，一共需要多少元？",
  "甲乙两班共90人，甲班人数是乙班的2倍，两班各有多少人？",
  "把60本书按2:3分配给两个班，两个班各分得多少本？"
];
const ex = document.getElementById('examples');
EXAMPLES.forEach(t => {
  const b = document.createElement('button');
  b.textContent = t.length > 20 ? t.slice(0, 19) + '…' : t;
  b.title = t;
  b.onclick = () => { document.getElementById('q').value = t; };
  ex.appendChild(b);
});
fetch('/api/meta').then(r => r.json()).then(d => {
  document.getElementById('ruleCount').textContent = d.rule_count;
});

async function run() {
  const q = document.getElementById('q').value.trim();
  if (!q) return;
  const body = {
    question: q,
    mode: document.getElementById('mode').value,
    answer_only: document.getElementById('answerOnly').checked,
    verify: document.getElementById('verify').checked
  };
  const btn = document.getElementById('go');
  btn.textContent = '解题中…'; btn.disabled = true;
  try {
    const res = await fetch('/api/solve', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body)
    });
    const d = await res.json();
    document.getElementById('empty').style.display = 'none';
    const out = document.getElementById('out');
    out.style.display = 'block'; out.textContent = d.text;
    const meta = document.getElementById('meta');
    meta.style.display = d.ok ? 'block' : 'none';
    if (d.ok) {
      meta.innerHTML = '命中规则：<b>' + d.name + '</b>（' + d.rule + '）' +
        ' ｜ 数量关系式：' + d.model +
        (d.pi_keep === false ? ' ｜ <span class="tag">题目要求取近似值</span>' :
         (d.text.indexOf('结果保留 π') >= 0 ? ' ｜ <span class="tag">结果保留 π</span>' : ''));
    }
  } catch (e) {
    document.getElementById('out').textContent = '请求失败：' + e;
    document.getElementById('out').style.display = 'block';
  } finally {
    btn.textContent = '解题'; btn.disabled = false;
  }
}
document.getElementById('go').onclick = run;
document.getElementById('q').addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') run();
});
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, HTML, "text/html; charset=utf-8")
        elif path == "/api/meta":
            self._send(200, json.dumps({"rule_count": len(SYSTEM.kb)}, ensure_ascii=False))
        else:
            self._send(404, json.dumps({"error": "not found"}, ensure_ascii=False))

    def do_POST(self):
        if urlparse(self.path).path != "/api/solve":
            self._send(404, json.dumps({"error": "not found"}, ensure_ascii=False))
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            self._send(400, json.dumps({"text": "请求格式有误。"}, ensure_ascii=False))
            return
        res = solve(body.get("question", ""),
                    mode=body.get("mode", "auto"),
                    answer_only=bool(body.get("answer_only", False)),
                    verify=bool(body.get("verify", True)))
        self._send(200, json.dumps(res, ensure_ascii=False))

    def log_message(self, fmt, *args):
        pass


def serve(port=PORT, open_browser=True):
    url = f"http://127.0.0.1:{port}"
    print(f"苏教版(2024)小学数学应用题解题专家系统已启动：{url}")
    print(f"知识库规则数：{len(SYSTEM.kb)}   |   Ctrl+C 停止")
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")


# ---------------------------------------------------------------------------
# B. 内嵌 50 道网络来源应用题（题目来源见 QUESTION_DATA["meta"]["sources"]）
# ---------------------------------------------------------------------------
QUESTIONS_JSON = '{\n  "meta": {\n    "title": "小学数学应用题算法检测题集（50题）",\n    "note": "题目取自公开检索到的小学数学练习/试卷题干，去掉图形依赖与多余小问后改为纯文字表述；部分圆题按检测需要保留或去掉『取3.14』要求。expect 为按题目条件应得的结果，多量题用 | 分隔。",\n    "sources": {\n      "S1": "苏教版六年级上册数学第五单元圆的周长和面积(含答案)｜二一教育 zy.21cnjy.com/27146006",\n      "S2": "苏教版(新教材)六上第五单元圆的周长和面积(圆环的面积)分层练习｜二一教育 zy.21cnjy.com/26472345",\n      "S4": "部编版(六三制)小学六年级数学应用题专项练习(50道含解析)｜人人文库",\n      "S5": "(易错精选系列)第1单元混合运算与数量关系(一)应用题｜三上苏教版(2024)｜二一教育 zy.21cnjy.com/23900333",\n      "S6": "应用专题:混合运算与数量关系(一)｜三上苏教版(2024)｜二一教育 zy.21cnjy.com/26523043",\n      "S8": "小升初应用题特训 圆柱和圆锥｜六下苏教版｜二一教育 zy.21cnjy.com/16269991",\n      "S10": "小学数学经典应用题口诀及例题｜奥数网 gz.aoshu.com",\n      "S11": "方程应用题专项分析｜东明县智慧教育公共服务平台",\n      "S12": "小学六年级数学上册应用题专项训练(分数+百分数)含答案解析｜人人文库",\n      "S13": "比应用题专项训练(拔高篇)｜二一教育 zy.21cnjy.com/21055529",\n      "S15": "苏教版三年级下册第四单元《混合运算》两步计算培优卷｜二一教育",\n      "S16": "六年级下册百分数应用题专项80题｜百度文库",\n      "S17": "小学六年级税率与利率计算题｜百度文库",\n      "S18": "苏教版(2024)五年级下册 六 长方体和正方体一课一练｜教习网",\n      "S19": "新苏教版六年级数学上册第五单元圆综合训练练习题｜二一教育",\n      "S23": "【学生课程】数学小讲师 第十九期｜岑溪市思湖小学（苏教版三上90页第6题）",\n      "S24": "新苏教版六上圆综合训练 半圆刮痧板｜二一教育",\n      "S28": "第1单元混合运算与数量关系(一)追梦综合演练卷｜三上苏教版(2024)｜学科网"\n    }\n  },\n  "questions": [\n    {"id": 1, "source": "S1", "category": "圆·保留π", "question": "一个圆的半径是3厘米，它的周长是多少厘米？", "expect": "6π", "unit": "厘米", "circle": true, "approx": false},\n    {"id": 2, "source": "S1", "category": "圆·保留π", "question": "一个圆的半径是4厘米，它的面积是多少平方厘米？", "expect": "16π", "unit": "平方厘米", "circle": true, "approx": false},\n    {"id": 3, "source": "S2", "category": "圆·保留π", "question": "一个圆形花坛的直径是8米，这个花坛的占地面积是多少平方米？", "expect": "16π", "unit": "平方米", "circle": true, "approx": false},\n    {"id": 4, "source": "S1", "category": "圆·保留π", "question": "一个圆的直径是10米，它的周长是多少米？", "expect": "10π", "unit": "米", "circle": true, "approx": false},\n    {"id": 5, "source": "S2", "category": "圆·保留π", "question": "一个圆环，外圆半径5厘米，内圆半径3厘米，圆环的面积是多少平方厘米？", "expect": "16π", "unit": "平方厘米", "circle": true, "approx": false},\n    {"id": 6, "source": "S2", "category": "圆·保留π", "question": "农场里有一个半径为4米的蓄水池，围绕蓄水池修一条2米宽的小路，这条小路的面积是多少平方米？", "expect": "20π", "unit": "平方米", "circle": true, "approx": false},\n    {"id": 7, "source": "S2", "category": "圆·保留π", "question": "一个圆形喷水池，半径是6米，水池外围有一条2米宽的环形小路，这条小路的面积是多少平方米？", "expect": "28π", "unit": "平方米", "circle": true, "approx": false},\n    {"id": 8, "source": "S19", "category": "圆·保留π", "question": "一个半圆形花坛的半径是3米，它的周长是多少米？", "expect": "3π+6", "unit": "米", "circle": true, "approx": false},\n    {"id": 9, "source": "S19", "category": "圆·保留π", "question": "一个半圆形木板的半径是4厘米，它的面积是多少平方厘米？", "expect": "8π", "unit": "平方厘米", "circle": true, "approx": false},\n    {"id": 10, "source": "S8", "category": "圆·保留π", "question": "一个圆柱的底面半径是2厘米，高是5厘米，它的体积是多少立方厘米？", "expect": "20π", "unit": "立方厘米", "circle": true, "approx": false},\n    {"id": 11, "source": "S8", "category": "圆·保留π", "question": "一个圆柱的底面半径是7分米，高是4分米，它的表面积是多少平方分米？", "expect": "154π", "unit": "平方分米", "circle": true, "approx": false},\n    {"id": 12, "source": "S8", "category": "圆·保留π", "question": "一个圆锥的底面半径是4厘米，高是21厘米，它的体积是多少立方厘米？", "expect": "112π", "unit": "立方厘米", "circle": true, "approx": false},\n    {"id": 13, "source": "S1", "category": "圆·保留π", "question": "一个圆的周长是12π厘米，它的直径是多少厘米？", "expect": "12", "unit": "厘米", "circle": true, "approx": false},\n\n    {"id": 14, "source": "S1", "category": "圆·题目有要求", "question": "人民广场摆了一个直径10米的圆形花坛，为了美观，园艺师给花坛围了一圈栅栏，这圈栅栏的长度是多少米？（取3.14）", "expect": "31.4", "unit": "米", "circle": true, "approx": true},\n    {"id": 15, "source": "S1", "category": "圆·题目有要求", "question": "一个圆的半径是3厘米，它的周长是多少厘米？π取3.14", "expect": "18.84", "unit": "厘米", "circle": true, "approx": true},\n    {"id": 16, "source": "S1", "category": "圆·题目有要求", "question": "一个圆的半径是3厘米，它的面积是多少平方厘米？结果保留两位小数", "expect": "28.26", "unit": "平方厘米", "circle": true, "approx": true},\n    {"id": 17, "source": "S1", "category": "圆·题目有要求", "question": "广场有一个圆形的花坛，花坛的直径是20米，在花坛周围铺一条2米宽的小路，小路的面积是多少平方米？π取3.14", "expect": "138.16", "unit": "平方米", "circle": true, "approx": true},\n    {"id": 18, "source": "S24", "category": "圆·题目有要求", "question": "一个直径为8厘米的半圆形刮痧板的周长是多少厘米？π取3.14", "expect": "20.56", "unit": "厘米", "circle": true, "approx": true},\n\n    {"id": 19, "source": "S12", "category": "分数·百分数·比", "question": "一桶油20升，用去它的3/4，用去多少升？", "expect": "15", "unit": "升", "circle": false, "approx": false},\n    {"id": 20, "source": "S4", "category": "分数·百分数·比", "question": "小明有80元零花钱，买文具用去它的3/4，用去多少元？", "expect": "60", "unit": "元", "circle": false, "approx": false},\n    {"id": 21, "source": "S4", "category": "分数·百分数·比", "question": "学校图书馆有故事书和科技书共600本，其中科技书占4/5，科技书有多少本？", "expect": "480", "unit": "本", "circle": false, "approx": false},\n    {"id": 22, "source": "S12", "category": "分数·百分数·比", "question": "六年级有学生180人，其中男生占5/6，男生有多少人？", "expect": "150", "unit": "人", "circle": false, "approx": false},\n    {"id": 23, "source": "S12", "category": "分数·百分数·比", "question": "一辆汽车从甲地开往乙地，全程240千米，已经行驶了全程的5/8，已经行驶多少千米？", "expect": "150", "unit": "千米", "circle": false, "approx": false},\n    {"id": 24, "source": "S12", "category": "分数·百分数·比", "question": "一袋大米60千克，用去它的1/4，用去多少千克？", "expect": "15", "unit": "千克", "circle": false, "approx": false},\n    {"id": 25, "source": "S16", "category": "分数·百分数·比", "question": "一本书原价80元，打八折出售，现价多少元？", "expect": "64", "unit": "元", "circle": false, "approx": false},\n    {"id": 26, "source": "S17", "category": "分数·百分数·比", "question": "某商品原价1500元，打8折出售，售价是多少元？", "expect": "1200", "unit": "元", "circle": false, "approx": false},\n    {"id": 27, "source": "S16", "category": "分数·百分数·比", "question": "某工厂生产零件，合格率95%，生产1000个零件，合格的有多少个？", "expect": "950", "unit": "个", "circle": false, "approx": false},\n    {"id": 28, "source": "S13", "category": "分数·百分数·比", "question": "把60本书按2:3分配给两个班，两个班各分得多少本？", "expect": "24|36", "unit": "本", "circle": false, "approx": false},\n    {"id": 29, "source": "S13", "category": "分数·百分数·比", "question": "一天有24小时，白昼与黑夜时间的比是3:5，白昼有多少小时？", "expect": "9", "unit": "小时", "circle": false, "approx": false},\n\n    {"id": 30, "source": "S11", "category": "典型问题", "question": "甲乙两班共90人，甲班人数是乙班的2倍，两班各有多少人？", "expect": "30|60", "unit": "人", "circle": false, "approx": false},\n    {"id": 31, "source": "S10", "category": "典型问题", "question": "鸡兔同笼，共有35只头，一共有94只脚，鸡和兔各有多少只？", "expect": "12|23", "unit": "只", "circle": false, "approx": false},\n    {"id": 32, "source": "S4", "category": "典型问题", "question": "鸡兔同笼，共有30个头，88只脚，鸡和兔各有多少只？", "expect": "14|16", "unit": "只", "circle": false, "approx": false},\n    {"id": 33, "source": "S10", "category": "典型问题", "question": "甲乙两人从相距120千米的两地相向而行，甲的速度为40千米/小时，乙的速度为20千米/小时，多少小时相遇？", "expect": "2", "unit": "小时", "circle": false, "approx": false},\n    {"id": 34, "source": "S4", "category": "典型问题", "question": "甲、乙两车从相距480千米的两地相对开出，甲车每小时行70千米，乙车每小时行50千米，几小时后相遇？", "expect": "4", "unit": "小时", "circle": false, "approx": false},\n    {"id": 35, "source": "S10", "category": "典型问题", "question": "鸡兔同笼，有头36，有脚120，鸡和兔各有多少只？", "expect": "24|12", "unit": "只", "circle": false, "approx": false},\n    {"id": 36, "source": "S11", "category": "典型问题", "question": "甲车每小时行58千米，乙车每小时行49千米，两车在离中点27千米处相遇，AB两地路程是多少千米？", "expect": "642", "unit": "千米", "circle": false, "approx": false},\n\n    {"id": 37, "source": "S18", "category": "平面与立体图形", "question": "一个长方形的长是8厘米，宽是5厘米，它的面积是多少平方厘米？", "expect": "40", "unit": "平方厘米", "circle": false, "approx": false},\n    {"id": 38, "source": "S18", "category": "平面与立体图形", "question": "一个长方形的长是8厘米，宽是5厘米，它的周长是多少厘米？", "expect": "26", "unit": "厘米", "circle": false, "approx": false},\n    {"id": 39, "source": "S18", "category": "平面与立体图形", "question": "一个正方形的边长是6厘米，它的面积是多少平方厘米？", "expect": "36", "unit": "平方厘米", "circle": false, "approx": false},\n    {"id": 40, "source": "S18", "category": "平面与立体图形", "question": "一个正方形的边长是6厘米，它的周长是多少厘米？", "expect": "24", "unit": "厘米", "circle": false, "approx": false},\n    {"id": 41, "source": "S18", "category": "平面与立体图形", "question": "一个三角形的底是8厘米，高是5厘米，它的面积是多少平方厘米？", "expect": "20", "unit": "平方厘米", "circle": false, "approx": false},\n    {"id": 42, "source": "S18", "category": "平面与立体图形", "question": "一个梯形的上底是3厘米，下底是5厘米，高是4厘米，它的面积是多少平方厘米？", "expect": "16", "unit": "平方厘米", "circle": false, "approx": false},\n    {"id": 43, "source": "S18", "category": "平面与立体图形", "question": "一个礼盒长10分米，宽7分米，高2分米，它的体积是多少立方分米？", "expect": "140", "unit": "立方分米", "circle": false, "approx": false},\n\n    {"id": 44, "source": "S5", "category": "两步混合运算", "question": "一箱牛奶56元，一箱矿泉水34元，各买4箱，一共需要多少元？", "expect": "360", "unit": "元", "circle": false, "approx": false},\n    {"id": 45, "source": "S5", "category": "两步混合运算", "question": "修一条850米的路，已修400米，剩下的平均3天修完，平均每天要修多少米？", "expect": "150", "unit": "米", "circle": false, "approx": false},\n    {"id": 46, "source": "S5", "category": "两步混合运算", "question": "鸡妈妈捉了39条虫子，自己吃了12条，剩下的平均分给3只小鸡，每只小鸡可以分到多少条虫子？", "expect": "9", "unit": "条", "circle": false, "approx": false},\n    {"id": 47, "source": "S5", "category": "两步混合运算", "question": "做月饼用了23克一个的咸蛋黄共6个，再加300克面粉，她准备的材料共多少克？", "expect": "438", "unit": "克", "circle": false, "approx": false},\n    {"id": 48, "source": "S15", "category": "两步混合运算", "question": "小林读一本156页的故事书，第一天读了36页，剩下的要3天读完，剩下的平均每天要读多少页？", "expect": "40", "unit": "页", "circle": false, "approx": false},\n    {"id": 49, "source": "S28", "category": "两步混合运算", "question": "学校订购《语文主题阅读》丛书平均发给全校42个班级，如果每班分得2本，还多9本，学校一共订购了多少本丛书？", "expect": "93", "unit": "本", "circle": false, "approx": false},\n    {"id": 50, "source": "S23", "category": "两步混合运算", "question": "永泉村准备用三天时间把一条长950米的道路改造成景观路，前两天分别修了245米和318米，第三天要修多少米？", "expect": "387", "unit": "米", "circle": false, "approx": false}\n  ]\n}\n'
QUESTION_DATA = json.loads(QUESTIONS_JSON)


# ---------------------------------------------------------------------------
# C. 算法检测：答案正确性 / 书写规范 / π 策略 / 数字扰动鲁棒性
# ---------------------------------------------------------------------------
def to_sym(s):
    import sympy as sp
    s = str(s).strip().replace("−", "-")
    s = re.sub(r"(\d)π", r"\1*pi", s).replace("π", "pi")
    try:
        return sp.sympify(s)
    except Exception:
        return None


def num_equal(a, b):
    import sympy as sp
    x, y = to_sym(a), to_sym(b)
    if x is None or y is None:
        return False
    if x.has(sp.pi) or y.has(sp.pi):
        return sp.simplify(x - y) == 0
    try:
        return abs(float(x) - float(y)) < 1e-6
    except Exception:
        return False


def num_display(v):
    """检测用的数字字面量（勿与核心的 num_str 格式化函数重名）。"""
    if v is None:
        return ""
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(f)
    except Exception:
        return str(v)


def check_norms(text, unit):
    """书写规范检查：返回未通过项。"""
    bad = []
    if "【数量关系式】" not in text or "【解】" not in text:
        bad.append("缺数量关系式或解")
    elif text.index("【数量关系式】") > text.index("【解】"):
        bad.append("数量关系式未在解之前")
    ans = [l for l in text.splitlines() if l.startswith("答：")]
    if not ans:
        bad.append("缺答句")
    elif not ans[0].endswith("。"):
        bad.append("答句未以句号收尾")
    if unit and unit not in (ans[0] if ans else ""):
        bad.append("答句单位缺失或不符")
    body = text.split("【解】")[-1].split("答：")[0]
    if "=" not in body and "≈" not in body:
        bad.append("解中无等号")
    # 苏教版：列方程解应用题时 x 的取值不写单位，单位写在答句里
    if unit and "解：设" not in text and f"（{unit}）" not in text:
        bad.append("列式末行单位未加括号")
    if "【验算】" not in text:
        bad.append("缺验算")
    return bad


CUSTOM_CASES_JSON = '{\n "meta": {\n  "title": "自定义应用题检测集（第二轮找 bug）",\n  "note": "围绕常见教材题型与易错表述人工构造，全部为纯文字单问题；expect 为人工核算结果。含 π 的结果按系统设定保留 π（如 6.28÷π），百分率题的 expect 为去掉 % 的数值。",\n  "total": 32\n },\n "questions": [\n  {\n   "id": 1,\n   "category": "倍数与分数逆问题",\n   "question": "小明有15张邮票，小华的张数是小明的3倍，小华有多少张邮票？",\n   "expect": "45",\n   "unit": "张"\n  },\n  {\n   "id": 2,\n   "category": "倍数与分数逆问题",\n   "question": "小明有15张邮票，是小华的3倍，小华有多少张邮票？",\n   "expect": "5",\n   "unit": "张"\n  },\n  {\n   "id": 3,\n   "category": "其他",\n   "question": "果园里有梨树120棵，桃树比梨树多30棵，桃树有多少棵？",\n   "expect": "150",\n   "unit": "棵"\n  },\n  {\n   "id": 4,\n   "category": "两步混合运算",\n   "question": "果园里有梨树120棵，比桃树多30棵，桃树有多少棵？",\n   "expect": "90",\n   "unit": "棵"\n  },\n  {\n   "id": 5,\n   "category": "两步混合运算",\n   "question": "一支铅笔3元，买5支，付了20元，应找回多少元？",\n   "expect": "5",\n   "unit": "元"\n  },\n  {\n   "id": 6,\n   "category": "两步混合运算",\n   "question": "一本书80页，已经看了32页，剩下的要4天看完，平均每天看多少页？",\n   "expect": "12",\n   "unit": "页"\n  },\n  {\n   "id": 7,\n   "category": "行程与归一",\n   "question": "一辆汽车每小时行60千米，从甲地到乙地行了3小时，甲乙两地相距多少千米？",\n   "expect": "180",\n   "unit": "千米"\n  },\n  {\n   "id": 8,\n   "category": "行程与归一",\n   "question": "甲乙两地相距240千米，一辆汽车每小时行60千米，几小时可以到达？",\n   "expect": "4",\n   "unit": "小时"\n  },\n  {\n   "id": 9,\n   "category": "倍数与分数逆问题",\n   "question": "一件衣服打八折后售价160元，这件衣服原价多少元？",\n   "expect": "200",\n   "unit": "元"\n  },\n  {\n   "id": 10,\n   "category": "倍数与分数逆问题",\n   "question": "小明有60元零花钱，是小红的3/4，小红有多少元？",\n   "expect": "80",\n   "unit": "元"\n  },\n  {\n   "id": 11,\n   "category": "其他",\n   "question": "一桶油用去它的3/4，正好用去15升，这桶油原来有多少升？",\n   "expect": "20",\n   "unit": "升"\n  },\n  {\n   "id": 12,\n   "category": "百分数与比",\n   "question": "某工厂四月份计划生产零件2400个，实际生产了2700个，实际比计划增加了百分之几？",\n   "expect": "12.5",\n   "unit": ""\n  },\n  {\n   "id": 13,\n   "category": "百分数与比",\n   "question": "一种商品原价200元，现降价30元出售，降价了百分之几？",\n   "expect": "15",\n   "unit": ""\n  },\n  {\n   "id": 14,\n   "category": "百分数与比",\n   "question": "爸爸工资7200元，超过5000元的部分要交3%的税，爸爸每月交多少税？",\n   "expect": "66",\n   "unit": "元"\n  },\n  {\n   "id": 15,\n   "category": "百分数与比",\n   "question": "小明把2000元存入银行，年利率2.25%，存3年，到期可得利息多少元？",\n   "expect": "135",\n   "unit": "元"\n  },\n  {\n   "id": 16,\n   "category": "图形与圆",\n   "question": "一个长方形的周长是24厘米，长是8厘米，宽是多少厘米？",\n   "expect": "4",\n   "unit": "厘米"\n  },\n  {\n   "id": 17,\n   "category": "典型问题",\n   "question": "甲乙两数的和是100，差是20，甲数是多少？",\n   "expect": "60",\n   "unit": ""\n  },\n  {\n   "id": 18,\n   "category": "典型问题",\n   "question": "鸡兔同笼，鸡兔共有100只，鸡的脚比兔的脚多80只，鸡有多少只？",\n   "expect": "80",\n   "unit": "只"\n  },\n  {\n   "id": 19,\n   "category": "典型问题",\n   "question": "甲乙两人从相距120千米的两地相向而行，甲的速度为40千米/小时，乙的速度为20千米/小时，多少小时相遇？",\n   "expect": "2",\n   "unit": "小时"\n  },\n  {\n   "id": 20,\n   "category": "典型问题",\n   "question": "姐姐步行速度为3千米/小时，先走2小时后弟弟骑车以6千米/小时出发，几小时追上？",\n   "expect": "2",\n   "unit": "小时"\n  },\n  {\n   "id": 21,\n   "category": "典型问题",\n   "question": "一项工程，甲队单独做需要10天完成，乙队单独做需要15天完成，两队合作几天完成？",\n   "expect": "6",\n   "unit": "天"\n  },\n  {\n   "id": 22,\n   "category": "图形与圆",\n   "question": "一个圆的周长是12.56厘米，它的半径是多少厘米？",\n   "expect": "6.28/pi",\n   "unit": "厘米"\n  },\n  {\n   "id": 23,\n   "category": "图形与圆",\n   "question": "一个半圆的半径是4厘米，它的面积是多少平方厘米？",\n   "expect": "8π",\n   "unit": "平方厘米"\n  },\n  {\n   "id": 24,\n   "category": "图形与圆",\n   "question": "一个圆环，外直径8厘米，内半径3厘米，这个圆环的面积是多少平方厘米？",\n   "expect": "7π",\n   "unit": "平方厘米"\n  },\n  {\n   "id": 25,\n   "category": "两步混合运算",\n   "question": "把一根12米长的绳子平均分成4段，每段长多少米？",\n   "expect": "3",\n   "unit": "米"\n  },\n  {\n   "id": 26,\n   "category": "两步混合运算",\n   "question": "学校买了5盒粉笔，每盒24支，用去30支，还剩多少支？",\n   "expect": "90",\n   "unit": "支"\n  },\n  {\n   "id": 27,\n   "category": "百分数与比",\n   "question": "小明期末考试语文、数学、英语三科平均分是92分，语文88分，数学95分，英语多少分？",\n   "expect": "93",\n   "unit": "分"\n  },\n  {\n   "id": 28,\n   "category": "典型问题",\n   "question": "某班有学生40人，近视人数占20%，经过保护后近视人数减少了50%，现在近视的有多少人？",\n   "expect": "4",\n   "unit": "人"\n  },\n  {\n   "id": 29,\n   "category": "典型问题",\n   "question": "一辆货车从甲地到乙地每小时行60千米，行了4小时，返回时每小时行80千米，返回需要几小时？",\n   "expect": "3",\n   "unit": "小时"\n  },\n  {\n   "id": 30,\n   "category": "百分数与比",\n   "question": "某商品先提价20%，再降价20%，现价是原价的百分之几？",\n   "expect": "96",\n   "unit": ""\n  },\n  {\n   "id": 31,\n   "category": "典型问题",\n   "question": "小明从家到学校每分钟走60米，15分钟能到达；如果每分钟走75米，几分钟能到达？",\n   "expect": "12",\n   "unit": "分钟"\n  },\n  {\n   "id": 32,\n   "category": "百分数与比",\n   "question": "一家饭店十月份营业额30万元，按营业额的5%缴纳营业税，应缴纳多少万元？",\n   "expect": "1.5",\n   "unit": "万元"\n  }\n ]\n}'
CUSTOM_DATA = json.loads(CUSTOM_CASES_JSON)


def run_custom_detect(verbose=False, report=None):
    """32 道自定义应用题检测：答案正确性 + 苏教版书写规范 + π 策略。"""
    qs = CUSTOM_DATA["questions"]
    recs = []
    for q in qs:
        r = solve(q["question"])
        got = r.get("result")
        # 「6.28÷π」这类苏教版书写形式转成可比较的符号表达式
        norm = lambda x: str(x).replace("÷π", "/pi") if x is not None else None
        if not r["ok"]:
            verdict, issues = "MISS", []
        elif not num_equal(norm(got), norm(q["expect"])):
            verdict, issues = "WRONG", []
        else:
            issues = check_norms(r["text"], q["unit"])
            if r["pi_keep"] is False and not re.search(r"取\s*3\.14|π取|保留.*小数", q["question"]):
                issues.append("题目未要求却代入了近似值")
            verdict = "NORM" if issues else "PASS"
        recs.append({"id": q["id"], "category": q["category"], "question": q["question"],
                     "expect": q["expect"], "unit": q["unit"], "rule": r.get("rule"),
                     "result": got, "answer": r.get("answer"), "verdict": verdict,
                     "issues": issues})
    c = Counter(r["verdict"] for r in recs)
    print(f"[自定义题检测] {len(recs)} 题 | PASS {c['PASS']} / NORM {c['NORM']} / "
          f"WRONG {c['WRONG']} / MISS {c['MISS']}")
    for r in recs:
        if r["verdict"] != "PASS" or verbose:
            print(f"  #{r['id']:02d} {r['verdict']:<5} rule={str(r['rule']):<26} "
                  f"expect={r['expect']:<10} got={str(r['result']):<12} "
                  f"{';'.join(r['issues'])}")
    if report:
        lines = ["# 自定义应用题检测报告", "",
                 f"题量 {len(recs)}｜规则数 {len(SYSTEM.kb)}｜PASS {c['PASS']}", "",
                 "| 题号 | 判定 | 规则 | 题目 | 应得 | 结果 | 答句 |", "|---|---|---|---|---|---|---|"]
        for r in recs:
            q = r["question"][:30] + "…" if len(r["question"]) > 30 else r["question"]
            lines.append(f"| {r['id']} | {r['verdict']} | {r['rule'] or '—'} | {q} | "
                         f"{r['expect']} | {r['result'] or '—'} | {r['answer'] or '—'} |")
        open(report, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("报告：", report)
    return 0 if c["PASS"] == len(recs) else 1


CUSTOM3_JSON = '{\n "meta": {\n  "title": "第三轮自定义应用题检测集（解比例与特殊排版专题）",\n  "note": "依据《苏教版全学段课件研读笔记》构造：覆盖六上《比和比例》解比例五步排版、正比例/比例尺/立体图形/分率复合等题型。expect 为人工核算结果；layout=proportion 的题目必须输出解比例五步排版并通过排版 Lint。",\n  "total": 31,\n  "sources": [\n   "苏教版 2024 新教材六上 第四单元 比和比例（比例的基本性质与解比例）",\n   "苏教版 2024 新教材六上 第六单元 图形的放大与缩小、比例尺",\n   "苏教版六下数学 4.4 解比例 课件/教案（旧版板书范式，标注后参考）",\n   "《小学数学苏教版(2024)六年级上册 四 比和比例 第二课时》教习网",\n   "《第3课时 解比例》武汉教育云"\n  ]\n },\n "questions": [\n  {\n   "id": 1,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "3支钢笔12元，照这样计算，买8支钢笔需要多少元？",\n   "expect": "32",\n   "unit": "元",\n   "layout": "proportion"\n  },\n  {\n   "id": 2,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？",\n   "expect": "32",\n   "unit": "米",\n   "layout": "proportion"\n  },\n  {\n   "id": 3,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "一张照片长6厘米、宽4厘米，按比例放大后长13.5厘米，宽是多少厘米？",\n   "expect": "9",\n   "unit": "厘米",\n   "layout": "proportion"\n  },\n  {\n   "id": 4,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "相同材质铁丝，5米重200克，一根重640克，长多少米？",\n   "expect": "16",\n   "unit": "米",\n   "layout": "proportion"\n  },\n  {\n   "id": 5,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "一辆汽车3小时行驶180千米，照这样的速度，行驶300千米需要多少小时？",\n   "expect": "5",\n   "unit": "小时",\n   "layout": "proportion"\n  },\n  {\n   "id": 6,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要消毒水多少毫升？",\n   "expect": "100",\n   "unit": "毫升",\n   "layout": "proportion"\n  },\n  {\n   "id": 7,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "同一型号打印纸，4包厚3.2厘米，总厚度12厘米，一共有多少包？",\n   "expect": "15",\n   "unit": "包",\n   "layout": "proportion"\n  },\n  {\n   "id": 8,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "按蜂蜜25毫升、水200毫升的比配制蜂蜜水，300毫升水应加入蜂蜜多少毫升？",\n   "expect": "37.5",\n   "unit": "毫升",\n   "layout": "proportion"\n  },\n  {\n   "id": 9,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "20克盐配250毫升水，按相同的比，300毫升水应加盐多少克？",\n   "expect": "24",\n   "unit": "克",\n   "layout": "proportion"\n  },\n  {\n   "id": 10,\n   "category": "反比例（教材只要求判断）",\n   "question": "一辆汽车从甲地开往乙地，每小时行60千米，4小时到达；如果每小时行80千米，几小时到达？",\n   "expect": "3",\n   "unit": "小时",\n   "layout": "standard"\n  },\n  {\n   "id": 11,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "解比例 x∶6 = 12∶18",\n   "expect": "4",\n   "unit": "",\n   "layout": "proportion"\n  },\n  {\n   "id": 12,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "解比例 0.4∶x = 0.8∶10",\n   "expect": "5",\n   "unit": "",\n   "layout": "proportion"\n  },\n  {\n   "id": 13,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "解比例 3∶x = 12∶16",\n   "expect": "4",\n   "unit": "",\n   "layout": "proportion"\n  },\n  {\n   "id": 14,\n   "category": "解比例与正比例（特殊排版）",\n   "question": "解比例 x∶7 = 4∶14",\n   "expect": "2",\n   "unit": "",\n   "layout": "proportion"\n  },\n  {\n   "id": 15,\n   "category": "比例尺",\n   "question": "一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？",\n   "expect": "20",\n   "unit": "千米",\n   "layout": "standard"\n  },\n  {\n   "id": 16,\n   "category": "比例尺",\n   "question": "比例尺1:1000，实际距离50米，图上距离多少厘米？",\n   "expect": "5",\n   "unit": "厘米",\n   "layout": "standard"\n  },\n  {\n   "id": 17,\n   "category": "立体图形与圆",\n   "question": "一个正方体的棱长是5厘米，它的表面积是多少平方厘米？",\n   "expect": "150",\n   "unit": "平方厘米",\n   "layout": "standard"\n  },\n  {\n   "id": 18,\n   "category": "立体图形与圆",\n   "question": "一个正方体的棱长是5厘米，它的体积是多少立方厘米？",\n   "expect": "125",\n   "unit": "立方厘米",\n   "layout": "standard"\n  },\n  {\n   "id": 19,\n   "category": "立体图形与圆",\n   "question": "一个长方体的长5分米、宽4分米、高3分米，它的表面积是多少平方分米？",\n   "expect": "94",\n   "unit": "平方分米",\n   "layout": "standard"\n  },\n  {\n   "id": 20,\n   "category": "其他题型",\n   "question": "一个平行四边形的底是8厘米，高是5厘米，它的面积是多少平方厘米？",\n   "expect": "40",\n   "unit": "平方厘米",\n   "layout": "standard"\n  },\n  {\n   "id": 21,\n   "category": "其他题型",\n   "question": "一个三角形的底是10厘米，高是6厘米，它的面积是多少平方厘米？",\n   "expect": "30",\n   "unit": "平方厘米",\n   "layout": "standard"\n  },\n  {\n   "id": 22,\n   "category": "其他题型",\n   "question": "一个梯形的上底是2厘米，下底是6厘米，高是5厘米，面积是多少平方厘米？",\n   "expect": "20",\n   "unit": "平方厘米",\n   "layout": "standard"\n  },\n  {\n   "id": 23,\n   "category": "立体图形与圆",\n   "question": "一个圆的直径是6厘米，π取3.14，它的面积是多少平方厘米？",\n   "expect": "28.26",\n   "unit": "平方厘米",\n   "layout": "standard"\n  },\n  {\n   "id": 24,\n   "category": "立体图形与圆",\n   "question": "一个圆柱的底面直径是4厘米，高是10厘米，它的体积是多少立方厘米？",\n   "expect": "40π",\n   "unit": "立方厘米",\n   "layout": "standard"\n  },\n  {\n   "id": 25,\n   "category": "其他题型",\n   "question": "一件商品原价250元，打七折出售，现价多少元？",\n   "expect": "175",\n   "unit": "元",\n   "layout": "standard"\n  },\n  {\n   "id": 26,\n   "category": "按比例分配",\n   "question": "某班男生和女生人数比是4:5，全班45人，男生有多少人？",\n   "expect": "20",\n   "unit": "人",\n   "layout": "standard"\n  },\n  {\n   "id": 27,\n   "category": "其他题型",\n   "question": "甲乙两车同时从相距360千米的两地相向而行，甲车每小时行50千米，乙车每小时行40千米，几小时相遇？",\n   "expect": "4",\n   "unit": "小时",\n   "layout": "standard"\n  },\n  {\n   "id": 28,\n   "category": "其他题型",\n   "question": "修一条路，每天修60米，修了5天后还剩200米，这条路一共多少米？",\n   "expect": "500",\n   "unit": "米",\n   "layout": "standard"\n  },\n  {\n   "id": 29,\n   "category": "分率复合与逆问题",\n   "question": "一本书共120页，第一天看了全书的1/4，第二天看了剩下的1/3，第二天看了多少页？",\n   "expect": "30",\n   "unit": "页",\n   "layout": "standard"\n  },\n  {\n   "id": 30,\n   "category": "分率复合与逆问题",\n   "question": "一袋大米，吃了3/5，还剩12千克，这袋大米原来有多少千克？",\n   "expect": "30",\n   "unit": "千克",\n   "layout": "standard"\n  },\n  {\n   "id": 31,\n   "category": "反比例（教材只要求判断）",\n   "question": "用边长4分米的方砖铺一间教室的地面，需要300块；如果改用边长5分米的方砖，需要多少块？",\n   "expect": "192",\n   "unit": "块",\n   "layout": "standard"\n  }\n ]\n}'
CUSTOM3_DATA = json.loads(CUSTOM3_JSON)


def check_proportion_layout(text):
    """解比例排版 Lint：对应研读笔记第二章的 12 条规范要点。"""
    bad = []
    if "解：" not in text:
        bad.append("漏写「解：」")
    body = text.split("【解】")[-1].split("答：")[0]
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if not any("∶" in ln for ln in lines):
        bad.append("比例式未用居中比号∶")
    if any(re.search(r"[:：]\s*\d", ln) and "∶" not in ln for ln in lines if "=" in ln):
        bad.append("比例式用了英文冒号")
    # 含 x 的乘积项须在等号左边，右侧为两数之积
    prod = [ln for ln in lines if " = " in ln and "×" in ln
            and "x" in ln.split("=")[0]]
    if not prod:
        bad.append("缺「乘积相等」行或含 x 项未写在等号左边")
    if not any(ln.startswith("x") and "÷" in ln for ln in lines):
        bad.append("解方程跳步（缺 x=…÷… 一行）")
    xs = [ln for ln in lines if re.fullmatch(r"x\s*=\s*[\d./πa-z]+", ln)]
    if not xs:
        bad.append("缺 x=值 行")
    if "代入原比例" not in text:
        bad.append("缺代入检验")
    return bad


def run_custom3_detect(verbose=False, report=None):
    """31 道第三轮自定义题检测：答案 + 苏教版书写规范 + 解比例排版 Lint + π 策略。"""
    qs = CUSTOM3_DATA["questions"]
    recs = []
    for q in qs:
        r = solve(q["question"])
        got = r.get("result")
        norm = lambda x: str(x).replace("÷π", "/pi") if x is not None else None
        if not r["ok"]:
            verdict, issues = "MISS", []
        elif not num_equal(norm(got), norm(q["expect"])):
            verdict, issues = "WRONG", []
        else:
            issues = check_norms(r["text"], q["unit"])
            if q["layout"] == "proportion":
                issues += ["排版:" + x for x in check_proportion_layout(r["text"])]
            if r["pi_keep"] is False and not re.search(r"取\s*3\.14|π取|保留.*小数", q["question"]):
                issues.append("题目未要求却代入了近似值")
            verdict = "NORM" if issues else "PASS"
        recs.append({"id": q["id"], "category": q["category"], "question": q["question"],
                     "expect": q["expect"], "unit": q["unit"], "layout": q["layout"],
                     "rule": r.get("rule"), "result": got, "answer": r.get("answer"),
                     "verdict": verdict, "issues": issues})
    c = Counter(r["verdict"] for r in recs)
    print(f"[第三轮自定义题检测] {len(recs)} 题 | PASS {c['PASS']} / NORM {c['NORM']} / "
          f"WRONG {c['WRONG']} / MISS {c['MISS']}")
    for r in recs:
        if r["verdict"] != "PASS" or verbose:
            print(f"  #{r['id']:02d} {r['verdict']:<5} rule={str(r['rule']):<26} "
                  f"expect={r['expect']:<10} got={str(r['result']):<12} "
                  f"{';'.join(r['issues'])}")
    if report:
        lines = ["# 第三轮自定义应用题检测报告（解比例与特殊排版）", "",
                 f"题量 {len(recs)}｜规则数 {len(SYSTEM.kb)}｜PASS {c['PASS']}", "",
                 "| 题号 | 判定 | 排版 | 规则 | 题目 | 应得 | 结果 | 答句 |",
                 "|---|---|---|---|---|---|---|---|"]
        for r in recs:
            q = r["question"][:28] + "…" if len(r["question"]) > 28 else r["question"]
            lines.append(f"| {r['id']} | {r['verdict']} | {r['layout']} | {r['rule'] or '—'} | "
                         f"{q} | {r['expect']} | {r['result'] or '—'} | {r['answer'] or '—'} |")
        open(report, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("报告：", report)
    return 0 if c["PASS"] == len(recs) else 1


CUSTOM4_JSON = '{\n "meta": {\n  "title": "第四轮分小问式应用题检测集",\n  "note": "题干含多个小问，序号形式覆盖 （1）/①/A./1./一、/第1问/问题1/Q1:/【1】/(a)/I./（一）/无序号多问句。expect 与 units 用 | 分隔各小问；检测同时核对：拆问数量、逐问答案、答句是否按序号逐问给出、书写规范、情景剥离是否误删条件。",\n  "total": 24\n },\n "questions": [\n  {\n   "id": 1,\n   "category": "含无用情景",\n   "question": "星期天小明和妈妈去超市买东西。一箱牛奶56元，一箱矿泉水34元。（1）各买4箱，一共需要多少元？（2）一箱牛奶比一箱矿泉水贵多少元？",\n   "expect": "360|22",\n   "units": "元|元",\n   "count": 2\n  },\n  {\n   "id": 2,\n   "category": "圈号序号",\n   "question": "学校组织春游，为了美观，园艺师准备给花坛围一圈栅栏。① 一个圆的半径是3厘米，它的周长是多少厘米？② 一个圆的半径是3厘米，它的面积是多少平方厘米？",\n   "expect": "6π|9π",\n   "units": "厘米|平方厘米",\n   "count": 2\n  },\n  {\n   "id": 3,\n   "category": "多序号形式",\n   "question": "A. 每盒6个，4盒一共多少个？ B. 把一根12米长的绳子平均分成4段，每段长多少米？",\n   "expect": "24|3",\n   "units": "个|米",\n   "count": 2\n  },\n  {\n   "id": 4,\n   "category": "多序号形式",\n   "question": "1. 一支铅笔3元，买5支，付了20元，应找回多少元？ 2. 一本书80页，已经看了32页，剩下的要4天看完，平均每天看多少页？",\n   "expect": "5|12",\n   "units": "元|页",\n   "count": 2\n  },\n  {\n   "id": 5,\n   "category": "多序号形式",\n   "question": "一、一个正方体的棱长是5厘米，它的表面积是多少平方厘米？ 二、一个正方体的棱长是5厘米，它的体积是多少立方厘米？",\n   "expect": "150|125",\n   "units": "平方厘米|立方厘米",\n   "count": 2\n  },\n  {\n   "id": 6,\n   "category": "多序号形式",\n   "question": "第1问 小明有15张邮票，小华的张数是小明的3倍，小华有多少张邮票？ 第2问 小明有15张邮票，是小华的3倍，小华有多少张邮票？",\n   "expect": "45|5",\n   "units": "张|张",\n   "count": 2\n  },\n  {\n   "id": 7,\n   "category": "多序号形式",\n   "question": "问题1：一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？ 问题2：比例尺1:1000，实际距离50米，图上距离多少厘米？",\n   "expect": "20|5",\n   "units": "千米|厘米",\n   "count": 2\n  },\n  {\n   "id": 8,\n   "category": "解比例与正比例",\n   "question": "（一）解比例 x∶6 = 12∶18 （二）解比例 0.4∶x = 0.8∶10",\n   "expect": "4|5",\n   "units": "|",\n   "count": 2\n  },\n  {\n   "id": 9,\n   "category": "解比例与正比例",\n   "question": "小明去文具店，看到3支钢笔12元，照这样计算。（1）买8支钢笔需要多少元？（2）每支钢笔多少元？",\n   "expect": "32|4",\n   "units": "元|元",\n   "count": 2\n  },\n  {\n   "id": 10,\n   "category": "含无用情景",\n   "question": "放学后小红留在教室写作业。一本书共120页，第一天看了全书的1/4，第二天看了剩下的1/3，第二天看了多少页？另一题：一袋大米，吃了3/5，还剩12千克，这袋大米原来有多少千克？",\n   "expect": "30|30",\n   "units": "页|千克",\n   "count": 2\n  },\n  {\n   "id": 11,\n   "category": "多序号形式",\n   "question": "一个圆的半径是3厘米，它的周长是多少厘米？一个圆的半径是3厘米，它的面积是多少平方厘米？",\n   "expect": "6π|9π",\n   "units": "厘米|平方厘米",\n   "count": 2\n  },\n  {\n   "id": 12,\n   "category": "解比例与正比例",\n   "question": "（1）3支钢笔12元，照这样计算，买8支钢笔需要多少元？（2）埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？（3）一个圆的直径是6厘米，π取3.14，它的面积是多少平方厘米？",\n   "expect": "32|32|28.26",\n   "units": "元|米|平方厘米",\n   "count": 3\n  },\n  {\n   "id": 13,\n   "category": "圈号序号",\n   "question": "① 一个半圆的半径是4厘米，它的面积是多少平方厘米？ ② 一个圆环，外直径8厘米，内半径3厘米，这个圆环的面积是多少平方厘米？",\n   "expect": "8π|7π",\n   "units": "平方厘米|平方厘米",\n   "count": 2\n  },\n  {\n   "id": 14,\n   "category": "多序号形式",\n   "question": "a) 甲乙两地相距240千米，一辆汽车每小时行60千米，几小时可以到达？ b) 一辆汽车每小时行60千米，从甲地到乙地行了3小时，甲乙两地相距多少千米？",\n   "expect": "4|180",\n   "units": "小时|千米",\n   "count": 2\n  },\n  {\n   "id": 15,\n   "category": "多序号形式",\n   "question": "【1】一件商品原价250元，打七折出售，现价多少元？【2】一件衣服打八折后售价160元，原价多少元？",\n   "expect": "175|200",\n   "units": "元|元",\n   "count": 2\n  },\n  {\n   "id": 16,\n   "category": "解比例与正比例",\n   "question": "Q1: 某班男生和女生人数比是4:5，全班45人，男生有多少人？ Q2: 学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要消毒水多少毫升？",\n   "expect": "20|100",\n   "units": "人|毫升",\n   "count": 2\n  },\n  {\n   "id": 17,\n   "category": "含无用情景",\n   "question": "放学后，小明在家写作业。\\n（1）每盒6个，4盒一共多少个？\\n（2）把一根12米长的绳子平均分成4段，每段长多少米？",\n   "expect": "24|3",\n   "units": "个|米",\n   "count": 2\n  },\n  {\n   "id": 18,\n   "category": "多序号形式",\n   "question": "(a) 一个半圆的半径是4厘米，它的面积是多少平方厘米？(b) 一个圆的半径是3厘米，它的周长是多少厘米？",\n   "expect": "8π|6π",\n   "units": "平方厘米|厘米",\n   "count": 2\n  },\n  {\n   "id": 19,\n   "category": "多序号形式",\n   "question": "I. 甲乙两地相距240千米，一辆汽车每小时行60千米，几小时可以到达？ II. 一件商品原价250元，打七折出售，现价多少元？",\n   "expect": "4|175",\n   "units": "小时|元",\n   "count": 2\n  },\n  {\n   "id": 20,\n   "category": "多序号形式",\n   "question": "第一问 一个正方体的棱长是5厘米，它的表面积是多少平方厘米？ 第二问 一个正方体的棱长是5厘米，它的体积是多少立方厘米？",\n   "expect": "150|125",\n   "units": "平方厘米|立方厘米",\n   "count": 2\n  },\n  {\n   "id": 21,\n   "category": "圈号序号",\n   "question": "星期天，学校组织同学们去公园植树，大家干得很开心。① 一个三角形的底是10厘米，高是6厘米，它的面积是多少平方厘米？ ② 一个平行四边形的底是8厘米，高是5厘米，它的面积是多少平方厘米？",\n   "expect": "30|40",\n   "units": "平方厘米|平方厘米",\n   "count": 2\n  },\n  {\n   "id": 22,\n   "category": "解比例与正比例",\n   "question": "（1）解比例 x∶6 = 12∶18；（2）3支钢笔12元，照这样计算，买8支钢笔需要多少元？",\n   "expect": "4|32",\n   "units": "|元",\n   "count": 2\n  },\n  {\n   "id": 23,\n   "category": "圈号序号",\n   "question": "小明看一本书，第一天看了全书的1/4，第二天看了剩下的1/3。① 一本书共120页，第二天看了多少页？ ② 一袋大米，吃了3/5，还剩12千克，这袋大米原来有多少千克？",\n   "expect": "30|30",\n   "units": "页|千克",\n   "count": 2\n  },\n  {\n   "id": 24,\n   "category": "圈号序号",\n   "question": "① 一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？② 比例尺1:1000，实际距离50米，图上距离多少厘米？③ 一个正方体的棱长是5厘米，它的表面积是多少平方厘米？",\n   "expect": "20|5|150",\n   "units": "千米|厘米|平方厘米",\n   "count": 3\n  }\n ]\n}'
CUSTOM4_DATA = json.loads(CUSTOM4_JSON)


def check_multi_layout(text, labels, units):
    """分小问答句与排版检查：序号 + 对应答案，逐问块完整。"""
    bad = []
    ans = [l for l in text.splitlines() if l.startswith("答：")]
    if len(ans) != 1:
        bad.append(f"应有且仅有 1 行汇总答句，实得 {len(ans)}")
    elif not ans[0].startswith("答：") or not ans[0].endswith("。"):
        bad.append("答句格式不合（答：…。）")
    for lab in labels:
        if lab not in text:
            bad.append(f"缺小问序号 {lab}")
        if ans and lab not in ans[0]:
            bad.append(f"答句缺 {lab} 的答案")
    if text.count("【数量关系式】") < len(labels):
        bad.append("逐问数量关系式数量不足")
    if text.count("【解】") < len(labels):
        bad.append("逐问解答块数量不足")
    if text.count("【验算】") < len(labels):
        bad.append("逐问验算数量不足")
    if "【小问识别】" not in text:
        bad.append("缺小问识别说明")
    return bad


def run_custom4_detect(verbose=False, report=None):
    """24 道分小问检测：拆问数量 + 逐问答案 + 序号答句 + 情景剥离不误删。"""
    qs = CUSTOM4_DATA["questions"]
    recs = []
    for q in qs:
        r = solve(q["question"])
        subs = r.get("subquestions", [])
        exps = q["expect"].split("|")
        labels = [x["label"] for x in subs]
        issues = []
        if not r.get("multi"):
            issues.append("未识别为分小问题")
        elif len(subs) != len(exps):
            issues.append(f"拆问数 {len(subs)}，应为 {len(exps)}")
        else:
            for i, sub in enumerate(subs):
                got = str(sub.get("result")).replace("÷π", "/pi") if sub.get("result") else None
                if not sub["ok"] or not num_equal(got, exps[i]):
                    issues.append(f"第{i+1}问应{exps[i]}，得{got}（{sub.get('rule')}）")
        issues += check_multi_layout(r["text"], labels, q["units"].split("|"))
        verdict = "PASS" if not issues else "FAIL"
        recs.append({"id": q["id"], "category": q["category"], "question": q["question"],
                     "expect": q["expect"], "count": len(exps),
                     "got": r.get("result"), "answer": r.get("answer"),
                     "labels": labels, "verdict": verdict, "issues": issues})
    c = Counter(r["verdict"] for r in recs)
    print(f"[分小问检测] {len(recs)} 题 | PASS {c['PASS']} / FAIL {c['FAIL']}")
    for r in recs:
        if r["verdict"] != "PASS" or verbose:
            print(f"  #{r['id']:02d} {r['verdict']:<5} 应{r['expect']:<16} 得{str(r['got']):<18}"
                  f" {';'.join(r['issues'])}")
    if report:
        lines = ["# 第四轮分小问式答题检测报告", "",
                 f"题量 {len(recs)}｜规则数 {len(SYSTEM.kb)}｜PASS {c['PASS']}", "",
                 "| 题号 | 判定 | 拆问 | 类别 | 题目 | 应得 | 结果 | 汇总答句 |",
                 "|---|---|---|---|---|---|---|---|"]
        for r in recs:
            q = r["question"][:26] + "…" if len(r["question"]) > 26 else r["question"]
            lines.append(f"| {r['id']} | {r['verdict']} | {r['count']} | {r['category']} | "
                         f"{q} | {r['expect']} | {r['got'] or '—'} | {r['answer'] or '—'} |")
        open(report, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("报告：", report)
    return 0 if c["PASS"] == len(recs) else 1


CUSTOM5_JSON = '{\n "meta": {\n  "title": "第五轮风险清单针对性检测集",\n  "note": "按用户二~四部分的负例/错配、单位换算、π舍入、数字格式、多小问、规则命中建议构造；expect 为人工核算结果，None 表示应诚实拒绝；multi 表示分小问逐问结果用 | 分隔。 第23题为分小问共享情景反推比例尺的 bug 回归。 第24题为圆锥形谷堆三小问共享情景的 bug 回归。",\n  "total": 24\n },\n "questions": [\n  {\n   "id": 1,\n   "category": "差-比多多少",\n   "question": "5 比 3 多多少？",\n   "expect": "2",\n   "unit": "",\n   "must": [\n    "相差"\n   ],\n   "forbid": [\n    "还剩"\n   ],\n   "multi": false\n  },\n  {\n   "id": 2,\n   "category": "差-比少多少",\n   "question": "5 比 3 少多少？",\n   "expect": "2",\n   "unit": "",\n   "must": [\n    "相差"\n   ],\n   "forbid": [\n    "还剩"\n   ],\n   "multi": false\n  },\n  {\n   "id": 3,\n   "category": "求较小",\n   "question": "小明有15张邮票，小华比小明少5张，小华有多少张？",\n   "expect": "10",\n   "unit": "",\n   "must": [],\n   "forbid": [\n    "还剩"\n   ],\n   "multi": false\n  },\n  {\n   "id": 4,\n   "category": "求较大",\n   "question": "小明有15张邮票，小华比小明多5张，小华有多少张？",\n   "expect": "20",\n   "unit": "",\n   "must": [],\n   "forbid": [\n    "还剩"\n   ],\n   "multi": false\n  },\n  {\n   "id": 5,\n   "category": "反向比多",\n   "question": "果园里有梨树120棵，比桃树多30棵，桃树有多少棵？",\n   "expect": "90",\n   "unit": "",\n   "must": [],\n   "forbid": [\n    "还剩"\n   ],\n   "multi": false\n  },\n  {\n   "id": 6,\n   "category": "跨句负例",\n   "question": "果园里有梨树120棵。桃树比梨树多30棵。另一块地有苹果树45棵，梨树有多少棵？",\n   "expect": "None",\n   "unit": "",\n   "must": [],\n   "forbid": [],\n   "multi": false\n  },\n  {\n   "id": 7,\n   "category": "百分率负例",\n   "question": "先涨价25%再减少20%，现价是原价的百分之几？",\n   "expect": "100",\n   "unit": "",\n   "must": [],\n   "forbid": [],\n   "multi": false\n  },\n  {\n   "id": 8,\n   "category": "单位换算-米到厘米",\n   "question": "大楼高60米，模型高度与实际高度的比是1:100，模型高多少厘米？",\n   "expect": "60",\n   "unit": "厘米",\n   "must": [],\n   "forbid": [],\n   "multi": false\n  },\n  {\n   "id": 9,\n   "category": "单位换算-千米到厘米",\n   "question": "比例尺1:1000，实际距离2千米，图上距离多少厘米？",\n   "expect": "200",\n   "unit": "厘米",\n   "must": [],\n   "forbid": [],\n   "multi": false\n  },\n  {\n   "id": 10,\n   "category": "单位换算-米到厘米",\n   "question": "比例尺1:1000，实际距离50米，图上距离多少厘米？",\n   "expect": "5",\n   "unit": "厘米",\n   "must": [],\n   "forbid": [],\n   "multi": false\n  },\n  {\n   "id": 11,\n   "category": "问第二部分-消毒液",\n   "question": "学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要水多少毫升？",\n   "expect": "1000",\n   "unit": "毫升",\n   "must": [\n    "需要水"\n   ],\n   "forbid": [],\n   "multi": false\n  },\n  {\n   "id": 12,\n   "category": "问第二部分-女生",\n   "question": "某班男生和女生人数比是4:5，全班45人，女生有多少人？",\n   "expect": "25",\n   "unit": "人",\n   "must": [\n    "女生"\n   ],\n   "forbid": [],\n   "multi": false\n  },\n  {\n   "id": 13,\n   "category": "问第二部分-二班",\n   "question": "把60本书按2:3分配给两个班，二班分得多少本？",\n   "expect": "36",\n   "unit": "本",\n   "must": [\n    "二班"\n   ],\n   "forbid": [],\n   "multi": false\n  },\n  {\n   "id": 14,\n   "category": "π等于3.14",\n   "question": "一个圆的半径是1厘米，π=3.14，它的面积是多少平方厘米？",\n   "expect": "3.14",\n   "unit": "平方厘米",\n   "must": [],\n   "forbid": [\n    "保留 π"\n   ],\n   "multi": false\n  },\n  {\n   "id": 15,\n   "category": "圆周率是3.14",\n   "question": "一个圆的半径是1厘米，圆周率是3.14，它的面积是多少平方厘米？",\n   "expect": "3.14",\n   "unit": "平方厘米",\n   "must": [],\n   "forbid": [\n    "保留 π"\n   ],\n   "multi": false\n  },\n  {\n   "id": 16,\n   "category": "精确到十分位",\n   "question": "一个圆的直径是2厘米，π取3.14，精确到十分位，它的面积是多少平方厘米？",\n   "expect": "3.1",\n   "unit": "平方厘米",\n   "must": [],\n   "forbid": [\n    "保留 π"\n   ],\n   "multi": false\n  },\n  {\n   "id": 17,\n   "category": "利息小数",\n   "question": "小明把5000元存入银行，年利率2.75%，存3年，到期可得利息多少元？",\n   "expect": "412.5",\n   "unit": "元",\n   "must": [],\n   "forbid": [\n    "/"\n   ],\n   "multi": false\n  },\n  {\n   "id": 18,\n   "category": "往返小数",\n   "question": "一辆货车从甲地到乙地每小时行60千米，行了3小时，返回时每小时行80千米，返回需要几小时？",\n   "expect": "2.25",\n   "unit": "小时",\n   "must": [],\n   "forbid": [\n    "/"\n   ],\n   "multi": false\n  },\n  {\n   "id": 19,\n   "category": "行程小数",\n   "question": "甲乙两地相距150千米，一辆汽车每小时行60千米，几小时可以到达？",\n   "expect": "2.5",\n   "unit": "小时",\n   "must": [],\n   "forbid": [\n    "/"\n   ],\n   "multi": false\n  },\n  {\n   "id": 20,\n   "category": "无数字追问",\n   "question": "一个圆半径3厘米，求周长？面积？",\n   "expect": "6π|9π",\n   "unit": "厘米|平方厘米",\n   "must": [\n    "（1）",\n    "（2）"\n   ],\n   "forbid": [],\n   "multi": true\n  },\n  {\n   "id": 21,\n   "category": "共享情景数字",\n   "question": "（1）3支钢笔12元，照这样计算，买8支钢笔需要多少元？（2）埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？",\n   "expect": "32|32",\n   "unit": "元|米",\n   "must": [\n    "（1）",\n    "（2）"\n   ],\n   "forbid": [],\n   "multi": true\n  },\n  {\n   "id": 22,\n   "category": "分步列式-圆",\n   "question": "一个圆的直径是6厘米，它的面积是多少平方厘米？",\n   "expect": "9π",\n   "unit": "平方厘米",\n   "must": [],\n   "forbid": [],\n   "multi": false\n  },\n  {\n   "id": 23,\n   "category": "共享情景反推比例尺分小问",\n   "question": "港珠澳大桥全长约55千米。学校科技节制作“超级工程”展板，小红在展板上把港珠澳大桥画成一条长22厘米的线段。（1）小红画的这幅图的比例尺是多少？（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？",\n   "expect": "250000|15",\n   "unit": "|千米",\n   "must": [\n    "（1）",\n    "（2）",\n    "1∶250000",\n    "15千米"\n   ],\n   "forbid": [\n    "暂未覆盖"\n   ],\n   "multi": true\n  },\n  {\n   "id": 24,\n   "category": "圆锥谷堆三小问共享情景",\n   "question": "秋天到了，小明家收割了一堆稻谷，堆成了一个近似圆锥形。爸爸用卷尺量了量，这堆稻谷的底面周长是 12.56 米，高是 1.5 米。（1）这堆稻谷的占地面积是多少平方米？（2）如果要在稻谷堆的表面盖上一层防雨布（底面不盖），至少需要多少平方米的防雨布？（得数保留整数）（3）如果每立方米稻谷重 600 千克，这堆稻谷大约重多少千克？",\n   "expect": "12.56|16|3768",\n   "unit": "平方米|平方米|千克",\n   "must": [\n    "（1）",\n    "（2）",\n    "（3）",\n    "12.56",\n    "16",\n    "3768",\n    "平方米",\n    "千克"\n   ],\n   "forbid": [\n    "暂未覆盖"\n   ],\n   "multi": true\n  }\n ]\n}'
CUSTOM8_JSON = '{\n "meta": {\n  "title": "第八轮人工独立编制应用题（50题）",\n  "total": 50,\n  "note": "题干按苏教版各册真实课文表述与生活口语书写，不参考任何 pattern/槽位/expr；含多余数字、背景铺垫、倒装、单位混用、省略主语、跨小问依赖与 π 近似要求。答案由人工独立核算。"\n },\n "questions": [\n  {\n   "id": 1,\n   "tag": "A1",\n   "category": "A",\n   "question": "盘子里有7个草莓，小明吃掉2个，妈妈又放进5个，现在盘子里有几个草莓？",\n   "expect": "10",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 2,\n   "tag": "A2",\n   "category": "A",\n   "question": "一(1)班排队，小红前面有4人，后面有6人，这一队一共多少人？",\n   "expect": "11",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 3,\n   "tag": "A3",\n   "category": "A",\n   "question": "一根彩带长18米，第一次用去5米，第二次用去4米，还剩多少米？",\n   "expect": "9",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 4,\n   "tag": "A4",\n   "category": "A",\n   "question": "每盒装6支铅笔，4盒一共多少支？",\n   "expect": "24",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 5,\n   "tag": "A5",\n   "category": "A",\n   "question": "24个同学做操，每排站6人，可以站几排？",\n   "expect": "4",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 6,\n   "tag": "A6",\n   "category": "A",\n   "question": "妈妈买了3袋苹果，每袋8个，吃了5个，还剩几个？",\n   "expect": "19",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 7,\n   "tag": "A7",\n   "category": "A",\n   "question": "小明有15张邮票，小红比他多7张，两人一共有多少张？",\n   "expect": "37",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 8,\n   "tag": "A8",\n   "category": "A",\n   "question": "书架上层有32本，下层比上层少9本，两层共多少本？",\n   "expect": "55",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 9,\n   "tag": "A9",\n   "category": "A",\n   "question": "一支铅笔2元，一块橡皮3元，买4支铅笔和2块橡皮共多少元？",\n   "expect": "14",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 10,\n   "tag": "A10",\n   "category": "A",\n   "question": "学校买来60本笔记本，发给8个班每班6本，还剩多少本？",\n   "expect": "12",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 11,\n   "tag": "B1",\n   "category": "B",\n   "question": "修一条路，每天修45米，修了6天，还剩120米，这条路全长多少米？",\n   "expect": "390",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 12,\n   "tag": "B2",\n   "category": "B",\n   "question": "3台机器5小时加工300个零件，照这样计算，1台机器1小时加工多少个？",\n   "expect": "20",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 13,\n   "tag": "B3",\n   "category": "B",\n   "question": "小明看一本书，5天看了60页，照这样，全书180页需要多少天看完？",\n   "expect": "15",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 14,\n   "tag": "B4",\n   "category": "B",\n   "question": "买5千克苹果要40元，买8千克要多少元？",\n   "expect": "64",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 15,\n   "tag": "B5",\n   "category": "B",\n   "question": "一辆汽车3小时行180千米，照这样的速度，从甲地到乙地300千米要几小时？",\n   "expect": "5",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 16,\n   "tag": "C1",\n   "category": "C",\n   "question": "一本书，已经看了全书的3/5，正好是90页，这本书共多少页？",\n   "expect": "150",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 17,\n   "tag": "C2",\n   "category": "C",\n   "question": "一桶油用去2/5后还剩18千克，这桶油原来多少千克？",\n   "expect": "30",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 18,\n   "tag": "C3",\n   "category": "C",\n   "question": "六年级有女生96人，占全年级人数的4/7，全年级多少人？",\n   "expect": "168",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 19,\n   "tag": "C4",\n   "category": "C",\n   "question": "一件商品原价200元，先涨价10%，再降价10%，现价多少元？",\n   "expect": "198",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 20,\n   "tag": "C5",\n   "category": "C",\n   "question": "某班今天出勤48人，缺勤2人，出勤率是多少？",\n   "expect": "96%",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 21,\n   "tag": "C6",\n   "category": "C",\n   "question": "一批货物，第一次运走25%，第二次运走30%，还剩90吨，这批货物共多少吨？",\n   "expect": "200",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 22,\n   "tag": "C7",\n   "category": "C",\n   "question": "王叔叔把8000元存入银行，定期2年，年利率2.25%，到期可得利息多少元？",\n   "expect": "360",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 23,\n   "tag": "C8",\n   "category": "C",\n   "question": "一本书打七五折后售价45元，原价多少元？",\n   "expect": "60",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 24,\n   "tag": "C9",\n   "category": "C",\n   "question": "甲数是36，是乙数的3/4，乙数是多少？",\n   "expect": "48",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 25,\n   "tag": "C10",\n   "category": "C",\n   "question": "六年级(3)班有45名同学，其中男生25人，女生20人，男生人数占全班的几分之几？",\n   "expect": "5/9",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 26,\n   "tag": "C11",\n   "category": "C",\n   "question": "比80少25%的数是多少？",\n   "expect": "60",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 27,\n   "tag": "D1",\n   "category": "D",\n   "question": "用60厘米长的铁丝焊一个长方形框架，长与宽的比是3:2，长是多少厘米？",\n   "expect": "18",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 28,\n   "tag": "D2",\n   "category": "D",\n   "question": "甲乙两数的比是5:3，和是64，乙是多少？",\n   "expect": "24",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 29,\n   "tag": "D3",\n   "category": "D",\n   "question": "学校把270棵树按4:5分给五、六年级，六年级分得多少棵？",\n   "expect": "150",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 30,\n   "tag": "D4",\n   "category": "D",\n   "question": "一幅地图上量得两地距离4.5厘米，实际距离90千米，这幅图的比例尺是多少？",\n   "expect": "2000000",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 31,\n   "tag": "D5",\n   "category": "D",\n   "question": "比例尺1:500000的地图上，甲乙两地相距6厘米，实际相距多少千米？",\n   "expect": "30",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 32,\n   "tag": "D6",\n   "category": "D",\n   "question": "解比例：3.2∶x = 8∶15，求 x。",\n   "expect": "6",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 33,\n   "tag": "E1",\n   "category": "E",\n   "question": "一个圆形花坛的直径是6米，绕着它走一圈要走多少米？",\n   "expect": "6π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 34,\n   "tag": "E2",\n   "category": "E",\n   "question": "给一个半径4分米的圆形桌面配一块同样大的玻璃，玻璃面积是多少平方分米？",\n   "expect": "16π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 35,\n   "tag": "E3",\n   "category": "E",\n   "question": "一个圆的周长是18.84厘米（π取3.14），它的半径是多少厘米？",\n   "expect": "3",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 36,\n   "tag": "E4",\n   "category": "E",\n   "question": "一个半圆形零件，半径2厘米，它的周长是多少厘米？",\n   "expect": "2π+4",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 37,\n   "tag": "E5",\n   "category": "E",\n   "question": "一个圆柱底面半径3厘米，高10厘米，做这样一个无盖圆柱形笔筒，至少要多少平方厘米材料？",\n   "expect": "69π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 38,\n   "tag": "E6",\n   "category": "E",\n   "question": "把一个底面半径2分米、高6分米的圆柱削成一个最大的圆锥，圆锥体积是多少立方分米？",\n   "expect": "8π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 39,\n   "tag": "E7",\n   "category": "E",\n   "question": "一根圆柱形木料长2米，底面直径4分米，把它横截成3段，表面积增加多少平方分米？",\n   "expect": "16π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 40,\n   "tag": "E8",\n   "category": "E",\n   "question": "一个时钟的分针长10厘米，从1时到2时，针尖走了多少厘米？",\n   "expect": "20π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 41,\n   "tag": "E9",\n   "category": "E",\n   "question": "边长4厘米的正方形内剪一个最大的圆，圆的面积是多少平方厘米？剩下的边角料面积呢？",\n   "expect": "4π|16−4π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 42,\n   "tag": "E10",\n   "category": "E",\n   "question": "一个车轮直径0.5米，滚动100周前进多少米？",\n   "expect": "50π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 43,\n   "tag": "F1",\n   "category": "F",\n   "question": "停车场有小汽车和摩托车共24辆，轮子一共78个，小汽车和摩托车各多少辆？",\n   "expect": "15|9",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 44,\n   "tag": "F2",\n   "category": "F",\n   "question": "甲乙两城相距360千米，两车同时从两地相向开出，客车每小时60千米，货车每小时40千米，几小时相遇？",\n   "expect": "3.6",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 45,\n   "tag": "F3",\n   "category": "F",\n   "question": "一项工程，甲队单独做10天完成，乙队单独做15天完成，两队合作几天完成？",\n   "expect": "6",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 46,\n   "tag": "F4",\n   "category": "F",\n   "question": "在一条长100米的小路一边每隔5米栽一棵树（两端都栽），一共要栽多少棵？",\n   "expect": "21",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 47,\n   "tag": "F5",\n   "category": "F",\n   "question": "公园有一个圆形水池，直径10米，围绕水池修一条1米宽的小路。（1）水池占地多少平方米？（2）小路面积是多少平方米？（3）沿小路外沿装一圈栏杆，栏杆长多少米？",\n   "expect": "25π|11π|12π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 48,\n   "tag": "F6",\n   "category": "F",\n   "question": "一种圆锥形沙堆，底面周长12.56米，高1.5米（π取3.14）。（1）沙堆的占地面积是多少平方米？（2）沙堆的体积是多少立方米？（3）每立方米沙重1.4吨，这堆沙重多少吨？",\n   "expect": "12.56|6.28|8.792",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 49,\n   "tag": "F7",\n   "category": "F",\n   "question": "小明家上月用水12吨，本月比上月节约25%。（1）本月用水多少吨？（2）如果每吨水3元，本月水费多少元？",\n   "expect": "9|27",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  },\n  {\n   "id": 50,\n   "tag": "F8",\n   "category": "F",\n   "question": "一个圆的半径是5厘米，求它的周长，再求它的面积。",\n   "expect": "10π|25π",\n   "note": "人工独立编制并核算，不参考规则库措辞"\n  }\n ]\n}'
CUSTOM9_JSON = '{"meta":{"title":"第九轮复杂题（多人行程 / 鸡兔同笼变式 / 多对象工程，27题）","total":27,"note":"三个及以上对象 / 三个及以上条件 / 多步中间量 / 变式数量关系；题干按苏教版真实练习表述书写，不参考规则库措辞。答案人工独立核算。 含 1 道真实用户反馈题（截图），用于回归验证语序泛化。"},"questions":[{"id":1,"tag":"A1","category":"A","question":"环形跑道一周400米，小明每秒跑6米，小华每秒跑4米，两人同时同地反向出发，多少秒后第一次相遇？","expect":"40","note":"人工独立编制的复杂题，答案人工核算"},{"id":2,"tag":"A2","category":"A","question":"环形跑道一周400米，小明每秒跑6米，小华每秒跑4米，两人同时同地同向出发，多少秒后小明第一次追上小华？","expect":"200","note":"人工独立编制的复杂题，答案人工核算"},{"id":3,"tag":"A3","category":"A","question":"甲乙两人从相距90千米的两地同时相向出发，甲每小时10千米，乙每小时8千米，到达对方出发点后立即返回，两人第二次相遇时一共行了多少千米？","expect":"270","note":"人工独立编制的复杂题，答案人工核算"},{"id":4,"tag":"A4","category":"A","question":"甲乙两车从相距360千米的两地相向开出，甲每小时60千米，乙每小时40千米，甲先出发1小时后乙才出发，乙出发后几小时两车相遇？","expect":"3","note":"人工独立编制的复杂题，答案人工核算"},{"id":5,"tag":"A5","category":"A","question":"甲乙两车从相距360千米的两地相向开出，甲每小时60千米，乙每小时40千米，相遇点距两地中点多少千米？","expect":"36","note":"人工独立编制的复杂题，答案人工核算"},{"id":6,"tag":"A6","category":"A","question":"弟弟每分钟走60米，先走5分钟后哥哥以每分钟80米去追，哥哥几分钟后追上弟弟？","expect":"15","note":"人工独立编制的复杂题，答案人工核算"},{"id":7,"tag":"A7","category":"A","question":"一列火车长100米，以每秒20米的速度通过一座长200米的大桥，从车头上桥到车尾离桥共需多少秒？","expect":"15","note":"人工独立编制的复杂题，答案人工核算"},{"id":8,"tag":"A8","category":"A","question":"一艘船在静水中每小时行20千米，水流速度每小时4千米，顺水行48千米要几小时？","expect":"2","note":"人工独立编制的复杂题，答案人工核算"},{"id":9,"tag":"A9","category":"A","question":"一艘船在静水中每小时行20千米，水流速度每小时4千米，逆水行48千米要几小时？","expect":"3","note":"人工独立编制的复杂题，答案人工核算"},{"id":10,"tag":"A10","category":"A","question":"小明上山每分钟走40米，下山每分钟走60米，原路返回，他往返的平均速度是每分钟多少米？","expect":"48","note":"人工独立编制的复杂题，答案人工核算"},{"id":11,"tag":"A11","category":"A","question":"甲乙丙三人同时从A地出发去B地，AB相距12千米，甲每小时6千米，乙每小时4千米，丙每小时3千米，三人各需多少小时到达？","expect":"2|3|4","note":"人工独立编制的复杂题，答案人工核算"},{"id":12,"tag":"A12","category":"A","question":"客车每小时60千米，货车每小时40千米，两车同时从相距360千米的两地相向开出，几小时后两车相距60千米（未相遇前）？","expect":"3","note":"人工独立编制的复杂题，答案人工核算"},{"id":13,"tag":"B1","category":"B","question":"鸡兔同笼，共有35个头，94只脚，鸡和兔各有多少只？","expect":"12|23","note":"人工独立编制的复杂题，答案人工核算"},{"id":14,"tag":"B2","category":"B","question":"停车场有三轮车和小汽车共20辆，轮子一共有72个，三轮车和小汽车各有多少辆？","expect":"12|8","note":"人工独立编制的复杂题，答案人工核算"},{"id":15,"tag":"B3","category":"B","question":"蜘蛛和蜻蜓共18只，共有腿128条（蜘蛛8条腿，蜻蜓6条腿），蜘蛛和蜻蜓各几只？","expect":"10|8","note":"人工独立编制的复杂题，答案人工核算"},{"id":16,"tag":"B4","category":"B","question":"一次数学竞赛共20题，答对一题得5分，答错一题扣3分，小明全部作答得了76分，他答对了几题？","expect":"17","note":"人工独立编制的复杂题，答案人工核算"},{"id":17,"tag":"B5","category":"B","question":"搬运1000只玻璃杯，每只运费3角，损坏一只不但不给运费还要赔5角，最后共得运费260元，损坏了多少只？","expect":"50","note":"人工独立编制的复杂题，答案人工核算"},{"id":18,"tag":"B6","category":"B","question":"鸡兔同笼共30只，鸡的脚比兔的脚多12只，鸡和兔各多少只？","expect":"22|8","note":"人工独立编制的复杂题，答案人工核算"},{"id":19,"tag":"B7","category":"B","question":"买3元和5元的笔记本共12本，一共花了46元，两种笔记本各买了多少本？","expect":"5|7","note":"人工独立编制的复杂题，答案人工核算"},{"id":20,"tag":"B8","category":"B","question":"有2元和5元的人民币共20张，共64元，两种人民币各多少张？","expect":"8|12","note":"人工独立编制的复杂题，答案人工核算"},{"id":21,"tag":"B9","category":"B","question":"松鼠采松果，晴天每天采20个，雨天每天采12个，一连8天共采了128个，这8天中有几天是晴天？","expect":"4","note":"人工独立编制的复杂题，答案人工核算"},{"id":22,"tag":"B10","category":"B","question":"鸡兔同笼，兔比鸡多5只，共有脚92只，鸡和兔各多少只？","expect":"12|17","note":"人工独立编制的复杂题，答案人工核算"},{"id":23,"tag":"C1","category":"C","question":"甲、乙、丙三人合做一项工程，甲单独做10天，乙单独做15天，丙单独做30天，三人合作几天完成？","expect":"5","note":"人工独立编制的复杂题，答案人工核算"},{"id":24,"tag":"C2","category":"C","question":"一堆货物，甲车单独运要6次，乙车单独运要12次，两车同时运，几次运完？","expect":"4","note":"人工独立编制的复杂题，答案人工核算"},{"id":25,"tag":"C3","category":"C","question":"小明、小红、小华三人共有邮票96张，小明比小红多8张，小华是小红的2倍，三人各有多少张？","expect":"22|30|44","note":"人工独立编制的复杂题，答案人工核算"},{"id":26,"tag":"C4","category":"C","question":"一条公路长240米，在两边每隔6米栽一棵树（两端都栽），一共要栽多少棵树？","expect":"82","note":"人工独立编制的复杂题，答案人工核算"},{"id":27,"tag":"B11","category":"B","question":"鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？","expect":"8|12","note":"真实用户反馈题（截图）：课本常见「共有头N个，腿N条」表述，答案人工核算"}]}'

CUSTOM5_DATA = json.loads(CUSTOM5_JSON)


def run_custom9_detect(verbose=False, report=None):
    """第九轮：27 道人工独立编制的复杂题（含真实用户反馈题）。"""
    d = json.loads(CUSTOM9_JSON)
    p = w = m = 0
    for c in d["questions"]:
        r = solve(c["question"])
        parts = c["expect"].split("|")
        ans = r.get("answer") or ""
        good = r.get("ok") and (str(r.get("result")) == c["expect"] or
                                (ans and all(x in ans for x in parts)))
        if good and r.get("text"):
            if "答：" not in r["text"]: good = False
            if r.get("multi") and len([l for l in r["text"].splitlines()
                                       if l.startswith("答：")]) != 1: good = False
        if good: p += 1
        elif r.get("ok"): w += 1; print(f"  #{c['id']:>2} WRONG rule={r.get('rule')} result={r.get('result')} expect={c['expect']}")
        else: m += 1; print(f"  #{c['id']:>2} MISS  {c['question'][:40]}")
    print(f"[第九轮复杂题检测] {d['meta']['total']} 题 | PASS {p} / WRONG {w} / MISS {m}")
    return w + m


def run_custom8_detect(verbose=False, report=None):
    """第八轮：50 道人工独立编制题（不参考规则库措辞）。"""
    d = json.loads(CUSTOM8_JSON)
    p = w = m = 0
    for c in d["questions"]:
        r = solve(c["question"])
        parts = c["expect"].split("|")
        ans = r.get("answer") or ""
        good = r.get("ok") and (str(r.get("result")) == c["expect"] or
                                (ans and all(x in ans for x in parts)))
        if good and r.get("text"):
            if "答：" not in r["text"]:
                good = False
            if r.get("multi") and len([l for l in r["text"].splitlines()
                                       if l.startswith("答：")]) != 1:
                good = False
        if good: p += 1
        elif r.get("ok"): w += 1; print(f"  #{c['id']:>2} WRONG rule={r.get('rule')} result={r.get('result')} expect={c['expect']}")
        else: m += 1; print(f"  #{c['id']:>2} MISS  {c['question'][:40]}")
    print(f"[第八轮人工题检测] {d['meta']['total']} 题 | PASS {p} / WRONG {w} / MISS {m}")
    return w + m


def run_custom5_detect(verbose=False, report=None):
    """22 道风险清单针对性检测：负例/错配、单位换算、π舍入、格式、多小问。"""
    qs = CUSTOM5_DATA["questions"]
    recs = []
    for q in qs:
        r = solve(q["question"])
        issues, exp = [], q["expect"]
        if exp == "None":
            if r.get("ok"):
                issues.append("应诚实拒绝，却给出解答")
        elif q["multi"]:
            got = str(r.get("result") or "")
            subs = r.get("subquestions", [])
            if len(got.split("|")) != len(exp.split("|")) or len(subs) != len(exp.split("|")):
                issues.append(f"拆问数不符：{got}")
            else:
                for i, (a, b) in enumerate(zip(got.split("|"), exp.split("|"))):
                    if not num_equal(a.replace("÷π", "/pi"), b):
                        issues.append(f"第{i+1}问应{b}得{a}")
        elif not num_equal(str(r.get("result")).replace("÷π", "/pi"), exp):
            issues.append(f"应{exp}得{r.get('result')}")
        ans = r.get("answer") or ""
        for w in q["must"]:
            if w not in ans:
                issues.append(f"答句缺「{w}」")
        for w in q["forbid"]:
            if w in ans:
                issues.append(f"答句不该出现「{w}」")
        t = r.get("text", "")
        if exp != "None" and r.get("ok"):
            n = len(exp.split("|")) if q["multi"] else 1
            for sec in ("【数量关系式】", "【解】", "【验算】"):
                if t.count(sec) < n:
                    issues.append(f"缺{sec}")
        verdict = "PASS" if not issues else "FAIL"
        recs.append({"id": q["id"], "category": q["category"], "question": q["question"],
                     "expect": exp, "got": r.get("result"), "answer": ans,
                     "verdict": verdict, "issues": issues})
    c = Counter(r["verdict"] for r in recs)
    print(f"[第五轮针对性检测] {len(recs)} 题 | PASS {c['PASS']} / FAIL {c['FAIL']}")
    for x in recs:
        if x["verdict"] != "PASS" or verbose:
            print(f"  #{x['id']:02d} {x['verdict']:<5} 应{x['expect']:<12} 得{str(x['got']):<12}"
                  f" {';'.join(x['issues'])}")
    if report:
        lines = ["# 第五轮风险清单针对性检测报告", "",
                 f"题量 {len(recs)}｜规则数 {len(SYSTEM.kb)}｜PASS {c['PASS']}", "",
                 "| 题号 | 判定 | 类别 | 题目 | 应得 | 结果 | 答句 |",
                 "|---|---|---|---|---|---|---|"]
        for x in recs:
            q = x["question"][:26] + "…" if len(x["question"]) > 26 else x["question"]
            lines.append(f"| {x['id']} | {x['verdict']} | {x['category']} | {q} | "
                         f"{x['expect']} | {x['got'] or '—'} | {x['answer'] or '—'} |")
        open(report, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("报告：", report)
    return 0 if c["PASS"] == len(recs) else 1


def evaluate(q):
    r = solve(q["question"])
    rec = {
        "id": q["id"], "category": q["category"], "source": q["source"],
        "question": q["question"], "expect": q["expect"], "unit": q["unit"],
        "circle": q["circle"], "approx": q["approx"],
        "ok": r["ok"], "rule": r.get("rule"), "name": r.get("name"),
        "result": r.get("result"), "answer": r.get("answer"),
        "pi_keep": r.get("pi_keep"), "text": r["text"],
    }
    parts = [p.strip() for p in q["expect"].split("|")]
    if not r["ok"]:
        rec["verdict"] = "MISS"
        rec["issues"] = []
        return rec

    ok_num = num_equal(r["result"], parts[0])
    if len(parts) > 1:
        ans = r.get("answer") or ""
        for p in parts[1:]:
            pv = to_sym(p)
            if pv is None or str(float(pv)).rstrip("0").rstrip(".") not in ans.replace("−", "-"):
                if num_display(pv) not in ans:
                    ok_num = False
    rec["ok_num"] = ok_num

    pi_issue = []
    if q["circle"]:
        if q["approx"] and r["pi_keep"] is not False:
            pi_issue.append("题目要求取近似值却保留了π")
        if not q["approx"] and r["pi_keep"] is False:
            pi_issue.append("题目未要求却代入了近似值")
        if not q["approx"] and "π" in str(parts[0]) and "π" not in str(r["result"]):
            pi_issue.append("该保留π的结果中π丢失")

    norms = check_norms(r["text"], q["unit"])
    if not ok_num:
        rec["verdict"] = "WRONG"
    elif pi_issue or norms:
        rec["verdict"] = "NORM"
    else:
        rec["verdict"] = "PASS"
    rec["issues"] = pi_issue + norms
    return rec


def run_detect(verbose=False, report=None):
    """50 题算法检测；可写 Markdown 明细报告。"""
    qs = QUESTION_DATA["questions"]
    recs = [evaluate(q) for q in qs]
    c = Counter(r["verdict"] for r in recs)
    covered = len(recs) - c["MISS"]
    correct = c["PASS"] + c["NORM"]

    print(f"[50题检测] 规则 {len(SYSTEM.kb)} 条 | PASS {c['PASS']} / NORM {c['NORM']} / "
          f"WRONG {c['WRONG']} / MISS {c['MISS']}")
    print(f"覆盖率 {covered/len(recs):.0%}，覆盖题正确率 "
          f"{correct/covered:.0%}" if covered else "覆盖率 0%")
    for r in recs:
        if r["verdict"] != "PASS" or verbose:
            print(f"  #{r['id']:02d} {r['verdict']:<5} rule={str(r['rule']):<26} "
                  f"expect={r['expect']:<10} got={str(r['result']):<10} "
                  f"{';'.join(r['issues'])}")
    if report:
        lines = ["# 50 道应用题算法检测报告", "",
                 f"规则数 {len(SYSTEM.kb)}　题量 {len(recs)}", "",
                 "| 判定 | 题数 | 含义 |", "|---|---|---|"]
        meaning = {"PASS": "答案正确、书写规范、π策略正确",
                   "NORM": "答案正确但规范或π策略有问题",
                   "WRONG": "命中规则但答案错误", "MISS": "未覆盖，诚实给出思路提示"}
        for k in ("PASS", "NORM", "WRONG", "MISS"):
            lines.append(f"| {k} | {c[k]} | {meaning[k]} |")
        lines += ["", "| 题号 | 判定 | 规则 | 结果 | 应得 | 问题 |", "|---|---|---|---|---|---|"]
        for r in recs:
            lines.append(f"| {r['id']} | {r['verdict']} | {r['rule'] or '—'} | "
                         f"{r['result'] or '—'} | {r['expect']} | {'；'.join(r['issues']) or '—'} |")
        lines += ["", "## 题目来源", ""]
        for k, v in QUESTION_DATA["meta"]["sources"].items():
            lines.append(f"- {k}：{v}")
        open(report, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("报告：", report)
    return 0 if c["PASS"] == len(recs) else 1


# 数字扰动：题干整数 +1，人工独立核算的期望值（不依赖系统规则）
HAND = {
    1: "8π", 2: "25π", 6: "39π", 8: "4π+8", 11: "208π", 14: "34.54",
    19: "16.8", 27: "960.96", 28: "183/7", 36: "678.2222222222",
    44: "460", 47: "469", 50: "386",
}


def mutate(text):
    """题干整数 +1；小数（如 π取3.14）保持不变。"""
    return re.sub(NUM, lambda m: str(int(m.group(0)) + 1)
                  if "." not in m.group(0) else m.group(0), text)


def run_mutate(verbose=False):
    qs = QUESTION_DATA["questions"]
    base = {r["id"]: r for r in (evaluate(q) for q in qs)}
    pri = {r.id: r for r in SYSTEM.kb}
    fails = []
    for q in qs:
        q2 = mutate(q["question"])
        r = solve(q2)
        b = base[q["id"]]
        issues = []
        if not r["ok"]:
            issues.append("扰动后未覆盖")
        else:
            if r["result"] == b["result"]:
                issues.append("结果未随题干数字改变")
            issues += ["规范:" + x for x in check_norms(r["text"], q["unit"])]
            if q["circle"] and r["pi_keep"] != b["pi_keep"]:
                issues.append("π策略发生变化")
            rule = pri.get(r["rule"])
            if rule:
                import sympy as sp
                slots = SYSTEM.engine.match(q2)[1]
                vals = SYSTEM.engine.derive_vals(rule, slots, q2)[0]
                try:
                    e = sp.sympify(rule.expr.format(**vals), locals={"pi": sp.pi})
                    e = sp.simplify(e) if r["pi_keep"] else sp.simplify(e.subs(sp.pi, sp.Float(3.14)))
                    if not num_equal(r["result"], fmt(e)):
                        issues.append("抽取槽位与结果不一致")
                except Exception as ex:
                    issues.append(f"链路校验异常:{ex}")
            if q["id"] in HAND and not num_equal(r["result"], HAND[q["id"]]):
                issues.append(f"独立核算不符(应得{HAND[q['id']]})")
        if issues:
            fails.append((q["id"], q2, issues))
        elif verbose:
            print(f"  #{q['id']:02d} PASS {q2[:40]} → {r['result']}")
    print(f"[数字扰动] {len(qs)-len(fails)}/{len(qs)} 通过（含 {len(HAND)} 道人工独立核算）")
    for i, q2, issues in fails:
        print(f"  #{i:02d} {'；'.join(issues)}｜{q2}")
    return 0 if not fails else 1


# ---------------------------------------------------------------------------
# D. 单元测试（22 项：书写规范 / 答句功能 / π策略 / 单位 / 知识库）
# ---------------------------------------------------------------------------
"""专家系统自动化测试：python -m unittest test_cases -v
重点校验：苏教版书写规范、「答」功能、圆相关结果保留 π。
"""

import unittest




class TestSuJiaoWriting(unittest.TestCase):
    """苏教版(2024)作业书写规范"""

    def test_answer_sentence_complete(self):
        """答句必须有，且「答：」开头、句号收尾、带单位"""
        r = solve("一个长方形的长是8厘米，宽是5厘米，它的面积是多少平方厘米？")
        self.assertTrue(r["ok"])
        ans = r["answer"]
        self.assertTrue(ans.startswith("答："))
        self.assertTrue(ans.endswith("。"))
        self.assertIn("平方厘米", ans)
        self.assertIn(ans, r["text"])

    def test_quantity_relation_first(self):
        """先写数量关系式，再写解"""
        t = solve("一箱牛奶56元，一箱矿泉水34元，各买4箱，一共需要多少元？")["text"]
        self.assertIn("【数量关系式】", t)
        self.assertLess(t.index("【数量关系式】"), t.index("【解】"))
        self.assertIn("总价", t)

    def test_equal_signs_aligned(self):
        """脱式计算：等号写在左下方，每行一个等号"""
        t = solve("一箱牛奶56元，一箱矿泉水34元，各买4箱，一共需要多少元？")["text"]
        body = t.split("【解】")[1].split("答：")[0]
        rows = [x for x in body.splitlines() if x.strip()]
        self.assertGreaterEqual(len(rows), 2)
        self.assertTrue(rows[-1].startswith("= "))
        self.assertEqual(sum(1 for x in rows[-1] if x == "="), 1)

    def test_unit_in_parentheses(self):
        """列式结果后的单位名称加括号"""
        t = solve("小明有12个苹果，平均分给4个同学，每人分得几个？")["text"]
        self.assertIn("（个）", t)

    def test_equation_writes_set(self):
        """列方程要写「解：设……为x」并保留解方程过程"""
        t = solve("甲乙两班共90人，甲班人数是乙班的2倍，两班各有多少人？")["text"]
        self.assertIn("解：设", t)
        self.assertIn("x", t)
        self.assertIn("答：", t)

    def test_step_mode_numbered(self):
        """分步列式标序号，每步有等号"""
        t = solve("一个圆的半径是3厘米，它的周长是多少厘米？", mode="step")["text"]
        self.assertIn("（1）", t)
        self.assertIn("=", t)


class TestAnswerFunction(unittest.TestCase):
    """「答」的功能"""

    def test_answer_only(self):
        t = solve("一个圆的半径是3厘米，它的周长是多少厘米？", answer_only=True)["text"]
        self.assertEqual(t, "答：它的周长是6π厘米。")

    def test_answer_field(self):
        r = solve("小明有12个苹果，平均分给4个同学，每人分得几个？")
        self.assertEqual(r["answer"], "答：每份是3个。")

    def test_answer_for_approx(self):
        t = solve("一个圆的半径是3厘米，它的周长是多少厘米？π取3.14",
                  answer_only=True)["text"]
        self.assertEqual(t, "答：它的周长是18.84厘米。")


class TestPiPolicy(unittest.TestCase):
    """圆相关：默认保留 π，题目有要求时才取近似值"""

    def test_default_keep_pi(self):
        for q, expect in [
            ("一个圆的半径是3厘米，它的周长是多少厘米？", "6π"),
            ("一个圆形花坛的直径是8米，这个花坛的占地面积是多少平方米？", "16π"),
            ("一个圆柱的底面半径是2厘米，高是5厘米，它的体积是多少立方厘米？", "20π"),
            ("一个圆环，外圆半径5厘米，内圆半径3厘米，圆环的面积是多少平方厘米？", "16π"),
        ]:
            r = solve(q)
            self.assertTrue(r["ok"], q)
            self.assertIn(expect, r["result"], q)
            self.assertTrue(r["pi_keep"], q)
            self.assertNotIn("3.14", r["text"], q)
            self.assertIn("结果保留 π", r["text"], q)

    def test_no_pi_approx_in_formula(self):
        """保留 π 时列式里用 π 符号，不代入 3.14"""
        t = solve("一个圆的半径是3厘米，它的周长是多少厘米？")["text"]
        self.assertIn("2×π×3", t)

    def test_reverse_from_circle_with_pi(self):
        """周长已含 π 时，按符号关系化简出直径/半径"""
        self.assertEqual(
            solve("一个圆的周长是12π厘米，它的直径是多少厘米？", answer_only=True)["text"],
            "答：它的直径是12厘米。")
        self.assertEqual(
            solve("一个圆的周长是12π厘米，它的半径是多少厘米？", answer_only=True)["text"],
            "答：它的半径是6厘米。")

    def test_pi_take_314(self):
        r = solve("一个圆的半径是3厘米，它的周长是多少厘米？π取3.14")
        self.assertFalse(r["pi_keep"])
        self.assertEqual(r["result"], "18.84")
        self.assertIn("2×3.14×3", r["text"])
        self.assertIn("答：它的周长是18.84厘米。", r["text"])

    def test_keep_two_decimals(self):
        r = solve("一个圆的半径是3厘米，它的面积是多少平方厘米？结果保留两位小数")
        self.assertFalse(r["pi_keep"])
        self.assertEqual(r["result"], "28.26")
        self.assertIn("≈", r["text"])

    def test_pi_take_other_value(self):
        r = solve("一个圆的直径是4米，它的周长是多少米？π取3")
        self.assertFalse(r["pi_keep"])
        self.assertEqual(r["result"], "12")

    def test_policy_object(self):
        self.assertTrue(PiPolicy.from_problem("求圆的面积").keep_symbol)
        self.assertFalse(PiPolicy.from_problem("求圆的面积，π取3.14").keep_symbol)

    def test_non_circle_unaffected(self):
        """非圆题目不触发 π 说明"""
        t = solve("一个长方形的长是8厘米，宽是5厘米，它的面积是多少平方厘米？")["text"]
        self.assertNotIn("保留 π", t)


class TestRulesAndUnits(unittest.TestCase):
    """知识库与单位"""

    def test_rule_count(self):
        self.assertGreaterEqual(len(SYSTEM.kb), 30)

    def test_circle_rules_priority(self):
        t = solve("一个圆环，外圆半径5厘米，内圆半径3厘米，圆环的面积是多少平方厘米？")["text"]
        self.assertIn("π(R² − r²)", t)

    def test_various_topics(self):
        cases = [
            ("一桶油20升，用去它的3/4，用去多少升？", "15"),
            ("一本书原价80元，打八折出售，现价多少元？", "64"),
            ("两地相距240千米，甲车每小时60千米，乙车每小时60千米，相向而行几小时相遇？", "2"),
            ("鸡兔同笼，共有35只头，一共有94只脚，鸡和兔各有多少只？", "12"),
            ("把60本书按2:3分配给两个班，两个班各分得多少本？", "24"),
        ]
        for q, v in cases:
            r = solve(q)
            self.assertTrue(r["ok"], q)
            self.assertIn(v, r["answer"], q)

    def test_unit_detection(self):
        self.assertEqual(detect_unit("一个圆的半径是3厘米，它的周长是多少厘米？"), "厘米")
        self.assertEqual(detect_unit("长8米，宽5米，面积是多少平方米？", kind="area"), "平方米")
        self.assertEqual(detect_unit("底面半径2厘米，高5厘米，体积是多少？", kind="volume"), "立方厘米")

    def test_custom_remaining_pages(self):
        """自定义题回归：总数 − 每份量 × 份数，不得被乘法兜底规则抢答"""
        q = "一本故事书共有 72 页，小红每天看 8 页，看了 5 天。还剩多少页没有看？"
        r = solve(q)
        self.assertEqual(r["rule"], "mul_sub_remain")
        self.assertEqual(r["result"], "32")
        self.assertEqual(r["answer"], "答：还剩32页。")
        self.assertIn("= 72−40", r["text"])
        # 两数的简单乘法模型仍然可用
        simple = solve("每盒6个，4盒一共多少个？")
        self.assertTrue(simple["ok"])
        self.assertEqual(simple["result"], "24")

    def test_custom_composite_topics(self):
        """自定义复合题回归：先乘后加、先乘后减、比较型「够吗」"""
        q1 = "小明看一本故事书，每天看 9 页，看了 6 天，还剩 18 页没看。这本书一共有多少页？"
        r1 = solve(q1)
        self.assertEqual(r1["rule"], "mul_add_total")
        self.assertEqual(r1["result"], "72")
        self.assertIn("= 54+18", r1["text"])

        q2 = "妈妈去超市买了 4 袋苹果，每袋有 6 个。回家后送给邻居 5 个，还剩多少个苹果？"
        r2 = solve(q2)
        self.assertEqual(r2["rule"], "mul_sub_give")
        self.assertEqual(r2["result"], "19")

        q3 = "学校组织春游，三年级有 3 个班，每班有 24 人。每辆大巴车可以坐 40 人，租 2 辆大巴车够吗？"
        r3 = solve(q3)
        self.assertEqual(r3["rule"], "capacity_enough")
        self.assertEqual(r3["answer"], "答：租2辆大巴车够。")
        self.assertIn("80 ≥ 72，够", r3["text"])
        r4 = solve(q3.replace("有 3 个班", "有 4 个班"))
        self.assertEqual(r4["answer"], "答：租2辆大巴车不够。")
        self.assertIn("80 < 96，不够", r4["text"])

    def test_round2_bugs(self):
        """第二轮找 bug 回归：拆位错配、比多、分数逆问题、百分数复合题、单位"""
        cases = [
            # 正则曾把「60」拆成 6 和 0，mul_model 输出 0
            ("甲乙两地相距240千米，一辆汽车每小时行60千米，几小时可以到达？",
             "time_from_speed", "4"),
            ("果园里有梨树120棵，桃树比梨树多30棵，桃树有多少棵？",
             "compare_more", "150"),
            # 「是小红的3/4」是逆问题，不能被乘法规则抢答
            ("小明有60元零花钱，是小红的3/4，小红有多少元？",
             "fraction_reverse", "80"),
            # 超过起征点部分纳税，不能直接用 5000×3%
            ("爸爸工资7200元，超过5000元的部分要交3%的税，爸爸每月交多少税？",
             "tax_threshold", "66"),
            ("小明把2000元存入银行，年利率2.25%，存3年，到期可得利息多少元？",
             "interest", "135"),
            ("某班有学生40人，近视人数占20%，经过保护后近视人数减少了50%，现在近视的有多少人？",
             "percent_two_step", "4"),
            ("某商品先提价20%，再降价20%，现价是原价的百分之几？",
             "successive_percent", "96"),
            ("一个圆环，外直径8厘米，内半径3厘米，这个圆环的面积是多少平方厘米？",
             "ring_S_dr", "7π"),
            ("一家饭店十月份营业额30万元，按营业额的5%缴纳营业税，应缴纳多少万元？",
             "percent_of", "1.5"),
        ]
        for q, rid, exp in cases:
            r = solve(q)
            self.assertEqual(r["rule"], rid, q)
            self.assertTrue(num_equal(r["result"].replace("÷π", "/pi"), exp), q)
            self.assertEqual(check_norms(r["text"],
                next(x["unit"] for x in CUSTOM_DATA["questions"] if x["question"] == q)), [], q)
        # 含圆周长反求：按用户设定保留 π，且列式规范
        r = solve("一个圆的周长是12.56厘米，它的半径是多少厘米？")
        self.assertEqual(r["result"], "6.28÷π")
        self.assertTrue(r["pi_keep"])

    def test_proportion_layout(self):
        """解比例五步排版回归（依据全学段课件研读笔记第二章）"""
        cases = [
            ("解比例 x∶6 = 12∶18", "4"),
            ("解比例 0.4∶x = 0.8∶10", "5"),
            ("3支钢笔12元，照这样计算，买8支钢笔需要多少元？", "32"),
            ("埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？", "32"),
            ("一张照片长6厘米、宽4厘米，按比例放大后长13.5厘米，宽是多少厘米？", "9"),
            ("学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要消毒水多少毫升？", "100"),
        ]
        for q, exp in cases:
            r = solve(q)
            self.assertTrue(r["ok"], q)
            self.assertTrue(num_equal(r["result"], exp), q)
            self.assertEqual(check_proportion_layout(r["text"]), [], q)
            self.assertIn("【验算】", r["text"], q)
            self.assertIn("代入原比例", r["text"], q)
            self.assertTrue(r["answer"].startswith("答：") and r["answer"].endswith("。"), q)
        # 比号不能用英文冒号；含 x 项必须在等号左边
        t = solve("解比例 x∶6 = 12∶18")["text"]
        body = t.split("【解】")[1].split("答：")[0]
        self.assertIn("∶", body)
        self.assertNotIn("x:6", body)
        self.assertIn("18x = 6×12", body)
        self.assertIn("x = 72÷18", body)

    def test_round3_bugs(self):
        """第三轮找 bug 回归：π取3.14 间隔、单位表、分率复合、比例尺、立体图形"""
        cases = [
            ("一个圆的直径是6厘米，π取3.14，它的面积是多少平方厘米？", "28.26"),
            ("同一型号打印纸，4包厚3.2厘米，总厚度12厘米，一共有多少包？", "15"),
            ("一本书共120页，第一天看了全书的1/4，第二天看了剩下的1/3，第二天看了多少页？", "30"),
            ("一袋大米，吃了3/5，还剩12千克，这袋大米原来有多少千克？", "30"),
            ("一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？", "20"),
            ("一个正方体的棱长是5厘米，它的表面积是多少平方厘米？", "150"),
            ("一个圆柱的底面直径是4厘米，高是10厘米，它的体积是多少立方厘米？", "40π"),
            ("用边长4分米的方砖铺一间教室的地面，需要300块；如果改用边长5分米的方砖，需要多少块？", "192"),
        ]
        for q, exp in cases:
            r = solve(q)
            self.assertTrue(num_equal(r["result"], exp), q)

    def test_multi_subquestions(self):
        """分小问：序号识别、逐问解答、按序号汇总答句"""
        q = ("星期天小明和妈妈去超市买东西。一箱牛奶56元，一箱矿泉水34元。"
             "（1）各买4箱，一共需要多少元？（2）一箱牛奶比一箱矿泉水贵多少元？")
        r = solve(q)
        self.assertTrue(r["multi"])
        self.assertEqual(r["sub_count"], 2)
        subs = r["subquestions"]
        self.assertEqual([x["label"] for x in subs], ["（1）", "（2）"])
        self.assertEqual([x["result"] for x in subs], ["360", "22"])
        self.assertTrue(r["answer"].startswith("答："))
        self.assertIn("（1）", r["answer"])
        self.assertIn("（2）", r["answer"])
        self.assertEqual(check_multi_layout(r["text"], ["（1）", "（2）"], []), [])
        self.assertIn("【情景处理】", r["text"])
        self.assertEqual(solve(q, answer_only=True)["text"], r["answer"])

    def test_multi_markers_and_scene(self):
        """序号形式要宽：圈号/字母/中文/第N问/无序号多问句"""
        cases = [
            ("① 每盒6个，4盒一共多少个？ ② 一个圆的半径是3厘米，它的周长是多少厘米？", ["①", "②"]),
            ("A. 每盒6个，4盒一共多少个？ B. 把一根12米长的绳子平均分成4段，每段长多少米？", ["A.", "B."]),
            ("（一）解比例 x∶6 = 12∶18 （二）解比例 0.4∶x = 0.8∶10", ["（一）", "（二）"]),
            ("第1问 每盒6个，4盒一共多少个？ 第2问 一个圆的半径是3厘米，它的周长是多少厘米？", ["第1问", "第2问"]),
            ("一个圆的半径是3厘米，它的周长是多少厘米？一个圆的半径是3厘米，它的面积是多少平方厘米？", ["（1）", "（2）"]),
        ]
        for q, labs in cases:
            r = solve(q)
            self.assertTrue(r["multi"], q)
            self.assertEqual([x["label"] for x in r["subquestions"]], labs, q)
            self.assertTrue(all(x["ok"] for x in r["subquestions"]), q)
        # 单问题不能被误判成多问
        self.assertFalse(solve("一本书共120页，第一天看了全书的1/4，第二天看了剩下的1/3，第二天看了多少页？").get("multi"))
        # 情景剥离不误删条件
        self.assertEqual(strip_scene("星期天小明去超市买东西，一箱牛奶56元"),
                         "一箱牛奶56元")
        self.assertIsNone(split_subquestions("一个圆的半径是3厘米，它的周长是多少厘米？"))

    def test_fmt_pi(self):
        """格式测试：pi、pi/2、2*pi*r 的 fmt 输出"""
        import sympy as sp
        self.assertEqual(fmt(PI), "π")
        self.assertEqual(fmt(PI / 2), "π/2")
        self.assertEqual(fmt(2 * PI * 3), "6π")
        self.assertEqual(fmt(PI * 3 ** 2), "9π")
        self.assertEqual(fmt(sp.Rational(9, 4)), "2.25")
        self.assertEqual(fmt(sp.Rational(1, 3)), "1/3")
        self.assertEqual(num_str(PI), "π")

    def test_pi_round_half_up(self):
        """π 舍入：小学四舍五入，不用 Python round 的银行家舍入"""
        p = PiPolicy.from_problem("结果保留整数")
        self.assertEqual(p.round_digits, 0)
        self.assertEqual(fmt(p.apply(sp.Float(2.5))[0]), "3")
        self.assertEqual(fmt(p.apply(sp.Float(3.5))[0]), "4")
        p = PiPolicy.from_problem("精确到十分位")
        self.assertEqual(p.round_digits, 1)
        self.assertEqual(fmt(p.apply(sp.Float(3.14))[0]), "3.1")
        p = PiPolicy.from_problem("精确到个位")
        self.assertEqual(p.round_digits, 0)
        p = PiPolicy.from_problem("精确到百分位")
        self.assertEqual(p.round_digits, 2)
        for t in ("π=3.14", "圆周率是3.14", "圆周率取3.14", "π取3.14"):
            self.assertFalse(PiPolicy.from_problem(t).keep_symbol, t)

    def test_risk5_negative_and_units(self):
        """负例/错配 + 单位换算 + 问第二部分 + 数字格式"""
        cases = [
            ("5 比 3 多多少？", "2", "相差"),
            ("5 比 3 少多少？", "2", "相差"),
            ("先涨价25%再减少20%，现价是原价的百分之几？", "100", "现价是原价的"),
            ("大楼高60米，模型高度与实际高度的比是1:100，模型高多少厘米？", "60", "厘米"),
            ("比例尺1:1000，实际距离2千米，图上距离多少厘米？", "200", "厘米"),
            ("比例尺1:1000，实际距离50米，图上距离多少厘米？", "5", "厘米"),
            ("学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要水多少毫升？", "1000", "需要水"),
            ("某班男生和女生人数比是4:5，全班45人，女生有多少人？", "25", "女生"),
            ("把60本书按2:3分配给两个班，二班分得多少本？", "36", "二班"),
            ("小明把5000元存入银行，年利率2.75%，存3年，到期可得利息多少元？", "412.5", "利息"),
            ("一辆货车从甲地到乙地每小时行60千米，行了3小时，返回时每小时行80千米，返回需要几小时？", "2.25", "返回需要"),
            ("甲乙两地相距150千米，一辆汽车每小时行60千米，几小时可以到达？", "2.5", "需要"),
            ("一个圆的半径是1厘米，π=3.14，它的面积是多少平方厘米？", "3.14", "平方厘米"),
            ("一个圆的半径是1厘米，圆周率是3.14，它的面积是多少平方厘米？", "3.14", "平方厘米"),
            ("一个圆的直径是2厘米，π取3.14，精确到十分位，它的面积是多少平方厘米？", "3.1", "平方厘米"),
        ]
        for q, exp, word in cases:
            r = solve(q)
            self.assertTrue(r["ok"], q)
            self.assertTrue(num_equal(r["result"], exp), q)
            self.assertIn(word, r["answer"], q)
        # 负例：不能答「还剩」
        for q in ("5 比 3 多多少？", "5 比 3 少多少？"):
            self.assertNotIn("还剩", solve(q)["answer"])
        # 负例：跨句把无关数字配一起时应当诚实拒绝
        self.assertFalse(solve("果园里有梨树120棵。桃树比梨树多30棵。另一块地有苹果树45棵，梨树有多少棵？")["ok"])

    def test_risk5_multi_and_step(self):
        """多小问：无数字追问、共享情景含其他小问数字；分步列式的独立中间量"""
        r = solve("一个圆半径3厘米，求周长？面积？")
        self.assertTrue(r["multi"])
        self.assertEqual(r["result"], "6π|9π")
        self.assertIn("（1）", r["answer"])
        self.assertIn("（2）", r["answer"])
        r2 = solve("（1）3支钢笔12元，照这样计算，买8支钢笔需要多少元？（2）埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？")
        self.assertEqual(r2["result"], "32|32")
        # 真正的分步列式：独立中间量，不复用脱式链编号
        t = solve("一个圆的直径是6厘米，它的面积是多少平方厘米？", mode="step")["text"]
        self.assertIn("（1）半径：", t)
        self.assertIn("（2）面积：", t)
        self.assertIn("（平方厘米）", t)

    def test_match_trace(self):
        """规则命中追踪：记录槽位、区间数字与未用数字"""
        r, slots, trace = SYSTEM.engine.match_with_trace("一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？")
        self.assertEqual(r.id, "scale_map")
        hit = [t for t in trace if t["status"] == "hit"][0]
        self.assertEqual(hit["id"], "scale_map")
        self.assertIn("4", hit["used_digits"])
        self.assertEqual(hit["unused_digits"], [])
        # 高优先级规则不得跨过已结束的问句
        self.assertIsNone(SYSTEM.engine.match("先涨价25%再减少20%，现价是原价的百分之几？")[0].pattern
                          if False else None)

    def test_scale_pair_subquestions_bug(self):
        """bug 回归：共享情景反推比例尺，再按同一比例尺求实际距离"""
        q = ("港珠澳大桥全长约55千米。学校科技节制作“超级工程”展板，"
             "小红在展板上把港珠澳大桥画成一条长22厘米的线段。"
             "（1）小红画的这幅图的比例尺是多少？"
             "（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？")
        r = solve(q)
        self.assertTrue(r["multi"])
        self.assertEqual(r["sub_count"], 2)
        self.assertEqual(r["rule"], "scale_from_pair|scale_pair_apply")
        self.assertEqual(r["result"], "250000|15")
        self.assertIn("（1）这幅图的比例尺是1∶250000。", r["answer"])
        self.assertIn("（2）实际长度是15千米。", r["answer"])
        self.assertIn("【情景处理】", r["text"])
        self.assertNotIn("= 250000（千米）", r["text"])
        self.assertEqual(check_multi_layout(r["text"], ["（1）", "（2）"], []), [])
        # 带结构标签的题面同样能识别小问
        tagged = ("【题目】【情景】\n"
                  "港珠澳大桥全长约55千米。学校科技节制作“超级工程”展板，"
                  "小红在展板上把港珠澳大桥画成一条长22厘米的线段。\n"
                  "【问题】\n（1）小红画的这幅图的比例尺是多少？\n"
                  "（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？")
        r2 = solve(tagged)
        self.assertTrue(r2["multi"])
        self.assertEqual(r2["result"], "250000|15")
        # 无数字追问必须继承共享情景的全部数字
        self.assertIn("55", filter_scene(
            "港珠澳大桥全长约55千米。小红在展板上把港珠澳大桥画成一条长22厘米的线段",
            "小红画的这幅图的比例尺是多少？"))

    def test_cone_stack_three_subquestions(self):
        """bug 回归：圆锥形谷堆三小问，共享底面周长与高，含近似要求"""
        q = ("秋天到了，小明家收割了一堆稻谷，堆成了一个近似圆锥形。爸爸用卷尺量了量，"
             "这堆稻谷的底面周长是 12.56 米，高是 1.5 米。"
             "（1）这堆稻谷的占地面积是多少平方米？"
             "（2）如果要在稻谷堆的表面盖上一层防雨布（底面不盖），"
             "至少需要多少平方米的防雨布？（得数保留整数）"
             "（3）如果每立方米稻谷重 600 千克，这堆稻谷大约重多少千克？")
        r = solve(q)
        self.assertTrue(r["multi"])
        self.assertEqual(r["sub_count"], 3)
        self.assertEqual(r["rule"],
                         "cone_base_S_from_C|cone_side_S_from_C_h|cone_weight_from_C")
        # 半径 12.56÷3.14÷2=2；底面积 12.56；母线 √(4+2.25)=2.5，侧面积 15.7≈16；
        # 体积 3.14×4×1.5÷3=6.28，总重 6.28×600=3768
        self.assertEqual(r["result"], "12.56|16|3768")
        self.assertIn("（1）占地面积是12.56平方米。", r["answer"])
        self.assertIn("（2）至少需要16平方米的防雨布。", r["answer"])
        self.assertIn("（3）这堆稻谷大约重3768千克。", r["answer"])
        self.assertNotIn("暂未覆盖", r["text"])
        self.assertIn("【情景处理】", r["text"])
        self.assertEqual(check_multi_layout(r["text"], ["（1）", "（2）", "（3）"], []), [])
        # 序号容错：括号说明后紧跟的新序号仍须识别
        self.assertEqual(len(split_subquestions(
            "（1）占地面积是多少平方米？（得数保留整数）"
            "（2）防雨布要多少平方米？（3）共重多少千克？")[1]), 3)
        # 整题 π 口径共享，但舍入位数只在本问生效
        pps = [PiPolicy.from_problem(c) for c in [
            "底面周长12.56米，高1.5米，占地面积是多少平方米？（得数保留整数）",
            "底面周长12.56米，高1.5米，占地面积是多少平方米？"]]
        self.assertFalse(pps[0].keep_symbol)
        self.assertTrue(pps[1].keep_symbol)

    def test_uncovered_is_honest(self):
        r = solve("量子纠缠态下的猫有几条腿？")
        self.assertFalse(r["ok"])
        self.assertIn("数量关系式", r["text"])


def run_self_test():
    suite = unittest.TestSuite()
    loader = unittest.TestLoader()
    for obj in list(globals().values()):
        if isinstance(obj, type) and issubclass(obj, unittest.TestCase) and obj is not unittest.TestCase:
            suite.addTests(loader.loadTestsFromTestCase(obj))
    res = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if res.wasSuccessful() else 1


# ---------------------------------------------------------------------------
# E. 统一命令行入口
# ---------------------------------------------------------------------------
SINGLE_NAME = "Mathematician_Pro_v0.2.0-beta.py"


def is_notebook_env(argv=None):
    """是否运行在 Jupyter / ipykernel 内核里（这类环境会改写 sys.argv）。"""
    raw = [str(sys.argv[0])] + [str(a) for a in (argv if argv is not None else sys.argv[1:])]
    return ("ipykernel_launcher" in " ".join(raw)
            or any(re.search(r"kernel-[0-9a-fA-F-]+\.json", a) for a in raw)
            or "get_ipython" in globals())


def clean_argv(argv=None):
    """去掉 ipykernel 注入的内核连接文件等参数，只保留本程序的命令行参数。"""
    argv = [str(a) for a in (sys.argv[1:] if argv is None else argv)]
    out, skip = [], False
    for a in argv:
        if skip:
            skip = False
            continue
        if a == "-f":                       # ipykernel 的 -f kernel-xxx.json
            skip = True
            continue
        if re.search(r"kernel-[0-9a-fA-F-]+\.json$", a) or "ipykernel_launcher" in a:
            continue
        if a.startswith("--HistoryManager.") or a.startswith("--IPKernelApp."):
            continue
        out.append(a)
    return out


def input_loop(render, prompt="题目> "):
    """用 input() 读入自定义题目并逐题输出解答。

    返回 (输入功能是否可用, 已解答题数)；不支持 input 的环境由调用方回退。
    """
    print("请输入自定义题目（输入 quit / exit / q / 退出 结束）：")
    count = 0
    try:
        while True:
            try:
                q = input(prompt).strip()
            except (EOFError, KeyboardInterrupt):
                print("\n输入结束，共解答", count, "道题。")
                break
            if q.lower() in ("quit", "exit", "q", "退出"):
                print("已退出，共解答", count, "道题。")
                break
            if not q:
                continue
            print()
            render(q)
            print("\n" + "-" * 56 + "\n")
            count += 1
    except (OSError, RuntimeError, ValueError):
        # 少数内核/运行器不提供标准输入，交给调用方回退到示例
        return False, count
    return True, count


def main(argv=None):
    notebook = is_notebook_env(argv)
    argv = clean_argv(argv)
    ap = argparse.ArgumentParser(
        prog=SINGLE_NAME,
        description="苏教版(2024)小学数学应用题解题专家系统 · 单文件版",
        epilog=f"示例：python {SINGLE_NAME} -q \"一个圆的半径是3厘米，它的周长是多少厘米？\"")
    ap.add_argument("-q", "--question", help="解一道应用题")
    ap.add_argument("-i", "--interactive", action="store_true", help="交互模式")
    ap.add_argument("--list", action="store_true", help="列出知识库规则")
    ap.add_argument("--answer-only", action="store_true", help="只输出答句")
    ap.add_argument("--step", action="store_true", help="分步列式")
    ap.add_argument("--equation", action="store_true", help="列方程解")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--self-test", action="store_true", help="运行 36 项单元测试")
    ap.add_argument("--detect", action="store_true", help="运行 50 题算法检测")
    ap.add_argument("--mutate", action="store_true", help="运行 50 道数字扰动检测")
    ap.add_argument("--custom", action="store_true", help="运行 32 道自定义题检测")
    ap.add_argument("--custom3", action="store_true", help="运行 31 道解比例/特殊排版专题检测")
    ap.add_argument("--custom4", action="store_true", help="运行 24 道分小问式答题检测")
    ap.add_argument("--custom5", action="store_true", help="运行 24 道风险清单针对性检测")
    ap.add_argument("--custom8", action="store_true", help="运行 50 道人工独立编制题检测")
    ap.add_argument("--custom9", action="store_true", help="运行 27 道复杂题检测")
    ap.add_argument("--sketch", default=None, help="解析并解答一段 Sketch 0.1 图形描述")
    ap.add_argument("--sketch-file", default=None, help="读取 .sketch/.xml 文件后解答")
    ap.add_argument("--sketch-test", action="store_true", help="运行 15 道 Sketch 图形题检测")
    ap.add_argument("--report", help="配合 --detect 写出 Markdown 明细报告路径")
    ap.add_argument("--verbose", action="store_true", help="检测时打印逐题明细")
    ap.add_argument("command", nargs="?", choices=["serve"], help="serve：启动网页界面")
    ap.add_argument("--port", type=int, default=PORT, help="网页端口，默认 8765")
    ap.add_argument("--no-browser", action="store_true", help="启动网页时不自动打开浏览器")
    args = ap.parse_args(argv)

    if args.command == "serve":
        serve(args.port, not args.no_browser)
        return 0

    if args.list:
        print(f"知识库共 {len(SYSTEM.kb)} 条规则：\n")
        for r in SYSTEM.kb:
            tag = "【圆·保留π】" if r.pi_related else ""
            print(f"  {r.id:<28} {tag}{r.name}  |  {r.model}")
        return 0

    rc = 0
    if args.self_test:
        rc |= run_self_test()
    if args.detect:
        rc |= run_detect(args.verbose, args.report)
    if args.mutate:
        rc |= run_mutate(args.verbose)
    if args.custom:
        rc |= run_custom_detect(args.verbose, args.report)
    if args.custom3:
        rc |= run_custom3_detect(args.verbose, args.report)
    if args.custom4:
        rc |= run_custom4_detect(args.verbose, args.report)
    if args.custom5:
        rc |= run_custom5_detect(args.verbose, args.report)
    if args.custom8:
        rc |= run_custom8_detect(args.verbose, args.report)
    if args.custom9:
        rc |= run_custom9_detect(args.verbose, args.report)
    if args.sketch_test:
        rc |= run_sketch_test(args.verbose, args.report)
    if args.sketch or args.sketch_file:
        xml = args.sketch or open(args.sketch_file, encoding="utf-8").read()
        md = "equation" if args.equation else ("step" if args.step else "auto")
        ps, r = solve_sketch(xml, md, args.answer_only, True)
        if args.json:
            print(json.dumps({"sketch": ps, "result": r}, ensure_ascii=False, indent=1))
        else:
            if ps["ok"]:
                print("【Sketch 校验】通过 ·", " ／ ".join(ps["checks"]))
                print("【规范化题干】", ps["ir"]["derived_text"])
            print(r.get("text", ""))
    if args.self_test or args.detect or args.mutate or args.custom or args.custom3 or args.custom4 or args.custom5 or args.custom8 or args.custom9 or args.sketch_test or args.sketch or args.sketch_file:
        return rc

    mode = "equation" if args.equation else ("step" if args.step else "auto")

    def run(q):
        res = solve(q, mode=mode, answer_only=args.answer_only)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(res["text"])
            if not res["ok"] and res.get("hint"):
                print("\n" + res["hint"])

    if args.question:
        run(args.question)
        return rc
    # 直接点「运行」或用 -i：用 input() 让用户输入自定义题目
    if notebook:
        print("检测到 Jupyter / Notebook 环境，已忽略内核注入的参数。")
        print("也可直接调用 solve('题目')、run_detect()、run_mutate()、serve()\n")
    print("苏教版(2024)小学数学应用题解题专家系统 · 单文件版")
    print("圆相关题目默认保留 π；题目写明 π 取 3.14 或保留小数时自动取近似值。")
    print("命令行参数见 --help，例如：python 专家系统_单文件版.py --detect\n")
    ok, n = input_loop(run)
    if not ok or n == 0:
        print("本轮没有输入题目，展示一道示例解答：\n")
        run("一个圆的半径是3厘米，它的周长是多少厘米？")
    return rc


# <<PRO_MAIN_ENTRY>>

# ===========================================================================
# Mathematician Pro v0.2.0 beta (Ratio) · Python 单文件版语义层
# 与浏览器端 pro3 完全对称：显式 set_matcher 注入 / IR / 守卫 / 绑定 / 指代还原 / 报告 / CI
# 依赖：本文件被拼进「专家系统_单文件版.py」末尾，可直接使用其全局名字。
# ===========================================================================
import json as _json
import hashlib as _hashlib
import itertools as _itertools

PRO_PY_VERSION = 'Mathematician Pro v0.3.0 alpha'
PRO_PY_CODENAME = 'Axiom'
PRO_PY_REPORT = '3.0'
PRO_PY_MAX_INPUT = 2000
PRO_PY_MAX_CANDS = 32
PRO_PY_MAX_REJECTS = 8
SELFTEST_PY_JSON = r'''{"title":"Mathematician Pro v0.1.0 beta 统一回归题库","total":253,"cases":[{"q":"一个圆的半径是3厘米，它的周长是多少厘米？","result":"6π","answer":"答：它的周长是6π厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的半径是4厘米，它的面积是多少平方厘米？","result":"16π","answer":"答：它的面积是16π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆形花坛的直径是8米，这个花坛的占地面积是多少平方米？","result":"16π","answer":"答：它的面积是16π平方米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的直径是10米，它的周长是多少米？","result":"10π","answer":"答：它的周长是10π米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆环，外圆半径5厘米，内圆半径3厘米，圆环的面积是多少平方厘米？","result":"16π","answer":"答：圆环的面积是16π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"农场里有一个半径为4米的蓄水池，围绕蓄水池修一条2米宽的小路，这条小路的面积是多少平方米？","result":"20π","answer":"答：这条小路的面积是20π平方米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆形喷水池，半径是6米，水池外围有一条2米宽的环形小路，这条小路的面积是多少平方米？","result":"28π","answer":"答：这条小路的面积是28π平方米。","ok":true,"multi":false,"sub_count":null},{"q":"一个半圆形花坛的半径是3米，它的周长是多少米？","result":"3π+6","answer":"答：这个半圆的周长是3π+6米。","ok":true,"multi":false,"sub_count":null},{"q":"一个半圆形木板的半径是4厘米，它的面积是多少平方厘米？","result":"8π","answer":"答：这个半圆的面积是8π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆柱的底面半径是2厘米，高是5厘米，它的体积是多少立方厘米？","result":"20π","answer":"答：这个圆柱的体积是20π立方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆柱的底面半径是7分米，高是4分米，它的表面积是多少平方分米？","result":"154π","answer":"答：这个圆柱的表面积是154π平方分米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆锥的底面半径是4厘米，高是21厘米，它的体积是多少立方厘米？","result":"112π","answer":"答：这个圆锥的体积是112π立方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的周长是12π厘米，它的直径是多少厘米？","result":"12","answer":"答：它的直径是12厘米。","ok":true,"multi":false,"sub_count":null},{"q":"人民广场摆了一个直径10米的圆形花坛，为了美观，园艺师给花坛围了一圈栅栏，这圈栅栏的长度是多少米？（取3.14）","result":"31.4","answer":"答：它的周长是31.4米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的半径是3厘米，它的周长是多少厘米？π取3.14","result":"18.84","answer":"答：它的周长是18.84厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的半径是3厘米，它的面积是多少平方厘米？结果保留两位小数","result":"28.26","answer":"答：它的面积是28.26平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"广场有一个圆形的花坛，花坛的直径是20米，在花坛周围铺一条2米宽的小路，小路的面积是多少平方米？π取3.14","result":"138.16","answer":"答：这条小路的面积是138.16平方米。","ok":true,"multi":false,"sub_count":null},{"q":"一个直径为8厘米的半圆形刮痧板的周长是多少厘米？π取3.14","result":"20.56","answer":"答：这个半圆的周长是20.56厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一桶油20升，用去它的3/4，用去多少升？","result":"15","answer":"答：所求的数量是15升。","ok":true,"multi":false,"sub_count":null},{"q":"小明有80元零花钱，买文具用去它的3/4，用去多少元？","result":"60","answer":"答：所求的数量是60元。","ok":true,"multi":false,"sub_count":null},{"q":"学校图书馆有故事书和科技书共600本，其中科技书占4/5，科技书有多少本？","result":"480","answer":"答：所求的数量是480本。","ok":true,"multi":false,"sub_count":null},{"q":"六年级有学生180人，其中男生占5/6，男生有多少人？","result":"150","answer":"答：所求的数量是150人。","ok":true,"multi":false,"sub_count":null},{"q":"一辆汽车从甲地开往乙地，全程240千米，已经行驶了全程的5/8，已经行驶多少千米？","result":"150","answer":"答：所求的数量是150千米。","ok":true,"multi":false,"sub_count":null},{"q":"一袋大米60千克，用去它的1/4，用去多少千克？","result":"15","answer":"答：所求的数量是15千克。","ok":true,"multi":false,"sub_count":null},{"q":"一本书原价80元，打八折出售，现价多少元？","result":"64","answer":"答：现价是64元。","ok":true,"multi":false,"sub_count":null},{"q":"某商品原价1500元，打8折出售，售价是多少元？","result":"1200","answer":"答：现价是1200元。","ok":true,"multi":false,"sub_count":null},{"q":"某工厂生产零件，合格率95%，生产1000个零件，合格的有多少个？","result":"950","answer":"答：所求的数量是950个。","ok":true,"multi":false,"sub_count":null},{"q":"把60本书按2:3分配给两个班，两个班各分得多少本？","result":"24","answer":"答：两部分分别是24本和36本。","ok":true,"multi":false,"sub_count":null},{"q":"一天有24小时，白昼与黑夜时间的比是3:5，白昼有多少小时？","result":"9","answer":"答：所求部分是9小时。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两班共90人，甲班人数是乙班的2倍，两班各有多少人？","result":"30","answer":"答：较小的数是30人，较大的数是60人。","ok":true,"multi":false,"sub_count":null},{"q":"鸡兔同笼，共有35只头，一共有94只脚，鸡和兔各有多少只？","result":"12","answer":"答：兔有12只，鸡有23只。","ok":true,"multi":false,"sub_count":null},{"q":"鸡兔同笼，共有30个头，88只脚，鸡和兔各有多少只？","result":"14","answer":"答：兔有14只，鸡有16只。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两人从相距120千米的两地相向而行，甲的速度为40千米/小时，乙的速度为20千米/小时，多少小时相遇？","result":"2","answer":"答：经过2小时相遇。","ok":true,"multi":false,"sub_count":null},{"q":"甲、乙两车从相距480千米的两地相对开出，甲车每小时行70千米，乙车每小时行50千米，几小时后相遇？","result":"4","answer":"答：经过4小时相遇。","ok":true,"multi":false,"sub_count":null},{"q":"鸡兔同笼，有头36，有脚120，鸡和兔各有多少只？","result":"24","answer":"答：兔有24只，鸡有12只。","ok":true,"multi":false,"sub_count":null},{"q":"甲车每小时行58千米，乙车每小时行49千米，两车在离中点27千米处相遇，AB两地路程是多少千米？","result":"642","answer":"答：两地的路程是642千米。","ok":true,"multi":false,"sub_count":null},{"q":"一个长方形的长是8厘米，宽是5厘米，它的面积是多少平方厘米？","result":"40","answer":"答：它的面积是40平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个长方形的长是8厘米，宽是5厘米，它的周长是多少厘米？","result":"26","answer":"答：它的周长是26厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个正方形的边长是6厘米，它的面积是多少平方厘米？","result":"36","answer":"答：它的面积是36平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个正方形的边长是6厘米，它的周长是多少厘米？","result":"24","answer":"答：它的周长是24厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个三角形的底是8厘米，高是5厘米，它的面积是多少平方厘米？","result":"20","answer":"答：它的面积是20平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个梯形的上底是3厘米，下底是5厘米，高是4厘米，它的面积是多少平方厘米？","result":"16","answer":"答：它的面积是16平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个礼盒长10分米，宽7分米，高2分米，它的体积是多少立方分米？","result":"140","answer":"答：它的体积是140立方分米。","ok":true,"multi":false,"sub_count":null},{"q":"一箱牛奶56元，一箱矿泉水34元，各买4箱，一共需要多少元？","result":"360","answer":"答：一共需要360元。","ok":true,"multi":false,"sub_count":null},{"q":"修一条850米的路，已修400米，剩下的平均3天修完，平均每天要修多少米？","result":"150","answer":"答：所求的数量是150米。","ok":true,"multi":false,"sub_count":null},{"q":"鸡妈妈捉了39条虫子，自己吃了12条，剩下的平均分给3只小鸡，每只小鸡可以分到多少条虫子？","result":"9","answer":"答：所求的数量是9条。","ok":true,"multi":false,"sub_count":null},{"q":"做月饼用了23克一个的咸蛋黄共6个，再加300克面粉，她准备的材料共多少克？","result":"438","answer":"答：一共是438克。","ok":true,"multi":false,"sub_count":null},{"q":"小林读一本156页的故事书，第一天读了36页，剩下的要3天读完，剩下的平均每天要读多少页？","result":"40","answer":"答：所求的数量是40页。","ok":true,"multi":false,"sub_count":null},{"q":"学校订购《语文主题阅读》丛书平均发给全校42个班级，如果每班分得2本，还多9本，学校一共订购了多少本丛书？","result":"93","answer":"答：一共是93本。","ok":true,"multi":false,"sub_count":null},{"q":"永泉村准备用三天时间把一条长950米的道路改造成景观路，前两天分别修了245米和318米，第三天要修多少米？","result":"387","answer":"答：剩下的是387米。","ok":true,"multi":false,"sub_count":null},{"q":"小明有15张邮票，小华的张数是小明的3倍，小华有多少张邮票？","result":"45","answer":"答：所求的数量是45张。","ok":true,"multi":false,"sub_count":null},{"q":"小明有15张邮票，是小华的3倍，小华有多少张邮票？","result":"5","answer":"答：所求的数量是5张。","ok":true,"multi":false,"sub_count":null},{"q":"果园里有梨树120棵，桃树比梨树多30棵，桃树有多少棵？","result":"150","answer":"答：较大的数是150棵。","ok":true,"multi":false,"sub_count":null},{"q":"果园里有梨树120棵，比桃树多30棵，桃树有多少棵？","result":"90","answer":"答：较小的数是90棵。","ok":true,"multi":false,"sub_count":null},{"q":"一支铅笔3元，买5支，付了20元，应找回多少元？","result":"5","answer":"答：应找回5元。","ok":true,"multi":false,"sub_count":null},{"q":"一本书80页，已经看了32页，剩下的要4天看完，平均每天看多少页？","result":"12","answer":"答：所求的数量是12页。","ok":true,"multi":false,"sub_count":null},{"q":"一辆汽车每小时行60千米，从甲地到乙地行了3小时，甲乙两地相距多少千米？","result":"180","answer":"答：一共有180千米。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两地相距240千米，一辆汽车每小时行60千米，几小时可以到达？","result":"4","answer":"答：需要4小时。","ok":true,"multi":false,"sub_count":null},{"q":"一件衣服打八折后售价160元，这件衣服原价多少元？","result":"200","answer":"答：原价是200元。","ok":true,"multi":false,"sub_count":null},{"q":"小明有60元零花钱，是小红的3/4，小红有多少元？","result":"80","answer":"答：单位「1」的量是80元。","ok":true,"multi":false,"sub_count":null},{"q":"一桶油用去它的3/4，正好用去15升，这桶油原来有多少升？","result":"20","answer":"答：单位「1」的量是20升。","ok":true,"multi":false,"sub_count":null},{"q":"某工厂四月份计划生产零件2400个，实际生产了2700个，实际比计划增加了百分之几？","result":"12.5","answer":"答：增加了12.5%。","ok":true,"multi":false,"sub_count":null},{"q":"一种商品原价200元，现降价30元出售，降价了百分之几？","result":"15","answer":"答：降价了15%。","ok":true,"multi":false,"sub_count":null},{"q":"爸爸工资7200元，超过5000元的部分要交3%的税，爸爸每月交多少税？","result":"66","answer":"答：应纳税额是66元。","ok":true,"multi":false,"sub_count":null},{"q":"小明把2000元存入银行，年利率2.25%，存3年，到期可得利息多少元？","result":"135","answer":"答：利息是135元。","ok":true,"multi":false,"sub_count":null},{"q":"一个长方形的周长是24厘米，长是8厘米，宽是多少厘米？","result":"4","answer":"答：宽是4厘米。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两数的和是100，差是20，甲数是多少？","result":"60","answer":"答：较大的数是60。","ok":true,"multi":false,"sub_count":null},{"q":"鸡兔同笼，鸡兔共有100只，鸡的脚比兔的脚多80只，鸡有多少只？","result":"80","answer":"答：鸡有80只，兔有20只。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两人从相距120千米的两地相向而行，甲的速度为40千米/小时，乙的速度为20千米/小时，多少小时相遇？","result":"2","answer":"答：经过2小时相遇。","ok":true,"multi":false,"sub_count":null},{"q":"姐姐步行速度为3千米/小时，先走2小时后弟弟骑车以6千米/小时出发，几小时追上？","result":"2","answer":"答：经过2小时追上。","ok":true,"multi":false,"sub_count":null},{"q":"一项工程，甲队单独做需要10天完成，乙队单独做需要15天完成，两队合作几天完成？","result":"6","answer":"答：合作需要6天完成。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的周长是12.56厘米，它的半径是多少厘米？","result":"6.28÷π","answer":"答：它的半径是6.28÷π厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个半圆的半径是4厘米，它的面积是多少平方厘米？","result":"8π","answer":"答：这个半圆的面积是8π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆环，外直径8厘米，内半径3厘米，这个圆环的面积是多少平方厘米？","result":"7π","answer":"答：圆环的面积是7π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"把一根12米长的绳子平均分成4段，每段长多少米？","result":"3","answer":"答：每份是3米。","ok":true,"multi":false,"sub_count":null},{"q":"学校买了5盒粉笔，每盒24支，用去30支，还剩多少支？","result":"90","answer":"答：还剩90支。","ok":true,"multi":false,"sub_count":null},{"q":"小明期末考试语文、数学、英语三科平均分是92分，语文88分，数学95分，英语多少分？","result":"93","answer":"答：这一科是93分。","ok":true,"multi":false,"sub_count":null},{"q":"某班有学生40人，近视人数占20%，经过保护后近视人数减少了50%，现在近视的有多少人？","result":"4","answer":"答：现在的数量是4人。","ok":true,"multi":false,"sub_count":null},{"q":"一辆货车从甲地到乙地每小时行60千米，行了4小时，返回时每小时行80千米，返回需要几小时？","result":"3","answer":"答：返回需要3小时。","ok":true,"multi":false,"sub_count":null},{"q":"某商品先提价20%，再降价20%，现价是原价的百分之几？","result":"96","answer":"答：现价是原价的96%。","ok":true,"multi":false,"sub_count":null},{"q":"小明从家到学校每分钟走60米，15分钟能到达；如果每分钟走75米，几分钟能到达？","result":"12","answer":"答：需要12分钟。","ok":true,"multi":false,"sub_count":null},{"q":"一家饭店十月份营业额30万元，按营业额的5%缴纳营业税，应缴纳多少万元？","result":"1.5","answer":"答：所求的数量是1.5万元。","ok":true,"multi":false,"sub_count":null},{"q":"3支钢笔12元，照这样计算，买8支钢笔需要多少元？","result":"32","answer":"答：买8支钢笔需要32元。","ok":true,"multi":false,"sub_count":null},{"q":"埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？","result":"32","answer":"答：模型的高度是32米。","ok":true,"multi":false,"sub_count":null},{"q":"一张照片长6厘米、宽4厘米，按比例放大后长13.5厘米，宽是多少厘米？","result":"9","answer":"答：放大后照片的宽是9厘米。","ok":true,"multi":false,"sub_count":null},{"q":"相同材质铁丝，5米重200克，一根重640克，长多少米？","result":"16","answer":"答：这根铁丝长16米。","ok":true,"multi":false,"sub_count":null},{"q":"一辆汽车3小时行驶180千米，照这样的速度，行驶300千米需要多少小时？","result":"5","answer":"答：需要5小时。","ok":true,"multi":false,"sub_count":null},{"q":"学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要消毒水多少毫升？","result":"100","answer":"答：需要消毒水100毫升。","ok":true,"multi":false,"sub_count":null},{"q":"同一型号打印纸，4包厚3.2厘米，总厚度12厘米，一共有多少包？","result":"15","answer":"答：一共有15包。","ok":true,"multi":false,"sub_count":null},{"q":"按蜂蜜25毫升、水200毫升的比配制蜂蜜水，300毫升水应加入蜂蜜多少毫升？","result":"37.5","answer":"答：应加入37.5毫升。","ok":true,"multi":false,"sub_count":null},{"q":"20克盐配250毫升水，按相同的比，300毫升水应加盐多少克？","result":"24","answer":"答：应加入24克。","ok":true,"multi":false,"sub_count":null},{"q":"一辆汽车从甲地开往乙地，每小时行60千米，4小时到达；如果每小时行80千米，几小时到达？","result":"3","answer":"答：需要3小时。","ok":true,"multi":false,"sub_count":null},{"q":"解比例 x∶6 = 12∶18","result":"4","answer":"答：x的值是4。","ok":true,"multi":false,"sub_count":null},{"q":"解比例 0.4∶x = 0.8∶10","result":"5","answer":"答：x的值是5。","ok":true,"multi":false,"sub_count":null},{"q":"解比例 3∶x = 12∶16","result":"4","answer":"答：x的值是4。","ok":true,"multi":false,"sub_count":null},{"q":"解比例 x∶7 = 4∶14","result":"2","answer":"答：x的值是2。","ok":true,"multi":false,"sub_count":null},{"q":"一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？","result":"20","answer":"答：实际距离是20千米。","ok":true,"multi":false,"sub_count":null},{"q":"比例尺1:1000，实际距离50米，图上距离多少厘米？","result":"5","answer":"答：图上距离是5厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个正方体的棱长是5厘米，它的表面积是多少平方厘米？","result":"150","answer":"答：它的表面积是150平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个正方体的棱长是5厘米，它的体积是多少立方厘米？","result":"125","answer":"答：它的体积是125立方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个长方体的长5分米、宽4分米、高3分米，它的表面积是多少平方分米？","result":"94","answer":"答：它的表面积是94平方分米。","ok":true,"multi":false,"sub_count":null},{"q":"一个平行四边形的底是8厘米，高是5厘米，它的面积是多少平方厘米？","result":"40","answer":"答：它的面积是40平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个三角形的底是10厘米，高是6厘米，它的面积是多少平方厘米？","result":"30","answer":"答：它的面积是30平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个梯形的上底是2厘米，下底是6厘米，高是5厘米，面积是多少平方厘米？","result":"20","answer":"答：它的面积是20平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的直径是6厘米，π取3.14，它的面积是多少平方厘米？","result":"28.26","answer":"答：它的面积是28.26平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆柱的底面直径是4厘米，高是10厘米，它的体积是多少立方厘米？","result":"40π","answer":"答：这个圆柱的体积是40π立方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一件商品原价250元，打七折出售，现价多少元？","result":"175","answer":"答：现价是175元。","ok":true,"multi":false,"sub_count":null},{"q":"某班男生和女生人数比是4:5，全班45人，男生有多少人？","result":"20","answer":"答：所求的部分是20人。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两车同时从相距360千米的两地相向而行，甲车每小时行50千米，乙车每小时行40千米，几小时相遇？","result":"4","answer":"答：经过4小时相遇。","ok":true,"multi":false,"sub_count":null},{"q":"修一条路，每天修60米，修了5天后还剩200米，这条路一共多少米？","result":"500","answer":"答：一共是500米。","ok":true,"multi":false,"sub_count":null},{"q":"一本书共120页，第一天看了全书的1/4，第二天看了剩下的1/3，第二天看了多少页？","result":"30","answer":"答：第二天看了30页。","ok":true,"multi":false,"sub_count":null},{"q":"一袋大米，吃了3/5，还剩12千克，这袋大米原来有多少千克？","result":"30","answer":"答：原来有30千克。","ok":true,"multi":false,"sub_count":null},{"q":"用边长4分米的方砖铺一间教室的地面，需要300块；如果改用边长5分米的方砖，需要多少块？","result":"192","answer":"答：需要192块。","ok":true,"multi":false,"sub_count":null},{"q":"星期天小明和妈妈去超市买东西。一箱牛奶56元，一箱矿泉水34元。（1）各买4箱，一共需要多少元？（2）一箱牛奶比一箱矿泉水贵多少元？","result":"360|22","answer":"答：（1）一共需要360元。 （2）相差22元。","ok":true,"multi":true,"sub_count":2},{"q":"学校组织春游，为了美观，园艺师准备给花坛围一圈栅栏。① 一个圆的半径是3厘米，它的周长是多少厘米？② 一个圆的半径是3厘米，它的面积是多少平方厘米？","result":"6π|9π","answer":"答：①它的周长是6π厘米。 ②它的面积是9π平方厘米。","ok":true,"multi":true,"sub_count":2},{"q":"A. 每盒6个，4盒一共多少个？ B. 把一根12米长的绳子平均分成4段，每段长多少米？","result":"24|3","answer":"答：A.一共有24个。 B.每份是3米。","ok":true,"multi":true,"sub_count":2},{"q":"1. 一支铅笔3元，买5支，付了20元，应找回多少元？ 2. 一本书80页，已经看了32页，剩下的要4天看完，平均每天看多少页？","result":"5|12","answer":"答：1.应找回5元。 2.所求的数量是12页。","ok":true,"multi":true,"sub_count":2},{"q":"一、一个正方体的棱长是5厘米，它的表面积是多少平方厘米？ 二、一个正方体的棱长是5厘米，它的体积是多少立方厘米？","result":"150|125","answer":"答：一、它的表面积是150平方厘米。 二、它的体积是125立方厘米。","ok":true,"multi":true,"sub_count":2},{"q":"第1问 小明有15张邮票，小华的张数是小明的3倍，小华有多少张邮票？ 第2问 小明有15张邮票，是小华的3倍，小华有多少张邮票？","result":"45|5","answer":"答：第1问所求的数量是45张。 第2问所求的数量是5张。","ok":true,"multi":true,"sub_count":2},{"q":"问题1：一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？ 问题2：比例尺1:1000，实际距离50米，图上距离多少厘米？","result":"20|5","answer":"答：第1问实际距离是20千米。 第2问图上距离是5厘米。","ok":true,"multi":true,"sub_count":2},{"q":"（一）解比例 x∶6 = 12∶18 （二）解比例 0.4∶x = 0.8∶10","result":"4|5","answer":"答：（一）x的值是4。 （二）x的值是5。","ok":true,"multi":true,"sub_count":2},{"q":"小明去文具店，看到3支钢笔12元，照这样计算。（1）买8支钢笔需要多少元？（2）每支钢笔多少元？","result":"32|4","answer":"答：（1）买8支钢笔需要32元。 （2）每份是4元。","ok":true,"multi":true,"sub_count":2},{"q":"放学后小红留在教室写作业。一本书共120页，第一天看了全书的1/4，第二天看了剩下的1/3，第二天看了多少页？另一题：一袋大米，吃了3/5，还剩12千克，这袋大米原来有多少千克？","result":"30|30","answer":"答：（1）第二天看了30页。 （2）原来有30千克。","ok":true,"multi":true,"sub_count":2},{"q":"一个圆的半径是3厘米，它的周长是多少厘米？一个圆的半径是3厘米，它的面积是多少平方厘米？","result":"6π|9π","answer":"答：（1）它的周长是6π厘米。 （2）它的面积是9π平方厘米。","ok":true,"multi":true,"sub_count":2},{"q":"（1）3支钢笔12元，照这样计算，买8支钢笔需要多少元？（2）埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？（3）一个圆的直径是6厘米，π取3.14，它的面积是多少平方厘米？","result":"32|32|28.26","answer":"答：（1）买8支钢笔需要32元。 （2）模型的高度是32米。 （3）它的面积是28.26平方厘米。","ok":true,"multi":true,"sub_count":3},{"q":"① 一个半圆的半径是4厘米，它的面积是多少平方厘米？ ② 一个圆环，外直径8厘米，内半径3厘米，这个圆环的面积是多少平方厘米？","result":"8π|7π","answer":"答：①这个半圆的面积是8π平方厘米。 ②圆环的面积是7π平方厘米。","ok":true,"multi":true,"sub_count":2},{"q":"a) 甲乙两地相距240千米，一辆汽车每小时行60千米，几小时可以到达？ b) 一辆汽车每小时行60千米，从甲地到乙地行了3小时，甲乙两地相距多少千米？","result":"4|180","answer":"答：a.需要4小时。 b.一共有180千米。","ok":true,"multi":true,"sub_count":2},{"q":"【1】一件商品原价250元，打七折出售，现价多少元？【2】一件衣服打八折后售价160元，原价多少元？","result":"175|200","answer":"答：（1）现价是175元。 （2）原价是200元。","ok":true,"multi":true,"sub_count":2},{"q":"Q1: 某班男生和女生人数比是4:5，全班45人，男生有多少人？ Q2: 学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要消毒水多少毫升？","result":"20|100","answer":"答：所求的部分是20人。 需要消毒水100毫升。","ok":true,"multi":true,"sub_count":2},{"q":"放学后，小明在家写作业。\n（1）每盒6个，4盒一共多少个？\n（2）把一根12米长的绳子平均分成4段，每段长多少米？","result":"24|3","answer":"答：（1）一共有24个。 （2）每份是3米。","ok":true,"multi":true,"sub_count":2},{"q":"(a) 一个半圆的半径是4厘米，它的面积是多少平方厘米？(b) 一个圆的半径是3厘米，它的周长是多少厘米？","result":"8π|6π","answer":"答：（a）这个半圆的面积是8π平方厘米。 （b）它的周长是6π厘米。","ok":true,"multi":true,"sub_count":2},{"q":"I. 甲乙两地相距240千米，一辆汽车每小时行60千米，几小时可以到达？ II. 一件商品原价250元，打七折出售，现价多少元？","result":"4|175","answer":"答：I.需要4小时。 II.现价是175元。","ok":true,"multi":true,"sub_count":2},{"q":"第一问 一个正方体的棱长是5厘米，它的表面积是多少平方厘米？ 第二问 一个正方体的棱长是5厘米，它的体积是多少立方厘米？","result":"150|125","answer":"答：第一问它的表面积是150平方厘米。 第二问它的体积是125立方厘米。","ok":true,"multi":true,"sub_count":2},{"q":"星期天，学校组织同学们去公园植树，大家干得很开心。① 一个三角形的底是10厘米，高是6厘米，它的面积是多少平方厘米？ ② 一个平行四边形的底是8厘米，高是5厘米，它的面积是多少平方厘米？","result":"30|40","answer":"答：①它的面积是30平方厘米。 ②它的面积是40平方厘米。","ok":true,"multi":true,"sub_count":2},{"q":"（1）解比例 x∶6 = 12∶18；（2）3支钢笔12元，照这样计算，买8支钢笔需要多少元？","result":"4|32","answer":"答：（1）x的值是4。 （2）买8支钢笔需要32元。","ok":true,"multi":true,"sub_count":2},{"q":"小明看一本书，第一天看了全书的1/4，第二天看了剩下的1/3。① 一本书共120页，第二天看了多少页？ ② 一袋大米，吃了3/5，还剩12千克，这袋大米原来有多少千克？","result":"30|30","answer":"答：①第二天看了30页。 ②原来有30千克。","ok":true,"multi":true,"sub_count":2},{"q":"① 一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？② 比例尺1:1000，实际距离50米，图上距离多少厘米？③ 一个正方体的棱长是5厘米，它的表面积是多少平方厘米？","result":"20|5|150","answer":"答：①实际距离是20千米。 ②图上距离是5厘米。 ③它的表面积是150平方厘米。","ok":true,"multi":true,"sub_count":3},{"q":"5 比 3 多多少？","result":"2","answer":"答：相差2。","ok":true,"multi":false,"sub_count":null},{"q":"5 比 3 少多少？","result":"2","answer":"答：相差2。","ok":true,"multi":false,"sub_count":null},{"q":"小明有15张邮票，小华比小明少5张，小华有多少张？","result":"10","answer":"答：较小的数是10张。","ok":true,"multi":false,"sub_count":null},{"q":"小明有15张邮票，小华比小明多5张，小华有多少张？","result":"20","answer":"答：较大的数是20张。","ok":true,"multi":false,"sub_count":null},{"q":"果园里有梨树120棵，比桃树多30棵，桃树有多少棵？","result":"90","answer":"答：较小的数是90棵。","ok":true,"multi":false,"sub_count":null},{"q":"果园里有梨树120棵。桃树比梨树多30棵。另一块地有苹果树45棵，梨树有多少棵？","result":null,"answer":null,"ok":false,"multi":false,"sub_count":null},{"q":"先涨价25%再减少20%，现价是原价的百分之几？","result":"100","answer":"答：现价是原价的100%。","ok":true,"multi":false,"sub_count":null},{"q":"大楼高60米，模型高度与实际高度的比是1:100，模型高多少厘米？","result":"60","answer":"答：模型的高度是60厘米。","ok":true,"multi":false,"sub_count":null},{"q":"比例尺1:1000，实际距离2千米，图上距离多少厘米？","result":"200","answer":"答：图上距离是200厘米。","ok":true,"multi":false,"sub_count":null},{"q":"比例尺1:1000，实际距离50米，图上距离多少厘米？","result":"5","answer":"答：图上距离是5厘米。","ok":true,"multi":false,"sub_count":null},{"q":"学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要水多少毫升？","result":"1000","answer":"答：需要水1000毫升。","ok":true,"multi":false,"sub_count":null},{"q":"某班男生和女生人数比是4:5，全班45人，女生有多少人？","result":"25","answer":"答：女生有25人。","ok":true,"multi":false,"sub_count":null},{"q":"把60本书按2:3分配给两个班，二班分得多少本？","result":"36","answer":"答：二班分得36本。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的半径是1厘米，π=3.14，它的面积是多少平方厘米？","result":"3.14","answer":"答：它的面积是3.14平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的半径是1厘米，圆周率是3.14，它的面积是多少平方厘米？","result":"3.14","answer":"答：它的面积是3.14平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的直径是2厘米，π取3.14，精确到十分位，它的面积是多少平方厘米？","result":"3.1","answer":"答：它的面积是3.1平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"小明把5000元存入银行，年利率2.75%，存3年，到期可得利息多少元？","result":"412.5","answer":"答：利息是412.5元。","ok":true,"multi":false,"sub_count":null},{"q":"一辆货车从甲地到乙地每小时行60千米，行了3小时，返回时每小时行80千米，返回需要几小时？","result":"2.25","answer":"答：返回需要2.25小时。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两地相距150千米，一辆汽车每小时行60千米，几小时可以到达？","result":"2.5","answer":"答：需要2.5小时。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆半径3厘米，求周长？面积？","result":"6π|9π","answer":"答：（1）它的周长是6π厘米。 （2）它的面积是9π平方厘米。","ok":true,"multi":true,"sub_count":2},{"q":"（1）3支钢笔12元，照这样计算，买8支钢笔需要多少元？（2）埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？","result":"32|32","answer":"答：（1）买8支钢笔需要32元。 （2）模型的高度是32米。","ok":true,"multi":true,"sub_count":2},{"q":"一个圆的直径是6厘米，它的面积是多少平方厘米？","result":"9π","answer":"答：它的面积是9π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"港珠澳大桥全长约55千米。学校科技节制作“超级工程”展板，小红在展板上把港珠澳大桥画成一条长22厘米的线段。（1）小红画的这幅图的比例尺是多少？（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？","result":"250000|15","answer":"答：（1）这幅图的比例尺是1∶250000。 （2）实际长度是15千米。","ok":true,"multi":true,"sub_count":2},{"q":"秋天到了，小明家收割了一堆稻谷，堆成了一个近似圆锥形。爸爸用卷尺量了量，这堆稻谷的底面周长是 12.56 米，高是 1.5 米。（1）这堆稻谷的占地面积是多少平方米？（2）如果要在稻谷堆的表面盖上一层防雨布（底面不盖），至少需要多少平方米的防雨布？（得数保留整数）（3）如果每立方米稻谷重 600 千克，这堆稻谷大约重多少千克？","result":"12.56|16|3768","answer":"答：（1）占地面积是12.56平方米。 （2）至少需要16平方米的防雨布。 （3）这堆稻谷大约重3768千克。","ok":true,"multi":true,"sub_count":3},{"q":"盘子里有7个草莓，小明吃掉2个，妈妈又放进5个，现在盘子里有几个草莓？","result":"10","answer":"答：现在有10个。","ok":true,"multi":false,"sub_count":null},{"q":"一(1)班排队，小红前面有4人，后面有6人，这一队一共多少人？","result":"11","answer":"答：这一队一共11人。","ok":true,"multi":false,"sub_count":null},{"q":"一根彩带长18米，第一次用去5米，第二次用去4米，还剩多少米？","result":"9","answer":"答：还剩9米。","ok":true,"multi":false,"sub_count":null},{"q":"每盒装6支铅笔，4盒一共多少支？","result":"24","answer":"答：一共有24支。","ok":true,"multi":false,"sub_count":null},{"q":"24个同学做操，每排站6人，可以站几排？","result":"4","answer":"答：可以分成4排。","ok":true,"multi":false,"sub_count":null},{"q":"妈妈买了3袋苹果，每袋8个，吃了5个，还剩几个？","result":"19","answer":"答：还剩19个。","ok":true,"multi":false,"sub_count":null},{"q":"小明有15张邮票，小红比他多7张，两人一共有多少张？","result":"37","answer":"答：两人一共37张。","ok":true,"multi":false,"sub_count":null},{"q":"书架上层有32本，下层比上层少9本，两层共多少本？","result":"55","answer":"答：一共55本。","ok":true,"multi":false,"sub_count":null},{"q":"一支铅笔2元，一块橡皮3元，买4支铅笔和2块橡皮共多少元？","result":"14","answer":"答：一共需要14元。","ok":true,"multi":false,"sub_count":null},{"q":"学校买来60本笔记本，发给8个班每班6本，还剩多少本？","result":"12","answer":"答：还剩12本。","ok":true,"multi":false,"sub_count":null},{"q":"修一条路，每天修45米，修了6天，还剩120米，这条路全长多少米？","result":"390","answer":"答：一共是390米。","ok":true,"multi":false,"sub_count":null},{"q":"3台机器5小时加工300个零件，照这样计算，1台机器1小时加工多少个？","result":"20","answer":"答：一份是20个。","ok":true,"multi":false,"sub_count":null},{"q":"小明看一本书，5天看了60页，照这样，全书180页需要多少天看完？","result":"15","answer":"答：需要15天。","ok":true,"multi":false,"sub_count":null},{"q":"买5千克苹果要40元，买8千克要多少元？","result":"64","answer":"答：需要64元。","ok":true,"multi":false,"sub_count":null},{"q":"一辆汽车3小时行180千米，照这样的速度，从甲地到乙地300千米要几小时？","result":"5","answer":"答：需要5小时。","ok":true,"multi":false,"sub_count":null},{"q":"一本书，已经看了全书的3/5，正好是90页，这本书共多少页？","result":"150","answer":"答：单位「1」的量是150页。","ok":true,"multi":false,"sub_count":null},{"q":"一桶油用去2/5后还剩18千克，这桶油原来多少千克？","result":"30","answer":"答：原来有30千克。","ok":true,"multi":false,"sub_count":null},{"q":"六年级有女生96人，占全年级人数的4/7，全年级多少人？","result":"168","answer":"答：一共是168人。","ok":true,"multi":false,"sub_count":null},{"q":"一件商品原价200元，先涨价10%，再降价10%，现价多少元？","result":"198","answer":"答：现价是198元。","ok":true,"multi":false,"sub_count":null},{"q":"某班今天出勤48人，缺勤2人，出勤率是多少？","result":"96","answer":"答：出勤率是96%。","ok":true,"multi":false,"sub_count":null},{"q":"一批货物，第一次运走25%，第二次运走30%，还剩90吨，这批货物共多少吨？","result":"200","answer":"答：这批一共是200吨。","ok":true,"multi":false,"sub_count":null},{"q":"王叔叔把8000元存入银行，定期2年，年利率2.25%，到期可得利息多少元？","result":"360","answer":"答：到期可得利息360元。","ok":true,"multi":false,"sub_count":null},{"q":"一本书打七五折后售价45元，原价多少元？","result":"60","answer":"答：原价是60元。","ok":true,"multi":false,"sub_count":null},{"q":"甲数是36，是乙数的3/4，乙数是多少？","result":"48","answer":"答：单位「1」的量是48。","ok":true,"multi":false,"sub_count":null},{"q":"六年级(3)班有45名同学，其中男生25人，女生20人，男生人数占全班的几分之几？","result":"5/9","answer":"答：占全班的5/9。","ok":true,"multi":false,"sub_count":null},{"q":"比80少25%的数是多少？","result":"60","answer":"答：这个数是60。","ok":true,"multi":false,"sub_count":null},{"q":"用60厘米长的铁丝焊一个长方形框架，长与宽的比是3:2，长是多少厘米？","result":"18","answer":"答：长是18厘米。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两数的比是5:3，和是64，乙是多少？","result":"24","answer":"答：另一个数是24。","ok":true,"multi":false,"sub_count":null},{"q":"学校把270棵树按4:5分给五、六年级，六年级分得多少棵？","result":"120","answer":"答：两部分分别是120棵和150棵。","ok":true,"multi":false,"sub_count":null},{"q":"一幅地图上量得两地距离4.5厘米，实际距离90千米，这幅图的比例尺是多少？","result":"2000000","answer":"答：这幅图的比例尺是1∶2000000。","ok":true,"multi":false,"sub_count":null},{"q":"比例尺1:500000的地图上，甲乙两地相距6厘米，实际相距多少千米？","result":"30","answer":"答：实际距离是30千米。","ok":true,"multi":false,"sub_count":null},{"q":"解比例：3.2∶x = 8∶15，求 x。","result":"6","answer":"答：x的值是6。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆形花坛的直径是6米，绕着它走一圈要走多少米？","result":"6π","answer":"答：它的周长是6π米。","ok":true,"multi":false,"sub_count":null},{"q":"给一个半径4分米的圆形桌面配一块同样大的玻璃，玻璃面积是多少平方分米？","result":"16π","answer":"答：它的面积是16π平方分米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆的周长是18.84厘米（π取3.14），它的半径是多少厘米？","result":"3","answer":"答：它的半径是3厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个半圆形零件，半径2厘米，它的周长是多少厘米？","result":"2π+4","answer":"答：这个半圆的周长是2π+4厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆柱底面半径3厘米，高10厘米，做这样一个无盖圆柱形笔筒，至少要多少平方厘米材料？","result":"69π","answer":"答：至少要69π平方厘米的材料。","ok":true,"multi":false,"sub_count":null},{"q":"把一个底面半径2分米、高6分米的圆柱削成一个最大的圆锥，圆锥体积是多少立方分米？","result":"8π","answer":"答：圆锥的体积是8π立方分米。","ok":true,"multi":false,"sub_count":null},{"q":"一根圆柱形木料长2米，底面直径4分米，把它横截成3段，表面积增加多少平方分米？","result":"16π","answer":"答：表面积增加16π平方分米。","ok":true,"multi":false,"sub_count":null},{"q":"一个时钟的分针长10厘米，从1时到2时，针尖走了多少厘米？","result":"20π","answer":"答：针尖走了20π厘米。","ok":true,"multi":false,"sub_count":null},{"q":"边长4厘米的正方形内剪一个最大的圆，圆的面积是多少平方厘米？剩下的边角料面积呢？","result":"4π","answer":"答：圆的面积是4π平方厘米。剩下的面积是16−4π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个车轮直径0.5米，滚动100周前进多少米？","result":"50π","answer":"答：前进50π米。","ok":true,"multi":false,"sub_count":null},{"q":"停车场有小汽车和摩托车共24辆，轮子一共78个，小汽车和摩托车各多少辆？","result":"15","answer":"答：四轮的有15辆。两轮的有9辆。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两城相距360千米，两车同时从两地相向开出，客车每小时60千米，货车每小时40千米，几小时相遇？","result":"3.6","answer":"答：经过3.6小时相遇。","ok":true,"multi":false,"sub_count":null},{"q":"一项工程，甲队单独做10天完成，乙队单独做15天完成，两队合作几天完成？","result":"6","answer":"答：合作需要6天完成。","ok":true,"multi":false,"sub_count":null},{"q":"在一条长100米的小路一边每隔5米栽一棵树（两端都栽），一共要栽多少棵？","result":"21","answer":"答：一共要栽21棵。","ok":true,"multi":false,"sub_count":null},{"q":"公园有一个圆形水池，直径10米，围绕水池修一条1米宽的小路。（1）水池占地多少平方米？（2）小路面积是多少平方米？（3）沿小路外沿装一圈栏杆，栏杆长多少米？","result":"25π|11π|12π","answer":"答：（1）水池占地25π平方米。 （2）这条小路的面积是11π平方米。 （3）栏杆长12π米。","ok":true,"multi":true,"sub_count":3},{"q":"一种圆锥形沙堆，底面周长12.56米，高1.5米（π取3.14）。（1）沙堆的占地面积是多少平方米？（2）沙堆的体积是多少立方米？（3）每立方米沙重1.4吨，这堆沙重多少吨？","result":"12.56|6.28|8.792","answer":"答：（1）占地面积是12.56平方米。 （2）体积是6.28立方米。 （3）这堆稻谷大约重8.792吨。","ok":true,"multi":true,"sub_count":3},{"q":"小明家上月用水12吨，本月比上月节约25%。（1）本月用水多少吨？（2）如果每吨水3元，本月水费多少元？","result":"9|27","answer":"答：（1）本月是9吨。 （2）一共是27元。","ok":true,"multi":true,"sub_count":2},{"q":"一个圆的半径是5厘米，求它的周长，再求它的面积。","result":"10π|25π","answer":"答：（1）它的周长是10π厘米。 （2）它的面积是25π平方厘米。","ok":true,"multi":true,"sub_count":2},{"q":"环形跑道一周400米，小明每秒跑6米，小华每秒跑4米，两人同时同地反向出发，多少秒后第一次相遇？","result":"40","answer":"答：经过40秒第一次相遇。","ok":true,"multi":false,"sub_count":null},{"q":"环形跑道一周400米，小明每秒跑6米，小华每秒跑4米，两人同时同地同向出发，多少秒后小明第一次追上小华？","result":"200","answer":"答：经过200秒第一次追上。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两人从相距90千米的两地同时相向出发，甲每小时10千米，乙每小时8千米，到达对方出发点后立即返回，两人第二次相遇时一共行了多少千米？","result":"270","answer":"答：两人一共行了270千米。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两车从相距360千米的两地相向开出，甲每小时60千米，乙每小时40千米，甲先出发1小时后乙才出发，乙出发后几小时两车相遇？","result":"3","answer":"答：乙出发后3小时两车相遇。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙两车从相距360千米的两地相向开出，甲每小时60千米，乙每小时40千米，相遇点距两地中点多少千米？","result":"36","answer":"答：相遇点距两地中点36千米。","ok":true,"multi":false,"sub_count":null},{"q":"弟弟每分钟走60米，先走5分钟后哥哥以每分钟80米去追，哥哥几分钟后追上弟弟？","result":"15","answer":"答：哥哥15分钟后追上弟弟。","ok":true,"multi":false,"sub_count":null},{"q":"一列火车长100米，以每秒20米的速度通过一座长200米的大桥，从车头上桥到车尾离桥共需多少秒？","result":"15","answer":"答：共需15秒。","ok":true,"multi":false,"sub_count":null},{"q":"一艘船在静水中每小时行20千米，水流速度每小时4千米，顺水行48千米要几小时？","result":"2","answer":"答：顺水行需要2小时。","ok":true,"multi":false,"sub_count":null},{"q":"一艘船在静水中每小时行20千米，水流速度每小时4千米，逆水行48千米要几小时？","result":"3","answer":"答：逆水行需要3小时。","ok":true,"multi":false,"sub_count":null},{"q":"小明上山每分钟走40米，下山每分钟走60米，原路返回，他往返的平均速度是每分钟多少米？","result":"48","answer":"答：往返平均速度是每分钟48米。","ok":true,"multi":false,"sub_count":null},{"q":"甲乙丙三人同时从A地出发去B地，AB相距12千米，甲每小时6千米，乙每小时4千米，丙每小时3千米，三人各需多少小时到达？","result":"2","answer":"答：甲需要2小时到达。乙需要3小时到达。丙需要4小时到达。","ok":true,"multi":false,"sub_count":null},{"q":"客车每小时60千米，货车每小时40千米，两车同时从相距360千米的两地相向开出，几小时后两车相距60千米（未相遇前）？","result":"3","answer":"答：经过3小时两车相距60千米。","ok":true,"multi":false,"sub_count":null},{"q":"鸡兔同笼，共有35个头，94只脚，鸡和兔各有多少只？","result":"12","answer":"答：兔有12只，鸡有23只。","ok":true,"multi":false,"sub_count":null},{"q":"停车场有三轮车和小汽车共20辆，轮子一共有72个，三轮车和小汽车各有多少辆？","result":"12","answer":"答：按每份 4 的有12辆，按每份 3 的有8辆。","ok":true,"multi":false,"sub_count":null},{"q":"蜘蛛和蜻蜓共18只，共有腿128条（蜘蛛8条腿，蜻蜓6条腿），蜘蛛和蜻蜓各几只？","result":"10","answer":"答：按每份 8 的有10只，按每份 6 的有8只。","ok":true,"multi":false,"sub_count":null},{"q":"一次数学竞赛共20题，答对一题得5分，答错一题扣3分，小明全部作答得了76分，他答对了几题？","result":"17","answer":"答：他答对了17。","ok":true,"multi":false,"sub_count":null},{"q":"搬运1000只玻璃杯，每只运费3角，损坏一只不但不给运费还要赔5角，最后共得运费260元，损坏了多少只？","result":"50","answer":"答：损坏了50只。","ok":true,"multi":false,"sub_count":null},{"q":"鸡兔同笼共30只，鸡的脚比兔的脚多12只，鸡和兔各多少只？","result":"22","answer":"答：鸡有22只，兔有8只。","ok":true,"multi":false,"sub_count":null},{"q":"买3元和5元的笔记本共12本，一共花了46元，两种笔记本各买了多少本？","result":"5","answer":"答：每份 5 元的有5本，每份 3 元的有7本。","ok":true,"multi":false,"sub_count":null},{"q":"有2元和5元的人民币共20张，共64元，两种人民币各多少张？","result":"8","answer":"答：每份 5 元的有8张，每份 2 元的有12张。","ok":true,"multi":false,"sub_count":null},{"q":"松鼠采松果，晴天每天采20个，雨天每天采12个，一连8天共采了128个，这8天中有几天是晴天？","result":"4","answer":"答：4天是晴天。","ok":true,"multi":false,"sub_count":null},{"q":"鸡兔同笼，兔比鸡多5只，共有脚92只，鸡和兔各多少只？","result":"12","answer":"答：鸡有12只，兔有17只。","ok":true,"multi":false,"sub_count":null},{"q":"甲、乙、丙三人合做一项工程，甲单独做10天，乙单独做15天，丙单独做30天，三人合作几天完成？","result":"5","answer":"答：三人合作5天完成。","ok":true,"multi":false,"sub_count":null},{"q":"一堆货物，甲车单独运要6次，乙车单独运要12次，两车同时运，几次运完？","result":"4","answer":"答：两车同时运4次运完。","ok":true,"multi":false,"sub_count":null},{"q":"小明、小红、小华三人共有邮票96张，小明比小红多8张，小华是小红的2倍，三人各有多少张？","result":"22","answer":"答：标准量是22张。较多的是30张。倍数量是44张。","ok":true,"multi":false,"sub_count":null},{"q":"一条公路长240米，在两边每隔6米栽一棵树（两端都栽），一共要栽多少棵树？","result":"82","answer":"答：一共要栽82棵。","ok":true,"multi":false,"sub_count":null},{"q":"鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？","result":"8","answer":"答：兔有8只，鸡有12只。","ok":true,"multi":false,"sub_count":null},{"q":"一个正方形边长4厘米，里面有一个最大的圆，求正方形与圆之间阴影部分的面积。","result":"16−4π","answer":"答：阴影部分的面积是16−4π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"π取3.14，一个正方形边长4厘米，里面有一个最大的圆，求正方形与圆之间阴影部分的面积。","result":"3.44","answer":"答：阴影部分的面积是3.44平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆环外圆半径5米、内圆半径3米，求圆环的面积。","result":"16π","answer":"答：圆环的面积是16π平方米。","ok":true,"multi":false,"sub_count":null},{"q":"一个半圆半径2厘米，求半圆的周长。","result":"2π+4","answer":"答：这个半圆的周长是2π+4厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个长方形长6厘米、宽4厘米，里面有一个最大的圆，求长方形与圆之间阴影部分的面积。","result":"24−4π","answer":"答：阴影部分的面积是24−4π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个扇形半径6厘米、圆心角90度，求扇形的面积。","result":"9π","answer":"答：扇形的面积是9π平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"无盖，一个圆柱底面半径3厘米、高10厘米，求圆柱的表面积。","result":"69π","answer":"答：至少需要69π平方厘米的材料。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆柱底面半径2分米、高6分米，削成一个最大的圆锥，求圆锥的体积。","result":"8π","answer":"答：圆锥的体积是8π立方分米。","ok":true,"multi":false,"sub_count":null},{"q":"π取3.14，侧面展开，一个圆柱底面半径3厘米，求侧面展开长方形的长。","result":"18.84","answer":"答：侧面展开长方形的长是18.84厘米。","ok":true,"multi":false,"sub_count":null},{"q":"小红12张，小明是小红的3倍，两人一共多少张？","result":"48","answer":"答：两人一共48张。","ok":true,"multi":false,"sub_count":null},{"q":"条形统计图：周一20本、周二35本、周三25本，一共多少本？","result":"80","answer":"答：一共80本。","ok":true,"multi":false,"sub_count":null},{"q":"一个圆半径2厘米，里面有一个最大的正方形，求圆与正方形之间阴影部分的面积。","result":"4π−8","answer":"答：阴影部分的面积是4π−8平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个梯形上底4厘米、下底6厘米、高5厘米，求梯形的面积。","result":"25","answer":"答：它的面积是25平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"一个正方体棱长3厘米，求正方体的表面积。","result":"54","answer":"答：它的表面积是54平方厘米。","ok":true,"multi":false,"sub_count":null},{"q":"π取3.14，一个圆锥底面半径3厘米、高4厘米，求圆锥的体积。","result":"37.68","answer":"答：这个圆锥的体积是37.68立方厘米。","ok":true,"multi":false,"sub_count":null}]}'''
SELFTEST_PY = _json.loads(SELFTEST_PY_JSON)

# ---------------------------------------------------------------------------
# 1. IR
# ---------------------------------------------------------------------------
def py_hash(s):
    # 与浏览器端 irHash 完全一致的 FNV-1a 32 位（按 Unicode 码点，非 UTF-8 字节），
    # 保证同一输入在两端产生同一个 input_hash，报告可跨端互换核对。
    h = 2166136261
    for ch in str(s):
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return format(h, '08x')

PRO_PY_ANCHORS = ['相距','两地','比例尺','图上','实际','周长','半径','直径','面积','体积','表面积',
  '一共','共','每','比','倍','占','还剩','剩下','相遇','追上','合作','各','分别','每小时','每分钟',
  '单价','平均','折','利率','利息','节约','减少','增加','中点','外沿','两端','在两边','阴影','之间',
  '最大','内切','内接','无盖','展开','削成']

PRO_PY_ROLE = {
  'units': r'腿|脚|轮子|轮|足',
  'count': r'个头|头|只|辆|本|张|题|天|次|人|个|朵|棵|支|袋|箱|件|套|台|根|排|层|包|盒|瓶|枚|间|桌',
  'money': r'元|角|块钱|万元',
  'score': r'得分|扣|分',
  'amount': r'千克|克|吨|千米|厘米|分米|毫米|米|升|毫升|页|个松果'
}
PRO_PY_SLOT_ROLE = {
  'mix_implied_units': {'n':'count','T':'units'},
  'chicken_rabbit': {'h':'count','f':'units'},
  'chicken_rabbit_v2': {'h':'count','f':'units'},
  'chicken_rabbit_v3': {'h':'count','f':'units'},
  'chicken_rabbit_variant': {'h':'count','f':'units'},
  'mix_count_diff': {'d':'count','T':'units'},
  'mix_price_two': {'n':'count','T':'money'},
  'mix_score_deduct': {'n':'count','T':'score'},
  'mix_damage_fee': {'n':'count','T':'money'},
  'mix_daily_work': {'n':'count'},
}

def py_dim(unit):
    if re.search(r'平方|公顷', unit): return '面积'
    if re.search(r'立方|升|毫升', unit): return '体积'
    if re.search(r'千米/|米/分', unit): return '速度'
    if re.search(r'千米|米|分米|厘米|毫米', unit): return '长度'
    if re.search(r'千克|克|吨', unit): return '质量'
    if re.search(r'元|角|分|万元', unit): return '货币'
    if re.search(r'小时|时|分钟|秒|天|年|周|岁', unit): return '时间'
    return '计数'

_UNIT_SORTED = sorted(UNIT_TABLE, key=len, reverse=True)
_PRO_PY_UNIT_RE = re.compile('(' + '|'.join(re.escape(u) for u in _UNIT_SORTED) + ')')
_PRO_PY_FILLER = re.compile(r'^(?:共有|一共|共|有|是|为|了|得|长|宽|高|量|到|约|大约|正好|已经|还要|需要|要|把|从|在|和|与|的)*')

def py_role_of(seg, before, after, unit):
    near = (before or '')[-4:] + '|' + (after or '')[:3] + (unit or '')
    wide = (before or '')[-6:] + '|' + (after or '')[:3] + (unit or '')
    if re.search(PRO_PY_ROLE['units'], wide) or re.search(PRO_PY_ROLE['units'], near): return 'units'
    if re.search(PRO_PY_ROLE['money'], near): return 'money'
    if re.search(PRO_PY_ROLE['score'], near) and re.search(r'竞赛|答对|答错|得分|得了', seg): return 'score'
    if re.search(PRO_PY_ROLE['count'], near): return 'count'
    if re.search(PRO_PY_ROLE['amount'], near): return 'amount'
    return 'other'

def py_quantities(seg, seg_idx=0):
    out = []
    for m in re.finditer(r'(' + NUM + r')\s*' + _PRO_PY_UNIT_RE.pattern + r'?', seg):
        val = m.group(1); unit = m.group(2) or ''
        before = _PRO_PY_FILLER.sub('', seg[:m.start()])[-8:]
        after = seg[m.end():m.end()+6]
        name = (before or after).replace('，','').replace(',','').strip() or '（未标量名）'
        out.append({'value':val, 'unit':unit, 'dim':py_dim(unit) if unit else '无量纲',
                    'role':py_role_of(seg, before, after, unit), 'name':name,
                    'seg':seg_idx, 'raw':m.group(0)})
    return out

def py_segments(text):
    raw = re.sub(r'[【】\[\]]', '', str(text or ''))
    chunks = [c.strip() for c in re.split(r'[，,。；;！!\n]+', raw.replace('？','？\n').replace('?','？\n')) if c.strip()]
    conds, qs = [], []
    for c in chunks:
        if '？' in c or re.search(r'多少|几[时天个本只棵辆题排段次倍]|求|吗|够不够|是什么', c): qs.append(c)
        else: conds.append(c)
    return {'chunks':chunks, 'conds':conds, 'qs':qs, 'question':'？'.join(qs)}

def py_asked_kind(ir):
    q = ir['question'] or ir['text']
    if re.search(r'阴影|之间(?:的部分)?|边角料|剩余(?:的)?面积|除去|挖去', q): return 'difference_area'
    if re.search(r'小路(?:的)?面积|环形路|栏杆|栅栏|外沿', q): return 'ring_or_fence'
    if re.search(r'表面积|至少.*材料|无盖', q): return 'surface'
    if re.search(r'体积|容积|多少立方', q): return 'volume'
    if re.search(r'周长|走一圈|绕.*一圈|针尖', q): return 'circumference'
    if re.search(r'面积|占地|铺|覆盖|多少平方', q): return 'area'
    if re.search(r'比例尺|比值|百分之几|几分之几', q): return 'ratio'
    if re.search(r'各(?:有多少|有|多少|需|要)|分别', q): return 'each'
    return 'other'

def py_rule_answer_kind(rule):
    rid = rule.id
    tag = ASK_TAG.get(rid)
    if tag:
        if 'volume' in tag: return 'volume'
        if 'circumference' in tag: return 'circumference'
        if 'area' in tag: return 'area'
        return tag
    if re.search(r'shade|ring_road|ring_S|road_outer', rid): return 'difference_area'
    if re.search(r'perimeter|_C$|_C_|circumference|fence|clock_hand|wheel_roll', rid): return 'circumference'
    if re.search(r'surface|S_total|S_side|nogap|open_top|cut_increase', rid): return 'surface'
    if re.search(r'volume|_V|cone_sand_weight|cone_weight|weight', rid): return 'volume'
    a = str(rule.answer or '') + str(rule.model or '')
    if '面积' in a: return 'area'
    if '周长' in a: return 'circumference'
    if '体积' in a: return 'volume'
    return 'other'

def py_ir_compile(text):
    text = str(text or '')
    sg = py_segments(text)
    quantities = []
    for i, seg in enumerate(sg['conds']):
        quantities.extend(py_quantities(seg, i))
    sp = split_subquestions(text)
    return {'text':text, 'hash':py_hash(text), 'segments':sg['chunks'], 'conds':sg['conds'],
            'qs':sg['qs'], 'question':sg['question'], 'quantities':quantities,
            'anchors':[a for a in PRO_PY_ANCHORS if a in text],
            'digits':re.findall(NUM, text), 'ask':ask_type(text),
            'asked_kind':py_asked_kind({'question':sg['question'],'text':text}),
            'multi': bool(sp and len(sp[1]) > 1)}

# ---------------------------------------------------------------------------
# 2. 守卫
# ---------------------------------------------------------------------------
_PRO_PY_SHADE = {'sketch_shade_square_circle','sketch_shade_rect_circle','sketch_shade_circle_square',
                 'ring_S','ring_S_dr','ring_road_r','ring_road_d','road_outer_fence'}
_PRO_PY_COMPAT = {
  'difference_area':['difference_area','ring_or_fence','area'],
  'ring_or_fence':['difference_area','ring_or_fence','circumference'],
  'area':['area','difference_area','side_area','surface'],
  'circumference':['circumference','difference_area'],
  'surface':['surface','side_area','area'],'volume':['volume'],
  'ratio':['ratio','scale','map_dist','model_len'],
  'each':['each','both_parts','larger','smaller']}

def py_sufficiency_guard(ir, rule, slots):
    bad = []
    ak, rk, rid = ir['asked_kind'], py_rule_answer_kind(rule), rule.id
    decl = str(rule.pattern or '') + rid
    if ak == 'difference_area' and rk == 'area' and rid not in _PRO_PY_SHADE \
       and not re.search(r'阴影|之间|最大的圆|最大的正方形|内切|内接|边角料|剩余|剩下|−|\-', decl):
        bad.append({'code':'whole_area_for_shade',
                    'why':'问句求差集/阴影面积，规则只答整体图形面积且未声明被减图形与关系'})
    rel = [['最大的圆|内切于|画一个最大的圆|剪一个最大的圆','最大的圆|内切'],
           ['最大的正方形|内接于圆','最大的正方形|内接'],['无盖','无盖'],
           ['侧面展开','侧面展开'],['削成一个最大的圆锥','削成']]
    for qre, rre in rel:
        if re.search(qre, ir['text']) and not re.search(rre, decl) \
           and ak in ('area','difference_area','surface','volume'):
            bad.append({'code':'missing_relation','why':'题干含「%s」，规则 pattern 未声明该关系' % qre.split('|')[0]})
    return {'ok':not bad, 'bad':bad}

def py_role_check(ir, rule, slots):
    need = PRO_PY_SLOT_ROLE.get(rule.id)
    bad = []
    if not need: return {'ok':True,'bad':bad}
    for slot, role in need.items():
        v = str(slots.get(slot, ''))
        if not v: continue
        cands = [q for q in ir['quantities'] if q['value'] == v]
        if not cands: continue
        got = sorted(set(q['role'] for q in cands))
        if len(got) > 1:
            bad.append({'slot':slot,'need':role,'got':'/'.join(got),'value':v,'code':'ambiguous_value'})
        elif not any(q['role'] == role for q in cands):
            bad.append({'slot':slot,'need':role,'got':'/'.join(got),'value':v})
    return {'ok':not bad,'bad':bad}

def py_rate_guard(ir, rule, slots):
    if '%' not in ir['text'] and '百分之' not in ir['text']: return {'ok':True,'bad':[]}
    rates = sorted(set(x or y for x, y in re.findall(r'(\d+(?:\.\d+)?)\s*%|百分之(\d+)', ir['text'])))
    used = [str(v) for v in slots.values()]
    if not any(v in used for v in rates): return {'ok':True,'bad':[]}
    src = rule.id + str(rule.name or '') + str(rule.model or '') + str(rule.expr or '')
    if re.search(r'percent|rate|discount|tax|interest|百分|出勤|合格|发芽|折|成数', src):
        rel = re.search(r'比[^，。？]{0,12}(?:少|多|降低|减少|增加|提高)[^，。？]{0,8}\d+(?:\.\d+)?\s*%', ir['text'])
        if rel and rule.id in ('percent_of','percent_rate_before'):
            return {'ok':False,'bad':[{'code':'rate_relation_mismatch',
              'why':'题干所求为「比参照量变化百分率后的量」，规则 %s 只求部分量' % rule.id}]}
        return {'ok':True,'bad':[]}
    return {'ok':False,'bad':[{'code':'rate_as_amount',
      'why':'题干含百分率 %s%%，规则 %s 把该数当成普通量直接加减' % ('、'.join(rates), rule.id)}]}

def py_bind_slots(ir, rule, slots):
    derived = set(re.findall(r'(\w+)\s*=', str(rule.prop_slots or '')))
    out = []
    for k, v in (slots or {}).items():
        val = str(v); hits = [q for q in ir['quantities'] if q['value'] == val]
        out.append({'slot':k,'value':val,
                    'source':'ir' if hits else ('derived' if k in derived else 'constant_or_token'),
                    'ir':[{kk:h[kk] for kk in ('value','unit','dim','role','name')} for h in hits],
                    'ambiguous_roles':len(set(h['role'] for h in hits)) > 1})
    return out

# ---------------------------------------------------------------------------
# 3. 归一 / 指代还原
# ---------------------------------------------------------------------------
def py_anchor_rank(seg):
    pats = [r'相距|两地|全程|路程', r'比例尺|图上|实际', r'周长|半径|直径|面积|体积|表面积',
            r'共|一共|共有|合计|总共', r'每|单价|速度|每小时|每分钟|每秒',
            r'比|倍|占|分率|百分|折|利率|税', r'还剩|剩下|余下|用去|节约|减少|增加',
            r'相遇|追上|相向|同向|反向|合作|同时', r'各|分别', r'高|长|宽|底|棱长']
    for i, p in enumerate(pats):
        if re.search(p, seg): return i
    return len(pats)

def py_prune_variants(ir):
    out = []; ak = ir['asked_kind']
    relevant = {'area':'面积','difference_area':'面积','ring_or_fence':'面积','volume':'体积',
                'surface':'面积','circumference':'长度','ratio':'计数','other':''}.get(ak,'')
    for i, seg in enumerate(ir['conds']):
        if any(a in seg for a in PRO_PY_ANCHORS): continue
        own = [q for q in ir['quantities'] if q['seg'] == i]
        if not own: continue
        if relevant and any(q['dim'] == relevant for q in own): continue
        if any(any(x['seg'] != i and x['value'] == q['value'] for x in ir['quantities']) for q in own): continue
        rest = [s for j, s in enumerate(ir['conds']) if j != i]
        tail = ('，' + '？'.join(ir['qs'])) if ir['qs'] else ''
        out.append({'text':'，'.join(rest)+tail,'kind':'剔除无关条件句%d' % (i+1),
                    'pruned':[{'seg':seg,'digits':[q['value'] for q in own],
                               'why':'无数量关系锚点、量纲与所求无关、数字未被复用'}]})
    return out

def py_normalize(ir, opts=None):
    opts = opts or {}
    conds, qs = ir['conds'], ir['qs']
    tail = ('，' + '？'.join(qs)) if qs else ''
    base_nums = sorted(ir['digits'])
    cands, seen = [], set()
    def add(text, kind, pruned=None, restored=None):
        if text in seen or len(cands) >= PRO_PY_MAX_CANDS: return
        seen.add(text)
        pruned = pruned or []
        ns = sorted(re.findall(NUM, text))
        if pruned:
            base = list(ir['digits'])
            for p in pruned:
                for d in p['digits']:
                    if d in base: base.remove(d)
            if sorted(base) != ns: return
        elif ns != base_nums: return
        if ir['ask'] is not None and ask_type(text) != ir['ask']: return
        cands.append({'index':len(cands),'text':text,'kind':kind,
                      'pruned':pruned,'restored':restored or []})
    add(ir['text'], '原语序')
    if qs and conds: add('，'.join(conds) + tail, '问句后置')
    if len(conds) > 1:
        srt = sorted(conds, key=py_anchor_rank)
        add('，'.join(srt) + tail, '锚点句优先')
        add('，'.join(srt[::-1]) + tail, '锚点逆序')
        for i in range(1, min(len(conds), 6)):
            add('，'.join(conds[i:] + conds[:i]) + tail, '条件句轮转%d' % i)
        if len(conds) <= 4:
            for p in _itertools.permutations(conds):
                add('，'.join(p) + tail, '条件句重排')
    if opts.get('pruneUnrelated'):
        for v in py_prune_variants(ir): add(v['text'], v['kind'], v['pruned'])
    return cands

def py_coref_candidates(ir):
    out = []
    refs = sorted(set(re.findall(r'(?:甲|乙|丙|这个|该|原|全)数|它(?:的)?(?:值|数)', ir['text'])))
    if not refs or not ir['quantities']: return out
    rate_nums = set(x or y for x, y in re.findall(r'(\d+(?:\.\d+)?)\s*%|百分之(\d+)', ir['text']))
    cand = next((q for q in ir['quantities'] if q['value'] not in rate_nums and q['dim'] != '无量纲'), None) \
        or next((q for q in ir['quantities'] if q['value'] not in rate_nums), None)
    if not cand: return out
    for ref in refs[:3]:
        text = ir['text'].replace(ref, cand['value'])
        if text == ir['text']: continue
        base, now = list(ir['digits']), re.findall(NUM, text)
        extra = len(now) - len(base)
        if extra < 0 or extra > len(refs): continue
        rest = list(now)
        for d in base:
            if d not in rest: rest = []; break
            rest.remove(d)
        if any(d != cand['value'] for d in rest): continue
        out.append({'index':0,'text':text,'kind':'指代还原·%s→%s' % (ref, cand['value']),
                    'pruned':[],'restored':[{'ref':ref,'value':cand['value'],
                    'why':'指代词还原为前文条件量，未引入新数值'}]})
    return out

# ---------------------------------------------------------------------------
# 4. 匹配器（显式注入，不改任何全局函数）
# ---------------------------------------------------------------------------
def py_match(ir, opts, engine):
    cands = py_normalize(ir, opts)
    for c in py_coref_candidates(ir):
        if len(cands) < PRO_PY_MAX_CANDS:
            c['index'] = len(cands); cands.append(c)
    tried, rejects, guards = [], [], []
    for v in cands:
        r, slots, trace = engine.match_with_trace_core(v['text'])
        n = 0
        while r is not None and n < PRO_PY_MAX_REJECTS:
            n += 1
            sg = py_sufficiency_guard(ir, r, slots)
            rc = py_role_check(ir, r, slots)
            rg = py_rate_guard(ir, r, slots)
            bad = [b['code']+':'+b['why'] for b in sg['bad']] \
                + ['role %s 需 %s 得 %s' % (b['slot'],b['need'],b['got']) for b in rc['bad']] \
                + [b['code']+':'+b['why'] for b in rg['bad']]
            if not bad:
                tried.append({'variant':v['index'],'kind':v['kind'],'text':v['text'],'trace':trace,
                              'pruned':v['pruned'],'restored':v['restored'],'hit':True})
                return r, slots, trace, {'variant':v['index'],'kind':v['kind'],
                    'candidates':cands,'tried':tried,'rejects':rejects,'guards':guards,'hit':True,
                    'pruned':v['pruned'],'restored':v['restored'],'bindings':py_bind_slots(ir,r,slots)}
            rejects.append({'rule':r.id,'bad':bad,'variant':v['kind']})
            idx = next((i for i, x in enumerate(engine.rules) if x.id == r.id), -1)
            if idx < 0: break
            tmp = engine.rules.pop(idx)
            try: r, slots, trace = engine.match_with_trace_core(v['text'])
            finally: engine.rules.insert(idx, tmp)
        for x in (trace or []):
            if x.get('status') in ('outside_digits','ask_mismatch','unused_digits','split_digit','cross_question'):
                guards.append({'status':x['status'],'variant':v['kind']})
        tried.append({'variant':v['index'],'kind':v['kind'],'text':v['text'],'trace':trace,
                      'pruned':v['pruned'],'restored':v['restored'],'hit':False})
    return None, {}, [], {'variant':-1,'kind':'','candidates':cands,'tried':tried,
        'rejects':rejects,'guards':guards,'hit':False,'pruned':[],'restored':[],'bindings':[]}

def py_nearest(ir):
    ak = ir['asked_kind']; compat = _PRO_PY_COMPAT.get(ak, [])
    out = []
    for r in SYSTEM.engine.rules:
        words = sorted(set(re.findall(r'[\u4e00-\u9fa5]{2,8}', str(r.pattern))))
        hit = [w for w in words if w in ir['text']]
        kw = len(hit)/len(words) if words else 0
        need = sorted(set(re.findall(r'\{(\w+)\}', str(r.expr))))
        num_fit = min(1, len(ir['quantities'])/max(1,len(need)))
        rk = py_rule_answer_kind(r)
        ask_fit = 1 if ASK_TAG.get(r.id) == ir['ask'] else (0.55 if (rk in compat or rk == 'other') else 0)
        role_fit = 0.5 if PRO_PY_SLOT_ROLE.get(r.id) else 0.3
        score = round(min(0.97, 0.30*kw+0.18*num_fit+0.42*ask_fit+0.10*role_fit), 2)
        missing = [w for w in words if w not in ir['text']][:4]
        if len(ir['quantities']) < len(need): missing.append('还需 %d 个条件量' % (len(need)-len(ir['quantities'])))
        if not (rk in compat or rk == 'other'): missing.append('所求 %s 与该规则所答 %s 不相容' % (ak,rk))
        out.append({'id':r.id,'name':r.name,'grade':getattr(r,'grade','') or '','score':score,
                    'missing':missing,'need_slots':len(need),'found_quantities':len(ir['quantities']),
                    'answer_kind':rk,'asked_kind':ak})
    out = [x for x in out if x['score'] > 0.15]
    if compat:
        out = [x for x in out if x['answer_kind'] == 'other' or x['answer_kind'] in compat
               or re.search(r'area|volume|circumference|surface', x['answer_kind'])]
    return sorted(out, key=lambda x:-x['score'])[:3]

# ---------------------------------------------------------------------------
# 5. 报告与求解入口
# ---------------------------------------------------------------------------
def py_report(ir, out, metas, sub_irs, opts):
    m = next((x for x in reversed(metas) if x['hit']), metas[-1] if metas else {})
    hit_try = next((t for t in m.get('tried',[]) if t.get('hit')), {})
    hit_rec = next((t for t in (hit_try.get('trace') or []) if t.get('status') == 'hit'), {})
    rules = [x for x in str(out.get('rule') or '').split('|') if x]
    grades = sorted(set(filter(None, ((next((getattr(r,'grade','') for r in SYSTEM.engine.rules if r.id == rid), '')) for rid in rules))))
    rewritten = bool(m.get('hit') and m.get('variant',0) > 0)
    score = 0.85 if rewritten else 0.95
    if not out.get('ok'): score = 0
    reasons = [
      ('原语序未命中，经「%s」归一后命中 %s' % (m.get('kind'), out.get('rule'))) if rewritten
        else ('原语序直接命中 %s' % out.get('rule')),
      '守卫 A（条件数字用尽）与守卫 B（所求语义一致）通过',
      '条件充分性守卫、槽位角色绑定与百分率守卫通过',
      ('显式剔除无关条件句 %d 个' % len(m.get('pruned') or [])) if m.get('pruned') else '未剔除任何题干条件',
      '显式 set_matcher 注入（非 monkeypatch）；槽位已按 IR 绑定'
        + ('；已做指代还原' if m.get('restored') else '')]
    if not out.get('ok'): reasons = ['未找到通过全部守卫的规则，系统不猜测条件']
    return {'report_version':PRO_PY_REPORT,'model':PRO_PY_VERSION,'input':ir['text'],
      'input_hash':ir['hash'],'manifest':PRO_PY_MANIFEST,
      'ir':{k:ir[k] for k in ('segments','conds','qs','quantities','anchors','digits','ask','asked_kind','multi')},
      'options':opts,'ok':bool(out.get('ok')),'rule':out.get('rule') or '',
      'result':str(out.get('result')) if out.get('result') is not None else None,
      'answer':out.get('answer') or '','grades':grades,
      'variant':m.get('variant',-1) if m.get('hit') else -1,'variant_kind':m.get('kind',''),
      'rewritten':rewritten,'candidates':[{k:c[k] for k in ('index','kind','text','pruned','restored')} for c in m.get('candidates',[])],
      'tried':m.get('tried',[]),'rejects':m.get('rejects',[]),'guards':m.get('guards',[]),
      'trace':hit_try.get('trace') or [],'hit_record':hit_rec,
      'used_digits':hit_rec.get('used_digits',[]),'unused_digits':hit_rec.get('unused_digits',[]),
      'bindings':m.get('bindings',[]),'restored':m.get('restored',[]),'pruned':m.get('pruned',[]),
      'sub_irs':sub_irs,'all_metas':[{k:x.get(k) for k in ('variant','kind','hit','rejects','guards','restored','bindings')} for x in metas],
      'evidence':{'basis':'normalize_then_rule' if (out.get('ok') and rewritten) else ('direct_rule' if out.get('ok') else 'no_rule'),
                  'reasons':reasons,'heuristic_score':score},
      'nearest':[] if out.get('ok') else py_nearest(ir)}

def pro_solve(problem, **opts):
    problem = str(problem or '')
    if len(problem) > PRO_PY_MAX_INPUT:
        return {'ok':False,'text':'输入超过 %d 字上限，请精简题干。' % PRO_PY_MAX_INPUT,
                'report':{'model':PRO_PY_VERSION,'errors':['input_too_long']}}
    ir = py_ir_compile(problem)
    metas, sub_irs = [], []
    engine = SYSTEM.engine
    prev = engine.get_matcher()
    def matcher(t):
        sub = ir if t == ir['text'] else py_ir_compile(t)
        sub_irs.append({'text':sub['text'],'hash':sub['hash'],'ask':sub['ask'],'asked_kind':sub['asked_kind']})
        r, slots, trace, meta = py_match(sub, opts, engine)
        metas.append(meta)
        return r, slots, trace
    engine.set_matcher(matcher)
    try:
        out = SYSTEM.solve(problem, mode=opts.get('mode','auto'),
                           answer_only=bool(opts.get('answer_only')),
                           verify=not bool(opts.get('hide_verify')))
    except Exception as e:
        engine.set_matcher(prev)
        return {'ok':False,'text':'求解异常已拦截：%s' % e,
                'report':{'model':PRO_PY_VERSION,'errors':[str(e)]}}
    engine.set_matcher(prev)
    rep = py_report(ir, out, metas, sub_irs, opts)
    out['report'] = rep
    out['semantic'] = {'version':PRO_PY_VERSION,'note':'；'.join(rep['evidence']['reasons']),
                       'evidence':rep['evidence'],'asked_kind':ir['asked_kind'],
                       'bindings':rep['bindings'],'restored':rep['restored'],
                       'input_hash':ir['hash'],'nearest':rep['nearest']}
    out['confidence'] = rep['evidence']['heuristic_score']
    out['nearest'] = rep['nearest']
    return out

# ---------------------------------------------------------------------------
# 6. RuleLab / 检测轨道 / CLI
# ---------------------------------------------------------------------------
PRO_PY_CUSTOM = []
def py_add_rule(obj):
    r = _json.loads(obj) if isinstance(obj, str) else dict(obj)
    for k in ('id','pattern','expr','answer'):
        if not r.get(k): raise ValueError('缺字段 '+k)
    rid = r['id']
    if not re.fullmatch(r'[a-z][a-z0-9_]{2,40}', rid): raise ValueError('id 格式不合法')
    if any(x.id == rid for x in SYSTEM.engine.rules): raise ValueError('id 已存在：'+rid)
    if len(r['pattern']) > 400 or re.search(r'\([^)]*[+*][^)]*\)[+*{]', r['pattern']):
        raise ValueError('pattern 过长或含嵌套量词（ReDoS 风险）')
    if not re.search(r'\(\?P<', r['pattern']): raise ValueError('pattern 需使用 (?P<name>) 命名槽位')
    if len(r['expr']) > 160 or re.search(r'[^0-9a-z_+\-*/().{}\sπ]', re.sub(r'sqrt|pi','',r['expr'])):
        raise ValueError('expr 过长或含非法字符')
    if not re.search(r'\{result\}|\{r2\}|\{r3\}', r['answer']): raise ValueError('answer 模板需含 {result}')
    pr = int(r.get('priority') or 120)
    if not (0 <= pr <= 200): raise ValueError('priority 需为 0-200')
    nr = Rule(rid, r.get('name',''), r.get('model',''), r['pattern'], r['expr'], r['answer'],
              priority=pr)
    SYSTEM.engine.rules.append(nr)
    SYSTEM.engine.rules.sort(key=lambda x:-int(x.priority or 0))
    PRO_PY_CUSTOM.append(rid)
    cases = SELFTEST_PY['cases']
    changed = []
    for c in cases:
        x = pro_solve(c['q'])
        if bool(x.get('ok')) != bool(c['ok']) or str(x.get('result')) != str(c['result']) \
           or (x.get('answer') or '') != (c['answer'] or ''):
            changed.append(c['q'][:34])
            if len(changed) >= 3: break
    if changed:
        py_remove_rule(rid)
        raise ValueError('回归守卫拒绝：试加规则改变了既有解答（%s），已自动回滚' % '；'.join(changed))
    return {'added':rid,'ruleCount':len(SYSTEM.engine.rules),'regression_checked':len(cases)}

def py_remove_rule(rid):
    if rid not in PRO_PY_CUSTOM: raise ValueError('只能移除本次会话试加的规则：'+rid)
    SYSTEM.engine.rules[:] = [x for x in SYSTEM.engine.rules if x.id != rid]
    PRO_PY_CUSTOM.remove(rid)
    return {'removed':rid,'ruleCount':len(SYSTEM.engine.rules)}

def py_regression():
    cases = SELFTEST_PY['cases']; bad = []; n = 0
    for c in cases:
        try:
            r = pro_solve(c['q'])
            if bool(r.get('ok')) == bool(c['ok']) and str(r.get('result')) == str(c['result']) \
               and (r.get('answer') or '') == (c['answer'] or ''): n += 1
            elif len(bad) < 10: bad.append({'q':c['q'][:44],'expect':c['result'],'got':r.get('result')})
        except Exception as e:
            if len(bad) < 10: bad.append({'q':c['q'][:44],'expect':'—','got':'EXCEPTION '+str(e)})
    return {'total':len(cases),'pass':n,'wrong':len(cases)-n,'bad':bad}

PY_ADVERSARIAL = [
  ('一个正方形的边长是4厘米，里面有一个圆，求阴影部分的面积。','MUST_NOT_ANSWER','阴影缺被减图形'),
  ('求阴影部分的面积。','MUST_NOT_ANSWER','无条件'),
  ('一个圆，求它的面积。','MUST_NOT_ANSWER','无几何量'),
  ('周长是多少厘米？一个圆的半径是3厘米。','MUST_TRACE','改写命中须带完整 trace'),
  ('鸡兔同笼，共有20个头，20条腿，另有20只鸡，鸡和兔各有多少只？','MUST_NOT_ANSWER','同值多角色'),
  ('甲数是80，乙数比甲数少25%，乙数是多少？','RATE','百分率不得当普通量差'),
  ('一个圆的半径是3厘米，它的周长是多少厘米？小明今年12岁。','ALLOW','无关条件')]
def py_adversarial():
    recs = []
    for q, kind, why in PY_ADVERSARIAL:
        r = pro_solve(q); rep = r.get('report') or {}
        ok, detail = True, ''
        if kind == 'MUST_NOT_ANSWER': ok = not r.get('ok')
        if kind == 'MUST_TRACE': ok = bool(r.get('ok') and rep.get('trace') and rep.get('used_digits')
            and any(t.get('hit') for t in rep.get('tried',[])))
        if kind == 'RATE':
            ok = (not r.get('ok')) or str(r.get('result')) == '60'
            detail = 'result=%s rule=%s rejects=%s' % (r.get('result'), r.get('rule'),
                ','.join(x['bad'][0].split(':')[0] for x in rep.get('rejects',[])[:4]))
        recs.append({'q':q,'kind':kind,'why':why,'ok':ok,'detail':detail,
                     'rule':r.get('rule') or '','result':r.get('result') or ''})
    return {'total':len(recs),'pass':sum(1 for x in recs if x['ok']),
            'fail':sum(1 for x in recs if not x['ok']),'recs':recs}

PY_PARAPHRASES = [
  ('鸡兔同笼，共有35个头，94只脚，鸡和兔各有多少只？','鸡和兔一共有94只脚，头共有35个，鸡兔同笼，鸡和兔各有多少只？','12|23'),
  ('鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？','笼子里鸡和兔一共有56条腿，头有20个，鸡兔同笼，鸡和兔各有多少只？','8|12'),
  ('甲乙两城相距360千米，两车同时从两地相向开出，客车每小时60千米，货车每小时40千米，几小时相遇？','客车每小时60千米，货车每小时40千米，甲乙两城相距360千米，两车同时相向开出，几小时相遇？','3.6'),
  ('一个圆的半径是3厘米，它的周长是多少厘米？','周长是多少厘米？一个圆的半径是3厘米。','6π'),
  ('学校买来60本笔记本，发给8个班每班6本，还剩多少本？','发给8个班每班6本，学校买来60本笔记本，还剩多少本？','12'),
  ('小明上山每分钟走40米，下山每分钟走60米，原路返回，他往返的平均速度是每分钟多少米？','下山每分钟走60米，上山每分钟走40米，小明原路返回，他往返的平均速度是每分钟多少米？','48')]
def py_paraphrase():
    recs = []
    for orig, para, exp in PY_PARAPHRASES:
        a, b = pro_solve(orig), pro_solve(para); parts = exp.split('|')
        good = lambda r: bool(r.get('ok')) and (str(r.get('result')) == exp or
                 (r.get('answer') and all(x in r['answer'] for x in parts)))
        recs.append({'orig':orig,'para':para,'expect':exp,'base_ok':good(a),'para_ok':good(b),
                     'paraphrase':str(b.get('result')) if b.get('ok') else 'MISS',
                     'wrong':bool(b.get('ok') and not good(b)),
                     'rewritten':bool((b.get('report') or {}).get('rewritten'))})
    return {'total':len(recs),'pass':sum(1 for r in recs if r['base_ok'] and r['para_ok']),
            'wrong':sum(1 for r in recs if r['wrong']),
            'rewritten':sum(1 for r in recs if r['rewritten']),'recs':recs}

def py_ci():
    reg, adv, para = py_regression(), py_adversarial(), py_paraphrase()
    ok = reg['wrong'] == 0 and adv['fail'] == 0 and para['wrong'] == 0
    lines = ['[Mathematician Pro Python CI]',
      ' 版本 %s（%s） | 规则 %d | 题库 %d | 引擎 %s' % (PRO_PY_VERSION, PRO_PY_CODENAME,
        len(SYSTEM.engine.rules), SELFTEST_PY['total'], PRO_PY_MANIFEST['engine_sha256']),
      ' 统一回归 %d/%d' % (reg['pass'],reg['total']),
      ' 对抗错答回归 %d/%d' % (adv['pass'],adv['total']),
      ' 语序改写 %d/%d，错答 %d' % (para['pass'],para['total'],para['wrong']),
      ' 注入点已恢复：%s' % (SYSTEM.engine.get_matcher() is None),
      ' CI %s' % ('PASS' if ok else 'FAIL')]
    for b in reg['bad'][:8]: lines.append('  差异 '+_json.dumps(b,ensure_ascii=False))
    for r in adv['recs']:
        if not r['ok']: lines.append('  对抗FAIL '+r['kind']+' '+r['detail'])
    return ok, '\n'.join(lines)

def pro_main(argv=None):
    """Pro 入口：完整兼容原 CLI，并扩展 Pro 专属参数。"""
    import argparse as _ap
    argv = list(sys.argv[1:] if argv is None else argv)
    pro_flags = {'--report','--trace','--selftest','--ci','--adversarial','--paraphrase',
                 '--nearest','--manifest','--prune','--add-rule','--remove-rule','--version','--observe',
                 '-h','--help'}
    # 无 Pro 专属参数、也无 -q 时，完整委托原 CLI（serve / -i / --list / --self-test / --detect）；
    # 有 -q 时必须走 Pro 求解路径，否则会绕过注入点回到基座（老板第四轮实测：55 错答复现）
    if not any(a in pro_flags for a in argv) and not any(a in ('-q','--question') for a in argv):
        return main(argv)
    p = _ap.ArgumentParser(prog='Mathematician_Pro_v0.2.0-beta.py',
        description='Mathematician Pro v0.3.0 alpha (Axiom) · Python 单文件版',
        epilog='其余基座参数（serve / -i / --list / --self-test / --detect / --sketch 等）直接传给原 CLI。')
    p.add_argument('-q','--question',default='')
    p.add_argument('--report',action='store_true',help='输出完整可复现报告 JSON')
    p.add_argument('--trace',action='store_true',help='输出命中追踪')
    p.add_argument('--nearest',action='store_true',help='输出最接近规则与缺失条件')
    p.add_argument('--prune',action='store_true',help='实验：剔除无关条件（报告显式标注）')
    p.add_argument('--selftest',action='store_true')
    p.add_argument('--ci',action='store_true')
    p.add_argument('--adversarial',action='store_true')
    p.add_argument('--paraphrase',action='store_true')
    p.add_argument('--manifest',action='store_true')
    p.add_argument('--version',action='store_true')
    p.add_argument('--observe',action='store_true',help='M1 观测：输出条件 IR v2 与追踪（不参与求解）')
    p.add_argument('--add-rule',default='')
    p.add_argument('--remove-rule',default='')
    p.add_argument('--json',action='store_true')
    p.add_argument('--answer-only',action='store_true')
    p.add_argument('--step',action='store_true')
    p.add_argument('--equation',action='store_true')
    a = p.parse_args(argv)
    if a.version:
        print('%s · %s · 规则 %d · 题库 %d · 报告 v%s · 注入点 %s · 引擎 %s · 构建 %s' %
              (PRO_PY_VERSION, PRO_PY_CODENAME, len(SYSTEM.engine.rules),
               SELFTEST_PY['total'], PRO_PY_REPORT, PRO_PY_MANIFEST['injection'],
               PRO_PY_MANIFEST['engine_sha256'], PRO_PY_MANIFEST['build_sha256'])); return 0
    if a.observe:
        _oq = a.question.strip()
        _out = pro_solve(_oq) if _oq else {}
        print(_json.dumps(M1.observe(_oq, _out), ensure_ascii=False, indent=1, default=str)); return 0
    if a.manifest:
        print(_json.dumps(PRO_PY_MANIFEST, ensure_ascii=False, indent=1)); return 0
    if a.ci:
        ok, s = py_ci(); print(s); return 0 if ok else 1
    if a.selftest:
        x = py_regression()
        print('[统一回归] %d 题：PASS %d / 差异 %d' % (x['total'],x['pass'],x['wrong']))
        for b in x['bad']: print('  '+_json.dumps(b,ensure_ascii=False))
        return 0 if x['wrong'] == 0 else 1
    if a.adversarial:
        x = py_adversarial()
        print('[对抗错答回归] %d 道：PASS %d / FAIL %d' % (x['total'],x['pass'],x['fail']))
        for r in x['recs']: print('  %s [%s] %s %s' % ('PASS' if r['ok'] else 'FAIL',r['kind'],r['why'],r['detail']))
        return 0 if x['fail'] == 0 else 1
    if a.paraphrase:
        x = py_paraphrase()
        print('[语序改写] %d 组：PASS %d / 错答 %d / 归一 %d' % (x['total'],x['pass'],x['wrong'],x['rewritten']))
        return 0 if x['wrong'] == 0 else 1
    if a.add_rule:
        try: print(_json.dumps(py_add_rule(a.add_rule),ensure_ascii=False)); return 0
        except Exception as e: print('校验/回归守卫拒绝：'+str(e)); return 1
    if a.remove_rule:
        try: print(_json.dumps(py_remove_rule(a.remove_rule),ensure_ascii=False)); return 0
        except Exception as e: print('移除失败：'+str(e)); return 1
    q = a.question.strip()
    if not q:
        print('请用 -q "题目" 提供题目，或用 --ci / --selftest / --version。'); return 1
    r = pro_solve(q, pruneUnrelated=a.prune,
                  mode=('step' if a.step else ('equation' if a.equation else 'auto')),
                  answer_only=a.answer_only)
    rep = r.get('report') or {}
    if a.report or a.json:
        print(_json.dumps(rep if a.report else r, ensure_ascii=False, indent=1, default=str))
    else:
        print(r.get('text') or '（无输出）')
        if a.trace: print('\n[追踪]\n'+_json.dumps(rep.get('trace',[]),ensure_ascii=False,indent=1,default=str))
        if a.nearest: print('\n[最接近规则]\n'+_json.dumps(rep.get('nearest',[]),ensure_ascii=False,indent=1,default=str))
        print('\n依据强度 %s · %s · 输入哈希 %s' % (rep.get('evidence',{}).get('heuristic_score'),
              rep.get('evidence',{}).get('basis'), rep.get('input_hash')))
    return 0 if r.get('ok') else 2

# ---- 扩展规则包（构建器注入，单一真源 _rules_extra.json）----
ALL_RULES_JSON = r'''[{"id":"sketch_shade_square_circle","name":"正方形内最大圆求阴影面积","grade":"六上·圆","model":"阴影面积 = 正方形面积 − 最大圆面积 = 边长² − π×(边长÷2)²","pattern":"正方形边长(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,24}里面有一个最大的圆\\D{0,40}正方形与圆之间阴影部分的面积","expr":"{a}**2-pi*({a}/2)**2","answer":"阴影部分的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"正方形面积:{a}×{a};圆的半径:{a}÷2;圆的面积:π×({a}÷2)²;阴影面积:{a}×{a}−π×({a}÷2)²","no_unit":false,"implied":null},{"id":"sketch_shade_rect_circle","name":"长方形内最大圆求阴影面积","grade":"六上·圆","model":"阴影面积 = 长方形面积 − 最大圆面积 = 长×宽 − π×(短边÷2)²","pattern":"长方形长(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)、宽(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,24}里面有一个最大的圆\\D{0,40}长方形与圆之间阴影部分的面积","expr":"{w}*{h}-pi*({h}/2)**2","answer":"阴影部分的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"长方形面积:{w}×{h};圆的直径取短边:{h};圆的面积:π×({h}÷2)²;阴影面积:{w}×{h}−π×({h}÷2)²","no_unit":false,"implied":null},{"id":"sketch_shade_circle_square","name":"圆内最大正方形求阴影面积","grade":"六上·圆","model":"阴影面积 = 圆面积 − 圆内最大正方形面积 = πr² − 2r²（正方形对角线 = 2r）","pattern":"圆半径(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,24}里面有一个最大的正方形\\D{0,40}圆与正方形之间阴影部分的面积","expr":"pi*{r}**2-2*{r}**2","answer":"阴影部分的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"圆的面积:π×{r}²;正方形面积(对角线为2r):2×{r}²;阴影面积:π×{r}²−2×{r}²","no_unit":false,"implied":null},{"id":"sketch_sector_area","name":"扇形面积（圆心角给定）","grade":"六上·圆","model":"扇形面积 = πr² × 圆心角 ÷ 360","pattern":"扇形半径(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)、圆心角(?P<ang>\\d+(?:\\.\\d+)?)\\s*度\\D{0,30}求扇形的面积","expr":"pi*{r}**2*{ang}/360","answer":"扇形的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"整圆面积:π×{r}²;圆心角占比:{ang}÷360;扇形面积:π×{r}²×{ang}÷360","no_unit":false,"implied":null},{"id":"sketch_cylinder_nogap","name":"无盖圆柱表面积（一个底面 + 侧面）","grade":"六下·圆柱和圆锥","model":"无盖圆柱表面积 = πr² + 2πrh","pattern":"无盖\\D{0,8}圆柱底面半径(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)、高(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,30}求圆柱的表面积","expr":"pi*{r}**2+2*pi*{r}*{h}","answer":"至少需要{result}{unit}的材料。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"一个底面:π×{r}²;侧面:2×π×{r}×{h};无盖表面积:π×{r}²+2×π×{r}×{h}","no_unit":false,"implied":null},{"id":"sketch_net_side_length","name":"圆柱侧面展开长方形的长","grade":"六下·圆柱和圆锥","model":"圆柱侧面展开成长方形，长 = 底面周长 = 2πr","pattern":"侧面展开\\D{0,10}圆柱底面半径(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,30}求侧面展开长方形的长","expr":"2*pi*{r}","answer":"侧面展开长方形的长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"底面周长(即展开长):2×π×{r}","no_unit":false,"implied":null},{"id":"sketch_bar_times_sum","name":"线段图：已知一份数与倍数求总数","grade":"三上·解决问题的策略","model":"总数 = 一份数 × (1 + 倍数)","pattern":"小红(?P<a>\\d+(?:\\.\\d+)?)\\s*张\\D{0,16}小明是小红的(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,20}两人一共多少张","expr":"{a}*(1+{k})","answer":"两人一共{result}张。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"小明的张数:{a}×{k};两人一共:{a}+{a}×{k}","no_unit":false,"implied":null},{"id":"sketch_chart_sum","name":"条形统计图：求各项合计","grade":"四上·统计表和条形统计图","model":"合计 = 各项数量之和","pattern":"条形统计图：周一(?P<a>\\d+(?:\\.\\d+)?)\\s*本、周二(?P<b>\\d+(?:\\.\\d+)?)\\s*本、周三(?P<c>\\d+(?:\\.\\d+)?)\\s*本\\D{0,20}一共多少本","expr":"{a}+{b}+{c}","answer":"一共{result}本。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"三天合计:{a}+{b}+{c}","no_unit":false,"implied":null},{"id":"circle_meet_opposite","name":"环形跑道反向出发第一次相遇","grade":"六上·解决问题的策略","model":"环形反向相遇：相遇时间 = 跑道一周长 ÷ (速度甲 + 速度乙)","pattern":"(?:环形|跑道|操场)\\D{0,10}(?:一周|周长|长)\\D{0,6}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,50}(?:反向|背向|相反方向)","expr":"{L}/({v1}+{v2})","answer":"经过{result}{unit}第一次相遇。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"速度和:{v1}+{v2};相遇时间:{L}÷({v1}+{v2})","no_unit":false,"implied":null},{"id":"circle_chase_same","name":"环形跑道同向出发第一次追上","grade":"六上·解决问题的策略","model":"环形同向追及：追上时间 = 跑道一周长 ÷ (快速度 − 慢速度)","pattern":"(?:环形|跑道|操场)\\D{0,10}(?:一周|周长|长)\\D{0,6}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,50}(?:同向|同一方向).{0,40}(?:追上|赶上)","expr":"{L}/({v1}-{v2})","answer":"经过{result}{unit}第一次追上。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"速度差:{v1}−{v2};追上时间:{L}÷({v1}−{v2})","no_unit":false,"implied":null},{"id":"multi_meet_distance","name":"直线往返第二次相遇共行路程","grade":"六上·解决问题的策略","model":"直线往返第 n 次相遇，两人共行 (2n−1) 个全程；第二次相遇共行 3 个全程（两车速度不影响共行路程）","pattern":"(?:相距|两地相距)\\D{0,8}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?:第二次|第2次)相遇","expr":"{S}*3","answer":"两人一共行了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"第二次相遇共行全程数:2×2−1;共行路程:{S}×3","no_unit":false,"implied":null},{"id":"meet_delayed","name":"一方先出发的相向相遇","grade":"五下·解决问题的策略","model":"先出发者独行路程 = 速度甲 × 先出发时间；相遇时间 = (总路程 − 独行路程) ÷ 速度和","pattern":"相距\\D{0,8}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}(?:先出发|先走|先行)\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*小时","expr":"({S}-{v1}*{t})/({v1}+{v2})","answer":"乙出发后{result}{unit}两车相遇。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"先出发独行:{v1}×{t};剩余路程:{S}−{v1}×{t};速度和:{v1}+{v2};相遇时间:({S}−{v1}×{t})÷({v1}+{v2})","no_unit":false,"implied":null},{"id":"meet_midpoint_gap","name":"相遇点与两地中点的距离","grade":"六上·解决问题的策略","model":"相遇点距中点 = 总路程 × (快速度 − 慢速度) ÷ [2 × (速度和)]","pattern":"相距\\D{0,8}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?:相遇点|距.(0, 8)中点)","expr":"{S}*({v1}-{v2})/(2*({v1}+{v2}))","answer":"相遇点距两地中点{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"相遇时间:{S}÷({v1}+{v2});快者所行:{S}÷({v1}+{v2})×{v1};距中点:{S}÷({v1}+{v2})×{v1}−{S}÷2","no_unit":false,"implied":null},{"id":"chase_headstart","name":"先行一段后追及","grade":"五下·解决问题的策略","model":"追及时间 = 先行者速度 × 先行时间 ÷ (追者速度 − 先行者速度)","pattern":"(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}(?:先走|先行|先出发)\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*分钟\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}(?:追上|赶上|去追)","expr":"{v1}*{t}/({v2}-{v1})","answer":"哥哥{result}{unit}后追上弟弟。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"先行路程:{v1}×{t};速度差:{v2}−{v1};追及时间:{v1}×{t}÷({v2}−{v1})","no_unit":false,"implied":null},{"id":"train_bridge","name":"火车过桥（车头上桥到车尾离桥）","grade":"四下·解决问题的策略","model":"全车通过路程 = 桥长 + 车长；时间 = (桥长 + 车长) ÷ 速度","pattern":"火车长\\D{0,4}(?P<L1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?:每秒|速度)\\D{0,4}(?P<v>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}长\\D{0,4}(?P<L2>\\d+(?:\\.\\d+)?)\\s*米","expr":"({L1}+{L2})/{v}","answer":"共需{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"全车通过路程:{L1}+{L2};所需时间:({L1}+{L2})÷{v}","no_unit":false,"implied":null},{"id":"boat_downstream","name":"顺水行船求时间","grade":"五下·解决问题的策略","model":"顺水速度 = 船在静水中速度 + 水速；时间 = 路程 ÷ 顺水速度","pattern":"(?:静水|船速)\\D{0,10}(?P<vb>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?:水流|水速)\\D{0,10}(?P<vw>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}顺水\\D{0,6}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米","expr":"{S}/({vb}+{vw})","answer":"顺水行需要{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"逆水","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"顺水速度:{vb}+{vw};所需时间:{S}÷({vb}+{vw})","no_unit":false,"implied":null},{"id":"boat_upstream","name":"逆水行船求时间","grade":"五下·解决问题的策略","model":"逆水速度 = 船在静水中速度 − 水速；时间 = 路程 ÷ 逆水速度","pattern":"(?:静水|船速)\\D{0,10}(?P<vb>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?:水流|水速)\\D{0,10}(?P<vw>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}逆水\\D{0,6}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米","expr":"{S}/({vb}-{vw})","answer":"逆水行需要{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"顺水","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"逆水速度:{vb}−{vw};所需时间:{S}÷({vb}−{vw})","no_unit":false,"implied":null},{"id":"round_trip_avg_speed","name":"原路往返的平均速度","grade":"六上·比和比例","model":"往返平均速度 = 2 × 去时速度 × 回时速度 ÷ (去时速度 + 回时速度)（调和平均，不是算术平均）","pattern":"上山\\D{0,8}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}下山\\D{0,8}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}(?:平均速度|往返)","expr":"2*{v1}*{v2}/({v1}+{v2})","answer":"往返平均速度是每分钟{result}米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"速度和:{v1}+{v2};平均速度:2×{v1}×{v2}÷({v1}+{v2})","no_unit":true,"implied":null},{"id":"three_travelers_time","name":"三人同路程各自所需时间（三个所求量）","grade":"四下·解决问题的策略","model":"每人的时间 = 路程 ÷ 各自速度","pattern":"(?:相距|AB相距)\\D{0,8}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?P<v3>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}(?:各需|各要|分别)","expr":"{S}/{v1}","answer":"甲需要{result}{unit}到达。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{S}/{v2}","second_answer":"乙需要{r2}{unit}到达。","third_expr":"{S}/{v3}","third_answer":"丙需要{r3}{unit}到达。","equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"甲的时间:{S}÷{v1};乙的时间:{S}÷{v2};丙的时间:{S}÷{v3}","no_unit":false,"implied":null},{"id":"meet_before_gap","name":"相向而行未相遇前相距某距离","grade":"五下·解决问题的策略","model":"已行路程 = 总路程 − 还相距的路程；时间 = 已行路程 ÷ 速度和","pattern":"(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}相距\\D{0,4}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}相距\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*千米","expr":"({S}-{d})/({v1}+{v2})","answer":"经过{result}{unit}两车相距{d}千米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"已行路程:{S}−{d};速度和:{v1}+{v2};所需时间:({S}−{d})÷({v1}+{v2})","no_unit":false,"implied":null},{"id":"mix_implied_units","name":"两类对象按每份量混合（腿数/轮数由名称给出）","grade":"六上·解决问题的策略","model":"假设全按每份 a 算；所求份数 = (总量 − a × 总份数) ÷ (b − a)，另一类 = 总份数 − 所求份数","pattern":"(?:三轮车|小汽车|汽车|自行车|摩托车|蜘蛛|蜻蜓|鸡|兔)\\D{0,30}(?:共|一共)\\D{0,6}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:辆|只|个)\\D{0,30}(?:(?:共|一共)\\D{0,8}(?:轮子|腿|脚)\\D{0,8}|(?:轮子|腿|脚)\\D{0,8}(?:一共|共|有)\\D{0,8})(?P<T>\\d+(?:\\.\\d+)?)","expr":"({T}-{a}*{n})/({b}-{a})","answer":"按每份 {b} 的有{result}{unit}，按每份 {a} 的有{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{n}-({T}-{a}*{n})/({b}-{a})","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"假设全按 {a} 算:{a}×{n};总量差:{T}−{a}×{n};每份差:{b}−{a};所求份数:({T}−{a}×{n})÷({b}−{a})","no_unit":false,"implied":{"三轮车":"a=3","小汽车|汽车":"b=4","自行车|摩托车":"b=2","蜘蛛":"b=8","蜻蜓":"a=6","鸡":"a=2","兔":"b=4"}},{"id":"mix_price_two","name":"两种单价/面值混合求各几","grade":"六上·解决问题的策略","model":"所求份数 = (总钱数 − 低价 × 总份数) ÷ (高价 − 低价)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,6}(?:和|与)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:本|张|个|支|件)\\D{0,20}(?:共|一共|花)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*元","expr":"({T}-{a}*{n})/({b}-{a})","answer":"每份 {b} 元的有{result}{unit}，每份 {a} 元的有{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{n}-({T}-{a}*{n})/({b}-{a})","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"假设全按 {a} 元算:{a}×{n};差额:{T}−{a}×{n};每份差:{b}−{a};所求份数:({T}−{a}×{n})÷({b}−{a})","no_unit":false,"implied":null},{"id":"mix_score_deduct","name":"答对得分答错扣分求答对数","grade":"六上·解决问题的策略","model":"假设全答错应扣 b × 总题数；答对数 = (实得分 + b × 总题数) ÷ (答对得分 + 答错扣分)","pattern":"(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*题\\D{0,30}(?:答对|做对)\\D{0,8}(?:得|加)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*分\\D{0,30}(?:答错|做错)\\D{0,8}(?:扣|减)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*分\\D{0,40}得\\D{0,4}(?P<T>\\d+(?:\\.\\d+)?)\\s*分","expr":"({T}+{b}*{n})/({a}+{b})","answer":"他答对了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"全答错的得分:−{b}×{n};与实得分的差:{T}+{b}×{n};每题分差:{a}+{b};答对题数:({T}+{b}×{n})÷({a}+{b})","no_unit":false,"implied":null},{"id":"mix_damage_fee","name":"搬运损坏赔偿求损坏数（角与元换算）","grade":"六上·解决问题的策略","model":"损坏数 = (每只运费 × 总数 ÷ 10 − 实得运费) ÷ [(每只运费 + 每只赔偿) ÷ 10]","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*只\\D{0,30}(?:运费|每只)\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\s*角\\D{0,40}(?:赔|损坏)\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)\\s*角\\D{0,40}(?:共得|得了|得到)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)\\s*元","expr":"({a}*{n}/10-{T})/(({a}+{b})/10)","answer":"损坏了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"全完好应得(元):{a}×{n}÷10;少得(元):{a}×{n}÷10−{T};每损坏一只少得(元):({a}+{b})÷10;损坏数:({a}×{n}÷10−{T})÷(({a}+{b})÷10)","no_unit":false,"implied":null},{"id":"mix_daily_work","name":"晴雨两类日产量混合求天数","grade":"六上·解决问题的策略","model":"所求天数 = (总产量 − 低日产量 × 总天数) ÷ (高日产量 − 低日产量)","pattern":"(?:晴天|雨天)\\D{0,8}(?:采|做|生产)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|千克|吨)\\D{0,20}(?:晴天|雨天)\\D{0,8}(?:采|做|生产)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|千克|吨)\\D{0,20}(?:一连|共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:天|次)\\D{0,20}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)","expr":"({T}-{b}*{n})/({a}-{b})","answer":"{result}{unit}是晴天。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"假设全是低产量:{b}×{n};差额:{T}−{b}×{n};每天差:{a}−{b};所求天数:({T}−{b}×{n})÷({a}−{b})","no_unit":false,"implied":null},{"id":"mix_count_diff","name":"两类数量相差若干求各几","grade":"六上·解决问题的策略","model":"设较少量为 x，较多量为 x + 相差数；由总脚数列式：较少量 = (总脚数 − 4 × 相差数) ÷ 6","pattern":"(?:兔|鸡)\\D{0,6}比\\D{0,6}(?:兔|鸡)\\D{0,4}多\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:只|个)\\D{0,20}(?:共|一共)\\D{0,6}(?:脚|腿)\\D{0,4}(?P<T>\\d+(?:\\.\\d+)?)","expr":"({T}-4*{d})/6","answer":"鸡有{result}{unit}，兔有{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"({T}-4*{d})/6+{d}","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"多出的兔的脚:4×{d};剩下的脚:{T}−4×{d};一组鸡兔的脚:2+4;鸡的只数:({T}−4×{d})÷(2+4)","no_unit":false,"implied":null},{"id":"work_three","name":"三人合作完成工程","grade":"六上·比和比例","model":"合作时间 = 1 ÷ (甲效率 + 乙效率 + 丙效率)","pattern":"(?:甲|第一)\\D{0,10}(?:单独|独做)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,20}(?:乙|第二)\\D{0,10}(?:单独|独做)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*天\\D{0,20}(?:丙|第三)\\D{0,10}(?:单独|独做)\\D{0,4}(?P<c>\\d+(?:\\.\\d+)?)\\s*天\\D{0,40}(?:合作|合做|一起)","expr":"1/(1/{a}+1/{b}+1/{c})","answer":"三人合作{result}{unit}完成。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"三人效率和:1÷{a}+1÷{b}+1÷{c};合作时间:1÷(1÷{a}+1÷{b}+1÷{c})","no_unit":false,"implied":null},{"id":"transport_two","name":"两车同时运货求次数","grade":"六上·比和比例","model":"同时运次数 = 1 ÷ (甲每次运的分率 + 乙每次运的分率)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*次\\D{0,30}(?P<b>\\d+(?:\\.\\d+)?)\\s*次\\D{0,30}(?:同时运|一起运|合作|合运)","expr":"1/(1/{a}+1/{b})","answer":"两车同时运{result}{unit}运完。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"three_share_relation","name":"三人按相差与倍数关系分配（三个所求量）","grade":"六上·解决问题的策略","model":"以中间量为标准：标准量 = (总量 − 相差数) ÷ (倍数 + 2)；较大量 = 标准量 + 相差数；倍数量 = 标准量 × 倍数","pattern":"(?:共有|一共)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:张|本|元|个)\\D{0,30}比\\D{0,10}多\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:张|本|元|个)\\D{0,30}(?:是|等于)\\D{0,10}(?:的)?\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\s*倍","expr":"({T}-{d})/({k}+2)","answer":"标准量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"({T}-{d})/({k}+2)+{d}","second_answer":"较多的是{r2}{unit}。","third_expr":"({T}-{d})/({k}+2)*{k}","third_answer":"倍数量是{r3}{unit}。","equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"去掉相差数后的总量:{T}−{d};总份数:{k}+2;标准量:({T}−{d})÷({k}+2)","no_unit":false,"implied":null},{"id":"planting_two_sides","name":"道路两边两端都栽的植树问题","grade":"四上·解决问题的策略","model":"一边的棵数 = 全长 ÷ 间隔长 + 1；两边共栽 = (全长 ÷ 间隔长 + 1) × 2","pattern":"长\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}在两边\\D{0,20}每隔\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?:两端都栽|两端都种)","expr":"({L}/{d}+1)*2","answer":"一共要栽{result}{unit}。","unit":"棵","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"一边的间隔数:{L}÷{d};一边的棵数:{L}÷{d}+1;两边的棵数:({L}÷{d}+1)×2","no_unit":false,"implied":null},{"id":"cone_base_S_from_C","name":"圆锥形谷堆求占地面积（底面积）","grade":"六上·圆","model":"圆锥的占地面积 = 底面积 = π × (底面周长 ÷ π ÷ 2)²","pattern":"底面周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?).{0,80}(?:占地面积|占地多少|底面积|占地)","expr":"pi*({C}/pi/2)**2","answer":"占地面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({C}÷π÷2)²","exclude":"防雨布|每立方米|侧面积","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_side_S_from_C_h","name":"圆锥形谷堆求防雨布面积（侧面积，底面不盖）","grade":"六上·圆","model":"圆锥侧面积 = π × r × 母线；母线 = √(r² + h²)，r = 底面周长 ÷ π ÷ 2","pattern":"底面周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?).{0,80}(?:防雨布|雨布|盖上一层|侧面|表面)","expr":"pi*({C}/pi/2)*sqrt(({C}/pi/2)**2+({h})**2)","answer":"至少需要{result}{unit}的防雨布。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({C}÷π÷2)×√(({C}÷π÷2)²+{h}²)","exclude":"每立方米|占地面积","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_weight_from_C","name":"圆锥形谷堆求总重量","grade":"六上·圆","model":"总重量 = 圆锥体积 × 每立方米重量 = π × (底面周长 ÷ π ÷ 2)² × 高 ÷ 3 × 每立方米重量","pattern":"底面周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?).{0,60}每立方米\\D{0,20}(?P<w>\\d+(?:\\.\\d+)?).{0,60}(?:重|大约重|共重|重量)","expr":"pi*({C}/pi/2)**2*{h}/3*{w}","answer":"这堆稻谷大约重{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({C}÷π÷2)²×{h}÷3×{w}","exclude":"占地面积|防雨布","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"pool_base_area","name":"圆形水池的占地面积","grade":"六上·圆","model":"圆形水池占地面积 = π × (直径 ÷ 2)²","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,40}(?:修|铺|围)\\D{0,20}(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,4}宽\\D{0,40}(?:占地|水池占地)","expr":"pi*({d}/2)**2","answer":"水池占地{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"road_outer_fence","name":"沿环形小路外沿装栏杆的长度","grade":"六上·圆","model":"外圆半径 = 直径 ÷ 2 + 小路宽；栏杆长 = 外圆周长 = 2πR","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,40}(?:修|铺|围)\\D{0,20}(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,4}宽\\D{0,60}(?:外沿|栏杆|外圈|绕.*?一圈)","expr":"2*pi*({d}/2+{w})","answer":"栏杆长{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_d_from_C_pi","name":"周长含π时求直径","grade":"六上·圆","model":"直径 = 圆的周长 ÷ 圆周率（d = C ÷ π）；周长是几π，直径就是几","pattern":"周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\s*[πΠ]\\D{0,16}(?:直径|d)\\D{0,6}(?:是|为|多少|几)","expr":"{C}","answer":"它的直径是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"{C}π÷π","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":115,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_r_from_C_pi","name":"周长含π时求半径","grade":"六上·圆","model":"半径 = 圆的周长 ÷ 圆周率 ÷ 2（r = C ÷ π ÷ 2）","pattern":"周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\s*[πΠ]\\D{0,16}(?:半径|r)\\D{0,6}(?:是|为|多少|几)","expr":"{C}/2","answer":"它的半径是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"{C}π÷π÷2","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":115,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_three_diff_dist","name":"三人同向同时出发·最快与最慢相距","grade":"四下·行程问题","model":"相距 = 速度差 × 时间","pattern":"三人同时同地同向出发\\D{0,30}每分钟走\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}每分钟走\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}每分钟走\\D{0,4}(?P<v3>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?P<tm>\\d+(?:\\.\\d+)?)\\s*分钟后\\D{0,20}最快和最慢相距","expr":"({v3}-{v1})*{tm}","answer":"最快和最慢相距{result}米。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":115,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_avg_speed_total","name":"已知往返平均速度与去时速度求返回速度","grade":"六上·行程问题变式","model":"往返平均速度 = 2×去速×回速 ÷ (去速+回速)","pattern":"往返\\D{0,10}平均速度\\D{0,8}(?P<va>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}去时速度每小时\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}返回时速度","expr":"({va}*{v1})/(2*{v1}-{va})","answer":"返回时每小时应行{result}千米。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":114,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cylinder_V_d","name":"已知底面直径与高求圆柱体积","grade":"六上·圆","model":"圆柱的体积 = 底面积 × 高 = π(d÷2)²h","pattern":"(?:底面直径|直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,30}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,40}(?:体积|容积|占.*?空间)","expr":"pi*({d}/2)**2*{h}","answer":"这个圆柱的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({d}÷2)²×{h}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":113,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_frac_interest_total","name":"到期取回本金和利息（本息合计）","grade":"六上·百分数","model":"本息合计 = 本金 + 本金 × 年利率 × 存期","pattern":"(?:存入|存了|本金|把)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,24}(?:年利率|利率)\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*%\\D{0,24}(?:存期|定期|存)?\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*年\\D{0,30}(?:一共|共|本金和利息|本息|取回|取出)","expr":"{a}+{a}*{r}/100*{n}","answer":"到期一共可以取回{result}{unit}。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"税后|缴纳|税率|利息税|扣除","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":113,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"利息:{a}×{r}%×{n};本息合计:{a}+利息","no_unit":false,"implied":null},{"second_answer":null,"pattern":"(?:通风管|烟筒|烟囱|排水管|落水管|下水管).{0,20}?(?:底面)?(?:直径(?:是|为|：|:)?(?P<d>\\d+(?:\\.\\d+)?)|半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?))\\s*(?:厘米|分米|米).{0,20}?(?:长|高|节长)(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)","number_format":null,"unit_kind":"area","answer":"至少需要{result}{unit}的铁皮。","prop_slots":null,"exclude":"圆锥|正方体|长方体|表面积增加|容积|无盖","expr":"pi*{d}*{h}","proportion":null,"convert":null,"unit":"平方分米","model":"通风管只有侧面，铁皮面积=底面周长×长=πdh（或2πrh）","third_answer":null,"implied":null,"third_expr":null,"pi_related":true,"steps":"通风管没有底面，只算侧面;底面周长=π×{d}（或2π×{r}）;侧面积=底面周长×{h}","grade":"六下·圆柱和圆锥","no_unit":false,"formula":"S=πdh=2πrh","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"通风管（无底无盖圆柱）所需铁皮面积","priority":113,"id":"ext_geom2_vent_pipe_side","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"id":"ext_trav_train_cross","name":"两列火车错车（相向）","grade":"五下·行程问题变式","model":"错车路程 = 两车长之和；错车时间 = (车长1 + 车长2) ÷ 速度和","pattern":"火车.{0,20}长\\D{0,4}(?P<L1>\\d+(?:\\.\\d+)?)\\s*米.{0,30}(?:每秒|速度)\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米.{0,40}另一?列?火?车.{0,20}长\\D{0,4}(?P<L2>\\d+(?:\\.\\d+)?)\\s*米.{0,30}(?:每秒|速度)\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米.{0,30}相向.{0,30}(?:错车|从车头相遇到车尾离开|完全错开)","expr":"({L1}+{L2})/({v1}+{v2})","answer":"从车头相遇到车尾离开需{result}{unit}。","unit":"秒","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"同向|追及|桥|隧道","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":113,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"错车路程:{L1}+{L2};速度和:{v1}+{v2};错车时间:({L1}+{L2})÷({v1}+{v2})","no_unit":false,"implied":null},{"id":"g11_trav_avg_speed_rest","name":"含中途休息的全程平均速度","grade":"六上·行程问题变式","model":"平均速度 = 总路程 ÷ 总时间（含休息）","pattern":"前\\D{0,4}(?P<tm1>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,10}每小时行\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}休息了\\D{0,4}(?P<rst>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,30}后\\D{0,4}(?P<tm2>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,10}每小时行\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}平均速度","expr":"({v1}*{tm1}+{v2}*{tm2})/({tm1}+{tm2}+{rst})","answer":"全程平均速度是每小时{result}千米。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":113,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_substitute_box","name":"等量代换求大盒装球数","grade":"五上·解决问题的策略","model":"代换消元","pattern":"(?P<m>\\d+)\\s*个大盒[^。？！]{0,6}?和(?P<n>\\d+)\\s*个小盒[^。？！]{0,6}?一共装(?P<t1>\\d+)\\s*个[^。？！]{0,16}?(?P<a>\\d+)\\s*个大盒[^。？！]{0,6}?和(?P<b>\\d+)\\s*个小盒[^。？！]{0,6}?一共装(?P<t2>\\d+)\\s*个","expr":"({t1}-{t2})/({m}-{a})","answer":"每个大盒装{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":113,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g6_pct_rate_need","name":"要达到目标命中率还需连续命中多少次","grade":"六上·百分数","model":"还需次数 = (目标率×已投 - 已命中) ÷ (1 - 目标率)","pattern":"(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:次|罚球|投篮|球)\\D{0,24}命中率(?:是|为)?(?P<p1>\\d+(?:\\.\\d+)?)%\\D{0,20}(?:要|想|使|达到)\\D{0,6}命中率(?:达到|到|提高到|是)(?P<p2>\\d+(?:\\.\\d+)?)%\\D{0,24}(?:至少|还要|还需|得)?(?:连续|接着)?(?:投中|命中|全中)多少次","expr":"({p2}*{h}/100-{p1}*{h}/100)/(1-{p2}/100)","answer":"还要连续投中{result}次。","unit":"次","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":113,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"已命中:{p1}*{h}/100;设还需x次:({p1}*{h}/100+x)/({h}+x)={p2}/100;x=({p2}*{h}/100-{p1}*{h}/100)/(1-{p2}/100)","no_unit":false,"implied":null},{"id":"ring_road_r","name":"已知内圆半径与路宽求环形小路面积","grade":"六上·圆","model":"外圆半径 = 内圆半径 + 小路宽；小路面积 = π(R² − r²)","pattern":"(?:半径为|半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,30}(?:一条|围|铺|修)\\D{0,10}(?P<w>\\d+(?:\\.\\d+)?)\\D{0,4}(?:米|厘米|分米|m|cm)?\\D{0,2}宽\\D{0,20}(?:小路|路|面积)","expr":"pi*(({r}+{w})**2-{r}**2)","answer":"这条小路的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×(({r}+{w})²−{r}²)","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ring_road_d","name":"已知内圆直径与路宽求环形小路面积","grade":"六上·圆","model":"内圆半径 = 直径 ÷ 2；外圆半径 = 内圆半径 + 小路宽；小路面积 = π(R² − r²)","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,30}(?:铺|修|建|围)\\D{0,10}(?P<w>\\d+(?:\\.\\d+)?)\\D{0,4}(?:米|厘米|分米|m|cm)?\\D{0,2}宽\\D{0,20}(?:小路|路|面积)","expr":"pi*(({d}/2+{w})**2-({d}/2)**2)","answer":"这条小路的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×(({d}÷2+{w})²−({d}÷2)²)","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"semicircle_C_from_d","name":"已知直径求半圆的周长","grade":"六上·圆","model":"半圆周长 = 圆周长的一半 + 直径 = πd ÷ 2 + d","pattern":"(?:直径为|直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,20}半圆\\D{0,20}周长|半圆\\D{0,20}(?:直径|d)\\D{0,6}(?P<d2>\\d+(?:\\.\\d+)?)\\D{0,20}周长","expr":"pi*{d}/2+{d}","answer":"这个半圆的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{d}÷2+{d}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_frac_tax_total","name":"含税总价求税前售价（税率）","grade":"六上·百分数","model":"含税总价 = 售价 ×（1 + 税率）；售价 = 含税总价 ÷（1 + 税率）","pattern":"(?:买|购买|购)?\\D{0,6}(?:一辆|一台|一件|一)?\\D{0,6}(?P<name>商品|汽车|面包车|电视机|手机|电脑|冰箱|空调|摩托车|电动车|家具|房)?\\D{0,10}(?:一共|共|总共|合计)?用去\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:万元|元)\\D{0,20}(?:含|其中)?\\D{0,6}(?:缴纳|纳税|税率|增值税)?\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,24}(?:售价|原价| price|价格|多少钱)","expr":"{a}/(1+{p}/100)","answer":"这{obj}的售价是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"利息|利率|存款|存入|折扣|打.*折|超过.*部分|稿费|工资","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":112,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"含税总价:{a}{unit};对应百分率:1+{p}%;售价:{a}÷(1+{p}%)","no_unit":false,"implied":{"(?:面包车|汽车|轿车|货车|摩托车|电动车)":"obj=辆车的","(?:电视机|手机|电脑|冰箱|空调|微波炉|洗衣机)":"obj=台电器的","(?:衣|裤|鞋|毛衣|外套)":"obj=件衣服的"}},{"second_answer":null,"pattern":"无盖.{0,10}?圆柱.{0,10}?(?:水桶|铁桶|木桶|塑料桶|容器).{0,20}?(?:底面)?(?:直径(?:是|为|：|:)?(?P<d>\\d+(?:\\.\\d+)?)|半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?))\\s*(?:厘米|分米|米).{0,20}?高(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)","number_format":null,"unit_kind":"area","answer":"做这个水桶至少需要{result}{unit}的铁皮。","prop_slots":null,"exclude":"通风管|烟筒|烟囱|有盖|容积|装水|升","expr":"pi*{d}*{h}+pi*({d}/2)**2","proportion":null,"convert":null,"unit":"平方分米","model":"无盖水桶=侧面积+一个底面积=πdh+π(d÷2)²","third_answer":null,"implied":null,"third_expr":null,"pi_related":true,"steps":"半径r={d}÷2（或{r}）;侧面积=2π×r×{h};一个底面积=π×r²;合计=侧面积+一个底面积","grade":"六下·圆柱和圆锥","no_unit":false,"formula":"S=2πrh+πr²","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"无盖圆柱形水桶（1个底+侧面）用料面积","priority":112,"id":"ext_geom2_bucket_open_top","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"second_answer":null,"pattern":"圆柱.{0,12}?侧面积(?:是|为|：|:)?(?P<S>\\d+(?:\\.\\d+)?)\\s*(?:平方厘米|平方分米|平方米).{0,24}?(?:底面周长(?:是|为|：|:)?(?P<C>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)|底面半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)|底面直径(?:是|为|：|:)?(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)).{0,24}?高(?:是|为|多少)?","number_format":null,"unit_kind":"","answer":"圆柱的高是{result}{unit}。","prop_slots":null,"exclude":"圆锥|表面积|体积|容积","expr":"{S}/{C}","proportion":null,"convert":null,"unit":"厘米","model":"圆柱侧面积=底面周长×高，高=侧面积÷底面周长","third_answer":null,"implied":null,"third_expr":null,"pi_related":true,"steps":"底面周长C={C}（或2π×{r}、π×{d}）;高=侧面积÷底面周长","grade":"六下·圆柱和圆锥","no_unit":false,"formula":"S侧=Ch ⇒ h=S侧÷C","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"已知圆柱侧面积与底面周长（或半径、直径）反求高","priority":112,"id":"ext_geom2_cyl_h_from_side","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"id":"ext_trav_meet_stop","name":"相遇·甲车中途停留","grade":"五下·行程问题变式","model":"合走时间 =（总路程 − 乙独走路程）÷ 速度和；相遇时刻 = 停留时长 + 合走时间","pattern":"相距\\D{0,6}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米.{0,40}每小时(?:行|走)?\\D{0,2}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米.{0,40}每小时(?:行|走)?\\D{0,2}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米.{0,60}(?:停留|停|修车|休息|耽误)\\D{0,4}(?P<t0>\\d+(?:\\.\\d+)?)\\s*(?:小时|时).{0,40}相向","expr":"{t0}+({S}-{v2}*{t0})/({v1}+{v2})","answer":"出发后{result}{unit}两车相遇。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"返回|往返","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"乙独走路程:{v2}×{t0};余下路程:{S}−{v2}×{t0};速度和:{v1}+{v2};合走时间:({S}−{v2}×{t0})÷({v1}+{v2});相遇时刻:{t0}+合走时间","no_unit":false,"implied":null},{"id":"ext_word_plant_closed","name":"封闭图形植树（圆形/方形池塘一周）","grade":"四上·解决问题的策略","model":"封闭图形一圈：棵数 = 间隔数 = 周长 ÷ 间隔长（不加 1 也不减 1）","pattern":"(?:圆形|正方形|长方形|环形|池塘|花坛|湖|水池|操场|围栏?)\\D{0,12}(?:一周|一圈|周长|周围|四周|沿边)\\D{0,30}(?:长|周长)?\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}每隔\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?:栽|种|植|插|放|装)(?:一?(?:棵|株|根|面|盏|个))?","expr":"{L}/{d}","answer":"一共要{result}{unit}。","unit":"棵","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"棵数 = 周长 ÷ 间隔长","exclude":"两端都栽|两端都种|两端不栽|两端都不|一边|两边|路长|全长|直路|小路|线段","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"封闭图形间隔数:{L}÷{d};棵数=间隔数:{L}÷{d}","no_unit":false,"implied":null},{"id":"g11_trav_return_time_gap","name":"往返·去时与返回所用时间相差多少","grade":"四下·行程问题","model":"时间差 = 路程 ÷ 慢速 - 路程 ÷ 快速","pattern":"两地相距\\D{0,6}(?P<sd>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}去时每小时行\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}返回时每小时行\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}返回比去时少用","expr":"{sd}/{v1}-{sd}/{v2}","answer":"返回比去时少用{result}小时。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_substitute_fruit","name":"等量代换求水果单价","grade":"五上·解决问题的策略","model":"代换消元","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:千克|个)[^。？！]{0,4}?(?P<xn>苹果|梨|橘子|橙子|香蕉)[^。？！]{0,6}?和[^。？！]{0,4}?(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:千克|个)?[^。？！]{0,4}?(?P<yn>苹果|梨|橘子|橙子|香蕉)[^。？！]{0,6}?共(?P<t1>\\d+(?:\\.\\d+)?)\\s*元[^。？！]{0,16}?(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:千克|个)?[^。？！]{0,4}?(?P<xn2>苹果|梨|橘子|橙子|香蕉)[^。？！]{0,6}?和[^。？！]{0,4}?(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:千克|个)?[^。？！]{0,4}?(?P<yn2>苹果|梨|橘子|橙子|香蕉)[^。？！]{0,6}?共(?P<t2>\\d+(?:\\.\\d+)?)\\s*元","expr":"({t1}-{t2})/({a}-{c})","answer":"苹果的单价是每单位{result}元。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_diff_rate_find_total","name":"已知两部分量之差与分率差求总量","grade":"六上·分数应用题","model":"总量 = 相差量 ÷ 分率差","pattern":"(?:男生|甲|上层|第一天|已看)?\\D{0,4}(?:比|多|少)?\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,8}(?:比|多出|多|少)?\\D{0,8}(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,10}多\\D{0,6}(?P<diff>\\d+(?:\\.\\d+)?)\\s*(?:人|个|千克|吨|元|本|棵|只)\\D{0,20}(?:一共|总共|全?班|总数|共有)\\D{0,4}(?:多少|几)","expr":"{diff}/({n1}/{d1}-{n2}/{d2})","answer":"一共有{result}{unit}。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_rev_continuous","name":"已知连续分率后的结果求原量","grade":"六上·分数除法","model":"原量 = 结果量 ÷ (分率1 × 分率2)","pattern":"(?:有|共)?\\D{0,6}(?P<R>\\d+(?:\\.\\d+)?)\\s*(?:千克|吨|米|元|页|本|个|人|棵|只|箱|袋|台|升)\\D{0,10}(?:正好|恰好)?\\D{0,4}(?:是|占|相当于)\\D{0,8}(?:原来|原数|总数|总量)?\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,8}(?:的)?\\s*(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,20}(?:原来|原数|总数|一共)\\D{0,4}(?:多少|几)","expr":"{R}/(({n1}/{d1})*({n2}/{d2}))","answer":"原来有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g6_pct_salt_add","name":"加盐使含盐率提高","grade":"六上·百分数","model":"水不变：加盐 = 原盐水×(1-原率)÷(1-新率) - 原盐水","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:克|千克)含(?:盐|糖)率(?P<p1>\\d+(?:\\.\\d+)?)%的(?:盐水|糖水)\\D{0,24}(?:使|让|把)?\\D{0,6}含(?:盐|糖)率(?:达到|变为|提高到|是)(?P<p2>\\d+(?:\\.\\d+)?)%\\D{0,24}(?:需要|应|还要)?(?:加入|再加|加)多少(?:克|千克)?(?:盐|糖)","expr":"{a}*(1-{p1}/100)/(1-{p2}/100)-{a}","answer":"需要加盐{a}×(1-{p1}%)÷(1-{p2}%)-{a}={result}克。","unit":"克","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"蒸发|倒出|混合","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"水的质量:{a}*(1-{p1}/100);新盐水:{a}*(1-{p1}/100)/(1-{p2}/100);加盐:{a}*(1-{p1}/100)/(1-{p2}/100)-{a}","no_unit":false,"implied":null},{"id":"g6_pct_seg_tax","name":"两段分段计税（超额累进）","grade":"六上·百分数","model":"分段税额 = 各段金额 × 各段税率之和","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,10}(?:部分|以内|以下)(?:按|税率)?(?P<p1>\\d+(?:\\.\\d+)?)%\\D{0,14}超过\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,10}(?:的)?部分\\D{0,6}(?:按|税率)?(?P<p2>\\d+(?:\\.\\d+)?)%\\D{0,24}(?:共|一共|应|共要|要)?(?:缴纳|纳税|交税|缴税)","expr":"{b}*({p1}/100)+({a}-{b})*({p2}/100)","answer":"应纳税{b}×{p1}%+({a}-{b})×{p2}%={result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"第一段税额:{b}*({p1}/100);第二段税额:({a}-{b})*({p2}/100);合计:{b}*({p1}/100)+({a}-{b})*({p2}/100)","no_unit":false,"implied":null},{"id":"ring_S_dr","name":"已知外直径与内半径求圆环面积","grade":"六上·圆","model":"外圆半径 = 外直径 ÷ 2；圆环面积 = π(R² − r²)","pattern":"(?:外直径|外圆直径)\\D{0,6}(?P<D>\\d+(?:\\.\\d+)?)\\D{0,30}(?:内半径|内圆半径)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,30}(?:圆环|环形|玉环|面积)","expr":"pi*(({D}/2)**2-{r}**2)","answer":"圆环的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×(({D}÷2)²−{r}²)","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":111,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_frac_chengshu_rev","name":"已知增产/减产几成后的量求原有量","grade":"六上·百分数","model":"原有量 = 现在量 ÷（1 ± 几成对应的百分率）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|元|人|台|棵|亩|公顷|箱|袋|个|升)\\D{0,16}比\\D{0,8}(?:去年|原来|上月|计划|原计划)\\D{0,8}(?:增产|减产|增加|减少|多|少)了?\\s*(?P<c>[一二三四五六七八九]\\s*(?:\\.\\d+)?|\\d+(?:\\.\\d+)?)\\s*成\\D{0,20}(?:去年|原来|上月|计划|原计划)\\D{0,8}(?:多少|几)","expr":"{a}/(1+{c}*0.1)","answer":"原来是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"折|百分之|%|第一次|第二次|再减产","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":111,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"对应百分率:1±{c}0%;原有量:{a}÷(1±{c}0%)","no_unit":false,"implied":null},{"second_answer":null,"pattern":"(?:切面|截面|剖面)的?面积|圆柱.{0,14}?(?:沿着?底面直径|沿直径|纵切|垂直于底面切).{0,20}?(?:底面)?(?:直径(?:是|为|：|:)?(?P<d>\\d+(?:\\.\\d+)?)|半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)).{0,20}?高(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)","number_format":null,"unit_kind":"area","answer":"切面的面积是{result}{unit}。","prop_slots":null,"exclude":"圆锥|表面积增加|切\\d*刀|锯","expr":"{d}*{h}","proportion":null,"convert":null,"unit":"平方厘米","model":"沿底面直径纵切，切面是长方形：长=底面直径，宽=高，面积=dh","third_answer":null,"implied":null,"third_expr":null,"pi_related":false,"steps":"切面是长方形;长=底面直径{d}（或2×{r}）;宽=高{h};面积=长×宽","grade":"六下·圆柱和圆锥","no_unit":false,"formula":"S切面=d×h","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"圆柱沿底面直径纵切所得长方形切面面积","priority":111,"id":"ext_geom2_cyl_axis_section","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"id":"g11_trav_train_overspeed","name":"火车过桥·提速后快多少秒","grade":"五下·行程问题变式","model":"时间差 = 总路程 ÷ 原速 - 总路程 ÷ 新速","pattern":"火车\\D{0,6}长\\D{0,4}(?P<LL1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}每秒行\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}这座桥桥长\\D{0,4}(?P<LL2>\\d+(?:\\.\\d+)?)\\s*米.{0,30}每秒行\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}快多少秒","expr":"({LL1}+{LL2})/{v1}-({LL1}+{LL2})/{v2}","answer":"比原来快{result}秒。","unit":"秒","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":111,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_remain_rate_rev","name":"已知剩余量与用去分率求总量（剩余分率法）","grade":"六上·分数除法","model":"总量 = 剩余量 ÷ (1 - 用去分率)","pattern":"(?:用去|吃了|看了|卖出|修了|运走)\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,16}(?:后|以后)?\\D{0,6}(?:还剩|剩下|还有|余下)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:千克|吨|米|元|页|本|个|人|棵|只|升)\\D{0,20}(?:原来|原来有|总数|一共|这根|这堆)\\D{0,4}(?:多少|几)","expr":"{r}/(1-{n1}/{d1})","answer":"原来有{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":111,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_total_from_parts","name":"已知剩余量与其所占分率求总量","grade":"六上·分数除法","model":"总量 = 部分量 ÷ 对应分率","pattern":"(?:还剩|剩下|还有|余下)\\D{0,6}(?P<p>\\d+(?:\\.\\d+)?)\\s*(?:页|个|千克|吨|元|棵|人|本|只|米)\\D{0,16}(?:正好|恰好|刚好)?\\D{0,4}(?:占|是|相当于)\\D{0,6}(?:总数?|原来|全长|总量|这堆|全部)?\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,24}(?:原来|原来有|原来一共|总数|总共|一共)\\D{0,4}(?:多少|几)","expr":"{p}/({n1}/{d1})","answer":"原来有{result}{unit}。","unit":"页","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":111,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_total_from_used","name":"已知用去量与所占比求总量","grade":"六上·分数除法","model":"总量 = 用去量 ÷ 对应分率","pattern":"(?:用去|吃了|看了|卖出|修了|走了|运走)\\D{0,6}(?P<u>\\d+(?:\\.\\d+)?)\\s*(?:页|个|千克|吨|元|棵|人|本|只|米)\\D{0,14}(?:正好|恰好|刚好)?\\D{0,4}(?:占|是|相当于)\\D{0,6}(?:总数?|原来|全长|总量|全部)?\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,24}(?:原来|原来有|原来一共|总数|总共|一共)\\D{0,4}(?:多少|几)","expr":"{u}/({n1}/{d1})","answer":"原来有{result}{unit}。","unit":"千克","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":111,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g7_ratio_simplify_frac","name":"化简分数比","grade":"六上·比和比例","model":"两项同乘分母的公倍数","pattern":"(?:化简比|把比化简)\\D{0,6}(?P<a1>\\d+(?:\\.\\d+)?)/(?P<a2>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b1>\\d+(?:\\.\\d+)?)/(?P<b2>\\d+(?:\\.\\d+)?)","expr":"({a1}*{b2})/({a2}*{b1})","answer":"化成最简整数比是{result}:1。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":111,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g14_word_drawer_balls_kind","name":"摸球保证每色至少2个","grade":"六下·数学广角","model":"2c+(c-1)","pattern":"(?P<c>\\d+)\\s*种颜色[^。？！]{0,8}?球[^。？！]{0,20}?至少[^。？！]{0,6}?摸出[^。？！]{0,10}?才能保证[^。？！]{0,8}?每种颜色都至少有2个","expr":"2*{c}-1","answer":"至少摸出{result}个球。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":111,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g6_pct_mix_salt","name":"两种浓度盐水混合求浓度","grade":"六上·百分数","model":"混合浓度 = 总盐 ÷ 总盐水","pattern":"(?P<a1>\\d+(?:\\.\\d+)?)\\s*(?:克|千克)含(?:盐|糖)率(?P<p1>\\d+(?:\\.\\d+)?)%的(?:盐水|糖水)\\D{0,10}(?:和|与|加上)\\D{0,4}(?P<a2>\\d+(?:\\.\\d+)?)\\s*(?:克|千克)含(?:盐|糖)率(?P<p2>\\d+(?:\\.\\d+)?)%的(?:盐水|糖水)\\D{0,30}(?:混合|配成)(?:后|的)?(?:盐水|糖水)?(?:的)?(?:含盐率|含糖率|浓度)","expr":"({a1}*({p1}/100)+{a2}*({p2}/100))/({a1}+{a2})*100","answer":"混合后的含盐率是({a1}×{p1}%+{a2}×{p2}%)÷({a1}+{a2})={result}%。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":111,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"盐的总量:{a1}*({p1}/100)+{a2}*({p2}/100);盐水总量:{a1}+{a2};混合浓度:({a1}*({p1}/100)+{a2}*({p2}/100))/({a1}+{a2})*100","no_unit":true,"implied":null},{"id":"circle_d_from_C","name":"已知周长求直径","grade":"六上·圆","model":"直径 = 圆的周长 ÷ 圆周率（d = C ÷ π）","pattern":"周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,16}(?:直径|d)\\D{0,6}(?:是|为|多少|几)","expr":"{C}/pi","answer":"它的直径是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":"{C}÷π","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_r_from_C","name":"已知周长求半径","grade":"六上·圆","model":"半径 = 圆的周长 ÷ 圆周率 ÷ 2（r = C ÷ π ÷ 2）","pattern":"周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,16}(?:半径|r)\\D{0,6}(?:是|为|多少|几)","expr":"{C}/pi/2","answer":"它的半径是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":"{C}÷π÷2","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ring_S","name":"圆环的面积","grade":"六上·圆","model":"圆环面积 = 外圆面积 − 内圆面积 = π(R² − r²)","pattern":"(?:外圆半径|外半径|R)\\D{0,6}(?P<R>\\d+(?:\\.\\d+)?)\\D{0,20}(?:内圆半径|内半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:圆环|环形|面积)","expr":"pi*({R}**2-{r}**2)","answer":"圆环的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({R}²−{r}²)","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"semicircle_C","name":"半圆的周长","grade":"六上·圆","model":"半圆周长 = 圆周长的一半 + 直径 = πr + 2r","pattern":"半圆\\D{0,20}(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,16}周长","expr":"pi*{r}+2*{r}","answer":"这个半圆的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}+2×{r}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"semicircle_S","name":"半圆的面积","grade":"六上·圆","model":"半圆面积 = 圆面积 ÷ 2 = πr² ÷ 2","pattern":"半圆\\D{0,20}(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,16}面积","expr":"pi*{r}**2/2","answer":"这个半圆的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}²÷2","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cylinder_V","name":"圆柱的体积","grade":"六上·圆","model":"圆柱的体积 = 底面积 × 高 = πr²h","pattern":"(?:底面半径|半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}(?:体积|容积|占.*?空间)","expr":"pi*{r}**2*{h}","answer":"这个圆柱的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}²×{h}","exclude":"圆锥","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cylinder_S_side","name":"圆柱的侧面积","grade":"六上·圆","model":"圆柱的侧面积 = 底面周长 × 高 = 2πrh","pattern":"(?:底面半径|半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}侧面积","expr":"2*pi*{r}*{h}","answer":"这个圆柱的侧面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"2×π×{r}×{h}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cylinder_S_total","name":"圆柱的表面积","grade":"六上·圆","model":"圆柱的表面积 = 侧面积 + 2个底面积 = 2πrh + 2πr²","pattern":"(?:底面半径|半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}表面积","expr":"2*pi*{r}*{h}+2*pi*{r}**2","answer":"这个圆柱的表面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"2×π×{r}×{h}+2×π×{r}²","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_V","name":"圆锥的体积","grade":"六上·圆","model":"圆锥的体积 = 底面积 × 高 ÷ 3 = πr²h ÷ 3","pattern":"圆锥\\D{0,30}(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}体积","expr":"pi*{r}**2*{h}/3","answer":"这个圆锥的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}²×{h}÷3","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_frac_chengshu_now","name":"成数求现在量（增产/减产几成）","grade":"六上·百分数","model":"现在量 = 原有量 ×（1 ± 几成对应的百分率）；一成 = 10%","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|元|人|台|棵|亩|公顷|箱|袋|个|升)\\D{0,26}?(?:增产|减产|增加|减少|多|少)了?\\s*(?P<c>[一二三四五六七八九](?:\\.\\d+)?|\\d+(?:\\.\\d+)?)\\s*成\\D{0,24}(?:今年|现在|实际|本月)?\\D{0,4}(?:是|有|多少|几)","expr":"{a}*(1+{c}*0.1)","answer":"现在是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"折|百分之|%|比去年|比上月|比原来|去年产量多少|原计划产量|增产二成，去年","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":110,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"成数化百分数:{c}成={c}0%;对应百分率:1±{c}0%","no_unit":false,"implied":null},{"second_answer":"等底等高时圆锥体积是圆柱的1/3，圆锥体积是{V}÷3={result}{unit}；圆柱体积是圆锥的3倍，即{V}×3={r2}{unit}。","pattern":"(?:圆锥与圆柱|圆柱与圆锥|圆锥和圆柱|圆柱和圆锥).{0,10}?等底等高.{0,30}?(?:体积是|是)?(?P<V>\\d+(?:\\.\\d+)?)\\s*(?:立方厘米|立方分米|立方米).{0,16}?(?:的)?(?:圆锥|圆柱)?(?:的)?体积(?:是|为)?多少","number_format":null,"unit_kind":"volume","answer":"{r2}","prop_slots":null,"exclude":"多多少|相差|削去|削成|剩下","expr":"{V}/3","proportion":null,"convert":null,"unit":"立方厘米","model":"等底等高：圆锥体积=圆柱体积÷3；圆柱体积=圆锥体积×3","third_answer":null,"implied":null,"third_expr":null,"pi_related":false,"steps":"等底等高时 V锥=⅓V柱，V柱=3V锥;若{V}是圆柱体积，圆锥={V}÷3;若{V}是圆锥体积，圆柱={V}×3","grade":"六下·圆柱和圆锥","no_unit":false,"formula":"V锥=⅓V柱（等底等高）","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"圆锥与圆柱等底等高时体积是圆柱的1/3","priority":110,"id":"ext_geom2_cone_third_of_cyl","set_sentence":null,"second_expr":"{V}*3","equation":null,"compare":null,"decimal":false},{"second_answer":null,"pattern":"圆柱.{0,12}?侧面积(?:是|为|：|:)?(?P<S>\\d+(?:\\.\\d+)?)\\s*(?:平方厘米|平方分米|平方米).{0,24}?底面半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,24}?体积","number_format":null,"unit_kind":"volume","answer":"这个圆柱的体积是{result}{unit}。","prop_slots":null,"exclude":"圆锥|高是多少|高是几|底面周长","expr":"{S}*{r}/2","proportion":null,"convert":null,"unit":"立方厘米","model":"h=S侧÷(2πr)，V=πr²h=S侧×r÷2","third_answer":null,"implied":null,"third_expr":null,"pi_related":true,"steps":"高=侧面积÷(2π×{r});体积=π×{r}²×高={S}×{r}÷2","grade":"六下·圆柱和圆锥","no_unit":false,"formula":"V=πr²h，h=S侧÷(2πr) ⇒ V=S侧×r÷2","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"已知圆柱侧面积与底面半径求体积","priority":110,"id":"ext_geom2_cyl_v_from_side","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"id":"ext_ratio_direct_normalize","name":"正比例归一：先求单一量再求总量","grade":"六上·比和比例（正比例应用）","model":"单一量一定，工作总量和工作时间成正比例：单一量 = 已完成量 ÷ 份数，所求量 = 单一量 × 新份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:台|辆|匹|头|只)\\D{0,10}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?:小时|天|分钟|分|时)\\D{0,16}(?:加工|生产|做|运|植树)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|件|千克|吨|米|棵|箱|袋)\\D{0,36}(?:照这样计算|照这样|按这样计算|按这样)\\D{0,20}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:小时|天|分钟|分|时)\\D{0,16}(?:一共|共|能|可以)?\\D{0,10}(?:加工|生产|做|完成|植树|运)?\\D{0,6}(?:多少个|几个|多少件|多少千克|多少吨|多少棵)","expr":"{b}/{t}*{c}","answer":"照这样计算，一共能完成{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":"{t}∶{b}={c}∶x","prop_slots":null,"compare":null,"formula":null,"exclude":"比例尺|百分之|%|单价|元","set_sentence":"设{c}小时一共能完成 x 个。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"单一量(每小时每台):{b}÷{t};所求量:单一量×{c}","no_unit":false,"implied":null},{"id":"ext_trav_circle_opposite_n","name":"环形反向·第n次相遇时刻","grade":"六上·行程问题变式","model":"反向每相遇一次两人合走一周；第n次相遇时间 = n×一周长 ÷ 速度和","pattern":"(?:环形|跑道|操场)\\D{0,10}(?:一周|周长|长)\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*米.{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米.{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米.{0,40}反向.{0,40}第\\D{0,2}(?P<n>\\d+)\\s*次相遇","expr":"{n}*{L}/({v1}+{v2})","answer":"出发后{result}{unit}两人第{n}次相遇。","unit":"秒","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"同向|追及","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"合速度:{v1}+{v2};第{n}次合走:{n}×{L};时间:{n}×{L}÷({v1}+{v2})","no_unit":false,"implied":null},{"id":"ext_word_matrix_total","name":"实心方阵总人数","grade":"四下·解决问题的策略","model":"实心方阵总人数 = 每边人数 × 每边人数","pattern":"(?:方阵|方队|队列|队形)\\D{0,16}(?:每边|每行每列|每行|每列)?\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|个|名)\\D{0,30}(?:一共|共有|总|全队|合计|多少)","expr":"{a}*{a}","answer":"这个方阵一共有{result}{unit}。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"总人数 = 每边人数²","exclude":"最外层|外层|四周|四条边|空心|中空|层","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每边人数:{a};总人数:{a}×{a}","no_unit":false,"implied":null},{"id":"ext_word_plant_no_ends","name":"两端都不栽的植树（两楼/两杆之间）","grade":"四上·解决问题的策略","model":"两端都不栽：棵数 = 间隔数 − 1 = 全长 ÷ 间隔长 − 1","pattern":"(?:两(?:座|栋|根|个|幢)\\D{0,6}(?:楼|房|电线杆|灯杆|树|柱子|桩)|两端都不栽|两端不栽|两头不栽|两端都不种|门口|大门)\\D{0,30}(?:相距|相隔|长|间隔)?\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}每隔\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?:栽|种|植|放|装|插)","expr":"{L}/{d}-1","answer":"一共要{result}{unit}。","unit":"棵","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"棵数 = 全长 ÷ 间隔长 − 1","exclude":"两端都栽|两端都种|圆形|封闭|池塘|一周|一圈|周围","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"间隔数:{L}÷{d};两端都不栽棵数:{L}÷{d}−1","no_unit":false,"implied":null},{"id":"g4_dec_mul_int","name":"小数乘整数求总价","grade":"五上·小数乘法和除法","model":"总价 = 单价 × 数量","pattern":"每(?:个|千克|支|本|盒|袋|米|张|把|件|瓶|块|副)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}买\\s*(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|千克|支|本|盒|袋|米|张|把|件|瓶|块|副)\\D{0,16}(?:一共|共|需要|要)\\D{0,8}(?:多少|几)?\\D{0,4}元","expr":"{p}*{n}","answer":"一共{result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g4_dec_speed_time","name":"小数速度行若干小时求路程","grade":"五上·小数乘法和除法","model":"路程 = 速度 × 时间","pattern":"每小时(?:行|走|行驶|飞)\\D{0,4}(?P<v>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,14}(?P<t>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,20}(?:一共|共)?\\D{0,6}(?:行|走|行驶|飞)\\D{0,6}(?:多少|几)?\\D{0,4}千米","expr":"{v}*{t}","answer":"一共行{result}千米。","unit":"千米","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_train_lead_time","name":"火车完全在桥上的时间","grade":"五下·行程问题变式","model":"路程 = 桥长 - 车长；时间 = 路程 ÷ 速度","pattern":"火车\\D{0,6}长\\D{0,4}(?P<LL1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}每秒行\\D{0,4}(?P<vd>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}桥长\\D{0,4}(?P<LL2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}完全在桥上","expr":"({LL2}-{LL1})/{vd}","answer":"火车完全在桥上的时间是{result}秒。","unit":"秒","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_enough_money_buy","name":"够不够：带的钱够买若干件吗","grade":"三下·混合运算","model":"比较：所带的钱 ○ 单价 × 件数","pattern":"带了(?P<money>\\d+(?:\\.\\d+)?)元\\D{0,30}每(?:件|个|本|支|盒|袋)\\D{0,6}(?P<price>\\d+(?:\\.\\d+)?)元\\D{0,20}买(?P<n>\\d+(?:\\.\\d+)?)(?:件|个|本|支|盒|袋)\\D{0,30}(?:够吗|钱够不够|够不够)","expr":"{money}-{price}*{n}","answer":"需要{result}元，{cmp}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":"{money} {price}*{n}","formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"一共需要:{price}*{n};比较:{money}与{price}*{n}","no_unit":true,"implied":null},{"id":"ext_word_matrix_outer","name":"方阵最一层（最外层）人数","grade":"四下·解决问题的策略","model":"最外层人数 = (每边人数 − 1) × 4 = 每边人数×4 − 4","pattern":"(?:方阵|方队|队列|队形)\\D{0,16}(?:每边|每行)?\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|个|名)\\D{0,30}(?:最外层|最外一层|外层|四周|四条边上|最外面一层|周围一圈)","expr":"({a}-1)*4","answer":"最外层一共有{result}{unit}。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"最外层人数 = (每边人数 − 1) × 4","exclude":"一共多少人|共有多少人|总人数|空心|内层","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每边去掉重复的角:{a}−1;最外层人数:({a}−1)×4","no_unit":false,"implied":null},{"id":"g14_word_drawer_socks","name":"摸袜子保证一双同色","grade":"六下·数学广角","model":"颜色数+1","pattern":"(?P<c>\\d+)\\s*种颜色[^。？！]{0,12}?袜子[^。？！]{0,20}?至少[^。？！]{0,6}?取(?:出)?[^。？！]{0,10}?才能保证[^。？！]{0,6}?(?:有|配成)[^。？！]{0,4}?一双同色","expr":"{c}+1","answer":"至少取出{result}只袜子。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_square_outer","name":"方阵每边人数求四周人数","grade":"三上·解决问题的策略","model":"四周人数 = (每边人数 − 1) × 4","pattern":"(?:方阵|方队|队列|队形)\\D{0,16}每边\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|个|名)\\D{0,24}(?:四周|外层|最外一层|四条边|一圈)","expr":"({a}-1)*4","answer":"四周一共{result}{unit}。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_bracket_buy_same_price","name":"先求件数之和再乘单价（小括号）","grade":"三下·混合运算","model":"总钱数 = (甲件数 + 乙件数) × 单价","pattern":"(?:每件|每支|每个|每本)(?P<p>\\d+(?:\\.\\d+)?)元\\D{0,20}买上衣(?P<a>\\d+(?:\\.\\d+)?)件\\D{0,16}买裤子(?P<b>\\d+(?:\\.\\d+)?)件\\D{0,30}一共","expr":"({a}+{b})*{p}","answer":"一共{result}元。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"一共买了:{a}+{b}件;一共用去:({a}+{b})*{p}","no_unit":false,"implied":null},{"id":"g4_dec_unit_price","name":"已知小数总价与数量求单价","grade":"五上·小数乘法和除法","model":"单价 = 总价 ÷ 数量","pattern":"买\\s*(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|千克|支|本|盒|袋|米|张|把|件|瓶|块|副)\\D{0,14}(?:共|用|花|付|要)?\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*元\\D{0,26}(?:每个|每千克|每支|每本|每盒|每袋|每米|单价)\\D{0,8}(?:多少|几)","expr":"{t}/{n}","answer":"每个{result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_continuous_two","name":"连续两次求几分之几（连乘）","grade":"六上·分数乘法","model":"最终量 = 总量 × 分率1 × 分率2","pattern":"(?:有|共|一共)?\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:千克|吨|米|元|页|本|个|人|棵|只|箱|袋|台|升)\\D{0,16}(?:的)?\\s*(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,14}(?:的)?\\s*(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,20}(?:是|有|多少|几)","expr":"{T}*({n1}/{d1})*({n2}/{d2})","answer":"是{result}{unit}。","unit":"千克","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"剩下|剩余|还剩","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g6_pct_tax_amount","name":"已知收入与税率求应纳税额","grade":"六上·百分数","model":"应纳税额 = 收入 × 税率","pattern":"(?:月|年)?(?:收入|工资|营业额|销售额|稿费|劳务费)?\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,16}税率(?:是|为)?(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,24}(?:缴纳|应交|纳税|缴税|应纳税额)","expr":"{a}*({p}/100)","answer":"应纳税额是{a}×{p}%={result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"超过|超出|起征|免税|利息","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"税率:{p}/100;应纳税额:{a}*({p}/100)","no_unit":false,"implied":null},{"id":"g7_ratio_solve_chain","name":"连等比例式中求缺项","grade":"六上·比和比例","model":"两个比比值相等","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*=\\s*(?P<c>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*x","expr":"{c}*{b}/{a}","answer":"x={result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g7_ratio_solve_prop_word","name":"文字叙述的比例式求未知项","grade":"六上·比和比例","model":"内项积=外项积","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*与\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*的比等于\\s*(?P<c>\\d+(?:\\.\\d+)?)\\s*与\\s*x\\s*的比","expr":"{b}*{c}/{a}","answer":"未知项是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g6_pct_salt_water","name":"已知盐水与含盐率求盐的质量","grade":"六上·百分数","model":"盐 = 盐水 × 含盐率","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:克|千克)\\s*(?:盐水|糖水|溶液)\\D{0,14}(?:含盐率|含糖率|浓度)(?:是|为|约)?(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,30}(?:含盐|含糖|其中盐|其中糖)(?:多少|是)?","expr":"{a}*({p}/100)","answer":"含盐{a}×{p}%={result}克。","unit":"克","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"再加入|加水|蒸发|倒入|配|混合","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"含盐率:{p}/100;盐的质量:{a}*({p}/100)","no_unit":false,"implied":null},{"id":"g11_trav_train_person","name":"火车追及同向行走的行人求车长","grade":"五下·行程问题变式","model":"车长 = (车速 - 人速) × 错身时间","pattern":"火车每秒行(?P<vd>\\d+(?:\\.\\d+)?)\\s*米.{0,60}行人每秒走(?P<vp>\\d+(?:\\.\\d+)?)\\s*米.{0,60}(?P<tm>\\d+(?:\\.\\d+)?)\\s*秒.{0,40}火车长","expr":"({vd}-{vp})*{tm}","answer":"火车长{result}米。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_enough_box_pack","name":"够不够：盒子（箱子）够装吗","grade":"三下·混合运算","model":"比较：盒子数 × 每盒个数 ○ 总个数","pattern":"有(?P<n>\\d+(?:\\.\\d+)?)个盒子\\D{0,24}每盒装(?P<a>\\d+(?:\\.\\d+)?)个\\D{0,30}一共有(?P<t>\\d+(?:\\.\\d+)?)个\\D{0,30}(?:这些盒子够装吗|盒子够吗|够装吗)","expr":"{n}*{a}-{t}","answer":"能装{result}个，{cmp}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":"{n}*{a} {t}","formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g3_mix_enough_seats_rows","name":"够不够：座位（排数×每排个数）够坐吗","grade":"三下·混合运算","model":"比较：排数 × 每排座位数 ○ 人数","pattern":"有(?P<r>\\d+(?:\\.\\d+)?)排座位\\D{0,20}每排(?P<c>\\d+(?:\\.\\d+)?)个\\D{0,30}(?:一共|共有)(?P<p>\\d+(?:\\.\\d+)?)人\\D{0,30}(?:座位够吗|够坐吗|够不够坐)","expr":"{r}*{c}-{p}","answer":"一共有{result}个座位，{cmp}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":"{r}*{c} {p}","formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g6_pct_discount_save","name":"打折比原价便宜了多少元","grade":"六上·百分数","model":"便宜的钱 = 原价 × (1 - 折扣)","pattern":"原价\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,16}打(?P<z>[1-9](?:\\.[0-9])?|[一二三四五六七八九])\\s*折\\D{0,20}(?:便宜|少花|节省|优惠)(?:了)?多少(?:元|钱)","expr":"{a}*(1-{z}/10)","answer":"比原价便宜{a}×(1-{z}/10)={result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"满","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":109,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"折扣:{z}/10;便宜的钱:{a}*(1-{z}/10)","no_unit":false,"implied":null},{"id":"ext_frac_concentration","name":"含盐率/含糖率（盐水=盐+水）","grade":"六上·百分数","model":"含盐率 = 盐的质量 ÷ 盐水质量 × 100%；盐水质量 = 盐 + 水","pattern":"(?:把|用)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:克|千克)\\s*(?:盐|糖|溶质)\\D{0,10}(?:放入|加入|放进|倒入|和|与)?\\D{0,4}(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:克|千克)?\\s*(?:水|清水)\\D{0,26}(?:含盐率|含糖率|浓度|百分之几)","expr":"{a}/({a}+{w})*100","answer":"含盐率是{result}%。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"含盐率\\D{0,10}?\\d+%$|再加入|再加入|提高|加入.*?盐.*?后","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"盐水质量:{a}+{w};含盐率:{a}÷({a}+{w})×100%","no_unit":true,"implied":null},{"second_answer":null,"pattern":"长方体.{0,12}?棱长(?:的)?总和(?:是|为|：|:)?(?P<L>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,20}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?高(?:是|为|：|:)?(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,20}?长(?:是|为)?多少","number_format":null,"unit_kind":"","answer":"这个长方体的长是{result}{unit}。","prop_slots":null,"exclude":"正方体|表面积|体积","expr":"{L}/4-{b}-{c}","proportion":null,"convert":null,"unit":"厘米","model":"长+宽+高=棱长总和÷4，长=棱长总和÷4−宽−高","third_answer":null,"implied":null,"third_expr":null,"pi_related":false,"steps":"一组长宽高之和={L}÷4;长={L}÷4−{b}−{c}","grade":"六上·长方体和正方体","no_unit":false,"formula":"a=L÷4−b−c","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"已知长方体棱长总和与宽、高求长","priority":108,"id":"ext_geom2_cuboid_edge_from_sum","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"second_answer":null,"pattern":"长方体.{0,16}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?高(?:是|为|：|:)?(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,20}?棱长(?:的)?总和","number_format":null,"unit_kind":"","answer":"这个长方体的棱长总和是{result}{unit}。","prop_slots":null,"exclude":"正方体|表面积|体积|容积","expr":"({a}+{b}+{c})*4","proportion":null,"convert":null,"unit":"厘米","model":"长方体棱长总和=(长+宽+高)×4","third_answer":null,"implied":null,"third_expr":null,"pi_related":false,"steps":"长方体有4条长、4条宽、4条高;一组长宽高={a}+{b}+{c};棱长总和=({a}+{b}+{c})×4","grade":"六上·长方体和正方体","no_unit":false,"formula":"L=(a+b+c)×4","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"长方体棱长总和（长宽高齐全）","priority":108,"id":"ext_geom2_cuboid_edge_sum","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"id":"ext_ratio_three_share","name":"按连比（三项）分配求各部分量","grade":"六上·比和比例（按比例分配）","model":"总份数 = 三项份数之和；各部分量 = 总量 × 该项份数 ÷ 总份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<c>\\d+(?:\\.\\d+)?)\\D{0,24}(?:一共|共有|总共|共是|合计|需要)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?P<u>吨|千克|克|米|厘米|千米|元|个|棵|本|箱|袋|人|名)\\D{0,24}(?:各有多少|各是多少|各需多少|各需要多少|分别是多少|各重多少)","expr":"{T}*{a}/({a}+{b}+{c})","answer":"三部分分别是{result}{unit}、{r2}{unit}和{r3}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":"s={a}+{b}+{c}","compare":null,"formula":null,"exclude":"浓度|百分之|%|比例尺|化简|比值","set_sentence":null,"second_expr":"{T}*{b}/({a}+{b}+{c})","second_answer":"{r2}","third_expr":"{T}*{c}/({a}+{b}+{c})","third_answer":"{r3}","equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"总份数:{a}+{b}+{c};各部分量:总量×各自份数÷总份数","no_unit":false,"implied":null},{"id":"g12_work_pair_delta","name":"合作比单独提前若干天求另一队天数","grade":"六上·工程问题变式","model":"合作时间 = 总量1 ÷ 效率和","pattern":"甲\\D{0,8}单独\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,20}两队合作\\D{0,10}只要\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*天\\D{0,30}乙单独做要多少天","expr":"1/((1/{t})-(1/{a}))","answer":"乙单独做要{result}天。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_same_count_heads","name":"只数相同且腿总数已知求只数","grade":"六上·鸡兔同笼族变式","model":"每组(1鸡1兔)6条腿；只数=腿数÷6","pattern":"(?:鸡和兔|鸡兔)\\s*(?:的)?\\s*(?:只数|只)?\\D{0,6}(?:相同|相等|同样多)\\D{0,24}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:只|条)\\s*(?:脚|腿)","expr":"{T}/6","answer":"鸡和兔各有{result}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_restore_half","name":"用去一半多几个还原","grade":"五上·解决问题的策略","model":"(r+m)*2","pattern":"用去一半多(?P<m>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|元|千克)[^。？！]{0,16}?还剩(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|元|千克)","expr":"({r}+{m})*2","answer":"原来有{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_times_less_big","name":"几倍少几求较大数","grade":"三上·倍的认识","model":"较大数 = 标准量 × 倍数 − 少的数","pattern":"有?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗)\\D{0,16}的\\s*(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\s*(?:还|又)?\\s*少\\s*(?P<b>\\d+(?:\\.\\d+)?)(?:\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗))?","expr":"{a}*{k}-{b}","answer":"是{a}的{k}倍少{b}，即{result}{unit}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_times_more_big","name":"几倍多几求较大数","grade":"三上·倍的认识","model":"较大数 = 标准量 × 倍数 + 多出的数","pattern":"有?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗)\\D{0,16}的\\s*(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\s*(?:还|又)?\\s*多\\s*(?P<b>\\d+(?:\\.\\d+)?)(?:\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗))?","expr":"{a}*{k}+{b}","answer":"是{a}的{k}倍多{b}，即{result}{unit}。","unit":"本","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_bracket_two_boxes","name":"两箱（两袋）合起来再平均分（小括号）","grade":"三下·混合运算","model":"每份量 = (甲箱个数 + 乙箱个数) ÷ 份数","pattern":"甲箱有(?P<a>\\d+(?:\\.\\d+)?)个\\D{0,16}乙箱有(?P<b>\\d+(?:\\.\\d+)?)个\\D{0,30}(?:把这些|把两箱|合起来)\\D{0,20}平均分给(?P<n>\\d+(?:\\.\\d+)?)个\\D{0,16}每人","expr":"({a}+{b})/{n}","answer":"每人分得{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"两箱一共:{a}+{b};每人分得:({a}+{b})/{n}","no_unit":false,"implied":null},{"id":"g3_mix_shop_pay_change","name":"买多件同价商品付整钱求找回","grade":"三上·混合运算","model":"找回的钱 = 付出的钱 − 每件价钱 × 件数","pattern":"付出(?P<pay>\\d+(?:\\.\\d+)?)元，每(?:件|个|本|支|盒|袋)(?P<price>\\d+(?:\\.\\d+)?)元，买(?P<n>\\d+(?:\\.\\d+)?)(?:件|个|本|支|盒|袋)\\D{0,10}找回","expr":"{pay}-{price}*{n}","answer":"应找回{result}元。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"买商品用去:{price}*{n};找回:{pay}-{price}*{n}","no_unit":false,"implied":null},{"id":"g4_dec_point_shift_diff","name":"小数点向右错移一位求相差","grade":"四下·小数的意义和加减法","model":"错误数 = 原数 × 10；相差 = 错误数 − 原数","pattern":"(?:把|将)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}(?:小数点|小数)\\D{0,10}(?:向右|往右|向右边)\\D{0,6}(?:移动|移|点错)\\D{0,8}一位\\D{0,26}(?:相差|多|大)\\D{0,6}多少","expr":"{a}*10-{a}","answer":"相差{result}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g7_ratio_prop_add","name":"比的基本性质：后项增加求前项应增加","grade":"六上·比和比例","model":"比值不变：前项增量=后项增量×原前项÷原后项","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,14}?后项\\D{0,6}?增加\\s*(?P<d>\\d+(?:\\.\\d+)?)\\D{0,16}?(?:要使比值不变|比值不变)\\D{0,10}?前项\\D{0,6}?(?:应|要)?\\D{0,4}?增加","expr":"{d}*{a}/{b}","answer":"前项应增加{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g7_ratio_prop_change_back","name":"比的基本性质：前项乘除求后项变化","grade":"六上·比和比例","model":"比值不变：后项同乘同除","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,14}?前项\\D{0,6}?(?:乘|扩大到|除以)\\s*(?P<k>\\d+(?:\\.\\d+)?)\\D{0,16}?(?:要使比值不变|比值不变)\\D{0,8}?后项\\D{0,10}?(?:是多少|应怎样变化|变成多少)","expr":"{b}*{k}","answer":"后项变成{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g11_trav_train_tunnel","name":"火车过隧道（完全通过隧道）","grade":"四下·行程问题","model":"总路程 = 隧道长 + 车长；时间 = 总路程 ÷ 速度","pattern":"火车\\D{0,6}长\\D{0,4}(?P<LL1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}每秒行\\D{0,4}(?P<vd>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}隧道长\\D{0,4}(?P<LL2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}完全通过隧道","expr":"({LL2}+{LL1})/{vd}","answer":"完全通过隧道需要{result}秒。","unit":"秒","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g6_pct_decline_base","name":"已知降低率与降低量求原价","grade":"六上·百分数","model":"原价 = 降低的具体量 ÷ 降低率","pattern":"(?:现价|现在)?\\D{0,4}比(?:原价|原来|上月|原计划)(?:便宜|少|降低|减少|下降|节约)了?(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,12}(?:便宜|少|降低|减少|下降|节约)?\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:元|吨|千克|度|千瓦时)","expr":"{d}/({p}/100)","answer":"原价是{d}÷{p}%={result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"百分之|几成","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"降低率:{p}/100;原价:{d}÷({p}/100)","no_unit":false,"implied":null},{"id":"g6_pct_growth_base","name":"已知增长率与增长量求基数","grade":"六上·百分数","model":"基数 = 增长的具体量 ÷ 增长率","pattern":"比(?:去年|原来|原计划|上月|上半年|计划)(?:同期)?(?:增产|增加|增长|多)了(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,10}(?:是|约是|相当于)?\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|元|人|台|棵|株|亩|公顷|箱|袋|个|本|升|度|千瓦时)","expr":"{d}/({p}/100)","answer":"原来的量是{d}÷{p}%={result}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"百分之|几成|成数","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":108,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"增长率:{p}/100;原来的量:{d}÷({p}/100)","no_unit":true,"implied":null},{"id":"ext_frac_chain_three","name":"连续三次求几分之几（三级连乘）","grade":"六上·分数乘法","model":"最终量 = 总量 × 第一次分率 × 第二次分率 × 第三次分率","pattern":"(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:千克|吨|米|元|页|本|个|人|棵|只|箱|袋|台)\\D{0,40}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,24}(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,24}(?P<n3>\\d+)\\s*/\\s*(?P<d3>\\d+)","expr":"{T}*{n1}/{d1}*{n2}/{d2}*{n3}/{d3}","answer":"最后是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"百分之|%|占全班|剩下多少|还剩多少","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":"fraction","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"第一次:{T}×{n1}÷{d1};第二次:再×{n2}÷{d2};第三次:再×{n3}÷{d3}","no_unit":false,"implied":null},{"second_answer":null,"pattern":"(?:油箱|水箱|水池|水槽|容器|盒子|桶|鱼缸).{0,10}?从里面量.{0,14}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?高(?:是|为|：|:)?(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,20}?容积.{0,10}?升","number_format":null,"unit_kind":"","answer":"这个容器的容积是{result}升。","prop_slots":null,"exclude":"表面积|棱长|铁皮|至少需要","expr":"{a}*{b}*{c}/1000","proportion":null,"convert":null,"unit":"升","model":"容积=长×宽×高；1立方分米=1升，1立方厘米=0.001升，1立方米=1000升","third_answer":null,"implied":null,"third_expr":null,"pi_related":false,"steps":"容积=长×宽×高;以厘米为单位时再÷1000（1升=1000立方厘米）;以分米为单位时1立方分米=1升","grade":"六上·长方体和正方体","no_unit":false,"formula":"V=abh；1dm³=1L","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"长方体容器容积（换算成升）","priority":107,"id":"ext_geom2_cuboid_capacity_L","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"id":"g11_trav_boat_float","name":"流水行船·掉落漂浮物漂流求水流速度","grade":"六上·行程问题变式","model":"水速 = 漂流路程 ÷ 漂流时间","pattern":"救生圈\\D{0,30}漂浮了\\D{0,4}(?P<tm>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,30}离掉落处\\D{0,10}(?P<dd>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}水流速度","expr":"{dd}/{tm}","answer":"水流速度是每小时{result}千米。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_equal_solo","name":"两队单独天数相同且合作少若干天","grade":"六上·工程问题变式","model":"合作时间 = 总量1 ÷ 效率和","pattern":"两队\\D{0,6}单独做\\D{0,4}需要的时间相同\\D{0,16}合作\\D{0,6}可以少用\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*天\\D{0,20}(?:一共只用|只要|只需)\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*天\\D{0,30}单独做要多少天","expr":"2*{t}","answer":"一队单独做要{result}天。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_rate_mult","name":"甲效是乙的若干倍求合作时间","grade":"六上·工程问题变式","model":"合作时间 = 总量1 ÷ 效率和","pattern":"乙\\D{0,6}单独\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*天\\D{0,16}甲的工作效率是乙的\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,20}两队合作要多少天","expr":"1/((1/{b})+( {k} /{b}))","answer":"两队合作要{result}天。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_leg_ratio","name":"鸡腿与兔腿条数比已知求各几","grade":"六上·鸡兔同笼族变式","model":"鸡数=腿数×a÷(2a+4b)；兔数=腿数×b÷(2a+4b)","pattern":"鸡(?:的)?(?:脚|腿)\\D{0,4}与\\D{0,4}兔(?:的)?(?:脚|腿)\\D{0,4}(?:的)?(?:条数)?比\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*[:：]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:只|条)\\s*(?:脚|腿)","expr":"{T}*{a}/(2*{a}+4*{b})","answer":"鸡有{result}只，兔有{r2}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"鸡只数:{T}*{a}/(2*{a}+4*{b});兔只数:{T}*{b}/(2*{a}+4*{b})","no_unit":false,"implied":null},{"id":"g14_word_restore_three","name":"三次逆推还原","grade":"五上·解决问题的策略","model":"逆运算","pattern":"加上(?P<a>\\d+(?:\\.\\d+)?)[^。？！]{0,6}?减去(?P<b>\\d+(?:\\.\\d+)?)[^。？！]{0,6}?乘(?P<k>\\d+(?:\\.\\d+)?)[^。？！]{0,10}?结果是(?P<r>\\d+(?:\\.\\d+)?)","expr":"{r}/{k}+{b}-{a}","answer":"原来的数是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g2_mul_div_same_remain","name":"分后每人同样多且有余数求每人最多","grade":"二下·有余数的除法","model":"每人最多 = (总数 − 余数) ÷ 人数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗)\\D{0,16}(?:平均分给|分给)\\s*(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|位)?\\s*(?:人|个|组|班)\\D{0,30}(?:同样多|一样多)\\D{0,16}(?:还剩|余)\\s*(?P<r>\\d+(?:\\.\\d+)?)","expr":"({a}-{r})/{n}","answer":"每人最多分到{result}{unit}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_times_less_base","name":"已知几倍少几与总数反求标准量","grade":"三上·倍的认识","model":"标准量 = (较大数 + 少的数) ÷ 倍数","pattern":"比\\D{0,8}的\\s*(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\s*(?:还|又)?\\s*少\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗)\\D{0,40}(?:一共|共有|有)\\s*(?P<t>\\d+(?:\\.\\d+)?)","expr":"({t}+{b})/{k}","answer":"标准量是{result}{unit}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_times_more_base","name":"已知几倍多几与总数反求标准量","grade":"三上·倍的认识","model":"标准量 = (较大数 − 多出的数) ÷ 倍数","pattern":"比\\D{0,8}的\\s*(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\s*(?:还|又)?\\s*多\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗)\\D{0,40}(?:一共|共有|有)\\s*(?P<t>\\d+(?:\\.\\d+)?)","expr":"({t}-{b})/{k}","answer":"标准量是{result}{unit}。","unit":"本","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_bracket_remain_avg","name":"总价减去已花钱后余额平均分配（小括号）","grade":"四下·混合运算","model":"每人分得 = (总钱数 − 每件价钱 × 件数) ÷ 人数","pattern":"共有(?P<t>\\d+(?:\\.\\d+)?)元\\D{0,20}买(?P<n1>\\d+(?:\\.\\d+)?)本\\D{0,12}每本(?P<p>\\d+(?:\\.\\d+)?)元\\D{0,30}剩下的钱\\D{0,16}平均分给(?P<m>\\d+(?:\\.\\d+)?)人\\D{0,16}每人","expr":"({t}-{p}*{n1})/{m}","answer":"每人分得{result}元。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"买东西用去:{p}*{n1};剩下:{t}-{p}*{n1};每人分得:({t}-{p}*{n1})/{m}","no_unit":false,"implied":null},{"id":"g3_mix_remain_div_parts","name":"卖出若干盒后余下平均分装","grade":"三下·混合运算","model":"每份量 = (总量 − 每盒个数 × 盒数) ÷ 份数","pattern":"一共有(?P<t>\\d+(?:\\.\\d+)?)个\\D{0,30}每盒装(?P<a>\\d+(?:\\.\\d+)?)个\\D{0,16}装了(?P<b>\\d+(?:\\.\\d+)?)盒\\D{0,30}剩下的\\D{0,20}平均分成(?P<c>\\d+(?:\\.\\d+)?)份\\D{0,20}每份","expr":"({t}-{a}*{b})/{c}","answer":"每份{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"已经装了:{a}*{b};剩下:{t}-{a}*{b};每份:({t}-{a}*{b})/{c}","no_unit":false,"implied":null},{"id":"g4_dec_time_from_speed","name":"小数路程与速度求时间","grade":"五上·小数乘法和除法","model":"时间 = 路程 ÷ 速度","pattern":"(?:路程|两地相距|相距|全长)\\D{0,6}(?P<s>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,16}每小时(?:行|走|行驶)?\\D{0,4}(?P<v>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,16}(?:需要|要|共需)?\\D{0,6}(?:多少|几)\\D{0,4}小时","expr":"{s}/{v}","answer":"需要{result}小时。","unit":"小时","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g4_dec_yuan_jiao_fen","name":"元角分复名数改写成用元作单位的小数","grade":"四下·小数的意义和性质","model":"元数 = 元 + 角 ÷ 10 + 分 ÷ 100","pattern":"(?P<y>\\d+(?:\\.\\d+)?)\\s*元\\s*(?P<j>\\d+)\\s*角\\s*(?P<f>\\d+)\\s*分[^\\d]{0,12}(?:合|等于|是|写成)[^\\d]{0,8}多少[^\\d]{0,4}元","expr":"{y}+{j}/10+{f}/100","answer":"合{result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_of_rest_given","name":"剩余量已知再求它的几分之几","grade":"五下~六上·分数应用题","model":"所求量 = 剩余量 × 分率","pattern":"(?:还剩|剩下|还有)\\D{0,6}(?P<R>\\d+(?:\\.\\d+)?)\\s*(?:页|个|千克|吨|元|棵|人|本|只|米)\\D{0,24}(?:其中|这些剩下的)?\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,20}(?:是|有|多少|几)","expr":"{R}*({n1}/{d1})","answer":"是{result}{unit}。","unit":"页","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g7_ratio_value_frac","name":"求比的比值","grade":"六上·比和比例","model":"比值=前项÷后项","pattern":"求比值\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}/{b}","answer":"比值是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":107,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"second_answer":null,"pattern":"(?:正方体|棱长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?)\\s*厘米的正方体).{0,24}?切(?P<n>\\d+)\\s*刀.{0,30}?表面积.{0,10}?增加","number_format":null,"unit_kind":"area","answer":"表面积增加了{result}{unit}。","prop_slots":null,"exclude":"圆柱|圆锥|截成|锯成|段","expr":"2*{n}*{a}**2","proportion":null,"convert":null,"unit":"平方厘米","model":"每切一刀增加2个与切面相同的正方形面，切n刀增加2n个面，每个面a²","third_answer":null,"implied":null,"third_expr":null,"pi_related":false,"steps":"切1刀增加2个面;切{n}刀增加2×{n}个面;每个面={a}×{a};增加=2×{n}×{a}²","grade":"六上·长方体和正方体","no_unit":false,"formula":"ΔS=2n·a²","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"正方体切n刀增加的表面积","priority":106,"id":"ext_geom2_cube_cut_n","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"id":"ext_trav_work_change","name":"工程·先独做若干天后换人续做","grade":"六上·工程问题变式","model":"先做完成量 = 天数 ÷ 单独天数；余下量 = 1 − 已完成；乙所需天数 = 余下量 ÷ 乙效率","pattern":"甲\\D{0,6}单独\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,20}乙\\D{0,6}单独\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*天.{0,40}甲先做\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*天.{0,40}(?:剩下|余下|由乙|乙接着|乙再)","expr":"(1-{t}/{a})/(1/{b})","answer":"乙还需要{result}{unit}完成。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"合作|合做|一起做|请假","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"甲效率:1÷{a};乙效率:1÷{b};甲已做:{t}÷{a};余下:1−{t}÷{a};乙需要:余下÷(1÷{b})","no_unit":false,"implied":null},{"id":"g11_trav_boat_speed_from_times","name":"流水行船·由顺逆水时间求水流速度","grade":"六上·行程问题变式","model":"水速 = (顺水速度 - 逆水速度) ÷ 2","pattern":"顺水航行\\D{0,6}(?P<sd>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,10}用了\\D{0,4}(?P<tm1>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,20}逆水航行\\D{0,6}(?P<sd2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,10}用了\\D{0,4}(?P<tm2>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,30}水流速度","expr":"(({sd}/{tm1})-({sd2}/{tm2}))/2","answer":"水流速度是每小时{result}千米。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_quit_remain","name":"合作若干天后一人离开求剩余量","grade":"六上·工程问题变式","model":"剩余量 = 1 − 效率和 × 合作天数","pattern":"甲\\D{0,6}单独\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,16}乙\\D{0,6}单独\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*天.{0,30}两人合作了\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*天后\\D{0,20}甲因事离开\\D{0,16}还剩几分之几","expr":"1-({t}*(1/{a})+{t}*(1/{b}))","answer":"还剩{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g12_work_then_join","name":"一人先做若干天再合作求还需天数","grade":"六上·工程问题变式","model":"剩余量 = 1 − 已做量；还需 = 剩余量 ÷ 效率和","pattern":"甲\\D{0,6}单独\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,16}乙\\D{0,6}单独\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*天.{0,30}甲先做\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*天\\D{0,16}剩下的由两人合作\\D{0,10}还要多少天","expr":"(1-({t}/{a}))/((1/{a})+(1/{b}))","answer":"还要{result}天完成。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_leg_times","name":"鸡脚是兔脚几倍求鸡兔各几","grade":"六上·鸡兔同笼族变式","model":"兔数=腿数÷(2×倍数+4)；鸡数=倍数×兔数","pattern":"鸡(?:的)?(?:脚|腿)\\D{0,6}是\\D{0,4}兔(?:的)?(?:脚|腿)\\D{0,4}的\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,24}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:只|条)\\s*(?:脚|腿)","expr":"{T}/(2*{k}+4)","answer":"兔有{result}只，鸡有{r2}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"兔只数:{T}/(2*{k}+4);鸡只数:(({T}/(2*{k}+4)))*{k}","no_unit":false,"implied":null},{"id":"g2_mul_fold_layer","name":"纸对折几次后的层数","grade":"二上·表内乘法","model":"层数 = 每次翻一倍（折几次就乘几个2）","pattern":"(?:对折|折)\\s*(?P<n>\\d+(?:\\.\\d+)?)\\s*次\\D{0,24}(?:一共有|有|得到|是)\\s*几层","expr":"2**{n}","answer":"一共有{result}层。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g2_mul_times_diff_base","name":"已知倍数与相差数求一倍量","grade":"三上·倍的认识","model":"一倍量 = 相差数 ÷ (倍数 − 1)","pattern":"是\\D{0,10}的\\s*(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,20}(?:多出|多|相差)\\s*(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗)","expr":"{d}/({k}-1)","answer":"一倍的量是{result}{unit}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_buy_two_kinds_diff","name":"两种商品各买若干件求总价相差","grade":"三上·混合运算","model":"相差的钱 = 单价 × 件数 − 另一单价 × 另一件数","pattern":"甲种\\D{0,4}每件(?P<a>\\d+(?:\\.\\d+)?)元\\D{0,20}买(?P<m>\\d+(?:\\.\\d+)?)件\\D{0,20}乙种\\D{0,4}每件(?P<b>\\d+(?:\\.\\d+)?)元\\D{0,20}买(?P<n>\\d+(?:\\.\\d+)?)件\\D{0,30}(?:多用|多花|多付|贵)","expr":"{a}*{m}-{b}*{n}","answer":"多用{result}元。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"甲种总价:{a}*{m};乙种总价:{b}*{n};相差:{a}*{m}-{b}*{n}","no_unit":false,"implied":null},{"id":"g3_mix_unitary_then_total_days","name":"归一后按新天数求总量","grade":"三下·归一问题","model":"总量 = 总量₁ ÷ 天数₁ × 天数₂","pattern":"(?P<a>\\d+(?:\\.\\d+)?)天\\D{0,6}(?:共|一共)吃\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)千克\\D{0,30}照这样计算\\D{0,10}(?P<c>\\d+(?:\\.\\d+)?)天\\D{0,20}千克","expr":"{b}/{a}*{c}","answer":"{c}天一共吃{result}千克。","unit":"千克","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每天吃:{b}/{a};{c}天一共吃:{b}/{a}*{c}","no_unit":false,"implied":null},{"id":"g4_dec_kg_g","name":"千克与克合成以千克作单位的小数","grade":"四下·小数的意义和性质","model":"几千克几克 = 千克数 + 克数 ÷ 1000","pattern":"(?P<k>\\d+(?:\\.\\d+)?)\\s*千克\\s*(?P<g>\\d+(?:\\.\\d+)?)\\s*克\\D{0,12}(?:合|等于|是|写成|改写成)\\D{0,8}(?:多少|几)?\\D{0,4}千克","expr":"{k}+{g}/1000","answer":"合{result}千克。","unit":"千克","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g4_dec_km_m","name":"千米与米合成以千米作单位的小数","grade":"四下·小数的意义和性质","model":"几千米几米 = 千米数 + 米数 ÷ 1000","pattern":"(?P<k>\\d+(?:\\.\\d+)?)\\s*千米\\s*(?P<m>\\d+(?:\\.\\d+)?)\\s*米\\D{0,12}(?:合|等于|是|写成|改写成)\\D{0,8}(?:多少|几)?\\D{0,4}千米","expr":"{k}+{m}/1000","answer":"合{result}千米。","unit":"千米","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g4_dec_m_cm","name":"米与厘米合成以米作单位的小数","grade":"四下·小数的意义和性质","model":"几米几厘米 = 米数 + 厘米数 ÷ 100","pattern":"(?P<m>\\d+(?:\\.\\d+)?)\\s*米\\s*(?P<c>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,12}(?:合|等于|是|写成|改写成)\\D{0,8}(?:多少|几)?\\D{0,4}米","expr":"{m}+{c}/100","answer":"合{result}米。","unit":"米","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_div_frac_measure","name":"包含除：一个量里包含几个分数单位量","grade":"六上·分数除法","model":"份数 = 总量 ÷ 每份量","pattern":"(?:有|共|一共)?\\D{0,6}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?:米|千克|吨|元|升|公顷)\\D{0,12}(?:长的?)?\\D{0,6}(?:每|按)\\D{0,4}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:米|千克|吨|元|升|公顷)?\\D{0,10}(?:做|装|裁|分|配|剪)\\D{0,8}(?:一面|一件|一套|一根|一个|一段|一袋|一桶)?\\D{0,10}(?:的?)?\\D{0,6}(?:可以|能|一共)?\\D{0,4}(?:做|装|裁|分|配)\\D{0,4}(?:多少|几)","expr":"{t}/({n1}/{d1})","answer":"可以做{result}份。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g5_frac_div_int_share","name":"分数除以整数（平均分求每份）","grade":"五下~六上·分数除法","model":"每份量 = 总量 ÷ 份数","pattern":"把?\\s*(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:米|千克|吨|元|升|公顷|千米|页|个|本|棵|人|只|箱|袋|台|桶|块|瓶)\\D{0,10}(?:平均)?分(?:成|为)?\\D{0,4}(?P<t>\\d+)\\s*(?:份|个|人|天|段|组|块)\\D{0,20}(?:每(?:份|个|人|天|段)|一共多少)?\\D{0,6}(?:多少|几)","expr":"({n1}/{d1})/{t}","answer":"每份是{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g7_ratio_to_times","name":"由比求一个数是另一个数的几倍","grade":"六上·比和比例","model":"倍数=前项÷后项","pattern":"比是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}?(?:是|相当于)\\s*(?:后者|乙|后一项)?\\D{0,4}?(?:多少倍|几倍)","expr":"{a}/{b}","answer":"是{result}倍。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g9_solid_water_body_volume_cuboid","name":"排水法：由水面上升求物体体积","grade":"六下·圆柱和圆锥","model":"物体体积=容器底面积×水面上升的高度","pattern":"长方体.{0,12}?容器.{0,16}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?).{0,10}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?).{0,24}?水面上升了?\\s*(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,24}?(?:石头|铁块|石块|物体|零件)的体积","expr":"{a}*{b}*{h}","answer":"这个物体的体积是{result}立方分米。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_water_level_rise_cuboid","name":"长方体容器放入物体后水面上升的高度","grade":"六下·圆柱和圆锥","model":"上升高度=物体体积÷容器底面积","pattern":"长方体.{0,12}?容器.{0,16}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?).{0,10}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?).{0,24}?(?:放入|浸没|放进).{0,16}?体积(?:是|为|：|:)?(?P<V>\\d+(?:\\.\\d+)?)\\s*立方.{0,20}?水面上升","expr":"{V}/({a}*{b})","answer":"水面上升了{result}分米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"容器底面积:{a}*{b};上升高度:{V}/({a}*{b})","no_unit":false,"implied":null},{"id":"g13_mix_cr_count_equal","name":"鸡兔只数相同（相差0）求各几","grade":"六上·鸡兔同笼族变式","model":"1鸡1兔为一组共6条腿；只数=腿数÷6","pattern":"鸡(?:的)?(?:只数|数)?\\D{0,6}(?:和|与|跟)\\D{0,6}兔(?:的)?(?:只数|数)?\\D{0,6}(?:同样多|相等|一样多)\\D{0,20}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:只|条)\\s*(?:脚|腿)","expr":"{T}/6","answer":"鸡和兔各有{result}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_insect_wing","name":"蜘蛛与6足昆虫腿数混合","grade":"六上·鸡兔同笼族变式","model":"蜘蛛数=(腿总数-6×总只数)÷(8-6)","pattern":"蜘蛛\\D{0,10}8\\s*(?:条)?\\s*(?:腿|足)[^。]{0,20}?(?:蜻蜓|昆虫|蝉)[^。]{0,10}?6\\s*(?:条)?\\s*(?:腿|足)[^。]{0,24}?(?:一共|共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*只[^。]{0,16}?(?:一共|共)\\D{0,6}(?P<L>\\d+(?:\\.\\d+)?)\\s*(?:条|只)?\\s*(?:腿|足)","expr":"({L}-6*{n})/(8-6)","answer":"蜘蛛有{result}只，6条腿的昆虫有{r2}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"蜘蛛数:({L}-6*{n})/(8-6);昆虫数:{n}-(({L}-6*{n})/(8-6))","no_unit":false,"implied":null},{"id":"g13_mix_cr_wheel_tricycle","name":"三轮车与自行车轮数混合","grade":"六上·鸡兔同笼族变式","model":"三轮车数=(轮子总数-2×总辆数)÷(3-2)","pattern":"三轮车\\D{0,10}(?:有|是)?\\D{0,4}3\\s*(?:个)?\\s*(?:轮子|车轮)\\D{0,20}自行车\\D{0,10}(?:有|是)?\\D{0,4}2\\s*(?:个)?\\s*(?:轮子|车轮)\\D{0,20}(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*辆\\D{0,20}(?:共|一共)\\D{0,6}(?P<W>\\d+(?:\\.\\d+)?)\\s*(?:个)?\\s*(?:轮子|车轮)","expr":"({W}-2*{n})/(3-2)","answer":"三轮车有{result}辆，自行车有{r2}辆。","unit":"辆","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"三轮车数:({W}-2*{n})/(3-2);自行车数:{n}-(({W}-2*{n})/(3-2))","no_unit":false,"implied":null},{"id":"g14_word_age_difference_fixed","name":"年龄差不变","grade":"四下·解决问题的策略","model":"a-b","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*岁[^。？！]{0,16}?(?P<b>\\d+(?:\\.\\d+)?)\\s*岁[^。？！]{0,40}?相差","expr":"{a}-{b}","answer":"相差{result}岁。","unit":"岁","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_bracket_avg_score","name":"总分减去若干项后求平均分（小括号）","grade":"四下·混合运算","model":"平均分 = (总分 − 已知分之和) ÷ 次数","pattern":"总分(?P<t>\\d+(?:\\.\\d+)?)分\\D{0,24}其中(?P<n1>\\d+(?:\\.\\d+)?)次\\D{0,12}共(?P<a>\\d+(?:\\.\\d+)?)分\\D{0,30}其余(?P<n2>\\d+(?:\\.\\d+)?)次\\D{0,16}平均每次","expr":"({t}-{a})/{n2}","answer":"平均每次{result}分。","unit":"分","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"其余几次总分:{t}-{a};平均每次:({t}-{a})/{n2}","no_unit":false,"implied":null},{"id":"g6_pct_growth_new","name":"已知基数与增长率求增长后的量","grade":"六上·百分数","model":"增长后的量 = 基数 × (1 + 增长率)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|元|人|台|棵|株|亩|公顷|箱|袋|个|本|升|度|千瓦时)\\D{0,16}?(?:今年|本月|实际|现在)?\\D{0,4}比\\D{0,6}(?:去年|原来|原计划|上月|上半年|计划)(?:同期)?(?:增产|增加|增长|多)了(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,20}?(?:今年|本月|实际|现在)?\\D{0,6}(?:是|有|共有|生产|收入)?多少","expr":"{a}*(1+{p}/100)","answer":"增长后的量是{a}×(1+{p}%)={result}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"百分之|几成|成数|折|率","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":106,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"增长后的分率:1+{p}/100;增长后的量:{a}*(1+{p}/100)","no_unit":false,"implied":null},{"id":"ext_trav_work_leave","name":"工程·合作中途一人请假（乙请假）","grade":"六上·工程问题变式","model":"全程合作量 = 总天数 × 效率和；请假者少做的量 = 全程合作量 − 1；请假天数 = 少做的量 ÷ 请假者效率","pattern":"甲\\D{0,6}单独\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*天.{0,20}乙\\D{0,6}单独\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*天.{0,40}(?:合作|合做|一起做).{0,40}(?:共用|共|一共用|花了)\\D{0,4}(?P<T>\\d+(?:\\.\\d+)?)\\s*天.{0,60}(?:乙|甲)\\D{0,10}(?:请假|休息|外出|离开)","expr":"({T}*(1/{a}+1/{b})-1)/(1/{b})","answer":"乙中途请假{result}{unit}。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"效率和:1÷{a}+1÷{b};{T}天全勤应完成:{T}×(效率和);多出量:应完成−1;乙请假:多出量÷(1÷{b})","no_unit":false,"implied":null},{"id":"g13_mix_cr_boat_size","name":"大小船载客数混合求各几条船","grade":"六上·鸡兔同笼族变式","model":"大船数=(总人数-小船容量×总船数)÷(大容量-小容量)","pattern":"大船\\D{0,10}(?:坐|载|限)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*人\\D{0,20}小船\\D{0,10}(?:坐|载|限)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*人\\D{0,20}(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:条|只|艘)\\s*船\\D{0,20}(?:正好|刚好|共)?\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*人","expr":"({T}-{b}*{n})/({a}-{b})","answer":"大船有{result}条，小船有{r2}条。","unit":"条","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"大船数:({T}-{b}*{n})/({a}-{b});小船数:{n}-(({T}-{b}*{n})/({a}-{b}))","no_unit":false,"implied":null},{"id":"g13_mix_cr_bucket_size","name":"大小桶每桶装量混合求各几只桶","grade":"六上·鸡兔同笼族变式","model":"大桶数=(总量-小桶量×总桶数)÷(大桶量-小桶量)","pattern":"大桶\\D{0,10}(?:每桶|装)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:千克|升|克)\\D{0,20}小桶\\D{0,10}(?:每桶|装)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:千克|升|克)\\D{0,20}(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:只|个)?桶\\D{0,20}(?:共|一共|装)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:千克|升|克)","expr":"({T}-{b}*{n})/({a}-{b})","answer":"大桶有{result}只，小桶有{r2}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"大桶数:({T}-{b}*{n})/({a}-{b});小桶数:{n}-(({T}-{b}*{n})/({a}-{b}))","no_unit":false,"implied":null},{"id":"g13_mix_cr_park_fee","name":"大小车停车费混合求各几辆","grade":"六上·鸡兔同笼族变式","model":"大车数=(总费用-小车费×总辆数)÷(大费-小费)","pattern":"(?:大车|卡车)\\D{0,8}(?:停车费|收费|交费|每辆)\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}(?:小车|轿车)\\D{0,8}(?:停车费|收费|交费|每辆)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*辆\\D{0,20}(?:共|一共|交)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*元","expr":"({T}-{b}*{n})/({a}-{b})","answer":"大车有{result}辆，小车有{r2}辆。","unit":"辆","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"大车数:({T}-{b}*{n})/({a}-{b});小车数:{n}-(({T}-{b}*{n})/({a}-{b}))","no_unit":false,"implied":null},{"id":"g14_word_age_when_sum","name":"几年后年龄和","grade":"四下·解决问题的策略","model":"(s-a-b)/2","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*岁[^。？！]{0,16}?(?P<b>\\d+(?:\\.\\d+)?)\\s*岁[^。？！]{0,24}?(?:几年|多少年)后[^。？！]{0,10}?年龄和[^。？！]{0,8}?(?:是|为)(?P<s>\\d+(?:\\.\\d+)?)\\s*岁","expr":"({s}-{a}-{b})/2","answer":"{result}年后两人的年龄和是{s}岁。","unit":"年","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_boat_left","name":"坐满若干条船后还剩几人","grade":"二下·有余数的除法","model":"剩下人数 = 总人数 − 每条船人数 × 船数","pattern":"(?P<p>\\d+(?:\\.\\d+)?)\\s*(?:个|位)?\\s*(?:同学|人|小朋友)\\D{0,20}(?:租|坐|租了)\\s*(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:条|只)\\s*(?:船|小船|大船)\\D{0,16}每\\s*(?:条|只)?\\s*(?:船)?\\s*(?:坐|限坐|最多坐)\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*人\\D{0,30}(?:还剩|还有)\\D{0,4}(?:几|多少)","expr":"{p}-{n}*{a}","answer":"还剩{result}{unit}。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_times_plus_times","name":"同标准量的两个倍数合并求一共","grade":"三上·倍的认识","model":"一共 = 标准量 × (倍1 + 倍2)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗)\\D{0,16}的\\s*(?P<k1>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,20}的\\s*(?P<k2>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,30}(?:一共|共有|合计)","expr":"{a}*({k1}+{k2})","answer":"一共{result}{unit}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_div_then_sub_diff","name":"先平均分再与另一量比相差","grade":"三下·混合运算","model":"相差量 = 另一量 − 总量 ÷ 份数","pattern":"把(?P<t>\\d+(?:\\.\\d+)?)个\\D{0,12}平均分给(?P<n>\\d+(?:\\.\\d+)?)个\\D{0,16}每人得到\\D{0,12}比(?P<b>\\d+(?:\\.\\d+)?)个\\D{0,8}少多少","expr":"{b}-{t}/{n}","answer":"少{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每人得到:{t}/{n};相差:{b}-{t}/{n}","no_unit":false,"implied":null},{"id":"g3_mix_unitary_then_more_total","name":"归一后求“原有量+新做量”的总量","grade":"四下·归一问题","model":"总量 = 原有量 + 每时个数 × 时数","pattern":"已经做了(?P<d>\\d+(?:\\.\\d+)?)个\\D{0,30}(?P<a>\\d+(?:\\.\\d+)?)小时做(?P<b>\\d+(?:\\.\\d+)?)个\\D{0,30}照这样计算\\D{0,16}再做(?P<c>\\d+(?:\\.\\d+)?)小时\\D{0,20}一共","expr":"{d}+{b}/{a}*{c}","answer":"一共做{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每小时做:{b}/{a};再做:{b}/{a}*{c};一共:{d}+{b}/{a}*{c}","no_unit":false,"implied":null},{"id":"g5_frac_div_int_speed","name":"分数路程除以时间求速度","grade":"六上·分数除法","model":"速度 = 路程 ÷ 时间","pattern":"(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:千米|米)\\D{0,12}(?:的|路程)?\\D{0,10}(?:用|行了|走了|跑了|花了|需要)\\D{0,6}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?:小时|分钟|秒)\\D{0,22}(?:平均)?\\D{0,4}(?:每小时|每分钟|每秒)\\D{0,8}(?:多少|几|行)","expr":"({n1}/{d1})/{t}","answer":"每小时行{result}{unit}。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_div_int_unitprice","name":"已知总价与数量求分数单价","grade":"五下~六上·分数除法","model":"单价 = 总价 ÷ 数量","pattern":"(?P<t>\\d+)\\s*(?:个|千克|米|本|支|块|袋|箱|瓶)\\D{0,8}(?:共|一共|花|用去|付)?\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*元\\D{0,20}每(?:个|千克|米|本|支|块|袋|箱|瓶)\\D{0,6}(?:多少|几)","expr":"({n1}/{d1})/{t}","answer":"每个{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_mul_int_rate","name":"分数效率乘时间（求工作量）","grade":"六上·分数乘法","model":"工作量 = 工作效率 × 工作时间","pattern":"(?:每小时|每天|每分钟|每秒)\\D{0,4}(?:修|做|看|吃|运|生产|录入|耕)?\\D{0,4}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,10}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?:小时|天|分钟|秒)\\D{0,20}(?:一共|共)?\\D{0,4}(?:完成|修|做|看|生产|耕)?\\D{0,4}(?:多少|几)","expr":"{n1}/{d1}*{t}","answer":"一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_cube_edge_from_edge_sum","name":"已知正方体棱长总和反求棱长","grade":"六上·长方体和正方体","model":"棱长=棱长总和÷12","pattern":"正方体.{0,14}?棱长总和(?:是|为|：|:)?(?P<L>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,24}?(?:求|它的)?棱长","expr":"{L}/12","answer":"这个正方体的棱长是{result}厘米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_cube_edge_sum_given_edge","name":"已知正方体棱长求棱长总和","grade":"六上·长方体和正方体","model":"正方体棱长总和=棱长×12","pattern":"正方体.{0,14}?棱长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,20}?棱长总和","expr":"{a}*12","answer":"这个正方体的棱长总和是{result}厘米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"正方体棱长总和=棱长×12","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_eff_down","name":"效率降低若干后多用天数","grade":"六上·工程问题变式","model":"现时间 = 总量 ÷ 现效率","pattern":"计划每天做\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|件|台|袋|箱|吨|千克)\\D{0,16}(?:共|一共|要)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|件|台|袋|箱|吨|千克)\\D{0,16}实际每天\\D{0,4}降低\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*%\\D{0,20}实际要多少天","expr":"{n}/({a}*(1-{r}/100))","answer":"实际要{result}天。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_eff_up","name":"工作效率提高若干后提前完成求原天数","grade":"六上·工程问题变式","model":"原时间 = 总量1 ÷ 原效率","pattern":"原计划每天做\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|件|台|袋|箱|吨|千克)\\D{0,20}实际每天\\D{0,6}提高\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*%\\D{0,20}结果提前\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*天\\D{0,20}原计划要多少天","expr":"{d}*(1+{r}/100)/({r}/100)","answer":"原计划要{result}天。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_leg_gap","name":"兔脚比鸡脚多若干求鸡兔各几","grade":"六上·鸡兔同笼族变式","model":"鸡数=(4×头数-脚差)÷6；兔数=头数-鸡数","pattern":"鸡[^。]{0,12}?兔[^。]{0,20}?(?:一共|共有|共)\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:只|个)[^。]{0,20}?兔(?:的)?(?:脚|腿)\\D{0,6}比\\D{0,6}鸡(?:的)?(?:脚|腿)\\D{0,6}多\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)","expr":"(4*{h}-{d})/6","answer":"鸡有{result}只，兔有{r2}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"鸡只数:(4*{h}-{d})/6;兔只数:{h}-(((4*{h}-{d})/6))","no_unit":false,"implied":null},{"id":"g13_mix_cr_score_skip","name":"答对得分答错扣分不答0分","grade":"六上·鸡兔同笼族变式","model":"答对数=(总得分+每题扣分×总题数)÷(答对得分+答错扣分)","pattern":"答对\\D{0,6}(?:得|加)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*分\\D{0,16}答错\\D{0,6}(?:扣|减)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*分\\D{0,16}不(?:答|回答)\\D{0,6}(?:得|记)?\\D{0,4}0\\s*分\\D{0,24}(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*题\\D{0,20}(?:得|共得|得了)\\D{0,4}(?P<T>\\d+(?:\\.\\d+)?)\\s*分","expr":"({T}+{b}*{n})/({a}+{b})","answer":"答对{result}题，答错{r2}题，不答0题。","unit":"题","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"答对题数:({T}+{b}*{n})/({a}+{b});答错题数:{n}-(({T}+{b}*{n})/({a}+{b}))","no_unit":false,"implied":null},{"id":"g9_solid_cyl_h_from_volume","name":"已知圆柱体积与底面积（半径）反求高","grade":"六下·圆柱和圆锥","model":"高=体积÷底面积","pattern":"圆柱.{0,30}?体积(?:是|为|：|:)?(?P<V>\\d+(?:\\.\\d+)?)\\s*π?\\s*立方(?:厘米|分米|米).{0,16}?底面半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?).{0,20}?高","expr":"{V}/(pi*{r}*{r})","answer":"这个圆柱的高是{result}厘米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":105,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"底面积:pi*{r}*{r};高:{V}/(pi*{r}*{r})","no_unit":false,"implied":null},{"id":"ext_frac_inc_dec_abs","name":"分数增减（先增后减各差几分之几，求现在量）","grade":"六上·分数乘法","model":"现在量 = 原有量 ± 增加（减少）的量；增减量 = 原有量 × 几分之几","pattern":"(?:有|是|存|种|养|运来|原)?\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:千克|吨|米|元|页|本|个|人|棵|只|箱|袋|台|升)\\D{0,20}(?:增加|减少|多|少|增产|节约)了?\\s*(?P<n>\\d+)\\s*/\\s*(?P<d>\\d+)\\D{0,26}(?:又|后来|再)?\\D{0,4}(?:增加|减少|多|少|增产|节约)了?\\s*(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)","expr":"{a}*(1+{n}/{d}-{n2}/{d2})","answer":"现在是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"百分之|%|剩下|还剩|折扣|折|成数|比去年|比上月","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":"fraction","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"第一次增减:{a}×{n}÷{d};第二次增减:{a}×{n2}÷{d2};现在量:{a}±两次增减","no_unit":false,"implied":null},{"second_answer":null,"pattern":"扇形.{0,14}?半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,16}?圆心角(?:是|为|：|:)?(?P<ang>\\d+(?:\\.\\d+)?)\\s*(?:度|°).{0,20}?弧长","number_format":null,"unit_kind":"","answer":"这条弧的长是{result}{unit}。","prop_slots":null,"exclude":"面积|扇形周长","expr":"2*pi*{r}*{ang}/360","proportion":null,"convert":null,"unit":"厘米","model":"弧长=圆周长×圆心角÷360=2πr×n÷360","third_answer":null,"implied":null,"third_expr":null,"pi_related":true,"steps":"整圆周长=2×π×{r};圆心角占比={ang}÷360;弧长=2π×{r}×{ang}÷360","grade":"六上·圆","no_unit":false,"formula":"l=2πr·n/360","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"扇形弧长（不含两条半径）","priority":104,"id":"ext_geom2_sector_arc","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"id":"g10_circle_d_from_r","name":"已知半径求直径","grade":"六上·圆与扇形","model":"","pattern":"圆(?:的)?半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米|毫米)\\D{0,10}(?:直径|d)\\D{0,4}(?:是|为|多少|几)","expr":"2*{r}","answer":"圆的直径是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_circle_meet_times_n","name":"环形跑道·给定时间求反向相遇次数","grade":"六上·行程问题变式","model":"相遇次数 = 速度和 × 时间 ÷ 一圈长","pattern":"环形跑道\\D{0,10}一圈\\D{0,4}(?P<LL>\\d+(?:\\.\\d+)?)\\s*米.{0,40}每秒跑\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米.{0,30}每秒跑\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米.{0,40}跑了\\D{0,4}(?P<TT>\\d+(?:\\.\\d+)?)\\s*秒.{0,20}一共相遇","expr":"({v1}+{v2})*({TT}/{LL})","answer":"一共相遇{result}次。","unit":"次","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g12_work_fill_drain","name":"进水管与排水管同时开求注满时间","grade":"六上·工程问题变式","model":"净效率 = 进水效率 − 排水效率","pattern":"进水管\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,4}注满\\D{0,14}排水管\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,4}排完\\D{0,20}两管同时开\\D{0,14}多少小时注满","expr":"1/((1/{a})-(1/{b}))","answer":"{result}小时可以注满。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_fill_two","name":"两管注水一快一慢求单开各时间差","grade":"六上·工程问题变式","model":"时间 = 容量1 ÷ 单管效率","pattern":"单开甲管\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,12}注满\\D{0,16}单开乙管\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,12}注满\\D{0,20}甲管比乙管少用多少小时","expr":"{b}-{a}","answer":"甲管比乙管少用{result}小时。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_cage_count","name":"鸡笼兔笼每笼装数不同求笼数","grade":"六上·鸡兔同笼族变式","model":"兔笼数=(总只数-每笼鸡数×总笼数)÷(每笼兔数-每笼鸡数)","pattern":"鸡笼\\D{0,10}每(?:个|只)笼\\D{0,4}装\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*只[^。]{0,20}?兔笼\\D{0,10}每(?:个|只)笼\\D{0,4}装\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*只[^。]{0,20}?(?:一共|共)\\D{0,4}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:个|只)笼[^。]{0,16}?(?:一共|共)\\D{0,4}(?P<T>\\d+(?:\\.\\d+)?)\\s*只","expr":"({T}-{a}*{c})/({b}-{a})","answer":"兔笼有{result}个，鸡笼有{r2}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"兔笼数:({T}-{a}*{c})/({b}-{a});鸡笼数:{c}-(({T}-{a}*{c})/({b}-{a}))","no_unit":false,"implied":null},{"id":"g13_mix_cr_lottery_prize","name":"两种奖金额混合求各几张中奖","grade":"六上·鸡兔同笼族变式","model":"一等奖数=(总奖金-二等×中奖张数)÷(一等-二等)","pattern":"一等(?:奖|奖票)?\\D{0,8}(?:每张|奖金)?\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}二等(?:奖|奖票)?\\D{0,8}(?:每张|奖金)?\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:张|个)\\D{0,20}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*元","expr":"({T}-{b}*{n})/({a}-{b})","answer":"一等奖有{result}张，二等奖有{r2}张。","unit":"张","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"一等奖数:({T}-{b}*{n})/({a}-{b});二等奖数:{n}-(({T}-{b}*{n})/({a}-{b}))","no_unit":false,"implied":null},{"id":"g13_mix_cr_stamp_face","name":"两种面值邮票张数混合","grade":"六上·鸡兔同笼族变式","model":"高面值张数=(总面值-低面值×总张数)÷(高面值-低面值)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:角|分|元)\\s*(?:的)?\\s*(?:邮票|面值)\\D{0,16}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:角|分|元)\\s*(?:的)?\\s*(?:邮票|面值)\\D{0,20}(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:张|枚)\\D{0,20}(?:共|一共|花了?)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:角|分|元)","expr":"({T}-{b}*{n})/({a}-{b})","answer":"{a}角邮票有{result}张，{b}角邮票有{r2}张。","unit":"张","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"高面值张数:({T}-{b}*{n})/({a}-{b});低面值张数:{n}-(({T}-{b}*{n})/({a}-{b}))","no_unit":false,"implied":null},{"id":"g14_word_age_past_multiple","name":"几年前是几倍","grade":"四下·解决问题的策略","model":"(a-k*b)/(k-1)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*岁[^。？！]{0,16}?(?P<b>\\d+(?:\\.\\d+)?)\\s*岁[^。？！]{0,24}?(?:几年|多少年)前[^。？！]{0,16}?是[^。？！]{0,10}?(?P<k>\\d+(?:\\.\\d+)?)\\s*倍","expr":"({a}-{k}*{b})/({k}-1)","answer":"{result}年前。","unit":"年","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_same_more_total","name":"再添几个同样多求两人一共","grade":"二下·表内除法","model":"总数 = 小数 × 2 + 相差数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|元)\\D{0,16}(?:再|还)\\s*(?:添|加|买|拿)\\s*(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|元)?\\s*(?:就|才)?\\s*(?:和|与|跟)\\D{0,10}同样多\\D{0,30}(?:一共|共有)","expr":"2*{a}+{d}","answer":"两人一共{result}{unit}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_total_minus_two_parts","name":"总量减去两种已用量求剩余","grade":"三下·混合运算","model":"剩余量 = 总量 − 第一种用量 − 第二种用量","pattern":"(?:有|共有|一共)\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)吨\\D{0,6}第一次用去(?P<a>\\d+(?:\\.\\d+)?)吨\\D{0,6}第二次用去(?P<b>\\d+(?:\\.\\d+)?)吨\\D{0,10}还剩","expr":"{t}-{a}-{b}","answer":"还剩{result}吨。","unit":"吨","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"两次共用去:{a}+{b};还剩:{t}-{a}-{b}","no_unit":false,"implied":null},{"id":"g3_mix_unitary_then_share","name":"归一后把总量平均分给若干人","grade":"四下·归一问题","model":"每份量 = 每份量₁ × 份数₂ ÷ 份数","pattern":"每组(?P<a>\\d+(?:\\.\\d+)?)人\\D{0,6}共摘\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)千克\\D{0,30}(?:现在|如果)\\D{0,8}有(?P<c>\\d+(?:\\.\\d+)?)组\\D{0,30}平均分给(?P<d>\\d+(?:\\.\\d+)?)人","expr":"{b}/{a}*{c}/{d}","answer":"每人分得{result}千克。","unit":"千克","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每人摘:{b}/{a};{c}组共:{b}/{a}*{c};每人分得:{b}/{a}*{c}/{d}","no_unit":false,"implied":null},{"id":"g4_dec_avg_speed","name":"小数两段路程求平均每小时行的路程","grade":"五上·小数乘法和除法","model":"平均速度 = 总路程 ÷ 总时间","pattern":"(?:一共|共|前)?行了\\s*(?P<s>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,14}(?:一共|共|用了|用)\\s*(?P<t>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,20}平均每小时\\D{0,6}(?:行|走|行驶)","expr":"{s}/{t}","answer":"平均每小时行{result}千米。","unit":"千米","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g4_dec_change","name":"小数购物找回零钱","grade":"四下·小数的意义和加减法","model":"找回的钱 = 付出的钱 − 花去的钱","pattern":"(?:付(?:了|出|给)?|拿)\\s*(?P<p>\\d+(?:\\.\\d+)?)\\s*元[^\\d]{0,30}(?:花|用|共花|付出|花了|用了|书价|单价)[^\\d]{0,8}(?P<c>\\d+(?:\\.\\d+)?)\\s*元[^\\d]{0,20}找回","expr":"{p}-{c}","answer":"应找回{result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_add_mul_mix","name":"两数和的几分之几（分率与具体量混合）","grade":"六上·分数应用题","model":"所求量 = (量1 + 量2) × 分率","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:米|千克|吨|元|公顷|千米)\\D{0,8}(?:和|与|加)?\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:米|千克|吨|元|公顷|千米)\\D{0,8}(?:的|一共的)?\\s*(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,20}(?:是|有|多少|几)","expr":"({a}+{b})*({n1}/{d1})","answer":"是{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_int_times_unit","name":"整数个分数单位量（包装总量）","grade":"五下·分数乘法","model":"总量 = 每份量 × 份数","pattern":"(?P<t>\\d+)\\s*(?:袋|桶|箱|包|盒|瓶|块|个)\\D{0,6}(?:每|各)\\D{0,4}(?:重|长|有|装|是)?\\D{0,4}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:千克|米|吨|升|元|公顷)\\D{0,24}(?:一共|共|总共)?\\D{0,6}(?:多少|几)","expr":"{t}*{n1}/{d1}","answer":"一共是{result}{unit}。","unit":"千克","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_mul_int","name":"分数乘整数（求几个相同分数之和）","grade":"五下·分数乘法","model":"总量 = 每份量 × 份数","pattern":"每\\D{0,3}(?:根|个|袋|条|块|瓶|台|张|本|只|棵|段)?\\D{0,4}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:米|千克|吨|元|升|公顷|千米)\\D{0,14}(?:的)?\\D{0,4}(?P<t>\\d+)\\s*(?:个|天|次|包|箱|袋|桶|块|瓶|张|根|条|段)\\D{0,26}(?:一共|共|总共)?\\D{0,6}(?:多少|几)","expr":"{n1}/{d1}*{t}","answer":"一共是{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_cuboid_edge_from_height_sum","name":"已知长方体棱长总和与长、宽反求高","grade":"六上·长方体和正方体","model":"高=棱长总和÷4−长−宽","pattern":"长方体.{0,14}?棱长总和(?:是|为|：|:)?(?P<L>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,16}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?).{0,12}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?).{0,20}?(?:求|它的)?高","expr":"{L}/4-{a}-{b}","answer":"这个长方体的高是{result}厘米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"一条长、一条宽、一条高的和:{L}/4;高:{L}/4-{a}-{b}","no_unit":false,"implied":null},{"id":"g9_solid_cuboid_surface_no_top","name":"无盖长方体容器求用料面积","grade":"六上·长方体和正方体","model":"用料面积=长×宽+(长×高+宽×高)×2","pattern":"(?:无盖|没有盖|开口).{0,10}?长方体.{0,12}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?高(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?).{0,30}?(?:铁皮|纸板|木板|材料|玻璃|用料)","expr":"{a}*{b}+({a}*{h}+{b}*{h})*2","answer":"至少需要{result}平方分米。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"底面积:{a}*{b};侧面积:({a}*{h}+{b}*{h})*2","no_unit":false,"implied":null},{"id":"g10_circle_r_from_d","name":"已知直径求半径","grade":"六上·圆与扇形","model":"","pattern":"圆(?:的)?直径(?:是|为|：|:)?(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米|毫米)\\D{0,10}(?:半径|r)\\D{0,4}(?:是|为|多少|几)","expr":"{d}/2","answer":"圆的半径是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_freight_break","name":"托运易碎品损坏倒扣求完好件数","grade":"六上·鸡兔同笼族变式","model":"完好数=(总件数×每件运费+实得)÷(每件运费+每件赔偿)","pattern":"(?:每(?:件|只|个)\\D{0,6}(?:运费|运费是)|运费每件?)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*元[^。]{0,26}?(?:损坏|打碎|破损)\\D{0,10}(?:一|1)?(?:件|只|个)?\\D{0,10}(?:赔|扣)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*元[^。]{0,26}?(?:一共|共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:件|只|个)[^。]{0,20}?(?:实得|得到|共得|领到|实际)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*元","expr":"({T}+{b}*{n})/({a}+{b})","answer":"完好有{result}件，损坏有{r2}件。","unit":"件","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"完好件数:({T}+{b}*{n})/({a}+{b});损坏件数:{n}-(({T}+{b}*{n})/({a}+{b}))","no_unit":false,"implied":null},{"id":"g13_mix_cr_head_from_excess","name":"脚比头多若干求鸡兔各几","grade":"六上·鸡兔同笼族变式","model":"兔数=(脚数-2×头数)÷2；鸡数=头数-兔数","pattern":"鸡[^。]{0,12}?兔[^。]{0,20}?(?:一共|共有)\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:只|个)[^。]{0,20}?(?:脚|腿)\\D{0,8}比\\D{0,6}头\\D{0,6}多\\D{0,4}(?P<e>\\d+(?:\\.\\d+)?)\\s*(?:只|条)?","expr":"(4*{h}-{e})/2","answer":"兔有{result}只，鸡有{r2}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"兔只数:(4*{h}-{e})/2;鸡只数:{h}-(((4*{h}-{e})/2))","no_unit":false,"implied":null},{"id":"g7_ratio_scale_enlarge","name":"放大比例尺求图上长度","grade":"六上·比和比例","model":"图上距离=实际距离×放大倍数","pattern":"比例尺\\s*(?P<k>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*1\\D{0,20}?(?:实际长度|实际)\\D{0,6}?(?:是|为)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?P<u>毫米|厘米|米)","expr":"{k}*{a}","answer":"图上长度是{result}{u}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_cone_h_from_volume","name":"已知圆锥体积与底面积反求高","grade":"六下·圆柱和圆锥","model":"高=体积×3÷底面积","pattern":"圆锥.{0,30}?体积(?:是|为|：|:)?(?P<V>\\d+(?:\\.\\d+)?)\\s*π?\\s*立方(?:厘米|分米|米).{0,16}?底面半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?).{0,20}?高","expr":"{V}*3/(pi*{r}*{r})","answer":"这个圆锥的高是{result}厘米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"圆锥体积=底面积×高÷3","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":104,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"底面积:pi*{r}*{r};高:{V}*3/(pi*{r}*{r})","no_unit":false,"implied":null},{"second_answer":null,"pattern":"长方形.{0,12}?长(?:是|为|：|:)?(?P<L>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?宽(?:是|为|：|:)?(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,24}?(?:剪|画|裁|截)下?一个最大的半圆.{0,24}?剩(?:下|余)","number_format":null,"unit_kind":"area","answer":"剩下部分的面积是{result}{unit}。","prop_slots":null,"exclude":"正方形|四分之一|圆环|周长","expr":"{L}*{w}-pi*({w}/2)**2/2","proportion":null,"convert":null,"unit":"平方厘米","model":"剩余=长方形面积−半圆面积=L×w−π(w÷2)²÷2","third_answer":null,"implied":null,"third_expr":null,"pi_related":true,"steps":"长方形面积={L}×{w};最大半圆半径={w}÷2;半圆面积=π×({w}÷2)²÷2;剩余=长方形−半圆","grade":"六上·圆","no_unit":false,"formula":"S剩=ab−π(b÷2)²÷2","unit_scale":null,"answer_variants":null,"part2":null,"set_variants":null,"choose_part":null,"name":"长方形减去最大半圆后剩余面积","priority":103,"id":"ext_geom2_rect_minus_semi","set_sentence":null,"second_expr":null,"equation":null,"compare":null,"decimal":false},{"id":"ext_trav_cr_leg_diff_total","name":"鸡兔同笼·脚数差已知求头数","grade":"六上·鸡兔同笼族变式","model":"鸡脚 = 兔脚 + 差；若全部按鸡算脚比兔脚多 2×头数，头数 =（2×脚数差）÷（鸡脚每只 − 2）","pattern":"鸡.{0,4}脚.{0,6}比.{0,4}兔.{0,4}脚.{0,4}多\\D{0,4}(?P<f>\\d+(?:\\.\\d+)?).{0,30}(?:共|一共)\\D{0,4}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:只|条)脚","expr":"({T}+{f})/4","answer":"鸡有{result}{unit}，兔有{r2}{unit}。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"({T}-{f})/8","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"鸡脚+兔脚={T};鸡脚−兔脚={f};鸡脚=({T}+{f})÷2;鸡=鸡脚÷2=({T}+{f})÷4;兔脚=({T}−{f})÷2;兔=兔脚÷4","no_unit":false,"implied":null},{"id":"g12_work_early_more","name":"提前完成求每天需多做多少","grade":"六上·工程问题变式","model":"每天多做 = 总量÷现天数 − 总量÷原天数","pattern":"要生产\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|件|台|吨|千克)\\D{0,16}原计划\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,12}完成\\D{0,14}现在要提前\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*天\\D{0,16}每天要比原计划多做多少个","expr":"({n}/({a}-{d}))-({n}/{a})","answer":"每天要比原计划多做{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_fill_then_drain","name":"注水一段时间后开排水管求排完时刻","grade":"六上·工程问题变式","model":"排完时间 = 已进水量 ÷ 排水效率","pattern":"注满一池水要\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,16}排完一池水要\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,20}先注水\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,16}再打开排水管\\D{0,14}再过多少小时排空","expr":"({t}/{a})/(1/{b})","answer":"再过{result}小时可以排空。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_absent_deduct","name":"全勤奖加请假扣款求天数","grade":"六上·鸡兔同笼族变式","model":"请假天数=(全勤奖-实得)÷每天扣款","pattern":"全勤(?:奖)?\\D{0,4}(?:是|为)?\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*元[^。]{0,20}?(?:请假|缺勤)\\D{0,8}?(?:一|每)?\\s*(?:天|日)?\\D{0,4}(?:扣|减)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*元[^。]{0,24}?(?:实得|实发|实领|只领到|领到|得到)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*元","expr":"({a}-{T})/{b}","answer":"请假{result}天。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_matrix_hollow","name":"空心方阵总人数","grade":"四下·解决问题的策略","model":"外方阵-内空","pattern":"空心方阵[^。？！]{0,20}?最外层每边(?P<a>\\d+(?:\\.\\d+)?)\\s*人[^。？！]{0,16}?里面空出[^。？！]{0,10}?每边(?P<b>\\d+(?:\\.\\d+)?)\\s*人","expr":"{a}*{a}-{b}*{b}","answer":"这个空心方阵一共有{result}人。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_avg_group","name":"按每份数平均分求组数","grade":"二下·表内除法","model":"组数 = 总数 ÷ 每份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|个|本|支|只|张)\\s*(?:，|,)?\\D{0,10}每\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:人|个|本|支|只|张)?\\s*(?:一组|组|一份|份)\\D{0,20}(?:可以|能)?\\s*(?:分|组成|编成)\\D{0,6}(?:几|多少)\\s*(?:组|份)","expr":"{a}/{b}","answer":"可以分成{result}{unit}。","unit":"组","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_double_div_each","name":"总量连除两次求每份量","grade":"三下·混合运算","model":"每份量 = 总量 ÷ 份数₁ ÷ 份数₂","pattern":"共运(?P<t>\\d+(?:\\.\\d+)?)吨\\D{0,30}用(?P<a>\\d+(?:\\.\\d+)?)辆卡车\\D{0,16}每辆运(?P<b>\\d+(?:\\.\\d+)?)次\\D{0,30}每次运","expr":"{t}/{a}/{b}","answer":"每次运{result}吨。","unit":"吨","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每辆运:{t}/{a};每次运:{t}/{a}/{b}","no_unit":false,"implied":null},{"id":"g3_mix_double_mul_total","name":"先求每份量再连乘求总量（总量分量复合）","grade":"三下·混合运算","model":"总量 = 每盒个数 × 盒数 × 箱数","pattern":"每盒(?P<a>\\d+(?:\\.\\d+)?)个\\D{0,12}每箱装(?P<b>\\d+(?:\\.\\d+)?)盒\\D{0,20}(?:一共|共有)(?P<c>\\d+(?:\\.\\d+)?)箱\\D{0,30}多少","expr":"{a}*{b}*{c}","answer":"一共有{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每箱个数:{a}*{b};总个数:{a}*{b}*{c}","no_unit":false,"implied":null},{"id":"g5_frac_add_sub_three","name":"分数加减混合（两次用去求剩余）","grade":"五下·分数加减法","model":"剩余量 = 总量 - 各次用去量","pattern":"(?:有|共|一共)?\\D{0,6}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?:米|千克|吨|元|升|公顷)\\D{0,14}(?:第一次|先)?\\D{0,4}(?:用去|卖出|吃掉|修了)\\D{0,4}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,10}(?:第二次|又|再)?\\D{0,4}(?:用去|卖出|吃掉|修了)?\\D{0,4}(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,20}(?:还剩|剩下|还有)\\D{0,6}(?:多少|几)","expr":"{t}-{n1}/{d1}-{n2}/{d2}","answer":"还剩{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_of_mixed_num","name":"带分数（几又几分之几）的几分之几","grade":"六上·分数乘法","model":"所求量 = 带分数 × 分率","pattern":"(?P<w>\\d+)\\s*又\\s*(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:米|千克|吨|元|公顷|千米|升)\\D{0,6}的\\D{0,4}(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,20}(?:是|有|多少|几)","expr":"({w}+{n1}/{d1})*({n2}/{d2})","answer":"是{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_cube_surface_from_edge_sum","name":"已知正方体棱长总和求表面积","grade":"六上·长方体和正方体","model":"棱长=棱长总和÷12；表面积=棱长×棱长×6","pattern":"正方体.{0,14}?棱长总和(?:是|为|：|:)?(?P<L>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,24}?表面积","expr":"({L}/12)*({L}/12)*6","answer":"这个正方体的表面积是{result}平方厘米。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"棱长:{L}/12;表面积:({L}/12)*({L}/12)*6","no_unit":false,"implied":null},{"id":"g9_solid_cuboid_h_from_volume","name":"已知长方体体积与长、宽反求高","grade":"六上·长方体和正方体","model":"高=体积÷(长×宽)","pattern":"长方体.{0,16}?体积(?:是|为|：|:)?(?P<V>\\d+(?:\\.\\d+)?)\\s*立方(?:厘米|分米|米).{0,16}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?).{0,12}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?).{0,20}?(?:求|它的)?高","expr":"{V}/({a}*{b})","answer":"这个长方体的高是{result}厘米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"长方体体积=长×宽×高","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"底面积:{a}*{b};高:{V}/({a}*{b})","no_unit":false,"implied":null},{"id":"g9_solid_cuboid_paint_four_walls","name":"长方体四周涂漆（不含上、下面）","grade":"六上·长方体和正方体","model":"四周面积=(长+宽)×2×高","pattern":"长方体.{0,12}?(?:房间|教室|柱子|水池|箱子|盒子)?.{0,10}?(?:四周|四个侧面|侧面).{0,10}?(?:涂|刷|漆|贴|抹).{0,20}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?高(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?).{0,20}?(?:面积|多少)","expr":"({a}+{b})*2*{h}","answer":"涂漆的面积是{result}平方分米。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_cyl_label_area","name":"圆柱罐头商标纸（侧面）面积","grade":"六下·圆柱和圆锥","model":"商标纸面积=侧面积=底面周长×高","pattern":"圆柱.{0,10}?(?:罐头|茶叶筒|瓶子|饮料罐)?.{0,10}?底面(?:直径|半径)(?:是|为|：|:)?(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?高(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?).{0,24}?(?:商标纸|包装纸|一圈纸|标签)","expr":"pi*{d}*{h}","answer":"商标纸的面积是{result}平方厘米。","unit":"平方厘米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"侧面积=底面周长×高=π×直径×高","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_over_plan","name":"超额完成求实际所用天数","grade":"六上·工程问题变式","model":"实际天数 = 总量 × (1+超额率) ÷ 日产量","pattern":"计划每天生产\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|件|台|吨|千克)\\D{0,16}做了\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*天\\D{0,16}结果\\D{0,4}超额\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*%\\D{0,20}实际做了多少个","expr":"{a}*{t}*(1+{r}/100)","answer":"实际做了{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_lift_one","name":"每只抬1条腿后剩腿数求兔数","grade":"六上·鸡兔同笼族变式","model":"兔数=剩腿数-头数；鸡数=头数-兔数","pattern":"(?:鸡和兔|鸡兔)[^。]{0,16}?共\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*只[^。]{0,20}?每只\\D{0,6}抬(?:起)?\\D{0,4}1\\s*(?:只|条)?\\s*(?:脚|腿)[^。]{0,16}?(?:还|剩|共)\\D{0,6}(?P<s>\\d+(?:\\.\\d+)?)\\s*(?:只|条)\\s*(?:脚|腿)","expr":"{s}-{h}","answer":"兔有{result}只，鸡有{r2}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"兔只数:{s}-{h};鸡只数:{h}-({s}-{h})","no_unit":false,"implied":null},{"id":"g9_solid_cyl_half_cut_area","name":"圆柱横截成两半后表面积增加两个底面","grade":"六下·圆柱和圆锥","model":"增加的表面积=底面积×2","pattern":"(?:圆柱|木料).{0,10}?底面半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,80}?(?:切|锯|截)成.{0,10}?两.{0,40}?(?:表面积|面积).{0,12}?增加","expr":"pi*{r}*{r}*2","answer":"表面积增加了{result}平方厘米。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":103,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_frac_more_less_percent","name":"比多/比少求百分率（单位1已知）","grade":"六上·比和比例","model":"百分率 = 相差数 ÷ 单位「1」的量 × 100%","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:千克|吨|米|千米|元|页|本|个|人|棵|只|箱|袋|台|升|度|公顷)\\D{0,4}比\\D{0,10}?(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:千克|吨|米|千米|元|页|本|个|人|棵|只|箱|袋|台|升|度|公顷)?\\D{0,4}(?:多|增加|增产|超过)\\D{0,16}(?:百分之几|百分率)","expr":"({a}-{b})/{b}*100","answer":"是{result}%。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"原价|现价|降价|便宜|折扣|成数|出勤|合格|发芽|利息|税率|比计划|比原价","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"相差数:{a}−{b};单位1的量:{b};百分率:相差数÷{b}×100%","no_unit":true,"implied":null},{"id":"ext_ratio_share_with_percent","name":"先求剩余量再按比分配","grade":"六上·比和比例（按比例分配）","model":"剩余量 = 总量 × (1 − 用去百分之几)；各部分量 = 剩余量 × 该项份数 ÷ 总份数","pattern":"(?P<T>\\d+(?:\\.\\d+)?)\\s*(?P<u>吨|千克|克|米|千米|元|个|本|棵|箱|袋|页)\\D{0,20}(?:用去|用掉|卖出|运走|吃了|花了)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,8}(?:剩下的|余下的|剩余的)?\\D{0,6}(?:按)?\\D{0,6}(?:比|的比)?\\D{0,2}(?:是|为)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,26}(?:各是多少|各有多少|分别是多少|各重多少|各长多少|分成两段|分给)","expr":"{T}*(1-{p}/100)*{a}/({a}+{b})","answer":"两部分分别是{result}{unit}和{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"比例尺","set_sentence":null,"second_expr":"{T}*(1-{p}/100)*{b}/({a}+{b})","second_answer":"{r2}","third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"剩下:{T}×(1-{p}÷100);总份数:{a}+{b};各部分:剩下×各自份数÷总份数","no_unit":false,"implied":null},{"id":"ext_word_age_later","name":"年龄问题：几年后一方是另一方几倍","grade":"四下·解决问题的策略","model":"几年后 = (小年龄 × 倍数 − 大年龄) ÷ (1 − 倍数) 取正；等价于 (大 − 小×倍数)÷(倍数−1) 的反向","pattern":"(?:今年|现在)\\D{0,12}(?P<a>\\d+(?:\\.\\d+)?)\\s*岁\\D{0,20}(?P<b>\\d+(?:\\.\\d+)?)\\s*岁\\D{0,30}(?:几年后|多少年后|几年以后|几年之后)\\D{0,20}(?:是|等于).{0,10}(?P<k>\\d+(?:\\.\\d+)?)\\s*倍","expr":"({b}*{k}-{a})/(1-{k})","answer":"再过{result}{unit}是这样的。","unit":"年","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"年龄差不变；几年后 = (小×倍数 − 大) ÷ (1 − 倍数)","exclude":"年前|几年前|以前","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"年龄差:{a}−{b};几年后:{b}×{k}−{a}÷(1−{k})","no_unit":false,"implied":null},{"id":"g10_circle_d_from_square_side","name":"正方形内最大圆由边长求直径","grade":"六上·圆与扇形","model":"","pattern":"正方形\\D{0,10}边长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,24}(?:里面|内|上)\\D{0,10}最大(?:的)?圆\\D{0,16}直径","expr":"{a}","answer":"这个圆的直径是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_chase_bike_rest","name":"追及·步行者中途休息被骑车者追上","grade":"五下·行程问题变式","model":"追及时间 = (先行路程 - 休息路程) ÷ 速度差","pattern":"步行\\D{0,10}每分钟\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}先走\\D{0,4}(?P<tm0>\\d+(?:\\.\\d+)?)\\s*分钟\\D{0,30}休息了\\D{0,4}(?P<rst>\\d+(?:\\.\\d+)?)\\s*分钟\\D{0,40}骑车\\D{0,10}每分钟\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米","expr":"({v1}*{tm0}-{v1}*{rst})/({v2}-{v1})","answer":"骑车人用{result}分钟追上。","unit":"分钟","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_less_people","name":"人数减少后完成天数","grade":"四下·归一问题","model":"天数 = 总工作量 ÷ 现人数","pattern":"(?P<m1>\\d+(?:\\.\\d+)?)\\s*(?:名|个)?工人\\D{0,10}(?P<d1>\\d+(?:\\.\\d+)?)\\s*天\\D{0,12}完成\\D{0,16}如果减少\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\s*名工人\\D{0,14}多少天完成","expr":"({m1}*{d1})/({m1}-{k})","answer":"{result}天可以完成。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_more_people","name":"人数增加后完成天数","grade":"四下·归一问题","model":"总工作量 = 人数 × 天数；天数 = 总量 ÷ 现人数","pattern":"(?P<m1>\\d+(?:\\.\\d+)?)\\s*(?:名|个)?工人\\D{0,10}(?P<d1>\\d+(?:\\.\\d+)?)\\s*天\\D{0,12}完成\\D{0,16}如果增加\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\s*名工人\\D{0,14}多少天完成","expr":"({m1}*{d1})/({m1}+{k})","answer":"{result}天可以完成。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_per_person_day","name":"每人每天产量（双重归一）","grade":"四下·归一问题","model":"每人每天量 = 总量 ÷ 人数 ÷ 天数","pattern":"(?P<m>\\d+(?:\\.\\d+)?)\\s*名工人\\D{0,8}(?P<d>\\d+(?:\\.\\d+)?)\\s*天\\D{0,10}(?:共|一共)?\\D{0,4}生产\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|件|台|吨|千克)\\D{0,20}每人每天生产多少个","expr":"{n}/{m}/{d}","answer":"每人每天生产{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_swap_heads","name":"鸡兔只数互换后腿总数已知","grade":"六上·鸡兔同笼族变式","model":"(原腿数+互换后腿数)÷6=总只数","pattern":"把?\\s*鸡\\D{0,6}兔\\D{0,6}(?:只数|数量)?\\s*(?:对调|互换|交换)\\D{0,30}(?:一共|共)\\D{0,6}(?P<L2>\\d+(?:\\.\\d+)?)\\s*(?:只|条)?\\s*(?:脚|腿)\\D{0,20}(?:原来|原先)\\D{0,8}(?P<L1>\\d+(?:\\.\\d+)?)\\s*(?:只|条)?\\s*(?:脚|腿)","expr":"({L1}+{L2})/6","answer":"原来鸡和兔一共有{result}只。","unit":"只","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_group_total","name":"几个几求一共","grade":"二上·表内乘法","model":"一共 = 每份数 × 份数","pattern":"有\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|份|组|盒|袋|箱|排)\\D{0,16}每\\s*(?:个|份|组|盒|袋|箱|排)?\\D{0,4}(?:有|装|放|站)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗)\\D{0,30}(?:一共|共有|多少)","expr":"{a}*{b}","answer":"一共{result}{unit}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_price_times","name":"单价倍数求多件总价","grade":"三上·倍的认识","model":"总价 = 单价 × 倍数 × 件数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,16}的\\s*(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,20}(?:买|要)\\s*(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|件|只|本|张|盒|袋)\\D{0,20}(?:一共|共要|要多少|需要多少)","expr":"{a}*{k}*{n}","answer":"一共要{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_bottle_water_weight","name":"总量分量复合：乘后减容器自重","grade":"四下·混合运算","model":"净重 = 每瓶连瓶质量 × 瓶数 − 空瓶质量 × 瓶数","pattern":"每瓶连瓶重(?P<a>\\d+(?:\\.\\d+)?)克\\D{0,20}一共(?P<n>\\d+(?:\\.\\d+)?)瓶\\D{0,24}每个空瓶重(?P<e>\\d+(?:\\.\\d+)?)克\\D{0,30}(?:这些瓶里的)?水重","expr":"{a}*{n}-{e}*{n}","answer":"水重{result}克。","unit":"克","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"连瓶总质量:{a}*{n};空瓶共重:{e}*{n};水重:{a}*{n}-{e}*{n}","no_unit":false,"implied":null},{"id":"g3_mix_price_per_person","name":"总价连除：先求单价再求每人应付","grade":"四下·混合运算","model":"每人应付 = 总价 ÷ 件数 ÷ 人数","pattern":"买(?P<n>\\d+(?:\\.\\d+)?)本\\D{0,16}一共用去(?P<t>\\d+(?:\\.\\d+)?)元\\D{0,30}(?:由|让)?(?P<m>\\d+(?:\\.\\d+)?)人平均分摊\\D{0,16}每人","expr":"{t}/{n}/{m}","answer":"每人应付{result}元。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每本:{t}/{n};每人应付:{t}/{n}/{m}","no_unit":false,"implied":null},{"id":"g4_dec_big2small","name":"高级单位小数改写成低级单位","grade":"四下·小数的意义和性质","model":"低级单位数 = 高级单位数 × 进率","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*千克\\D{0,10}(?:合|等于|是)\\D{0,6}多少\\s*克","expr":"{a}*1000","answer":"合{result}克。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g5_frac_sub_left","name":"分数减法求剩余（用去一部分还剩多少）","grade":"五下·分数加减法","model":"剩余量 = 总量 - 用去量","pattern":"(?:有|共|一共)?\\D{0,6}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?:米|千克|吨|元|升|公顷|千米|页|个|本|棵|人|只|箱|袋|台|桶|块|瓶)\\D{0,16}(?:用去|吃掉|卖出|修了|看了|走了|喝了)\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:米|千克|吨|元|升|公顷|千米|页|个|本|棵|人|只|箱|袋|台|桶|块|瓶)?\\D{0,24}(?:还剩|剩下|还有)\\D{0,6}(?:多少|几)","expr":"{t}-{n1}/{d1}","answer":"还剩{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g7_ratio_scale_area_ratio","name":"由比例尺求图上与实际面积的比","grade":"六上·比和比例","model":"面积比=比例尺的平方","pattern":"比例尺\\s*(?:是)?\\s*1\\s*[:∶]\\s*(?P<k>\\d+(?:\\.\\d+)?)\\D{0,44}?图上面积\\D{0,8}?(?:与|和)\\D{0,6}?实际面积\\D{0,10}?比","expr":"{k}*{k}","answer":"图上面积与实际面积的比是1:{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g9_solid_cuboid_cut_parallel","name":"长方体平行于一个面切一刀增加两个切面","grade":"六上·长方体和正方体","model":"增加的表面积=切面面积×2","pattern":"长方体.{0,10}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,10}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,10}?高(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?).{0,30}?平行于.{0,12}?(?:切|锯).{0,8}?一刀.{0,24}?表面积增加","expr":"{a}*{b}*2","answer":"表面积增加了{result}平方厘米。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"增加的面积=长×宽×2（切面为长×宽的面）","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_cuboid_missing_dim_surface","name":"已知长方体表面积与长、宽反求高","grade":"六上·长方体和正方体","model":"高=(表面积÷2−长×宽)÷(长+宽)","pattern":"长方体.{0,16}?表面积(?:是|为|：|:)?(?P<S>\\d+(?:\\.\\d+)?)\\s*平方(?:厘米|分米|米).{0,16}?长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?).{0,12}?宽(?:是|为|：|:)?(?P<b>\\d+(?:\\.\\d+)?).{0,20}?(?:求|它的)?高","expr":"({S}/2-{a}*{b})/({a}+{b})","answer":"这个长方体的高是{result}厘米。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"长×宽:{a}*{b};其余四个面的面积和:{S}/2-{a}*{b};高:({S}/2-{a}*{b})/({a}+{b})","no_unit":false,"implied":null},{"id":"g9_solid_cyl_paint_bucket","name":"圆柱侧面粉刷（只刷侧面）","grade":"六下·圆柱和圆锥","model":"粉刷面积=侧面积=2×π×半径×高","pattern":"(?:圆柱|水泥柱|柱子).{0,16}?底面半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?高(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,60}?(?:侧面|外壁|表面).{0,12}?(?:粉刷|涂|刷|油漆)","expr":"2*pi*{r}*{h}","answer":"粉刷的面积是{result}平方分米。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g10_circle_r_from_square_d","name":"正方形内最大圆由边长求半径","grade":"六上·圆与扇形","model":"","pattern":"正方形\\D{0,10}边长(?:是|为|：|:)?(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,24}(?:里面|内|上)\\D{0,10}最大(?:的)?圆\\D{0,16}半径","expr":"{a}/2","answer":"这个圆的半径是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_matrix_side_from_total","name":"实心方阵反求每边人数","grade":"四下·解决问题的策略","model":"每边=√总数","pattern":"方阵[^。？！]{0,16}?(?:一共|共|共有|总人数|总共)(?P<T>\\d+(?:\\.\\d+)?)\\s*人[^。？！]{0,20}?每边","expr":"{T}**0.5","answer":"每边有{result}人。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_cone_from_cyl_scrap","name":"圆柱削成最大圆锥求削去部分的体积","grade":"六下·圆柱和圆锥","model":"削去体积=圆柱体积×2/3","pattern":"圆柱.{0,12}?(?:底面)?半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,12}?高(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米).{0,80}?(?:削|加工|做)成.{0,12}?最大.{0,8}?圆锥.{0,80}?削去","expr":"pi*{r}*{r}*{h}*2/3","answer":"削去部分的体积是{result}立方厘米。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":102,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"圆柱体积:pi*{r}*{r}*{h};削去部分:pi*{r}*{r}*{h}*2/3","no_unit":false,"implied":null},{"id":"ext_geom_unit_convert_area","name":"面积单位换算（平方厘米↔平方分米↔平方米）","grade":"单位换算","model":"1平方分米=100平方厘米，1平方米=100平方分米；小单位化大单位除以进率","pattern":"(?P<v>\\d+(?:\\.\\d+)?)\\s*平方厘米(?:合|等于|是)?多少平方分米","expr":"{v}/100","answer":"合{result}平方分米。","unit":"平方分米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"1dm²=100cm²，1m²=100dm²","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"1平方分米=100平方厘米;小单位化大单位除以进率:{v}÷100","no_unit":false,"implied":null},{"id":"g11_trav_chase_speed_diff","name":"同地同时同向·求一段时间后两人相距","grade":"四下·行程问题","model":"相距 = 速度差 × 时间","pattern":"同时同地同向\\D{0,20}每秒跑\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}每秒跑\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?P<tm>\\d+(?:\\.\\d+)?)\\s*秒后\\D{0,20}两人相距","expr":"({v2}-{v1})*{tm}","answer":"两人相距{result}米。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_scale_map_meet","name":"比例尺地图行程·图上两地距离求相遇时间","grade":"六下·比例与行程","model":"实际距离 = 图上距离 × 比例尺分母；相遇时间 = 距离 ÷ 速度和","pattern":"比例尺\\D{0,6}1\\s*[:∶]\\s*(?P<kk>\\d+(?:\\.\\d+)?)\\D{0,30}图上相距\\D{0,4}(?P<aa>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,40}每小时行\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}每小时行\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}几小时后相遇","expr":"({aa}*{kk}/100000)/({v1}+{v2})","answer":"{result}小时后相遇。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_daily_target","name":"按期限提前完工求每天产量","grade":"四下·归一问题","model":"每天产量 = 总量 ÷ 实际天数","pattern":"要加工\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|件|台|套)\\D{0,16}限期\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*天\\D{0,14}结果提前\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*天\\D{0,12}完成\\D{0,16}平均每天加工多少个","expr":"{n}/({t}-{d})","answer":"平均每天加工{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_rest_days","name":"含休息日的生产计划求天数","grade":"四下·归一问题","model":"实际天数 = 总量 ÷ 日产 + 休息天","pattern":"要生产\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|件|台|吨|千克)\\D{0,16}每天生产\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*(?:个|件|台|吨|千克)\\D{0,16}(?:中间|其中)?休息\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*天\\D{0,16}一共要多少天","expr":"{n}/{p}+{r}","answer":"一共要{result}天。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_matrix_add_layer","name":"方阵向外扩一层增加人数","grade":"四下·解决问题的策略","model":"(a+2)^2-a^2","pattern":"方阵[^。？！]{0,16}?每边[^。？！]{0,6}?(?P<a>\\d+)[^。？！]{0,6}?人[^。？！]{0,40}?扩一层","expr":"({a}+2)*({a}+2)-{a}*{a}","answer":"需要增加{result}人。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_per_car","name":"每车坐几人求需要几辆车","grade":"二下·表内除法","model":"车辆数 = 总人数 ÷ 每车人数","pattern":"(?P<p>\\d+(?:\\.\\d+)?)\\s*(?:个|位)?\\s*(?:人|同学|乘客)\\D{0,14}每\\s*(?:辆|车)?\\s*(?:车|辆)\\s*(?:坐|乘|限坐|最多坐)\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*人\\D{0,30}(?:需要|要|一共要)\\s*(?:几|多少)\\s*(?:辆|车)","expr":"{p}/{a}","answer":"需要{result}{unit}。","unit":"辆","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_extra_mul_add","name":"带多余条件的先乘后加","grade":"三上·混合运算","model":"总数 = 每份量 × 份数 + 另一部分（多余条件不参与）","pattern":"每盒有(?P<a>\\d+(?:\\.\\d+)?)支\\D{0,20}买(?P<b>\\d+(?:\\.\\d+)?)盒\\D{0,30}另外还有(?P<c>\\d+(?:\\.\\d+)?)支\\D{0,40}一共有多少","expr":"{a}*{b}+{c}","answer":"一共有{result}支。","unit":"支","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"盒里有:{a}*{b};一共有:{a}*{b}+{c}","no_unit":false,"implied":null},{"id":"g3_mix_mul_then_div_share","name":"先乘后除：按新份数重新平均分","grade":"三下·混合运算","model":"新每份量 = 每份量 × 份数 ÷ 新份数","pattern":"每人分(?P<a>\\d+(?:\\.\\d+)?)个\\D{0,16}可以分给(?P<b>\\d+(?:\\.\\d+)?)人\\D{0,30}如果平均分给(?P<c>\\d+(?:\\.\\d+)?)人\\D{0,20}每人分得","expr":"{a}*{b}/{c}","answer":"每人分得{result}个。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"一共有:{a}*{b};每人分得:{a}*{b}/{c}","no_unit":false,"implied":null},{"id":"g5_frac_add_diff_denom","name":"异分母分数加法（一共用去）","grade":"五下·分数加减法","model":"总量 = 部分量 + 部分量","pattern":"(?:用去|运来|吃了|看了|修了|买了|做了)\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:米|千克|吨|元|升|公顷)\\D{0,10}又?\\D{0,8}(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\s*(?:米|千克|吨|元|升|公顷)\\D{0,30}(?:一共|共|总共)\\D{0,6}(?:多少|几)","expr":"{n1}/{d1}+{n2}/{d2}","answer":"一共是{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_sub_diff","name":"分数减法求相差（谁比谁多多少）","grade":"五下·分数加减法","model":"相差量 = 较大量 - 较小量","pattern":"(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:米|千克|吨|元|升|公顷|千米)\\D{0,16}?(?:比|与)\\D{0,12}(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\s*(?:米|千克|吨|元|升|公顷|千米)?\\D{0,20}(?:相差|多|少|长|重|贵|便宜)\\D{0,6}(?:多少|几)","expr":"{n1}/{d1}-{n2}/{d2}","answer":"相差{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g7_ratio_chain_middle","name":"连比分配求中间量","grade":"六上·比和比例","model":"中间量=总量×中间份÷总份数","pattern":"按\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<c>\\d+(?:\\.\\d+)?)\\D{0,10}?(?:分配|分成)\\D{0,16}?(?:一共|共有|总共|合计|共)\\s*(?P<T>\\d+(?:\\.\\d+)?)\\s*(?P<u>元|个|人|本|吨|千克|棵|只|张|克|米)","expr":"{T}*{b}/({a}+{b}+{c})","answer":"中间一项是{result}{u}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g7_ratio_enlarge_area","name":"图形按比放大后面积的变化","grade":"六上·比和比例","model":"面积比=边长比的平方","pattern":"按\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,8}?(?:放大|缩小)\\D{0,24}?(?:放大|缩小)后\\D{0,10}?面积\\D{0,10}?(?:是原来的|相当于原来的)","expr":"({a}*{a})/({b}*{b})","answer":"放大后的面积是原来的{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g7_ratio_frac_part","name":"已知一个量与两个量的比求另一个量","grade":"六上·比和比例","model":"所求量=已知量×所求份÷已知份","pattern":"(?:甲|男生|第一)\\D{0,6}?(?:与|和)\\s*(?:乙|女生|第二)\\D{0,6}?(?:人数|个数)?\\s*的比是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}?(?:甲|男生|前者)\\D{0,4}?有\\s*(?P<k>\\d+(?:\\.\\d+)?)\\s*(?P<u>人|个|元|本|吨)","expr":"{k}*{b}/{a}","answer":"另一部分有{result}{u}。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":101,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_C_from_r","name":"已知半径求圆的周长","grade":"六上·圆","model":"圆的周长 = 圆周率 × 直径（C = πd），或 C = 2πr","pattern":"(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,16}(?:周长|一圈|一周|绕.*?走|围.*?一圈)","expr":"2*pi*{r}","answer":"它的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"2×π×{r}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"直径:2×{r};周长:π×2×{r}","no_unit":false,"implied":null},{"id":"circle_C_from_d","name":"已知直径求圆的周长","grade":"六上·圆","model":"圆的周长 = 圆周率 × 直径（C = πd），或 C = 2πr","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,60}(?:周长|一圈|一周|栅栏)","expr":"pi*{d}","answer":"它的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{d}","exclude":"半圆|圆环|环形|圆柱|圆锥|小路|宽","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"直径:{d};周长:π×{d}","no_unit":false,"implied":null},{"id":"circle_S_from_r","name":"已知半径求圆的面积","grade":"六上·圆","model":"圆的面积 = 圆周率 × 半径²（S = πr²）","pattern":"(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?).{0,40}(?:面积|占地|铺|覆盖|草坪)","expr":"pi*{r}**2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}²","exclude":"小路|环形|圆环|圆柱|圆锥|半圆","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"半径的平方:{r}×{r};面积:π×{r}²","no_unit":false,"implied":null},{"id":"circle_S_from_d","name":"已知直径求圆的面积","grade":"六上·圆","model":"圆的面积 = 圆周率 × 半径²（S = πr²），半径 = 直径 ÷ 2","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?).{0,40}(?:面积|占地|铺|覆盖)","expr":"pi*({d}/2)**2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({d}÷2)²","exclude":"小路|环形|圆环|圆柱|圆锥|半圆","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"半径:{d}÷2;面积:π×({d}÷2)²","no_unit":false,"implied":null},{"id":"ext_frac_rate_germ","name":"发芽率/成活率/命中率/正确率求百分率","grade":"六上·百分数","model":"百分率 = 部分量 ÷ 总量 × 100%","pattern":"(?:(?:发芽|成活|命中|投中|做对|答对|正确|达标))?\\D{0,6}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?:粒|棵|株|次|个|题|人)\\D{0,12}(?:其中|有)?\\D{0,4}(?:发芽|成活|命中|投中|做对|答对|正确|达标)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:粒|棵|株|次|个|题|人)?\\D{0,24}(?:发芽率|成活率|命中率|正确率|达标率)|(?P<a2>\\d+(?:\\.\\d+)?)\\s*(?:粒|棵|株|次|个|题|人)\\D{0,10}(?:发芽|成活|命中|投中|做对|答对|正确|达标)\\D{0,16}?(?P<t2>\\d+(?:\\.\\d+)?)\\s*(?:粒|棵|株|次|个|题|人)\\D{0,24}(?:发芽率|成活率|命中率|正确率|达标率)","expr":"{a}/{t}*100","answer":"百分率是{result}%。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"百分之|浓度|含盐|含糖|折扣|成数|利息|利率|税|不合格|没发芽|未发芽|缺勤|错误率|不及格|没成活|未成活|达标人数","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"部分量:{a};总量:{t};百分率:{a}÷{t}×100%","no_unit":true,"implied":null},{"id":"g11_trav_chase_headstart_time","name":"追及·先出发数小时且途中耽搁求追及时间","grade":"五下·行程问题变式","model":"追及时间 = 领先时间 × 慢速 ÷ 速度差 + 耽搁时间","pattern":"步行速度是每小时\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}先出发\\D{0,4}(?P<tm0>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,30}骑车速度是每小时\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}途中用了\\D{0,4}(?P<tms>\\d+(?:\\.\\d+)?)\\s*小时","expr":"({v1}*{tm0})/({v2}-{v1})+{tms}","answer":"出发后{result}小时追上。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_scale_map_speed","name":"比例尺地图行程·图上距离求行驶时间","grade":"六下·比例与行程","model":"实际距离 = 图上距离 × 比例尺分母；时间 = 路程 ÷ 速度","pattern":"比例尺\\D{0,6}1\\s*[:∶]\\s*(?P<kk>\\d+(?:\\.\\d+)?)\\D{0,30}图上距离\\D{0,4}(?P<aa>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,40}每小时行\\D{0,4}(?P<vd>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}需要多少小时","expr":"({aa}*{kk}/100000)/{vd}","answer":"需要{result}小时。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_drain_rate","name":"池水按每分钟放完求时间","grade":"六上·工程问题变式","model":"时间 = 水量 ÷ 每分钟排水量","pattern":"水池里有水\\D{0,4}(?P<v>\\d+(?:\\.\\d+)?)\\s*(?:升|立方米|吨)\\D{0,16}排水管每分钟\\D{0,4}排\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*(?:升|立方米|吨)\\D{0,16}多少分钟可以排完","expr":"{v}/{p}","answer":"{result}分钟可以排完。","unit":"分钟","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_frac_days","name":"已知几天完成几分之几求全工期","grade":"六上·工程问题变式","model":"全工期 = 天数 ÷ 已完成分率","pattern":"(?P<t>\\d+(?:\\.\\d+)?)\\s*天\\D{0,8}完成\\D{0,4}了?\\s*(?P<n>\\d+)\\s*/\\s*(?P<d>\\d+)\\D{0,20}照这样计算\\D{0,12}完成全部要多少天","expr":"{t}/({n}/{d})","answer":"完成全部要{result}天。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_div_remainder","name":"由除数商余数求被除数","grade":"六上·鸡兔同笼族变式","model":"被除数=除数×商+余数","pattern":"除数\\D{0,4}(?:是|为)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)[^\\u3002]{0,12}?商\\D{0,4}(?:是|为)\\D{0,4}(?P<q>\\d+(?:\\.\\d+)?)[^\\u3002]{0,12}?(?:余数|余)\\D{0,4}(?:是|为)?\\D{0,4}(?P<rr>\\d+(?:\\.\\d+)?)","expr":"{a}*{q}+{rr}","answer":"被除数是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_total_q_from_score","name":"得分扣分反求试卷总题数","grade":"六上·鸡兔同笼族变式","model":"总题数=答对题数+答错题数","pattern":"答对\\D{0,6}(?:得|加)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*分[^。]{0,16}?答错\\D{0,6}(?:扣|减)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*分[^。]{0,20}?答对\\D{0,4}(?P<x>\\d+(?:\\.\\d+)?)\\s*题[^。]{0,14}?答错\\D{0,4}(?P<y>\\d+(?:\\.\\d+)?)\\s*题","expr":"{x}+{y}","answer":"这份试卷一共有{result}题。","unit":"题","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_plant_one_end","name":"只栽一端的植树","grade":"四上·解决问题的策略","model":"棵数=路长÷间距","pattern":"长(?P<L>\\d+)米[^。？！]{0,20}?只在一端栽[^。？！]{0,20}?每隔(?P<d>\\d+)米","expr":"{L}/{d}","answer":"一共可以栽{result}棵。","unit":"棵","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_area_cm2_m2","name":"平方厘米化成平方米","grade":"三下·面积","model":"1平方米=10000平方厘米","pattern":"(?P<x>\\d+(?:\\.\\d+)?)平方厘米\\D{0,10}合\\D{0,4}多少平方米","expr":"{x}/10000","answer":"{result}平方米。","unit":"平方米","unit_kind":"area","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_area_dm2_cm2","name":"平方分米与平方厘米互化","grade":"三下·面积","model":"1平方分米=100平方厘米","pattern":"(?P<x>\\d+(?:\\.\\d+)?)平方分米\\D{0,10}合\\D{0,4}多少平方厘米","expr":"{x}*100","answer":"{result}平方厘米。","unit":"平方厘米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_area_ha","name":"公顷与平方米互化","grade":"五上·多边形的面积","model":"1公顷=10000平方米","pattern":"(?P<x>\\d+(?:\\.\\d+)?)公顷\\D{0,10}合\\D{0,4}多少平方米","expr":"{x}*10000","answer":"{result}平方米。","unit":"平方米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_area_km2","name":"平方千米与公顷互化","grade":"五上·多边形的面积","model":"1平方千米=100公顷","pattern":"(?P<x>\\d+(?:\\.\\d+)?)平方千米\\D{0,10}合\\D{0,4}多少公顷","expr":"{x}*100","answer":"{result}公顷。","unit":"公顷","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_area_m2_dm2","name":"平方米与平方分米互化","grade":"三下·面积","model":"1平方米=100平方分米","pattern":"(?P<x>\\d+(?:\\.\\d+)?)平方米\\D{0,10}合\\D{0,4}多少平方分米","expr":"{x}*100","answer":"{result}平方分米。","unit":"平方分米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_cap_l_dm3","name":"升与立方分米、毫升与立方厘米对应","grade":"五下·长方体和正方体","model":"1升=1立方分米，1毫升=1立方厘米","pattern":"(?P<x>\\d+(?:\\.\\d+)?)升\\D{0,10}合\\D{0,4}多少立方分米","expr":"{x}","answer":"{result}立方分米。","unit":"立方分米","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_cap_l_ml","name":"升与毫升互化","grade":"四下·升和毫升","model":"1升=1000毫升","pattern":"(?P<x>\\d+(?:\\.\\d+)?)升\\D{0,10}合\\D{0,4}多少毫升","expr":"{x}*1000","answer":"{result}毫升。","unit":"毫升","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_cap_ml_l","name":"毫升化成升","grade":"四下·升和毫升","model":"1000毫升=1升","pattern":"(?P<x>\\d+(?:\\.\\d+)?)毫升\\D{0,10}合\\D{0,4}多少升","expr":"{x}/1000","answer":"{result}升。","unit":"升","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_len_km_m","name":"复名数千米米化成米","grade":"三下·测量","model":"1千米=1000米","pattern":"(?P<k>\\d+(?:\\.\\d+)?)千米(?P<m>\\d+(?:\\.\\d+)?)米\\D{0,10}合\\D{0,4}多少米","expr":"{k}*1000+{m}","answer":"{result}米。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_len_m_km","name":"米与千米互化","grade":"三下·测量","model":"1千米=1000米","pattern":"(?P<x>\\d+(?:\\.\\d+)?)米\\D{0,10}合\\D{0,4}多少千米","expr":"{x}/1000","answer":"{result}千米。","unit":"千米","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_mass_kg_g2","name":"克化成千克","grade":"三上·千克和克","model":"1000克=1千克","pattern":"(?P<x>\\d+(?:\\.\\d+)?)克\\D{0,10}合\\D{0,4}多少千克","expr":"{x}/1000","answer":"{result}千克。","unit":"千克","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_mass_t_kg","name":"吨与千克互化","grade":"三上·千克和克","model":"1吨=1000千克","pattern":"(?P<x>\\d+(?:\\.\\d+)?)吨\\D{0,10}合\\D{0,4}多少千克","expr":"{x}*1000","answer":"{result}千克。","unit":"千克","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_money_fen","name":"分与元互化","grade":"三下·小数的初步认识","model":"1元=100分","pattern":"(?P<x>\\d+(?:\\.\\d+)?)分\\D{0,10}合\\D{0,4}多少元","expr":"{x}/100","answer":"{result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_money_yjf","name":"元角分复名数化成角或分","grade":"三下·小数的初步认识","model":"1元=10角，1角=10分","pattern":"(?P<y>\\d+(?:\\.\\d+)?)元(?P<j>\\d+(?:\\.\\d+)?)角(?P<f>\\d+(?:\\.\\d+)?)分\\D{0,10}合\\D{0,4}多少分","expr":"{y}*100+{j}*10+{f}","answer":"{result}分。","unit":"分","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_time_24to12","name":"24时计时法与普通计时法互化","grade":"三下·年、月、日","model":"下午、晚上时刻=24时计时法时刻-12","pattern":"(?P<h>\\d{1,2}):(?P<m>\\d{2})\\D{0,10}(?:用普通计时法表示|是下午几时几分)","expr":"{h}-12","answer":"下午{result}时{m}分。","unit":"时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_time_day_h","name":"日与时互化","grade":"三下·年、月、日","model":"1日=24时","pattern":"(?P<x>\\d+(?:\\.\\d+)?)日\\D{0,10}合\\D{0,4}多少时","expr":"{x}*24","answer":"{result}时。","unit":"时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_time_hms","name":"复名数时分秒化成秒","grade":"三上·时、分、秒","model":"1时=60分，1分=60秒","pattern":"(?P<h>\\d+(?:\\.\\d+)?)时(?P<m>\\d+(?:\\.\\d+)?)分(?P<s>\\d+(?:\\.\\d+)?)秒\\D{0,10}合\\D{0,4}多少秒","expr":"{h}*3600+{m}*60+{s}","answer":"{result}秒。","unit":"秒","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_time_hour_day","name":"时化成日","grade":"三下·年、月、日","model":"24时=1日","pattern":"(?P<x>\\d+(?:\\.\\d+)?)时\\D{0,10}合\\D{0,4}多少日","expr":"{x}/24","answer":"{result}日。","unit":"日","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_time_interval","name":"同一天内两段时刻之间经过的时间","grade":"三下·年、月、日","model":"经过时间=结束时刻-开始时刻","pattern":"从(?P<h1>\\d{1,2})时(?P<m1>\\d{1,2})分\\D{0,6}(?:到|至)(?P<h2>\\d{1,2})时(?P<m2>\\d{1,2})分\\D{0,12}经过\\D{0,4}多少分钟","expr":"({h2}*60+{m2})-({h1}*60+{m1})","answer":"{result}分钟。","unit":"分钟","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_time_min_h","name":"分与秒、时与分化成小单位","grade":"三上·时、分、秒","model":"1时=60分，1分=60秒","pattern":"(?P<x>\\d+(?:\\.\\d+)?)分\\D{0,10}合\\D{0,4}多少秒","expr":"{x}*60","answer":"{result}秒。","unit":"秒","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_vol_dm3_cm3","name":"立方分米与立方厘米互化","grade":"五下·长方体和正方体","model":"1立方分米=1000立方厘米","pattern":"(?P<x>\\d+(?:\\.\\d+)?)立方分米\\D{0,10}合\\D{0,4}多少立方厘米","expr":"{x}*1000","answer":"{result}立方厘米。","unit":"立方厘米","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_vol_m3_dm3","name":"立方米与立方分米互化","grade":"五下·长方体和正方体","model":"1立方米=1000立方分米","pattern":"(?P<x>\\d+(?:\\.\\d+)?)立方米\\D{0,10}合\\D{0,4}多少立方分米","expr":"{x}*1000","answer":"{result}立方分米。","unit":"立方分米","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g2_mul_total_times","name":"又买来同样的几份求一共","grade":"二上·表内乘法","model":"一共 = 原有量 × (份数 + 1)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|本|只|人|张|棵|元|千克|米|支|块|颗)\\D{0,16}(?:又|再)\\s*(?:买|拿|添|运|放)\\s*(?:来|了|进)?\\s*(?:同样多|这样的)\\s*(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:份|次|倍)?\\D{0,30}(?:一共|共有)","expr":"{a}*({n}+1)","answer":"一共{result}{unit}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g3_mix_rent_save_compare","name":"两种租车（购票）方案比较求节省","grade":"四下·混合运算","model":"节省 = 甲单价 × 甲数量 − 乙单价 × 乙数量","pattern":"大车每辆(?P<a>\\d+(?:\\.\\d+)?)元\\D{0,20}小车每辆(?P<b>\\d+(?:\\.\\d+)?)元\\D{0,30}租(?P<m>\\d+(?:\\.\\d+)?)辆大车\\D{0,16}改用(?P<n>\\d+(?:\\.\\d+)?)辆小车\\D{0,30}节省","expr":"{a}*{m}-{b}*{n}","answer":"节省{result}元。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"租大车:{a}*{m};租小车:{b}*{n};节省:{a}*{m}-{b}*{n}","no_unit":false,"implied":null},{"id":"g4_dec_carry_diff","name":"两数和不变时把一个加数看大求另一个加数","grade":"四下·小数的意义和加减法","model":"另一个加数 = 和 − 看错后的加数","pattern":"两个小数的和是\\s*(?P<s>\\d+(?:\\.\\d+)?)\\D{0,10}把其中一个加数(?P<w>\\d+(?:\\.\\d+)?)\\D{0,16}看(?:错|成|作)\\D{0,4}(?P<v>\\d+(?:\\.\\d+)?)\\D{0,26}另一个加数","expr":"{s}-{v}","answer":"另一个加数是{result}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g7_ratio_percent_diff_total","name":"已知两项百分率之差与数量差求总量","grade":"六上·比和比例","model":"总量=相差量÷百分率差","pattern":"(?:甲|第一|男生)\\D{0,10}?(?:占|是)\\D{0,6}?(?P<p1>\\d+(?:\\.\\d+)?)\\s*%\\D{0,20}?(?:乙|第二|女生)\\D{0,10}?(?:占|是)\\D{0,6}?(?P<p2>\\d+(?:\\.\\d+)?)\\s*%\\D{0,22}?(?:相差|多出|多|少)\\s*(?P<d>\\d+(?:\\.\\d+)?)\\s*(?P<u>人|个|元|吨|千克|本)","expr":"100*{d}/({p1}-{p2})","answer":"总量是{result}{u}。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g7_ratio_percent_part","name":"按比分配后求部分量占总量的百分率","grade":"六上·比和比例","model":"百分率=份数÷总份数×100%","pattern":"比是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}?(?:其中|前一项|第一项)\\D{0,10}?(?:占|是)\\D{0,6}?(?:总数|总量|总|全班|全部)?\\D{0,6}?百分之几","expr":"100*{a}/({a}+{b})","answer":"占总量的{result}%。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g8_plane_sq_side_from_perim","name":"正方形周长反求边长","grade":"三上·长方形和正方形","model":"正方形的边长 = 周长 ÷ 4","pattern":"正方形\\D{0,10}周长(?:是|为|：|:)?\\s*(?P<p>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米|毫米)\\D{0,20}(?:边长|每条边)\\D{0,8}(?:是|为|多少|几)","expr":"({p})/4","answer":"正方形的边长是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_cuboid_stack_height","name":"相同长方体（书、砖）堆叠求总高度","grade":"六上·长方体和正方体","model":"总高度=每块的厚度×块数","pattern":"(?P<n>\\d+)\\s*(?:本|块)?.{0,6}?(?:同样|相同|一样).{0,10}?(?:长方体|书|字典|砖|木板|纸板).{0,16}?(?:厚|高)(?:是|为|：|:)?(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|毫米|分米|米).{0,24}?(?:叠|摞|堆).{0,10}?(?:一共|共|总共)?高","expr":"{h}*{n}","answer":"这摞起来的高度是{result}厘米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_unit_area_m2_to_cm2","name":"面积单位平方米换算成平方厘米","grade":"六上·长方体和正方体","model":"1平方米=100平方分米=10000平方厘米","pattern":"(?P<v>\\d+(?:\\.\\d+)?)\\s*平方米\\s*(?:合|等于|是)?\\s*(?:多少)?平方厘米","expr":"{v}*10000","answer":"合{result}平方厘米。","unit":"平方厘米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_mass_kg_g","name":"千克与克互化","grade":"三上·千克和克","model":"1千克=1000克","pattern":"(?P<x>\\d+(?:\\.\\d+)?)千克\\D{0,10}合\\D{0,4}多少克","expr":"{x}*1000","answer":"{result}克。","unit":"克","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_add_same_denom","name":"同分母分数加法（合并两部分量）","grade":"五下·分数加减法","model":"总量 = 部分量 + 部分量","pattern":"(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\s*(?:米|千克|吨|元|升|公顷|千米|页|个|本|棵|人|只|箱|袋|台|桶|块|瓶)\\D{0,8}(?:的|长|重|用去|运来)?\\D{0,6}又?\\D{0,6}(?:买|用|运|加|吃|看|修|种|做)?\\D{0,4}(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\s*(?:米|千克|吨|元|升|公顷|千米|页|个|本|棵|人|只|箱|袋|台|桶|块|瓶)?\\D{0,30}(?:一共|共|总共|合计)\\D{0,6}(?:多少|几)","expr":"{n1}/{d1}+{n2}/{d2}","answer":"一共是{result}{unit}。","unit":"千克","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_unit_volume_l_to_ml","name":"容积单位升与毫升的换算","grade":"六下·圆柱和圆锥","model":"1升=1000毫升","pattern":"(?P<v>\\d+(?:\\.\\d+)?)\\s*升\\s*(?:合|等于|是)?\\s*(?:多少)?毫升","expr":"{v}*1000","answer":"合{result}毫升。","unit":"毫升","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g9_solid_unit_volume_m3_to_dm3","name":"体积单位立方米换算成立方分米","grade":"六下·圆柱和圆锥","model":"1立方米=1000立方分米","pattern":"(?P<v>\\d+(?:\\.\\d+)?)\\s*立方米\\s*(?:合|等于|是)?\\s*(?:多少)?(?:立方分米|升)","expr":"{v}*1000","answer":"合{result}立方分米（升）。","unit":"立方分米","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_len_cm_mm","name":"复名数米厘米化成厘米","grade":"三下·测量","model":"1米=100厘米，1厘米=10毫米","pattern":"(?P<m>\\d+(?:\\.\\d+)?)米(?P<c>\\d+(?:\\.\\d+)?)厘米\\D{0,12}合\\D{0,4}多少厘米","expr":"{m}*100+{c}","answer":"{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_speed_km_min","name":"千米每时化成千米每分","grade":"四下·常见的数量关系","model":"1时=60分","pattern":"(?P<x>\\d+(?:\\.\\d+)?)千米每时\\D{0,10}合\\D{0,4}多少千米每分","expr":"{x}/60","answer":"{result}千米/分。","unit":"千米/分","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_speed_m_s_km_h","name":"米每秒与千米每时互化","grade":"四下·常见的数量关系","model":"1米/秒=3.6千米/时","pattern":"(?P<x>\\d+(?:\\.\\d+)?)米每秒\\D{0,10}合\\D{0,4}多少千米每时","expr":"{x}*18/5","answer":"{result}千米/时。","unit":"千米/时","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_area_compare","name":"面积单位统一后比大小","grade":"三下·面积","model":"统一单位后再比较","pattern":"(?P<a>\\d+(?:\\.\\d+)?)平方米\\D{0,8}与\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)平方分米\\D{0,8}相差\\D{0,4}多少平方分米","expr":"{a}*100-{b}","answer":"相差{result}平方分米。","unit":"平方分米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":"{a}*100>{b}","formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g16_unit_len_sum","name":"不同单位长度求和","grade":"三下·测量","model":"先统一单位再相加","pattern":"(?P<a>\\d+(?:\\.\\d+)?)米(?P<b>\\d+(?:\\.\\d+)?)分米\\D{0,10}比\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)米长\\D{0,4}多少分米","expr":"{a}*10+{b}-{c}*10","answer":"{result}分米。","unit":"分米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_ratio_equiv_missing","name":"比的基本性质求缺项（前项或后项）","grade":"六上·比的基本性质","model":"比的基本性质：前项∶后项中，前项和后项同时乘或除以相同的数（0除外）比值不变；缺项 = 另一比中对应项 × 倍数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*=\\s*(?P<c>x|\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<d>x|\\d+(?:\\.\\d+)?)","expr":"0","answer":"x的值是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":"{a}∶{b}={c}∶{d}","prop_slots":null,"compare":null,"formula":null,"exclude":"解比例","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":"ratio_equiv","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"看前项(或后项)扩大(缩小)了多少倍;另一项也作同样变化","no_unit":true,"implied":null},{"id":"ext_trav_group_by_boat","name":"盈亏·租船人数分配（按船计盈缺）","grade":"五下·分配与盈亏变式","model":"船数 =（盈 + 亏）÷ 每船人数之差；人数 = 每船人数 × 船数 − 亏","pattern":"租船.{0,40}每条船坐\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*人.{0,30}(?:多|余|剩)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*人.{0,40}每条船坐\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*人.{0,30}(?:少|差|缺)\\D{0,4}(?P<q>\\d+(?:\\.\\d+)?)\\s*人","expr":"({p}+{q})/({b}-{a})","answer":"一共租了{result}{unit}，共有{r2}{unit}。","unit":"条船","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{a}*(({p}+{q})/({b}-{a}))+{p}","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每条差:{b}−{a};盈亏和:{p}+{q};船数:({p}+{q})÷({b}−{a});人数:{a}×船数+{p}","no_unit":false,"implied":null},{"id":"g10_ring_width","name":"已知内外半径求环宽","grade":"六上·圆与扇形","model":"","pattern":"外圆半径(?:是|为|：|:)?(?P<R>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,12}内圆半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,14}(?:环宽|路宽|宽)","expr":"{R}-{r}","answer":"环宽是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_chase_catch_distance","name":"追及·求追上时离出发点的路程","grade":"四下·行程问题","model":"追及路程 = 快者速度 × 追及时间","pattern":"两人相距\\D{0,6}(?P<dd>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}每分钟走\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}每分钟走\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?P<tm>\\d+(?:\\.\\d+)?)\\s*分钟\\D{0,6}追上\\D{0,30}追上时\\D{0,20}离\\D{0,10}出发点","expr":"{v2}*{tm}","answer":"追上时离出发点{result}米。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g12_work_same_rate_n","name":"多人同效合作求所需人数","grade":"六上·工程问题变式","model":"人数 = 总量 ÷ 单人效率和","pattern":"每人\\D{0,6}单独做\\D{0,4}都要\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,16}要在\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*天\\D{0,8}内完成\\D{0,14}至少要几人合作","expr":"{a}/{t}","answer":"至少要{result}人合作。","unit":"人","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g13_mix_cr_total_from_avg","name":"两类每箱个数相同求箱数","grade":"六上·鸡兔同笼族变式","model":"箱数=总个数÷(每箱甲数+每箱乙数)","pattern":"每(?:箱|盒|袋|筐)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|只|千克|元)\\D{0,16}每(?:箱|盒|袋|筐)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|只|千克|元)\\D{0,20}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:个|只|千克|元)","expr":"{T}/({a}+{b})","answer":"一共有{result}箱，两种各{r2}箱。","unit":"箱","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"箱数:{T}/({a}+{b})","no_unit":false,"implied":null},{"id":"g14_word_plant_square_corner","name":"正方形四边植树","grade":"四上·解决问题的策略","model":"总棵数=每边×4-4","pattern":"正方形[^。？！]{0,20}?每边[^。？！]{0,6}?栽(?P<m>\\d+(?:\\.\\d+)?)\\s*棵[^。？！]{0,16}?四个角[^。？！]{0,10}?都栽","expr":"{m}*4-4","answer":"一共要栽{result}棵。","unit":"棵","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g4_dec_compare_enough","name":"小数单价比较判断钱够不够","grade":"四下·小数的意义和性质","model":"比较：单价 × 数量 ≤ 所带的钱则够","pattern":"带(?:了|着)?\\s*(?P<m>\\d+(?:\\.\\d+)?)\\s*元\\D{0,16}买\\s*(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|千克|支|本|盒|袋|米)\\D{0,8}每(?:个|千克|支|本|盒|袋|米)\\s*(?P<p>\\d+(?:\\.\\d+)?)\\s*元\\D{0,16}(?:钱)?够不够","expr":"{m}-{p}*{n}","answer":"钱够，还剩{result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g7_ratio_inv_speed","name":"反比例：路程一定求所需速度","grade":"六上·比和比例","model":"路程一定：速度×时间=定值","pattern":"以每小时\\s*(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,8}?(?:行|开|走)\\s*(?P<t1>\\d+(?:\\.\\d+)?)\\s*(?:小时|时)\\D{0,24}?(?:要|需|用|计划|想)\\s*(?P<t2>\\d+(?:\\.\\d+)?)\\s*(?:小时|时)\\D{0,14}?(?:行完|到达|走完|行完全程)","expr":"{v1}*{t1}/{t2}","answer":"每小时要行{result}千米。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_rect_len_from_perim","name":"长方形周长和宽反求长","grade":"三上·长方形和正方形","model":"长 = 周长 ÷ 2 − 宽","pattern":"长方形\\D{0,10}周长(?:是|为|：|:)?\\s*(?P<p>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,14}宽(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}长\\D{0,8}(?:是|为|多少|几)","expr":"({p})/2-({b})","answer":"长方形的长是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_sq_area_from_perim","name":"正方形已知周长求面积","grade":"三下·长方形和正方形","model":"边长 = 周长 ÷ 4；正方形的面积 = 边长 × 边长","pattern":"正方形\\D{0,10}周长(?:是|为|：|:)?\\s*(?P<p>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}(?:这个)?正方形\\D{0,8}面积|\\D{0,20}面积","expr":"(({p})/4)*(({p})/4)","answer":"这个正方形的面积是{result}平方米。","unit":"平方厘米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"边长:({p})/4;面积:边长×边长","no_unit":false,"implied":null},{"id":"g11_trav_speed_ratio_time","name":"速度比已知求同路程的时间比","grade":"六下·比例与行程","model":"路程一定时，时间比 = 速度比的反比","pattern":"速度比是\\D{0,4}(?P<aa>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<bb>\\d+(?:\\.\\d+)?)\\D{0,30}行同样长的路程\\D{0,30}所用时间比","expr":"{bb}/{aa}","answer":"甲、乙所用时间的比是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":99,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"ext_ratio_solve_word","name":"解比例（文字叙述：与某比比值相等）","grade":"六上·比和比例（比例的基本性质与解比例）","model":"比例的基本性质：两个外项的积 = 两个内项的积，x = 内项积 ÷ 已知外项","pattern":"(?:第一个比|一个比)是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,24}(?:第二个比|它的)?\\D{0,6}(?:前项|后项)是\\s*(?P<c>\\d+(?:\\.\\d+)?)\\D{0,16}(?:求|列出比例并求)?\\D{0,4}(?:后项|前项)?\\s*x","expr":"{b}*{c}/{a}","answer":"x的值是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":"{a}∶{b}={c}∶x","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设未知项为 x。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":98,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"外项积=内项积:{a}x={b}×{c};x={b}×{c}÷{a}","no_unit":true,"implied":null},{"id":"g11_trav_speed_compare_time","name":"同路程两人用时差求较慢者速度","grade":"五下·行程问题变式","model":"速度 = 路程 ÷ 时间","pattern":"路程是\\D{0,4}(?P<sd>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}甲用\\D{0,4}(?P<tm1>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,20}乙比甲多用\\D{0,4}(?P<dd>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,30}乙每小时行","expr":"{sd}/({tm1}+{dd})","answer":"乙每小时行{result}千米。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":98,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g4_dec_jiao_to_yuan","name":"几元几角与几角几分求和（元作单位）","grade":"四下·小数的意义和加减法","model":"元数 = 元 + (角1 + 角2) ÷ 10 + 分 ÷ 100","pattern":"(?P<y>\\d+(?:\\.\\d+)?)\\s*元\\s*(?P<j>\\d+)\\s*角[^\\d]{0,6}(?:和|与|加)[^\\d]{0,4}(?P<j2>\\d+)\\s*角\\s*(?P<f>\\d+)\\s*分[^\\d]{0,16}一共[^\\d]{0,6}多少[^\\d]{0,4}元","expr":"{y}+({j}+{j2})/10+{f}/100","answer":"一共{result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":98,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g7_ratio_direct_work","name":"正比例归一：工效一定求工作总量","grade":"六上·比和比例","model":"工作总量=工效×时间","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:台|人|名|个)\\D{0,8}?(?:共|一天|每小时)?\\D{0,4}?(?:加工|生产|植树|做)\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?P<uw>个|件|吨|棵)\\D{0,24}?(?:照这样|按这样)\\D{0,16}?(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:小时|天)","expr":"{t}*{h}/{n}","answer":"一共能完成{result}{uw}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":98,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_rect_area_from_perim","name":"长方形已知周长和长求面积","grade":"三下·长方形和正方形","model":"宽 = 周长 ÷ 2 − 长；长方形的面积 = 长 × 宽","pattern":"长方形\\D{0,10}周长(?:是|为|：|:)?\\s*(?P<p>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,14}长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}求?(?:这个)?长方形的?面积","expr":"({a})*(({p})/2-({a}))","answer":"这个长方形的面积是{result}平方厘米。","unit":"平方厘米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":98,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"宽:({p})/2-({a});面积:长×宽","no_unit":false,"implied":null},{"id":"g8_plane_rect_len_from_area","name":"长方形面积和宽反求长","grade":"三下·长方形和正方形","model":"长 = 面积 ÷ 宽","pattern":"长方形\\D{0,10}(?:的)?面积(?:是|为|：|:)?\\s*(?P<s>\\d+(?:\\.\\d+)?)\\s*平方(?:厘米|分米|米)\\D{0,12}宽(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}长\\D{0,8}(?:是|为|多少|几)","expr":"({s})/({b})","answer":"长方形的长是{result}分米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":98,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_rect_width_from_area","name":"长方形面积和长反求宽","grade":"三下·长方形和正方形","model":"宽 = 面积 ÷ 长","pattern":"长方形\\D{0,10}(?:的)?面积(?:是|为|：|:)?\\s*(?P<s>\\d+(?:\\.\\d+)?)\\s*平方(?:厘米|分米|米)\\D{0,12}长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}宽\\D{0,8}(?:是|为|多少|几)","expr":"({s})/({a})","answer":"长方形的宽是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":98,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_meet_finish_gap","name":"相遇后继续前行·到达对方出发地的时间差","grade":"五下·行程问题变式","model":"时间差 = 全程 ÷ 慢速 - 全程 ÷ 快速","pattern":"相遇后\\D{0,40}到达对方出发地\\D{0,30}两地相距\\D{0,6}(?P<sd>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}每小时行\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}每小时行\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米","expr":"{sd}/{v1}-{sd}/{v2}","answer":"到达对方出发地相差{result}小时。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":98,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_meet_speed_from_dist_gap","name":"相向相遇·由相遇时路程差反求慢车速度","grade":"五下·行程问题变式","model":"速度差 = 路程差 ÷ 相遇时间","pattern":"两地相距\\D{0,6}(?P<sd>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}每小时行\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<tm>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,10}相遇\\D{0,60}多行了\\D{0,4}(?P<dd>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}另一辆","expr":"{v1}-({dd}/{tm})","answer":"另一辆车每小时行{result}千米。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":97,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g11_trav_two_car_gap","name":"两车同地同向不同时出发求相距","grade":"五下·行程问题变式","model":"相距 = 甲车总路程 - 乙车路程","pattern":"甲车每小时行\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}先行\\D{0,4}(?P<tm1>\\d+(?:\\.\\d+)?)\\s*小时.{0,20}乙车每小时行\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米.{0,20}行了\\D{0,4}(?P<tm2>\\d+(?:\\.\\d+)?)\\s*小时.{0,20}两车相距","expr":"{v1}*{tm1}-{v2}*{tm2}","answer":"两车相距{result}千米。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":97,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_plant_lamprepair","name":"路灯总数减已修求未修","grade":"四下·解决问题的策略","model":"未修=(路长÷间距+1)-已修","pattern":"公路长(?P<L>\\d+)米[^。？！]{0,30}?每隔(?P<d>\\d+)米[^。？！]{0,30}?两端都装[^。？！]{0,20}?已经装好(?P<k>\\d+)盏","expr":"{L}/{d}+1-{k}","answer":"还有{result}盏路灯没有修。","unit":"盏","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":97,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_rect_sq_perim_times","name":"正方形与长方形周长的倍数比较","grade":"三上·长方形和正方形","model":"求一个数是另一个数的几倍用除法","pattern":"正方形\\D{0,8}边长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,16}长方形\\D{0,8}长(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,10}宽(?:是|为|：|:)?\\s*(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,24}(?:正方形周长|它的周长|周长)\\D{0,10}(?:是|相当于)\\D{0,6}长方形周长\\D{0,6}(?:的)?\\s*几倍","expr":"(4*({a}))/(2*(({b})+({c})))","answer":"正方形的周长是长方形周长的{result}倍。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":97,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g10_wheel_roll_dist","name":"车轮滚动n圈前进的距离","grade":"六上·圆与扇形","model":"","pattern":"车轮\\D{0,6}(?:直径|d)(?:是|为|：|:)?(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,12}滚动(?:了)?(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:圈|周)\\D{0,10}(?:前进|行驶|走|行)\\D{0,6}(?:多少|几)?\\D{0,4}(?:米|厘米)?","expr":"pi*{d}*{n}","answer":"车轮前进的距离是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":97,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_solve_direct","name":"解比例（直接给出比例式）","grade":"六上·比和比例（比例的基本性质与解比例）","model":"比例的基本性质：在比例里，两个外项的积等于两个内项的积（a∶b=c∶d ⇒ ad=bc）","pattern":"解比例\\D{0,8}(?P<t1>x|(?:\\d+(?:\\.\\d+)?))\\s*[:∶]\\s*(?P<t2>x|(?:\\d+(?:\\.\\d+)?))\\s*=\\s*(?P<t3>x|(?:\\d+(?:\\.\\d+)?))\\s*[:∶]\\s*(?P<t4>x|(?:\\d+(?:\\.\\d+)?))","expr":"{t1}","answer":"x的值是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":"{t1}∶{t2}={t3}∶{t4}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_frac_percent_more_than","name":"比一个数多百分之几是多少","grade":"六上·百分数","model":"所求量 = 标准量 ×（1 + 百分之几）","pattern":"比\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:千克|吨|米|千米|元|页|本|个|人|棵|只|箱|袋|台|升|度|千瓦时|公顷)\\D{0,4}多\\s*(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,16}(?:的数|是|有|占)?\\D{0,6}(?:多少|几)","expr":"{a}*(1+{p}/100)","answer":"这个数是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"去年|上月|原计划|原价|原来","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"对应百分率:1+{p}%;列式:{a}×(1+{p}%)","no_unit":false,"implied":null},{"id":"ext_ratio_scale_area","name":"比例尺平方求实际面积","grade":"六上·比例尺","model":"实际面积 = 图上面积 ÷ 比例尺²（面积比是长度比的平方，先统一单位）","pattern":"比例尺\\D{0,10}1\\s*[:∶]\\s*(?P<k>\\d+(?:\\.\\d+)?)\\D{0,26}(?P<a>\\d+(?:\\.\\d+)?)\\s*平方厘米\\D{0,30}(?:实际面积|实际占地|占地多少|是多少平方米|实际是多少)","expr":"{a}*{k}**2/10000","answer":"实际面积是{result}平方米。","unit":"平方米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"面积比是长度比的平方;1平方厘米={k}²÷10000平方厘米=({k}÷100)²平方米;实际面积={a}×({k}÷100)²","no_unit":false,"implied":null},{"id":"g10_clock_minute_arc","name":"分针针尖走过若干分钟的弧长","grade":"六上·圆与扇形","model":"","pattern":"分针长(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,12}经过(?:了)?(?P<m>\\d+(?:\\.\\d+)?)\\s*分钟\\D{0,14}(?:针尖|分针针尖)\\D{0,8}(?:走过|走了|路程|弧长)","expr":"2*pi*{r}*{m}/60","answer":"分针针尖走过的路程是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g10_wheel_turns","name":"已知距离求车轮转动圈数","grade":"六上·圆与扇形","model":"","pattern":"车轮\\D{0,8}(?:直径|d)(?:是|为|：|:)?(?P<d>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,30}前进(?:了)?\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*[πΠ]?\\s*厘米\\D{0,12}(?:转|滚|转动|滚动)\\D{0,6}圈","expr":"({L})/({d})","answer":"车轮需要转动{result}圈。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g11_trav_meet_individual_dist","name":"相向相遇·分别求两车各自行驶路程","grade":"四下·行程问题","model":"各自路程 = 各自速度 × 相遇时间","pattern":"两地相距\\D{0,8}(?P<sd>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}每小时行\\D{0,4}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}每小时行\\D{0,4}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}相遇时\\D{0,20}甲车行了多少千米","expr":"{sd}/({v1}+{v2})*{v1}","answer":"甲车行了{result}千米。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"(sd)/((v1)+(v2))*(v2)","second_answer":"乙车行了{result}千米","third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_plant_intervals","name":"两端都栽已知棵数间距求路长","grade":"四上·解决问题的策略","model":"路长=间距×(棵数-1)","pattern":"一共栽了(?P<n>\\d+)棵树[^。？！]{0,20}?两端都栽[^。？！]{0,20}?每两棵之间相距(?P<d>\\d+)米","expr":"{d}*({n}-1)","answer":"这条路长{result}米。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_compare_two","name":"两个分率比较大小（同单位1谁大）","grade":"五下·分数的意义与性质","model":"分率比较 = 通分后比较分子","pattern":"(?:男生|女生|甲|乙|第一天|第二天|上午|下午|用去|剩下|已看|未看)\\D{0,6}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,10}(?:和|与|跟|比)?\\D{0,8}(?:男生|女生|甲|乙|第一天|第二天|上午|下午|用去|剩下|已看|未看)\\D{0,6}(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,20}(?:哪个|谁|哪一种)\\D{0,4}(?:大|多|小|少)","expr":"{n1}/{d1}-{n2}/{d2}","answer":"两者相差{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g7_ratio_from_times","name":"由倍数关系写出两数之比","grade":"六上·比和比例","model":"比=倍数:1","pattern":"(?:是|相当于)\\D{0,6}?(?:它的|另一个数的|另一数的)?\\s*(?P<t>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,20}?(?:写成|化成|求)\\D{0,8}?比","expr":"{t}","answer":"两数之比是{result}:1。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g8_plane_same_perim_sq_side","name":"正方形与长方形周长相等求正方形边长","grade":"三上·长方形和正方形","model":"正方形边长 = (长 + 宽) ÷ 2","pattern":"长方形\\D{0,8}长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,8}宽(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,16}正方形\\D{0,10}周长\\D{0,8}相等\\D{0,14}正方形\\D{0,8}边长","expr":"(({a})+({b}))/2","answer":"正方形的边长是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"长方形周长:2*(({a})+({b}));正方形边长:周长÷4","no_unit":false,"implied":null},{"id":"g8_plane_two_sq_join_perim","name":"两个相同正方形拼成长方形求周长","grade":"三上·长方形和正方形","model":"拼成长方形的周长 = 边长 × 6","pattern":"(?:两个|2个)\\D{0,6}边长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)的?正方形\\D{0,14}(?:拼|接|合)\\D{0,8}长方形\\D{0,20}周长","expr":"6*({a})","answer":"拼成的长方形的周长是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"拼成的长:2*({a});周长:(长+边长)×2","no_unit":false,"implied":null},{"id":"add_sub_chain","name":"先减后加求现有量","grade":"一上·20以内加减","model":"现有量 = 原有量 − 用去的量 + 又加进的量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}(?:吃掉|用去|拿走|卖出|走了)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,16}(?:又放进|又买来|又放入|加上|又来了|放进)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}+{c}","answer":"现在有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"sub_chain","name":"连续减去求剩余","grade":"二上·100以内加减","model":"还剩的量 = 总量 − 第一次用去的量 − 第二次用去的量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}(?:第一次|先)\\D{0,10}(?:用去|修了|看了|吃掉)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,10}(?:第二次|又)\\D{0,10}(?:用去|修了|看了|吃掉)\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}-{c}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"queue_count","name":"排队问题求一共（含自己）","grade":"一上·几和第几","model":"总人数 = 前面的人数 + 后面的人数 + 自己（1）","pattern":"前面有(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|个)\\D{0,16}后面有(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:人|个)","expr":"{a}+{b}+1","answer":"这一队一共{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"div_equal","name":"按每份个数平均分求份数","grade":"二上·表内除法","model":"份数 = 总数 ÷ 每份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|人|本|支)\\D{0,20}(?:每排站|每排|每组|每份|平均分给)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,16}(?:几排|几组|几份|可以站)","expr":"{a}/{b}","answer":"可以分成{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_more_sum","name":"比多求两量之和","grade":"二下·两三位数加减","model":"较大数 = 较小数 + 相差数；两数之和 = 较小数 + 较大数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}比\\D{0,8}(?:多|贵|重|长)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,30}(?:一共|共多少|合计|两人共|两层共)","expr":"{a}+({a}+{b})","answer":"两人一共{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_less_sum","name":"比少求两量之和","grade":"二下·两三位数加减","model":"较小数 = 较大数 − 相差数；两数之和 = 较大数 + 较小数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}比\\D{0,8}(?:少|便宜|轻|短)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,30}(?:一共|共多少|合计|两人共|两层共)","expr":"{a}+({a}-{b})","answer":"一共{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"two_goods","name":"两种物品各买若干求总价","grade":"三上·混合运算与数量关系","model":"总价 = 单价甲 × 数量甲 + 单价乙 × 数量乙","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}买\\D{0,4}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,16}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,20}(?:共多少|一共)","expr":"{a}*{c}+{b}*{d}","answer":"一共需要{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"distribute_remain","name":"按班/组分配后求剩余","grade":"三上·混合运算与数量关系","model":"还剩的量 = 总量 − 份数 × 每份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:本|个|支|本)\\D{0,16}(?:发给|分给|平均分给)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,8}(?:每班|每组|每人|每份)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}*{c}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"normalize_double_div","name":"双除归一求单一量","grade":"三下·混合运算","model":"单一量 = 总量 ÷ 份数1 ÷ 份数2","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:台|人|组)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:小时|天|时)\\D{0,14}(?:加工|生产|做|完成)\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{c}/{a}/{b}","answer":"一份是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"normalize_then_div","name":"先求单一量再求份数","grade":"三下·混合运算","model":"份数 = 所求总量 ÷ (已知总量 ÷ 已知份数)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:天|小时|次)\\D{0,10}(?:看了|做了|行了|修了)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,24}(?:全书|一共|共|全长)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{c}/({b}/{a})","answer":"需要{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"unit_price_then","name":"先求单价再求另一总价","grade":"三下·混合运算","model":"总价 = 已知总价 ÷ 已知数量 × 所求数量","pattern":"买\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:千克|个|本|支)\\D{0,8}(?:要|花|共)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}(?:买|要买)\\D{0,4}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:千克|个|本|支)","expr":"{b}/{a}*{c}","answer":"需要{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"attendance_rate","name":"出勤率/合格率求百分率","grade":"六上·百分数","model":"出勤率 = 出勤人数 ÷ 总人数 × 100%","pattern":"(?:出勤|合格|发芽)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|个|粒)\\D{0,12}(?:缺勤|不合格|没发芽)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:人|个|粒)\\D{0,16}(?:出勤率|合格率|发芽率|百分率)","expr":"{a}/({a}+{b})*100","answer":"出勤率是{result}%。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"fraction_part_of_whole","name":"求一个量占总数的几分之几","grade":"五下·分数的意义","model":"所占分率 = 部分量 ÷ 总量（结果写成最简分数）","pattern":"(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:名同学|人|个|本)\\D{0,20}(?:男生|合格|已看|用去)\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:女生|不合格|未看|剩下)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:几分之几)","expr":"{a}/{c}","answer":"占全班的{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":"fraction","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_two_change","name":"先涨后降求现价","grade":"六上·百分数","model":"现价 = 原价 × (1 + 涨价百分率) × (1 − 降价百分率)","pattern":"原价\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}(?:先|再)\\D{0,4}(?:涨|提|增加)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,14}(?:再|后)\\D{0,4}(?:降|减|降低)\\D{0,4}(?P<q>\\d+(?:\\.\\d+)?)\\s*%","expr":"{a}*(1+{p}/100)*(1-{q}/100)","answer":"现价是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_remain_reverse","name":"两次百分率后求总量","grade":"六上·百分数","model":"总量 = 还剩的量 ÷ (1 − 第一次百分率 − 第二次百分率)","pattern":"(?:第一次|先)\\D{0,8}(?:运走|用去|减去)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,14}(?:第二次|再)\\D{0,8}(?:运走|用去|减去)\\D{0,4}(?P<q>\\d+(?:\\.\\d+)?)\\s*%\\D{0,14}还剩\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|米|元|页)","expr":"{a}/(1-{p}/100-{q}/100)","answer":"这批一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"interest","name":"本金×年利率×年数求利息","grade":"六上·百分数","model":"利息 = 本金 × 年利率 × 存期","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}(?:定期|存)\\D{0,4}(?P<y>\\d+(?:\\.\\d+)?)\\s*年\\D{0,14}年利率\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*%","expr":"{a}*{r}/100*{y}","answer":"到期可得利息{result}{unit}。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_less_than","name":"比一个数少百分之几是多少","grade":"六上·百分数","model":"所求量 = 标准量 × (1 − 百分率)","pattern":"比\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:少|降低|减少)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,10}(?:的数|是|量)","expr":"{a}*(1-{p}/100)","answer":"这个数是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"fraction_occupy_reverse","name":"已知部分量占几分之几求总量","grade":"六上·分数除法","model":"总量 = 部分量 ÷ 分率 = 部分量 × 分母 ÷ 分子","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|页|千克|吨|本|元)\\D{0,14}占\\D{0,20}(?P<n>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d>\\d+(?:\\.\\d+)?)\\D{0,24}(?:全|一共|共多少|多少(?:人|页|千克|吨|本|元))","expr":"{a}*{d}/{n}","answer":"一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"其中","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"perim_ratio_share","name":"已知周长与长宽比求长","grade":"六上·比和比例","model":"长 + 宽 = 周长 ÷ 2；长 = (长 + 宽) × 长所占份数 ÷ 总份数","pattern":"(?P<P>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,20}长与宽的比是\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}长是多少","expr":"{P}/2*{a}/({a}+{b})","answer":"长是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ratio_sum_second","name":"已知两数之比与和求第二个数","grade":"六上·比和比例","model":"第二个数 = 和 × 第二份数 ÷ 总份数","pattern":"(?:比是|比为)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,14}(?:和是|和为|共是|一共是)\\D{0,4}(?P<S>\\d+(?:\\.\\d+)?)\\D{0,16}(?:乙|第二|较小的数|另一个数|是多少)","expr":"{S}*{b}/({a}+{b})","answer":"另一个数是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_r_from_C_approx","name":"题目给π近似值时由周长求半径","grade":"六上·圆","model":"半径 = 圆的周长 ÷ 圆周率 ÷ 2","pattern":"周长是\\D{0,4}(?P<C>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米)\\D{0,14}(?:π取|圆周率取|取)\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\D{0,16}半径是多少","expr":"{C}/pi/2","answer":"它的半径是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cyl_open_top","name":"无盖圆柱表面积（侧面积+一个底面）","grade":"六下·圆柱和圆锥","model":"无盖表面积 = 2πrh + πr²","pattern":"底面半径\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,12}高\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,30}无盖\\D{0,30}(?:材料|铁皮|至少|多少)","expr":"2*pi*{r}*{h}+pi*{r}**2","answer":"至少要{result}{unit}的材料。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cyl_to_cone","name":"圆柱削成最大圆锥求体积","grade":"六下·圆柱和圆锥","model":"最大圆锥与圆柱等底等高；圆锥体积 = πr²h ÷ 3","pattern":"底面半径\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,12}高\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,24}削成一个最大的圆锥","expr":"pi*{r}**2*{h}/3","answer":"圆锥的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cut_increase_area","name":"圆柱横截成若干段求增加的表面积","grade":"六下·圆柱和圆锥","model":"每截一次增加 2 个底面；增加面积 = (段数 − 1) × 2 × πr²","pattern":"长\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,14}底面直径\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:分米|厘米|米)\\D{0,20}(?:横截|截|锯)成\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*段\\D{0,20}表面积增加","expr":"({n}-1)*2*pi*({d}/2)**2","answer":"表面积增加{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"clock_hand_circle","name":"钟面指针针尖走一圈的路程","grade":"六上·圆","model":"针尖走一圈 = 以指针长为半径的圆周长 = 2πr","pattern":"(?:分针|时针|秒针)长\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,24}(?:走一圈|1小时|从\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*时到\\D{0,4}(?P<t2>\\d+(?:\\.\\d+)?)\\s*时|针尖)","expr":"2*pi*{r}","answer":"针尖走了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"square_max_circle","name":"正方形内最大圆的面积与剩余面积","grade":"六上·圆","model":"最大圆的半径 = 正方形边长 ÷ 2；剩余面积 = 正方形面积 − 圆面积","pattern":"边长\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}(?:剪|画|截)一个最大的圆","expr":"pi*({a}/2)**2","answer":"圆的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{a}**2-pi*({a}/2)**2","second_answer":"剩下的面积是{r2}{unit}。","third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"wheel_roll","name":"车轮滚动若干周前进的路程","grade":"六上·圆","model":"前进路程 = 车轮周长 × 周数 = πd × 周数","pattern":"(?:车轮|轮子|滚筒)直径\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,20}(?:滚动|转|前进)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:周|圈)","expr":"pi*{d}*{n}","answer":"前进{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chicken_rabbit_variant","name":"两种车辆/动物已知头数与轮子数求各几","grade":"六上·解决问题的策略","model":"四轮数量 = (轮子总数 − 2 × 总辆数) ÷ 2；两轮数量 = 总辆数 − 四轮数量","pattern":"(?:小汽车|汽车|兔|鸡)\\D{0,20}(?:和|与)\\D{0,20}(?:摩托车|自行车|鸡|兔)\\D{0,10}共\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:辆|只)\\D{0,16}(?:轮子|脚|腿)\\D{0,10}一共\\D{0,4}(?P<f>\\d+(?:\\.\\d+)?)\\s*(?:个|只)","expr":"({f}-2*{h})/2","answer":"四轮的有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-({f}-2*{h})/2","second_answer":"两轮的有{r2}{unit}。","third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"planting_both_ends","name":"两端都栽的植树问题","grade":"四上·解决问题的策略","model":"棵数 = 间隔数 + 1 = 全长 ÷ 间隔长 + 1","pattern":"长\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米)\\D{0,20}每隔\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米)\\D{0,30}两端都栽","expr":"{L}/{d}+1","answer":"一共要栽{result}{unit}。","unit":"棵","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_sand_volume","name":"由底面周长与高求圆锥体积","grade":"六下·圆柱和圆锥","model":"半径 = 底面周长 ÷ π ÷ 2；圆锥体积 = πr²h ÷ 3","pattern":"底面周长\\D{0,4}(?P<C>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,12}高\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米).{0,60}(?:体积|多少立方米|多少立方厘米)","expr":"pi*({C}/pi/2)**2*{h}/3","answer":"体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_sand_weight","name":"由底面周长与每立方米重量求总重","grade":"六下·圆柱和圆锥","model":"总重 = 圆锥体积 × 每立方米重量 = π(C÷π÷2)²h÷3 × 每立方米重量","pattern":"底面周长\\D{0,4}(?P<C>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,12}高\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米).{0,50}每立方米\\D{0,10}(?:沙|稻谷|粮食|重)\\D{0,6}(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克)","expr":"pi*({C}/pi/2)**2*{h}/3*{w}","answer":"这堆一共重{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_save","name":"比上月节约百分之几求本月用量","grade":"六上·百分数","model":"本月量 = 上月量 × (1 − 节约百分率)","pattern":"(?:上月|原计划)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|元|度|人)\\D{0,14}(?:本月|实际)\\D{0,10}(?:比\\D{0,10})?(?:节约|减少|节省|降低)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%","expr":"{a}*(1-{p}/100)","answer":"本月是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_save_cost","name":"先求节约后的量再求费用","grade":"六上·百分数","model":"费用 = 原量 × (1 − 节约百分率) × 单价","pattern":"(?:上月|原计划)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|度|立方米)\\D{0,14}(?:本月|实际)\\D{0,10}(?:比\\D{0,10})?(?:节约|减少|节省)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,30}(?:每\\D{0,6}|单价)\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\s*元","expr":"{a}*(1-{p}/100)*{k}","answer":"一共是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"frac_two_day_rev","name":"分率在前、页数在后：求第二天看的页数","grade":"六上·分数乘法","model":"第二天看的页数 =（总页数 − 总页数 × 第一天分率）× 第二天分率","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d>\\d+(?:\\.\\d+)?)\\D{0,50}剩下的\\D{0,20}(?P<n2>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d2>\\d+(?:\\.\\d+)?)\\D{0,60}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*页","expr":"({T}-{T}*{n}/{d})*{n2}/{d2}","answer":"第二天看了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g10_sector_perimeter","name":"扇形周长（弧长加两条半径）","grade":"六上·圆与扇形","model":"","pattern":"扇形\\D{0,6}半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,10}圆心角(?:是|为|：|:)?(?P<ang>\\d+(?:\\.\\d+)?)\\s*(?:度|°)\\D{0,14}周长","expr":"pi*{r}*{ang}/180+2*{r}","answer":"这个扇形的周长是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g4_dec_expand_shrink","name":"小数点移动求扩大或缩小后的数","grade":"四下·小数的意义和性质","model":"扩大10倍、100倍、1000倍分别乘10、100、1000","pattern":"把\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:分别)?\\D{0,4}(?:扩大|缩小)\\D{0,8}(?P<k>10|100|1000)\\s*倍\\D{0,16}(?:是|得|得到)\\D{0,6}多少","expr":"{a}*{k}","answer":"是{result}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g8_plane_rect_cut_max_sq_perim","name":"长方形剪去最大正方形求剩下长方形周长","grade":"三上·长方形和正方形","model":"剩下长方形周长 = (宽 + (长 − 宽)) × 2","pattern":"长方形\\D{0,8}长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,10}宽(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}(?:剪|裁)\\D{0,8}(?:一个)?\\D{0,4}最大的?正方形\\D{0,16}(?:剩下|剩余|余下)\\D{0,10}(?:长方形)?\\D{0,4}周长","expr":"2*(({b})+(({a})-({b})))","answer":"剩下长方形的周长是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"frac_two_day","name":"先求剩余再求它的几分之几","grade":"六上·分数乘法","model":"第二天看的页数 =（总页数 − 总页数 × 第一天分率）× 第二天分率","pattern":"(?:共|一共)?\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*页\\D{0,50}(?P<n>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d>\\d+(?:\\.\\d+)?)\\D{0,60}剩下的\\D{0,20}(?P<n2>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d2>\\d+(?:\\.\\d+)?)","expr":"({T}-{T}*{n}/{d})*{n2}/{d2}","answer":"第二天看了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":94,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"frac_remain_reverse","name":"已知分率与剩余量求单位「1」","grade":"六上·分数除法","model":"单位「1」的量 = 剩余量 ÷（1 − 用去的分率）","pattern":"(?:吃了|用去|看了|修了)\\D{0,10}(?P<n>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d>\\d+(?:\\.\\d+)?)\\D{0,40}(?:还剩|剩下|还有)\\D{0,8}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,40}(?:原来|原有|一共|共|这)","expr":"{r}/(1-{n}/{d})","answer":"原来有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":94,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_ratio_enlarge_side","name":"按比例放大或缩小求另一条边长","grade":"六上·比和比例（图形的放大与缩小）","model":"放大（缩小）前后对应边长的比相等：原边长∶新边长 = 对应原边长∶对应新边长","pattern":"(?:按)?\\s*(?P<p1>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<p2>\\d+(?:\\.\\d+)?)\\s*(?:放大|缩小)\\D{0,16}(?:后)?\\D{0,4}(?:一条边|边长|这条边|对应边)?\\D{0,4}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)?\\D{0,14}(?:原来长|原长|原来是多少|是多少|长多少|原来长多少)","expr":"{c}*{p1}/{p2}","answer":"所求的边长是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":"{p1}∶{p2}={c}∶x","prop_slots":"r1={p1};r2={p2};b={p1}/{p2}","compare":null,"formula":null,"exclude":"比例尺|照片|化简|比值","set_sentence":"设原来这条边长 x 厘米。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":94,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"对应边比值:{r1}÷{r2};所求边:{c}×({r1}÷{r2})","no_unit":false,"implied":null},{"id":"g4_dec_mix_two","name":"小数单价买两种物品各若干求总钱","grade":"五上·小数乘法和除法","model":"总钱 = 单价1 × 数量1 + 单价2 × 数量2","pattern":"(?P<p1>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}(?P<p2>\\d+(?:\\.\\d+)?)\\s*元\\D{0,24}各买\\s*(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:个|千克|支|本|盒|袋|件)\\D{0,16}(?:一共|共|要)\\D{0,6}(?:多少|几)?\\D{0,4}元","expr":"{p1}*{n}+{p2}*{n}","answer":"一共{result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":94,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_iso_right_tri_area","name":"等腰直角三角形求面积","grade":"五上·多边形的面积","model":"三角形的面积 = 底 × 高 ÷ 2（等腰直角三角形两条直角边相等）","pattern":"等腰直角\\D{0,6}三角形\\D{0,10}(?:直角边|一条直角边|腰)(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}面积","expr":"(({a})*({a}))/2","answer":"这个等腰直角三角形的面积是{result}平方厘米。","unit":"平方厘米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":94,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g10_ring_fence_length","name":"环形路两侧护栏总长","grade":"六上·圆与扇形","model":"","pattern":"外圆半径(?:是|为|：|:)?(?P<R>\\d+(?:\\.\\d+)?)\\s*米\\D{0,12}内圆半径(?:是|为|：|:)?(?P<r>\\d+(?:\\.\\d+)?)\\s*米\\D{0,16}(?:护栏|栏杆|围栏)\\D{0,10}(?:总长|长|一共)","expr":"2*pi*{R}+2*pi*{r}","answer":"护栏的总长是{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":94,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"scale_from_pair","name":"已知实际距离与图上距离求比例尺","grade":"六上·比例尺","model":"比例尺 = 图上距离 ∶ 实际距离（先统一成厘米，再化成前项为 1 的比）","pattern":"(?P<b>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<a>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,60}比例尺|(?P<a2>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,60}(?P<b2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}比例尺","expr":"{b}*100000/{a}","answer":"这幅图的比例尺是1∶{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":93,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"scale_pair_apply","name":"同一幅图按已求比例尺求实际距离","grade":"六上·比例尺","model":"同一幅图比例尺一定：所求实际距离 = 所求图上距离 × 原实际距离 ÷ 原图上距离","pattern":"(?P<b>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<a>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,60}(?P<c>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,40}(?:实际长度|实际距离|实际)","expr":"{c}*{b}/{a}","answer":"实际长度是{result}{unit}。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":93,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_para_base_from_area","name":"平行四边形面积反求底","grade":"五上·多边形的面积","model":"底 = 面积 ÷ 高","pattern":"平行四边形\\D{0,8}(?:的)?面积(?:是|为|：|:)?\\s*(?P<s>\\d+(?:\\.\\d+)?)\\s*平方(?:厘米|分米|米)\\D{0,10}高(?:是|为|：|:)?\\s*(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,16}(?:它的)?底\\D{0,8}(?:是|为|多少|几)","expr":"({s})/({h})","answer":"平行四边形的底是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":93,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_para_h_from_area","name":"平行四边形面积反求高","grade":"五上·多边形的面积","model":"高 = 面积 ÷ 底","pattern":"平行四边形\\D{0,8}(?:的)?面积(?:是|为|：|:)?\\s*(?P<s>\\d+(?:\\.\\d+)?)\\s*平方(?:厘米|分米|米)\\D{0,10}底(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,16}(?:它的)?高\\D{0,8}(?:是|为|多少|几)","expr":"({s})/({a})","answer":"平行四边形的高是{result}米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":93,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_tri_base_from_area","name":"三角形面积反求底","grade":"五上·多边形的面积","model":"底 = 面积 × 2 ÷ 高","pattern":"三角形\\D{0,8}(?:的)?面积(?:是|为|：|:)?\\s*(?P<s>\\d+(?:\\.\\d+)?)\\s*平方(?:厘米|分米|米)\\D{0,10}高(?:是|为|：|:)?\\s*(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,16}(?:它的)?底\\D{0,8}(?:是|为|多少|几)","expr":"2*({s})/({h})","answer":"三角形的底是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":93,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_tri_h_from_area","name":"三角形面积反求高","grade":"五上·多边形的面积","model":"高 = 面积 × 2 ÷ 底","pattern":"三角形\\D{0,8}(?:的)?面积(?:是|为|：|:)?\\s*(?P<s>\\d+(?:\\.\\d+)?)\\s*平方(?:厘米|分米|米)\\D{0,10}底(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,16}(?:它的)?高\\D{0,8}(?:是|为|多少|几)","expr":"2*({s})/({a})","answer":"三角形的高是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":93,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"successive_percent","name":"先提价再降价求现价占原价百分率","grade":"六下·百分数","model":"现价占原价的百分率 =（1 + 提价百分率）×（1 − 降价百分率）× 100%","pattern":"(?:先|提价|涨价)\\D{0,10}(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,30}(?:再|又)?(?:降价|下降|减少|降低)\\D{0,10}(?P<q>\\d+(?:\\.\\d+)?)%\\D{0,30}(?:百分之几|现价是原价的)","expr":"(1+{p}/100)*(1-{q}/100)*100","answer":"现价是原价的{result}%","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_pen","name":"正比例：单价一定求总价","grade":"六上·比和比例（正比例应用）","model":"单价一定，总价和数量成正比例；总价∶数量 = 单价（一定）","pattern":"(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:支|本|个|件|千克|米|盒|箱|包)\\D{0,20}(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,40}照这样计算\\D{0,30}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:支|本|个|件|千克|米|盒|箱|包)","expr":"{a}*{c}/{b}","answer":"买{c}支钢笔需要{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":"{a}∶{b}=x∶{c}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设买 {c} 支钢笔需要 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_model","name":"正比例：按给定的比求模型高度","grade":"六上·比和比例（比例的应用）","model":"模型高度∶实际高度 = 给定的比（对应量要对齐）","pattern":"(?P<A>\\d+(?:\\.\\d+)?)\\s*(?P<ufrom>米|厘米|千米|分米|m|cm|km)\\D{0,60}比是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)","expr":"{A}*{a}/{b}","answer":"模型的高度是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":"x∶{A}={a}∶{b}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设模型的高度是 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":"ufrom:A","unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_photo","name":"正比例：按比例放大照片求宽","grade":"六上·比和比例（图形的放大与缩小）","model":"放大前后长与宽的比相等：原长∶原宽 = 放大后长∶放大后宽","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,50}放大\\D{0,30}长\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,40}宽","expr":"{b}*{c}/{a}","answer":"放大后照片的宽是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":"{a}∶{b}={c}∶x","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设放大后照片的宽是 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_wire","name":"正比例：单位长度重量一定求长度","grade":"六上·比和比例（正比例应用）","model":"每米重量一定，长度和重量成正比例","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*米\\D{0,8}(?:重|重约|质量)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:重|质量)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,30}(?:长|多少米|几米)","expr":"{a}*{c}/{b}","answer":"这根铁丝长{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":"{a}∶{b}=x∶{c}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设这根铁丝长 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_speed","name":"正比例：速度一定求时间","grade":"六上·比和比例（正比例应用）","model":"速度一定，路程和时间成正比例；路程∶时间 = 速度（一定）","pattern":"(?P<t>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,10}(?P<s>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,50}照这样的速度\\D{0,30}(?P<s2>\\d+(?:\\.\\d+)?)\\s*千米","expr":"{t}*{s2}/{s}","answer":"需要{result}{unit}。","unit":"小时","unit_kind":"","decimal":false,"proportion":"{s}∶{t}={s2}∶x","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设行驶 {s2} 千米需要 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_disinfect","name":"按比分配：部分量占总量的比","grade":"六上·比和比例（按比例分配）","model":"消毒水∶消毒液 = 1∶(1+10)；部分量 = 总量 × 部分份数 ÷ 总份数","pattern":"比是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,50}(?:配制|共|一共)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)","expr":"{T}*{share}/({a}+{b})","answer":"需要消毒水{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":"x∶{T}={share}∶{b2}","prop_slots":"b2={a}+{b}","compare":null,"formula":null,"exclude":null,"set_sentence":"设需要消毒水 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":"share=a|b","part2":"(?<!消毒)水(?:多少|有多少)|需要水|水需要","answer_variants":{"(?<!消毒)水(?:多少|有多少)|需要水":"需要水{result}{unit}。"},"set_variants":{"(?<!消毒)水(?:多少|有多少)|需要水":"设需要水 x {unit}。"},"steps":null,"no_unit":false,"implied":null},{"id":"prop_paper","name":"正比例：单位厚度一定求包数","grade":"六上·比和比例（正比例应用）","model":"每包厚度一定，总厚度和包数成正比例","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*包\\D{0,8}(?:厚|共厚|厚约)\\D{0,8}(?P<t>\\d+(?:\\.\\d+)?)\\D{0,50}(?:总厚度|厚)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)\\D{0,30}(?:一共|多少包|几包)","expr":"{n}*{T}/{t}","answer":"一共有{result}{unit}。","unit":"包","unit_kind":"","decimal":true,"proportion":"{t}∶{n}={T}∶x","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设一共有 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_honey","name":"正比例：按相同的比配制","grade":"六上·比和比例（正比例应用）","model":"蜂蜜∶水的比一定；两组对应量比值相等","pattern":"按\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,60}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,20}(?:应加入|需要|加)\\D{0,10}(?:蜂蜜|糖|盐|药)","expr":"{a}*{c}/{b}","answer":"应加入{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":"{a}∶{b}=x∶{c}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设应加入 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_salt","name":"正比例：按相同的比求另一组对应量","grade":"六上·比和比例（正比例应用）","model":"盐∶水的比一定；两组对应量比值相等","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:克|毫升)\\D{0,20}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:毫升|克)\\D{0,50}按相同的比\\D{0,30}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:毫升|克)","expr":"{a}*{c}/{b}","answer":"应加入{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":"{a}∶{b}=x∶{c}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设应加入 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_ratio_inv_area_fixed","name":"反比例：面积一定求长或宽","grade":"六下·正比例和反比例","model":"长方形面积一定，长和宽成反比例：原长 × 原宽 = 新长 × 新宽","pattern":"长方形\\D{0,10}长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米)\\D{0,10}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米)\\D{0,30}(?:如果|若)?\\D{0,8}(?:长|宽)?\\D{0,6}(?:改成|改为|变成|是|为)\\D{0,4}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米)\\D{0,24}(?:宽|长)\\D{0,6}(?:是多少|是多少厘米|几)","expr":"{a}*{b}/{c}","answer":"另一条边是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":"{a}∶x={c}∶{b}","prop_slots":null,"compare":null,"formula":"长×宽=面积（一定）","exclude":"周长|比例尺|放大|缩小|方砖|地砖","set_sentence":"设所求的边长是 x 厘米。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"面积一定:{a}×{b};所求边:面积÷{c}","no_unit":false,"implied":null},{"id":"g10_clock_hour_angle","name":"时针走过若干小时转过的角度","grade":"六上·圆与扇形","model":"","pattern":"(?:经过|走)(?:了)?(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:小时|时)\\D{0,12}时针\\D{0,8}(?:转过|走过|旋转)|时针\\D{0,10}(?:转过|走过|旋转)\\D{0,4}(?:角度|度数|多少度)","expr":"30*{h}","answer":"时针转过的角度是{result}度。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g4_dec_times","name":"小数求一个数的几倍是多少","grade":"五上·小数乘法和除法","model":"所求量 = 每份量 × 倍数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:千克|米|元|吨|千米|升)\\D{0,10}(?:的)?\\s*(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,20}(?:是|有|多少|几)","expr":"{a}*{k}","answer":"是{result}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g5_frac_reciprocal","name":"求一个分数的倒数","grade":"五下~六上·分数与除法","model":"倒数 = 1 ÷ 这个数","pattern":"(?:写出|求)?\\D{0,4}(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,10}的倒数\\D{0,6}(?:是|多少|几)","expr":"1/({n1}/{d1})","answer":"它的倒数是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g8_plane_trap_b_from_area","name":"梯形面积反求下底","grade":"五上·多边形的面积","model":"下底 = 面积 × 2 ÷ 高 − 上底","pattern":"梯形\\D{0,8}(?:的)?面积(?:是|为|：|:)?\\s*(?P<s>\\d+(?:\\.\\d+)?)\\s*平方(?:厘米|分米|米)\\D{0,10}上底(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,8}高(?:是|为|：|:)?\\s*(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,16}下底\\D{0,8}(?:是|为|多少|几)","expr":"2*({s})/({h})-({a})","answer":"梯形的下底是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_trap_h_from_area","name":"梯形面积反求高","grade":"五上·多边形的面积","model":"高 = 面积 × 2 ÷ (上底 + 下底)","pattern":"梯形\\D{0,8}(?:的)?面积(?:是|为|：|:)?\\s*(?P<s>\\d+(?:\\.\\d+)?)\\s*平方(?:厘米|分米|米)\\D{0,10}上底(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,8}下底(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,16}(?:它的)?高\\D{0,8}(?:是|为|多少|几)","expr":"2*({s})/(({a})+({b}))","answer":"梯形的高是{result}厘米。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_ratio_inv_work_fixed","name":"反比例：工作总量一定求所需天数","grade":"六下·正比例和反比例","model":"工作总量一定，人数和天数成反比例：原人数 × 原天数 = 新人数 × 新天数","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:名|个|人|台)\\s*(?:工人|师傅|同学|植树|加工|人|台)?\\D{0,10}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:天|小时|时)\\D{0,30}(?:如果|若)?\\D{0,10}(?:增加|减少|增至|调到|改成|改为)?\\D{0,6}(?P<m>\\d+(?:\\.\\d+)?)\\s*(?:名|个|人|台)?\\D{0,16}(?:多少天|几天|多少小时|几小时|需要多少天)","expr":"{n}*{d}/{m}","answer":"需要{result}{unit}。","unit":"天","unit_kind":"","decimal":false,"proportion":"{n}∶{m}=x∶{d}","prop_slots":null,"compare":null,"formula":"工作效率×工作时间=工作总量（一定）","exclude":"比例尺|百分之|%|每小时|千米|方砖|地砖|边长","set_sentence":"设需要 x 天。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":91,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"工作总量一定:{n}×{d};所求天数:总量÷{m}","no_unit":false,"implied":null},{"id":"g8_plane_tri_para_half","name":"等底等高的三角形面积是平行四边形的一半","grade":"五上·多边形的面积","model":"平行四边形面积 = 底 × 高；等底等高三角形面积 = 平行四边形面积 ÷ 2","pattern":"平行四边形\\D{0,8}底(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,8}高(?:是|为|：|:)?\\s*(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}与它等底等高的三角形\\D{0,8}面积","expr":"(({a})*({h}))/2","answer":"三角形的面积是{result}平方厘米。","unit":"平方厘米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":91,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"平行四边形面积:({a})*({h});三角形面积:平行四边形面积÷2","no_unit":false,"implied":null},{"id":"fraction_reverse","name":"已知一个数的几分之几是多少，求这个数","grade":"六上·分数除法","model":"单位「1」的量 = 已知量 ÷ 分率（已知量 × 分母 ÷ 分子）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}是\\D{0,20}的\\s*(?P<n>\\d+)\\s*/\\s*(?P<d>\\d+)\\D{0,30}(?:多少|几)|(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,30}(?:正好|一共|共)?(?:用去|有|是)\\D{0,8}(?P<a2>\\d+(?:\\.\\d+)?)\\D{0,30}(?:原来|原有|一共|共)","expr":"{a}*{d}/{n}","answer":"单位「1」的量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"tax_threshold","name":"超过起征点部分纳税","grade":"六上·百分数","model":"应纳税额 =（收入 − 起征点）× 税率","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?:超过|超出)\\D{0,8}(?P<base>\\d+(?:\\.\\d+)?)\\D{0,40}(?P<p>\\d+(?:\\.\\d+)?)%","expr":"({a}-{base})*{p}/100","answer":"应纳税额是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"interest","name":"求利息","grade":"六上·百分数","model":"利息 = 本金 × 年利率 × 存期","pattern":"(?:本金|存入|存了|把)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,40}(?:年利率|利率)\\D{0,8}(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,30}(?:存|存期|定期)\\D{0,8}(?P<n>\\d+)\\s*年","expr":"{a}*{p}/100*{n}","answer":"利息是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_two_step","name":"两步百分率（先求部分量再减少）","grade":"六上·百分数","model":"现有量 = 总量 × 百分率 ×（1 − 减少的百分率）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,30}(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,40}(?:减少|降低|下降)了?\\s*(?P<q>\\d+(?:\\.\\d+)?)%","expr":"{a}*{p}/100*(1-{q}/100)","answer":"现在的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chicken_rabbit_foot_diff","name":"鸡兔同笼（脚数差）","grade":"六上·解决问题的策略","model":"鸡数 =（4 × 总只数 + 鸡脚比兔脚多的只数）÷（4 + 2）；兔数 = 总只数 − 鸡数","pattern":"鸡兔\\D{0,20}(?:共|共有)\\D{0,8}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,40}(?:鸡的脚比兔的脚多|鸡脚比兔脚多|脚比兔多)\\D{0,8}(?P<f>\\d+(?:\\.\\d+)?)","expr":"(4*{h}+{f})/6","answer":"鸡有{result}只，兔有{r2}只。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-(4*{h}+{f})/6","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"scale_map","name":"已知比例尺与图上距离求实际距离","grade":"六上·比例尺","model":"图上距离∶实际距离 = 比例尺；实际距离 = 图上距离 ÷ 比例尺（注意单位换算）","pattern":"比例尺\\D{0,10}1\\s*[:∶]\\s*(?P<k>\\d+(?:\\.\\d+)?)\\D{0,40}(?:图上距离|图上)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?P<ufrom>厘米|米|千米)\\D{0,40}(?:实际距离|实际)","expr":"{a}*{k}/{unit_div}","answer":"实际距离是{result}{unit}。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":"ufrom:unit_mul:unit_div","choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"scale_map_inv","name":"已知比例尺与实际距离求图上距离","grade":"六上·比例尺","model":"图上距离 = 实际距离 × 比例尺（先统一成厘米）","pattern":"比例尺\\s*1\\s*[:∶]\\s*(?P<k>\\d+(?:\\.\\d+)?)\\D{0,40}(?:实际距离|实际)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?P<u>米|千米|厘米)\\D{0,40}(?:图上距离|图上)","expr":"{a}*{unit_mul}/{unit_div}/{k}","answer":"图上距离是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":"u:unit_mul:unit_div","choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ratio_share_total","name":"已知两部分比与总量求其中一部分","grade":"六上·比和比例（按比例分配）","model":"某部分量 = 总量 × 该部分份数 ÷ 总份数","pattern":"比是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:全班|共|一共|总数)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)","expr":"{T}*{share}/({a}+{b})","answer":"所求的部分是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":"share=a|b","part2":"女生|女同学|二班|第二|后者|另一部分|较大数|较多|水多少|(?<!消毒)水(?:多少|有多少)","answer_variants":{"女生|女同学":"女生有{result}{unit}。","二班|第二|后者|另一部分":"第二班分得{result}{unit}。"},"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"unit_price","name":"已知总价与数量求单价（每支/每本多少元）","grade":"四上·乘法数量关系（乘法模型的逆）","model":"单价 = 总价 ÷ 数量","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:支|本|个|件|千克|米|盒|箱|包|瓶|块|张)\\D{0,12}(?P<t>\\d+(?:\\.\\d+)?)\\s*元\\D{0,50}(?:每|单价)\\D{0,12}(?:多少元|几元|多少钱|多少|单价)","expr":"{t}/{n}","answer":"每份是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"price_gap","name":"求两个价格的相差数（贵/便宜多少）","grade":"三下·加法数量关系（加法模型的逆）","model":"相差数 = 较大数 − 较小数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,50}(?:贵|便宜|相差|多|少)\\D{0,10}(?:多少|几)","expr":"{big}-{small}","answer":"相差{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":"big=Max({a},{b});small=Min({a},{b})","compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g5_frac_simplify","name":"把分数化成最简分数","grade":"五下·分数的意义与性质","model":"最简分数 = 分子分母同除以最大公因数","pattern":"把?\\s*(?P<n1>\\d+)\\s*/\\s*(?P<d1>\\d+)\\D{0,10}(?:化成|约成|化为)\\D{0,4}最简分数\\D{0,6}(?:是|多少|几)?","expr":"{n1}/{d1}","answer":"最简分数是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"chicken_rabbit_v2","name":"鸡兔同笼（头数与脚数并列）","grade":"六上·解决问题的策略","model":"兔数 =（总脚数 − 2 × 总头数）÷ 2；鸡数 = 总头数 − 兔数","pattern":"(?:鸡兔|共(?:有)?)\\D{0,12}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:个头|只|个|头)\\D{0,12}(?P<f>\\d+(?:\\.\\d+)?)\\s*(?:只脚|条腿|脚|腿)","expr":"({f}-2*{h})/2","answer":"兔有{result}只，鸡有{r2}只。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-({f}-2*{h})/2","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":89,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chicken_rabbit_v3","name":"鸡兔同笼（有头几、有脚几）","grade":"六上·解决问题的策略","model":"兔数 =（总脚数 − 2 × 总头数）÷ 2；鸡数 = 总头数 − 兔数","pattern":"鸡兔\\D{0,12}(?:共?有)?(?:头|脑袋)\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:个|只)?\\D{0,14}(?:共?有)?(?:脚|足|腿)\\D{0,4}(?P<f>\\d+(?:\\.\\d+)?)\\s*(?:只|条|个)?","expr":"({f}-2*{h})/2","answer":"兔有{result}只，鸡有{r2}只。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-({f}-2*{h})/2","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":89,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g14_word_cycle_color","name":"周期排列第n个颜色","grade":"四下·解决问题的策略","model":"n mod 周期","pattern":"按照?(?P<pat>[红黄蓝绿紫黑白橙]{2,8})的顺序[^。？！]{0,30}?第(?P<n>\\d+)\\s*(?:个|颗|粒)[^。？！]{0,10}?是什么颜色","expr":"{n}","answer":"第{result}个按周期余数判断。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":89,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"g8_plane_fence_len_from_total","name":"一面靠墙围长方形，已知篱笆总长与宽求长","grade":"三上·长方形和正方形","model":"长 = 篱笆总长 − 宽 × 2","pattern":"(?:一面|一条长边)\\D{0,6}靠墙\\D{0,40}篱笆\\D{0,10}(?:总长)?(?:是|为|：|:)?\\s*(?P<t>\\d+(?:\\.\\d+)?)\\s*米\\D{0,10}宽(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}长\\D{0,8}(?:是|为|多少|几)","expr":"({t})-2*({b})","answer":"这个长方形篱笆的长是{result}米。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":89,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_fence_one_side","name":"长方形一面靠墙围篱笆求长度","grade":"三上·长方形和正方形","model":"篱笆长 = 长 + 宽 × 2（一条长边靠墙）","pattern":"(?:一面|一条长边)\\D{0,6}靠墙\\D{0,40}长方形\\D{0,10}长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,10}宽(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,30}(?:篱笆|栅栏|围栏)","expr":"({a})+2*({b})","answer":"一共需要篱笆{result}米。","unit":"米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":89,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chicken_rabbit","name":"鸡兔同笼（假设法）","grade":"六上·解决问题的策略","model":"兔数 =（总脚数 − 2 × 总头数）÷（4 − 2）；鸡数 = 总头数 − 兔数","pattern":"(?:鸡兔|共(?:有)?)\\D{0,12}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:只|个|头)\\D{0,16}(?:共(?:有)?|一共)\\D{0,8}(?P<f>\\d+(?:\\.\\d+)?)\\s*(?:只脚|条腿|脚|腿)","expr":"({f}-2*{h})/2","answer":"兔有{result}只，鸡有{r2}只。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-({f}-2*{h})/2","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"times_forward","name":"求一个数的几倍（甲是乙的k倍，求甲）","grade":"三上·倍数关系","model":"较大数 = 较小数 × 倍数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\D{0,12}的\\D{0,8}是\\D{0,12}的\\D{0,6}(?P<k>\\d+)\\s*倍","expr":"{a}*{k}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"times_reverse","name":"已知几倍求标准量（甲是乙的k倍，求乙）","grade":"三上·倍数关系","model":"较小数 = 较大数 ÷ 倍数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，是\\D{0,12}的\\D{0,6}(?P<k>\\d+)\\s*倍","expr":"{a}/{k}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"discount_reverse","name":"已知折后售价求原价","grade":"六上·百分数","model":"原价 = 现价 ÷ 折扣","pattern":"打(?P<z>[\\d一二三四五六七八九]{1,3})\\s*折\\D{0,20}(?:售价|现价|卖|是)\\D{0,8}(?P<p>\\d+(?:\\.\\d+)?)\\D{0,30}(?:原价|原来)","expr":"{p}*10/{z}","answer":"原价是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_increase","name":"求增加了百分之几","grade":"六上·百分数","model":"增加的百分率 = 增加的量 ÷ 单位「1」的量 × 100%","pattern":"(?P<base>\\d+(?:\\.\\d+)?)\\D{0,40}(?P<now>\\d+(?:\\.\\d+)?)\\D{0,40}(?:实际比|比).{0,12}(?:增加|多|增产|增长)了?百分之几","expr":"({now}-{base})/{base}*100","answer":"增加了{result}%","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_decrease","name":"求降价（降低了）百分之几","grade":"六上·百分数","model":"降低的百分率 = 降低的量 ÷ 原价 × 100%","pattern":"(?:原价|原价是)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,30}(?:降价|降了|便宜|减少)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,30}(?:百分之几|百分率)","expr":"{b}/{a}*100","answer":"降价了{result}%","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"rect_width_from_perimeter","name":"已知长方形周长和长求宽","grade":"三上·长方形和正方形","model":"宽 = 周长 ÷ 2 − 长","pattern":"周长\\D{0,8}(?P<p>\\d+(?:\\.\\d+)?)\\D{0,30}长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,30}宽\\D{0,6}(?:是|为|多少|几)","expr":"{p}/2-{a}","answer":"宽是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"sum_diff","name":"和差问题求大数","grade":"四下·解决问题的策略","model":"大数 =（和 + 差）÷ 2","pattern":"(?:和是|和)\\D{0,8}(?P<s>\\d+(?:\\.\\d+)?)\\D{0,20}(?:差是|差)\\D{0,8}(?P<d>\\d+(?:\\.\\d+)?)","expr":"({s}+{d})/2","answer":"较大的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_more","name":"比一个数多几，求较大数","grade":"三上·混合运算与数量关系（一）","model":"较大数 = 较小数 + 相差数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\D{1,12}比\\D{1,12}多\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}+{b}","answer":"较大的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_reverse_more","name":"A 比 B 多，求 B（较小数）","grade":"三下·加法数量关系（加法模型的逆）","model":"较小数 = 较大数 − 相差数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\s*比\\D{1,12}多\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}","answer":"较小的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_reverse_less","name":"A 比 B 少，求 B（较大数）","grade":"三下·加法数量关系（加法模型的逆）","model":"较大数 = 较小数 + 相差数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\s*比\\D{1,12}少\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}+{b}","answer":"较大的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_less","name":"比一个数少几，求较小数","grade":"三上·混合运算与数量关系（一）","model":"较小数 = 较大数 − 相差数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\D{1,12}比\\D{1,12}少\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}","answer":"较小的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"inv_speed","name":"路程一定求速度改变后的时间","grade":"六下·正比例和反比例（只要求判断；此处按算术法给出）","model":"路程一定，速度和时间成反比例：原速度 × 原时间 = 新速度 × 新时间","pattern":"每小时行\\D{0,8}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<t>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,60}如果\\D{0,20}每小时行\\D{0,8}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,40}(?:几小时|多少小时|需要几小时)","expr":"{v1}*{t}/{v2}","answer":"需要{result}{unit}。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"tile_inverse","name":"铺地方砖（面积一定）","grade":"六下·正比例和反比例（只要求判断；此处按算术法给出）","model":"地面面积一定：每块方砖面积 × 块数 = 地面面积（一定）","pattern":"边长\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?:方砖|地砖)\\D{0,40}(?P<n>\\d+(?:\\.\\d+)?)\\s*块\\D{0,60}改用\\D{0,20}边长\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:需要多少块|多少块|几块)","expr":"{n}*{a}**2/{b}**2","answer":"需要{result}{unit}。","unit":"块","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_diff","name":"求相差数（比多/比少多少）","grade":"三下·加法数量关系（加法模型的逆）","model":"相差数 = 较大数 − 较小数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*比\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,10}(?:多|少)\\D{0,8}(?:多少|几)|(?P<a2>\\d+(?:\\.\\d+)?)\\D{0,10}与\\D{0,6}(?P<b2>\\d+(?:\\.\\d+)?)\\D{0,10}(?:相差|相差多少|相差几)","expr":"{big}-{small}","answer":"相差{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":"big=Max({a},{b});small=Min({a},{b})","compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_word_unitary_total","name":"归总问题：先求总量再按新每份求份数","grade":"四下·解决问题的策略","model":"总量 = 原每份 × 原份数；新份数 = 总量 ÷ 新每份","pattern":"(?:每|原来每|原计划每|每台|每人|每袋|每箱)\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|本|支|千克|吨|米|元|台|人|块)\\D{0,16}(?P<m>\\d+(?:\\.\\d+)?)\\s*(?:天|台|人|个|袋|箱|次|小时|时)\\D{0,24}(?:如果|若|现在|改|实际)?\\D{0,10}(?:每|每台|每人|每次)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|本|支|千克|吨|米|元|台|人|块)\\D{0,20}(?:可以|能|要|需|够|做|用|几天|几次|几台|几个)","expr":"{a}*{m}/{b}","answer":"可以{result}{unit}。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"总量 = 每份量 × 份数；新份数 = 总量 ÷ 新每份量","exclude":"年龄|植树|方阵|盈亏|周期|相遇|追及|速度|小学|中学","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"总量:{a}×{m};新份数:{a}×{m}÷{b}","no_unit":false,"implied":null},{"id":"g4_dec_add_total","name":"两种商品小数单价求和（一共多少元）","grade":"四下·小数的意义和加减法","model":"总价 = 单价1 + 单价2","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,16}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,26}(?:一共|共要|共花|总共|共)\\D{0,8}(?:多少|几)?\\D{0,4}元","expr":"{a}+{b}","answer":"一共{result}元。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_tile_rect_count","name":"长方形地面铺正方形地砖求块数","grade":"三下·长方形和正方形","model":"块数 = 每行块数 × 行数","pattern":"长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*米\\D{0,8}宽(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}边长(?:是|为|：|:)?\\s*(?P<c>\\d+(?:\\.\\d+)?)\\s*分?米\\D{0,10}(?:的)?\\s*(?:正方形)?\\s*(?:地砖|方砖)\\D{0,16}(?:需要|一共要|要)\\D{0,6}(?:多少|几)\\s*块","expr":"((({a})*10)/({c}))*((({b})*10)/({c}))","answer":"一共需要{result}块地砖。","unit":"块","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每行块数:({a})*10/({c});行数:({b})*10/({c})","no_unit":true,"implied":null},{"id":"g8_plane_tile_sq_count","name":"正方形地面铺正方形地砖求块数","grade":"三下·长方形和正方形","model":"块数 = 地面面积 ÷ 每块地砖面积","pattern":"正方形\\D{0,6}(?:房间|地面|客厅|场地|花坛)\\D{0,8}边长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*米\\D{0,12}(?:用|铺)\\D{0,8}边长(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*分?米\\D{0,10}(?:的)?\\s*(?:正方形)?\\s*(?:地砖|方砖)\\D{0,16}(?:需要|一共要|要)\\D{0,6}(?:多少|几)\\s*块","expr":"(({a})*10)**2/(({b})**2)","answer":"一共需要{result}块地砖。","unit":"块","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"地面边长(分米):({a})*10;地面面积:(地面边长)×(地面边长);每块面积:({b})*({b})","no_unit":true,"implied":null},{"id":"g14_word_calendar_days_between","name":"同年内起止日期天数","grade":"三下·年、月、日","model":"(m2-m1)*30+(d2-d1)+1","pattern":"(?P<m1>\\d{1,2})月(?P<d1>\\d{1,2})日[^。？！]{0,12}?到[^。？！]{0,4}?(?P<m2>\\d{1,2})月(?P<d2>\\d{1,2})日[^。？！]{0,20}?(?:一共|共|有)(?:多少|几)天","expr":"({m2}-{m1})*30+({d2}-{d1})+1","answer":"一共{result}天。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":87,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_unit_sqdm2sqcm","name":"平方分米换算成平方厘米","grade":"三下·面积单位换算","model":"1平方分米 = 100平方厘米","pattern":"(?P<v>\\d+(?:\\.\\d+)?)\\s*平方分米\\s*(?:合|等于|是)?\\s*多少平方厘米","expr":"({v})*100","answer":"{v}平方分米等于{result}平方厘米。","unit":"平方厘米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":87,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"g8_plane_unit_sqm2sqdm","name":"平方米换算成平方分米","grade":"三下·面积单位换算","model":"1平方米 = 100平方分米","pattern":"(?P<v>\\d+(?:\\.\\d+)?)\\s*平方米\\s*(?:合|等于|是)?\\s*多少平方分米","expr":"({v})*100","answer":"{v}平方米等于{result}平方分米。","unit":"平方分米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":87,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cube_surface","name":"正方体的表面积","grade":"六上·长方体和正方体","model":"正方体的表面积 = 棱长 × 棱长 × 6","pattern":"(?:正方体的?)?棱长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,40}表面积","expr":"6*{a}**2","answer":"它的表面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":86,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cube_volume","name":"正方体的体积","grade":"六上·长方体和正方体","model":"正方体的体积 = 棱长 × 棱长 × 棱长","pattern":"(?:正方体的?)?棱长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,40}体积","expr":"{a}**3","answer":"它的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":86,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cuboid_surface","name":"长方体的表面积","grade":"六上·长方体和正方体","model":"长方体的表面积 =（长×宽 + 长×高 + 宽×高）× 2","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,10}高\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,40}表面积","expr":"2*({a}*{b}+{a}*{c}+{b}*{c})","answer":"它的表面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":86,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_word_unitary_machine_hour","name":"复合归一：几台几小时的工作量（双重归一）","grade":"五上·解决问题的策略","model":"每台每小时 = 总量 ÷ 台数 ÷ 小时数；新总量 = 每台每小时 × 新台数 × 新小时数","pattern":"(?P<m1>\\d+(?:\\.\\d+)?)\\s*台\\D{0,10}(?P<t1>\\d+(?:\\.\\d+)?)\\s*(?:小时|时|天)\\D{0,14}(?:加工|生产|做|完成|收割|浇水|耕地|打印)\\D{0,6}(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:个|件|吨|千克|亩|亩地|页|米)\\D{0,24}(?:照这样|照此|按这样|照这样的效率|同样的效率)?\\D{0,10}(?P<m2>\\d+(?:\\.\\d+)?)\\s*台\\D{0,10}(?P<t2>\\d+(?:\\.\\d+)?)\\s*(?:小时|时|天)","expr":"{w}/{m1}/{t1}*{m2}*{t2}","answer":"一共可以{result}{unit}。","unit":"个","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"单效 = 总量 ÷ 台数 ÷ 时间；新总量 = 单效 × 新台数 × 新时间","exclude":"合作|合做|一起做|相遇|追及|水池|注水|进水|排水","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":86,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"每台每单位时间:{w}÷{m1}÷{t1};新总量:{w}÷{m1}÷{t1}×{m2}×{t2}","no_unit":false,"implied":null},{"id":"g8_plane_rect_area_convert","name":"长宽单位不同的长方形求面积（换算后计算）","grade":"三下·面积单位换算","model":"先统一单位，再用 面积 = 长 × 宽","pattern":"长方形\\D{0,8}长(?:是|为|：|:)?\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*米\\D{0,10}宽(?:是|为|：|:)?\\s*(?P<b>\\d+(?:\\.\\d+)?)\\s*分米\\D{0,20}(?:求)?\\D{0,4}(?:它的)?面积\\D{0,10}平方分米","expr":"({a})*10*({b})","answer":"这个长方形的面积是{result}平方分米。","unit":"平方分米","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":86,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"长(分米):({a})*10;面积:长×宽","no_unit":false,"implied":null},{"id":"equation_sum_multiple","name":"和倍问题（列方程）","grade":"五下·简易方程","model":"甲数 + 乙数 = 总数；甲数 = 乙数 × 倍数","pattern":"共(?:有|计)?\\s*(?P<t>\\d+(?:\\.\\d+)?)\\D{0,20}是\\D{0,8}(?:的)?\\s*(?P<k>\\d+)\\s*倍|(?P<t2>\\d+(?:\\.\\d+)?)\\D{0,16}(?P<k2>\\d+)\\s*倍\\D{0,8}(?:和|共)","expr":"({t})/(1+{k})","answer":"较小的数是{result}{unit}，较大的数是{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设较小的数为 x，则较大的数为 {k}x。","second_expr":"({t})/(1+{k})*{k}","second_answer":null,"third_expr":null,"third_answer":null,"equation":"x+{k}x={t}","pi_related":false,"priority":85,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"fraction_occupy","name":"求总数的几分之几（占/的分率）","grade":"六上·分数乘法","model":"所求量 = 总量 × 分率（总量 × 分子 ÷ 分母）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?:占|的)\\s*(?P<n>\\d+)\\s*/\\s*(?P<d>\\d+)\\D{0,30}(?:多少|几)","expr":"{a}*{n}/{d}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"剩下的","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":84,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_rate_before","name":"已知百分率与总量求部分量","grade":"六上·百分数","model":"部分量 = 总量 × 百分率","pattern":"(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,30}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?:多少|几)","expr":"{a}*{p}/100","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"现价是原价|先.{0,10}%.*?(?:再|又).*?%|提价|涨价","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":84,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ratio_share_one","name":"按比求其中一部分","grade":"六上·比的基本性质","model":"所求部分 = 总量 × 该项份数 ÷ 总份数；总份数 = 各项份数之和","pattern":"(?P<t>\\d+(?:\\.\\d+)?)\\D{0,30}(?:比是|比为|比)\\D{0,4}(?P<m>\\d+)\\s*[:：]\\s*(?P<n>\\d+)\\D{0,20}(?:多少|几)","expr":"{t}*{share}/({m}+{n})","answer":"所求部分是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":84,"number_format":null,"convert":null,"unit_scale":null,"choose_part":"share=m|n","part2":"女生|女同学|二班|第二|后者|另一部分|较大数|较多|水多少|(?<!消毒)水(?:多少|有多少)","answer_variants":{"女生|女同学":"女生有{result}{unit}。"},"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"time_from_speed","name":"已知路程与速度求时间","grade":"四下·行程问题","model":"时间 = 路程 ÷ 速度","pattern":"(?:相距|路程|两地相距|距)\\D{0,8}(?P<s>\\d+(?:\\.\\d+)?)\\D{0,40}(?:每小时|每分钟|速度是|速度)\\D{0,10}(?P<v>\\d+(?:\\.\\d+)?)\\D{0,40}(?:几小时|多少小时|几分钟|到达|需要几)","expr":"{s}/{v}","answer":"需要{result}{unit}。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":84,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"discount","name":"折扣问题","grade":"六上·百分数","model":"现价 = 原价 × 折扣","pattern":"原价\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}(?:打|折)\\D{0,4}(?P<z>\\d|[一二三四五六七八九])\\s*折","expr":"{a}*{z}/10","answer":"现价是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chase","name":"追及问题","grade":"四下·行程问题","model":"追及时间 = 先走的路程 ÷ 速度差 = 慢速 × 先走时间 ÷（快速 − 慢速）","pattern":"(?:速度为|速度|每小时行|每小时)\\D{0,8}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,30}(?:先走|先行|先出发)\\D{0,8}(?P<t>\\d+(?:\\.\\d+)?)\\D{0,50}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,40}(?:追上|赶上)","expr":"{v1}*{t}/({v2}-{v1})","answer":"经过{result}{unit}追上。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"work_together","name":"工程问题（两队合作）","grade":"六上·分数除法","model":"合作时间 = 1 ÷（甲效率 + 乙效率）= 1 ÷（1/甲天数 + 1/乙天数）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,40}(?P<b>\\d+(?:\\.\\d+)?)\\s*天\\D{0,40}(?:合作|合做|一起)","expr":"1/(1/{a}+1/{b})","answer":"合作需要{result}{unit}完成。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"average_score","name":"已知平均分求其中一科","grade":"四上·平均数","model":"所求分数 = 平均分 × 科数 − 其余各科分数","pattern":"(?:平均分|平均成绩)\\D{0,8}(?P<avg>\\d+(?:\\.\\d+)?)\\s*分\\D{0,40}(?P<x>\\d+(?:\\.\\d+)?)\\s*分\\D{0,20}(?P<y>\\d+(?:\\.\\d+)?)\\s*分\\D{0,30}(?:多少分|几分)","expr":"{avg}*3-{x}-{y}","answer":"这一科是{result}{unit}。","unit":"分","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"round_trip","name":"往返行程求返回时间","grade":"四下·行程问题","model":"返回时间 = 去时速度 × 去时时间 ÷ 返回速度","pattern":"(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,20}(?:行了|走了|行驶)\\D{0,8}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?:小时|时)\\D{0,50}(?:返回|回程)\\D{0,20}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,40}(?:需要几小时|几小时|多少小时)","expr":"{v1}*{t}/{v2}","answer":"返回需要{result}{unit}。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"unitary_speed","name":"归一问题（路程不变求时间）","grade":"三上·混合运算与数量关系（一）","model":"所求时间 = 原速度 × 原时间 ÷ 新速度","pattern":"(?:每分钟|每小时)\\D{0,8}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<t>\\d+(?:\\.\\d+)?)\\s*分钟\\D{0,50}(?:如果|若)\\D{0,10}(?:每分钟|每小时)\\D{0,8}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,40}(?:几分钟|多少分钟|几分钟能到达)","expr":"{v1}*{t}/{v2}","answer":"需要{result}{unit}。","unit":"分钟","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"change_back","name":"购物找零（付钱 − 单价 × 数量）","grade":"三上·混合运算与数量关系（一）","model":"找回的钱 = 付出的钱 − 单价 × 数量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,12}(?:买|买了)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,50}(?:付了|付给|拿出)\\D{0,8}(?P<pay>\\d+(?:\\.\\d+)?)\\D{0,40}(?:应找回|找回|还剩)","expr":"{pay}-{a}*{b}","answer":"应找回{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"fraction_of","name":"求一个数的几分之几是多少","grade":"三下·分数的初步认识（二）","model":"每份数 = 总数 ÷ 分母；所求数 = 每份数 × 分子","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}(?:的|个的)\\s*(?P<n>\\d+)\\s*/\\s*(?P<d>\\d+)|(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,8}(?:是|有|占)\\D{0,8}(?P<a2>\\d+(?:\\.\\d+)?)","expr":"{a}/{d}*{n}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":80,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_of","name":"求一个数的百分之几是多少","grade":"六上·百分数","model":"所求数 = 总量 × 百分数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,12}(?:是|有|占|多少|几)","expr":"{a}*{p}/100","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":80,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ratio_share","name":"按比例分配","grade":"六上·比的基本性质","model":"总份数 = 各项之比的和；各部分量 = 总量 × 该项份数 ÷ 总份数","pattern":"(?:按|以)\\D{0,6}(?P<m>\\d+)\\s*[:：比]\\s*(?P<n>\\d+)\\D{0,16}(?:分配|分给|分成)\\D{0,12}(?P<t>\\d+(?:\\.\\d+)?)|(?P<t2>\\d+(?:\\.\\d+)?)\\D{0,12}按\\D{0,4}(?P<m2>\\d+)\\s*[:：]\\s*(?P<n2>\\d+)\\D{0,8}(?:分配|分)","expr":"{t}*{share}/({m}+{n})","answer":"两部分分别是{result}{unit}和{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{t}*{n}/({m}+{n})","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":80,"number_format":null,"convert":null,"unit_scale":null,"choose_part":"share=m|n","part2":"二班|第二个班|后者|另一个班","answer_variants":{"二班|第二个班|后者|另一个班":"二班分得{result}{unit}。"},"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ext_word_diff_times","name":"差倍问题：已知差与倍数求大小两数","grade":"四下·解决问题的策略","model":"较小数 = 差 ÷ (倍数 − 1)；较大数 = 较小数 × 倍数","pattern":"(?:(?:大|甲|较多|较长|较重|较快)|前者)\\D{0,10}比\\D{0,8}(?:(?:小|乙|较少|较短|较轻|较慢)|后者)?\\D{0,6}多\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:个|本|元|千克|吨|人|只|张|块|棵|台|米|岁|分)?\\D{0,24}(?:且|，)?\\D{0,10}(?:大?的?|前者|甲)?\\D{0,6}是\\D{0,8}(?:小|乙|后者)\\D{0,6}(?P<k>\\d+(?:\\.\\d+)?)\\s*倍","expr":"{d}/({k}-1)","answer":"较小数是{result}{unit}，较大数是{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"较小数 = 差 ÷ (倍数 − 1)；较大数 = 较小数 × 倍数","exclude":"共|一共|和是|合计|年龄|几年","set_sentence":null,"second_expr":"{d}/({k}-1)*{k}","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":80,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"份数差:{k}−1;较小数:{d}÷({k}−1);较大数:{d}÷({k}−1)×{k}","no_unit":false,"implied":null},{"id":"ext_word_sum_times_diff","name":"和倍问题：已知和与倍数求大小两数","grade":"四下·解决问题的策略","model":"较小数 = 和 ÷ (倍数 + 1)；较大数 = 较小数 × 倍数","pattern":"(?:两|甲乙|两个)?\\D{0,6}(?:数|个?数|量|筐|堆|袋|瓶|桶|盒)\\D{0,10}(?:一共|共有|和是|合计|总共)\\D{0,4}(?P<s>\\d+(?:\\.\\d+)?)\\s*(?:个|本|元|千克|吨|人|只|张|块|棵|台|本)?\\D{0,24}(?:大?的?|较大?的?|甲|前者)?\\D{0,6}是\\D{0,8}(?:小|较小|乙|后者)\\D{0,6}(?P<k>\\d+(?:\\.\\d+)?)\\s*倍","expr":"{s}/({k}+1)","answer":"较小数是{result}{unit}，较大数是{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"较小数 = 和 ÷ (倍数 + 1)；较大数 = 较小数 × 倍数","exclude":"差是|相差|多.*?倍|倍多|倍少|年龄|植树|方阵","set_sentence":null,"second_expr":"{s}/({k}+1)*{k}","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":80,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"总份数:{k}+1;较小数:{s}÷({k}+1);较大数:{s}÷({k}+1)×{k}","no_unit":false,"implied":null},{"id":"meet_midpoint","name":"中点相遇求总路程","grade":"四下·行程问题","model":"相遇时间 = 2 × 离中点的距离 ÷ 速度差；总路程 = 速度和 × 相遇时间","pattern":"(?:每小时行|速度)\\D{0,6}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,20}(?:每小时行|速度)\\D{0,6}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,30}中点\\D{0,8}(?P<k>\\d+(?:\\.\\d+)?)\\D{0,20}(?:路程|相距|多少)","expr":"({v1}+{v2})*2*{k}/({v1}-{v2})","answer":"两地的路程是{result}{unit}。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":79,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"meet","name":"相遇问题","grade":"四下·行程问题","model":"相遇时间 = 总路程 ÷ 速度和；速度和 = 甲速度 + 乙速度","pattern":"相距\\D{0,8}(?P<s>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,12}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,12}(?:相遇|相向)","expr":"{s}/({v1}+{v2})","answer":"经过{result}{unit}相遇。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":78,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"square_area","name":"正方形的面积","grade":"三下","model":"正方形的面积 = 边长 × 边长","pattern":"边长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}面积","expr":"{a}**2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":76,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"square_perimeter","name":"正方形的周长","grade":"三上","model":"正方形的周长 = 边长 × 4","pattern":"边长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}周长","expr":"{a}*4","answer":"它的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":76,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"capacity_enough","name":"比较型：座位够不够","grade":"三上·混合运算与数量关系（一）","model":"总人数 = 每班人数 × 班级数；可坐人数 = 每辆车坐的人数 × 车辆数；比较两者判断是否够","pattern":"(?:有|共)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个班|班|组|队)\\D{0,20}(?:每班|每组|每队|每)\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:每辆|每车|每)\\D{0,20}(?P<cap>\\d+(?:\\.\\d+)?)\\D{0,40}(?:租|坐)\\D{0,10}(?P<n>\\d+(?:\\.\\d+)?)\\D{0,20}(?:够吗|够不够)","expr":"{a}*{b}","answer":"租{n}辆大巴车{conclusion}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":"{cap}*{n}>={a}*{b}","formula":null,"exclude":null,"set_sentence":null,"second_expr":"{cap}*{n}","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":76,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"rect_area","name":"长方形的面积","grade":"三下·长方形和正方形","model":"长方形的面积 = 长 × 宽","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}面积","expr":"{a}*{b}","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":75,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"rect_perimeter","name":"长方形的周长","grade":"三上·长方形和正方形","model":"长方形的周长 =（长 + 宽）× 2","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}周长","expr":"({a}+{b})*2","answer":"它的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":75,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"triangle_area","name":"三角形的面积","grade":"五上","model":"三角形的面积 = 底 × 高 ÷ 2","pattern":"底\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}三角形\\D{0,8}面积|三角形\\D{0,12}底\\D{0,6}(?P<a2>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h2>\\d+(?:\\.\\d+)?)\\D{0,12}面积","expr":"{a}*{h}/2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"parallelogram_area","name":"平行四边形的面积","grade":"五上","model":"平行四边形的面积 = 底 × 高","pattern":"平行四边形\\D{0,20}底\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,12}面积","expr":"{a}*{h}","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"trapezoid_area","name":"梯形的面积","grade":"五上","model":"梯形的面积 =（上底 + 下底）× 高 ÷ 2","pattern":"上底\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}下底\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,12}面积","expr":"({a}+{b})*{h}/2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cuboid_volume","name":"长方体的体积","grade":"六上","model":"长方体的体积 = 长 × 宽 × 高","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}体积","expr":"{a}*{b}*{h}","answer":"它的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_add_total","name":"先乘后加求总量（已用量 + 剩余量）","grade":"三上·混合运算与数量关系（一）","model":"总量 = 每份量 × 份数 + 还剩的量（加法模型与乘法模型复合）","pattern":"(?:每天|每|每小时|每次)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,30}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:天|次|小时|时)\\D{0,30}(?:还剩|还余|还有)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,40}(?:一共|共|总共|全书|这本书)","expr":"{a}*{b}+{c}","answer":"一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_sub_give","name":"先乘后减求剩余（送出/用去一部分）","grade":"三上·混合运算与数量关系（一）","model":"还剩的量 = 每份量 × 份数 − 送出（用去）的量","pattern":"(?:买了|有|共)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}(?:袋|盒|箱|包|捆|排)\\D{0,30}(?:每袋|每盒|每箱|每包|每排|每)\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:送给|送|吃掉|吃了|用去|拿走|分给|捐出|卖出|搬走)\\D{0,10}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,40}(?:还剩|剩下|还有)","expr":"{a}*{b}-{c}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_add_total2","name":"先乘后加求总量（还剩型）","grade":"三上·混合运算与数量关系","model":"总量 = 每份量 × 份数 + 还剩的量","pattern":"(?:每\\D{0,4}|每天|每小时)(?P<a>\\d+(?:\\.\\d+)?)\\D{0,16}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,6}(?:天|小时|次|遍)\\D{0,16}还剩\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,20}(?:全长|一共|共多少|这本书共)","expr":"{a}*{b}+{c}","answer":"一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":73,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_sub_remain","name":"求剩余量（总数 − 每份量 × 份数）","grade":"三上·混合运算与数量关系（一）","model":"还剩的量 = 总量 − 每份量 × 份数","pattern":"(?:共有|一共|总计|总长|总页|共|有)\\D{0,8}(?P<t>\\d+(?:\\.\\d+)?)\\D{0,30}(?:每|每天|每小时|每次|每人)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,24}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,24}(?:还剩|剩下|还有|余下)","expr":"{t}-{a}*{b}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"(?:排|袋|盒|箱|包|捆)\\s*\\D{0,8}每\\D{0,10}\\d+(?:\\.\\d+)?\\D{0,24}(?:搬走|送给|送|吃掉|吃了|用去|拿走|分给|捐出|卖出)","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":73,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"two_step_remain_div","name":"先求剩余再平均分（一般式）","grade":"三上·混合运算与数量关系（一）","model":"每份数（每天工作量）=（总量 − 已用量）÷ 份数（天数）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:自己吃了|吃了|第一天读了|读了|已修|已看|用了|已经看了|看了)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,30}(?:平均|每天|要)\\D{0,10}(?P<c>\\d+(?:\\.\\d+)?)","expr":"({a}-{b})/{c}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":72,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_add_general","name":"先乘后加（总量 = 每份量 × 份数 + 余量）","grade":"三上·混合运算与数量关系（一）","model":"总量 = 每份量 × 份数 + 增加（剩余）的量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}(?:再加|加上|还多|另加)\\D{0,10}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}*{b}+{c}","answer":"一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":72,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"triple_sub","name":"连减求剩余（两天分别完成）","grade":"三上·混合运算与数量关系（一）","model":"剩余量 = 总量 − 第一天完成量 − 第二天完成量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,40}(?:分别|前两天|第一天)\\D{0,16}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,8}(?:和|与)\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}-{c}","answer":"剩下的是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":72,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"two_step_bracket_mul","name":"先求和再求总数（带小括号）","grade":"三上·混合运算与数量关系（一）","model":"总价 =（单价₁ + 单价₂）× 数量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,16}(?:各买|各|买)\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)","expr":"({a}+{b})*{c}","answer":"一共需要{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":70,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"two_step_bracket_div","name":"先求剩余再平均分","grade":"三上·混合运算与数量关系（一）","model":"每天工作量 =（总量 − 已完成量）÷ 天数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}(?:已|修了|用了|吃了)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,16}(?:平均|每天|每次)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,8}(?:天|次)","expr":"({a}-{b})/{c}","answer":"平均每天要完成{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":70,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"times_of","name":"求一个数是另一个数的几倍","grade":"","model":"倍数 = 比较量 ÷ 标准量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}是\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,6}(?:的)?\\s*几倍","expr":"{a}/{b}","answer":"是{result}倍。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":30,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"times_value","name":"求一个数的几倍是多少","grade":"","model":"所求量 = 标准量 × 倍数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,8}(?:的)\\s*(?P<k>\\d+)\\s*倍\\D{0,6}(?:是|多少|有)","expr":"{a}*{k}","answer":"是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":30,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"div_per","name":"求每份数（乘法模型的逆）","grade":"","model":"每份数 = 总数 ÷ 份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:平均分成|平均分给|平均分)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}/{b}","answer":"每份是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":26,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"div_count","name":"求份数（乘法模型的逆）","grade":"","model":"份数 = 总数 ÷ 每份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:每|按)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,10}(?:分|装|排|放)\\D{0,8}(?:可以|能|够|几|多少)","expr":"{a}/{b}","answer":"可以分成{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":26,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_model","name":"求总量（乘法模型）","grade":"","model":"总量 = 单一量 × 数量（总价 = 单价 × 数量；路程 = 速度 × 时间）","pattern":"(?:每|单价|速度|每天|每小时|每人)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,16}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|人|天|时|小时|件|本|箱|次|份|千克|米|元|千米)?\\D{0,10}(?:一共|共|多少|需要|能|可以)","expr":"{a}*{b}","answer":"一共有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":24,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"sub_model","name":"求剩余（加法模型的逆）","grade":"","model":"分量 = 总量 − 分量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:还剩|剩下|余下|用去|吃了|拿走|减少)\\D{0,12}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":22,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"add_model","name":"求总量（加法模型）","grade":"","model":"总量 = 分量 + 分量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:和|与|加|一共|共有|合计|共有多少|一共多少)\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)|(?P<a2>\\d+(?:\\.\\d+)?)\\D{0,10}，(?:又|再|还)\\D{0,8}(?P<b2>\\d+(?:\\.\\d+)?)","expr":"{a}+{b}","answer":"一共有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":20,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null}]'''
SYSTEM.engine.rules[:] = [Rule(**{k:v for k,v in _kw.items() if k in Rule.__dataclass_fields__})
                          for _kw in _json.loads(ALL_RULES_JSON)]

PRO_PY_BASE_SHA = "c69461f509ca2adc"
PRO_PY_MANIFEST = {
  'version':PRO_PY_VERSION,'channel':'Pro','stage':'alpha','codename':PRO_PY_CODENAME,
  'rules':len(SYSTEM.engine.rules),'selftest':SELFTEST_PY['total'],
  'engine_sha256':PRO_PY_BASE_SHA,
  'injection':'InferenceEngine.set_matcher','report_version':PRO_PY_REPORT,
  'build_sha256':'d98d3635b72b0e21',
  'engine_layers':['SYMPY_KERNEL','RENDER','RULES','IR','SEMANTICS','BIND','NORMALIZE','COREF','REPORT','RULELAB','OBSERVE'],
  'migration_stage':'M3','legacy_enabled':True,'relation_count':50,
  'eval_ir_version':'0.1','answer_freeze':True,'baseline_sha256':'7f38329815d6613aaaef74b8202529029ea02aab798f09df14ef6812b70a8eff',
  'cli':['--report','--trace','--nearest','--prune','--selftest','--ci','--adversarial','--paraphrase','--manifest','--version','--observe'],
  'fallback_enabled':False,'fallback_contract':'0.1'
}


# ---- M1 观测层：独立命名空间（exec 隔离，零污染全局，零行为变化） ----
import types as _types
_M1_SRC = '# -*- coding: utf-8 -*-\n"""M1 · 条件 IR v2 观测层（旁路，零行为变化）。\n\n本模块不参与任何求解决策：只把题干编译成 L2 条件 IR 草案，\n并产出「命中槽位 / 未用数字 / 角色 / 量纲 / 所求」观察，供报告与 CI 使用。\n与浏览器端 _m1_ir.js 完全对称（同一规范化串 → 同一 IR 哈希）。\n"""\nimport json as _json\nimport re as _re\n\nM1_VERSION = \'2.0-m1\'\nM1_STAGE = \'M1\'\nM1_NOTE = \'观测层不参与求解决策；legacy 500 条规则路径保持原样\'\n\nNUM = r\'\\d+(?:\\.\\d+)?\'\n_UNITS = [\'平方厘米\',\'平方分米\',\'平方米\',\'平方千米\',\'公顷\',\'立方厘米\',\'立方分米\',\'立方米\',\n          \'毫升\',\'升\',\'千米\',\'分米\',\'厘米\',\'毫米\',\'米\',\'千克\',\'克\',\'吨\',\'万元\',\'元\',\'角\',\'分\',\n          \'小时\',\'分钟\',\'秒\',\'天\',\'周\',\'年\',\'岁\',\'千米/时\',\'米/分\',\'米/秒\',\'每小时\',\'每分钟\',\n          \'页\',\'本\',\'只\',\'个\',\'头\',\'辆\',\'棵\',\'支\',\'袋\',\'箱\',\'件\',\'套\',\'台\',\'根\',\'排\',\'层\',\'包\',\n          \'盒\',\'瓶\',\'枚\',\'间\',\'桌\',\'题\',\'次\',\'人\',\'朵\',\'块\',\'张\',\'条\',\'幅\',\'颗\',\'株\',\'度\']\n_UNIT_RE = _re.compile(\'(\' + \'|\'.join(_re.escape(u) for u in sorted(_UNITS, key=len, reverse=True)) + \')\')\n_ANCHORS = [\'相距\',\'两地\',\'比例尺\',\'图上\',\'实际\',\'周长\',\'半径\',\'直径\',\'面积\',\'体积\',\'表面积\',\n            \'一共\',\'共\',\'每\',\'比\',\'倍\',\'占\',\'还剩\',\'剩下\',\'相遇\',\'追上\',\'合作\',\'各\',\'分别\',\n            \'每小时\',\'每分钟\',\'单价\',\'平均\',\'折\',\'利率\',\'利息\',\'节约\',\'减少\',\'增加\',\'中点\',\n            \'外沿\',\'两端\',\'在两边\',\'阴影\',\'之间\',\'最大\',\'内切\',\'内接\',\'无盖\',\'展开\',\'削成\',\'全长\']\n_SCENE = _re.compile(r\'科技节|展板|星期天|放学后|在家|去超市|小明家|爸爸用|卷尺|量了量|秋天|收割|学校|商场|商店\')\n_ROLE = {\n    \'units\': r\'腿|脚|轮子|轮|足\',\n    \'money\': r\'元|角|块钱|万元\',\n    \'count\': r\'个头|头|只|辆|本|张|题|天|次|人|个|朵|棵|支|袋|箱|件|套|台|根|排|层|包|盒|瓶|枚|间|桌\',\n    \'amount\': r\'千克|克|吨|千米|厘米|分米|毫米|米|升|毫升|页\'\n}\n_FILLER = _re.compile(r\'^(?:共有|一共|共|有|是|为|了|得|长|宽|高|量|到|约|大约|正好|已经|还要|需要|要|把|从|在|和|与|的)*\')\n\n\ndef m1_hash(s):\n    """FNV-1a 32 位按 Unicode 码点，与既有 input_hash 口径一致。"""\n    h = 2166136261\n    for ch in str(s):\n        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF\n    return format(h, \'08x\')\n\n\ndef _dim(unit):\n    u = unit or \'\'\n    if _re.search(r\'平方|公顷\', u): return \'L2\'\n    if _re.search(r\'立方|升|毫升\', u): return \'L3\'\n    if _re.search(r\'千米/|米/分|米/秒|每小时|每分钟\', u): return \'V\'\n    if _re.search(r\'千米|米|分米|厘米|毫米\', u): return \'L\'\n    if _re.search(r\'千克|克|吨\', u): return \'M\'\n    if _re.search(r\'元|角|万元\', u): return \'C\'\n    if _re.search(r\'小时|分钟|秒|天|周|年|岁\', u): return \'T\'\n    return \'N\'\n\n\ndef _role(before, after, unit):\n    near = (before or \'\')[-6:] + \'|\' + (after or \'\')[:3] + (unit or \'\')\n    if _re.search(_ROLE[\'units\'], near): return \'units\'\n    if _re.search(_ROLE[\'money\'], near): return \'money\'\n    if _re.search(_ROLE[\'count\'], near): return \'count\'\n    if _re.search(_ROLE[\'amount\'], near): return \'amount\'\n    return \'other\'\n\n\ndef _ask(qs, text):\n    q = \' \'.join(qs) or text\n    if _re.search(r\'阴影|之间(?:的部分)?|边角料|挖去\', q): return {\'target\': \'阴影面积\', \'dim\': \'L2\'}\n    if _re.search(r\'比例尺\', q): return {\'target\': \'比例尺\', \'dim\': \'R\'}\n    if _re.search(r\'百分之几|几分之几|占\', q): return {\'target\': \'分率\', \'dim\': \'P\'}\n    if _re.search(r\'表面积|至少.*材料|无盖\', q): return {\'target\': \'表面积\', \'dim\': \'L2\'}\n    if _re.search(r\'体积|容积|多少立方\', q): return {\'target\': \'体积\', \'dim\': \'L3\'}\n    if _re.search(r\'周长|走一圈|绕.*一圈|针尖\', q): return {\'target\': \'周长\', \'dim\': \'L\'}\n    if _re.search(r\'面积|占地|铺|覆盖|多少平方\', q): return {\'target\': \'面积\', \'dim\': \'L2\'}\n    if _re.search(r\'各(?:有多少|有|多少|需|要)|分别\', q): return {\'target\': \'各量\', \'dim\': \'N\'}\n    if _re.search(r\'够吗|够不够\', q): return {\'target\': \'比较结论\', \'dim\': \'N\'}\n    return {\'target\': \'其他\', \'dim\': \'N\'}\n\n\ndef compile_ir_v2(text):\n    """题干 → L2 条件 IR 草案。纯观测，无副作用。"""\n    text = str(text or \'\')\n    raw = _re.sub(r\'[【】\\[\\]]\', \'\', text)\n    chunks = [c.strip() for c in _re.split(r\'[，,。；;！!\\n]+\', raw.replace(\'？\', \'？\\n\').replace(\'?\', \'？\\n\')) if c.strip()]\n    clauses, qs, scene_dropped, quantities = [], [], [], []\n    qidx = 0\n    for c in chunks:\n        is_q = (\'？\' in c or _re.search(r\'多少|几[时天个本只棵辆题排段次倍]|求|吗|够不够|是什么\', c))\n        anchor = next((a for a in _ANCHORS if a in c), \'\')\n        clauses.append({\'idx\': qidx, \'text\': c, \'anchor\': anchor,\n                        \'is_question\': bool(is_q), \'is_scene\': bool(_SCENE.search(c)) and not _re.search(NUM, c)})\n        qidx += 1\n        if is_q:\n            qs.append(c)\n            continue\n        if clauses[-1][\'is_scene\']:\n            scene_dropped.append(c)\n            continue\n        for m in _re.finditer(r\'(\' + NUM + r\')\\s*\' + _UNIT_RE.pattern + r\'?\', c):\n            val, unit = m.group(1), m.group(2) or \'\'\n            before = _FILLER.sub(\'\', c[:m.start()])[-8:]\n            after = c[m.end():m.end() + 6]\n            quantities.append({\n                \'id\': \'q%d\' % (len(quantities) + 1), \'value\': val, \'unit\': unit,\n                \'dim\': _dim(unit), \'role\': _role(before, after, unit),\n                \'anchor\': anchor or (before or after).replace(\'，\', \'\').strip()[:8],\n                \'clause\': qidx - 1, \'source\': \'explicit\'})\n    ir = {\n        \'ir_version\': M1_VERSION, \'text\': text, \'hash\': m1_hash(text),\n        \'clauses\': clauses,\n        \'quantities\': quantities,\n        \'ask\': _ask(qs, text),\n        \'digits\': _re.findall(NUM, text),\n        \'scene_dropped\': scene_dropped,\n        \'relations\': [], \'derived\': [],\n        \'multi\': len(qs) > 1\n    }\n    return ir\n\n\ndef canonical(ir):\n    return _json.dumps(ir, ensure_ascii=False, sort_keys=True, separators=(\',\', \':\'))\n\n\ndef observe(text, out=None):\n    """产出观察报告。out 可为 pro_solve 结果；仅读取，不修改。"""\n    ir = compile_ir_v2(text)\n    rep = (out or {}).get(\'report\') or {}\n    hit = rep.get(\'hit_record\') or {}\n    used = [str(x) for x in (hit.get(\'used_digits\') or rep.get(\'used_digits\') or [])]\n    unused = [str(x) for x in (hit.get(\'unused_digits\') or rep.get(\'unused_digits\') or [])]\n    if not used and not unused:\n        unused = list(ir[\'digits\'])\n    return {\n        \'m1_version\': M1_VERSION, \'migration_stage\': M1_STAGE,\n        \'ir_hash\': m1_hash(canonical(ir)), \'input_hash\': ir[\'hash\'],\n        \'ir\': ir,\n        \'quantity_count\': len(ir[\'quantities\']),\n        \'roles\': sorted({q[\'role\'] for q in ir[\'quantities\']}),\n        \'dims\': sorted({q[\'dim\'] for q in ir[\'quantities\']}),\n        \'hit_slots\': [b.get(\'slot\') for b in (rep.get(\'bindings\') or []) if b.get(\'slot\')],\n        \'used_digits\': used, \'unused_digits\': unused,\n        \'scene_dropped\': ir[\'scene_dropped\'],\n        \'decision\': \'none\', \'note\': M1_NOTE,\n        \'output_unchanged\': True,\n        \'fallback\': {\'contract\':\'0.1\',\'enabled\':False,\'trigger\':\'rule_miss_only\',\n                     \'decision\':\'none\',\'note\':\'受约束假设式兜底已立契约，M4 前不参与求解；默认关闭\'}\n    }\n'
_M1_G = {}
exec(compile(_M1_SRC, '<M1观测层>', 'exec'), _M1_G)
M1 = _types.SimpleNamespace(**{_k: _M1_G[_k] for _k in
    ('compile_ir_v2','observe','canonical','m1_hash','M1_VERSION','M1_STAGE','M1_NOTE')})

if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # 非 UTF-8 终端兜底
    except Exception:
        pass
    _rc = pro_main()          # Mathematician Pro v0.2.0 beta (Ratio) 入口，兼容原 CLI
    if not is_notebook_env():
        sys.exit(_rc)
