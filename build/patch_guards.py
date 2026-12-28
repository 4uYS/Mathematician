# -*- coding: utf-8 -*-
"""架构级补丁：守卫 C（所求语义词表）+ 守卫 D（小学结果合理性），两端基座同步、幂等。

背景：千道独立编题测出 259 处错答，全部是「规则命中但所答非所问 / 结果不合小学口径」，
不是缺规则。补规则只会继续膨胀，因此加两道通用布尔守卫：
  C · ASK_RULES/ASK_TAG 扩充 + ask_compatible kind 集合扩充 → 所求语义不一致直接拒绝
  D · 结果合理性（负数剩余、非整数车辆/箱数、百分率 >100）→ 拒绝，宁可「暂未覆盖」
"""
import re, sys

JS='/data/workspace/web_build_pro/_engine_base_v2.js'
PY='/data/workspace/sujiao_math_expert/math_expert.py'

# ---------------------------------------------------------------- JS
s=open(JS,encoding='utf-8').read()
if 'ASK_RULES_V2_INSERTED' not in s:
    anchor="const ASK_RULES = [\n"
    assert anchor in s
    ins = """const ASK_RULES = [
  /* ASK_RULES_V2_INSERTED · 守卫 C：所求语义细颗粒识别（千道独立题回归） */
  ['sum_two', /甲乙两数的和|两数的和是多少|两个数的和是多少|两数和是多少/],
  ['now_price', /现价多少|现价是|降价.*现价|涨价.*现价|折后.*多少元/],
  ['per_day_fraction', /每天完成几分之几|每天完成这项工程的几分之几/],
  ['ceil_box', /至少需要(?:几个|多少)(?:箱子|箱|盒|袋|辆|辆车|车|个箱子)|至少需要几箱/],
  ['car_count', /需要(?:几|多少)(?:辆车|辆|车)/],
  ['chicken_count', /鸡有多少只|鸡有几只/],
  ['rabbit_count', /兔有多少只|兔有几只/],
  ['smaller', /较小数是多少|较小的数是多少/],
  ['larger', /较大数是多少|较大的数是多少/],
"""
    s=s.replace(anchor,ins,1)
    # ASK_TAG 追加
    a="  cone_weight_from_C:'weight'\n};"
    assert a in s
    b="""  cone_weight_from_C:'weight',
  /* 守卫 C 追加登记：result 实际代表什么 */
  sum_diff:'larger', chicken_rabbit_v2:'rabbit_count', chicken_rabbit_v3:'rabbit_count',
  chicken_rabbit_foot_diff:'rabbit_count', mix_implied_units:'rabbit_count',
  work_together:'days', ext_frac_rate_germ:'rate', mul_sub_remain:'remain',
  g2_mul_per_car:'car_fraction', ext_word_unitary_total:'unitary'
};"""
    s=s.replace(a,b,1)
    # ask_compatible kind 集合扩充
    a2="""    'rate','fraction','scale','actual','map_dist','model_len','both_parts','first_part',
    'weight','interest']);"""
    b2="""    'rate','fraction','scale','actual','map_dist','model_len','both_parts','first_part',
    'weight','interest','sum_two','now_price','per_day_fraction','ceil_box','car_count',
    'chicken_count','rabbit_count','days','car_fraction','unitary','remain','larger','smaller']);"""
    assert a2 in s; s=s.replace(a2,b2,1)
    # 守卫 D 函数 + engineSolve 调用
    d_fn = """
/* GUARD_D_INSERTED · 小学结果合理性守卫（通用布尔判定，不针对具体题目） */
function plausibleResult(rule, s, text) {
  const t = String(text || '');
  const q = t.split(/[？?。！!]/).filter(Boolean).pop() || t;
  const r = String(s.result == null ? '' : s.result).trim();
  if (/^[-−]/.test(r) && !/(相差|减少|降低|下降|亏|零下|温度|海拔|负数)/.test(t))
    return {ok:false, why:'结果为负数，小学应用题不合理'};
  if (/(至少需要(?:几个|多少)(?:箱|盒|袋|辆|车|个)|需要(?:几|多少)(?:辆车|辆|箱|个|盒|袋|只|人))/.test(q)
      && !/^\\d+$/.test(r))
    return {ok:false, why:'所求为离散数量，结果应为正整数'};
  if (/(率是多少|百分之几)/.test(q) && /^[\\d.]+$/.test(r) && parseFloat(r) > 100.0000001)
    return {ok:false, why:'百分率不能超过 100%'};
  return {ok:true};
}
"""
    a3="const matchRuleWithTraceCore = function (text) {"
    assert a3 in s; s=s.replace(a3,d_fn+"\n"+a3,1)
    a4="""  return { problem: text, rule, slots, vals, ast, val, result, result2, result3, unit, policy,
           numeric, dec, prop, conclusion, compareText, trace, conv };"""
    b4="""  const pl = plausibleResult(rule, {result, numeric}, text);
  if (!pl.ok) { trace.push({id:rule.id,status:'implausible',why:pl.why}); return null; }
  return { problem: text, rule, slots, vals, ast, val, result, result2, result3, unit, policy,
           numeric, dec, prop, conclusion, compareText, trace, conv };"""
    assert a4 in s; s=s.replace(a4,b4,1)
    open(JS,'w',encoding='utf-8').write(s)
    print('JS 基座：守卫 C/D 已注入')
else: print('JS 基座：已注入，跳过')

# ---------------------------------------------------------------- Python
s=open(PY,encoding='utf-8').read()
if 'ASK_RULES_V2_INSERTED' not in s:
    anchor="ASK_RULES = [\n"
    assert anchor in s
    ins = """ASK_RULES = [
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
"""
    s=s.replace(anchor,ins,1)
    a='    "sketch_chart_sum": "total",\n}'
    assert a in s
    b='''    "sketch_chart_sum": "total",
    # 守卫 C 追加登记：result 实际代表什么
    "sum_diff": "larger", "chicken_rabbit_v2": "rabbit_count",
    "chicken_rabbit_v3": "rabbit_count", "chicken_rabbit_foot_diff": "rabbit_count",
    "mix_implied_units": "rabbit_count", "work_together": "days",
    "ext_frac_rate_germ": "rate", "mul_sub_remain": "remain",
    "g2_mul_per_car": "car_fraction", "ext_word_unitary_total": "unitary",
}'''
    s=s.replace(a,b,1)
    # ask_compatible kind 集合
    print('PY ask_compatible 片段:', s[s.find('def ask_compatible'):s.find('def ask_compatible')+900])
    # 守卫 D 函数（模块级，放在 InferenceEngine 类之前）
    d_fn = '''
# GUARD_D_INSERTED · 小学结果合理性守卫（通用布尔判定，不针对具体题目）
def plausible_result(rule, text, result, numeric=None):
    t = str(text or "")
    parts = [x for x in re.split(r"[？?。！!]", t) if x]
    q = parts[-1] if parts else t
    r = str(result if result is not None else "").strip()
    if r.startswith(("-", "\\u2212")) and not re.search(r"相差|减少|降低|下降|亏|零下|温度|海拔|负数", t):
        return False, "结果为负数，小学应用题不合理"
    if re.search(r"至少需要(?:几个|多少)(?:箱|盒|袋|辆|车|个)|需要(?:几|多少)(?:辆车|辆|箱|个|盒|袋|只|人)", q) \\
            and not re.fullmatch(r"\\d+", r):
        return False, "所求为离散数量，结果应为正整数"
    if re.search(r"率是多少|百分之几", q) and re.fullmatch(r"[\\d.]+", r) and float(r) > 100.0000001:
        return False, "百分率不能超过 100%"
    return True, ""

'''
    a2="class InferenceEngine:"
    assert a2 in s; s=s.replace(a2,d_fn+a2,1)
    a3="""        return Solution(text, rule, slots, expr_out, raw_expr, result, result2, unit, pp,"""
    b3="""        ok_pl, why_pl = plausible_result(rule, text, result, numeric)
        if not ok_pl:
            return None
        return Solution(text, rule, slots, expr_out, raw_expr, result, result2, unit, pp,"""
    assert a3 in s; s=s.replace(a3,b3,1)
    open(PY,'w',encoding='utf-8').write(s)
    print('PY 基座：守卫 C/D 已注入')
else: print('PY 基座：已注入，跳过')
