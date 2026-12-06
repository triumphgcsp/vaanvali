import json,sys
src=sys.argv[1] if len(sys.argv)>1 else 'data_live.json'
d=json.load(open(src))
d['cyc']=json.load(open('cyc.json')); d['satDate']='28 Nov 2026'  # satellite and cyclone files are not refreshed automatically yet
a=open('app.html',encoding='utf-8').read().replace('__SATS__',open('sats2.json').read()).replace('__I18N__',open('i18n_data.json',encoding='utf-8').read()).replace('__DATA__',json.dumps(d,separators=(',',':')))
import os; os.makedirs('site',exist_ok=True); open('site/index.html','w',encoding='utf-8').write(a); print('built',len(a))
