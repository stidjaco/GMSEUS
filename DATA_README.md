# A distributed ground-mounted solar energy dataset with sub-array design metadata in the United States
Data repository for the Ground-Mounted Solar Energy in the United States (GM-SEUS) spatiotemporal dataset of solar projects, arrays, panel-rows, and inverters, created using existing datasets, machine learning, and object-based image analysis to enhance existing sources. The peer-reviewed article supporting this dataset is [A harmonized dataset of ground-mounted solar energy in the US with enhanced metadata](https://doi.org/10.1038/s41597-025-05862-4).

This is the data README. It describes the files and attributes in the data repository and is distributed with the data (`GMSEUS/Docs/`). The code that creates the dataset, and how to run it, is described in the [GitHub code repository](https://github.com/stidjaco/GMSEUS) `README.md`.

## Current Version Notes
This is the 2026 release of GM-SEUS (version 3.0). All input datasets are up-to-date through November 16th, 2026. All technical updates are documented in the `CHANGELOG.md`.

### Major Technical Updates
* Separated **projects** from **arrays**. An array is one or more adjacent panel-rows of the same installation year and the row-spacing between them. A project is the full development area of one installation, comprising one or more arrays with fencing, setback, and supporting infrastructure. Projects and arrays are now separate datasets linked by **projectID**. Motivated in part by [Hu et al. (2025)](https://doi.org/10.1038/s43247-025-02862-5)
* Project boundaries are approximated by a 20 m buffer-dissolve-union of arrays, leaving a small buffer (3 m below 0.3 MW, 7 m at or above 0.3 MW) to cover the fenced area required by international fire code for vegetation control and fire apparatus access roads. Array and project boundaries now use mitred joins, giving simpler boundaries
* Added an **inverter** dataset of 11,223 inverter centroids from OpenStreetMap (national), the NLR Panel-Segmentation Project (Texas), and GM-SEUS manual digitization (Michigan), with each inverter linked to its project by **projectID**
* Added estimated module count (**numMod**) and module configuration (**modConfig**)
* Reported project capacity is now divided among the arrays of a project by array area, so array capacities sum to the reported project capacity
* Improved installation year detection, now run locally on seasonal Landsat composites (range: 2006-2025; project-level error against USPVDB: MAE 1.09 years, mean signed error -0.02 years, where negative is estimated early)
* Installation year is now consistent within a project: a reported year takes precedence over an estimated year, and arrays without a reported year take the year of their project
* CdTe module efficiency is now taken from First Solar module datasheets by installation year
* Panel-row extraction now uses the most recent NAIP imagery (through November 2025) from the Microsoft Planetary Computer, adding 3,083,007 new panel-rows (575 km<sup>2</sup>) across 11,865 arrays
* Added new source datasets: PanelSeg, WestUS, and SATLAS, and new panel-rows and array boundaries from GM-SEUS manual digitization (see **Downloaded Data Files**)
* Added a commission error dataset as an exclusionary resource, alongside rooftop arrays
* Reorganized the data repository (see hierarchy below). Spatial files are provided as geopackages, and attributes as comma separated values. Shapefiles are no longer provided, and file names no longer include the release year

## GM-SEUS Dataset Description
All derived data products are available in this Zenodo Repository. All input datasets can be downloaded from the source files described in **Downloaded Data Files**. All intermediate products are available upon request, and are automatically generated in the processing of the code repository.

GM-SEUS v3.0 includes 20,565 commercial- and utility-scale ground-mounted solar photovoltaic and concentrating solar energy projects (265.5 GW<sub>DC</sub>), comprising 33,253 arrays and spanning 4,595 km<sup>2</sup> of project area. Of these, 23,927 arrays (140.0 GW<sub>DC</sub>) include detailed panel-row geometries, comprising 5.4 million unique solar panel-rows across 901 km<sup>2</sup>. When restricted to arrays with high source confidence (**sourceConf**), the dataset contains 28,822 arrays, representing 181.4 GW<sub>DC</sub> and 3,100 km<sup>2</sup>. The dataset also includes 11,223 inverters within 944 projects.

The dataset hierarchy is as follows:

```
GMSEUS/
├── Spatial/
│   ├── Core/
│   │   ├── GMSEUS_Inverters_v3_0.gpkg        (inverterID)
│   │   ├── GMSEUS_PanelRows_v3_0.gpkg        (panelID)
│   │   ├── GMSEUS_Arrays_v3_0.gpkg           (arrayID)
│   │   └── GMSEUS_Projects_v3_0.gpkg         (projectID)
│   ├── Supplemental/
│   │   ├── GMSEUS_NAIP_PanelRows_v3_0.gpkg
│   │   └── GMSEUS_NAIP_Arrays_v3_0.gpkg
│   └── Exclusions/
│       ├── GMSEUS_RooftopArrays_v3_0.gpkg
│       └── GMSEUS_CommissionErrorArrays_v3_0.gpkg
├── Attributes/
│   └── Core/
│       ├── GMSEUS_Projects_v3_0.csv
│       ├── GMSEUS_Arrays_v3_0.csv
│       ├── GMSEUS_PanelRows_v3_0.csv
│       └── GMSEUS_Inverters_v3_0.csv
└── Docs/
    ├── DATA_README.md
    ├── CHANGELOG.md
    ├── GMSEUS_DigGeoref_WorkflowDoc_v2_0.pdf
    ├── Panel_Row_Digitization_Notes.csv
    ├── Solar_Array_Digitization_Notes.csv
    └── sourceDataLicenses.xlsx
```

The four core datasets are nested: each inverter and each array belongs to one project (**projectID**), and each panel-row belongs to one array (**arrayID**).

## GM-SEUS v3.0 Files

### Spatial/Core and Attributes/Core
* **GMSEUS_Projects_v3_0**: Final project dataset containing project boundaries and all project-level attributes. Project boundaries are created from the arrays of each project (EPSG:6350), geopackage and csv
* **GMSEUS_Arrays_v3_0**: Final array dataset containing boundaries from existing datasets and enhanced by buffer-dissolve-erode technique with GM-SEUS panel-rows, containing all array-level attributes (EPSG:6350), geopackage and csv
* **GMSEUS_PanelRows_v3_0**: Final panel-row dataset containing boundaries from existing datasets and newly delineated GM-SEUS panel-rows, containing all panel-row-level attributes (EPSG:6350), geopackage and csv
* **GMSEUS_Inverters_v3_0**: Final inverter dataset containing inverter centroids from existing datasets and newly digitized GM-SEUS inverters within 40 m of a GM-SEUS project (EPSG:6350), geopackage and csv

### Spatial/Supplemental
* **GMSEUS_NAIP_Arrays_v3_0**: All array boundaries created by buffer-dissolve-erode method of newly delineated (NAIP) GM-SEUS panel-rows (EPSG:6350), geopackage
* **GMSEUS_NAIP_PanelRows_v3_0**: All newly delineated (NAIP) panel-row boundaries (EPSG:6350), geopackage

### Spatial/Exclusions
Exclusion datasets are non-exhaustive, and are intended as exclusionary resources to maintain GM-SEUS ground-mounted status and reduce commission error. They contain only **Source**, **version**, and **geometry**.
* **GMSEUS_RooftopArrays_v3_0**: Arrays from input source datasets reported or determined to be rooftop arrays by intersection with OpenBuildingMap building footprints (EPSG:6350), geopackage
* **GMSEUS_CommissionErrorArrays_v3_0**: Array boundaries from input source datasets or prior GM-SEUS versions determined not to be ground-mounted solar arrays (e.g., greenhouses, roads), compiled from manual verification (EPSG:6350), geopackage

### Docs
* **DATA_README**: This file, describing the files and attributes in the data repository, md
* **CHANGELOG**: Technical updates in each version of GM-SEUS, md
* **GMSEUS_DigGeoref_WorkflowDoc_v2_0**: Detailed workflow documentation for digitizing new solar panel-rows and arrays and georeferencing solar array metadata, pdf
* **Panel_Row_Digitization_Notes**: Metadata and contextual information compiled during panel-row digitization, csv
* **Solar_Array_Digitization_Notes**: Metadata and contextual information compiled during solar array digitization and metadata georeferencing, csv
* **sourceDataLicenses**: Input spatial dataset licensing information, documentation, and GM-SEUS compliance, xlsx

### Products not updated in this version
The labeled images for deep learning (`LabeledImages`) are **not included in v3.0**. They are only available in the [v2.1 data repository](https://doi.org/10.5281/zenodo.21445384), and will be shared again once they are updated. The NAIP training dataset (`NAIPtrainRF`) and random forest classifier (`NAIPclassifyRF`) have also not been updated, and are only available in the v2.1 data repository. The digitization workflow documentation has not been updated since v2.0, and is included in `Docs/`.

## Attribute Fields
Missing numeric values are `-9999`, and missing categorical values are `unknown`. The exceptions in v3.0 are project **name** and **storTech**, which are blank where not reported.

### We provide the following attribute fields in GM-SEUS Projects

* **projectID**: unique numeric ID of each solar project in GM-SEUS, unitless
* **name**: project name from source datasets where available. Else, blank, unitless
* **Source**: boundary source from existing datasets of the array with the most panel-row area in the project, unitless
* **sourceConf**: geometry confidence rating (`high`, `medium`, or `low`) derived from the array **Source** and panel-row presence, of the array with the most panel-row area in the project, unitless
* **nativeID**: numeric ID from the source spatial dataset if an indexing system existed, unitless
* **latitude**: latitude of the project boundary centroid (NAD83), decimal degrees
* **longitude**: longitude of the project boundary centroid (NAD83), decimal degrees
* **numArray**: number of arrays within the project, unitless
* **numInvert**: number of inverters within 40 m of the project, unitless
* **projArea**: total land footprint of the project boundary, m²
* **arrayArea**: sum of **arrayArea** of the arrays within the project, m²
* **totRowArea**: sum of **totRowArea** of the arrays within the project, m²
* **numRow**: number of panel-rows within the project, unitless
* **numMod**: estimated number of modules within the project (sum of arrays), unitless
* **instYr**: installation year of the project, year
* **capMWDC**: installed peak DC capacity from existing sources. If unreported, the sum of **capMWDCest** of the arrays within the project, MWDC or MWth
* **capMWDCest**: sum of estimated installed peak DC capacity of the arrays within the project, MWDC or MWth
* **capMWAC**: installed AC capacity from existing sources. If unreported, the sum of **capMWACest** of the arrays within the project, MWAC
* **capMWACest**: sum of estimated AC capacity of the arrays within the project, MWAC
* **modType**: module technology of the array with the most panel-row area in the project (see arrays), unitless
* **modConfig**: module configuration of the array with the most panel-row area in the project (see arrays), unitless
* **mount**: mount technology of the arrays within the project. If arrays differ, `mixed_` with a lower-case letter denoting the mixed mounts (e.g., `mixed_fs`), unitless
* **effInit**, **GCR2**, **tilt**, **tiltEst**, **avgAzimuth**, **avgLength**, **avgWidth**, **avgSpace**: average of the arrays within the project, weighted by panel-row area (see arrays for definitions and units)
* **GCR1**: 0-1, the ratio of project **totRowArea** to project **arrayArea**, unitless
* **storage**: whether the project is co-located with battery storage (`Yes`, `No`, or `Unknown`), from USPVDB and LBNL USS, unitless
* **storTech**: storage technology type (e.g., lithium-ion), from LBNL USS. Else, blank, unitless
* **storMW**: storage power capacity, from LBNL USS, MW
* **storMWh**: storage energy capacity, from LBNL USS, MWh
* **storInstYr**: storage installation year, from LBNL USS, year
* **grndCvr**: ground cover management classification of the array with the most panel-row area in the project (see arrays), unitless
* **STATEFP**: unique geographic identifier for the U.S. Census Bureau state entity, unitless
* **COUNTYFP**: unique geographic identifier for the U.S. Census Bureau county entity, unitless
* **geometry**: project boundary, created by a buffer-dissolve of the arrays within the project. For projects with array boundaries delineated from panel-rows, a small buffer (3 m below 0.3 MW<sub>DC</sub>, 7 m at or above) is retained to approximate the fenced area, meters
* **version**: GM-SEUS version in which the project geometry and attributes are derived, unitless

### We provide the following attribute fields in GM-SEUS Arrays

* **arrayID**: unique numeric ID of each solar array in GM-SEUS, unitless
* **projectID**: unique numeric ID of the solar project in GM-SEUS that the array is associated with, unitless
* **Source**: array boundary source from existing datasets, unitless
* **sourceConf**: geometry confidence rating (`high`, `medium`, or `low`) derived from the array **Source** and panel-row presence, unitless
* **nativeID**: numeric ID of each solar array from the source spatial dataset if an indexing system existed, unitless
* **latitude**: latitude of the array boundary centroid (NAD83), decimal degrees
* **longitude**: longitude of the array boundary centroid (NAD83), decimal degrees
* **newBound**: binary, whether the array boundary was derived from the existing data sources (0) or from a buffer-dissolve-erode of panel-rows following our definition of an array boundary (1), unitless
* **arrayArea**: total land footprint of panel-rows and the space between them, m² (named **totArea** prior to v3.0)
* **totRowArea**: If **numRow** is greater than 0, sum of `rowArea` within an array. Otherwise, estimated based on **arrayArea** and **GCR1** estimation where no panel-rows were detected, m²
* **numRow**: number of panel-rows within an array, unitless
* **numMod**: estimated number of modules within an array, from array capacity and the typical module wattage for the **modType**, **instYr**, and project size (LBNL Tracking the Sun, and First Solar datasheets for `cdte`), unitless
* **instYr**: installation year from existing sources. Arrays without a reported installation year take the reported year of their project, and otherwise the latest **instYrEst** in the project, year
* **instYrEst**: reverse temporal segmentation-derived installation year independent of any data source other than Landsat spectral trajectory, year
* **capMWDC**: installed peak DC capacity. Reported capacity is for the whole project, so each array is given its share of the reported project capacity by **arrayArea**, with gaps filled in by **capMWDCest**, MWDC or MWth
* **capMWDCest**: estimated installed peak DC capacity derived from capacity-to-panel-row area relationships independent of any data source, MWDC or MWth
* **capMWAC**: installed AC capacity, as an array share of the reported project capacity by **arrayArea**, with gaps filled using **capMWACest**, MWAC
* **capMWACest**: estimated AC capacity derived from DC capacity (reported or estimated) using DC-to-AC conversion assumptions, independent of any external AC data source, MWAC
* **modType**: reported panel-row (module) technology at the array level (`c-si`, `mono-c-si`, `multi-c-si`, `csp`, and `thin-film` separated into `cdte`, `cigs`, `a-si`, and `thin-film-other` using EIA Form 860 data where available). If unreported, assumed to be `c-si`, unitless
* **modConfig**: estimated number of modules deep (in portrait) across the short edge of a panel-row, for fixed- and single-axis arrays with panel-rows: `1P`, `2P`, or `3P+`. Two modules deep in landscape count as one in portrait. Else, `unknown`, unitless
* **effInit**: initial module efficiency estimated from **modType** and **instYr**, taken from the annual LBNL Tracking the Sun report for crystalline silicon and thin-film modules, and from First Solar module datasheets for `cdte`, fraction (0-1)
* **GCR1**: 0-1, the ratio of **totRowArea** to **arrayArea**. This is also called packing factor. If **numRow** is greater than 0, **GCR1** is an actual **GCR1** for the array. Otherwise, **GCR1** is estimated by linear regression of latitude and longitude by mount and module type, unitless
* **GCR2**: 0-1, the ratio of the average width of the panel-row short edge (**avgWidth**) to the horizontal ground distance between identical panel-row points, defined as the sum of **avgWidth** and **avgSpace**. If **avgSpace** is available, **GCR2** is an actual **GCR2** for the array. Otherwise, **GCR2** is estimated by linear regression of latitude and longitude by mount and module type, unitless
* **mount**: mount technology derived from the azimuth and geometry of each panel-row within the array or from existing sources, with preference given to newly derived mount technology. Either `fixed_axis`, `single_axis`, `dual_axis`, `mixed`, or `mixed_` with a lower-case letter denoting the mixed mounts (e.g., `mixed_fs`). Else, `unknown`, unitless
* **tilt**: panel-row tilt for fixed-axis arrays (including arrays with mixed-mounting) from existing sources and filled in by **tiltEst**, degrees from zenith
* **tiltEst**: estimated optimal panel-row tilt for fixed-axis arrays (including arrays with mixed-mounting), degrees above horizontal. In v3.0, this is a temporary estimate from latitude only (-0.0049 × **latitude**² + 1.0888 × **latitude**; Martin-Chivelet, 2016), because PVGIS was offline when this version was made. It does not account for **avgAzimuth** or local weather, and is typically 12 degrees steeper than the tilt reported by USPVDB. It fills **tilt** for 8,137 of the 12,725 arrays with a tilt. The next version will return to estimates from pvlib and PVGIS
* **avgAzimuth**: median estimated azimuth of panel-rows within array bounds or reported azimuth from existing sources, with preference given to newly estimated azimuth. For single-axis tracking arrays, this is the cardinal direction of the long edge. For all other mount types, this is the cardinal direction of the panel-row face, degrees from north
* **avgLength**: median length of the long edge of panel-rows within an array, meters
* **avgWidth**: median length of the short edge of panel-rows within an array, meters
* **avgSpace**: median spacing between the solar array rows, in meters, between edges of the panel-row projected onto the ground, meters. Not available for arrays without panel-rows, or without neighboring panel-rows (e.g., a single panel-row)
* **grndCvr**: ground cover management classification derived from external datasets, with agrivoltaic arrays labeled as `vegetation` (from NLR InSPIRE) and parking-lot arrays labeled as `impervious` (from California Energy Commission). Else, `unknown`, unitless
* **STATEFP**: unique geographic identifier for the U.S. Census Bureau state entity, unitless
* **COUNTYFP**: unique geographic identifier for the U.S. Census Bureau county entity, unitless
* **geometry**: best new or available geometry matching the array definition which contains panel-rows and the space between them, derived from existing sources (**newBound = 0**) or from a buffer-dissolve-erode of newly delineated panel-rows (**newBound = 1**), meters
* **version**: GM-SEUS version in which the array geometry and attributes are derived. Each subsequent version will re-derive new geometries and the best delineation from each version will be selected, unitless

Project **name** and storage attributes (**storage**, **storTech**, **storMW**, **storMWh**, **storInstYr**) are reported for projects, and are provided in GM-SEUS Projects only.

### We provide the following attribute fields in GM-SEUS Panel-Rows

* **panelID**: unique numeric ID of the panel-row in GM-SEUS, unitless
* **arrayID**: unique numeric ID of each solar array in GM-SEUS that the panel-row is associated with, unitless
* **Source**: panel-row boundary source from existing panel-row datasets, newly digitized panel-rows, or GM-SEUS (NAIP), unitless. The source of the array a panel-row belongs to is on the array (linked by **arrayID**)
* **rowArea**: top-down or apparent panel-row area directly from the output of image classification, m²
* **rowWidth**: length of the short edge of the panel-row, meters
* **rowLength**: length of the long edge of the panel-row, meters
* **rowAzimuth**: azimuth of the panel-row, with 0 at North, degrees
* **rowMount**: mount technology (fixed-axis, single-axis, or dual-axis) of the panel-row, unitless
* **rowSpace**: the inter-row spacing between the panel-row and the nearest panel-row in the azimuthal direction (fixed- and single-axis) or any direction (dual-axis), meters
* **geometry**: top-down or perceived geometry, meters
* **version**: GM-SEUS version in which the panel-row geometry and attributes are derived. Each subsequent version will re-derive new geometries and the best delineation from each version will be selected, unitless

### We provide the following attribute fields in GM-SEUS Inverters

* **inverterID**: unique numeric ID of the inverter in GM-SEUS, unitless
* **projectID**: unique numeric ID of the solar project in GM-SEUS that the inverter is associated with (the nearest project within 40 m), unitless
* **Source**: inverter location source from OSM, PanelSeg, or newly digitized GM-SEUS inverters, unitless
* **invType**: inverter type where reported by the source. Else, `unknown`, unitless
* **geometry**: inverter centroid, meters
* **version**: GM-SEUS version in which the inverter geometry and attributes are derived, unitless

### We provide the following attribute fields in GM-SEUS NAIP Arrays (Supplemental)

* **tmpArrID**: temporary numeric ID of the array the panel-rows were extracted from. Links NAIP Arrays to NAIP Panel-Rows only, and does not match **arrayID** in the core datasets, unitless
* **numPanels**: number of NAIP panel-rows within the array, unitless
* **pnlArea**: sum of the area of NAIP panel-rows within the array, m²
* **arrayArea**: total land footprint of the array boundary, m²
* **PmArRatio**: ratio of the array boundary perimeter to its area, m<sup>-1</sup>
* **Source**: always `GMSEUS_NAIP_v3_0`, unitless
* **geometry**: array boundary from a buffer-dissolve-erode of NAIP panel-rows, meters
* **version**: GM-SEUS version in which the array geometry and attributes are derived, unitless

### We provide the following attribute fields in GM-SEUS NAIP Panel-Rows (Supplemental)

* **tmpArrID**: temporary numeric ID of the array the panel-row was extracted from (see NAIP Arrays), unitless
* **nativeID**: ID of that array from the source spatial dataset, if an indexing system existed, unitless
* **Source**: always `GMSEUS_NAIP_v3_0`, unitless
* **pnlNum**: number of panel-rows first extracted from the array, before quality control, unitless
* **naipDate**: acquisition date of the NAIP imagery the panel-row was extracted from, date
* **area**: top-down or apparent panel-row area directly from the output of image classification, m²
* **mount**: mount technology (`fixed_axis`, `single_axis`, or `dual_axis`) of the panel-row from its azimuth and **lengthRatio**, unitless
* **azimuth**: azimuth of the panel-row, with 0 at North, degrees
* **shortEdge**, **longEdge**: length of the short and long edges of the minimum rotated rectangle around the panel-row, meters
* **lengthRatio**: ratio of **longEdge** to **shortEdge**, unitless
* **perimeter**: perimeter of the panel-row, meters
* **PmArRatio**: ratio of **perimeter** to **area**, m<sup>-1</sup>
* **compactness**: 0-1, Polsby-Popper compactness (4π × **area** / **perimeter**²), where 1 is a circle, unitless
* **areaRatio**: 0-1, ratio of **area** to the area of the north-south aligned bounding box around the panel-row, unitless
* **QAQC**: number of quality control checks the panel-row failed (0 or 1; panel-rows that failed more were removed). The checks compare its mount, **PmArRatio**, **lengthRatio**, **areaRatio**, and **compactness** to the other panel-rows in the array, unitless
* **panelID**: unique numeric ID of the panel-row within this file. Does not match **panelID** in the core datasets, unitless
* **geometry**: top-down or perceived geometry, meters
* **version**: GM-SEUS version in which the panel-row geometry and attributes are derived, unitless

### We provide the following attribute fields in GM-SEUS Rooftop Arrays and Commission Error Arrays (Exclusions)

* **Source**: source dataset of the array boundary, unitless
* **geometry**: array boundary from the source dataset, meters
* **version**: GM-SEUS version in which the exclusion dataset was released, unitless

## Downloaded Data Files -- Used in Creation of GM-SEUS (not included in this repository)
Input data files downloaded from various sources are not included in this data release. Data used included numerous **Solar Databases** (array-polygon and array-point), the LBNL Tracking the Sun Report, First Solar module datasheets, EIA Form 860, and TIGER Counties. TIGER Counties data are widely available so we do not describe them here.

### GM-SEUS Prior Version and Manual Updates: Polygon-Level Data

* **Ground-Mounted Solar Energy in the US (GMSEUS) Arrays and Panels**: Arrays downloaded from [GMSEUS Portal](https://doi.org/10.5281/zenodo.14827818), Last Download: 11-16-2026 (Up-to-date as of 11-16-2026), Version 2.1
  * Includes 142 manually digitized and metadata georeferenced arrays from the version 2.1 update, denoted by unique **Source** types (see version 2.1 release for more details): `digMeta_v2_1`, `TZSAM_digMetaGeoref_v2_1`, `OSM_digMetaGeoref_v2_1`, `TZSAM_metaGeoref_v2_1`, `CWSD_metaGeoref_v2_1`, `CCVPV_metaGeoref_v2_1`

* **GM-SEUS Newly Digitized Panel-Rows**: Panel-rows downloaded from [Zenodo](https://doi.org/10.5281/zenodo.17042798), and digitized as part of the GM-SEUS project, Last Download: 11-16-2026 (Up-to-date as of 11-16-2026), Version 3.0

* **GM-SEUS Newly Digitized Inverters**: Inverter centroids digitized as part of the GM-SEUS project, released as part of GM-SEUS 3.0

### Solar Database: Array Polygon-Level Data

* **United States Solar Photovoltaic Database (USPVDB)**: Downloaded from [USPVDB Portal](https://eerscmap.usgs.gov/uspvdb/data/), Last Download: 07-13-2026 (Up-to-date as of 11-16-2026), Version 4.0

* **California Energy Commission (CEC) Solar Footprints in California (SFC)**: Downloaded from [CEC Portal](https://cecgis-caenergy.opendata.arcgis.com/datasets/CAEnergy::solar-footprints-in-california/explore), more information at [CA Open Data Portal](https://lab.data.ca.gov/dataset/solar-footprints-in-california), Last Download: 11-16-2026 (Up-to-date as of 11-16-2026), Version 2.0

* **National Lab of the Rockies (NLR) Panel-Segmentation Project in Texas (PanelSeg) Panels, Inverters, and Batteries**: Downloaded from [Duramat Datahub](https://doi.org/10.21948/3022271), Last Download: 07-13-2026 (Up-to-date as of 11-16-2026), Version 1.0
  * 92 arrays with associated panel-rows, inverters, substations, and batteries, processed as part of a [pilot project](https://www.osti.gov/biblio/3022271) implementing the [panel-segmentation](https://panel-segmentation.readthedocs.io/en/latest/) package in Texas, related article in [Progress in Photovoltaics](https://doi.org/10.1002/pip.70001)

* **Solar PV Boundary Delineation Project within the Western Interconnection in the United States (WestUS) Panels and Arrays**: Projects and arrays downloaded from [Zenodo Portal](https://zenodo.org/records/17058756), related article in [Communications Earth and Environment](https://doi.org/10.1038/s43247-025-02862-5), Last Download: 07-12-2024 (Up-to-date as of 11-16-2026), Version 1.0

* **California's Central Valley Photovoltaic Dataset (CCVPV) Arrays and Panels**: Downloaded from [figshare](https://doi.org/10.6084/m9.figshare.23629326.v1), related article in [Science of the Total Environment](https://doi.org/10.1016/j.scitotenv.2022.155240), Last Download: 07-18-2024 (Up-to-date as of 11-16-2026), Version 1.0

* **OpenStreetMap Solar Panels, Arrays, and Inverters (OSM)**: Array, panel-row, and inverter objects were downloaded from [Geofabrik](https://download.geofabrik.de/) in `script1_getOSMdata.ipynb`, Last OSM scrape: 11-19-2026

* **TransitionZero Global Solar Asset Mapper (TZSAM)**: Downloaded from [TZ-SAM Portal](https://www.transitionzero.org/products/solar-asset-mapper/download), Last Download: 11-16-2026 (Up-to-date as of 11-16-2026), Other information: [Website](https://solar.transitionzero.org/), [Viewer](https://solar-map.transitionzero.org/), [SciData Preprint](https://zenodo.org/records/11368204/files/tz-sam_scientific_data.pdf?download=1), Version Q3-2026
  * Follow-on project containing all information from [Kruitwagen et al., 2021](https://zenodo.org/records/5005868).

* **Chesapeake Watershed Solar Data (CWSD) Arrays**: Downloaded from [OSFHOME](https://osf.io/vq7mt/), Last Download: 12-01-2024 (Up-to-date as of 11-16-2026), We downloaded derived polygons as well as manually annotated training polygons and preferenced training polygons over derived for their completeness and quality, No version details

* **Satlas (SATLAS) Solar Farm Data from the Allen Institute for AI**: Downloaded from [GitHub](https://github.com/allenai/satlas/blob/main/GeospatialDataProducts.md), Last Download: 07-13-2026 (Up-to-date as of 11-16-2026), Other information: [Atlas](https://satlas.allen.ai/), [Preprint](https://arxiv.org/pdf/2211.15660), No version details

* **The Nature Conservancy, Microsoft, and Planet Labs Global Renewables Watch (GRW)**: Downloaded from [GitHub](https://github.com/microsoft/global-renewables-watch/releases/tag/v1.0), Last Download: 10-30-2025 (Up-to-date as of 11-16-2026), Other information: [Atlas](https://www.globalrenewableswatch.org/atlas), [Preprint](https://arxiv.org/pdf/2503.14860v1), Version 1

### Solar Database: Array Point-Level Data

* **National Lab of the Rockies (NLR) Innovative Solar Practices Integrated with Rural Economies and Ecosystems (InSPIRE) Database**: Downloaded from [InSPIRE Portal](https://openei.org/wiki/InSPIRE/Agrivoltaics_Map), Last Download: 11-16-2026 (Up-to-date as of 11-16-2026)

* **LBNL Utility-Scale Solar (USS), 2026 Edition**: Downloaded from [LBNL Utility-Scale Solar Portal](https://emp.lbl.gov/utility-scale-solar/), Last Download: 11-16-2026 (Up-to-date as of 11-16-2026), Version 2026

* **National Lab of the Rockies (NLR) PV Data Acquisition (PV-DAQ) Database**: Downloaded from [PV-DAQ Portal - Available Systems Information](https://data.openei.org/submissions/4568), and [PVDAQ Data Map](https://openei.org/wiki/PVDAQ/PVData_Map), Last Download: 10-30-2025 (Up-to-date as of 11-16-2026)

* **International Energy Agency (IEA) & National Lab of the Rockies (NLR) Solar Power and Chemical Energy System (SolarPACES) Database**: Downloaded from [CSP.guru](https://csp.guru/), Last Download: 07-29-2024 (Up-to-date as of 11-16-2026), More information at [US CSP Project Pages](https://solarpaces.nlr.gov/by-country/US) and [Project Page](https://solarpaces.nlr.gov/)
  * While SolarPACES is the overarching project (and how we refer to the dataset here), the product and data are CSP.guru.

* **Global Solar Power Tracker (GSPT) from Global Energy Monitor (GEM) and TransitionZero**: Downloaded from [GEM Portal](https://globalenergymonitor.org/download-data-success/), Last Download: 07-17-2026 (Up-to-date as of 11-16-2026), Version Feb 2026 release
  * Access request required.

* **World Resource Institute (WRI) Global Power Plant Database (GPPDB)**: Downloaded from [WRI Portal](https://datasets.wri.org/dataset/globalpowerplantdatabase), Last Download: 10-30-2025 (Up-to-date as of 11-16-2026), Version 1.3.0

### Additional Data

* **LBNL Tracking the Sun (TTS) Public Data File**: Used to acquire annual module efficiency and module wattage for crystalline silicon and thin-film photovoltaic modules through time. Downloaded from [Berkeley Lab Portal](https://emp.lbl.gov/tracking-the-sun/), Version 2025 Edition (public data file dated 09-29-2025), Last Download: 10-30-2025

* **First Solar Module Datasheets**: Used to acquire CdTe module wattage, dimensions, and efficiency by installation year. Series 2 (PD-5-401-02), Series 3 (PD-5-401-03), Series 4 (PD-5-401-04), Series 6 (PD-5-401-06), and Series 7 (MPD-00903-07)

* **U.S. Energy Information Administration (EIA) Form 860 Data**: Used to separate thin-film module technologies. Downloaded from [EIA Portal](https://www.eia.gov/electricity/data/eia860/), Last Download: 11-16-2026 (Up-to-date as of 11-16-2026), Version 2025

* **U.S. Energy Information Administration (EIA) Form 923 Data (validation only)**: Downloaded from [EIA Portal](https://www.eia.gov/electricity/data/eia923/), Last Download: 12-07-2026 (Up-to-date as of 12-07-2026), Version 2026

* **Rooftop Dataset (prior GM-SEUS version)**: Part of the main GM-SEUS repository, downloaded from [GMSEUS Portal](https://doi.org/10.5281/zenodo.14827818), Last Download: 11-16-2026 (Up-to-date as of 11-16-2026), Version 2.1

* **Commission Dataset (several sources)**: New this version. Compiled from independent Michigan and general manual verification, and from arrays removed during manual installation year validation. Published with this version and updated in subsequent versions.
