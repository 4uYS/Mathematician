# -*- coding: utf-8 -*-
"""第三轮：构建 Pro v0.2.0 beta 引擎（显式注入点 + v3 语义层）+ CI 校验。"""
import json, base64, hashlib, subprocess, sys
STAGE = json.load(open('_stage.json',encoding='utf-8'))
RL = json.load(open('relations.json',encoding='utf-8'))

const = json.dumps(json.load(open('_const.json',encoding='utf-8')), ensure_ascii=False, separators=(',',':'))
rules_all = json.load(open('_rules_all.json',encoding='utf-8'))
rules = json.dumps(rules_all, ensure_ascii=False, separators=(',',':'))
b64 = base64.b64encode(open('_kernel.wasm','rb').read()).decode()
selftest = json.dumps(json.load(open('_selftest_v2.json',encoding='utf-8')), ensure_ascii=False, separators=(',',':'))
js = open('_engine_base_v2.js',encoding='utf-8').read()
js = js.replace('__CONST_JSON__',const).replace('__RULES_JSON__',rules).replace('__WASM_B64__',b64)
mod = open('_pro_module.js',encoding='utf-8').read()
v2 = open('_pro_v2_module.js',encoding='utf-8').read().replace(
    'selftest: null,          // 由构建器注入 SELFTEST_V2', 'selftest: SELFTEST_V2,')
v3 = open('_pro_v3_module.js',encoding='utf-8').read()
anchor = "})(typeof globalThis !== 'undefined' ? globalThis : this);"
assert js.count(anchor)==1
m1 = open('_m1_ir.js',encoding='utf-8').read()
js = js.replace(anchor, mod + '\nconst SELFTEST_V2 = ' + selftest + ';\n' + v2 + '\n' + v3 + '\n' + m1 + '\n' + anchor)
open('_engine_pro_v3.filled.js','w',encoding='utf-8').write(js)

# HTML 全文哈希会与内嵌 manifest 形成自引用（不收敛）；改为校验 HTML 内嵌的
# manifest 字段与本文件一致（版本 / 规则数 / 题库 / 引擎与内核摘要）。
manifest = {
    'version':'Mathematician Pro v0.3.0 alpha','channel':'Pro','stage':'alpha',
    'codename':'Axiom',                     # 内部代号：架构重构起步（L0–L7 / M0–M5）
    'rules':len(rules_all),
    'rules_ext':len(json.load(open('_rules_extra.json',encoding='utf-8'))['rules']),
    'wasm_bytes':len(base64.b64decode(b64)),
    'wasm_sha256':hashlib.sha256(base64.b64decode(b64)).hexdigest()[:16],
    'selftest':json.load(open('_selftest_v2.json',encoding='utf-8'))['total'],
    'engine_sha256':hashlib.sha256(js.encode('utf-8')).hexdigest()[:16],
    'html_check':'ci_embedded_manifest',
    'engine_layers':['WASM_KERNEL','RENDER','RULES','IR','SEMANTICS','BIND','NORMALIZE','COREF','REPORT','RULELAB','OBSERVE'],
    'migration_stage':STAGE['stage'],
    'legacy_enabled':True,
    'relation_count':RL['relation_count'],
    'eval_ir_version':json.load(open('eval_ir.json',encoding='utf-8'))['version'],
    'baseline_sha256':json.load(open('baseline_v0.2.0.json',encoding='utf-8'))['snapshot_sha256'],
    'injection':'SJ.setMatcher',
    'report_version':'3.0', 'answer_freeze':True,
    'fallback_enabled':False,'fallback_contract':'0.1'
}
json.dump(manifest, open('_manifest_v3.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('引擎',len(js),'字节 | manifest',manifest['engine_sha256'])

# CI：单命令跑全部轨道（老板第一轮 #7 的收敛）
CI = r'''# -*- coding: utf-8 -*-
"""Mathematician Pro CI · 一条命令跑完所有轨道，任一失败即退出非 0。"""
import subprocess, sys, json, hashlib
steps = [
    ('引擎语法', ['node','-c','_engine_pro_v3.filled.js']),
    ('统一回归 + 对抗 + 语序 + 绑定', ['node','-e',
      "require('./_engine_pro_v3.filled.js');const P=globalThis.SJ.pro3;"
      "const a=P.regression(),b=P.adversarial(),c=P.paraphraseCheck();"
      "console.log('回归',a.pass+'/'+a.total,'对抗',b.pass+'/'+b.total,'语序',c.pass+'/'+c.total,'错答',c.wrong);"
      "if(a.wrong||b.fail||c.wrong)process.exit(1);"]),
    ('jsdom 交互', ['node','_pro_v3_jsdom_test.js']),
]
ok = True
for name, cmd in steps:
    p = subprocess.run(cmd, capture_output=True, text=True)
    print(('[OK] ' if p.returncode == 0 else '[FAIL] ') + name)
    if p.stdout.strip(): print('   ' + p.stdout.strip().splitlines()[-1][:200])
    if p.returncode: print('   ' + (p.stderr or '')[:400]); ok = False
m = json.load(open('_manifest_v3.json',encoding='utf-8'))
h = open('/data/workspace/Mathematician_Pro_v0.2.0-beta.html',encoding='utf-8').read()
import re
mm = re.search(r'const MANIFEST = (\{.*?\});\n', h, re.S)
emb = json.loads(mm.group(1)) if mm else {}
keys = ['version','rules','selftest','engine_sha256','wasm_sha256','report_version','injection','migration_stage','legacy_enabled','relation_count','eval_ir_version','baseline_sha256','codename','answer_freeze','fallback_enabled','fallback_contract']
if all(emb.get(k) == m.get(k) for k in keys): print('[OK] manifest / HTML 内嵌字段一致性')
else: print('[FAIL] manifest 与 HTML 内嵌字段不一致：' + str([k for k in keys if emb.get(k)!=m.get(k)])); ok = False
print('CI', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
'''
open('ci_pro.py','w',encoding='utf-8').write(CI)
