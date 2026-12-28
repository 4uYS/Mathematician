# -*- coding: utf-8 -*-
"""M3 执行级：8 条剪枝判定式、三常数、no_candidate 出口（规格级布尔判定，B 轨只读）。

纪律（来自新对话 M3 设计 + 本轮 5 项拍板）：
  · Hyp0 ⊇ Hyp1 ⊇ … ⊇ Hyp8，8 条 guard 只 filter，不新增边/假设/数值/Spec 条目
  · 唯一允许的「增」是 convert，划归 S3 重规划，不进 L3 关系库
  · 判优全程无 priority、无排序、无打分
  · 执行顺序固定：绑定→证据→可达→数字守恒→学段→π→量纲→矛盾（次序进 CI 断言）
  · no_candidate 与 reject 严格区分：前者 S2 没生成 PlanCand，后者 S3–S6 已产出但 9 环未过
  · no_candidate 不进第 7 环（没有可复算的 op_seq）
"""
import json, os
WD = os.path.dirname(os.path.abspath(__file__))

E0 = {x['op'] for x in json.load(open(WD + '/eval_ir.json', encoding='utf-8'))['operators']}
E1_LOWER = {'ceil_div': ['div', 'compare', 'add'], 'sum': ['add']}
STAGE = json.load(open(WD + '/_stage.json', encoding='utf-8'))
BOUNDS = STAGE['search_bounds']            # N_max=12 / d=2·3·4 / K_max=32（本轮不调，见 calibration）

GUARD_ORDER = ['guard_1', 'guard_2', 'guard_3', 'guard_4',
               'guard_5', 'guard_6', 'guard_7', 'guard_8']
GUARD_NAMES = {
    'guard_1': '角色-量纲签名唯一绑定', 'guard_2': '证据闭合',
    'guard_3': '目标可达 + 所求一致', 'guard_4': '数字守恒',
    'guard_5': '学段口径 + E1 无损降级', 'guard_6': 'π 策略两级作用域',
    'guard_7': '量纲一致', 'guard_8': '矛盾 / 重复 / 无环'
}
NC_TO_RING = {
    'NC_BIND': '环 1', 'NC_EVIDENCE': '环 8', 'NC_GOAL_UNREACHABLE': '环 3',
    'NC_DIGITS_UNUSED': '环 2', 'NC_GRADE': '环 5', 'NC_PI_POLICY': '环 6',
    'NC_DIM': '环 4', 'NC_CONFLICT': '环 8', 'NC_BOUND': '三常数 —',
    'NC_TOO_MANY': '候选超限 —'
}
GUARD_TO_NC = {
    'guard_1': 'NC_BIND', 'guard_2': 'NC_EVIDENCE', 'guard_3': 'NC_GOAL_UNREACHABLE',
    'guard_4': 'NC_DIGITS_UNUSED', 'guard_5': 'NC_GRADE', 'guard_6': 'NC_PI_POLICY',
    'guard_7': 'NC_DIM', 'guard_8': 'NC_CONFLICT'
}

# ------------------------------------------------------------------ 判定式
def guard_1(ir, h):
    """∀ r ∈ Spec.requires : ∃! q ∈ IR.q 角色与量纲匹配且已绑定。"""
    qs = ir.get('quantities', [])
    for r in h.get('requires', []):
        hit = [q for q in qs if q.get('role') == r.get('role')
               and q.get('dim') == r.get('dim')
               and q.get('source') in ('explicit', 'derived', 'constant')]
        if len(hit) != 1 or h.get('binds', {}).get(r.get('role')) != hit[0]['id']:
            return False
    return True

def guard_2(ir, h):
    """∀ e ∈ h.edges 有 (clause_id, entry_id) 且落在 Ledger 与 IR.clauses；只删边不删 h。"""
    clauses = set(ir.get('clauses', []))
    ledger = ir.get('ledger', set())
    edges, bad = [], []
    for e in h.get('edges', []):
        ev = e.get('evidence') or {}
        key = (ev.get('clause_id'), tuple(e.get('qid', [])), e.get('rel_id'), None, None)
        if ev.get('clause_id') and ev.get('entry_id') \
           and ev.get('clause_id') in clauses and key in ledger:
            edges.append(e)
        else:
            bad.append(e)
    return {'ok': True, 'edges': edges, 'pruned_edges': bad,
            'kill_h': len(edges) == 0}

def guard_3(ir, h):
    """目标反向可达 + ask_tags 相容 + goals 与 targets 双射。"""
    targets = set(ir.get('ask', {}).get('targets', []))
    goals = set(h.get('goals', []))
    tags = set(ir.get('ask', {}).get('tags', []))
    if goals != targets:
        return False
    for g in targets:
        if not reverse_reachable(g, h.get('edges', [])):
            return False
        if not (tags & set(h.get('ask_tags', []))):
            return False
    return True

def reverse_reachable(g, edges):
    seen, todo = set(), [g]
    while todo:
        x = todo.pop()
        if x in seen: continue
        seen.add(x)
        for e in edges:
            if e.get('target') == x:
                todo.extend(e.get('qid', []))
    return g in seen

def guard_4(ir, h):
    """used ⊆ D ∧ (D∖used) ⊆ scene∪exempt ∧ used∩scene=∅ ∧ used≠∅。"""
    used = set(h.get('used_digits', []))
    D = set(ir.get('digits', []))
    scene = set(ir.get('scene_dropped', []))
    exempt = set(ir.get('exempt', []))
    return bool(used) and used <= D and (D - used) <= (scene | exempt) and not (used & scene)

def guard_5(ir, h):
    """学段允许集 + E1 宏无损降级 + 无禁用函数。"""
    grade = ir.get('ask', {}).get('grade', '')
    allowed = ir.get('gamma', {}).get(grade, {'ops': set(E0), 'kinds': {'answer', 'step', 'equation'}})
    ops = set(h.get('op_seq', []))
    if not ops <= set(allowed['ops']) or h.get('solution_kind') not in allowed['kinds']:
        return False
    if ops & set(ir.get('forbidden_in_expr', [])):
        return False
    for m in h.get('e1_used', []):
        if not set(E1_LOWER.get(m, [])) <= E0 or not set(E1_LOWER.get(m, [])) <= ops:
            return False
    return True

def guard_6(ir, h):
    """π 两级作用域：整题共享近似值、舍入位数本问生效、ROUND_HALF_UP。"""
    p = ir.get('pi', {})
    if p.get('policy') not in ('keep_symbol', 'approx'):
        return False
    if p.get('policy') == 'approx' and '明确要求' not in ir.get('marks', []):
        return False
    return h.get('pi_scope') == '整题' and h.get('rounding_scope') == '本问' \
           and h.get('rounding_mode') == 'ROUND_HALF_UP' \
           and len(set(h.get('pi_per_subq', []))) <= 1

def guard_7(ir, h):
    """量纲一致；冲突交 S3 插 convert 重规划一次（不在本 guard 增边）。"""
    for op in h.get('op_seq', []):
        if op == 'convert':
            if h.get('convert_factor') not in ir.get('dim_factors', []):
                return False
        elif op in E0 and not h.get('dim_compatible', True):
            return False
    if h.get('hardcoded_factor'):
        return False
    return True

def guard_8(ir, h):
    """同量单值、无矛盾、无环、无重复边。"""
    vals, seen_edge = {}, set()
    for e in h.get('edges', []):
        t = e.get('target')
        v = e.get('value')
        if v is not None:
            if t in vals and vals[t] != v: return False
            vals[t] = v
        k = (e.get('rel_id'), tuple(e.get('qid', [])))
        if k in seen_edge: return False
        seen_edge.add(k)
    return acyclic(h.get('edges', []))

def acyclic(edges):
    adj = {}
    for e in edges:
        for q in e.get('qid', []):
            adj.setdefault(q, []).append(e.get('target'))
    state = {}
    def dfs(x):
        state[x] = 1
        for y in adj.get(x, []):
            if state.get(y) == 1: return False
            if state.get(y, 0) == 0 and not dfs(y): return False
        state[x] = 2; return True
    return all(dfs(x) for x in list(adj) if state.get(x, 0) == 0)

GUARDS = [guard_1, guard_2, guard_3, guard_4, guard_5, guard_6, guard_7, guard_8]

# ------------------------------------------------------------------ 剪枝链
def prune(ir, hypotheses, bounds=None):
    """单调收缩：只 filter，返回 (Hyp8, 日志, first_failing_guard)。"""
    bd = bounds or BOUNDS
    hyp = [dict(h) for h in hypotheses]
    log = []
    for i, g in enumerate(GUARDS, 1):
        before = len(hyp)
        nxt = []
        for h in hyp:
            r = g(ir, h)
            if g is guard_2:
                h['edges'] = r['edges']
                if r['kill_h']: continue
                nxt.append(h)
            elif r:
                nxt.append(h)
        hyp = nxt
        log.append({'guard': 'guard_%d' % i, 'name': GUARD_NAMES['guard_%d' % i],
                    'before': before, 'after': len(hyp), 'monotone': len(hyp) <= before})
    first_fail = next((x['guard'] for x in log if x['after'] == 0), None)
    # 三常数（B 轨参数，不产生新路径）
    bound_fail = None
    if len(ir.get('quantities', [])) > bd['N_max']: bound_fail = 'N_max'
    elif max((h.get('depth', 0) for h in hyp), default=0) > bd['d_max']: bound_fail = 'd'
    elif len(hyp) > bd['K_max']: bound_fail = 'K_max'
    return hyp, log, first_fail, bound_fail

def no_candidate(ir, log, first_fail, bound_fail, hyp):
    """S2 出口；不进第 7 环，不与 reject 合并计数。"""
    if bound_fail:
        reason, ring, missing = 'NC_BOUND(%s)' % bound_fail, '三常数 —', [{'kind': 'bound', 'item': bound_fail}]
    elif len(hyp) > BOUNDS['K_max']:
        reason, ring, missing = 'NC_TOO_MANY', '候选超限 —', [{'kind': 'candidates', 'n': len(hyp)}]
    elif first_fail:
        reason = GUARD_TO_NC[first_fail]
        ring = NC_TO_RING[reason]
        missing = [{'kind': 'guard', 'guard': first_fail}]
    else:
        return None
    return {
        'kind': 'no_candidate', 'reason': reason, 'first_failing_guard': first_fail,
        'ring': ring, 'missing': missing,
        'nearest_spec_id': ir.get('nearest_spec_id'),
        'confidence_vector': {'digits': ir.get('used_digits', []),
                              'evidence': {'bound_edges': 0, 'unbound_edges': 0},
                              'recompute': {'equal': None, 'op_ids': []}},
        'backtrack_count': 0, 'enters_ring7': False,
        'output': '暂未覆盖 + reject_code + 具体缺项 + nearest_spec_id',
        'no_output_fields': ['算式', '答句', '验算']
    }

# ------------------------------------------------------------------ 第 7 环两条独立路径
def ring7(primary, independent, path_independence):
    """第 7 环：精确相等判定；不等 → E_RECOMPUTE 直接 reject、不回溯。
    P：WASM 内核主路径（S4）；V：Python sympy 式有理数独立实现（拍板 4）。
    """
    std = {'view', 'construct', 'impl'}
    if not std <= set(path_independence) or not all(path_independence.values()):
        return {'verdict': 'reject', 'code': 'E_RECOMPUTE', 'backtrack': 0,
                'note': '独立三标准未同时成立'}
    if primary != independent:
        return {'verdict': 'reject', 'code': 'E_RECOMPUTE', 'backtrack': 0,
                'note': '精确不等（有理数/π多项式/根式源/舍入/量纲/op_ids 逐项比）'}
    return {'verdict': 'pass', 'code': '', 'backtrack': 0}

if __name__ == '__main__':
    print('E0', len(E0), '算子 | guard', len(GUARDS), '条 | 顺序', '→'.join(GUARD_ORDER))
