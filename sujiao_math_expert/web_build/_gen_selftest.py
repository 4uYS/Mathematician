# -*- coding: utf-8 -*-
import json
base=json.load(open('_baseline.json',encoding='utf-8'))
qs=[{'q':b['question'],'result':b['result'],'answer':b['answer'],'ok':b['ok'],
     'multi':b['multi'],'sub_count':b['sub_count']} for b in base]
json.dump({'title':'浏览器端自检题库','total':len(qs),'cases':qs},
          open('_selftest.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('自检题量',len(qs))
