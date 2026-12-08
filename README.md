# Vaanvali: live data package

Rebuilds the site every 6 hours with fresh forecasts and publishes it on GitHub Pages (free).

## What refreshes automatically
The workflow runs every hour.
- Every hour: cyclone tracks worldwide from GDACS (past storms: 60 days over the Indian Ocean, 15 days elsewhere) (`cyclones.py` writes `cyclones.json`). An open page re-reads `cyclones.json` every 10 minutes, so a new storm appears without a reload.
- When the cached forecasts are 5.5 hours old (about every 6 hours): ECMWF IFS, ECMWF AIFS, NOAA GFS, DWD ICON forecasts (10 days, India grid), air quality PM2.5 and PM10, and ocean wind, gusts, pressure and wave height on a 2.5 degree Indian Ocean grid (`refresh.py`). The last good forecast file is kept in the Actions cache between runs.
- Live in the visitor's browser: when someone opens a place, the exact forecast for that spot (ECMWF IFS and AIFS, hourly for 72 hours and daily for 10 days) comes straight from Open-Meteo. Place search uses the built-in list first and the Open-Meteo place search for anything not in it.

## What does NOT refresh yet (kept from the saved snapshot)
- 60-day outlook, soil moisture, evaporation, dust and gases, pollution forecast
  These need their own fetch steps. The page shows the snapshot date for them.

## All-India places, zoom and ocean view (added 6 Dec 2026)
- `places.json`: 7,094 cities, towns and villages in India (GeoNames, population 500+, CC BY 4.0) with state, population, and Tamil and Hindi names where GeoNames has them. Rebuild it with `tools/make_places.py` (see the comment at the top of that file).
- Search finds old names too (Madras, Bombay, Trichy, Ooty...) and Tamil or Hindi spellings.
- The map zooms from the whole globe down to about 150 km across (scroll, pinch, double-click, the + and − buttons, or the + and − keys). Town names appear as you zoom in, largest first, without overlapping. Tap a name or any spot to open its forecast.
- "Ocean and cyclones" layers: ocean wind with moving particles, and wave height. Active storms show a spinning marker, the observed track and the forecast track. "Follow storm" opens the storm's details.
- The page now has a mobile viewport, so phones get the phone layout.

## Phone layout, storm playback and street map (added 6 Dec 2026, later)
- Phones: full-screen map, search bar and layer chips on top, a ☰ menu for the pages, and the forecast in a bottom sheet (tap or drag the grip: peek, half, full). The footer is at the end of the sheet.
- Storms: "▶ Play track and forecast" in a storm's panel (and "Replay storm" on desktop) moves the storm smoothly along its observed track, then its forecast track, with date, time and wind. The map follows it until you drag.
- Street map: when you zoom in past state level, OpenStreetMap tiles fade in under the weather colours. Zoom goes down to about 1 km across a phone screen (the km scale shows under the zoom buttons). Tiles come from tile.openstreetmap.org (free, attribution shown on the map). Their tile policy is for light use: if the site gets heavy traffic, switch `TILE_URL` in app.html to a paid or self-hosted tile service.
- Windy-style view: town names with the value underneath, the street map shaded into the weather colours, a centre crosshair on phones with a live reading (tap it for that point's forecast), and the value under the mouse on desktop.
- Storm swirl: around active storms (and during playback) the wind colours and particles follow an idealised cyclone vortex (Holland profile) built from the GDACS position and wind. The storm panel says it is an illustration, not a forecast wind map.

## Set up
1. Create a GitHub repository, put these files in it, push.
2. Settings > Pages > Build and deployment > Source: GitHub Actions.
3. Run the "Refresh Vaanvali data" workflow once by hand (Actions tab). Then it runs every 6 hours.
4. Optional: Settings > Pages > custom domain (your own domain, HTTPS is automatic).

## Notes
- Open-Meteo is free for non-commercial use with credit. Check their terms before earning money from the site.
- Each run makes about 700 point requests, within Open-Meteo's free limits at 4 runs a day.
- If any download fails the run stops and the old data stays online.
- refresh.py was tested here only with simulated responses, because this environment cannot reach Open-Meteo. Do the first run by hand and check the result.

## Vaanvali branding (added 29 Nov 2026)
- Name changed from Vayu India to Vaanvali (வான்வளி) in the app, the legal pages, the deploy guide and the refresh workflow.
- A 3D animated intro plays once per browser session (click to skip; shortened for reduced-motion users). The logo also sits in the top bar and the globe heading, and as the favicon.
- The India map is not in the logo on purpose; see the legal notes in branding/legal-gaps-and-name.md.
- Still open before a public launch: see LAUNCH_CHECKLIST.md.

## Languages (English, தமிழ், हिन्दी)
- A language switcher sits at the right end of the top menu. The choice is saved on the visitor's device (`vaanvali.prefs`), and the first visit follows the browser language.
- All menu items, layer names, forecast panels, About, Terms, Privacy, Disclaimer, Alerts, Copyright, Contact, Grievance, Official links, Updates, Data Sources, footer and the 3D intro tagline are translated.
- Translations live in `i18n_data.json` (read by `build.py`). `i18n_review.csv` lists every English/Tamil/Hindi pair for a reviewer to sign off.
- **Before launch: have a native speaker and a lawyer review the legal and safety text in Tamil and Hindi.** The translations are a careful draft, not certified legal translations.
- Place names drawn on the 3D globe and model names (ECMWF, GFS, ICON) stay in English.
- If you add or change English text in `app.html`, add it to `i18n_data.json`; untranslated text simply shows in English.

## Satellite view, damage pictures, El Niño and moving rain clouds (added 8 Dec 2026)
- **Why the old satellite view looked broken:** it was one saved 1024-pixel picture from 28 Nov 2026 baked into the page (`sats2.json`). It never refreshed and went blurry when zoomed in. It is replaced by live map tiles, and the page is 1.2 MB smaller.
- **Satellite view now:** live tiles straight from NASA GIBS and Esri, free and with no key. Choose a picture in the "Satellite" list under the map: daily true colour (NOAA-20, NOAA-21, Terra), sharp photo map (Esri, street level), flood and water false colour, NASA 3-day flood water map, satellite rain (IMERG), plant health and drought (NDVI), ground heat, daily night lights (power cuts after storms) and normal night lights. For daily pictures the Day slider goes back 10 days, so you can compare before and after a storm or flood (Play steps through the days).
- `sat_layers.py` reads NASA's tile list once a day in the workflow and tells the page the right tile set and newest date for each picture. Without it the page uses built-in settings and tries the other NASA tile sets by itself if one fails.
- **El Niño page** (menu: El Niño): NOAA CPC status and synopsis, weekly Niño-3.4, the RONI index chart with the ECMWF SEAS5 Niño-3.4 outlook, the Indian Ocean Dipole outlook, a month-by-month rain and temperature outlook for India and five regions (Tamil Nadu and Puducherry included), what El Niño usually does in each season, and IMD's El Niño-year monsoon table. `enso.py` refreshes it every 12 hours; `enso.json` is the saved starting copy.
- **Map layers "Rain vs normal (months)" and "Temperature vs normal (months)"** under "El Niño outlook": ECMWF SEAS5 monthly anomalies on the India grid; the Month slider moves through the next 6 to 7 months. Tapping a place also shows its monthly outlook.
- **"Rain clouds, moving"** (Weather list): shaded 3D-looking clouds drawn from the ECMWF cloud cover and rain forecast, with blue rain under them, drifting with the wind. After the first refresh the Time slider covers the next 48 hours, hour by hour (`refresh.py` now also fetches hourly cloud cover and rain for the India grid). It is an illustration of the forecast, not a photo; the satellite view shows real clouds.

## Worldwide view
- **World weather grid** (`world.py`, every 12 hours): ECMWF IFS via Open-Meteo on a 6 degree grid from 66 S to 78 N (1,500 points): temperature, night low, rain, wind, cloud and humidity now, plus 10 days of highs, lows, rain and peak wind. The page loads it as `world.json` after the globe opens and blends it with the sharper India grid at India's edge. Until the first run makes it, the page shows India only.
- **Wind particles, ocean wind and moving rain clouds** cover the whole globe (rain clouds outside India show clouds now, not the 48-hour animation).
- **Exact forecast anywhere**: tapping a place outside India asks Open-Meteo for that spot in its own time zone.
- **World cities** (`world_places.json`, made by `tools/make_world_places.py` from the GeoNames copy in the `geonamescache` package): every city of 100,000 people or more, every capital and each country's largest city, in English (Tamil names where GeoNames has them). Places inside India's boundary as claimed by the Government of India are filed under India. Web search (Open-Meteo geocoding) now covers every country.
- India only for now: air quality, soil, evaporation, dust and gases, the 60-day and El Niño outlooks, wave height, and the 48-hour rain-cloud animation.
