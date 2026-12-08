# Homepage map previews

The three PNGs are browser screenshots of the project’s own interactive map. Each image links to the same selected record on the English and Spanish homepages. The Spanish captions describe the records in Spanish. The original map labels appear in English.

| File | Interactive view | Selected record |
|---|---|---|
| [map-catahoula.png](map-catahoula.png) | [Catahoula and neighboring records](https://prisonrecords.github.io/Map/map.html#view=local&id=public-card-0012¢er=public-card-0012) | Catahoula Parish Sheriff / Correctional Center |
| [map-phones.png](map-phones.png) | [Phones and commissary](https://prisonrecords.github.io/Map/map.html#view=Phones+%26+commissary&id=public-card-0048¢er=public-card-0048) | Correct Solutions Group |
| [map-winn.png](map-winn.png) | [Winn contribution](https://prisonrecords.github.io/Map/map.html#view=Winn+contribution&id=r-victory¢er=r-victory) | Higgins Victory Committee |

## Refresh after a map update

From the repository root, run the following in a Python environment with Playwright and its Chromium browser installed. To use a local Chromium binary, pass its path with `--chromium`.

```sh
python tools/capture_home_maps.py
```

The script opens each view from the local checkout, checks the active record and captures the map area at a 1190 × 815 CSS-pixel viewport with a 1.45 device scale factor. Fonts and browser versions can change rasterization. Verify each image against its linked map before publishing it.

## Share images

| File | Used for | What it states |
|---|---|---|
| [prisonrecords-trump-full-circle-20261208.jpg](prisonrecords-trump-full-circle-20261208.jpg) | English homepage, README, CoreCivic and GEO evidence pages (og:image, 1280 × 640), from December 8, 2026 | Full circle: Trump's Jan. 20, 2025 border emergency (Proclamation 10886); one ICE urgency justification (JA-20-0057) covering 3 detention contracts, each not competed, only one source solicited, one offer: 2 CoreCivic, 1 GEO (USAspending); $214,211,085.19 paid and $409,651,869.55 committed on their orders, $121,120,247.03 to CoreCivic and $93,090,838.16 to GEO (USAspending outlays, Dec. 8, 2026); $500,000 each from CoreCivic and GEO to the Trump Vance Inaugural Committee in Dec. 2024 (LD-203 reports; FEC filing 1910509) plus $5.628M from GEO companies to MAGA Inc. (FEC); Trump's stock purchases in both on Jan. 30, 2025 (OGE 278e). Sources: [CoreCivic evidence page](../../../../Pipeline/ICE%20and%20federal%20funding/Emergency%20procurement%20and%20detention%20spending/01%20-%20Federal%20CoreCivic%20awards%20and%20subsequent%20distributions/README.md). |
| [prisonrecords-trump-full-circle-20261208-es.jpg](prisonrecords-trump-full-circle-20261208-es.jpg) | Spanish homepage and README, from December 8, 2026 | The same statements in Spanish. |
| [prisonrecords-full-circle-20261208.jpg](prisonrecords-full-circle-20261208.jpg) | Previous English share image (December 8, 2026) | Full circle: Trump's Jan. 20, 2025 border emergency (Proclamation 10886); ICE's Mar. 18, 2025 North Lake contract with GEO, not competed, urgency exception, one offer (USAspending); $93.09M paid out of $122.04M committed on its orders (USAspending outlays); $5.628M from GEO Reentry Services and GEO International Holdings to MAGA Inc. since Oct. 2025 (FEC); Trump's GEO stock purchase on Jan. 30, 2025 (OGE 278e, p. 422). Sources: [GEO evidence page](../../../../Pipeline/ICE%20and%20federal%20funding/Emergency%20procurement%20and%20detention%20spending/03%20-%20GEO%20Group%20ICE%20funding%20and%20political%20contributions/README.md). |
| [prisonrecords-full-circle-20261208-es.jpg](prisonrecords-full-circle-20261208-es.jpg) | Previous Spanish share image (December 8, 2026) | The same statements in Spanish. |
| [prisonrecords-landry-full-circle-20261208.jpg](prisonrecords-landry-full-circle-20261208.jpg) | Louisiana Camp 57 evidence page (og:image, 1280 × 640), English homepage and README, from December 8, 2026 | Full circle in Louisiana: Gov. Landry's order JML 25-094 suspends state bid laws for Camp J from Aug. 25, 2025 (§4); the Camp 57 cooperative endeavor agreement with ICE 47 Processing Center LLC is dated Aug. 29, 2025 (signed agreement); ICE 47 registered Aug. 5, 2025 at 192 Bastille Lane, Suite 200, Ruston (Secretary of State); $15,428,097.47 in state payments to ICE 47 (payment register); 8 contributions totaling $39,500 to Landry from LaSalle companies giving the same suite, 2021–2025, $12,000 of it on Nov. 3, 2025 (La. Board of Ethics). Sources: [Camp 57 evidence page](../../../../Pipeline/ICE%20and%20federal%20funding/Emergency%20procurement%20and%20detention%20spending/02%20-%20Louisiana%20Camp%20J%20renovation%20and%20ICE47%20operations/README.md). |
| [prisonrecords-landry-full-circle-20261208-es.jpg](prisonrecords-landry-full-circle-20261208-es.jpg) | Spanish homepage and README, from December 8, 2026 | The same statements in Spanish. |
| [prisonrecords-money-both-ways-20261207.jpg](prisonrecords-money-both-ways-20261207.jpg) | Previous English share image (December 7–8, 2026) | ICE committed $16.4M to GEO Group on Aug. 31, 2026 (USAspending); a GEO subsidiary's $1M to MAGA Inc. and MAGA Political Fund is dated Sept. 1, 2026 (FEC, IRS Form 8872); MAGA Political Fund pays White House event catering and rental (IRS Form 8872); Trump's disclosure lists a GEO stock purchase on Jan. 30, 2025. Sources: [GEO evidence page](../../../../Pipeline/ICE%20and%20federal%20funding/Emergency%20procurement%20and%20detention%20spending/03%20-%20GEO%20Group%20ICE%20funding%20and%20political%20contributions/README.md). |
| [prisonrecords-money-both-ways-20261207-es.jpg](prisonrecords-money-both-ways-20261207-es.jpg) | Previous Spanish share image (December 7–8, 2026) | The same statements in Spanish. |
| [prisonrecords-social-preview-20261207.jpg](prisonrecords-social-preview-20261207.jpg) | Earlier general share image (replaced December 7, 2026) | Project name and topics only. |
