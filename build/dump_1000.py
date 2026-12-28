# -*- coding: utf-8 -*-
"""Python 单文件版 + 项目包版对 1000 道独立题的求解 dump。"""
import importlib.util, json, sys
sys.path.insert(0,'/data/workspace/sujiao_math_expert')
WD='/data/workspace/web_build_pro'
D=json.load(open(WD+'/_1000_cases.json',encoding='utf-8'))
TARGETS=[('单文件版','/data/workspace/Mathematician_Pro_v0.2.0-beta.py','_1000_py_dump.json'),
         ('项目包版','/data/workspace/sujiao_math_expert/pro_py.py','_1000_proj_dump.json')]
for name,path,out in TARGETS:
    sp=importlib.util.spec_from_file_location('m_'+out.split('_')[2],path)
    m=importlib.util.module_from_spec(sp); sys.modules[sp.name]=m
    try: sp.loader.exec_module(m)
    except SystemExit: pass
    f=m.pro_solve
    res=[]
    for c in D['cases']:
        try:
            r=f(c['q'])
            res.append({'id':c['id'],'ok':bool(r.get('ok')),'rule':str(r.get('rule') or ''),
                        'result':str(r.get('result') or ''),'answer':str(r.get('answer') or '')})
        except Exception as e:
            res.append({'id':c['id'],'ok':False,'rule':'','result':'','answer':'',
                        'exc':str(e)[:80]})
    json.dump(res,open(WD+'/'+out,'w',encoding='utf-8'),ensure_ascii=False)
    print(name,'dump',len(res),'ok',sum(1 for x in res if x['ok']))
