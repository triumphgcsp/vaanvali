#!/usr/bin/env python3
"""Refresh the forecast part of data_snapshot.json from Open-Meteo (free, non-commercial, credit required).
Updates: ECMWF IFS, ECMWF AIFS, NOAA GFS, DWD ICON, and air-quality PM2.5/PM10 on the 2.5 degree India grid,
plus wind, gusts, pressure and wave height on a 2.5 degree Indian Ocean grid (Arabian Sea, Bay of Bengal, south to 10 S).
Usage: python refresh.py data_snapshot.json data_live.json [--max-age MINUTES]
With --max-age the run is skipped when data_live.json is younger than that (the hourly workflow uses this).
Everything else in the snapshot (seasonal outlook, soil, evaporation, dust/gas, cyclones, satellite) is kept as it was.
If any fetch fails the run stops and the old data stays, so the site never goes blank."""
import json, sys, time, datetime, urllib.request, urllib.error
NX=NY=13; LAT0=6; LON0=67; STEP=2.5
PTS=[(LAT0+y*STEP, LON0+x*STEP) for y in range(NY) for x in range(NX)]
MODELS={'ifs':'ecmwf_ifs025','aifs':'ecmwf_aifs025_single','gfs':'gfs_seamless','icon':'icon_seamless'}
CUR='temperature_2m,wind_speed_10m,wind_direction_10m,cloud_cover,precipitation,relative_humidity_2m,pressure_msl'
DAILY='temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max'
CHUNK=30; PAUSE=6
# Indian Ocean grid for the ocean wind / waves view
OLAT0=-10; OLON0=42.5; ONY=15; ONX=25
OPTS=[(OLAT0+y*STEP, OLON0+x*STEP) for y in range(ONY) for x in range(ONX)]

def get(url, tries=5):
    for k in range(tries):
        try:
            req=urllib.request.Request(url, headers={'User-Agent':'vaanvali-refresh'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            wait = 65 if e.code==429 else 10*(k+1)
        except Exception:
            wait = 10*(k+1)
        time.sleep(wait)
    raise RuntimeError('failed: '+url[:120])

def chunks(pts=None):
    pts=pts or PTS
    for i in range(0, len(pts), CHUNK):
        c=pts[i:i+CHUNK]
        yield ','.join(str(p[0]) for p in c), ','.join(str(p[1]) for p in c)

def many(j): return j if isinstance(j, list) else [j]
def rnd(v, n=1): return None if v is None else round(v, n)

def fetch_model(key, model, fetcher=get):
    out={'cur':{k:[] for k in ('t','ws','wd','cl','pr','rh','ps')}, 'd':{k:[] for k in ('tx','tn','pr','wx')}}
    for lat, lon in chunks():
        url=(f'https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current={CUR}&daily={DAILY}'
             f'&forecast_days=10&timezone=Asia%2FKolkata&models={model}')
        for o in many(fetcher(url)):
            c=o['current']; d=o['daily']
            out['cur']['t'].append(c['temperature_2m']); out['cur']['ws'].append(c['wind_speed_10m'])
            out['cur']['wd'].append(c['wind_direction_10m']); out['cur']['cl'].append(c['cloud_cover'])
            out['cur']['pr'].append(c['precipitation']); out['cur']['rh'].append(c['relative_humidity_2m'])
            out['cur']['ps'].append(None if c['pressure_msl'] is None else round(c['pressure_msl']))
            out['d']['tx'].append(d['temperature_2m_max']); out['d']['tn'].append(d['temperature_2m_min'])
            out['d']['pr'].append(d['precipitation_sum']); out['d']['wx'].append(d['wind_speed_10m_max'])
        time.sleep(PAUSE)
    if len(out['cur']['t'])!=len(PTS): raise RuntimeError(f'{key}: got {len(out["cur"]["t"])} points')
    # a model with no current values at all (e.g. wrong model name) must not replace good data
    if sum(v is None for v in out['cur']['t'])>len(PTS)//10: raise RuntimeError(f'{key}: too many missing values')
    return out

def fetch_aq(fetcher=get):
    pm25=[]; pm10=[]
    for lat, lon in chunks():
        url=f'https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}&longitude={lon}&current=pm2_5,pm10&timezone=Asia%2FKolkata'
        for o in many(fetcher(url)):
            pm25.append(o['current']['pm2_5']); pm10.append(o['current']['pm10'])
        time.sleep(PAUSE)
    if len(pm25)!=len(PTS): raise RuntimeError('aq: wrong point count')
    return {'pm25':pm25,'pm10':pm10}

def fetch_ocean(fetcher=get):
    """Current wind, gusts and pressure (Open-Meteo forecast API) and wave height (Open-Meteo marine API) over the ocean grid."""
    o={'lat0':OLAT0,'lon0':OLON0,'step':STEP,'nx':ONX,'ny':ONY,'ws':[],'wd':[],'wg':[],'ps':[],'wh':[],'wvd':[]}
    for lat, lon in chunks(OPTS):
        url=(f'https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}'
             '&current=wind_speed_10m,wind_direction_10m,wind_gusts_10m,pressure_msl&timezone=Asia%2FKolkata')
        for r in many(fetcher(url)):
            c=r['current']
            o['ws'].append(rnd(c['wind_speed_10m'])); o['wd'].append(c['wind_direction_10m'])
            o['wg'].append(rnd(c['wind_gusts_10m'])); o['ps'].append(None if c['pressure_msl'] is None else round(c['pressure_msl']))
        time.sleep(PAUSE)
    for lat, lon in chunks(OPTS):
        url=(f'https://marine-api.open-meteo.com/v1/marine?latitude={lat}&longitude={lon}'
             '&current=wave_height,wave_direction&timezone=Asia%2FKolkata')
        for r in many(fetcher(url)):
            c=r.get('current') or {}
            o['wh'].append(rnd(c.get('wave_height'),2)); o['wvd'].append(c.get('wave_direction'))
        time.sleep(PAUSE)
    if len(o['ws'])!=len(OPTS) or len(o['wh'])!=len(OPTS): raise RuntimeError('ocean: wrong point count')
    if sum(v is None for v in o['ws'])>len(OPTS)//10: raise RuntimeError('ocean: too many missing values')
    ist=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
    o['t']=ist.strftime('%Y-%m-%dT%H:%M')
    return o

def fetch_hourly(fetcher=get):
    """Next 48 hours of cloud cover and rain (ECMWF IFS) on the India grid, for the moving rain-cloud view."""
    h={'cl':[],'pr':[],'time':None}
    for lat, lon in chunks():
        url=(f'https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=cloud_cover,precipitation'
             '&forecast_hours=48&timezone=Asia%2FKolkata&models=ecmwf_ifs025')
        for o in many(fetcher(url)):
            hr=o['hourly']; h['time']=h['time'] or hr['time'][0]
            h['cl'].append([None if v is None else round(v) for v in hr['cloud_cover']])
            h['pr'].append([None if v is None else round(v,1) for v in hr['precipitation']])
        time.sleep(PAUSE)
    if len(h['cl'])!=len(PTS): raise RuntimeError('hourly: wrong point count')
    return h

def age_minutes(path):
    try:
        t0=json.load(open(path))['t0']
    except Exception:
        return None
    ist=datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    then=datetime.datetime.strptime(t0, '%Y-%m-%dT%H:%M').replace(tzinfo=ist)
    return (datetime.datetime.now(ist)-then).total_seconds()/60

def main(snapshot='data_snapshot.json', out='data_live.json', fetcher=get, max_age=None):
    if max_age is not None:
        age=age_minutes(out)
        if age is not None and age<max_age:
            print(f'forecasts are {age:.0f} min old, newer than {max_age} min: skipped'); return
    d=json.load(open(snapshot))
    for key, model in MODELS.items(): d[key]=fetch_model(key, model, fetcher)
    d['aq']=fetch_aq(fetcher)
    try:
        d['ocean']=fetch_ocean(fetcher)
    except Exception as e:  # the ocean view is extra: keep the last good one rather than fail the whole run
        print('ocean fetch failed, keeping the previous ocean data:', e, file=sys.stderr)
        try:
            prev=json.load(open(out)).get('ocean')
            if prev: d['ocean']=prev
        except Exception:
            pass
    try:
        d['hr']=fetch_hourly(fetcher)
    except Exception as e:  # extra view: keep running without it
        print('hourly cloud fetch failed:', e, file=sys.stderr); d.pop('hr', None)
    ist=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
    d['t0']=ist.strftime('%Y-%m-%dT%H:%M')
    json.dump(d, open(out+'.tmp','w'), separators=(',',':'))
    import os; os.replace(out+'.tmp', out)
    print('refreshed', d['t0'])

if __name__=='__main__':
    args=sys.argv[1:]; ma=None
    if '--max-age' in args:
        i=args.index('--max-age'); ma=float(args[i+1]); del args[i:i+2]
    main(*args[:2], max_age=ma)
