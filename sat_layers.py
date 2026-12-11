#!/usr/bin/env python3
"""Read NASA GIBS WMTS capabilities (Web Mercator, no key) and write the tile settings the app needs
for each satellite layer it offers: tile matrix set, image format, deepest zoom and newest date.
The app also works without this file (it has built-in settings and finds a working tile set itself);
the file lets it skip layers GIBS has retired and know the newest date that has images.
Usage: python sat_layers.py sat_layers.json [--max-age MINUTES]"""
import json, re, sys, os, datetime, urllib.request

CAP = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/wmts.cgi?SERVICE=WMTS&REQUEST=GetCapabilities'
WANT = ['VIIRS_NOAA20_CorrectedReflectance_TrueColor', 'VIIRS_NOAA21_CorrectedReflectance_TrueColor',
        'VIIRS_SNPP_CorrectedReflectance_TrueColor', 'MODIS_Terra_CorrectedReflectance_TrueColor',
        'MODIS_Aqua_CorrectedReflectance_TrueColor', 'MODIS_Terra_CorrectedReflectance_Bands721',
        'VIIRS_NOAA20_CorrectedReflectance_BandsM11-I2-I1', 'VIIRS_SNPP_CorrectedReflectance_BandsM11-I2-I1',
        'MODIS_Combined_Flood_3-Day', 'MODIS_Combined_Flood_2-Day', 'IMERG_Precipitation_Rate',
        'MODIS_Terra_NDVI_8Day', 'MODIS_Terra_Land_Surface_Temp_Day', 'VIIRS_SNPP_DayNightBand_At_Sensor_Radiance',
        'VIIRS_SNPP_DayNightBand_ENCC', 'VIIRS_Black_Marble', 'VIIRS_SNPP_Thermal_Anomalies_375m_All',
        'MODIS_Combined_Thermal_Anomalies_All', 'BlueMarble_ShadedRelief_Bathymetry',
        # geostationary pictures every 10 minutes: infrared and visible
        'Himawari_AHI_Band13_Clean_Infrared', 'Himawari_AHI_Band3_Red_Visible_1km',
        # and GOES-East / GOES-West for the Americas and the Pacific
        'GOES-East_ABI_Band13_Clean_Infrared', 'GOES-West_ABI_Band13_Clean_Infrared',
        'GOES-East_ABI_Band2_Red_Visible_1km', 'GOES-West_ABI_Band2_Red_Visible_1km']


def age_minutes(path):
    try:
        t = datetime.datetime.strptime(json.load(open(path))['checked'], '%Y-%m-%dT%H:%MZ')
        return (datetime.datetime.utcnow() - t).total_seconds() / 60
    except Exception: return None


def parse(xml):
    out = {}
    for blk in re.findall(r'<Layer>(.*?)</Layer>', xml, re.S):
        m = re.search(r'<ows:Identifier>(.*?)</ows:Identifier>', blk)
        if not m or m.group(1) not in WANT: continue
        tms = re.findall(r'<TileMatrixSet>(GoogleMapsCompatible_Level(\d+))</TileMatrixSet>', blk)
        if not tms: continue
        fmt = re.findall(r'<Format>image/(\w+)</Format>', blk)
        vals = re.findall(r'<Value>([^<]+)</Value>', blk)
        dflt = re.search(r'<Default>([^<]+)</Default>', blk)
        end = None
        if vals:  # periods look like 2012-05-08/2026-12-07/P1D
            p = vals[-1].split('/'); end = (p[1] if len(p) > 1 else p[0])[:20]
        out[m.group(1)] = {'tms': tms[0][0], 'maxz': int(tms[0][1]), 'ext': 'jpg' if fmt and fmt[0] == 'jpeg' else 'png',
                           'default': dflt.group(1) if dflt else None, 'end': end}
    return out


def main(out='sat_layers.json', max_age=None):
    if max_age is not None:
        a = age_minutes(out)
        if a is not None and a < max_age: print(f'satellite settings are {a:.0f} min old: skipped'); return
    try:
        req = urllib.request.Request(CAP, headers={'User-Agent': 'vaanvali-sat'})
        with urllib.request.urlopen(req, timeout=180) as r: xml = r.read().decode('utf-8', 'replace')
        lay = parse(xml)
        if len(lay) < 5: raise RuntimeError(f'only {len(lay)} layers found')
    except Exception as e:
        print(f'::warning::GIBS capabilities failed, keeping the previous satellite settings: {e}'); return
    missing = [w for w in WANT if w not in lay]
    if missing: print('::notice::GIBS layers not offered now: ' + ', '.join(missing))
    json.dump({'checked': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'layers': lay},
              open(out + '.tmp', 'w'), separators=(',', ':'))
    os.replace(out + '.tmp', out)
    print(f'GIBS: {len(lay)} layers ok')


if __name__ == '__main__':
    a = sys.argv[1:]; ma = None
    if '--max-age' in a:
        i = a.index('--max-age'); ma = float(a[i + 1]); del a[i:i + 2]
    main(*a[:1], max_age=ma)
