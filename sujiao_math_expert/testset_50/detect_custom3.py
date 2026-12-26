# -*- coding: utf-8 -*-
"""31 道第三轮自定义应用题检测（解比例与特殊排版专题，可复现回归）。"""
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from math_expert import solve, SYSTEM  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from detect import num_equal, check_norms  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def check_proportion_layout(text):
    """解比例排版 Lint：对应研读笔记第二章的规范要点。"""
    bad = []
    if "解：" not in text:
        bad.append("漏写「解：」")
    body = text.split("【解】")[-1].split("答：")[0]
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if not any("∶" in ln for ln in lines):
        bad.append("比例式未用居中比号∶")
    prod = [ln for ln in lines if " = " in ln and "×" in ln and "x" in ln.split("=")[0]]
    if not prod:
        bad.append("缺「乘积相等」行或含 x 项未写在等号左边")
    if not any(ln.startswith("x") and "÷" in ln for ln in lines):
        bad.append("解方程跳步（缺 x=…÷… 一行）")
    if not [ln for ln in lines if re.fullmatch(r"x\s*=\s*[\d./πa-z]+", ln)]:
        bad.append("缺 x=值 行")
    if "代入原比例" not in text:
        bad.append("缺代入检验")
    return bad


def main():
    data = json.load(open(os.path.join(HERE, "custom_cases_r3.json"), encoding="utf-8"))
    recs = []
    for q in data["questions"]:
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
            verdict = "NORM" if issues else "PASS"
        recs.append({"id": q["id"], "rule": r.get("rule"), "result": got,
                     "expect": q["expect"], "verdict": verdict, "issues": issues})
    c = Counter(r["verdict"] for r in recs)
    print(f"[第三轮自定义题检测] 规则 {len(SYSTEM.kb)} 条 | {len(recs)} 题 | "
          f"PASS {c['PASS']} / NORM {c['NORM']} / WRONG {c['WRONG']} / MISS {c['MISS']}")
    for r in recs:
        if r["verdict"] != "PASS":
            print(f"  #{r['id']:02d} {r['verdict']} rule={r['rule']} "
                  f"expect={r['expect']} got={r['result']} {';'.join(r['issues'])}")
    return 0 if c["PASS"] == len(recs) else 1


if __name__ == "__main__":
    sys.exit(main())
