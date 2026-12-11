#!/usr/bin/env python3
"""Fetch tropical cyclones worldwide from GDACS (free, no key) and write cyclones.json.

Each storm: {id, name, from, to, alert, current, wind, url, updated, track:[[lat, lon, wind_kmh, "YYYY-MM-DD HH:MM", observed 1/0], ...]}
Active storms anywhere come first, then past storms: the last 60 days over the Indian Ocean,
the last 15 days elsewhere (so the world view is not crowded with old tracks). Track points marked 0 are forecast positions.
Source order for the track: GDACS advisory timeline (observed + forecast), then the event geometry points,
then the single event position. If GDACS cannot be reached the old cyclones.json is kept and the run carries on.
"""
import json, sys, time, datetime, urllib.request, urllib.parse

API = 'https://www.gdacs.org/gdacsapi/api'
# Indian Ocean: Arabian Sea, Bay of Bengal, and the South Indian Ocean west of Australia
BOX = (-40.0, 35.0, 30.0, 120.0)  # lat min, lat max, lon min, lon max
DAYS = 60        # past storms kept over the Indian Ocean
WORLD_DAYS = 15  # past storms kept elsewhere


def get(url, tries=3):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'vaanvali-cyclones', 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=45) as r:
                raw = r.read()
            return json.loads(raw.decode('utf-8-sig')) if raw.strip() else None
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(5 * (k + 1))
    raise RuntimeError(f'failed {url[:140]}: {last}')


def inside(lat, lon):
    return BOX[0] <= lat <= BOX[1] and BOX[2] <= lon <= BOX[3]


def num(v):
    try:
        return None if v in (None, '') else float(v)
    except (TypeError, ValueError):
        return None


def when(s):
    """GDACS dates look like '2026-11-16T00:00:00', '16 Nov 2026 06:00:00' or '16 November 2026 06:00:00 GMT'."""
    if not s:
        return None
    s = str(s).replace(' GMT', '').replace(' UTC', '').replace('Z', '').strip()
    for f in ('%Y-%m-%dT%H:%M:%S', '%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%d %b %Y %H:%M:%S', '%d %B %Y %H:%M:%S',
              '%d %b %Y %H:%M', '%d %B %Y %H:%M', '%d/%b/%Y %H:%M:%S', '%Y-%m-%d'):
        for cand in (s, s[:19], s[:16], s[:10]):
            try:
                return datetime.datetime.strptime(cand.strip(), f)
            except ValueError:
                continue
    try:
        return datetime.datetime.fromisoformat(s[:19])
    except ValueError:
        return None


def fmt(d):
    return d.strftime('%Y-%m-%d %H:%M') if d else ''


def event_list(today, fetch):
    start = (today - datetime.timedelta(days=DAYS)).strftime('%Y-%m-%d')
    seen = {}
    for level in ('Green', 'Orange', 'Red'):  # one level at a time: the combined filter is unreliable
        q = urllib.parse.urlencode({'eventlist': 'TC', 'alertlevel': level, 'fromDate': start,
                                    'toDate': (today + datetime.timedelta(days=1)).strftime('%Y-%m-%d'), 'pageSize': 100})
        data = fetch(f'{API}/events/geteventlist/SEARCH?{q}') or {}
        for f in data.get('features', []):
            p = f.get('properties', {})
            try:
                eid = int(p['eventid'])
            except (KeyError, TypeError, ValueError):
                continue
            seen.setdefault(eid, f)
    return list(seen.values())


def timeline_track(eid, fetch):
    detail = fetch(f'{API}/events/geteventdata?eventtype=TC&eventid={eid}') or {}
    props = detail.get('properties', {})
    url = None
    for imp in props.get('impacts', []) or []:
        url = (imp.get('resource') or {}).get('timeline')
        if url:
            break
    if not url:
        return [], props
    items = ((fetch(url) or {}).get('channel') or {}).get('item') or []
    if isinstance(items, dict):
        items = [items]
    pts = []
    for it in items:
        lat, lon = num(it.get('latitude')), num(it.get('longitude'))
        if lat is None or lon is None:
            continue
        d = when(it.get('advisory_datetime'))
        pts.append((num(it.get('advisory_number')) or 0, d, [round(lat, 2), round(lon, 2), num(it.get('wind_speed')), fmt(d),
                    1 if str(it.get('actual', 'true')).lower() == 'true' else 0]))
    # observed points in time order, then forecast points in time order
    pts.sort(key=lambda x: (1 - x[2][4], x[1] or datetime.datetime.min, x[0]))
    return [p[2] for p in pts], props


def geometry_track(eid, episode, fetch):
    g = fetch(f'{API}/polygons/getgeometry?eventtype=TC&eventid={eid}&episodeid={episode}') or {}
    pts = []
    for f in g.get('features', []):
        geo = f.get('geometry') or {}
        if geo.get('type') != 'Point':
            continue
        lon, lat = geo['coordinates'][:2]
        p = f.get('properties', {})
        label = ' '.join(str(v) for v in p.values() if isinstance(v, str)).lower()
        d = when(p.get('trackdate') or p.get('polygondate') or p.get('fromdate'))
        pts.append((d, [round(lat, 2), round(lon, 2), num(p.get('windspeed') or p.get('wind_speed')), fmt(d),
                        0 if 'forecast' in label else 1]))
    pts.sort(key=lambda x: (1 - x[1][4], x[0] or datetime.datetime.min))
    return [p[1] for p in pts]


def build(fetch=get, now=None):
    today = now or datetime.datetime.utcnow()
    storms = []
    for f in event_list(today, fetch):
        p = f.get('properties', {})
        coords = (f.get('geometry') or {}).get('coordinates') or [None, None]
        eid = int(p['eventid'])
        current = str(p.get('iscurrent', 'false')).lower() == 'true'
        ended = when(p.get('todate'))
        near = coords[0] is not None and inside(coords[1], coords[0])
        if not current and not near and ended and ended < today - datetime.timedelta(days=WORLD_DAYS):
            continue  # an old storm far from India: skip it (and its track downloads)
        episodes = p.get('episodes') or []
        episode = p.get('episodeid') or (str(episodes[-1].get('details', '')).split('episodeid=')[-1].split('&')[0] if episodes else '')
        track = []
        try:
            track, _ = timeline_track(eid, fetch)
        except Exception as e:  # noqa: BLE001
            print('timeline failed', eid, e, file=sys.stderr)
        if not track and episode:
            try:
                track = geometry_track(eid, episode, fetch)
            except Exception as e:  # noqa: BLE001
                print('geometry failed', eid, e, file=sys.stderr)
        if not track and coords[0] is not None:
            track = [[round(coords[1], 2), round(coords[0], 2), None, fmt(when(p.get('todate'))), 1]]
        if not track:
            continue
        if not current and not any(inside(t[0], t[1]) for t in track) and ended and ended < today - datetime.timedelta(days=WORLD_DAYS):
            continue
        sev = p.get('severitydata') or {}
        winds = [t[2] for t in track if t[2] is not None]
        storms.append({
            'id': eid,
            'name': str(p.get('eventname') or p.get('name') or f'TC {eid}').strip(),
            'from': str(p.get('fromdate', ''))[:10], 'to': str(p.get('todate', ''))[:10],
            'alert': str(p.get('alertlevel') or 'Green').capitalize(),
            'current': current,
            'wind': round(num(sev.get('severity')) or (max(winds) if winds else 0)),
            'url': ((p.get('url') or {}).get('report') or f'https://www.gdacs.org/report.aspx?eventtype=TC&eventid={eid}'),
            'track': track,
        })
    cur = [s for s in storms if s['current']]
    past = sorted([s for s in storms if not s['current']], key=lambda s: s['to'], reverse=True)
    return {'updated': today.strftime('%Y-%m-%d %H:%M') + ' UTC', 'source': 'GDACS', 'storms': cur + past}


def main(out='cyclones.json'):
    try:
        data = build()
    except Exception as e:  # noqa: BLE001
        print('GDACS not reachable, keeping the old cyclone file:', e, file=sys.stderr)
        return 0
    json.dump(data, open(out, 'w'), separators=(',', ':'))
    print('cyclones', len(data['storms']), 'active', sum(s['current'] for s in data['storms']))
    return 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:2]))
