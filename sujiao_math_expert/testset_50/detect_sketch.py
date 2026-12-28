# -*- coding: utf-8 -*-
"""Sketch 0.1 图形题检测：15 道人工编制题，解析 → 规范化题干 → 解答 → 人工核算答案比对。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from math_expert import solve
from sketch_parser import parse_sketch

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'sketch_cases.json'), encoding='utf-8'))
p = w = m = 0
for c in D['cases']:
    ps = parse_sketch(c['xml'])
    if not ps['ok']:
        m += 1; print(f"  {c['id']} 解析失败：{'；'.join(ps['errors'])}"); continue
    assert ps['ir']['derived_text'] == c['q'], f"{c['id']} 规范化题干与 JS 端不一致"
    r = solve(ps['ir']['derived_text'])
    good = r.get('ok') and (str(r.get('result')) == c['expect'] or
                            c['expect'] in (r.get('answer') or ''))
    if good: p += 1
    elif r.get('ok'): w += 1; print(f"  {c['id']} WRONG {r.get('rule')} {r.get('result')} 应 {c['expect']}")
    else: m += 1; print(f"  {c['id']} MISS  {ps['ir']['derived_text'][:50]}")
print(f"[Sketch 0.1 图形题检测] {D['meta']['total']} 题 | PASS {p} / WRONG {w} / MISS {m}")
sys.exit(0 if w + m == 0 else 1)
