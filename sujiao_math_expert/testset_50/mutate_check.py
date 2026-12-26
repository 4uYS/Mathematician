# -*- coding: utf-8 -*-
"""数字扰动鲁棒性检测：把题干中的整数全部 +1，检验算法是否真的按题干数量建模。

验证三件事：
  1) 扰动后仍能命中规则、答句与书写规范完整、π 策略不变
  2) 结果随题干数字改变（不是把答案写死）
  3) 抽取的槽位代入该规则的计算式后，与系统给出的结果一致（渲染链路一致）
另外对 13 道代表题给出人工独立核算的期望值，做不依赖系统的校验。
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from math_expert import solve, SYSTEM, fmt, to_number  # noqa: E402
from detect import to_sym, num_equal, check_norms  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NUMRE = r"\d+(?:\.\d+)?"

# 代表题：扰动后人工独立核算的应得结果（不依赖系统规则）
HAND = {
    1: "8π",           # 半径 4 → 2π×4
    2: "25π",          # 半径 5 → π×5²
    6: "39π",          # 半径5、宽3 → π((5+3)²−5²)
    8: "4π+8",         # 半圆半径4 → π×4+2×4
    11: "208π",        # r8 h5 → 2π×8×5+2π×8²
    14: "34.54",       # 直径11 → 3.14×11
    19: "16.8",        # 21升的4/5
    27: "960.96",      # 1001个、合格率96%
    28: "183/7",       # 61本按3:4，第一部分 61×3÷7
    44: "460",         # (57+35)×5
    47: "469",         # 24×7+301
    50: "386",         # 951−246−319
    36: "678.2222222222",  # (59+50)×2×28÷(59−50)，近似比对
}


def mutate(text):
    """题干整数 +1；小数（如 π取3.14）保持不变，以免破坏题目给定的近似要求。"""
    def repl(m):
        s = m.group(0)
        return str(int(s) + 1) if "." not in s else s
    return re.sub(NUMRE, repl, text)


def main():
    with open(os.path.join(HERE, "questions.json"), encoding="utf-8") as f:
        qs = json.load(f)["questions"]
    with open(os.path.join(HERE, "detail.json"), encoding="utf-8") as f:
        base = {r["id"]: r for r in json.load(f)["records"]}
    pri = {r.id: r for r in SYSTEM.kb}

    rows, fails = [], []
    for q in qs:
        q2 = mutate(q["question"])
        r = solve(q2)
        b = base[q["id"]]
        rec = {"id": q["id"], "question2": q2, "rule": r.get("rule"),
               "result": r.get("result"), "base": b["result"],
               "expect": HAND.get(q["id"]), "ok": True, "issues": []}

        if not r["ok"]:
            rec["issues"].append("扰动后未覆盖")
        else:
            if r["result"] == b["result"]:
                rec["issues"].append("结果未随题干数字改变")
            norms = check_norms(r["text"], q["unit"])
            rec["issues"] += ["规范:" + x for x in norms]
            if q["circle"] and r["pi_keep"] != b["pi_keep"]:
                rec["issues"].append("π策略发生变化")
            # 链路一致：用命中规则的槽位与计算式独立代入
            rule = pri.get(r["rule"])
            if rule:
                sol = SYSTEM.engine.match(q2)
                slots = sol[1]
                vals = SYSTEM.engine.derive_vals(rule, slots, q2)[0]
                try:
                    import sympy as sp
                    e = sp.sympify(rule.expr.format(**vals), locals={"pi": sp.pi})
                    e = r["pi_keep"] and sp.simplify(e) or sp.simplify(
                        e.subs(sp.pi, sp.Float(3.14)))
                    if not num_equal(r["result"], fmt(e)):
                        rec["issues"].append("抽取槽位与结果不一致")
                except Exception as ex:
                    rec["issues"].append(f"链路校验异常:{ex}")
            # 代表题：人工独立期望
            if q["id"] in HAND and not num_equal(r["result"], HAND[q["id"]]):
                rec["issues"].append(f"独立核算不符(应得{HAND[q['id']]})")
        if rec["issues"]:
            rec["ok"] = False
            fails.append(rec)
        rows.append(rec)

    ok = len(rows) - len(fails)
    lines = [
        "# 数字扰动鲁棒性检测报告", "",
        f"方法：题干中所有整数 +1（小数如 3.14 不变），共 {len(rows)} 道变式题。", "",
        f"**通过 {ok}/{len(rows)}（{ok/len(rows):.0%}）**，其中 {len(HAND)} 道另做人工独立核算。", "",
        "验证项：命中规则 / 结果随数字变化 / 抽取槽位与结果一致 / 答句与书写规范 / π策略稳定。", "",
        "| 题号 | 扰动后题目 | 规则 | 结果 | 原结果 | 独立期望 | 判定 |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        q = r["question2"]
        if len(q) > 30:
            q = q[:29] + "…"
        lines.append(f"| {r['id']} | {q} | {r['rule'] or '—'} | {r['result'] or '—'} | "
                     f"{r['base'] or '—'} | {r['expect'] or '—'} | "
                     f"{'PASS' if r['ok'] else '；'.join(r['issues'])} |")
    if fails:
        lines += ["", "## 未通过明细", ""]
        for r in fails:
            lines.append(f"- #{r['id']} {r['question2']} → {'；'.join(r['issues'])}")
    with open(os.path.join(HERE, "mutate_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"扰动检测：{ok}/{len(rows)} 通过（含 {len(HAND)} 道人工独立核算）")
    for r in fails:
        print(f"  #{r['id']:02d} {'；'.join(r['issues'])}")
    print("报告：", os.path.join(HERE, "mutate_report.md"))


if __name__ == "__main__":
    main()
