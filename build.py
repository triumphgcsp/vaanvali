import json, sys, os, shutil
src = sys.argv[1] if len(sys.argv) > 1 else 'data_live.json'
d = json.load(open(src))
cy = json.load(open('cyclones.json'))
d['cyc'] = cy['storms']; d['cycUpdated'] = cy.get('updated', '')
d['satDate'] = '28 Nov 2026'  # satellite images are not refreshed automatically yet
a = (open('app.html', encoding='utf-8').read().replace('__SATS__', open('sats2.json').read())
     .replace('__I18N__', open('i18n_data.json', encoding='utf-8').read())
     .replace('__DATA__', json.dumps(d, separators=(',', ':'))))
os.makedirs('site', exist_ok=True)
open('site/index.html', 'w', encoding='utf-8').write(a)
shutil.copy('places.json', 'site/places.json')      # all-India place list for search and map labels (GeoNames, CC BY 4.0)
shutil.copy('cyclones.json', 'site/cyclones.json')  # the open page re-reads this every 10 minutes
print('built', len(a))
