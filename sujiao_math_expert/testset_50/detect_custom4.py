# -*- coding: utf-8 -*-
"""24 道分小问式答题检测（第四轮，可复现回归）。"""
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from math_expert import solve, SYSTEM, NUM, split_subquestions, strip_scene  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from detect import num_equal, check_norms  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def check_multi_layout(text, labels, units=None):
    bad = []
    ans = [l for l in text.splitlines() if l.startswith("答：")]
    if len(ans) != 1:
        bad.append(f"应有且仅有 1 行汇总答句，实得 {len(ans)}")
    elif not ans[0].endswith("。"):
        bad.append("答句未以句号收尾")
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


def main():
    data = json.load(open(os.path.join(HERE, "custom_cases_r4.json"), encoding="utf-8"))
    recs = []
    for q in data["questions"]:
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
                    issues.append(f"第{i+1}问应{exps[i]}，得{got}")
        issues += check_multi_layout(r["text"], labels)
        recs.append({"id": q["id"], "expect": q["expect"], "got": r.get("result"),
                     "verdict": "PASS" if not issues else "FAIL", "issues": issues})
    c = Counter(r["verdict"] for r in recs)
    print(f"[分小问检测] 规则 {len(SYSTEM.kb)} 条 | {len(recs)} 题 | "
          f"PASS {c['PASS']} / FAIL {c['FAIL']}")
    for r in recs:
        if r["verdict"] != "PASS":
            print(f"  #{r['id']:02d} 应{r['expect']} 得{r['got']} {';'.join(r['issues'])}")
    return 0 if c["PASS"] == len(recs) else 1


if __name__ == "__main__":
    sys.exit(main())
