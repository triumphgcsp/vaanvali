#!/usr/bin/env python3
"""Build world_places.json: cities outside India for the worldwide globe (search and map labels).

Source: GeoNames (CC BY 4.0, geonames.org), read from the copies shipped in the `geonamescache` package
(cities15000.json and countries.json). Keeps every city of 100,000 people or more, every capital and the
largest city of each country. Names are in English (GeoNames' main name, accents removed); a Tamil name
is kept when GeoNames has one.
Any place that lies inside India's boundary as claimed by the Government of India (indiaMain in
data_snapshot.json) is filed under India, whatever country GeoNames gives it.
Usage: python tools/make_world_places.py path/to/geonamescache/data data_snapshot.json > world_places.json
Output: {"c":[country names], "p":[[name, lat, lon, country index, population in thousands, "alt|alt"]...]}
"""
import json, sys, os, re, unicodedata

TA = re.compile(r'[஀-௿]')
LAT = re.compile(r"^[A-Za-z][A-Za-z .'\-()]+$")
# short everyday English names for a few countries GeoNames spells out in full
SHORT = {'Russia': 'Russia', 'United States': 'United States', 'Democratic Republic of the Congo': 'DR Congo',
         'Republic of the Congo': 'Congo', 'Myanmar': 'Myanmar', 'Ivory Coast': "Cote d'Ivoire"}


def ascii_name(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c))


def in_poly(lat, lon, P):
    c = False; j = len(P) - 1
    for i in range(len(P)):
        a, b = P[i], P[j]
        if (a[0] > lat) != (b[0] > lat) and lon < (b[1] - a[1]) * (lat - a[0]) / (b[0] - a[0]) + a[1]:
            c = not c
        j = i
    return c


def main(data_dir, snapshot):
    cities = json.load(open(os.path.join(data_dir, 'cities15000.json'), encoding='utf-8')).values()
    countries = json.load(open(os.path.join(data_dir, 'countries.json'), encoding='utf-8'))
    india = json.load(open(snapshot))['indiaMain']
    cname = {k: SHORT.get(v['name'], v['name']) for k, v in countries.items()}
    capital = {(k, v['capital']) for k, v in countries.items() if v.get('capital')}
    biggest = {}
    for c in cities:
        if c['countrycode'] != 'IN' and c['population'] > biggest.get(c['countrycode'], (0,))[0]:
            biggest[c['countrycode']] = (c['population'], c['geonameid'])
    big_ids = {v[1] for v in biggest.values()}
    keep = []
    for c in cities:
        cc = c['countrycode']
        if cc == 'IN':
            continue
        if not (c['population'] >= 100000 or (cc, c['name']) in capital or c['geonameid'] in big_ids):
            continue
        lat, lon = round(c['latitude'], 3), round(c['longitude'], 3)
        country = 'India' if in_poly(lat, lon, india) else cname.get(cc, cc)
        name = ascii_name(c['name'])
        alts = []
        for a in c.get('alternatenames', []):
            a = a.strip()
            if TA.search(a) and len(a) <= 40:
                alts.insert(0, a); break
        if name != c['name']:
            alts.append(c['name'])
        keep.append((c['population'], name, lat, lon, country, '|'.join(alts)))
    keep.sort(key=lambda r: -r[0])
    names = sorted({r[4] for r in keep})
    out = [[r[1], r[2], r[3], names.index(r[4]), round(r[0] / 1000, 1), r[5]] for r in keep]
    json.dump({'src': 'GeoNames (CC BY 4.0)', 'c': names, 'p': out}, sys.stdout, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main(*sys.argv[1:3])
