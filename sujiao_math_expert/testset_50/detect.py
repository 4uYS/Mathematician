# -*- coding: utf-8 -*-
"""用 50 道网络来源应用题检测专家系统算法。

用法： python detect.py [--tag 基线|复测] [--out 报告路径]
输出：控制台摘要 + JSON 明细 + Markdown 报告。
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from math_expert import solve, SYSTEM  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def to_sym(s):
    """把结果字符串转成可比较的 sympy 数（π 转 pi）。"""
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


def check_norms(text, unit):
    """返回书写规范检查未通过项。"""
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
        rec["verdict"] = "MISS"      # 未覆盖（诚实拒绝）
        rec["issues"] = []
        return rec

    # 数值正确性：第一量用 result 比对；多量题答句须包含全部期望值
    ok_num = num_equal(r["result"], parts[0])
    if len(parts) > 1:
        ans = r.get("answer") or ""
        for p in parts[1:]:
            pv = to_sym(p)
            if pv is None or str(float(pv)).rstrip("0").rstrip(".") not in ans.replace("−", "-"):
                # 整数/分数按字面出现判断
                if num_str(pv) not in ans:
                    ok_num = False
    rec["ok_num"] = ok_num

    # π 策略正确性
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
        rec["verdict"] = "WRONG"     # 命中规则但答案错误（最危险）
    elif pi_issue or norms:
        rec["verdict"] = "NORM"
    else:
        rec["verdict"] = "PASS"
    rec["issues"] = pi_issue + norms
    return rec


def num_str(v):
    import sympy as sp
    if v is None:
        return ""
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(f)
    except Exception:
        return str(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="基线")
    ap.add_argument("--out", default=os.path.join(HERE, "report.md"))
    ap.add_argument("--json", default=os.path.join(HERE, "detail.json"))
    args = ap.parse_args()

    with open(os.path.join(HERE, "questions.json"), encoding="utf-8") as f:
        data = json.load(f)
    qs = data["questions"]
    recs = [evaluate(q) for q in qs]

    from collections import Counter, defaultdict
    c = Counter(r["verdict"] for r in recs)
    order = ["PASS", "NORM", "WRONG", "MISS"]
    total = len(recs)
    covered = total - c["MISS"]
    correct = c["PASS"] + c["NORM"]

    lines = [
        f"# 50 道应用题算法检测报告（{args.tag}）", "",
        f"知识库规则数：{len(SYSTEM.kb)}　题量：{total}", "",
        "| 判定 | 题数 | 占比 | 含义 |", "|---|---|---|---|",
    ]
    meaning = {"PASS": "命中且答案正确、书写规范、π策略正确",
               "NORM": "答案正确但书写规范或π策略有问题",
               "WRONG": "命中规则但答案错误（错配，最危险）",
               "MISS": "未覆盖，系统诚实给出思路提示"}
    for k in order:
        lines.append(f"| {k} | {c[k]} | {c[k]/total:.0%} | {meaning[k]} |")
    lines += ["",
              f"- **规则覆盖率**：{covered}/{total} = {covered/total:.0%}",
              f"- **覆盖题答案正确率**：{correct}/{covered} = {correct/covered:.0%}" if covered else "",
              f"- **错配数（错误解答被输出）**：{c['WRONG']}", "",
              "## 按题型统计", "", "| 题型 | 题数 | PASS | NORM | WRONG | MISS |", "|---|---|---|---|---|---|"]
    cat = defaultdict(Counter)
    for r in recs:
        cat[r["category"]][r["verdict"]] += 1
        cat[r["category"]]["n"] += 1
    for k, v in cat.items():
        lines.append(f"| {k} | {v['n']} | {v['PASS']} | {v['NORM']} | {v['WRONG']} | {v['MISS']} |")

    lines += ["", "## 未通过题目明细", "", "| 题号 | 判定 | 命中规则 | 题目 | 应得 | 系统答句 | 问题 |", "|---|---|---|---|---|---|---|"]
    for r in recs:
        if r["verdict"] == "PASS":
            continue
        q = r["question"]
        if len(q) > 34:
            q = q[:33] + "…"
        lines.append(f"| {r['id']} | {r['verdict']} | {r['rule'] or '—'} | {q} | "
                     f"{r['expect']} | {r['answer'] or '（未覆盖）'} | {'；'.join(r['issues']) or '未覆盖'} |")
    lines += ["", "## 逐题结果", "", "| 题号 | 判定 | 规则 | 结果 | 应得 |", "|---|---|---|---|---|"]
    for r in recs:
        lines.append(f"| {r['id']} | {r['verdict']} | {r['rule'] or '—'} | "
                     f"{r['result'] or '—'} | {r['expect']} |")
    lines += ["", "> 说明：`expect` 为按题目条件人工核算的应得结果；圆题按用户指定默认保留 π，"
              "仅题目写明取近似值时才代入。多量题用 `a|b` 表示两个量。", "",
              "## 题目来源", ""]
    for k, v in data["meta"]["sources"].items():
        lines.append(f"- {k}：{v}")

    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(args.json, "w", encoding="utf-8") as f:
        json.dump({"tag": args.tag, "rules": len(SYSTEM.kb), "summary": dict(c), "records": recs},
                  f, ensure_ascii=False, indent=1)

    print(f"[{args.tag}] 规则 {len(SYSTEM.kb)} 条 | PASS {c['PASS']} / NORM {c['NORM']} / "
          f"WRONG {c['WRONG']} / MISS {c['MISS']}")
    print(f"覆盖率 {covered/total:.0%}，覆盖题正确率 {correct/covered:.0%}" if covered else "")
    print("未通过题目：")
    for r in recs:
        if r["verdict"] != "PASS":
            print(f"  #{r['id']:02d} {r['verdict']:<5} rule={str(r['rule']):<26} "
                  f"expect={r['expect']:<10} got={str(r['result']):<10} "
                  f"{';'.join(r['issues'])}")
    print(f"报告：{args.out}")


if __name__ == "__main__":
    main()
