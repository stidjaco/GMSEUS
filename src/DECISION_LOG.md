# Decision Log

A record of methods that were tried, tested, kept, or dropped in the GM-SEUS processing scripts, and why. In software engineering this is usually called a decision log, or a set of Architecture Decision Records (ADRs).

**Add an entry** when a method is tested against an alternative, or when a choice is made that a later reader might question. Newest entries go at the bottom. Do not rewrite past entries; if a decision is reversed, add a new entry that points back to the old one.

Each entry has: **Status** (Adopted, Rejected, Not carried over, Superseded), **Script**, **Context** (the question), **What was tested**, **Result**, and **Decision**.

| ID | Date | Script | Decision | Status |
|---|---|---|---|---|
| [D-001](#d-001-superpixel-segmentation-snic--slic-before-clustering) | 2026-12-18 | script3 | Superpixel segmentation (SNIC / SLIC) before clustering | Rejected |
| [D-002](#d-002-connected-panel-row-check-shpcnctd) | 2026-12-18 | script3 | Connected panel-row check (`shpCnctd`) | Not carried over |

## Temporary fixes in v3.0, to remove in the next version

Each is marked `TEMPORARY` in the code. They are only needed because some v3.0 files were made before the functions were corrected. In the next version, run each one first: if it prints 0, delete it. If it does not, find out why before deleting it.

| Script | Section | What it does | Why it is no longer needed | Remove when |
|---|---|---|---|---|
| script4 | Merge New Panel Shapes with Existing Shapes | Drops duplicate OSM panel-rows | script2 now drops them (`dropSelfOverlapGDF` on `osmPanels`) | It prints 0 |
| script6 | Assign Interpreted Years | Drops duplicate arrays | script2 now drops them (`osm`, and again after all sources are merged) | It prints 0 |
| script7 | Assign Final Panel-Row Attributes to Panel-Rows | Drops panel-rows that are exact copies | `dropSelfOverlapGDF` now also finds copies narrower than 2 m, in script2 and script4 | It prints 0 |
| script7 | Assign Final Panel-Row Attributes to Panel-Rows | Drops panel-rows without an array (505 in v3.0, each smaller than 30 m2) | script6 now drops them when it removes their array ('Remove Panel-Rows of Removed Arrays') | It prints 0 |
| script7 | STOP: Make Necessary and Version-Specific Corrections | Resets `storage` to Yes or Unknown, and fills missing `grndCvr` with unknown | script2 now sets both. It had set storage to Yes for every USPVDB array, because USPVDB v4.0 reports no battery as 'missing' instead of null | The storage and ground cover counts are the same before and after it |
| script7 | Drop Reported Capacities That Do Not Fit the Mapped Area | Drops the reported capacity of projects above 3 MWdc per hectare of array area (79 projects, 4.4 GW in v3.0), so it is estimated from panel-row area and efficiency (0.5 GW). The limit is the theoretical maximum (about 2 to 2.5) plus a margin for incomplete outlines | Once script2 defines projects before attaching capacity, reported capacity should fit the mapped area | It prints few projects, and those are checked by hand |
| script7 | Estimate Optimal Tilt for Fixed-Axis Arrays | Estimates tilt from latitude (Martin-Chivelet, 2016) | PVGIS was offline through January 3, 2027 | PVGIS is back: use the PVGIS cell |

**Not temporary:** `checkArrayGeometries` in scripts 2 and 4 to 8, and the script6 step that removes the panel-rows of removed arrays.

**File types:** all intermediate products are saved as geopackages starting 2026-12-28. The v3.0 intermediate shapefiles made before then were converted with `gu.convertSpatialFile`, and the old shapefiles can be deleted once v3.0 is released.

**Still to fix in script2 for the next version (project definition):** script2 attaches names and capacities to individual shapes before deciding which shapes form a project, so a site drawn in several pieces can have its name and capacity on only some of them (e.g., Cottonwood Bayou Solar). Define projects once in script2 (by source project ID and distance), then attach names and capacities to the whole project, and choose the distance by testing on USPVDB, where the true projects are known. This would replace the name and capacity joins in script6.

**Known limitation in v3.0:** 79 projects have a reported capacity too large for their mapped area (over 3 MW per hectare), from the issue above or from incomplete outlines. Their capacity is estimated from the mapped area instead (temporary cell in script7), so it is too low where only part of the site is mapped (e.g., Highlander Solar Energy Station 1, Winfield Solar). Joining unnamed nearby pieces by expected capacity was tested and not used: on USPVDB projects 98% of joins were correct, but only half of the missing pieces were found, and the result depended on an assumed capacity per area. Several large OSM projects have rough outlines and should be updated with newer OSM data.

**Still to fix in script2 for the next version:** a hand-digitized array that covers only part of a USPVDB array replaces the whole USPVDB shape (e.g., Calhoun Solar).

**Still to fix in script2 for the next version (AC above DC capacity):** 27 arrays in v3.0 have a reported AC capacity above their DC capacity, mostly from USPVDB. Most differences are small, but three sites look wrong in the raw USPVDB v4.0 file: Texas Solar Nova 1 (1.8 MWdc, 252 MWac), Arlington Energy Center II (135.8, 233), and RE McKenzie 1 (6.3, 30). If their AC values are right, v3.0 is missing about 0.5 GWdc (0.2% of the total). Proposed rule: where reported DC is below AC, treat DC as missing, so script7 estimates it. Before adding it, check that AC is the correct value in most of these cases, and whether small differences should be left alone.

**Changed for the next version (blank name and storage technology):** `name` and `storTech` are blank where not reported in v3.0. script2 (export of the merged arrays) and script7 (Assign Final Panel-Row Attributes to Arrays) now set them to `unknown`, and projects take the first reported value from their largest array. When v3.1 is released, remove the v3.0 exception for blanks in DATA_README. Still open: `storTech` has several labels for the same technology (e.g., `LIB`, `Lithium-Ion`, `Lithium-ion`).

**Still to decide for the next version (IDs between versions):** script6 numbers `arrayID` from 1 to the number of arrays in every version, so IDs do not carry over. Of 17,880 v2.1 arrays matched by location to v3.0 arrays, none kept its `arrayID`, although the v2.1 README said it would stay the same between versions. `panelID` is also reassigned. Until this is solved, match versions by location, not by ID. Possible fix: match new arrays to the prior version by overlap, keep the ID where they match, and give new arrays new numbers. Decide what happens when an array is split or merged, and whether `projectID` should be kept the same way.

**Moved to the next version (generation and emissions):** not part of the v3.0 release. When added in v3.1, return these to the CHANGELOG, README, and DATA_README, with their files (`Attributes/EnergyEmissions`) and attribute fields:
- eGRID subregion and Regional Transmission Organization (RTO) attributes
- Modeled annual electricity generation for 25 years post installation (pvlib, TMY from PVGIS), with temperature-zone dependent degradation rate from Jordan et al., 2022
- Annual grid emissions offset from electricity (kgCO2e, Cambium and eGRID based)

---

## D-001: Superpixel segmentation (SNIC / SLIC) before clustering

**Status:** Rejected  
**Script:** `script3_getSolarPanelsLocal.ipynb` (replaces `script3_getSolarPanels.js`)

**Context.** The GEE version (`script3_getSolarPanels.js`) ran SNIC superpixel segmentation (`seedGrid(2)`, so segments of about 2 x 2 pixels, compactness 0, 4-connectivity) on the NAIP indices and textures, then trained the X-means clusterer on the segment means. It was added because it worked better than no segmentation at the time, but with a concern that it could make panel-rows too big. The local version clusters pixel values directly. The question was whether to restore superpixels.

**What was tested.** The local notebook's own code (random forest, K-means with 4 clusters, majority vote, islands and holes, convex-hull panel-rows), run three ways on the same NAIP:
* no superpixels (pixel values),
* SLIC superpixels (scikit-image; SNIC is a non-iterative form of SLIC) on a regular 2-pixel seed grid, compactness 0.01 (near spectral-only, closest to SNIC compactness 0),
* SLIC as above, compactness 0.1 (some spatial pull).

48 small to medium arrays (0.8 to 27 ha, median 2 ha) in 9 states across latitude and longitude (AZ, CA, CO, FL, IL, MA, MN, NC, TX), against the two NAIP-delineated panel-row sets: 21 arrays with hand-digitized v3.0 panel-rows (`GMSEUSv3_0_digAll`), and 27 with v2.0 NAIP panel-rows (`GMSEUS_Panels_Final_2025_v2_0`, made with the GEE method and SNIC). Array outlines were made from the reference panel-rows (10 m buffer-dissolve-unbuffer).

Because a horizontal offset of about a meter between NAIP years can make well-delineated panel-rows look misclassified, accuracy was measured with location-free statistics only: total panel-row area, panel-row count, and panel-row shape from each row's minimum rotated rectangle (median area, width, length, elongation, rectangularity, orientation), each as predicted / reference. Cost was measured as classification time and peak memory, including two larger arrays (58 and 232 ha) run one at a time.

**Result.** Median of predicted / reference (1.00 = matches the reference):

| | No superpixels | SLIC, compactness 0.01 | SLIC, compactness 0.1 |
|---|---|---|---|
| Arrays with panels detected | **83%** | 79% | 81% |
| Panel-row count | **0.99** | 0.96 | 0.98 |
| Median panel-row area | **1.02** | 1.21 | 1.09 |
| Panel-row width | **1.08** | 1.22 | 1.15 |
| Panel-row length | 1.00 | 1.00 | 1.00 |
| Total panel-row area | **1.04** | 1.24 | 1.13 |
| Closest to the reference on row count (38 arrays detected by all three) | **71%** | 24% | 5% |

* Superpixels made panel-rows wider, not longer: the averaging blends row edges into the gaps between rows. This confirms the original concern that segmentation inflates panel-rows.
* The same held against each reference on its own, including the v2.0 panel-rows that were made with SNIC (median panel-row area 0.97 with no superpixels, 1.17 with SLIC at compactness 0.01).
* Compactness 0.1 roughly ties with no superpixels on a few "within 20%" counts, but is worse on detection and width. Compactness 0.01, the closest to the GEE setup, is clearly worse.
* Cost: classification time +16% on small arrays and +55 to 75% on 58 to 232 ha arrays; peak memory +50 to 90% (232 ha array: 1.9 to 3.7 GB). Extrapolated to the full run (12,461 million pixels inside arrays, classification only): about 15 CPU-hours without superpixels vs. about 25 with. The largest array (2,033 ha) would need about 15 to 17 GB without superpixels and over 30 GB with them.
* Separate from superpixels: in AZ, every variant found about half as many panel-rows as the reference, each about twice the reference size (neighboring rows joined). See D-002.

**Limitations.** 48 arrays, mostly small (38 detected by all three variants). The NAIP year used may differ from the imagery the references were drawn on. The statistics measure size, count, and shape, not position.

**Decision.** Superpixels are not used. The local notebook clusters pixel values directly.

---

## D-002: Connected panel-row check (`shpCnctd`)

**Status:** Not carried over (never applied in the GEE version)  
**Script:** `script3_getSolarPanelsLocal.ipynb` (replaces `script3_getSolarPanels.js`)

**Context.** When two neighboring panel-rows touch in the classified image (often by a single pixel), they are vectorized as one polygon, and its convex hull then covers both rows and the gap between them, at least doubling the panel-row size.

**What it does.** For each panel-row polygon, `script3_getSolarPanels.js`:
1. eroded the polygon by just over one pixel (0.65 m) to break thin pixel bridges between rows, then buffered it back;
2. set `shpCnctd` to true if the eroded shape was still more than twice the median panel-row area (two or more rows joined);
3. was meant to keep the eroded pixel outline (`outShp`) instead of the convex hull when `shpCnctd` was true.

**Finding.** Step 3 was never applied: the export line is `feature.setGeometry(convHull)`, not `outShp`, so every panel-row was exported as its convex hull in every GitHub version. `shpCnctd` was saved as an attribute, but no later script reads it.

**Decision.** Left out of the local notebook, so the output matches what the GEE version actually produced. Joined panel-rows still occur (see the AZ result in D-001) and must be accounted for in the processing that follows (script4).
