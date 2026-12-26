# -*- coding: utf-8 -*-
"""32 道自定义应用题检测（第二轮找 bug 的可复现回归）。"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from math_expert import solve, SYSTEM  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from detect import num_equal, check_norms  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    data = json.load(open(os.path.join(HERE, "custom_cases.json"), encoding="utf-8"))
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
            verdict = "NORM" if issues else "PASS"
        recs.append({"id": q["id"], "rule": r.get("rule"), "result": got,
                     "expect": q["expect"], "verdict": verdict, "issues": issues})
    c = Counter(r["verdict"] for r in recs)
    print(f"[自定义题检测] 规则 {len(SYSTEM.kb)} 条 | {len(recs)} 题 | "
          f"PASS {c['PASS']} / NORM {c['NORM']} / WRONG {c['WRONG']} / MISS {c['MISS']}")
    for r in recs:
        if r["verdict"] != "PASS":
            print(f"  #{r['id']:02d} {r['verdict']} rule={r['rule']} "
                  f"expect={r['expect']} got={r['result']} {';'.join(r['issues'])}")
    return 0 if c["PASS"] == len(recs) else 1


if __name__ == "__main__":
    sys.exit(main())
