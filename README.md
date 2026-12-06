# Vaanvali: live data package

Rebuilds the site every 6 hours with fresh forecasts and publishes it on GitHub Pages (free).

## What refreshes automatically
- ECMWF IFS, ECMWF AIFS, NOAA GFS, DWD ICON forecasts (10 days, India grid)
- Air quality PM2.5 and PM10 (CAMS, via Open-Meteo)

## What does NOT refresh yet (kept from the saved snapshot)
- Satellite images, cyclone tracks, 60-day outlook, soil moisture, evaporation, dust and gases, pollution forecast
  These need their own fetch steps. The page shows the snapshot date for them.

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
