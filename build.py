import json, sys, os, shutil
src = sys.argv[1] if len(sys.argv) > 1 else 'data_live.json'
d = json.load(open(src))
cy = json.load(open('cyclones.json'))
d['cyc'] = cy['storms']; d['cycUpdated'] = cy.get('updated', '')
# El Nino status and outlook (enso.py); the live file when the workflow made one, else the saved snapshot
d['enso'] = json.load(open('enso_live.json' if os.path.exists('enso_live.json') else 'enso.json', encoding='utf-8'))
# NASA GIBS tile settings (sat_layers.py); the page has built-in settings when this is missing
d['gibs'] = json.load(open('sat_layers.json')).get('layers', {}) if os.path.exists('sat_layers.json') else {}
# translations: the main list plus the words added with the hourly, fog, high-up and satellite layers (i18n_extra.json)
i18n = json.load(open('i18n_data.json', encoding='utf-8'))
if os.path.exists('i18n_extra.json'): i18n['d'].update(json.load(open('i18n_extra.json', encoding='utf-8'))['d'])
a = (open('app.html', encoding='utf-8').read()
     .replace('__I18N__', json.dumps(i18n, ensure_ascii=False, separators=(',', ':')))
     .replace('__DATA__', json.dumps(d, separators=(',', ':'))))
os.makedirs('site', exist_ok=True)
open('site/index.html', 'w', encoding='utf-8').write(a)
shutil.copy('places.json', 'site/places.json')      # all-India place list for search and map labels (GeoNames, CC BY 4.0)
shutil.copy('cyclones.json', 'site/cyclones.json')  # the open page re-reads this every 10 minutes
# hour-by-hour maps (hourly.py); the page turns those layers off when the file is missing
if os.path.exists('hourly_live.json'): shutil.copy('hourly_live.json', 'site/hourly.json')
shutil.copy('world_places.json', 'site/world_places.json')  # world cities, English names (GeoNames, CC BY 4.0)
# world weather grid (world.py, every 12 hours); the page shows India only until the first one exists
if os.path.exists('world_live.json'):
    shutil.copy('world_live.json', 'site/world.json')
print('built', len(a))
