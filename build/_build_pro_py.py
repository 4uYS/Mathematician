# -*- coding: utf-8 -*-
"""构建 Mathematician Pro v0.2.0 beta · Python 单文件版（本地，不部署）。
与浏览器端 _engine_base_v2.js 对称：在 InferenceEngine 上做显式 set_matcher 注入点。"""
import json, hashlib, re

COMMON_M1 = "\n# ---- M1 观测层：独立命名空间（exec 隔离，零污染全局，零行为变化） ----\nimport types as _types\n_M1_SRC = %r\n_M1_G = {}\nexec(compile(_M1_SRC, '<M1观测层>', 'exec'), _M1_G)\nM1 = _types.SimpleNamespace(**{_k: _M1_G[_k] for _k in\n    ('compile_ir_v2','observe','canonical','m1_hash','M1_VERSION','M1_STAGE','M1_NOTE')})\n"

BASE = open('/data/workspace/专家系统_单文件版.py', encoding='utf-8').read()
MOD = open('_pro_py_module.py', encoding='utf-8').read()
SELFTEST = open('_selftest_v2.json', encoding='utf-8').read()
BASELINE_SHA = json.load(open('baseline_v0.2.0.json',encoding='utf-8'))['snapshot_sha256']
STAGE = json.load(open('_stage.json',encoding='utf-8'))
RL = json.load(open('relations.json',encoding='utf-8'))
M1_SRC = open('_m1_ir.py', encoding='utf-8').read()
M1_BOOT = (COMMON_M1 % (M1_SRC,))

# 1) 显式依赖注入点（不是 monkeypatch 全局函数，是实例级 matcher）
a = '    def match_with_trace(self, text: str) -> tuple[Rule | None, dict, list]:'
b = '    def match_with_trace_core(self, text: str) -> tuple[Rule | None, dict, list]:'
assert BASE.count(a) == 1, BASE.count(a)
BASE = BASE.replace(a, b)
anchor = '    def match(self, text: str) -> tuple[Rule | None, dict]:'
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
assert BASE.count(anchor) == 1
BASE = BASE.replace(anchor, inject + anchor)

# 2) MathExpertSystem 转发注入点
a2 = '    def _solve_subquestions(self, problem, scene, segs, mode, answer_only, verify):'
b2 = '''    def set_matcher(self, fn): return self.engine.set_matcher(fn)
    def get_matcher(self): return self.engine.get_matcher()

    def _solve_subquestions(self, problem, scene, segs, mode, answer_only, verify):'''
assert BASE.count(a2) == 1
BASE = BASE.replace(a2, b2)

# 3) 入口改为 pro_main
a3 = '''if __name__ == "__main__":
    _rc = main()
    if not is_notebook_env():
        sys.exit(_rc)'''
# 基座入口位于文件中部，Pro 层拼在其后 → 把入口移到最后，避免 pro_main 未定义
assert BASE.count(a3) == 1, BASE.count(a3)
BASE = BASE.replace(a3, '# <<PRO_MAIN_ENTRY>>')
SINGLE_OLD = 'SINGLE_NAME = "专家系统_单文件版.py"'
SINGLE_NEW = 'SINGLE_NAME = "Mathematician_Pro_v0.2.0-beta.py"'
assert BASE.count(SINGLE_OLD) == 1
BASE = BASE.replace(SINGLE_OLD, SINGLE_NEW)
MAIN_ENTRY = '''if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # 非 UTF-8 终端兜底
    except Exception:
        pass
    _rc = pro_main()          # Mathematician Pro v0.2.0 beta (Ratio) 入口，兼容原 CLI
    if not is_notebook_env():
        sys.exit(_rc)
'''
assert MAIN_ENTRY.count('pro_main') == 1

# 4) 拼接 Pro 层（题库单一真源嵌入）
assert MOD.count('__SELFTEST_V2__') == 1
MOD = MOD.replace('__SELFTEST_V2__', SELFTEST)
MOD = MOD.replace('PRO_PY_MANIFEST = {', 'PRO_PY_BASE_SHA = "__BASE_SHA__"\nPRO_PY_MANIFEST = {')
BASE_SHA = hashlib.sha256(BASE.encode('utf-8')).hexdigest()[:16]
ALL_JSON = open('_rules_all.json',encoding='utf-8').read()
MOD = MOD.replace('__ALL_RULES__', ALL_JSON)
MOD = MOD.replace('__BASE_SHA__', BASE_SHA)
# file_sha256 为产物自引用字段，写入「构建时基座+模块」的稳定派生值，CI 单独校验产物哈希
MOD = MOD.replace('__FILE_SHA__', hashlib.sha256((BASE_SHA + MOD).encode('utf-8')).hexdigest()[:16])

MOD = MOD.replace('__BASELINE_SHA__', BASELINE_SHA)
MOD = MOD.replace('__STAGE__', STAGE['stage']).replace('__RC__', str(RL['relation_count']))
OUT = BASE + '\n' + MOD + '\n' + M1_BOOT + '\n' + MAIN_ENTRY
assert OUT.rstrip().endswith('sys.exit(_rc)')
path = '/data/workspace/Mathematician_Pro_v0.2.0-beta.py'
open(path, 'w', encoding='utf-8').write(OUT)

manifest = {
  'version':'Mathematician Pro v0.3.0 alpha','channel':'Pro','stage':'alpha','codename':'Axiom',
  'platform':'Python 单文件版','runtime':'Python 3 + sympy（仅标准库与 sympy）',
  'rules':len(json.load(open('_rules.json',encoding='utf-8'))) + len(json.load(open('_rules_extra.json',encoding='utf-8'))['rules']),
  'rules_ext':len(json.load(open('_rules_extra.json',encoding='utf-8'))['rules']),
  'selftest':json.loads(SELFTEST)['total'],
  'base_sha256':hashlib.sha256(BASE.encode('utf-8')).hexdigest()[:16],
  'module_sha256':hashlib.sha256(MOD.encode('utf-8')).hexdigest()[:16],
  'file_sha256':hashlib.sha256(OUT.encode('utf-8')).hexdigest()[:16],
  'injection':'InferenceEngine.set_matcher','report_version':'3.0',
  'fallback_enabled':False,'fallback_contract':'0.1',
  'engine_layers':['SYMPY_KERNEL','RENDER','RULES','IR','SEMANTICS','BIND','NORMALIZE','COREF','REPORT','RULELAB','OBSERVE'],
  'migration_stage':STAGE['stage'],'legacy_enabled':True,'relation_count':RL['relation_count'],'eval_ir_version':'0.1',
  'answer_freeze':True,'baseline_sha256':BASELINE_SHA,
  'cli':['--report','--trace','--nearest','--prune','--selftest','--ci','--adversarial','--paraphrase','--manifest','--version','--add-rule','--remove-rule','--observe'],
  'source':'专家系统_单文件版.py（基座）+ _pro_py_module.py（Pro 层）'
}
json.dump(manifest, open('_manifest_pro_py.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('生成', path, len(OUT.encode('utf-8')), '字节 | file_sha', manifest['file_sha256'])
