# -*- coding: utf-8 -*-
"""Sketch 0.1 · 图形描述语言解析器（Python 版，与浏览器端 _sketch.js 行为一致）。

    parse_sketch(xml) -> dict(ok, ir, errors, checks)
    ir['derived_text'] 交给 math_expert.solve 即可解看图题。
"""
import re
import xml.etree.ElementTree as ET

SHAPES = {'square','rect','circle','semicircle','sector','ring','triangle',
          'parallelogram','trapezoid','polygon','cylinder','cone','cuboid','cube','net',
          'line','bar-model','chart'}
CONTAINERS = {'scene','head','group'}
ANNOT = {'dim','label','right-angle','tick','parallel','angle','shade','region'}
CHILD_TAGS = {'segment','bracket','item','axis'}
KNOWN_ATTR = {'id','version','unit','pi','precision','r','d','side','w','h','base',
              'height','a','b','c','n','r-outer','r-inner','angle','length','value',
              'times','label','text','of','minus','target','quantity','item','type',
              'inscribed-in','circumscribed-about','concentric-with','tangent-to',
              'center-of','cut-from','same-as','half-of','divided-into','at','op',
              'from','to','axis'}
QUANTITY = {'area','perimeter','volume','surface-area','value','count','ratio','percent'}
UNIT_CN = {'cm':'厘米','m':'米','dm':'分米','mm':'毫米','km':'千米'}
SHAPE_CN = {'square':'正方形','rect':'长方形','circle':'圆','semicircle':'半圆',
            'sector':'扇形','ring':'圆环','triangle':'三角形','parallelogram':'平行四边形',
            'trapezoid':'梯形','polygon':'正多边形','cylinder':'圆柱','cone':'圆锥',
            'cuboid':'长方体','cube':'正方体','net':'展开图','line':'线段',
            'bar-model':'线段图','chart':'统计图','group':'组合图形'}
REL_KEYS = ['inscribed-in','circumscribed-about','concentric-with','tangent-to',
            'center-of','cut-from','same-as','half-of','divided-into','of','type']
REF_KEYS = ['inscribed-in','circumscribed-about','concentric-with','tangent-to',
            'center-of','cut-from','same-as','half-of','of']
PROP_KEYS = ['r','d','side','w','h','base','height','a','b','c','n',
             'r-outer','r-inner','angle','length','value','times']


def _num(s):
    if s is None or s == '': return None
    s = str(s).strip()
    if re.fullmatch(r'\d+(\.\d+)?/\d+(\.\d+)?', s):
        a, b = s.split('/'); return float(a) / float(b)
    if re.fullmatch(r'\d+(\.\d+)?\s*π', s): return float(s.replace('π',''))
    try:
        v = float(s); return v
    except ValueError:
        return None


def _txt(v):
    if v is None: return ''
    if float(v).is_integer(): return str(int(v))
    return str(round(float(v), 6))


def _q(v, u): return _txt(v) + u


def _phrase(sp):
    P, u, t = sp['props'], sp['unit_cn'], sp['type']
    if t == 'square': return f"一个正方形边长{_q(P.get('side'),u)}"
    if t == 'rect': return f"一个长方形长{_q(P.get('w'),u)}、宽{_q(P.get('h'),u)}"
    if t == 'circle':
        return '一个圆' + (f"半径{_q(P['r'],u)}" if 'r' in P else f"直径{_q(P['d'],u)}" if 'd' in P else '')
    if t == 'semicircle': return f"一个半圆半径{_q(P.get('r'),u)}"
    if t == 'sector': return f"一个扇形半径{_q(P.get('r'),u)}、圆心角{_txt(P.get('angle'))}度"
    if t == 'ring': return f"一个圆环外圆半径{_q(P.get('r-outer'),u)}、内圆半径{_q(P.get('r-inner'),u)}"
    if t == 'triangle': return f"一个三角形底{_q(P.get('base'),u)}、高{_q(P.get('height'),u)}"
    if t == 'trapezoid': return f"一个梯形上底{_q(P.get('a'),u)}、下底{_q(P.get('b'),u)}、高{_q(P.get('height'),u)}"
    if t == 'cylinder': return f"一个圆柱底面半径{_q(P.get('r'),u)}、高{_q(P.get('h'),u)}"
    if t == 'cone': return f"一个圆锥底面半径{_q(P.get('r'),u)}、高{_q(P.get('h'),u)}"
    if t == 'cube': return f"一个正方体棱长{_q(P.get('side'),u)}"
    if t == 'cuboid': return f"一个长方体长{_q(P.get('w'),u)}、宽{_q(P.get('h'),u)}、高{_q(P.get('depth',0),u)}"
    return f"一个{SHAPE_CN.get(t,t)}"


def parse_sketch(xml):
    errors, checks, derived = [], [], []
    try:
        doc = ET.fromstring(xml)
    except ET.ParseError as e:
        return {'ok':False,'ir':None,'errors':[f'XML 解析失败：{e}'],'checks':[]}
    if doc.tag.lower() != 'sketch':
        return {'ok':False,'ir':None,'errors':['缺少根元素 <sketch>'],'checks':[]}
    A = {k.lower():v for k,v in doc.attrib.items()}
    meta = {'version':A.get('version','0.1'),'unit':A.get('unit','cm'),
            'pi':A.get('pi','keep'),
            'precision':_num(A.get('precision')) if A.get('precision') is not None else None,
            'title':'','problem':''}
    ir = {'meta':meta,'title':'','problem':'','shapes':[],'regions':[],'norms':[],
          'asks':[],'charts':[],'derived_text':'','derived_log':derived}

    def walk(nodes):
        for nd in nodes:
            t = nd.tag.lower(); at = {k.lower():v for k,v in nd.attrib.items()}
            text = (nd.text or '').strip()
            if t == 'title': ir['title'] = meta['title'] = text; continue
            if t == 'problem': ir['problem'] = meta['problem'] = text; continue
            if t == 'ask':
                ir['asks'].append({'target':at.get('target',''),
                                   'quantity':at.get('quantity','area'),
                                   'item':at.get('item','')}); continue
            if t in CONTAINERS: walk(list(nd)); continue
            if t in CHILD_TAGS: continue
            if t not in SHAPES and t not in ANNOT:
                errors.append(f'未知标签 <{t}>'); continue
            for k in at:
                if k not in KNOWN_ATTR: errors.append(f'<{t}> 未知属性 {k}（将被忽略）')
            if t in ANNOT:
                if t in ('shade','region'):
                    op = 'difference' if t == 'shade' else at.get('op','difference')
                    if op not in ('union','intersection'): op = 'difference'
                    ir['regions'].append({'id':at.get('id',''),'op':op,
                        'of':at.get('of',at.get('a','')),
                        'minus':[x.strip() for x in (at.get('minus',at.get('b','')).split(',')) if x.strip()]})
                else: ir['norms'].append({'type':t,'attrs':at})
                continue
            sp = {'id':at.get('id',''),'type':t,'props':{},'relations':{},
                  'derived':[],'unit':at.get('unit',meta['unit']),
                  'unit_cn':UNIT_CN.get(at.get('unit',meta['unit']),at.get('unit',meta['unit'])),
                  'label':at.get('label','')}
            for k in PROP_KEYS:
                if k in at and _num(at[k]) is not None: sp['props'][k] = _num(at[k])
            for k in REL_KEYS:
                if k in at: sp['relations'][k] = at[k]
            ir['shapes'].append(sp)
            if len(list(nd)): walk(list(nd))
            if t in ('bar-model','chart'):
                ir['charts'].append({'id':sp['id'],'type':t,
                    'items':[{'label':c.attrib.get('label',''),'value':_num(c.attrib.get('value')),
                              'of':c.attrib.get('of',''),'times':_num(c.attrib.get('times'))}
                             for c in nd if c.tag.lower()=='item'],
                    'segments':[{'id':c.attrib.get('id',''),'label':c.attrib.get('label',''),
                                 'value':_num(c.attrib.get('value')),'of':c.attrib.get('of',''),
                                 'times':_num(c.attrib.get('times'))}
                                for c in nd if c.tag.lower()=='segment'],
                    'brackets':[{'id':c.attrib.get('id',''),
                                 'of':[x.strip() for x in c.attrib.get('of','').split(',')]}
                                for c in nd if c.tag.lower()=='bracket']})
    walk(list(doc))

    extras = []
    for c in ir['charts']:
        extras += [{'id':g['id'],'type':'bracket'} for g in c['brackets'] if g['id']]
    ids, dup = set(), []
    for s in ir['shapes'] + ir['regions'] + extras:
        if s['id']:
            if s['id'] in ids: dup.append(s['id'])
            ids.add(s['id'])
    for dd in dup: errors.append(f'id 重复：{dd}')
    for s in ir['shapes']:
        for k,v in s['relations'].items():
            if k in REF_KEYS and v and v not in ids:
                errors.append(f"<{s['type']} id=\"{s['id']}\"> 的 {k}=\"{v}\" 引用了不存在的 id")
    for g in ir['regions']:
        for v in [g['of']] + g['minus']:
            if v and v not in ids: errors.append(f"阴影 {g['id']} 引用了不存在的 id：{v}")
    for a in ir['asks']:
        if a['target'] and a['target'] not in ids:
            errors.append(f"<ask> 的 target=\"{a['target']}\" 不存在")
        if a['quantity'] not in QUANTITY: errors.append(f"未知所求 quantity=\"{a['quantity']}\"")
    if meta['version'] != '0.1': errors.append(f"暂不支持 version=\"{meta['version']}\"，本解析器为 Sketch 0.1")
    us = {s['unit'] for s in ir['shapes'] if s['unit']}
    if len(us) > 1: errors.append(f"同一图中出现多个长度/计数单位：{'、'.join(sorted(us))}；请在 <problem> 中明确换算")
    for s in ir['shapes']:
        if 'r' in s['props'] and 'd' in s['props']:
            errors.append(f"<{s['type']} id=\"{s['id']}\"> 同时给了 r 与 d，请只给一个（另一个可推导）")
    checks.append(f"标签 {len(ir['shapes'])} 个 / 阴影与区域 {len(ir['regions'])} 个 / 所求 {len(ir['asks'])} 项")

    by = lambda i: next((s for s in ir['shapes'] + ir['regions'] if s['id'] == i), None)
    def setd(sp, k, v, why):
        if k not in sp['props'] and v is not None:
            sp['props'][k] = v
            sp['derived'].append(f"{k}={_txt(v)}（由 {why} 推导）")
            derived.append(f"{sp['id'] or sp['type']}.{k}={_txt(v)} ← {why}")
    for s in ir['shapes']:
        R, P = s['relations'], s['props']
        host = by(R['inscribed-in']) if 'inscribed-in' in R else None
        if host and 'props' in host:
            hp = host['props']
            if host['type'] == 'square' and 'side' in hp: setd(s,'d',hp['side'],f"内切于正方形 {host['id']}")
            if host['type'] == 'rect' and 'w' in hp and 'h' in hp:
                setd(s,'d',min(hp['w'],hp['h']),f"内切于长方形 {host['id']}（取较短边）")
            if host['type'] == 'circle' and 'r' in hp:
                setd(s,'side',hp['r']*2**0.5,f"内接于圆 {host['id']}")
        if 'circumscribed-about' in R and by(R['circumscribed-about']):
            h = by(R['circumscribed-about'])
            if s['type'] == 'circle' and 'side' in h.get('props',{}):
                setd(s,'d',h['props']['side'],f"外接于正方形 {h['id']}")
        if 'concentric-with' in R and by(R['concentric-with']):
            h = by(R['concentric-with'])
            if 'r' in h.get('props',{}): setd(s,'r-inner',h['props']['r'],f"与 {h['id']} 同心")
        if 'half-of' in R and by(R['half-of']):
            h = by(R['half-of'])
            if 'r' in h.get('props',{}): setd(s,'r',h['props']['r'],f"是 {h['id']} 的一半（半径相同）")
        if 'of' in R and by(R['of']):
            h = by(R['of'])
            if P.get('times') is not None and h.get('props',{}).get('value') is not None:
                setd(s,'value',h['props']['value']*P['times'],f"是 {h['id']} 的 {_txt(P['times'])} 倍")
        if 'r' in P and 'd' not in P and s['type'] in ('circle','semicircle','sector','cylinder','cone'):
            s['derived'].append(f"d={_txt(2*P['r'])}（由半径推导）")
        if 'd' in P and 'r' not in P and s['type'] in ('circle','semicircle','sector','cylinder','cone'):
            setd(s,'r',P['d']/2,'直径的一半')
    checks.append('关系推导 ' + str(len(derived)) + (' 项：'+ '；'.join(derived) if derived else ' 项'))

    ir['derived_text'] = derived_text(ir)
    return {'ok':not errors,'ir':ir,'errors':errors,'checks':checks}


def derived_text(ir):
    meta = ir['meta']; P = []; u = UNIT_CN.get(meta['unit'] or '', meta['unit'] or '')
    m = re.search(r'π\s*[取=]\s*([\d.]+)|圆周率是\s*([\d.]+)', ir['problem'] or '')
    if m: P.append(f"π取{m.group(1) or m.group(2)}")
    elif meta['pi'] and meta['pi'] != 'keep': P.append(f"π取{meta['pi']}")
    if meta['precision'] is not None:
        P.append('得数保留' + ('整数' if meta['precision'] == 0 else f"{_txt(meta['precision'])}位小数"))
    for w in ['无盖','侧面展开','得数保留整数']:
        if w in (ir['problem'] or '') and w not in P: P.append(w)
    cutCone = '削成一个最大的圆锥' in (ir['problem'] or '')

    BM = next((c for c in ir['charts'] if c['type'] == 'bar-model'), None)
    CH = next((c for c in ir['charts'] if c['type'] == 'chart'), None)
    if BM:
        sg = BM['segments']
        if len(sg) >= 2:
            P.append(f"{sg[0]['label'] or '甲'}{_txt(sg[0]['value'])}{u}，{sg[1]['label'] or '乙'}是{sg[0]['label'] or '甲'}的{_txt(sg[1]['times'])}倍")
            P.append(f"两人一共多少{u}")
        return '，'.join(P).replace('，，','，').rstrip('。') + '？'
    if CH:
        P.append('条形统计图：' + '、'.join(f"{i['label']}{_txt(i['value'])}{u}" for i in CH['items']))
        P.append(f"一共多少{u}")
        return '，'.join(P).replace('，，','，').rstrip('。') + '？'

    mains = [s for s in ir['shapes'] if s['type'] in
             ('square','rect','circle','ring','sector','semicircle','trapezoid',
              'triangle','cylinder','cone','cube','cuboid')]
    host = mains[0] if mains else None
    conds = []
    if host: conds.append(_phrase(host))
    for s in mains[1:]:
        if host and (s['relations'].get('inscribed-in') == host['id'] or
                     s['relations'].get('circumscribed-about') == host['id']):
            conds.append(f"里面有一个最大的{SHAPE_CN.get(s['type'],s['type'])}")
        else: conds.append(_phrase(s))
    if cutCone: conds.append('削成一个最大的圆锥')
    netAsk = any(next((s for s in ir['shapes'] if s['id']==a['target']),{}).get('type') == 'net'
                 for a in ir['asks'])
    if netAsk and conds:
        conds[0] = re.sub(r'、高\d+(?:\.\d+)?\s*(?:厘米|米|分米|毫米)', '', conds[0])
    if conds: P.append('，'.join(conds))

    region = ir['regions'][0] if ir['regions'] else None
    wants = []
    for a in ir['asks']:
        tg = next((s for s in ir['shapes']+ir['regions'] if s['id']==a['target']), None)
        w = ''
        if region and a['target'] == region['id']:
            base = next((s for s in ir['shapes'] if s['id']==region['of']), None)
            cut = [next((s for s in ir['shapes'] if s['id']==i), None) for i in region['minus']]
            cut = [c for c in cut if c]
            w = (f"{SHAPE_CN.get(base['type'],'图形')}与{'、'.join(SHAPE_CN.get(c['type'],'图形') for c in cut)}之间阴影部分的面积"
                 if base and cut else '阴影部分的面积')
        elif tg and tg.get('type') == 'net': w = '侧面展开长方形的长'
        elif tg and tg.get('type') == 'chart': w = f"一共是多少{u}"
        elif cutCone and a['quantity'] == 'volume': w = '圆锥的体积'
        elif tg and tg.get('type'):
            cn = SHAPE_CN.get(tg['type'],'图形'); q = a['quantity']
            if q == 'area': w = f"{cn}的面积"
            elif q == 'perimeter': w = f"{cn}的周长"
            elif q == 'volume': w = f"{cn}的体积"
            elif q == 'surface-area': w = f"{cn}的表面积"
            else: w = f"{cn}一共是多少{u}"
        if w: wants.append(w)
    if len(wants) == 1: P.append('求'+wants[0])
    elif len(wants) > 1: P.append(' '.join(f"（{i+1}）求{x}" for i,x in enumerate(wants)))
    return '，'.join(P).replace('，，','，').rstrip('。') + '。'
