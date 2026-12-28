# Changelog

All notable changes to the GM-SEUS dataset and code are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions correspond to the citable Zenodo releases of the dataset and code, not
to individual commits. A new entry is added when a new version DOI is minted.

- Dataset (all versions): https://doi.org/10.5281/zenodo.14827818
- Code (all versions): https://doi.org/10.5281/zenodo.14829529
- Article: [Stid et al., 2025, *Scientific Data*](https://doi.org/10.1038/s41597-025-05862-4)

## [3.0] - Unreleased

### Added
- **Projects** as a dataset separate from **arrays**, linked by `projectID`. An array is one or more adjacent panel-rows of the same installation year and the row-spacing between them, as a single spatially connected object. A project is the full development area of one installation: one or more arrays together with fencing, setback, and supporting electrical infrastructure, which can be disconnected with non-transformed land between them. Motivated in part by [Hu et al., 2025](https://doi.org/10.1038/s43247-025-02862-5)
- Project boundaries from a 20 m buffer-dissolve-union of arrays, leaving a small buffer (3 m below 0.3 MW, 7 m at or above 0.3 MW) to cover the fenced area required by international fire code for vegetation control and fire apparatus access roads
- **Inverters** dataset: 11,223 inverter centroids linked to projects by `projectID`, from OpenStreetMap (national), the NLR Panel-Segmentation Project (Texas), and GM-SEUS manual digitization (Michigan). Projects report `numInvert`
- NASA EarthRISE South Carolina Disasters Team solar panel-row dataset (RISESC), with array boundaries created from panel-rows
- NLR Panel-Segmentation Project panel-rows in Texas (PanelSeg), with array boundaries created from panel-rows ([doi](https://doi.org/10.21948/3022271))
- Solar PV Boundary Delineation Project within the Western Interconnection (WestUS) array and project site boundaries ([doi](https://doi.org/10.5281/zenodo.17058755))
- Satlas solar farm arrays from the Allen Institute for AI (SATLAS)
- New panel-rows and array boundaries from GM-SEUS manual digitization ([doi](https://doi.org/10.5281/zenodo.17042798))
- `numMod`: estimated module count
- `modConfig`: estimated module configuration of panel-rows
- `projArea` and `arrayArea`: project and array boundary areas (replacing `totArea`)
- Commission error arrays as an exclusion dataset, alongside rooftop arrays
- 3,083,007 new panel-rows (575 km²) across 11,865 arrays from a new NAIP panel-row extraction

### Changed
- Updated all source datasets to latest versions (as of 2026-11-16)
- Intermediate products are now saved as geopackages instead of shapefiles, which cut column names to 10 characters and can make valid shapes invalid
- Array and project boundaries now use a buffer-dissolve-union with mitred joins, giving simpler boundaries
- Panel-row extraction now uses the most recent NAIP imagery (through November 2025) from the Microsoft Planetary Computer
- Improved installation year detection, now run locally on seasonal Landsat composites (range: 2006-2025; project-level error against USPVDB: MAE 1.09 years, mean signed error -0.02 years, where negative is estimated early)
- Installation year is consistent within a project: a reported year takes precedence over an estimated year, and arrays without a reported year take the year of their project
- Reported project capacity is divided among the arrays of a project by array area, so array capacities sum to the reported project capacity
- Sites mapped in several pieces are kept as one project (including pieces from different sources with the same name and reported capacity within 3 km, or with the same name within 1 km), so reported capacity is counted once
- `effInit` and `capMWDCest` for CdTe arrays now use First Solar module datasheets by installation year
- `rowSpace` and `avgSpace` are now measured straight across to the next panel-row. Previously, the next row in the same line (end to end) could be used, and some neighboring rows were missed, giving incorrect spacing and `GCR2`. `avgSpace` is no longer filled with the median where it can not be measured, and `GCR2` is extrapolated for those arrays
- Array `avgLength`, `avgWidth`, and `avgSpace` are now medians, as documented (previously means), so a few erroneous panel-rows do not change the array value
- The main pipeline is now entirely Python and runs locally, replacing the Google Earth Engine JavaScript steps
- Data repository reorganized into `Spatial/`, `Attributes/`, and `Docs/`. Spatial files are GeoPackage and attributes are CSV, and file names no longer include the release year

### Removed
- Shapefile outputs
- Panel-row `pnlSource`: panel-row `Source` is now the panel-row boundary source (previously in `pnlSource`), not the source of the array the panel-row belongs to, which remains on the array

### Known issues
- OpenStreetMap arrays and panel-rows are missing for Washington State and for New York State outside New York City: the OSM region lookup matched Washington, D.C. and New York City instead of the states. Minor in practice, as most of this array area is already in GM-SEUS from other sources (about 208 OSM arrays and 0.84 km² are not, of about 4,486 km² of array area). Fixed in the code, to be updated in v3.1

## [2.1] - 2026-07-19

### Added
- `name`: project name from source datasets where available
- `storage`: whether the array is co-located with battery storage (`Yes`, `No`, `Unknown`), from USPVDB and LBNL USS
- `storTech`: storage technology type (e.g., lithium-ion), from LBNL USS
- `storMW`: storage power capacity (MW), from LBNL USS
- `storMWh`: storage energy capacity (MWh), from LBNL USS
- `storInstYr`: storage installation year, from LBNL USS
- `sourceConf`: geometry confidence rating (`high`, `medium`, `low`), qualitatively attributed from array `Source` based on boundary delineation method (e.g., expert interpretation, citizen science, machine learning), and panel-row presence (`numRow` > 0)

### Changed
- Updated USPVDB source dataset to the most recent version (as of 2025-07-13)
- `modType` now separates `thin-film` into `cdte`, `cigs`, `a-si`, and `thin-film-other` using EIA Form 860 data where available (e.g., USPVDB, LBNLUSS)
- Updated array `Source` for all `GMSEUSgeoref_v2_0` arrays, properly attributing the original spatial source and the georeferencing or digitization method for arrays derived from the v1.0 point data and released in v2.0

## [2.0] - 2026-04-20

### Added
- CEC Solar Footprints in California (CECSFC) and Global Renewables Watch (GRW) polygon datasets
- 24,182 hand-delineated panel-rows (5.29 km²) across 1,485 arrays
- 24.4 km² of new array area (95 arrays), 89 new arrays (17.4 km²), and georeferenced metadata for 1,225 arrays
- `grndCvr` ground cover management practice attribute, derived from NREL InSPIRE (agrivoltaic = vegetation) and CEC (parking lot = impervious)
- `capMWAC` and `capMWACest` reported and estimated AC capacity attributes
- Documentation for panel-row digitization and array georeferencing workflows

### Changed
- Updated all source datasets to latest versions (as of 2025-11-07)
- Installation year now uses reverse temporal segmentation (inspired by [Cullerton et al., 2025](https://doi.org/10.1016/j.srs.2025.100322)), extending the range to 2006–2024 (MAE: 1.84 years)
- Centralized core utilities into `osmUtils.py`, `gmseusUtils.py`, and `geeUtils.js`
- Consolidated installation year validation into a single Google Earth Engine script
- Updated CRS for SHP and GPKG outputs to EPSG:6350

## [1.0] - 2025-04-06

### Added
- Initial public release of GM-SEUS: harmonized ground-mounted solar arrays and panel-rows across CONUS, with value-added attributes (installation year, azimuth, mount technology, panel-row dimensions, inter-row spacing, ground cover ratio, tilt, and installed capacity)