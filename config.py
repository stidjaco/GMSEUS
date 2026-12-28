"""GMSEUS configuration. Loaded via gmseusUtils.load_config()."""

# Computer settings: set these to the computer running the code
RAMgb = 32 # memory (GB) of the computer
nThreads = 8 # arrays processed at the same time (script3 NAIP extraction, and createArrayFromPanels when grouping by an array ID). 1 = one at a time.
geeWorkers = 40 # parallel Google Earth Engine requests (script5 and script6). These wait on GEE, not this computer, so can exceed nThreads. The high-volume endpoint allows 40.
geeWorkersRestricted = 3 # parallel requests when the GEE project is in Restricted Mode (monthly quota used up, resets on the 1st). Detected by gu.getGeeWorkers. GEE ran 3 at once in testing (2026-12-21).

# General configuration parameters
currentVersion = 'v3_0'
mostRecentInstallYear = 2026
minPanelRowArea = 15
maxPanelRowArea = 2750
minNumPanelRows = 2
minPmArRatio = 0.18
panelArrayBuff = 10
arrayArrayBuff = 20
lengthRatioThresh = 2.5
areaRatioThresh = 0.15
acre_to_m2 = 4046.86
gee_crs = 4326
to_crs = 6350
overlapDist = 190
build_threshold = 50

# Source confidence levels for boundary definitions and replacing boundaries with GMSEUS panel-row derived boundaries
highConfSourceString = ['USPVDB', 'CECSFC', 'RISESC', 'PanelSeg', 'WestUS', 'CCVPV', 'GMSEUSdigArraysPanels_v3_0', 'digMeta_v2_1', 'OSM_metaGeoref_v2_1', 'OSM_digMetaGeoref_v2_1', 'TZSAM_digMetaGeoref_v2_1', 'TZSAM_metaGeoref_v2_1', 'CWSD_metaGeoref_v2_1', 'CCVPV_metaGeoref_v2_1'] # Sources with high confidence boundaries (derived from manual digitization, and have been shown to have consistent boundary definitions and comissions)
medConfSourceString = ['OSM'] # Sources with medium confidence boundaries (OSM is user-generated, and has been shown to at times have different boundary definitions and comissions)
lowConfSourceString = ['CWSD', 'GRW', 'TZSAM', 'SATLAS'] # Sources with low confidence boundaries (derived from automated satellite imagery analysis, and have been shown to at times have different boundary definitions, incompleteness, and comissions)
projectBoundariesSources = ['USPVDB', 'WestUS'] # Sources with project-level information attached to array boundaries
arrayBoundariesSources = ['USPVDB', 'RISESC', 'WestUS', 'PanelSeg', 'CCVPV', 'GMSEUSdigArraysPanels_v3_0', 'digMeta_v2_1', 'OSM_digMetaGeoref_v2_1', 'TZSAM_digMetaGeoref_v2_1', 'CCVPV_metaGeoref_v2_1'] # Sources with boundary definitions based on panels and space between them
panelSourcesComplete = ['OSM', 'PanelSeg', 'CCVPV', 'GMSEUSv2_0_newlyDigPanels', 'GMSEUSv3_0_newlyDigPanels'] # Trusted sources with complete panel-level information (i.e., all panels are digitized and georeferenced)
