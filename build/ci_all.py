# -*- coding: utf-8 -*-
"""Mathematician Pro 全通道 CI：浏览器端 + Python 单文件版 + 项目包，一条命令跑完。"""
import subprocess, sys
steps = [
    ('M0/M1 门（基线不可变 · 三端 IR v2 · 观测零影响）', ['python3','ci_m1.py']),
    ('M2 门（50 Spec 双轨 · 6 类归因 · 9 环故障注入）', ['python3','ci_m2.py']),
    ('M3 门（8 剪枝 · no_candidate · FI 29 · gold 160 口径）', ['python3','ci_m3.py']),
    ('扩展规则跨端正则兼容', ['python3','-c',
      "import subprocess,json,sys;d=json.loads(subprocess.run(['node','_check_js_regex.js'],capture_output=True,text=True).stdout);"
      "print('规则 %d，JS 可编译 %d，不兼容 %d'%(d['total'],len(d['ok']),len(d['bad'])));"
      "sys.exit(1 if d['bad'] else 0)"]),
    ('浏览器端 Pro CI', ['python3','ci_pro.py']),
    ('Python 版 CI（含三端逐题比对）', ['python3','ci_pro_py.py']),
    ('扩展用例三端验收', ['python3','ci_ext_cases.py']),
    ('项目包 Pro CI', ['python3','pro_py.py','--ci'], '/data/workspace/sujiao_math_expert'),
    ('项目包基座 CLI 可用', ['python3','math_expert.py','-q','一个圆的半径是3厘米，它的周长是多少厘米？','--json'], '/data/workspace/sujiao_math_expert'),
]
ok = True
for item in steps:
    name, cmd = item[0], item[1]
    cwd = item[2] if len(item) > 2 else '/data/workspace/web_build_pro'
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    good = p.returncode == 0
    print(('[OK] ' if good else '[FAIL] ') + name)
    if p.stdout.strip(): print('   ' + p.stdout.strip().splitlines()[-1][:200])
    if not good:
        print('   ' + (p.stderr or p.stdout)[:500]); ok = False
print('CI ALL', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
