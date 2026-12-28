# -*- coding: utf-8 -*-
"""构建 Pro 单文件引擎（内嵌 WASM / 规则 / 常量 / 语义层）。"""
import json, base64

def filled():
    js = open('_engine_base.js', encoding='utf-8').read()
    mod = open('_pro_module.js', encoding='utf-8').read()
    const = json.dumps(json.load(open('_const.json', encoding='utf-8')),
                       ensure_ascii=False, separators=(',', ':'))
    rules = json.dumps(json.load(open('_rules.json', encoding='utf-8')),
                       ensure_ascii=False, separators=(',', ':'))
    b64 = base64.b64encode(open('_kernel.wasm', 'rb').read()).decode()
    js = js.replace('__CONST_JSON__', const).replace('__RULES_JSON__', rules).replace('__WASM_B64__', b64)
    anchor = "})(typeof globalThis !== 'undefined' ? globalThis : this);"
    assert js.count(anchor) == 1
    js = js.replace(anchor, mod + '\n' + anchor)
    return js

if __name__ == '__main__':
    s = filled()
    open('_engine_pro.filled.js', 'w', encoding='utf-8').write(s)
    print('生成 _engine_pro.filled.js', len(s), '字节')
