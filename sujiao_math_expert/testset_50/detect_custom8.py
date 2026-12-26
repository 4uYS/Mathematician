# -*- coding: utf-8 -*-
"""第八轮人工独立编制应用题检测：逐题比对答案与书写规范。"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from math_expert import solve

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'custom_cases_r8.json'), encoding='utf-8'))
P = W = M = 0
for c in D['questions']:
    r = solve(c['question'])
    parts = c['expect'].split('|')
    ans = r.get('answer') or ''
    good = r.get('ok') and (str(r.get('result')) == c['expect'] or
                            (ans and all(x in ans for x in parts)))
    if good and r.get('text'):
        if '答：' not in r['text']: good = False
        if r.get('multi'):
            lines = [l for l in r['text'].splitlines() if l.startswith('答：')]
            if len(lines) != 1: good = False
    if good: P += 1
    elif r.get('ok'): W += 1; print(f"  #{c['id']:>2} WRONG rule={r.get('rule')} result={r.get('result')} expect={c['expect']}")
    else: M += 1; print(f"  #{c['id']:>2} MISS  {c['question'][:40]}")
print(f"[第八轮人工题检测] {D['meta']['total']} 题 | PASS {P} / WRONG {W} / MISS {M}")
sys.exit(0 if W + M == 0 else 1)
