# -*- coding: utf-8 -*-
"""给单文件 Python 基座 专家系统_单文件版.py 注入守卫 C/D（与 math_expert.py 对称、幂等）。"""
P = '/data/workspace/专家系统_单文件版.py'
s = open(P, encoding='utf-8').read()
if 'ASK_RULES_V2_INSERTED' in s:
    print('已注入，跳过')
else:
    anchor = "ASK_RULES = [\n"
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
    s = s.replace(anchor, ins, 1)
    a = '    "sketch_chart_sum": "total",\n}'
    assert a in s
    b = '''    "sketch_chart_sum": "total",
    # 守卫 C 追加登记：result 实际代表什么
    "sum_diff": "larger", "chicken_rabbit_v2": "rabbit_count",
    "chicken_rabbit_v3": "rabbit_count", "chicken_rabbit_foot_diff": "rabbit_count",
    "mix_implied_units": "rabbit_count", "work_together": "days",
    "ext_frac_rate_germ": "rate", "mul_sub_remain": "remain",
    "g2_mul_per_car": "car_fraction", "ext_word_unitary_total": "unitary",
}'''
    s = s.replace(a, b, 1)
    a = '            "weight", "interest"}'
    assert a in s
    b = '''            "weight", "interest", "sum_two", "now_price", "per_day_fraction",
            "ceil_box", "car_count", "chicken_count", "rabbit_count", "days",
            "car_fraction", "unitary", "remain", "larger", "smaller"}'''
    s = s.replace(a, b, 1)
    d = '''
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
    a = "class InferenceEngine:"
    assert a in s
    s = s.replace(a, d + a, 1)
    a = "        return Solution(text, rule, slots, expr_out, raw_expr, result, result2, unit, pp,"
    assert a in s
    b = """        ok_pl, why_pl = plausible_result(rule, text, result, numeric)
        if not ok_pl:
            return None
        return Solution(text, rule, slots, expr_out, raw_expr, result, result2, unit, pp,"""
    s = s.replace(a, b, 1)
    open(P, 'w', encoding='utf-8').write(s)
    print('单文件 Python 基座：守卫 C/D 已注入')
