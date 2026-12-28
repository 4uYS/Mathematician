# -*- coding: utf-8 -*-
"""项目包同步：math_expert.py 加显式 set_matcher 注入点（幂等），生成 pro_py.py。"""
import json, hashlib

PROJ = '/data/workspace/sujiao_math_expert/'
WD = '/data/workspace/web_build_pro/'
SELFTEST = open(WD + '_selftest_v2.json', encoding='utf-8').read()
BASELINE_SHA = json.load(open(WD+'baseline_v0.2.0.json',encoding='utf-8'))['snapshot_sha256']
STAGE = json.load(open(WD+'_stage.json',encoding='utf-8'))
RL = json.load(open(WD+'relations.json',encoding='utf-8'))
COMMON_M1 = "\n# ---- M1 观测层：独立命名空间（exec 隔离，零污染全局，零行为变化） ----\nimport types as _types\n_M1_SRC = %r\n_M1_G = {}\nexec(compile(_M1_SRC, '<M1观测层>', 'exec'), _M1_G)\nM1 = _types.SimpleNamespace(**{_k: _M1_G[_k] for _k in ('compile_ir_v2','observe','canonical','m1_hash','M1_VERSION','M1_STAGE','M1_NOTE')})\n"
M1_BOOT = COMMON_M1 % (open(WD+'_m1_ir.py',encoding='utf-8').read(),)
BASE_SHA = hashlib.sha256(open('/data/workspace/Mathematician_Pro_v0.2.0-beta.py','rb').read()).hexdigest()[:16]

inject = '''    # ---- 显式依赖注入点（Pro v0.2.0）：语义层只注入 matcher，不改写全局函数 ----
    _matcher = None
    def set_matcher(self, fn):
        prev = self._matcher
        self._matcher = fn
        return prev
    def get_matcher(self):
        return self._matcher
    def match_with_trace(self, text: str) -> tuple[Rule | None, dict, list]:
        return self._matcher(text) if self._matcher is not None else self.match_with_trace_core(text)

'''
b2 = '''    def set_matcher(self, fn): return self.engine.set_matcher(fn)
    def get_matcher(self): return self.engine.get_matcher()

    def _solve_subquestions(self, problem, scene, segs, mode, answer_only, verify):'''

pbase = open(PROJ + 'math_expert.py', encoding='utf-8').read()
if 'def match_with_trace_core' not in pbase:
    a = '    def match_with_trace(self, text: str) -> tuple[Rule | None, dict, list]:'
    assert pbase.count(a) == 1
    pbase = pbase.replace(a, '    def match_with_trace_core(self, text: str) -> tuple[Rule | None, dict, list]:')
    anch = '    def match(self, text: str) -> tuple[Rule | None, dict]:'
    assert pbase.count(anch) == 1
    pbase = pbase.replace(anch, inject + anch)
    a2 = '    def _solve_subquestions(self, problem, scene, segs, mode, answer_only, verify):'
    assert pbase.count(a2) == 1
    pbase = pbase.replace(a2, b2)
    open(PROJ + 'math_expert.py', 'w', encoding='utf-8').write(pbase)
    print('项目包基座已加入显式 set_matcher 注入点')
else:
    print('项目包基座已有注入点（幂等）')

pmod = open(WD + '_pro_py_module.py', encoding='utf-8').read()
pmod = pmod.replace('__SELFTEST_V2__', SELFTEST)
pmod = pmod.replace('PRO_PY_MANIFEST = {',
    'PRO_PY_BASE_SHA = "' + hashlib.sha256(pbase.encode('utf-8')).hexdigest()[:16] + '"\nPRO_PY_MANIFEST = {')
ALL_JSON = open(WD+'/_rules_all.json',encoding='utf-8').read()
pmod = pmod.replace('__ALL_RULES__', ALL_JSON)
pmod = pmod.replace('__BASE_SHA__', hashlib.sha256(pbase.encode('utf-8')).hexdigest()[:16])
pmod = pmod.replace('__BASELINE_SHA__', BASELINE_SHA)
pmod = pmod.replace('__STAGE__', STAGE['stage']).replace('__RC__', str(RL['relation_count']))
pmod = pmod.replace('__FILE_SHA__', hashlib.sha256((BASE_SHA + pmod).encode('utf-8')).hexdigest()[:16])

BOOTSTRAP = '''# -*- coding: utf-8 -*-
"""Mathematician Pro v0.3.0 alpha (Axiom) · 项目包 Pro 层（import math_expert 基座）。"""
import sys, re, json as _json, hashlib as _hashlib, itertools as _itertools
import math_expert as _b
__M1_BOOT__
SYSTEM, Rule, ASK_TAG = _b.SYSTEM, _b.Rule, _b.ASK_TAG
NUM, UNIT_TABLE = _b.NUM, _b.UNIT_TABLE
ask_type, split_subquestions = _b.ask_type, _b.split_subquestions
def _b_main(argv=None):
    old = sys.argv[:]
    sys.argv = [old[0]] + list(argv or [])
    try: return _b.main()
    finally: sys.argv = old
'''
for line in ('import json as _json', 'import hashlib as _hashlib', 'import itertools as _itertools'):
    pmod = pmod.replace(line + '\n', '', 1)
pmod = pmod.replace('        return main(argv)\n', '        return _b_main(argv)\n')
pmod = pmod.replace("'injection':'InferenceEngine.set_matcher','report_version':PRO_PY_REPORT,",
                    "'injection':'InferenceEngine.set_matcher','report_version':PRO_PY_REPORT,\n  'platform':'sujiao_math_expert 项目包 Pro 层',")
ENTRY = '''if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(pro_main())
'''
BOOTSTRAP = BOOTSTRAP.replace('__M1_BOOT__', M1_BOOT)
open(PROJ + 'pro_py.py', 'w', encoding='utf-8').write(BOOTSTRAP + pmod + '\n' + ENTRY)
print('生成', PROJ + 'pro_py.py', len((BOOTSTRAP + pmod + ENTRY).encode('utf-8')), '字节')

mf = {
  'version':'Mathematician Pro v0.3.0 alpha','codename':'Axiom','platform':'sujiao_math_expert 项目包',
  'module':'pro_py.py','base':'math_expert.py（已加 set_matcher 注入点）',
  'base_sha256':hashlib.sha256(pbase.encode('utf-8')).hexdigest()[:16],
  'module_sha256':hashlib.sha256((BOOTSTRAP+pmod+ENTRY).encode('utf-8')).hexdigest()[:16],
  'rules':len(json.load(open(WD+'_rules.json',encoding='utf-8'))) + len(json.load(open(WD+'_rules_extra.json',encoding='utf-8'))['rules']),
  'rules_ext':len(json.load(open(WD+'_rules_extra.json',encoding='utf-8'))['rules']),
  'selftest':json.loads(SELFTEST)['total'],'injection':'InferenceEngine.set_matcher','report_version':'3.0',
  'fallback_enabled':False,'fallback_contract':'0.1',
  'migration_stage':STAGE['stage'],'legacy_enabled':True,'relation_count':RL['relation_count'],'eval_ir_version':'0.1',
  'answer_freeze':True,'baseline_sha256':BASELINE_SHA,'engine_layers_extra':['OBSERVE']
}
json.dump(mf, open(WD+'_manifest_proj_py.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('manifest', mf['base_sha256'], mf['module_sha256'])
