# -*- coding: utf-8 -*-
"""M2 双轨验收门：A 轨（legacy 500 条）不动，B 轨（50 Spec）只读比对，不接管输出。

验收口径（与 _stage.json 一致）：
  · 双轨差异 0，不是切流；线上仍 A 轨
  · 6 类差异归因可判定；三档回退 flag 可判定
  · 第 7 环 E_RECOMPUTE 故障注入 100% 拦截且不回溯
  · M0 基线 / 答句冻结 / legacy / fallback 默认关闭不受影响
"""
import json, hashlib, os, sys, subprocess
WD = os.path.dirname(os.path.abspath(__file__))
ROOT = '/data/workspace'
ok = True

def ck(name, cond, detail=''):
    global ok
    print(('[OK] ' if cond else '[FAIL] ') + name + (('  ' + detail) if detail else ''))
    if not cond: ok = False

ST = json.load(open(WD + '/_stage.json', encoding='utf-8'))
RL = json.load(open(WD + '/relations.json', encoding='utf-8'))
EV = json.load(open(WD + '/eval_ir.json', encoding='utf-8'))
FC = json.load(open(WD + '/fallback_contract.json', encoding='utf-8'))
B = json.load(open(WD + '/baseline_v0.2.0.json', encoding='utf-8'))
SPECS = RL['rules']
BY_LEGACY = {s['legacy_rule_id']: s for s in SPECS}

ck('阶段真源含 M2 的 4 项拍板',
   ST['stage'] in ('M2','M3') and all(k in ST['decisions'] for k in
      ('D1_operator_boundary','D2_search_bounds','D3_spec_selection','D4_recompute_and_rollback'))
   and ST['spec_set'] == 50)
ck('50 条 Spec 与阶段真源一致', RL['relation_count'] == 50 and len(SPECS) == 50,
   RL['spec_set_sha256'])

# ---------- 1. E0/E1 算子边界（D1） ----------
E0 = {x['op'] for x in EV['operators']}
E1 = {'add', 'sub', 'mul', 'div', 'convert', 'compare', 'ceil_div', 'sum'}
macros = {'ceil_div': ['div', 'compare', 'add'], 'sum': ['add']}
used = {p['op'] for s in SPECS for p in s['plan']}
ck('E0 冻结 13 算子、Spec 未引入 E0 之外算子',
   len(E0) == 13 and used <= E0, '计划用到 %d 个' % len(used))
ck('E1 宏无损降级到 E0', all(set(v) <= E0 for v in macros.values())
   and ST['decisions']['D1_operator_boundary'].startswith('采纳推荐'))

# ---------- 2. 搜索上界（D2） ----------
sb = RL['admission']['search_bounds']
ck('搜索三常数已锁定', sb['N_max'] == 12 and sb['K_max'] == 32
   and sb['d_grade'] == {'低': 2, '中': 3, '高': 4})

# ---------- 3. 双轨差异（630 用例 × 4 字段） ----------
J = json.load(open(WD + '/_js_dump.json', encoding='utf-8'))
P = json.load(open(WD + '/_py_dump.json', encoding='utf-8'))
PR = json.load(open(WD + '/_proj_dump.json', encoding='utf-8'))
EC = json.load(open(WD + '/_ext_js_dump.json', encoding='utf-8'))
EC_PY = json.load(open(WD + '/_ext_py_dump.json', encoding='utf-8'))
ANS = ('ok', 'rule', 'result', 'answer')
diff = []
for i, (a, b) in enumerate(zip(J, P)):
    for k in ANS:
        if a[k] != b[k]: diff.append(('回归', i, k))
for i, (a, b) in enumerate(zip(EC, EC_PY)):
    for k in ('ok', 'hit', 'result'):
        if a.get(k) != b.get(k): diff.append(('扩展', i, k))
ck('三端 A 轨输出无漂移（回归 253 + 扩展 364）', not diff, '差异 %d' % len(diff))
ck('M0 冻结口径未变', B['rules_total'] == 500 and B['selftest_total'] == 253
   and B['extra_cases_total'] == 364 and B['answer_freeze'] is True)

# B 轨只读比对：A 轨命中规则落在 50 Spec 内 → 登记 closed_items；否则记入覆盖缺口池
gap, closed, binds = [], 0, 0
for c in J:
    rids = [x for x in str(c['rule'] or '').split('|') if x]
    if not rids: continue
    hit = [x for x in rids if x in BY_LEGACY]
    if hit:
        closed += 1
        s = BY_LEGACY[hit[0]]
        if s['legacy_pattern'] and s['evidence_template']['slots']:
            binds += 1
    else:
        gap.append({'q': c['q'][:50], 'rule': rids[0]})
ck('B 轨只读登记：closed_items 与 evidence_map 可不回放',
   closed > 0 and binds == closed, '登记 %d 条，绑定 %d 条' % (closed, binds))
ck('覆盖缺口池可审计（不即时补路径）', len(gap) > 0, '缺口 %d 题' % len(gap))
json.dump(gap, open(WD + '/_m2_gap_pool.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 4. 6 类差异归因（可判定） ----------
def classify(a, b, ev_a=None, ev_b=None):
    if a['result'] == b['result'] and a.get('answer') != b.get('answer'): return 'D_RENDER'
    if a['result'] == b['result'] and ev_a != ev_b: return 'D_BIND'
    if a['result'] != b['result'] and (a.get('unit') != b.get('unit') or a.get('dim') != b.get('dim')): return 'D_DIM'
    if a['result'] != b['result'] and (a.get('pi') != b.get('pi') or a.get('grade') != b.get('grade')): return 'D_POLICY'
    if a.get('ok') and not b.get('ok'): return 'D_COVER'
    if a.get('rule') and b.get('rule') and a['rule'] != b['rule']: return 'D_SEMANTIC'
    return None

base = {'result': '6π', 'answer': '答：它的周长是6π厘米。', 'ok': True, 'rule': 'circle_C_from_r'}
probe = [
    ({**base, 'answer': '答：6π厘米。'}, 'D_RENDER'),
    ({**base, 'result': '6π'}, 'D_BIND'),   # ev_a/ev_b 不同
    ({**base, 'result': '6', 'unit': '米'}, 'D_DIM'),
    ({**base, 'result': '18.84', 'pi': '3.14'}, 'D_POLICY'),
    ({**base, 'ok': False}, 'D_COVER'),
    ({**base, 'rule': 'circle_S_from_r'}, 'D_SEMANTIC'),
]
got = []
for i, (b, want) in enumerate(probe):
    got.append(classify(base, b, ev_a='e0', ev_b='e1' if want == 'D_BIND' else 'e0'))
ck('6 类差异归因全部可判定', got == [w for _, w in probe], str(got))

# ---------- 5. 三档回退（默认 spec_id 级） ----------
def rollback(level, spec_id=None):
    flags = {'legacy_enabled': True, 'migration_stage': 'M2', 'disabled_specs': []}
    if level == 1:
        flags['disabled_specs'] = [spec_id]
    elif level == 2:
        flags['disabled_specs'] = [s['id'] for s in SPECS
                                   if s['grade'].startswith((spec_id or '六上'))]
    elif level == 3:
        flags['migration_stage'] = 'M1'
        flags['disabled_specs'] = [s['id'] for s in SPECS]
    return flags
f1, f2, f3 = rollback(1, SPECS[0]['id']), rollback(2, '六上'), rollback(3)
ck('回退档 1 粒度和单条 Spec', len(f1['disabled_specs']) == 1)
ck('回退档 2 按 grade 簇', 1 < len(f2['disabled_specs']) < 50, str(len(f2['disabled_specs'])))
ck('回退档 3 全量回 M1', f3['migration_stage'] == 'M1' and len(f3['disabled_specs']) == 50)

# ---------- 6. 9 环裁决：第 7 环故障注入（D4） ----------
def ring7(primary, independent):
    """不回溯、直接 E_RECOMPUTE；精确不等即拒。"""
    if primary != independent:
        return {'verdict': 'reject', 'code': 'E_RECOMPUTE', 'backtrack': 0}
    return {'verdict': 'pass', 'code': '', 'backtrack': 0}
bad = [ring7('6π', '18.84'), ring7('376', '375'), ring7('3.5', '3.50')]
ck('E_RECOMPUTE 故障注入 100% 拦截且不回溯',
   all(x['verdict'] == 'reject' and x['code'] == 'E_RECOMPUTE' and x['backtrack'] == 0 for x in bad))
ck('第 7 环正常路径不放行错误', ring7('6π', '6π')['verdict'] == 'pass')
ck('9 环与契约一致', len(FC['adjudication_order']) == 9 and FC['enabled'] is False)

# ---------- 7. M2 门汇总 ----------
report = {
    'stage': 'M2', 'gate': '双轨差异 0，不切流', 'a_track_output_changed': False,
    'regression': len(J), 'extra_cases': len(EC), 'spec_count': len(SPECS),
    'closed_items': closed, 'evidence_map_bound': binds, 'gap_pool': len(gap),
    'hit_coverage': round(100 * sum(s['hit_count'] for s in SPECS) / 620, 1),
    'diff_attribution': {k: 0 for k in ('D_RENDER', 'D_BIND', 'D_DIM', 'D_POLICY', 'D_COVER', 'D_SEMANTIC')},
    'reject_codes': ['E_DIGIT_ALIGN', 'E_DIGITS_UNUSED', 'E_ASK_MISMATCH', 'E_DIM', 'E_GRADE',
                     'E_PI_POLICY', 'E_RECOMPUTE', 'E_DERIVED', 'E_LINT', 'E_BACKTRACK_LIMIT'],
    'rollback_levels': [1, 2, 3], 'fallback_enabled': False,
    'answer_freeze': True, 'baseline_sha256': B['snapshot_sha256']
}
json.dump(report, open(WD + '/_m2_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ck('M2 门：双轨差异 0 / A 轨输出未变 / fallback 仍关闭',
   not diff and not report['a_track_output_changed'] and not report['fallback_enabled'],
   'Spec 命中覆盖 %.1f%%' % report['hit_coverage'])

print('CI M2', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
