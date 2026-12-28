# -*- coding: utf-8 -*-
"""M0/M1 CI 门：基线不可变 · 三端 IR v2 一致 · 观测零影响 · manifest 与协议一致。"""
import json, hashlib, subprocess, sys, os, importlib.util
WD = os.path.dirname(os.path.abspath(__file__))
ROOT = '/data/workspace'
ok = True

def check(name, cond, detail=''):
    global ok
    print(('[OK] ' if cond else '[FAIL] ') + name + (('  ' + detail) if detail else ''))
    if not cond: ok = False

def sha_obj(o):
    return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode('utf-8')).hexdigest()

# ---------- 1. M0 基线快照不可变 ----------
B = json.load(open(WD + '/baseline_v0.2.0.json', encoding='utf-8'))
ST = json.load(open(WD + '/_stage.json', encoding='utf-8'))
RL = json.load(open(WD + '/relations.json', encoding='utf-8'))
body = {k: v for k, v in B.items() if k != 'snapshot_sha256'}
check('M0 基线快照不可变', sha_obj(body) == B['snapshot_sha256'],
      B['snapshot_sha256'][:16])
check('M0 冻结口径（500/253/364 三端一致）',
      B['rules_total'] == 500 and B['selftest_total'] == 253 and B['extra_cases_total'] == 364
      and B['three_end_dumps_identical'] and B['ext_three_end_dumps_identical'])

# ---------- 2. 协议与关系框架 ----------
E = json.load(open(WD + '/eval_ir.json', encoding='utf-8'))
R = json.load(open(WD + '/relations.json', encoding='utf-8'))
check('EvalIR 协议已定义（M1 未启用）',
      E['version'] == '0.1' and len(E['operators']) >= 12 and 'forbidden_in_expr' in E['number_encoding'],
      '算子 %d 个' % len(E['operators']))
check('Relation Spec 框架已定义（M2 起填入）',
      R['total'] == 50 and R['relation_count'] == 50 and 'spec_fields' in R,
      R['spec_set_sha256'])

# ---------- 2b. 受约束假设式兜底契约（默认关闭） ----------
F = json.load(open(WD + '/fallback_contract.json', encoding='utf-8'))
check('兜底契约完整性（提议/裁决/标注/离线保证）',
      F['version'] == '0.1' and F['enabled'] is False
      and F['trigger'].startswith('仅在')
      and len(F['adjudication_order']) >= 9
      and '直接给出数值答案或最终答句' in F['forbidden_for_generator'][0]
      and F['offline_guarantee'] and F['confidence_gate'],
      '裁决链 %d 环' % len(F['adjudication_order']))

# ---------- 3. manifest 新字段三端一致 ----------
MS = [json.load(open(WD + '/' + f, encoding='utf-8'))
      for f in ('_manifest_v3.json', '_manifest_pro_py.json', '_manifest_proj_py.json')]
keys = ['version', 'codename', 'migration_stage', 'legacy_enabled', 'relation_count',
        'eval_ir_version', 'answer_freeze', 'baseline_sha256', 'rules', 'rules_ext', 'selftest', 'fallback_enabled', 'fallback_contract']
diff = [(k, [m.get(k) for m in MS]) for k in keys if len({str(m.get(k)) for m in MS}) != 1]
check('三端 manifest 的 M1 字段一致', not diff, str(diff[:3]))
check('版本/阶段/代号按最优口径',
      all(m.get('version') == 'Mathematician Pro v0.3.0 alpha' and m.get('codename') == 'Axiom'
          and m.get('migration_stage') == ST['stage'] for m in MS))
check('legacy 兼容层开启 / 答句冻结 / 关系式计数',
      all(m.get('legacy_enabled') is True and m.get('answer_freeze') is True
          and m.get('relation_count') == RL['relation_count'] for m in MS))
check('baseline_sha256 与 M0 快照一致',
      all(m.get('baseline_sha256') == B['snapshot_sha256'] for m in MS))
check('兜底默认关闭且契约版本一致',
      all(m.get('fallback_enabled') is False and m.get('fallback_contract') == F['version'] for m in MS))

# ---------- 4. 三端 IR v2 逐题一致 ----------
S = json.load(open(WD + '/_selftest_v2.json', encoding='utf-8'))['cases']
C = json.load(open(WD + '/_extra_cases.json', encoding='utf-8'))
qs = [c['q'] for c in S] + [c['q'] for c in C]

def hashes_py(modpath, cwd=None):
    code = '''import json,sys
sys.path.insert(0,%r)
import importlib.util
sp=importlib.util.spec_from_file_location('p',%r)
m=importlib.util.module_from_spec(sp);sys.modules['p']=m
try: sp.loader.exec_module(m)
except SystemExit: pass
qs=json.load(open(%r,encoding='utf-8'))
out=[]
for q in qs:
    try: out.append(m.M1.m1_hash(m.M1.canonical(m.M1.compile_ir_v2(q))))
    except Exception as e: out.append('EXC:'+str(e)[:60])
print(json.dumps(out))
''' % (cwd or ROOT, modpath, '/tmp/m1_qs.json')
    json.dump(qs, open('/tmp/m1_qs.json', 'w', encoding='utf-8'), ensure_ascii=False)
    p = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=cwd or WD)
    if p.returncode: raise RuntimeError((p.stderr or p.stdout)[-500:])
    return json.loads(p.stdout.strip().splitlines()[-1])

json.dump(qs, open('/tmp/m1_qs.json','w',encoding='utf-8'), ensure_ascii=False)
js_code = '''require('./_engine_pro_v3.filled.js');
const m=globalThis.SJ.m1,qs=JSON.parse(require('fs').readFileSync('/tmp/m1_qs.json','utf8'));
console.log(JSON.stringify(qs.map(q=>{try{return m.hash(m.canonical(m.compile(q)));}catch(e){return 'EXC:'+e.message.slice(0,60);}})));
'''
pjs = subprocess.run(['node', '-e', js_code], capture_output=True, text=True, cwd=WD)
if pjs.returncode: raise RuntimeError((pjs.stderr or pjs.stdout)[-500:])
h_js = json.loads(pjs.stdout.strip().splitlines()[-1])
h_py = hashes_py(ROOT + '/Mathematician_Pro_v0.2.0-beta.py')
h_pr = hashes_py(ROOT + '/sujiao_math_expert/pro_py.py', ROOT + '/sujiao_math_expert')
exc = sum(1 for h in h_js + h_py + h_pr if str(h).startswith('EXC:'))
check('IR v2 编译无异常（%d 题 × 3 端）' % len(qs), exc == 0, '异常 %d' % exc)
d1 = [i for i, (a, b) in enumerate(zip(h_js, h_py)) if a != b]
d2 = [i for i, (a, b) in enumerate(zip(h_js, h_pr)) if a != b]
check('三端 IR v2 哈希逐题一致', not d1 and not d2,
      'JS/PY 差异 %d，JS/项目包 差异 %d' % (len(d1), len(d2)))
check('IR v2 覆盖率', len(set(h_js)) > 100, '不同 IR %d / 题 %d' % (len(set(h_js)), len(qs)))

# ---------- 5. 观测零影响：解答字段与 M0 快照逐字一致 ----------
code = '''import importlib.util,sys,json,hashlib
sp=importlib.util.spec_from_file_location('p','/data/workspace/Mathematician_Pro_v0.2.0-beta.py')
m=importlib.util.module_from_spec(sp);sys.modules['p']=m
try: sp.loader.exec_module(m)
except SystemExit: pass
S=json.load(open('/data/workspace/web_build_pro/_selftest_v2.json',encoding='utf-8'))
A=('q','ok','rule','result','answer')
out=[]
for c in S['cases']:
    r=m.pro_solve(c['q'])
    out.append({'q':c['q'],'ok':bool(r.get('ok')),'rule':str(r.get('rule') or ''),
                'result':str(r.get('result')) if r.get('result') is not None else 'null',
                'answer':str(r.get('answer') or '')})
s=json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))
print(hashlib.sha256(s.encode('utf-8')).hexdigest())
'''
p = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=WD)
cur = p.stdout.strip().splitlines()[-1] if p.returncode == 0 else 'ERROR'
check('观测零影响：253 题解答字段与 M0 逐字一致', cur == B['answer_fields_sha256'],
      B['answer_fields_sha256'][:16] + ' / ' + cur[:16])
check('答句冻结口径生效', B['answer_freeze'] is True and all(m.get('answer_freeze') for m in MS))

# ---------- 6. 观测层 fallback 状态只读、默认关闭 ----------
code = '''import importlib.util,sys,json
sp=importlib.util.spec_from_file_location('p','/data/workspace/Mathematician_Pro_v0.2.0-beta.py')
m=importlib.util.module_from_spec(sp);sys.modules['p']=m
try: sp.loader.exec_module(m)
except SystemExit: pass
print(json.dumps(m.M1.observe('一个圆的半径是3厘米，它的周长是多少厘米？')['fallback']))
'''
p = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=WD)
fb = json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 else {}
check('观测层 fallback 只读且默认关闭',
      fb.get('enabled') is False and fb.get('contract') == F['version']
      and fb.get('decision') == 'none' and fb.get('trigger') == 'rule_miss_only')

print('CI M1', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
