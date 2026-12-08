#!/usr/bin/env python3
"""World weather grid for the worldwide globe view (Open-Meteo, ECMWF IFS; free, non-commercial, credit required).

A 6 degree grid from 66 S to 78 N over all longitudes: 25 x 60 = 1500 points. For each point:
current temperature, wind speed and direction, cloud, rain, humidity, and 10 daily values of
high, low, rain total and peak wind. Times are UTC days (the India grid in refresh.py stays on IST).
The India grid in refresh.py stays the sharper one; the page blends the two at India's edge.

Open-Meteo free limit is 10,000 point-calls a day and about 600 a minute, so this runs every 12 hours
(2 x 1500 a day) in batches of 100 points with a pause between them.
Usage: python world.py world_live.json [--max-age MINUTES]
If a fetch fails the old file stays, so the site never goes blank."""
import json, os, sys, time, datetime, urllib.request, urllib.error

LAT0, LON0, STEP, NY, NX = -66, -180, 6, 25, 60
PTS = [(LAT0 + y * STEP, LON0 + x * STEP) for y in range(NY) for x in range(NX)]
CUR = 'temperature_2m,wind_speed_10m,wind_direction_10m,cloud_cover,precipitation,relative_humidity_2m'
DAILY = 'temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max'
CHUNK, PAUSE, ND = 100, 22, 10   # about 270 points a minute


def get(url, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'vaanvali-world'})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            wait = 65 if e.code == 429 else 10 * (k + 1)
        except Exception:
            wait = 10 * (k + 1)
        time.sleep(wait)
    raise RuntimeError('failed: ' + url[:120])


def rnd(v, n=1):
    return None if v is None else round(v, n)


def fetch(fetcher=get, pause=PAUSE):
    o = {'lat0': LAT0, 'lon0': LON0, 'step': STEP, 'ny': NY, 'nx': NX, 'model': 'ECMWF IFS',
         'cur': {k: [] for k in ('t', 'ws', 'wd', 'cl', 'pr', 'rh')}, 'd': {k: [] for k in ('tx', 'tn', 'pr', 'wx')}}
    for i in range(0, len(PTS), CHUNK):
        c = PTS[i:i + CHUNK]
        url = ('https://api.open-meteo.com/v1/forecast?latitude=' + ','.join(str(p[0]) for p in c) +
               '&longitude=' + ','.join(str(p[1]) for p in c) +
               f'&current={CUR}&daily={DAILY}&forecast_days={ND}&timezone=GMT&models=ecmwf_ifs025')
        res = fetcher(url)
        for r in (res if isinstance(res, list) else [res]):
            cu, d = r['current'], r['daily']
            o['cur']['t'].append(rnd(cu['temperature_2m'])); o['cur']['ws'].append(rnd(cu['wind_speed_10m'], 0))
            o['cur']['wd'].append(rnd(cu['wind_direction_10m'], 0)); o['cur']['cl'].append(rnd(cu['cloud_cover'], 0))
            o['cur']['pr'].append(rnd(cu['precipitation'])); o['cur']['rh'].append(rnd(cu['relative_humidity_2m'], 0))
            o['d']['tx'].append([rnd(v) for v in d['temperature_2m_max']]); o['d']['tn'].append([rnd(v) for v in d['temperature_2m_min']])
            o['d']['pr'].append([rnd(v) for v in d['precipitation_sum']]); o['d']['wx'].append([rnd(v, 0) for v in d['wind_speed_10m_max']])
            o['days'] = o.get('days') or d['time']
        if i + CHUNK < len(PTS):
            time.sleep(pause)
    if len(o['cur']['t']) != len(PTS):
        raise RuntimeError(f'world: got {len(o["cur"]["t"])} points, expected {len(PTS)}')
    if sum(v is None for v in o['cur']['t']) > len(PTS) // 10:
        raise RuntimeError('world: too many missing values')
    o['t0'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    return o


def age_minutes(path):
    try:
        t0 = json.load(open(path))['t0']
        then = datetime.datetime.strptime(t0, '%Y-%m-%dT%H:%MZ').replace(tzinfo=datetime.timezone.utc)
        return (datetime.datetime.now(datetime.timezone.utc) - then).total_seconds() / 60
    except Exception:
        return None


def main(out='world_live.json', max_age=None, fetcher=get, pause=PAUSE):
    if max_age is not None:
        a = age_minutes(out)
        if a is not None and a < max_age:
            print(f'world grid is {a:.0f} min old, newer than {max_age} min: skipped'); return
    o = fetch(fetcher, pause)
    json.dump(o, open(out + '.tmp', 'w'), separators=(',', ':'))
    os.replace(out + '.tmp', out)
    print('world grid refreshed', o['t0'], len(PTS), 'points')


if __name__ == '__main__':
    args = sys.argv[1:]; ma = None
    if '--max-age' in args:
        i = args.index('--max-age'); ma = float(args[i + 1]); del args[i:i + 2]
    main(*(args[:1] or ['world_live.json']), max_age=ma)
