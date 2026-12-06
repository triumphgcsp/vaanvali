#!/usr/bin/env python3
"""Build places.json: every Indian city, town and large village in GeoNames (population 500+).

Source: GeoNames (CC BY 4.0, geonames.org), read from the copies shipped in the
`geonamescache` (cities500.json) and `reverse_geocoder` (rg_cities1000.csv, for state names) packages.
Usage: python tools/make_places.py path/to/cities500.json path/to/rg_cities1000.csv > places.json
Output: {"s":[state names], "p":[[name, lat, lon, state index, population in thousands, "alt|alt"]...]} sorted by population.
"""
import json, sys, csv, unicodedata, re, collections

# GeoNames admin1 names (from reverse_geocoder) -> official names in use today
OFFICIAL = {'NCT': 'Delhi', 'Pondicherry': 'Puducherry', 'Laccadives': 'Lakshadweep', 'Kashmir': 'Jammu and Kashmir',
            'Daman and Diu': 'Dadra and Nagar Haveli and Daman and Diu',
            'Dadra and Nagar Haveli': 'Dadra and Nagar Haveli and Daman and Diu', 'Orissa': 'Odisha', 'Uttaranchal': 'Uttarakhand'}

# common everyday names that GeoNames does not list as alternates
ALIAS = {'Mumbai': 'Bombay', 'Chennai': 'Madras', 'Kolkata': 'Calcutta', 'Bengaluru': 'Bangalore', 'Pune': 'Poona', 'Kanpur': 'Cawnpore', 'Shimla': 'Simla',
         'Vijayawada': 'Bezawada', 'Thiruvananthapuram': 'Trivandrum', 'Kozhikode': 'Calicut', 'Guwahati': 'Gauhati',
         'Kanniyakumari': 'Kanyakumari', 'Tiruchirappalli': 'Trichy|Tiruchi', 'Puducherry': 'Pondicherry|Pondy', 'Udagamandalam': 'Ooty|Ootacamund',
         'Visakhapatnam': 'Vizag', 'Gurgaon': 'Gurugram', 'Kochi': 'Cochin|Ernakulam',
         'Thanjavur': 'Tanjore', 'Thoothukudi': 'Tuticorin', 'Mangaluru': 'Mangalore', 'Mysuru': 'Mysore', 'Varanasi': 'Banaras|Benares|Kashi',
         'Prayagraj': 'Allahabad', 'Belagavi': 'Belgaum', 'Kalaburagi': 'Gulbarga', 'Thrissur': 'Trichur', 'Kollam': 'Quilon', 'Vadodara': 'Baroda'}

def ascii_name(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c))

TA = re.compile(r'[஀-௿]'); HI = re.compile(r'[ऀ-ॿ]'); LAT = re.compile(r"^[A-Za-z][A-Za-z .'\-()]+$")

def main(cities_path, rg_path):
    cities = [c for c in json.load(open(cities_path)).values() if c['countrycode'] == 'IN']
    rg = collections.defaultdict(list)
    for r in csv.DictReader(open(rg_path, encoding='utf-8')):
        if r['cc'] == 'IN': rg[(round(float(r['lat']), 2), round(float(r['lon']), 2))].append(r)
    # vote: admin1 code -> admin1 name, by matching coordinates
    votes = collections.defaultdict(collections.Counter)
    for c in cities:
        for r in rg.get((round(c['latitude'], 2), round(c['longitude'], 2)), []):
            votes[c['admin1code']][r['admin1']] += 1
    code2name = {k: OFFICIAL.get(v.most_common(1)[0][0], v.most_common(1)[0][0]) for k, v in votes.items()}
    states = sorted(set(code2name.values()) | {'Ladakh', 'Telangana'})
    out = []
    for c in sorted(cities, key=lambda c: -c['population']):
        st = code2name.get(c['admin1code'])
        lat, lon = c['latitude'], c['longitude']
        # Ladakh became a union territory in 2019 (Leh and Kargil districts); GeoNames still files it under J&K
        if st == 'Jammu and Kashmir' and ((lat > 34.2 and lon > 75.3) or lon > 76.4 or (lat > 33.6 and lon > 75.9)): st = 'Ladakh'
        name = ascii_name(c['name'])
        ta, hi, la = [], [], []
        for a in c.get('alternatenames', []):
            a = a.strip()
            if not a or a == c['name'] or a == name or len(a) > 40: continue
            if TA.search(a): ta.append(a)
            elif HI.search(a): hi.append(a)
            elif LAT.match(a) and a[0].isupper() and not a.isupper() and a.lower() != name.lower() and a not in la: la.append(a)
        alts = list(dict.fromkeys(ta[:1] + hi[:1] + (ALIAS[name].split('|') if name in ALIAS else []) + la[:4]))
        out.append([name, round(lat, 3), round(lon, 3), states.index(st) if st in states else -1,
                    round(c['population'] / 1000, 1), '|'.join(alts)])
    json.dump({'src': 'GeoNames (CC BY 4.0)', 's': states, 'p': out}, sys.stdout, ensure_ascii=False, separators=(',', ':'))

if __name__ == '__main__': main(*sys.argv[1:3])
