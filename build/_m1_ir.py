# -*- coding: utf-8 -*-
"""M1 · 条件 IR v2 观测层（旁路，零行为变化）。

本模块不参与任何求解决策：只把题干编译成 L2 条件 IR 草案，
并产出「命中槽位 / 未用数字 / 角色 / 量纲 / 所求」观察，供报告与 CI 使用。
与浏览器端 _m1_ir.js 完全对称（同一规范化串 → 同一 IR 哈希）。
"""
import json as _json
import re as _re

M1_VERSION = '2.0-m1'
M1_STAGE = 'M1'
M1_NOTE = '观测层不参与求解决策；legacy 500 条规则路径保持原样'

NUM = r'\d+(?:\.\d+)?'
_UNITS = ['平方厘米','平方分米','平方米','平方千米','公顷','立方厘米','立方分米','立方米',
          '毫升','升','千米','分米','厘米','毫米','米','千克','克','吨','万元','元','角','分',
          '小时','分钟','秒','天','周','年','岁','千米/时','米/分','米/秒','每小时','每分钟',
          '页','本','只','个','头','辆','棵','支','袋','箱','件','套','台','根','排','层','包',
          '盒','瓶','枚','间','桌','题','次','人','朵','块','张','条','幅','颗','株','度']
_UNIT_RE = _re.compile('(' + '|'.join(_re.escape(u) for u in sorted(_UNITS, key=len, reverse=True)) + ')')
_ANCHORS = ['相距','两地','比例尺','图上','实际','周长','半径','直径','面积','体积','表面积',
            '一共','共','每','比','倍','占','还剩','剩下','相遇','追上','合作','各','分别',
            '每小时','每分钟','单价','平均','折','利率','利息','节约','减少','增加','中点',
            '外沿','两端','在两边','阴影','之间','最大','内切','内接','无盖','展开','削成','全长']
_SCENE = _re.compile(r'科技节|展板|星期天|放学后|在家|去超市|小明家|爸爸用|卷尺|量了量|秋天|收割|学校|商场|商店')
_ROLE = {
    'units': r'腿|脚|轮子|轮|足',
    'money': r'元|角|块钱|万元',
    'count': r'个头|头|只|辆|本|张|题|天|次|人|个|朵|棵|支|袋|箱|件|套|台|根|排|层|包|盒|瓶|枚|间|桌',
    'amount': r'千克|克|吨|千米|厘米|分米|毫米|米|升|毫升|页'
}
_FILLER = _re.compile(r'^(?:共有|一共|共|有|是|为|了|得|长|宽|高|量|到|约|大约|正好|已经|还要|需要|要|把|从|在|和|与|的)*')


def m1_hash(s):
    """FNV-1a 32 位按 Unicode 码点，与既有 input_hash 口径一致。"""
    h = 2166136261
    for ch in str(s):
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return format(h, '08x')


def _dim(unit):
    u = unit or ''
    if _re.search(r'平方|公顷', u): return 'L2'
    if _re.search(r'立方|升|毫升', u): return 'L3'
    if _re.search(r'千米/|米/分|米/秒|每小时|每分钟', u): return 'V'
    if _re.search(r'千米|米|分米|厘米|毫米', u): return 'L'
    if _re.search(r'千克|克|吨', u): return 'M'
    if _re.search(r'元|角|万元', u): return 'C'
    if _re.search(r'小时|分钟|秒|天|周|年|岁', u): return 'T'
    return 'N'


def _role(before, after, unit):
    near = (before or '')[-6:] + '|' + (after or '')[:3] + (unit or '')
    if _re.search(_ROLE['units'], near): return 'units'
    if _re.search(_ROLE['money'], near): return 'money'
    if _re.search(_ROLE['count'], near): return 'count'
    if _re.search(_ROLE['amount'], near): return 'amount'
    return 'other'


def _ask(qs, text):
    q = ' '.join(qs) or text
    if _re.search(r'阴影|之间(?:的部分)?|边角料|挖去', q): return {'target': '阴影面积', 'dim': 'L2'}
    if _re.search(r'比例尺', q): return {'target': '比例尺', 'dim': 'R'}
    if _re.search(r'百分之几|几分之几|占', q): return {'target': '分率', 'dim': 'P'}
    if _re.search(r'表面积|至少.*材料|无盖', q): return {'target': '表面积', 'dim': 'L2'}
    if _re.search(r'体积|容积|多少立方', q): return {'target': '体积', 'dim': 'L3'}
    if _re.search(r'周长|走一圈|绕.*一圈|针尖', q): return {'target': '周长', 'dim': 'L'}
    if _re.search(r'面积|占地|铺|覆盖|多少平方', q): return {'target': '面积', 'dim': 'L2'}
    if _re.search(r'各(?:有多少|有|多少|需|要)|分别', q): return {'target': '各量', 'dim': 'N'}
    if _re.search(r'够吗|够不够', q): return {'target': '比较结论', 'dim': 'N'}
    return {'target': '其他', 'dim': 'N'}


def compile_ir_v2(text):
    """题干 → L2 条件 IR 草案。纯观测，无副作用。"""
    text = str(text or '')
    raw = _re.sub(r'[【】\[\]]', '', text)
    chunks = [c.strip() for c in _re.split(r'[，,。；;！!\n]+', raw.replace('？', '？\n').replace('?', '？\n')) if c.strip()]
    clauses, qs, scene_dropped, quantities = [], [], [], []
    qidx = 0
    for c in chunks:
        is_q = ('？' in c or _re.search(r'多少|几[时天个本只棵辆题排段次倍]|求|吗|够不够|是什么', c))
        anchor = next((a for a in _ANCHORS if a in c), '')
        clauses.append({'idx': qidx, 'text': c, 'anchor': anchor,
                        'is_question': bool(is_q), 'is_scene': bool(_SCENE.search(c)) and not _re.search(NUM, c)})
        qidx += 1
        if is_q:
            qs.append(c)
            continue
        if clauses[-1]['is_scene']:
            scene_dropped.append(c)
            continue
        for m in _re.finditer(r'(' + NUM + r')\s*' + _UNIT_RE.pattern + r'?', c):
            val, unit = m.group(1), m.group(2) or ''
            before = _FILLER.sub('', c[:m.start()])[-8:]
            after = c[m.end():m.end() + 6]
            quantities.append({
                'id': 'q%d' % (len(quantities) + 1), 'value': val, 'unit': unit,
                'dim': _dim(unit), 'role': _role(before, after, unit),
                'anchor': anchor or (before or after).replace('，', '').strip()[:8],
                'clause': qidx - 1, 'source': 'explicit'})
    ir = {
        'ir_version': M1_VERSION, 'text': text, 'hash': m1_hash(text),
        'clauses': clauses,
        'quantities': quantities,
        'ask': _ask(qs, text),
        'digits': _re.findall(NUM, text),
        'scene_dropped': scene_dropped,
        'relations': [], 'derived': [],
        'multi': len(qs) > 1
    }
    return ir


def canonical(ir):
    return _json.dumps(ir, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def observe(text, out=None):
    """产出观察报告。out 可为 pro_solve 结果；仅读取，不修改。"""
    ir = compile_ir_v2(text)
    rep = (out or {}).get('report') or {}
    hit = rep.get('hit_record') or {}
    used = [str(x) for x in (hit.get('used_digits') or rep.get('used_digits') or [])]
    unused = [str(x) for x in (hit.get('unused_digits') or rep.get('unused_digits') or [])]
    if not used and not unused:
        unused = list(ir['digits'])
    return {
        'm1_version': M1_VERSION, 'migration_stage': M1_STAGE,
        'ir_hash': m1_hash(canonical(ir)), 'input_hash': ir['hash'],
        'ir': ir,
        'quantity_count': len(ir['quantities']),
        'roles': sorted({q['role'] for q in ir['quantities']}),
        'dims': sorted({q['dim'] for q in ir['quantities']}),
        'hit_slots': [b.get('slot') for b in (rep.get('bindings') or []) if b.get('slot')],
        'used_digits': used, 'unused_digits': unused,
        'scene_dropped': ir['scene_dropped'],
        'decision': 'none', 'note': M1_NOTE,
        'output_unchanged': True,
        'fallback': {'contract':'0.1','enabled':False,'trigger':'rule_miss_only',
                     'decision':'none','note':'受约束假设式兜底已立契约，M4 前不参与求解；默认关闭'}
    }
