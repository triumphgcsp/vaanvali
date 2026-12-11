# Vaanvali launch checklist (read before telling the public)

The site works as it is and is safe to put online for testing. Before you promote it to the public, close these items.
A lawyer should review the final Terms, Privacy and Disclaimer text.

## Must do
1. **Official India boundary.** The terms say the map shows India "as claimed by the Government of India", but the outlines come from Natural Earth and DataMeet. Replace them with the Survey of India outline, including all of Jammu and Kashmir, Ladakh and Arunachal.
2. **Open-Meteo licence.** The free tier is for non-commercial use. Ask Open-Meteo in writing whether a free, ad-free site run by a company qualifies, or take their paid plan.
3. **Company details.** Add the registered office address and CIN (Corporate Identity Number) of SSTECH SALEM COMMERCIAL PRIVATE LIMITED to Contact Us and the footer.
4. **Grievance officer.** Name a person and give timelines (for example, acknowledged within 48 hours, resolved within 15 days).
5. **Trademark and domain.** Search IP India (classes 9 and 42) for "Vaanvali". As of 29 Nov 2026 a web search found no clash, and vaanvali.in and vaanvali.com looked unregistered. Buy them at a registrar, then set the custom domain under Settings > Pages.

## Should do
6. Add a "last updated" date to the Terms, Privacy and Disclaimer pages.
7. Add Hindi and Tamil versions of the "not official" notice.
8. The 60-day outlook, soil moisture, evaporation, dust and gases do not refresh automatically yet. The page shows the snapshot date for them. (Cyclone tracks now refresh every hour and ocean wind every 6 hours.)
9. Privacy text now says that the exact place forecast and place search go from the visitor's browser to Open-Meteo. Include this in the lawyer's review.
11. **Street map boundaries.** The OpenStreetMap street map shows borders as OpenStreetMap maps them, which in Jammu and Kashmir, Ladakh and Arunachal Pradesh is not the boundary claimed by the Government of India. Before public launch, either limit the street map to zooms where no international border shows, or use a tile source with the official boundary (for example ISRO Bhuvan or a licensed Indian provider). OSM's free tile servers are also only for light use.
14. **Other countries' borders.** Outside India the outlines are Natural Earth's and the street map's, which follow neither side in some disputes (for example Western Sahara, Kosovo, Crimea, Taiwan). The page says they are approximate and not an endorsement. Visitors from other countries may expect their own government's version; this is a known limit, not a bug.
12. **Esri World Imagery terms.** The sharp photo map uses Esri's public tile service, which Esri allows for non-commercial use with credit. Because the site is run by a company, confirm with Esri (or switch that one option to NASA imagery only) before promoting the site. The other satellite pictures are NASA's and free with credit.
13. **El Niño page facts.** The "This El Niño: 2026 to 2027" list is written by hand from IMD and WMO statements of Sep to Nov 2026. Update it when IMD issues new outlooks (next: the January to March outlook, and the April monsoon forecast). The status cards and charts refresh by themselves.
10. Open-Meteo free limit is 10,000 calls a day. The workflow uses about 1,600 calls per forecast run (4 runs a day) plus 1,500 per world grid run (2 runs a day), about 9,400 a day in all. Do not make the world grid finer or more frequent without a paid plan. Visitors' place forecasts count against each visitor's own address, not yours.

## Never do
- Never show a past cyclone as live, use government names, logos or red/orange/yellow warning colours, or put a map of India in the logo without the official boundary.
- [ ] Native-speaker and lawyer review of Tamil and Hindi legal/safety text (see i18n_review.csv)

## Hourly, fog, high-up and infrared features (11 Dec 2026)
- [ ] After the first workflow run, check the Actions log for "hourly maps refreshed" and open the "Fog and visibility" and "Wind high up" layers on the live site.
- [ ] Open Satellite > "Infrared clouds" and check that pictures appear and the time slider steps back in half hours. If not, check the GIBS layer names in `sat_layers.py`.
- [ ] Zoom into a district on "Temperature, hourly" and check the legend shows "Fine detail" and the point spacing.
- [ ] Native speaker review of `i18n_review_extra.csv` (Tamil and Hindi).
