#!/usr/bin/env python3
"""Hour-by-hour map data for the next 48 hours on a 2 degree grid over India (Open-Meteo, free, no key).

Surface, every hour (ECMWF IFS HRES 9 km, `ecmwf_ifs`): temperature, rain, wind speed and direction,
gusts, visibility (fog) and cloud cover.
High up, every 3 hours (ECMWF IFS 0.25, `ecmwf_ifs025`, the model Open-Meteo has pressure levels for):
wind speed, wind direction and temperature at 850, 700, 500, 300 and 200 hPa
(about 1.5, 3, 5.5, 9 and 12 km above sea level).

The page loads the result as site/hourly.json for the layers "Hour by hour", "Rain totals",
"Fog and visibility" and "High up in the sky".
Usage: python hourly.py hourly_live.json [--max-age MINUTES]
If a fetch fails the old file is kept, so the site never loses the layers."""
import json, sys, os, time, datetime
from refresh import get, many  # same retry and rate-limit handling as the main refresh

LAT0, LON0, STEP, NY, NX = 6, 66, 2, 16, 17   # 6..36 N, 66..98 E
PTS = [(LAT0 + y * STEP, LON0 + x * STEP) for y in range(NY) for x in range(NX)]
N = 48
LEVELS = [850, 700, 500, 300, 200]
SURF = 'temperature_2m,precipitation,wind_speed_10m,wind_direction_10m,wind_gusts_10m,visibility,cloud_cover'
UP = ','.join(f'{v}_{p}hPa' for p in LEVELS for v in ('temperature', 'wind_speed', 'wind_direction'))
CHUNK, PAUSE = 30, 6
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def chunks():
    for i in range(0, len(PTS), CHUNK):
        c = PTS[i:i + CHUNK]
        yield ','.join(str(p[0]) for p in c), ','.join(str(p[1]) for p in c)


def r(v, n=0):
    if v is None: return None
    return round(v, n) if n else int(round(v))


def fetch(fetcher=get):
    out = {'lat0': LAT0, 'lon0': LON0, 'step': STEP, 'nx': NX, 'ny': NY, 'n': N, 'time': None,
           's': {k: [] for k in ('t', 'pr', 'ws', 'wd', 'wg', 'vis', 'cl')},
           'lv': {str(p): {'t': [], 'ws': [], 'wd': []} for p in LEVELS}, 'lvstep': 3}
    for la, lo in chunks():
        url = (f'https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&hourly={SURF}'
               f'&forecast_hours={N}&timezone=Asia%2FKolkata&models=ecmwf_ifs')
        for o in many(fetcher(url)):
            h = o['hourly']; out['time'] = out['time'] or h['time'][0]
            s = out['s']
            s['t'].append([r(v, 1) for v in h['temperature_2m']])
            s['pr'].append([r(v, 1) for v in h['precipitation']])
            s['ws'].append([r(v) for v in h['wind_speed_10m']])
            s['wd'].append([r(v) for v in h['wind_direction_10m']])
            s['wg'].append([r(v) for v in h['wind_gusts_10m']])
            # visibility comes in metres: keep km with one decimal
            s['vis'].append([None if v is None else round(min(v, 50000) / 1000, 1) for v in h['visibility']])
            s['cl'].append([r(v) for v in h['cloud_cover']])
        time.sleep(PAUSE)
    for la, lo in chunks():
        url = (f'https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&hourly={UP}'
               f'&forecast_hours={N}&timezone=Asia%2FKolkata&models=ecmwf_ifs025')
        for o in many(fetcher(url)):
            h = o['hourly']
            for p in LEVELS:
                L = out['lv'][str(p)]
                L['t'].append([r(v) for v in h[f'temperature_{p}hPa'][::3]])
                L['ws'].append([r(v) for v in h[f'wind_speed_{p}hPa'][::3]])
                L['wd'].append([r(v) for v in h[f'wind_direction_{p}hPa'][::3]])
        time.sleep(PAUSE)
    n = len(PTS)
    if len(out['s']['t']) != n or len(out['lv']['500']['ws']) != n: raise RuntimeError('wrong point count')
    if sum(a[0] is None for a in out['s']['t']) > n // 10: raise RuntimeError('too many missing temperatures')
    # visibility or a level can be missing in a model update: drop it rather than show an empty map
    if sum(a[0] is None for a in out['s']['vis']) > n // 3: print('::notice::visibility missing, fog layer off'); out['s'].pop('vis')
    for p in list(out['lv']):
        if sum(a[0] is None for a in out['lv'][p]['ws']) > n // 3: print(f'::notice::{p} hPa missing'); out['lv'].pop(p)
    out['t0'] = datetime.datetime.now(IST).strftime('%Y-%m-%dT%H:%M')
    return out


def age_minutes(path):
    try:
        t0 = json.load(open(path))['t0']
    except Exception:
        return None
    then = datetime.datetime.strptime(t0, '%Y-%m-%dT%H:%M').replace(tzinfo=IST)
    return (datetime.datetime.now(IST) - then).total_seconds() / 60


def main(out='hourly_live.json', max_age=None, fetcher=get):
    if max_age is not None:
        a = age_minutes(out)
        if a is not None and a < max_age:
            print(f'hourly maps are {a:.0f} min old, newer than {max_age} min: skipped'); return
    d = fetch(fetcher)
    json.dump(d, open(out + '.tmp', 'w'), separators=(',', ':'))
    os.replace(out + '.tmp', out)
    print('hourly maps refreshed', d['t0'], 'first hour', d['time'])


if __name__ == '__main__':
    a = sys.argv[1:]; ma = None
    if '--max-age' in a:
        i = a.index('--max-age'); ma = float(a[i + 1]); del a[i:i + 2]
    main(*a[:1], max_age=ma)
