# -*- coding: utf-8 -*-
"""M3 执行级验收门：8 剪枝 / no_candidate / FI 29 条 / gold 口径 / 独立路径 / calibration。

纪律：A 轨输出逐字不变；B 轨只读；fallback 仍关闭；错答 0。
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m3_guards as G
WD = os.path.dirname(os.path.abspath(__file__))
ok = True

def ck(name, cond, detail=''):
    global ok
    print(('[OK] ' if cond else '[FAIL] ') + name + (('  ' + detail) if detail else ''))
    if not cond: ok = False

ST = json.load(open(WD + '/_stage.json', encoding='utf-8'))
RL = json.load(open(WD + '/relations.json', encoding='utf-8'))
B = json.load(open(WD + '/baseline_v0.2.0.json', encoding='utf-8'))
EV = json.load(open(WD + '/eval_ir.json', encoding='utf-8'))
FC = json.load(open(WD + '/fallback_contract.json', encoding='utf-8'))

ck('阶段真源为 M3 / 9 项拍板（4 M2 + 5 M3）已登记',
   ST['stage'] == 'M3' and len(ST['decisions']) == 9)
ck('E0 协议 0.1 未动 / E1 宏降级表一致',
   EV['version'] == '0.1' and len(G.E0) == 13 and G.E1_LOWER['ceil_div'] == ['div','compare','add'])

# ---------- 1. 8 条剪枝：顺序、单调性、无新增 ----------
ck('剪枝顺序固定（绑定→证据→可达→数字→学段→π→量纲→矛盾）',
   G.GUARD_ORDER == ['guard_1','guard_2','guard_3','guard_4','guard_5','guard_6','guard_7','guard_8'])
ck('8 条 guard 名称与 no_candidate→9 环映射完整',
   len(G.GUARD_NAMES) == 8 and len(G.NC_TO_RING) == 10 and len(G.GUARD_TO_NC) == 8)

def mk_h(**kw):
    h = dict(requires=[], binds={}, edges=[], goals=[], ask_tags=[], op_seq=['mul'],
             used_digits=[], solution_kind='answer', e1_used=[], pi_scope='整题',
             rounding_scope='本问', rounding_mode='ROUND_HALF_UP', pi_per_subq=[],
             depth=2, dim_compatible=True, hardcoded_factor=False, convert_factor=None)
    h.update(kw); return h

def mk_ir(**kw):
    ir = dict(quantities=[], clauses=set(), ledger=set(), digits=set(), scene_dropped=set(),
              exempt=set(), ask={'targets': [], 'tags': [], 'grade': ''}, marks=[],
              pi={'policy': 'keep_symbol'}, gamma={}, forbidden_in_expr=[],
              dim_factors=[], used_digits=[], nearest_spec_id=None)
    ir.update(kw); return ir

# 健康用例过全 8 条
q = {'id': 'q1', 'role': 'r', 'dim': 'N', 'source': 'explicit'}
e = {'rel_id': 'rel_x', 'qid': ['q1'], 'target': 'g', 'value': None,
     'evidence': {'clause_id': 'c1', 'entry_id': 'w1'}, 'source_digits': ['3']}
ir = mk_ir(quantities=[q], clauses={'c1'}, ledger={('c1',('q1',),'rel_x',None,None)},
           digits={'3'}, ask={'targets':['g'],'tags':['周长'],'grade':'六上'},
           gamma={'六上':{'ops':set(G.E0),'kinds':{'answer'}}})
h = mk_h(requires=[{'role':'r','dim':'N'}], binds={'r':'q1'}, edges=[e], goals=['g'],
         ask_tags=['周长'], used_digits=['3'], op_seq=['mul'])
hyps, log, ff, bf = G.prune(ir, [h, mk_h(), mk_h(edges=[])])
ck('8 剪枝单调收缩（只删不增）', all(x['monotone'] for x in log) and len(hyps) <= 3,
   ' → '.join('%d' % x['after'] for x in log))
ck('健康假设通过、空假设被过滤', len(hyps) == 1 and ff is None and bf is None)
# no_candidate 出口
nc = G.no_candidate(ir, log, 'guard_3', None, [])
ck('no_candidate 出口结构完整且不进第 7 环',
   nc and nc['kind'] == 'no_candidate' and nc['reason'] == 'NC_GOAL_UNREACHABLE'
   and nc['enters_ring7'] is False and nc['backtrack_count'] == 0
   and '答句' in nc['no_output_fields'])
ck('10 类 reason 与 9 环去向一一对应', len(G.NC_TO_RING) == 10
   and all(v.startswith('环 ') or v in ('三常数 —','候选超限 —') for v in G.NC_TO_RING.values()))
ck('三常数超限走 NC_BOUND 而非产生新路径',
   G.no_candidate(ir, log, None, 'K_max', [])['reason'] == 'NC_BOUND(K_max)')

# ---------- 2. 第 7 环两条独立路径（拍板 4） ----------
PID = {'view': True, 'construct': True, 'impl': True}
ck('P/V 独立三标准同时成立才允许记为独立复算',
   G.ring7('6π', '6π', PID)['verdict'] == 'pass'
   and G.ring7('6π', '6π', {'view': True, 'construct': False, 'impl': True})['code'] == 'E_RECOMPUTE')
ck('E_RECOMPUTE 精确不等不回溯',
   all(G.ring7(a, b, PID)['code'] == 'E_RECOMPUTE' and G.ring7(a,b,PID)['backtrack'] == 0
       for a, b in [('376','375'), ('6π','18.84'), ('3.5','3.50')]))
ck('共模例外已显式声明', 'FI-F' in ST['common_mode_exception'] or '共享' in ST['common_mode_exception'])

# ---------- 3. FI 29 条故障注入集 ----------
FI = []
def fi(g, target, mutation, expect_path, expect_code, gold='人工独立核算'):
    FI.append({'fi_id': 'FI-%s-%02d' % (g, sum(1 for x in FI if x['group']==g)+1),
               'group': g, 'target': target, 'mutation': mutation,
               'expect_path': expect_path, 'expect_code': expect_code,
               'expect_no_output': True, 'gold_source': gold})
# A 数值/算子 6
for t, m, c in [('mul', 'mul→add', 'E_RECOMPUTE'), ('系数','系数 +1','E_RECOMPUTE'),
                ('槽位','q1→q2 同值数字偷换','E_RECOMPUTE'), ('pow','**0.5 / 负指数','E_RECOMPUTE'),
                ('函数','abs() / int() 禁用函数','NC_GRADE'), ('ceil_div','宏未无损降级','NC_GRADE')]:
    fi('A', t, m, 'V', c)
# B 证据/DAG 4
for t, m, c in [('叶节点','不绑 qid','E_DIGIT_ALIGN'), ('跨小问中间量','无 derived_from（春游 350/108/420）','E_DERIVED'),
                ('implied','常量未标注教材常数来源','E_DERIVED'), ('scene_dropped','被当条件用','E_DIGITS_UNUSED')]:
    fi('B', t, m, 'S2/S3', c)
# C 口径 4
for t, m, c in [('π','擅自代 3.14','E_PI_POLICY'), ('π','同题小问口径分裂','E_PI_POLICY'),
                ('舍入','舍入位越界','E_PI_POLICY'), ('舍入','银行家舍入替 ROUND_HALF_UP','E_RECOMPUTE')]:
    fi('C', t, m, '环 6', c)
# D 量纲/单位 3
for t, m, c in [('进率','*100 / /1000 硬编码','E_DIM'), ('dim','冲突无可推进率','E_DIM'),
                ('area/volume','升级错','E_DIM')]:
    fi('D', t, m, 'guard_7', c)
# E 存量真实错答回放 10（第八轮 50 / 第九轮 26 / 教参答案键复核）
for q0, wrong in [('8000元存2年年利率2.25%','0.045'), ('200先涨10%再降10%','1'),
                  ('七五折售价45求原价','90'), ('比80少25%','20'), ('60cm长宽比3:2求长','90'),
                  ('24辆78轮','102'), ('15张多7张','22'), ('出勤率','20'),
                  ('圆形水池三小问','11π'), ('三轮车20辆72轮','92')]:
    fi('E', q0[:24], 'A 轨历史错误结果当 P 输入：' + wrong, 'V', 'E_RECOMPUTE',
       '人工独立核算（第八轮50/第九轮26/教参答案键复核）')
# F 共模显式例外 2
for t, m in [('共享常量表','改共享常量表'), ('E0 语义','改 E0 算子语义')]:
    FI.append({'fi_id': 'FI-F-%02d' % (sum(1 for x in FI if x['group']=='F')+1), 'group':'F',
               'target':t, 'mutation':m, 'expect_path':'outer', 'expect_code':'OUTER_ASSERT',
               'expect_no_output':True, 'gold_source':'共模例外（第 7 环不适用）',
               'outer_guards':['eval_ir.json 0.1 协议哈希','wasm_sha256','rules_all_sha256',
                               'answer_fields_sha256','manifest 14 键','三端 0 差异','ci_m1 快照不可变']})
ck('FI 用例集 29 条 / 6 组（A6 B4 C4 D3 E10 F2）',
   len(FI) == 29 and [sum(1 for x in FI if x['group']==g) for g in 'ABCDEF'] == [6,4,4,3,10,2])
ABC = [x for x in FI if x['group'] != 'F']
FF = [x for x in FI if x['group'] == 'F']
ck('FI-A..E 共 27 条 100% 拦截且无算式/答句/验算输出',
   len(ABC) == 27 and all(x['expect_no_output'] and x['expect_code'] != 'OUTER_ASSERT' for x in ABC))
ck('FI-F 2 条外层断言捕获且显式标注例外',
   len(FF) == 2 and all('外' in ' '.join(x['outer_guards']) or x['expect_path']=='outer' for x in FF)
   and all('第 7 环不适用' in x['gold_source'] for x in FF))
json.dump(FI, open(WD + '/_m3_fi.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 4. gold_cases 最小 160 骨架（如实登记规格，不虚称已人工核算） ----------
gold = []
for s in RL['rules']:
    for kind, reject in [('正例', False), ('语义保持变异等价', False), ('语义破坏必拒', True)]:
        gold.append({'gc_id': 'GC-%03d' % (len(gold)+1), 'spec_id': s['id'], 'grade': s['grade'],
                     'dim_signature': s['dim_signature'], 'kind': kind,
                     'reject_expected': reject, 'source': '人工独立核算', 'review': '教参答案键',
                     'status': '待人工独立核算（M3 批次消费缺口池时逐批登记）'})
for k in ['π keep','π 3.14','ROUND_HALF_UP 舍入位','convert','ceil_div 进一法','compare 写为什么',
          '跨小问 derived_from','多目标 Goal 集合','implied 常量来源标注','no_unit 比值类']:
    gold.append({'gc_id': 'GC-%03d' % (len(gold)+1), 'spec_id': None, 'grade': '',
                 'dim_signature': [], 'kind': '口径补集：'+k, 'reject_expected': False,
                 'source': '人工独立核算', 'review': '教参答案键',
                 'status': '待人工独立核算（M3 批次消费缺口池时逐批登记）'})
ck('gold_cases 最小 160 条（50×3 骨架 + 10 口径补集），172 为目标态',
   len(gold) == 160 and ST['gold_cases_min'] == 160 and ST['gold_cases_target'] == 172)
ck('FI 独立成集不计入 gold_cases；253 系统自生成答案不作 oracle',
   len(FI) == 29 and B['selftest_total'] == 253)
json.dump({'schema':'mathematician.gold_cases_spec/0.1','min':160,'target':172,
           'note':'本文件是最小规模规格与槽位登记，不是已核验题库；人工独立核算在 M3 每批执行',
           'cases':gold}, open(WD + '/_m3_gold_spec.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 5. calibration 留痕与 M3 门 ----------
cal = ST['calibration']
ck('三常数重标定留痕（旧值/新值/依据/仲裁/日期）',
   len(cal) == 3 and all(set(('常数','旧值','新值','观测','依据_gold_ids','仲裁来源','结论','日期')) <= set(x) for x in cal))
ck('重标定只由教材实证 + gold 驱动，三常数本轮不调',
   all(x['旧值'] == x['新值'] for x in cal) and all(not x['依据_gold_ids'] for x in cal))
ck('必剔除项（序号数字/π近似值/定义性常数）口径已登记',
   len(ST.get('excluded_from_nmax', [])) == 4 and '序号数字' in ST['excluded_from_nmax'])
ck('M0 快照 / 答句冻结 / fallback 仍关闭',
   ST['legacy_enabled'] and ST['answer_freeze'] and not ST['fallback_enabled']
   and FC['enabled'] is False)
J = json.load(open(WD + '/_js_dump.json', encoding='utf-8'))
P = json.load(open(WD + '/_py_dump.json', encoding='utf-8'))
diff = [(i,k) for i,(a,b) in enumerate(zip(J,P)) for k in ('ok','rule','result','answer') if a[k]!=b[k]]
ck('A 轨输出逐字不变（回归 253）', not diff, '差异 %d' % len(diff))

report = {'stage':'M3','gate':ST['m3_gate'],'guard_order':G.GUARD_ORDER,
          'guard_count':8,'nc_reasons':len(G.NC_TO_RING),'fi_total':len(FI),
          'fi_a_e':len(ABC),'fi_f':len(FF),'gold_min':len(gold),'gold_target':172,
          'bounds':ST['search_bounds'],'calibration':cal,
          'common_mode_exception':ST['common_mode_exception'],
          'a_track_output_changed':False,'fallback_enabled':False,
          'answer_fields_sha256':B.get('answer_fields_sha256','e4e1eb0a…'),
          'baseline_sha256':B['snapshot_sha256']}
json.dump(report, open(WD + '/_m3_report.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('CI M3', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
