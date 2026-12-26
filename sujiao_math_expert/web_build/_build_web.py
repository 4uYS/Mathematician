# -*- coding: utf-8 -*-
"""把 WASM 二进制、规则库、常量与 JS 引擎填充为可测试的引擎文件（及后续单文件 HTML）。"""
import json, base64, sys

def filled_engine():
    js = open('_engine.js', encoding='utf-8').read()
    const = json.dumps(json.load(open('_const.json', encoding='utf-8')), ensure_ascii=False, separators=(',', ':'))
    rules = json.dumps(json.load(open('_rules.json', encoding='utf-8')), ensure_ascii=False, separators=(',', ':'))
    b64 = base64.b64encode(open('_kernel.wasm', 'rb').read()).decode()
    js = js.replace('__CONST_JSON__', const).replace('__RULES_JSON__', rules).replace('__WASM_B64__', b64)
    return js

if __name__ == '__main__':
    open('_engine.filled.js', 'w', encoding='utf-8').write(filled_engine())
    print('生成 _engine.filled.js')
