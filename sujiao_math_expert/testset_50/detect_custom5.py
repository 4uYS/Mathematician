# -*- coding: utf-8 -*-
"""22 道第五轮风险清单针对性检测（可复现回归）。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from math_expert import solve, SYSTEM  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from detect import num_equal  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    data = json.load(open(os.path.join(HERE, "custom_cases_r5.json"), encoding="utf-8"))
    bad = 0
    for q in data["questions"]:
        r = solve(q["question"])
        issues = []
        exp = q["expect"]
        if exp == "None":
            if r.get("ok"): issues.append("应诚实拒绝，却给出解答")
        elif q["multi"]:
            got = str(r.get("result") or "")
            subs = r.get("subquestions", [])
            if len(got.split("|")) != len(exp.split("|")) or len(subs) != len(exp.split("|")):
                issues.append(f"拆问数不符：{got}")
            else:
                for i, (a, b) in enumerate(zip(got.split("|"), exp.split("|"))):
                    if not num_equal(a.replace("÷π", "/pi"), b): issues.append(f"第{i+1}问应{b}得{a}")
        elif not num_equal(str(r.get("result")).replace("÷π", "/pi"), exp):
            issues.append(f"应{exp}得{r.get('result')}")
        ans = r.get("answer") or ""
        for w in q["must"]:
            if w not in ans: issues.append(f"答句缺「{w}」")
        for w in q["forbid"]:
            if w in ans: issues.append(f"答句不该出现「{w}」")
        # 书写规范与 π 策略
        t = r.get("text", "")
        if exp != "None" and r.get("ok"):
            for sec in ("【数量关系式】", "【解】", "【验算】"):
                if t.count(sec) < (len(exp.split("|")) if q["multi"] else 1):
                    issues.append(f"缺{sec}")
        if issues:
            bad += 1
            print(f"  #{q['id']:02d} {q['category']} | {';'.join(issues)} | ans={ans}")
    print(f"[第五轮针对性检测] 规则 {len(SYSTEM.kb)} 条 | {len(data['questions'])} 题 | "
          f"PASS {len(data['questions']) - bad} / FAIL {bad}")
    return 0 if bad == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
