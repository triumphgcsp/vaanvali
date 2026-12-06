# Vaanvali: live data package

Rebuilds the site every 6 hours with fresh forecasts and publishes it on GitHub Pages (free).

## What refreshes automatically
The workflow runs every hour.
- Every hour: cyclone tracks over the Indian Ocean from GDACS (`cyclones.py` writes `cyclones.json`). An open page re-reads `cyclones.json` every 10 minutes, so a new storm appears without a reload.
- When the cached forecasts are 5.5 hours old (about every 6 hours): ECMWF IFS, ECMWF AIFS, NOAA GFS, DWD ICON forecasts (10 days, India grid), air quality PM2.5 and PM10, and ocean wind, gusts, pressure and wave height on a 2.5 degree Indian Ocean grid (`refresh.py`). The last good forecast file is kept in the Actions cache between runs.
- Live in the visitor's browser: when someone opens a place, the exact forecast for that spot (ECMWF IFS and AIFS, hourly for 72 hours and daily for 10 days) comes straight from Open-Meteo. Place search uses the built-in list first and the Open-Meteo place search for anything not in it.

## What does NOT refresh yet (kept from the saved snapshot)
- Satellite images, 60-day outlook, soil moisture, evaporation, dust and gases, pollution forecast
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
