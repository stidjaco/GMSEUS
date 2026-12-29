<p align="center">
    <img alt="GM-SEUS 2026: Ground-Mounted Solar Energy in the United States" width="1008" src = "images/GMSEUS_logo_v3_0.png">
 </p>

# A harmonized dataset of ground-mounted solar energy in the US with enhanced metadata
Code repository for creating and maintaining the Ground-Mounted Solar Energy in the United States (GM-SEUS) spatiotemporal dataset of solar projects, arrays, panel-rows, and inverters using existing datasets, machine learning, and object-based image analysis to enhance existing sources. A [peer-reviewed article](http://doi.org/10.1038/s41597-025-05862-4) describing the purpose and methods behind GM-SEUS was published in Scientific Data on September 29, 2025.

## Current Version Notes
This is the 2026 release of GM-SEUS (version 3.0). All input datasets are up-to-date through November 16th, 2026. The Zenodo repository for the dataset, version notes, and documentation can be found [here](https://doi.org/10.5281/zenodo.14827818), and for the current code version can be found [here](https://doi.org/10.5281/zenodo.14829529).

This README describes the code. The dataset itself (files, attributes, and source datasets) is described in [`DATA_README.md`](./DATA_README.md), which is also distributed with the data. All technical updates are documented in the [`CHANGELOG.md`](./CHANGELOG.md). Methods that were tested, kept, or dropped, known limitations, and planned fixes are documented in the [`DECISION_LOG.md`](./src/DECISION_LOG.md). Notable changes:
* projects and arrays are now separate datasets linked by a project ID, motivated in part by [Hu et al. (2025)](https://doi.org/10.1038/s43247-025-02862-5)
* 11,223 inverter locations added and linked to projects
* new source datasets added: PanelSeg, WestUS, and SATLAS, and new manually digitized panel-rows and array boundaries
* estimated module count and module configuration added
* improved installation year detection, and one installation year per project
* new NAIP panel-row extraction from the most recent imagery (through November 2025)
* the main pipeline is now entirely Python, with panel-row delineation and installation year estimation run locally

# Product Description

## Overview

Solar energy generating systems are critical components of our expanding energy infrastructure, yet available datasets remain incomplete or not publicly available–particularly at the sub-array level. Combining the best open-access datasets in the US with image analysis on freely available remotely-sensed imagery, we present the Ground-Mounted Solar Energy in the United States (GM-SEUS) dataset, a harmonized, open access geospatial and temporal repository of solar energy arrays and panel-rows.

Current counts, installed capacity, and area of GM-SEUS projects, arrays, panel-rows, and inverters are reported in [`DATA_README.md`](./DATA_README.md).

We use these newly compiled and delineated solar arrays and panel-rows to harmonize and independently estimate value-added attributes to existing datasets including installation year, azimuth, mount technology, panel-row area and dimensions, inter-row spacing, ground cover ratio, tilt, and installed capacity. By estimating and harmonizing these attributes of the distributed US solar energy landscape, GM-SEUS supports diverse applications in renewable energy modeling, ecosystem service assessment, and infrastructure planning. 

![Map of the contiguous US with each state filled with aerial imagery of a solar project in that state, with GM-SEUS v3.0 totals](images/GMSEUS_StateImageMap_v3_0.png "Ground-mounted solar energy in the United States, GM-SEUS v3.0. Each state shows NAIP imagery of a solar project in that state.")

## Approach & Definitions

GM-SEUS is both a harmonization of existing solar energy array data in the US and a new product of solar panel-row spatiotemporal information, providing new insights on previously under-reported metadata attributes. We used a combination of machine learning and geographic object-based image analysis, often referred to as GEOBIA or OBIA. Importantly, this new dataset is publicly available, with code available here and the associated Zenodo Repository containing all final products of GM-SEUS v3.0 and locations for source datasets.

This dataset reports the geospatial and temporal characteristics of solar energy projects (functional unit), arrays, panel-rows, modules, and now includes information on inverters and storage at solar PV facilities. We defined solar **project** spatial footprint as: _the full development area under a single installation, comprising one or more arrays together with fencing, setback, and supporting electrical infrastructure_. We approximate a project boundary by a buffer-dissolve of its arrays, leaving a small buffer (3 m below 0.3 MW, 7 m at or above) to encompass the fenced area. Panel-rows are defined by: _spatially-unique collection of one or more panel-assemblies connected by proximity and often sharing one mount, but not necessarily electrically connected_. We define a solar **array** as: _adjacent, existing, and connected rows of solar panel-rows (PV or CSP) of the same installation year, mount technology, and the row-spacing between them_. Arrays are composed of **panel-rows**, defined as _a spatially unique collection of one or more panel-assemblies connected by proximity and often sharing one mount, but not necessarily electrically connected_. We do not assess **panel-assemblies**, but define them as _a set of panels fixed to a shared supporting structure and moving as a single unit_. Finally, a **module** is _the smallest independently mountable generating unit, composed of electrically connected cells (both c-Si and thin-film) within a single frame_. We estimate module count by observed and estimated panel-row area and configuration. We also now collect information on solar PV **inverters** and **storage**. See the conceptual system boundary ontology below, where green boundaries indicate the conceptual boundary for each term.

![alt text](images/ConceptualSystemBoundaries.png "A conceptual ontology and hierarchy for spatial system boundaries when considering solar infrastructure and metadata logic")

Datasets with existing solar array boundaries in the United States are GM-SEUS (prior version and new digitization efforts), United States Solar Photovoltaic Database (USPVDB), OpenStreetMap (OSM), TransitionZero Global Solar Asset Mapper (TZSAM), The Nature Conservancy, Microsoft, and Planet Labs Global Renewables Watch (GRW), Satlas (SATLAS) Solar Farm Data from the Allen Institute for AI, with regional datasets from California Energy Commission Solar Footprints in California (CECSFC), California's Central Valley Photovoltaic Dataset (CCVPV), Chesapeake Watershed Solar Data (CWSD), Solar PV Boundary Delineation Project within the Western Interconnection in the United Stated (WestUS), and National Laboratory of the Rockies Panel-Segmentatoin Project in Texas (PanelSeg). Datasets containing value-added attributes and point-locations included the NREL Agrivoltaic Map from the InSPIRE initiative, the LBNL Utility-Scale Solar 2024 Edition Report, IEA and NREL SolarPACES initiative, Global Energy Monitor’s Global Solar Power Tracker, and The World Resources Institute's Global Power Plant Database. 

We removed repeat geometries in order of spatial quality in relation to our definition of an array, and georectified existing point-location sources within 190 m of existing array shapes. For points without a georectified array boundary, we manually annotated new array boundaries or rectify existing boundaries outside 190 m. Finally, rooftop solar arrays were removed by intersection with OpenBuildingMap from Oostwegel et al. ([2025](https://doi.org/10.1038/s41597-025-06132-z)). 

The logic behind panel-row configuration and mount classification are shown below. The ratio of the long-edge to the short-edge is the L/W ratio. Azimuth is initially defined as the primary cardinal direction of the short-edge vector (face of the panel-row) in the minimum bounding rectangle in south facing angles given that all solar arrays were in the northern hemisphere.

![alt text](images/MountClassificationLogic.png "Conceptual hierarchical system boundaries when considering solar infrastructure and solar panel-row metadata logic")

Existing solar panel-rows datasets were compiled from GM-SEUS (prior version and new digitization efforts), OpenStreetMap, PanelSeg, and an updated digitized panel-row [dataset](https://doi.org/10.5281/zenodo.17042798). To acquire panel-rows within solar array boundaries without existing panel-row information we used National Agriculture Imagery Program (NAIP) imagery and applied unsupervised object-based image segmentation and supervised machine learning approaches. We classified NAIP imagery using a Random Forest model and five spectral indices with displayed utility in classify solar energy: normalized difference photovoltaic index (NDPVI), normalized blue deviation (NBD), brightness (Br), normalized difference vegetation index (NDVI), normalized difference water index (NDWI). We trained the model using 2,000 panel-row samples from Stid et al. (2022), and 10,000 landcover validation points from Pengra et al. (2020). NAIP imagery dates used in the development of GM-SEUS v2.0 are shown below.

![alt text](images/naipMostRecentGEE_ColorMap_v2_0.png "The most recently available NAIP imagery dates as of November 7th, 2025. ")

Spatial context was incorporated using the texture of each spectral index, calculated as the average of the surrounding 3 x 3 pixels. We then grouped the pixels of each array into four clusters from their spectral indices and textures using k-means clustering, and classified a cluster as solar if the Random Forest model classified more than half of its pixels as solar. In v2.0 and earlier, this step used simple non-iterative clustering (SNIC) superpixels and X-means clustering in Google Earth Engine. We also removed low-quality panel-rows using several object-based metrics of geometrical similarity including minimum (15 m<sup>2</sup>) and maximum (2,750 m<sup>2</sup>) panel-row area, perimeter-area-ratio, area-bounding-box, long-edge to short-edge ratios, and compactness, all relative to metric values form existing solar panel-row. The logic behind panel-row and new array boundary delineation is shown below. 

![alt text](images/panelRowDelineationLogic.png "Example panel-row delineation and array boundary logic for each mount technology")

Existing solar PV inverter datasets were compiled from a GM-SEUS derived effort in Michigan, PanelSeg, and OpenStreetMap. 

### Installation Year

We estimate the installation year of each array from Landsat imagery, since many source datasets do not report one. For each array, we:
1. Compute the median reflectance in each season from 2000 to the present, and 14 spectral indices from it
2. Fit flat segments to each index, where each break between segments is a lasting change on the land
3. Walk back from the present to the first large change toward solar. Earlier changes, like clearing a forest, are not reached
4. Take a weighted average of the year from each index, where the indices that best match the years reported in USPVDB count more

If a project has a reported installation year, we use it instead. The figure below shows each step for one array in North Carolina that was a forest, then a field, and then solar in 2017.

![alt text](images/installationYearMethod.png "Example of installation year estimation for one array: NAIP imagery, seasonal near-infrared reflectance from Landsat, and the year from each spectral index")

The above image shows (**a**) NAIP imagery before and after installation, (**b**) near-infrared reflectance in each season (points), the fitted segments (bars), and the change that was accepted (red), and (**c**) the year from each spectral index. Error is the mean absolute error of each index compared to USPVDB. Open circles are indices that are only used if no other index has a year. The figure is made in `script9`.

## Source Datasets

All source datasets used to create GM-SEUS (array polygon-level data, array point-level data, and additional data), with download links, dates, and versions, are listed in [`DATA_README.md`](./DATA_README.md) under **Downloaded Data Files**, and at the top of `script2`.

## Codebase Description:

All code used in the acquisition and development of this dataset is available in this [Github repository](https://github.com/stidjaco/GMSEUS). The main pipeline in `src/` is entirely Python notebooks (ipynb); the scripts that use Google Earth Engine (GEE) or NAIP imagery call them from Python, so nothing in `src/` has to be run in a browser. A few supplementary files in `modules/` are JavaScript (js) files intended to be run in the [GEE code editor](https://code.earthengine.google.com/). Files are named in order of operation (e.g., `script1` < `script2`).

### Setup

The utility modules (`gmseusUtils.py`, `osmUtils.py`) are distributed as a local editable package so that any notebook — regardless of where it lives in the folder tree — can `import gmseusUtils as gu` with no `sys.path` manipulation. This is declared by [`pyproject.toml`](./pyproject.toml) at the repository root.

**One-time install, per environment:**

```bash
# Create the environment from its yml file (first time only)
mamba env create -f envFiles/BigPanel.yml

# Activate and install the local package in editable mode
mamba activate BigPanel
pip install -e .
```

Repeat the `mamba activate <envName> && pip install -e .` step for each of the other environments you use (`BigPanelGEE`, `BigPanelOSM`).

**Why `-e` (editable)?** The install creates a pointer to the source files rather than copying them. Any edit you later make to `gmseusUtils.py` or `osmUtils.py` is picked up automatically on the next import — no reinstall required. You only need to re-run `pip install -e .` if `pyproject.toml` itself changes (e.g., a new top-level module is added), or when setting up a brand-new environment.

**Verification.** After installing in any environment:

```bash
python -c "import gmseusUtils as gu; print(gu.__file__)"
```

The printed path should point to your local `gmseusUtils.py` in this repository — not to a copy inside `site-packages/`. That confirms the editable link is active.

**Configuration.** All processing constants live in [`config.py`](./config.py). Load them from any script with `config = gu.load_config()` (no arguments); the function resolves the config file relative to the installed `gmseusUtils` location, so it works the same whether you run a notebook from `src/`, `modules/active/`, or any other folder.

### Repository Layout

```
Code/
├── src/                         # Main pipeline (script1 → script9), and DECISION_LOG.md
├── modules/
│   ├── active/
│   │   ├── srcSupp/             # Supplementary/auxiliary scripts
│   │   ├── createLabeledImages/ # Deep-learning image/mask generation
│   │   └── digitizeGeoref/      # Manual georeferenced digitization workflow
│   └── dev/                     # Work in progress, not part of the main pipeline
├── envFiles/                    # Conda/mamba environment specs (*.yml / *.yaml)
├── utils/                       # Utility modules (gmseusUtils.py, osmUtils.py, geeUtils.js)
├── images/                      # Figures/graphics used by the README
├── config.py                    # Processing constants (project root)
├── README.md                    # Code README (this file)
├── DATA_README.md               # Data README (files, attributes, and source datasets; distributed with the data)
├── CHANGELOG.md                 # Technical updates by version
└── pyproject.toml               # Editable-install declaration
```

### The GM-SEUS open code repository contains the following files

Environment Files — `envFiles/`:
* `envFiles/BigPanel.yml`: General python environment for most ipynb files (`script2`, `script4`, `script7`, `script8`, `script9`). Includes _pvlib_ for the optimal tilt estimation in `script7`.
* `envFiles/BigPanelGEE.yml`: Python environment for `script3`, `script5`, and `script6` that requires GEE access and cloud repository.
* `envFiles/BigPanelOSM.yml`: OpenStreetMap environment for `script1` (Overpass API and bulk PBF methods).

Package & Configuration (repository root):
* `pyproject.toml`: Declares the local utility modules as an editable Python package. See **Setup** above.
* `config.py`: Config file containing variable constants used throughout processing. Loaded via `gu.load_config()` (no arguments — the file is colocated with `gmseusUtils.py`, so it resolves automatically from any working directory). Supports any Python literal type (strings, numbers, lists, dicts) and comments.

Utility Files — `utils/`:
* `utils/gmseusUtils.py`: General helper functions for all GM-SEUS processing. Exposed as a top-level Python module via `pyproject.toml` (so notebooks do `import gmseusUtils as gu` with no folder prefix).
* `utils/osmUtils.py`: Helper functions for OpenStreetMap related processing. Exposed the same way: `import osmUtils`.
* `utils/geeUtils.js`: Helper functions for Google Earth Engine related processing. Pasted/referenced in the GEE editor scripts in `modules/` — not part of the Python package.

Main Pipeline — `src/` — all files require the completion of all prior files for inputs:
* `src/script1_getOSMdata.ipynb`: Python file for pulling and processing OSM data for each state. No required inputs.
* `src/script2_prepareExistingSolarDB.ipynb`: Python file for compiling and harmonizing existing solar databases.
* `src/script3_getSolarPanelsLocal.ipynb`: Python file for reading the most recent NAIP imagery within array bounds from the Microsoft Planetary Computer and extracting panel-row boundaries locally (random forest and clustering) if they exist in available imagery.
* `src/script4_processSolarPanels.ipynb`: Python file for compiling and quality control of solar panel-row objects. File also creates new array boundaries.
* `src/script5_getGroundMountedLocal.ipynb`: Python file for removing rooftop mounted solar arrays and panel-rows, using building footprints in GEE.
* `src/script6_getInstallationYearLocal.ipynb`: Python file for extracting seasonal Landsat time series within array boundaries from GEE, applying local temporal segmentation and weighted index voting to estimate installation year, and manually validating arrays without a detected year.
* `src/script7_getCoreAttributes.ipynb`: Python file for preparing and harmonizing all final GM-SEUS attributes, including using _pvlib_ to estimate the optimum tilt angle of fixed-axis (and mixed-axis) arrays (in v3.0, tilt was temporarily estimated from latitude, because PVGIS was offline).
* `src/script8_prepRepository.ipynb`: Python file for preparing the final checks and exports for upload to the Zenodo Repository.
* `src/script9_technicalValidation.ipynb`: Python file for processing technical validation of GM-SEUS.
* `src/DECISION_LOG.md`: Record of methods that were tested, kept, or dropped, temporary fixes, known limitations, and planned fixes for the next version.

Supplementary Modules — `modules/active/srcSupp/` — auxiliary/optional scripts used alongside the main pipeline:
* `scriptTrainRF.js`: GEE file for compiling and assessing the new landcover training dataset to classify solar panel-rows in NAIP imagery.
* `scriptPlot_maps.ipynb`: Python file for printing and export relevant result maps.

Labeled Imagery for Deep Learning — `modules/active/createLabeledImages/`:
* `script_getLabeledImages.js`: GEE file for preparing and exporting 4-band NAIP and a GM-SEUS panel-row burned in imagery (as a 5th band) over an array to generate labeled imagery.
* `script_createLabeledImages.ipynb`: Python file for taking in whole labeled images from `script_getLabeledImages.js` and splitting into 256 × 256 pixel tiled images and masks.

Manual Digitization Workflow — `modules/active/digitizeGeoref/` — scripts used to manually georeference and digitize arrays and panel-rows for database points that lack boundary geometry (GM-SEUS v1.1 digitization effort):
* `script_digitizeGeorefArrays.js`: GEE file for manually georeferencing and digitizing array bounds around existing point-only database entries.
* `script_digitizeGeorefArraysInSPIRE.js`: Variant of the digitization script for the SPIRE context, reusing existing array shapes when available.
* `script_compileDigitizeGeorefArrays.js`: GEE file for compiling the digitized array outputs from the sessions above.
* `script_digitizePanelRows.js`: GEE file for manually digitizing panel-row bounds within GM-SEUS arrays that lack panel-row geometry.
* `script_prepareNewDigPanels.ipynb`: Python file for preparing the newly digitized panel-rows (and corresponding arrays) for Zenodo and OpenStreetMap upload.

Development — `modules/dev/` — work in progress that is not part of the main pipeline or the current release, and may change or be incomplete. Most of this folder is not published to the repo (see `.gitignore`).
  
## Dataset Description

All data products are available in the Zenodo Repository, and are described in [`DATA_README.md`](./DATA_README.md), including the full list of files and the attribute fields of each dataset. All intermediate products are available upon request, and are automatically generated in the processing of the code repo. The final repository is created by `script8` with the following structure:

```
GMSEUS/
├── Spatial/
│   ├── Core/            # Projects, Arrays, PanelRows, and Inverters (geopackage)
│   ├── Supplemental/    # NAIP-delineated arrays and panel-rows (geopackage)
│   └── Exclusions/      # Rooftop arrays and commission error arrays (geopackage)
├── Attributes/
│   └── Core/            # Attributes of the core datasets (csv)
└── Docs/                # Data README, changelog, digitization documentation, and source data licenses
```

## Labeled Images for Deep Learning & Pattern Recognition
**The labeled images are not included in v3.0.** They are only available in the [v2.1 data repository](https://doi.org/10.5281/zenodo.21445384), and will be shared again once they are updated. The description below is for the v2.1 images.

To add value to the dataset, we generate ~17,500 labeled images intended for deep learning and pattern recognition applications. We generated labeled imagery for arrays within GM-SEUS that contained NAIP generated panel-rows (CCVPV or gmseus Source) and with at least 10 identified panel-rows. We also only allowed imagery within the array where panels were present, to reduce panel-row omission error inclusion into the image dataset. Images and masks are provided at 256x256 pixel dimensions. We allowed arrays to contain random point centered image windows equal to 50% of the panel-row containing array area divided by tiled area (e.g., 377,500 m² / 23,593 m² * 0.5 = ~8 tiles). This resulted in ~17,500 images and masks over 4,605 arrays.

![alt text](images/image_mask_pairs.png "Deep learning and pattern recognition use case image product examples")

Three columns of six examples containing inputs or images (left) and targets or masks (right) for fixed-, single-, and dual-axis mounted arrays contained within GM-SEUS. Note, this data was not used to create GM-SEUS, but is provided as a value added product within the data repository.
