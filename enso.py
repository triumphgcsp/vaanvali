#!/usr/bin/env python3
"""El Nino (ENSO) status and outlook for India. Free sources, no keys.
- NOAA CPC: Relative Oceanic Nino Index (RONI, the official ENSO index since 2026), weekly Nino-3.4,
  and the monthly ENSO diagnostic discussion (alert status and synopsis).
- Open-Meteo seasonal API (ECMWF SEAS5 ensemble mean, monthly anomalies vs the model's own climate):
  * Nino-3.4 and Indian Ocean Dipole sea-surface temperature outlook (area means of grid points),
  * rain (% of normal) and temperature anomaly on the 2.5 degree India grid for the next months.
Usage: python enso.py enso.json enso_live.json [--max-age MINUTES]
The first file is the saved snapshot; the second is written. Each part that fails keeps its previous value."""
import json, re, sys, time, datetime, html, os, urllib.request, urllib.error

NX = NY = 13; LAT0 = 6; LON0 = 67; STEP = 2.5           # same grid as refresh.py
PTS = [(LAT0 + y * STEP, LON0 + x * STEP) for y in range(NY) for x in range(NX)]
# area-mean boxes for the ocean indices (grid points every 5 degrees inside the box)
NINO34 = [(la, lo) for la in (-5, 0, 5) for lo in (-170, -160, -150, -140, -130, -120)]
IOD_W = [(la, lo) for la in (-10, -5, 0, 5, 10) for lo in (50, 60, 70)]
IOD_E = [(la, lo) for la in (-10, -5, 0) for lo in (90, 100, 110)]
SEAS = 'https://seasonal-api.open-meteo.com/v1/seasonal'
CHUNK = 30; PAUSE = 4
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def fetch(url, tries=4, as_json=True):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'vaanvali-enso'})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
                return json.loads(b) if as_json else b.decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code == 400:   # wrong parameters: retrying will not help
                raise RuntimeError('HTTP 400 ' + e.read(300).decode('utf-8', 'replace'))
            wait = 65 if e.code == 429 else 8 * (k + 1)
        except Exception:
            wait = 8 * (k + 1)
        time.sleep(wait)
    raise RuntimeError('failed: ' + url[:120])


def many(j): return j if isinstance(j, list) else [j]


def roni(text):
    """'SEAS YR ANOM' table -> last 36 rows [[season, year, value], ...]"""
    rows = []
    for ln in text.splitlines():
        p = ln.split()
        if len(p) >= 3 and re.fullmatch(r'[A-Z]{3}', p[0]) and p[1].isdigit():
            try: rows.append([p[0], int(p[1]), round(float(p[-1]), 2)])
            except ValueError: pass
    if len(rows) < 12: raise RuntimeError('RONI: too few rows')
    return rows[-36:]


def weekly(text):
    """wksst9120.for: ' 03JAN1990     23.4-0.4 ...' -> date and Nino-3.4 anomaly of the last week"""
    last = None
    for ln in text.splitlines():
        m = re.match(r'\s*(\d{2}[A-Z]{3}\d{4})\s+(.*)', ln)
        if m:
            v = re.findall(r'-?\d+\.\d', m.group(2))
            if len(v) >= 8: last = (m.group(1), float(v[5]))
    if not last: raise RuntimeError('weekly SST: no rows')
    d = datetime.datetime.strptime(last[0].title(), '%d%b%Y').date()
    return {'date': d.isoformat(), 'nino34': last[1]}


def discussion(page):
    t = html.unescape(re.sub(r'<[^>]+>', ' ', page)); t = re.sub(r'\s+', ' ', t)
    out = {}
    m = re.search(r'ENSO Alert System Status:\s*(.+?)(?:\s{2,}|Synopsis|$)', t)
    if m: out['alert'] = m.group(1).strip(' .')[:80]
    m = re.search(r'Synopsis:\s*(.{20,600}?\.)(?=\s|$)', t)
    if m: out['synopsis'] = m.group(1).strip()[:600]
    m = re.search(r'issued by\s+CLIMATE PREDICTION CENTER.*?(\d{1,2} [A-Z][a-z]+ \d{4})', t, re.I)
    if m: out['issued'] = m.group(1)
    if 'alert' not in out: raise RuntimeError('discussion: status not found')
    return out


def seasonal(pts, var, fetcher=fetch):
    """monthly ensemble-mean statistics for a list of points -> (months, {var: [[point values per month]...]})"""
    res = {v: [] for v in var}; months = None
    for i in range(0, len(pts), CHUNK):
        c = pts[i:i + CHUNK]
        url = (f'{SEAS}?latitude={",".join(str(p[0]) for p in c)}&longitude={",".join(str(p[1]) for p in c)}'
               f'&monthly={",".join(var)}&timezone=GMT')
        for o in many(fetcher(url)):
            m = o.get('monthly') or {}
            months = months or m.get('time')
            for v in var: res[v].append(m.get(v) or [])
        time.sleep(PAUSE)
    if not months: raise RuntimeError('seasonal: no months')
    return months, res


def box_mean(rows, k):
    vals = [r[k] for r in rows if k < len(r) and r[k] is not None]
    return round(sum(vals) / len(vals), 2) if vals else None


def model_indices(fetcher=fetch):
    months, r = seasonal(NINO34 + IOD_W + IOD_E, ['sea_surface_temperature_anomaly'], fetcher)
    a = r['sea_surface_temperature_anomaly']; n1 = len(NINO34); n2 = n1 + len(IOD_W)
    nino = [box_mean(a[:n1], k) for k in range(len(months))]
    dmi = [None if box_mean(a[n1:n2], k) is None or box_mean(a[n2:], k) is None
           else round(box_mean(a[n1:n2], k) - box_mean(a[n2:], k), 2) for k in range(len(months))]
    if sum(v is None for v in nino) > len(nino) // 2: raise RuntimeError('model Nino-3.4: too many gaps')
    return {'months': [m[:7] for m in months], 'nino34': nino, 'dmi': dmi}


def india_outlook(fetcher=fetch):
    var = ['precipitation_anomaly', 'precipitation_mean', 'temperature_2m_anomaly']
    months, r = seasonal(PTS, var, fetcher)
    if len(r['temperature_2m_anomaly']) != len(PTS): raise RuntimeError('india: wrong point count')
    def at(a, k): return a[k] if k < len(a) else None
    norms = [at(r['precipitation_mean'][i], k) - at(r['precipitation_anomaly'][i], k)
             for k in range(len(months)) for i in range(len(PTS))
             if at(r['precipitation_mean'][i], k) is not None and at(r['precipitation_anomaly'][i], k) is not None]
    norms.sort(); med = norms[len(norms) // 2] if norms else 0
    dry = 10 if med > 15 else .33   # months that are normally almost dry (10 mm a month, or 0.33 mm a day) get no %
    rp, ta = [], []
    for k in range(len(months)):
        rr, tt = [], []
        for i in range(len(PTS)):
            m = at(r['precipitation_mean'][i], k); a = at(r['precipitation_anomaly'][i], k); t = at(r['temperature_2m_anomaly'][i], k)
            norm = None if a is None or m is None else m - a       # the model's normal for that month
            rr.append(None if norm is None or norm < dry else round(100 * max(m, 0) / norm))
            tt.append(None if t is None else round(t, 1))
        rp.append(rr); ta.append(tt)
    if sum(v is None for v in ta[0]) > len(PTS) // 3: raise RuntimeError('india: too many gaps')
    return {'months': [m[:7] for m in months], 'rpct': rp, 'tano': ta,
            'lat0': LAT0, 'lon0': LON0, 'step': STEP, 'nx': NX, 'ny': NY}


def age_minutes(path):
    try: u = json.load(open(path))['updated']
    except Exception: return None
    then = datetime.datetime.strptime(u, '%Y-%m-%dT%H:%M').replace(tzinfo=IST)
    return (datetime.datetime.now(IST) - then).total_seconds() / 60


def main(snapshot='enso.json', out='enso_live.json', fetcher=fetch, max_age=None):
    if max_age is not None:
        a = age_minutes(out)
        if a is not None and a < max_age: print(f'ENSO data is {a:.0f} min old: skipped'); return
    try: d = json.load(open(out))
    except Exception: d = json.load(open(snapshot))
    parts = [('roni', lambda: roni(fetcher('https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt', as_json=False))),
             ('weekly', lambda: weekly(fetcher('https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for', as_json=False))),
             ('cpc', lambda: discussion(fetcher('https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_advisory/ensodisc.shtml', as_json=False))),
             ('model', lambda: model_indices(fetcher)),
             ('india', lambda: india_outlook(fetcher))]
    ok = 0
    for k, f in parts:
        try:
            d[k] = f(); ok += 1; print('ok', k)
        except Exception as e:
            print(f'::warning::ENSO part {k} failed, keeping the previous value: {e}')
    if ok:
        d['updated'] = datetime.datetime.now(IST).strftime('%Y-%m-%dT%H:%M')
    json.dump(d, open(out + '.tmp', 'w'), separators=(',', ':')); os.replace(out + '.tmp', out)
    print(f'ENSO: {ok}/{len(parts)} parts refreshed')


if __name__ == '__main__':
    a = sys.argv[1:]; ma = None
    if '--max-age' in a:
        i = a.index('--max-age'); ma = float(a[i + 1]); del a[i:i + 2]
    main(*a[:2], max_age=ma)
