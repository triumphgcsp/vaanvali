#!/usr/bin/env python3
"""Refresh the forecast part of data_snapshot.json from Open-Meteo (free, non-commercial, credit required).
Updates: ECMWF IFS, ECMWF AIFS, NOAA GFS, DWD ICON, and air-quality PM2.5/PM10 on the 2.5 degree India grid.
Everything else in the snapshot (seasonal outlook, soil, evaporation, dust/gas, cyclones, satellite) is kept as it was.
If any fetch fails the run stops and the old data stays, so the site never goes blank."""
import json, sys, time, datetime, urllib.request, urllib.error
NX=NY=13; LAT0=6; LON0=67; STEP=2.5
PTS=[(LAT0+y*STEP, LON0+x*STEP) for y in range(NY) for x in range(NX)]
MODELS={'ifs':'ecmwf_ifs025','aifs':'ecmwf_aifs025_single','gfs':'gfs_seamless','icon':'icon_seamless'}
CUR='temperature_2m,wind_speed_10m,wind_direction_10m,cloud_cover,precipitation,relative_humidity_2m,pressure_msl'
DAILY='temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max'
CHUNK=30; PAUSE=6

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

def chunks():
    for i in range(0, len(PTS), CHUNK):
        c=PTS[i:i+CHUNK]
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

def main(snapshot='data_snapshot.json', out='data_live.json', fetcher=get):
    d=json.load(open(snapshot))
    for key, model in MODELS.items(): d[key]=fetch_model(key, model, fetcher)
    d['aq']=fetch_aq(fetcher)
    ist=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
    d['t0']=ist.strftime('%Y-%m-%dT%H:%M')
    json.dump(d, open(out,'w'), separators=(',',':'))
    print('refreshed', d['t0'])

if __name__=='__main__': main(*sys.argv[1:3])
