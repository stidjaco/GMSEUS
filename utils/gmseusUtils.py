# Import Basic Libraries
import geopandas as gpd
import pandas as pd
import numpy as np
import os
import glob
import importlib.util
from pathlib import Path
import warnings
import shapely
from shapely.ops import unary_union
from shapely.geometry import Polygon, mapping
from sklearn.linear_model import LinearRegression
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

# Import libraries for plotting
import matplotlib.pyplot as plt
from matplotlib_scalebar.scalebar import ScaleBar

# Import raster libraries
import rasterio
import rasterio.warp
from rasterio.merge import merge
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.enums import Resampling as ResamplingEnum
from rasterio.features import rasterize

# Possibly unused libraries
# from shapely.geometry import MultiPolygon, Polygon, MultiPoint
# from shapely.ops import unary_union
# import re
# from shapely.geometry import Polygon, shape
# import random
# import re
# from datetime import datetime
# from matplotlib.colors import ListedColormap, Normalize
# import matplotlib.colors as mcolors

# Directory where gmseusUtils.py lives.
_HERE = Path(__file__).resolve().parent

# Project root: walk up from this file until we find pyproject.toml (the
# marker file at the repo root). Robust to restructuring — utils can live
# anywhere under the project root and this still resolves correctly.
_PROJECT_ROOT = next(
    (p for p in [_HERE, *_HERE.parents] if (p / 'pyproject.toml').exists()),
    _HERE.parent,
)

# Public alias for the project root (kept for notebooks that do `wd = gu.wd`).
wd = _PROJECT_ROOT

# Set pandas option to avoid future warning about downcasting
pd.set_option('future.no_silent_downcasting', True)

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ Startup and General Functions

# Function to check if folder exists, if not create it
def checkFolder(folder):
    if not os.path.exists(folder):
        os.makedirs(folder)

# Function to load config file
def load_config(filename=None):
    """Load config variables as a dict.

    Defaults to config.py at the project root (detected via pyproject.toml),
    so callers in any subfolder can just do `gu.load_config()` without path
    gymnastics. Supports .py (preferred) and .txt (legacy key=value format).
    """
    if filename is None:
        filename = _PROJECT_ROOT / 'config.py'
    filename = Path(filename)

    if filename.suffix == '.py':
        spec = importlib.util.spec_from_file_location('_gmseus_config', filename)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return {k: v for k, v in vars(module).items() if not k.startswith('_')}

    # Legacy .txt format: one "key=value" per line
    config = {}
    with open(filename, 'r') as f:
        for line in f:
            key, value = line.strip().split('=')
            try:
                value = float(value) if '.' in value else int(value)
            except ValueError:
                pass
            config[key] = value
    return config

# Function to load geodataframes from all files in a folder
def load_all_gdf(path, extension, target_crs):
    # List all files with the given extension in the folder
    files = [f for f in os.listdir(path) if f.endswith(f'.{extension}')]
    gdfs = [gpd.read_file(os.path.join(path, file)) for file in files]
    # Check for empty GeoDataFrames and filter them out
    gdfs = [gdf for gdf in gdfs if not gdf.empty]
    # Directly concatenate and reproject
    return gpd.GeoDataFrame(pd.concat(gdfs, ignore_index=True)).to_crs(target_crs)

# Function to convert a spatial file to another file type (e.g., a geopackage to a shapefile to upload to GEE). The new file is saved next to the original.
# All intermediate products are saved as geopackages, because a shapefile cuts column names to 10 characters, has a 2 GB limit, and can make a valid shape invalid.
def convertSpatialFile(filePath, inType, outType):
    # filePath: path of the file to convert, with or without its extension
    # inType, outType: 'gpkg', 'shp', or 'geojson'
    # Usage: gu.convertSpatialFile(os.path.join(derivedTemp_path, 'GMSEUS_Arrays_GroundMounted.gpkg'), 'gpkg', 'shp')
    drivers = {'gpkg': 'GPKG', 'shp': 'ESRI Shapefile', 'geojson': 'GeoJSON'}
    inType, outType = inType.lower().lstrip('.'), outType.lower().lstrip('.')
    if inType not in drivers or outType not in drivers or inType == outType:
        raise ValueError(f'inType and outType must be two different types from: {list(drivers)}')

    # Set the input and output paths
    basePath = str(filePath)
    if basePath.lower().endswith(f'.{inType}'):
        basePath = basePath[:-len(inType) - 1]
    inPath, outPath = f'{basePath}.{inType}', f'{basePath}.{outType}'
    gdf = gpd.read_file(inPath)

    # Shapefiles cut column names to 10 characters, so print the ones that will change. GeoJSON files are always in EPSG:4326.
    if outType == 'shp':
        longNames = [col for col in gdf.columns if len(col) > 10 and col != gdf.geometry.name]
        if longNames:
            print('Column names that will be shortened to 10 characters:', longNames)
    elif outType == 'geojson':
        gdf = gdf.to_crs(epsg=4326)

    # Export
    gdf.to_file(outPath, driver=drivers[outType])
    print(f'Saved {len(gdf)} rows to {outPath}')
    return outPath

# Function to get H3 hexagons covering an AOI geometry at a specified resolution
def getH3(aoi_geom, res=5, toCRS='EPSG:4326'):
    """
    aoi_geom: GeoDataFrame, GeoSeries, or shapely geometry.
              If GeoDataFrame/GeoSeries, CRS can be anything; it will be reprojected to EPSG:4326.
    res     : H3 resolution (int)

    Returns: GeoDataFrame with columns ['h3_index', 'geometry'] in EPSG:4326.

    Usage: 
    # Load AOI
    aoi = gpd.read_file(aoiPath)

    # Get H3 res 5 polygons
    h3_gdf = gu.getH3(aoi, res=4, toCRS=toCRS)

    # Save to a geopackage
    h3_gdf.to_file(os.path.join(derivedTemp_path, r'NA_AOI_h3res4.gpkg'))

    # Plot AOI H3 hexagons, small white border with dark grey theme fill
    fig, ax = plt.subplots(figsize=(8, 8))
    h3_gdf.plot(ax=ax, edgecolor='white', facecolor=darkGreyTheme, linewidth=0.1)
    plt.show()
    """
    # Import h3 inside function to avoid hard dependency if not used
    import h3

    # ---- Normalize AOI geometry ----
    if isinstance(aoi_geom, (gpd.GeoDataFrame, gpd.GeoSeries)):
        if aoi_geom.crs is not None and aoi_geom.crs.to_epsg() != 4326:
            aoi_geom = aoi_geom.to_crs(4326)
        geom = unary_union(aoi_geom.geometry)  # dissolve to one (multi)polygon
    else:
        # assume a single shapely geometry already in EPSG:4326
        geom = aoi_geom

    # ---- Shapely to __geo_interface__ dict (lon/lat) ----
    geo = mapping(geom)  # this is standard GeoJSON-style: lon, lat

    # ---- __geo_interface__ to H3Shape to cells ----
    # h3 v4 polygon API: convert geo to H3Shape, then get cells at resolution
    h3shape = h3.geo_to_h3shape(geo)              # uses the polygon interface :contentReference[oaicite:0]{index=0}
    cells = h3.h3shape_to_cells(h3shape, res)     # collection of H3 indexes :contentReference[oaicite:1]{index=1}

    # ---- Cells to shapely hex polygons ----
    hex_polys = []
    hex_ids = []
    for cell in cells:
        # v4 function: returns sequence of (lat, lng) pairs :contentReference[oaicite:2]{index=2}
        boundary = h3.cell_to_boundary(cell)
        # shapely expects (x=lon, y=lat)
        lonlat = [(lng, lat) for (lat, lng) in boundary]
        hex_polys.append(Polygon(lonlat))
        hex_ids.append(cell)
    gdf_hex = gpd.GeoDataFrame(
        {"h3_index": hex_ids},
        geometry=hex_polys,
        crs="EPSG:4326")
    
    # Reproject to target CRS
    gdf_hex = gdf_hex.to_crs(toCRS)
    return gdf_hex

# Define a function to calculate the intersection over union (and all related metrics) of any two gdf datasets accounting for multiple potential intersections
# Shapes smaller than minArea (m2) are ignored. The default is for arrays; use a smaller value (e.g., config minPanelRowArea) for panel-rows.
def getIoU(gdf1, gdf2, minArea=45):

    # Explode both datasets into polygons, dissolve overlapping geometries, and explode again into spatially unique polygons
    gdf1 = gdf1.explode(index_parts=False).reset_index(drop=True)
    gdf2 = gdf2.explode(index_parts=False).reset_index(drop=True)
    gdf1 = gdf1.dissolve().reset_index(drop=True)
    gdf2 = gdf2.dissolve().reset_index(drop=True)
    gdf1 = gdf1.explode(index_parts=False).reset_index(drop=True)
    gdf2 = gdf2.explode(index_parts=False).reset_index(drop=True)

    # Drop all resulting polygons less than minArea square meters
    gdf1['origArea_1'] = gdf1['geometry'].area
    gdf2['origArea_2'] = gdf2['geometry'].area
    gdf1 = gdf1[gdf1['origArea_1'] > minArea].reset_index(drop=True)
    gdf2 = gdf2[gdf2['origArea_2'] > minArea].reset_index(drop=True)

    # Add a tempIOUid column to both datasets that is the index
    gdf1['tempIOUid_1'] = gdf1.index
    gdf2['tempIOUid_2'] = gdf2.index

    # Spatial join the two datasets, copying the tempIOUid_2 column to the gdf1 dataset
    intersections = gpd.sjoin(gdf1[['geometry', 'tempIOUid_1']], gdf2[['geometry', 'tempIOUid_2']], how='inner', predicate='intersects')

    # Perform the intersection operation to get the actual intersection geometries
    intersections['geometry'] = intersections.apply(lambda row: gdf1.loc[row['tempIOUid_1'], 'geometry'].intersection(gdf2.loc[row['tempIOUid_2'], 'geometry']), axis=1)

    # Group every shape that is connected by overlaps, in either direction and through any chain (e.g., A1-B1, A1-B2, and A2-B2 are one group). 
    # Each shape is in one group only, so its area is counted once.
    numShapes = len(gdf1) + len(gdf2)
    links = coo_matrix((np.ones(len(intersections)), (intersections['tempIOUid_1'], intersections['tempIOUid_2'] + len(gdf1))), shape=(numShapes, numShapes))
    groups = connected_components(links, directed=False)[1]
    gdf1['intIndex'] = groups[:len(gdf1)]
    gdf2['intIndex'] = groups[len(gdf1):]
    intersections['intIndex'] = intersections['tempIOUid_1'].map(gdf1['intIndex'])

    # Dissolve intersections by group
    intersections = intersections[['intIndex', 'geometry']].dissolve(by='intIndex').reset_index()

    # Calculate the total area of each dataset in each group
    gdf1_agg = gdf1.groupby('intIndex')['origArea_1'].sum().rename('areaA').reset_index()
    gdf2_agg = gdf2.groupby('intIndex')['origArea_2'].sum().rename('areaB').reset_index()

    # Merge aggregated areas into intersections
    intersections = intersections.merge(gdf1_agg, on='intIndex', how='left')
    intersections = intersections.merge(gdf2_agg, on='intIndex', how='left')

    # Calculate intersectionArea and unionArea
    intersections['intersectionArea'] = intersections['geometry'].area
    intersections['unionArea'] = (
        intersections['areaA'] +
        intersections['areaB'] -
        intersections['intersectionArea'])

    # Calculate IoU
    intersections['IoU'] = intersections['intersectionArea'] / intersections['unionArea']

    # Calculate the proportional difference in area between the two areas
    intersections['propDiff'] = (intersections['areaB'] - intersections['areaA']) / intersections['areaA']
    return intersections

# Convert to decimal degrees; passes through values that are already decimal
def stringToDecimalDegrees(s):
    import re
    s = str(s).replace('Â', '').strip()
    m = re.match(r"""(-?[\d.]+)°([\d.]+)'([\d.]+)"?([NSEW]?)""", s)
    if not m:
        return float(s)
    d, mi, se, hemi = m.groups()
    dd = abs(float(d)) + float(mi) / 60 + float(se) / 3600
    return -dd if hemi in ('S', 'W') or d.startswith('-') else dd

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ GM-SEUS General Functions

# Function to format the existing solar array datasets to the desired schema
def formatDf(df, nativeIdentifier, name, installationYear, capacityMWdc, capacityMWac, storage, storTech, storMW, storMWh, storInstYr, area_m2, moduleType, groundCover, azimuth, tilt, mountTechnology, source):
    # Change column names to match the schema
    df = df.rename(columns={nativeIdentifier: 'nativeID', name: 'name', capacityMWdc: 'capMWDC', capacityMWac: 'capMWAC', storage: 'storage', storTech: 'storTech', storMW: 'storMW', storMWh: 'storMWh', storInstYr: 'storInstYr', 
                            area_m2: 'area', installationYear: 'instYr', moduleType: 'modType', azimuth: 'azimuth', tilt: 'tilt', mountTechnology: 'mount', groundCover: 'grndCvr', source: 'Source'})

    # Set Source. If any Source is missing, print a warning.
    df['Source'] = df['Source'].fillna(source)
    df['Source'] = df['Source'].astype(str)
    if df['Source'].isnull().any():
        print('Warning: Some Source values are missing after formatting.')

    # Fill empy numeric column rows with -9999, and empty string column rows with NaN
    df['capMWDC'] = df['capMWDC'].fillna(-9999)
    df['capMWAC'] = df['capMWAC'].fillna(-9999)
    df['storMW'] = df['storMW'].fillna(-9999)
    df['storMWh'] = df['storMWh'].fillna(-9999)
    df['storInstYr'] = df['storInstYr'].fillna(-9999)
    df['area'] = df['area'].fillna(-9999)
    df['instYr'] = df['instYr'].fillna(-9999)
    df['azimuth'] = df['azimuth'].fillna(-9999)
    df['tilt'] = df['tilt'].fillna(-9999)
    df['name'] = df['name'].fillna('')
    df['modType'] = df['modType'].fillna('')
    df['storage'] = df['storage'].fillna('')
    df['storTech'] = df['storTech'].fillna('')
    df['grndCvr'] = df['grndCvr'].fillna('')
    df['mount'] = df['mount'].fillna('')

    # Force data types to match schema
    df['nativeID'] = df['nativeID'].astype(str)
    df['name'] = df['name'].astype(str)
    df['instYr'] = df['instYr'].astype(int)
    df['capMWDC'] = df['capMWDC'].astype(float)
    df['capMWAC'] = df['capMWAC'].astype(float)
    df['storage'] = df['storage'].astype(str)
    df['storTech'] = df['storTech'].astype(str)
    df['storMW'] = df['storMW'].astype(float)
    df['storMWh'] = df['storMWh'].astype(float)
    df['storInstYr'] = df['storInstYr'].astype(int)
    df['area'] = df['area'].astype(float)
    df['azimuth'] = df['azimuth'].astype(float)
    df['tilt'] = df['tilt'].astype(float)
    df['modType'] = df['modType'].astype(str)
    df['modType'] = df['modType'].str.lower() # Ensure modtype is lowercase
    df['grndCvr'] = df['grndCvr'].astype(str)
    df['grndCvr'] = df['grndCvr'].str.lower() # Ensure grndCvr is lowercase
    df['mount'] = df['mount'].astype(str)
    df['mount'] = df['mount'].str.lower() # Ensure mount is lowercase

    # As a default, if modType is not in the accepted potential module types, set to c-si.
    potentialModTypes = ['mono-c-si', 'multi-c-si', 'c-si', 'cdte', 'cigs', 'a-si', 'thin-film', 'thin-film-other', 'csp']
    df.loc[~df['modType'].isin(potentialModTypes), 'modType'] = 'c-si'

    # Set empty strings to missing. Shapefiles did this when saved, but geopackages keep an empty string, which later scripts would not count as missing.
    for col in ['name', 'storage', 'storTech', 'grndCvr', 'mount']:
        df[col] = df[col].astype(object).where(df[col] != '', None)

    # Select schema columns
    df = df[['nativeID', 'name', 'instYr', 'capMWDC', 'capMWAC', 'storage', 'storTech', 'storMW', 'storMWh', 'storInstYr', 'area', 'modType', 'grndCvr', 'azimuth', 'tilt', 'mount', 'Source', 'geometry']]
    df = df.reset_index(drop=True)
    return df

# Function to copy EIA Form 860 mod type data over to a target df
def copyEIA860ModType(targetDF, targetEIA_ID, targetTechCol, eiaPath,
                      eiaID='Plant Code', tfLabel='thin-film', techMap=None,
                      outCol=None, refineMixed=True, eiaAllDF=None,
                      returnEIA=False, verbose=True):
    """
    Refine a generic thin-film tech label in any dataset (USPVDB, LBNL USS,
    ...) using module technology flags stacked from all EIA Form 860
    vintages found under eiaPath.

    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    pseudo code
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    if a pre-stacked EIA frame was not passed in:
        find every 3_3_Solar* workbook under eiaPath (any extension),
            skipping Excel lock files
        for each workbook: parse vintage year from filename, read every
            Operable / Retired sheet with the true header row, normalize
            column-name whitespace, tag rows with vintage_year
        concatenate all sheets from all vintages into one frame
    normalize join keys on both sides to nullable Int64
    normalize EIA thin-film flag columns to Y / N / NaN (blank = no info)
    collapse generator rows to plant-year: any Y that year -> Y, else N,
        all blank -> NaN
    coalesce across vintages: sort by year, take most recent non-null
        flag value per plant (empty later filings cannot erase earlier ones)
    derive one subtype per plant:
        exactly one flag Y  -> that subtype
        multiple flags Y    -> 'thin-film-other'
        no flag Y           -> NaN (no enrichment possible)
    copy targetTechCol into outCol, then (case-insensitive comparison):
        rows equal to tfLabel        -> mapped subtype where available,
                                        else unchanged
        mixed labels containing
        tfLabel plus a comma         -> set to tfLabel (if refineMixed)
        all other labels             -> unchanged
    return enriched targetDF (and the stacked EIA frame if returnEIA)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    targetDF       dataframe/GeoDataFrame to enrich (uspvdb, lbnlUSS, ...)
    targetEIA_ID   plant id column in targetDF ('eia_id', 'EIA ID', ...)
    targetTechCol  tech label column in targetDF
                   ('p_tech_sec', 'Solar Tech Sub', ...)
    eiaPath        root directory containing the Form 860 vintages; searched
                   recursively for 3_3_Solar* files (ignored if eiaAllDF
                   is provided)
    eiaID          plant id column in the EIA workbooks
    tfLabel        the generic thin-film value in targetTechCol; matched
                   case-insensitively ('thin-film' matches 'Thin-Film')
    outCol         output column name; default targetTechCol + '_detailed'
    refineMixed    if True, comma-separated labels containing tfLabel are
                   collapsed to tfLabel (USPVDB behavior)
    eiaAllDF       optional pre-stacked EIA frame with vintage_year; skips
                   the file-reading step (reuse across multiple targets)
    returnEIA      if True, return (targetDF, eiaAllDF) so the stacked
                   frame can be reused without re-reading the workbooks
    """
    import glob, os, re
    import numpy as np
    import pandas as pd

    if techMap is None:
        techMap = {'Thin-Film (CdTe)?':  'cdte',
                   'Thin-Film (A-Si)?':  'a-si',
                   'Thin-Film (CIGS)?':  'cigs',
                   'Thin-Film (Other)?': 'thin-film-other'}
    techCols = list(techMap.keys())
    if outCol is None:
        outCol = f'{targetTechCol}_detailed'

    # ~~~ stack all Form 860 vintages from disk (unless supplied) ~~~~~~~~~~~
    if eiaAllDF is None:
        solarFiles = sorted(glob.glob(os.path.join(eiaPath, '**', '3_3_Solar*'),
                                      recursive=True))
        solarFiles = [f for f in solarFiles
                      if not os.path.basename(f).startswith('~$')]
        if verbose:
            print(f'Found {len(solarFiles)} solar files under {eiaPath}')
        frames = []
        for f in solarFiles:
            yr = int(re.search(r'Y?(20\d{2})', os.path.basename(f)).group(1))
            xl = pd.ExcelFile(f)
            for sheet in xl.sheet_names:
                if not re.search(r'operable|retired', sheet, re.I):
                    continue
                df = pd.read_excel(xl, sheet_name=sheet, header=1)
                df.columns = [re.sub(r'\s+', ' ', str(c)).strip()
                              for c in df.columns]
                df['vintage_year'] = yr
                frames.append(df)
        eiaAllDF = pd.concat(frames, ignore_index=True)
        if verbose:
            print(f"Vintages: {sorted(eiaAllDF['vintage_year'].unique())}")

    targetDF = targetDF.copy()
    eia = eiaAllDF.copy()

    # ~~~ normalize keys and flags ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    eia[eiaID] = pd.to_numeric(eia[eiaID], errors='coerce').astype('Int64')
    eia = eia.dropna(subset=[eiaID])
    targetDF[targetEIA_ID] = pd.to_numeric(targetDF[targetEIA_ID],
                                           errors='coerce').astype('Int64')
    for col in techCols:
        if col not in eia.columns:
            eia[col] = np.nan
        s = eia[col].astype(str).str.strip().str.upper()
        eia[col] = s.where(s.isin(['Y', 'N']))          # blank/junk -> NaN

    # ~~~ generators -> plant-year, coalesce across vintages ~~~~~~~~~~~~~~~~
    def anyY(s):
        if (s == 'Y').any(): return 'Y'
        if (s == 'N').any(): return 'N'
        return np.nan
    plantFlags = (eia.groupby([eiaID, 'vintage_year'])[techCols].agg(anyY)
                     .reset_index()
                     .sort_values('vintage_year')       # newest last
                     .groupby(eiaID)[techCols].last())  # most recent non-null

    # ~~~ one subtype per plant ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def pickSubtype(row):
        hits = [lab for col, lab in techMap.items() if row[col] == 'Y']
        if len(hits) == 0: return np.nan
        if len(hits) == 1: return hits[0]
        return 'thin-film-other'                        # mixed subtypes
    tfLookup = plantFlags.apply(pickSubtype, axis=1).dropna()

    # ~~~ apply to target ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    targetDF[outCol] = targetDF[targetTechCol]
    tech = targetDF[targetTechCol].astype(str).str.strip().str.lower()
    tfl = tfLabel.strip().lower()
    tfMask = tech == tfl                                # pure thin-film rows
    mapped = targetDF.loc[tfMask, targetEIA_ID].map(tfLookup)
    targetDF.loc[tfMask, outCol] = mapped.fillna(
        targetDF.loc[tfMask, targetTechCol])
    if refineMixed:                                     # e.g. 'c-si,thin-film'
        mixedMask = tech.str.contains(tfl, regex=False) & tech.str.contains(',')
        targetDF.loc[mixedMask, outCol] = tfLabel
    if verbose:
        print(f'{tfMask.sum()} {tfLabel} rows, '
              f'{mapped.notna().sum()} refined via EIA')

    if returnEIA:
        return targetDF, eiaAllDF
    return targetDF

# Function to get the mount type, azimuth, length ratio, short edge, and long edge of every panel-row at once (vectorized).
# geoms: GeoSeries or GeoDataFrame of panel-rows in a projected CRS (m). Returns a DataFrame with the same index and the columns
# mount, azimuth, lengthRatio, shortEdge, longEdge. Usage:
#   gdf[['mount', 'azimuth', 'lengthRatio', 'shortEdge', 'longEdge']] = assignMountType(gdf.geometry, config)
def assignMountType(geoms, config):
    import shapely

    # Load the config variables
    lengthRatioThresh = config['lengthRatioThresh']  # 2.5: if length ratio < 2.5, dual_axis, else single- or fixed-axis

    # Get the minimum bounding rectangle (oriented) of every panel-row, and its corners (5 per rectangle, the last repeats the first)
    geoms = geoms.geometry if isinstance(geoms, gpd.GeoDataFrame) else geoms
    index = geoms.index
    mbr = shapely.minimum_rotated_rectangle(np.asarray(geoms.values))
    rectangle = (shapely.get_type_id(mbr) == 3) & (shapely.get_num_coordinates(mbr) == 5)  # empty or degenerate (line or point) panel-rows have no rectangle
    coords = np.full((len(geoms), 5, 2), np.nan)
    coords[rectangle] = shapely.get_coordinates(mbr[rectangle]).reshape(-1, 5, 2)

    # Lengths of the first two edges (a rectangle has equal opposite sides, so two edges are enough)
    deltas = coords[:, 1:3] - coords[:, 0:2]  # (panel-row, edge, x/y)
    edgeLengths = np.sqrt(np.power(deltas[..., 0], 2) + np.power(deltas[..., 1], 2)) # np.power rounds exactly as the one-row-at-a-time version did (array **2 does not)

    # Identify the shorter and longer sides, and the ratio of the long edge to the short edge
    shortEdgeIndex = np.argmin(np.nan_to_num(edgeLengths), axis=1)  # the first edge if both are equal
    shortEdge = edgeLengths.min(axis=1)
    longEdge = edgeLengths.max(axis=1)
    with np.errstate(divide='ignore', invalid='ignore'):
        lengthRatio = longEdge / shortEdge

    # Azimuth of the shorter edge, relative to north (y-axis), normalized to 0-360 degrees
    rows = np.arange(len(geoms))
    deltaX = deltas[rows, shortEdgeIndex, 0]
    deltaY = deltas[rows, shortEdgeIndex, 1]
    azimuth = np.degrees(np.arctan2(deltaX, deltaY))
    azimuth = np.where(azimuth < 0, azimuth + 360, azimuth)
    azimuth = np.where(azimuth > 360, azimuth - 360, azimuth)

    # In the northern hemisphere, a solar panel-row azimuth will never be towards the north (270 to 360 and 0 to 90 degrees). Therefore, if the
    # azimuth is between 270 and 360 or 0 and 90, add 180 degrees, wrapping back to 0-360 so all azimuths fall between 90 and 270.
    north = ((azimuth >= 270) & (azimuth <= 360)) | ((azimuth >= 0) & (azimuth <= 90))
    azimuth = np.where(north, (azimuth + 180) % 360, azimuth)

    # Assign mount type based on azimuth and length ratio
    # Dual-axis: Any azimuth and the length ratio is less than lengthRatioThresh
    # Fixed-axis: If the azimuth is within 60 degrees of S, and the length ratio is at least lengthRatioThresh
    # Single-axis: If the azimuth is within 30 degrees of E or W, and the length ratio is at least lengthRatioThresh
    # Default: fixed-axis (no panel-rows should be missed). Panel-rows without a rectangle (empty or degenerate) get no mount type.
    south = np.abs(azimuth - 180) <= 60
    eastWest = ~south & ((np.abs(azimuth - 90) <= 30) | (np.abs(azimuth - 270) <= 30))
    long = lengthRatio >= lengthRatioThresh
    mount = np.where(south & long, 'fixed_axis',
            np.where(eastWest & long, 'single_axis',
            np.where(lengthRatio < lengthRatioThresh, 'dual_axis', 'fixed_axis'))).astype(object)
    mount[~rectangle] = None

    # Return the mount type, azimuth, length ratio, short edge, and long edge
    return pd.DataFrame({'mount': mount, 'azimuth': azimuth, 'lengthRatio': lengthRatio, 'shortEdge': shortEdge, 'longEdge': longEdge}, index=index)

# Function to check for and remove erroneous geometries in arrays
def checkArrayGeometries(arrays, config, minPartArea=None):
    # config: dict from load_config(), loaded once by the caller
    # minPartArea: smallest part of a shape to keep, in m2. Default is minPanelRowArea (15 m2, 1st percentile panel area from Stid et al., 2022).
    # Set to 0 to only repair shapes (panel-rows, projects, and final arrays), without removing small parts.
    if minPartArea is None:
        minPartArea = config['minPanelRowArea']

    # For a collection of reasons, boundaries may be missing, invalid (e.g., an outline that touches or crosses itself), or contain near-zero areas, linestrings, or points.
    # Shapes that are already valid single polygons are not changed.
    arrays = arrays.copy().reset_index(drop=True)
    geoms = np.array(arrays.geometry.values, dtype=object)

    # Geopackages save every shape as a multipolygon if any shape is one. Set multipolygons with one part back to polygons.
    onePart = (shapely.get_type_id(geoms) == 6) & (shapely.get_num_geometries(geoms) == 1)
    geoms[onePart] = shapely.get_geometry(geoms[onePart], 0)

    # Repair invalid shapes
    invalid = ~shapely.is_valid(geoms) & ~shapely.is_missing(geoms)
    geoms[invalid] = shapely.make_valid(geoms[invalid])

    # Break all other shapes into parts, keep polygons at or above the minimum area, and put each shape back together
    mixed = np.flatnonzero((shapely.get_type_id(geoms) != 3) & ~shapely.is_missing(geoms))
    if len(mixed) > 0:
        parts = gpd.GeoSeries(geoms[mixed], index=mixed, crs=arrays.crs).explode(index_parts=False)
        parts = parts.explode(index_parts=False) # a repaired shape can be a collection that contains multipolygons
        parts = parts[(parts.geom_type == 'Polygon') & (parts.area >= minPartArea) & (parts.area > 0)]
        geoms[mixed] = None
        for k, group in parts.groupby(level=0):
            geoms[k] = shapely.make_valid(shapely.union_all(group.values))
    arrays[arrays.geometry.name] = gpd.GeoSeries(geoms, index=arrays.index, crs=arrays.crs)

    # Remove shapes with nothing left, then confirm that every shape is a valid polygon
    area = arrays.geometry.area
    arrays = arrays[(area >= minPartArea) & (area > 0)].reset_index(drop=True)
    if not (arrays.is_valid & arrays.geom_type.isin(['Polygon', 'MultiPolygon'])).all():
        raise ValueError('checkArrayGeometries could not repair every shape.')
    return arrays

# Function to create an array from a set of panel rows based on the distance between them
# Array membership uses the original round buffer-dissolve-unbuffer (BDU), so arrays are identical to prior GM-SEUS versions.
# Array outlines use a mitre BDU within each array, which keeps square corners and far fewer vertices than round joins.
# When dissolveID is an array ID (and explodeGroups is False), each array is built only from its own panel rows, so batches of array IDs
# are built at the same time on config['nThreads'] threads. The result is identical to building them one at a time.
def createArrayFromPanels(panelsGDF, buffDist, dissolveID, config, areaID='area', getArrayStats=True, explodeGroups=False):

    # Build batches of arrays at the same time if config allows it and the arrays are grouped by an array ID (a batch can never split an array).
    # Batches are cut from the sorted IDs, so the arrays come back in the same order (by dissolveID) as when built one at a time.
    nThreads = int(config.get('nThreads', 1))
    if nThreads > 1 and dissolveID not in (None, '') and not explodeGroups and panelsGDF[dissolveID].nunique() > 1:
        from concurrent.futures import ThreadPoolExecutor
        batchConfig = {**config, 'nThreads': 1} # each batch runs one at a time
        ids = np.sort(panelsGDF[dissolveID].dropna().unique())
        batches = [batch for batch in np.array_split(ids, min(len(ids), nThreads * 4)) if len(batch)] # several batches per thread keeps every thread busy
        def buildBatch(batchIDs):
            return createArrayFromPanels(panelsGDF[panelsGDF[dissolveID].isin(batchIDs)], buffDist, dissolveID, batchConfig, areaID, getArrayStats, explodeGroups)
        with ThreadPoolExecutor(nThreads) as pool:
            arrays = pd.concat(list(pool.map(buildBatch, batches)), ignore_index=True)
        return gpd.GeoDataFrame(arrays, geometry='geometry', crs=panelsGDF.crs)

    # Create a copy of the panels GeoDataFrame to avoid modifying the original
    panels = panelsGDF.copy().reset_index(drop=True)

    # If dissolveID is absent or "", create a temporary dissolveID
    if dissolveID is None or dissolveID == '':
        panels['tempDissolveID'] = 1
        dissolveID = 'tempDissolveID'

    # ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ Array membership (round BDU)

    # Buffer the geometries by buffDist (round joins), dissolve boundaries, and unbuffer by buffDist * -1. This defines which panels belong to the same array.
    roundArrays = panels[[dissolveID, 'geometry']].copy()
    roundArrays['geometry'] = roundArrays.buffer(buffDist)
    roundArrays = roundArrays.dissolve(by=[dissolveID], as_index=False)
    roundArrays['geometry'] = roundArrays.buffer(buffDist * -1)

    # If a temporary dissolveID was created, or explodeGroups is True (dissolveID is a category such as Source, not an array ID), explode arrays
    if dissolveID == 'tempDissolveID' or explodeGroups:
        roundArrays = roundArrays.explode(index_parts=False).reset_index(drop=True)

    # Keep the dissolveID value under a separate name (checkArrayGeometries drops tempDissolveID), then remove erroneous near-zero geometries
    roundArrays['grpKey'] = roundArrays[dissolveID]
    roundArrays = checkArrayGeometries(roundArrays, config)
    roundArrays['tempArrayID'] = np.arange(len(roundArrays))

    # Assign each panel to one round array using a single interior point, matching on dissolveID so overlapping groups do not mix
    pnlPts = panels[[dissolveID, 'geometry']].copy()
    pnlPts['geometry'] = panels.representative_point()
    pnlPts = gpd.sjoin(pnlPts, roundArrays[['grpKey', 'tempArrayID', 'geometry']], how='left', predicate='within')
    pnlPts = pnlPts[pnlPts[dissolveID] == pnlPts['grpKey']]
    pnlPts = pnlPts[~pnlPts.index.duplicated(keep='first')]
    panels['tempArrayID'] = pnlPts['tempArrayID']

    # Panels not in any round array (removed by checkArrayGeometries) are excluded, as in the original method
    grouped = panels.dropna(subset=['tempArrayID']).copy()
    grouped['tempArrayID'] = grouped['tempArrayID'].astype(int)

    # ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ Array outline (mitre BDU)

    # Within each array, buffer by buffDist using mitre joins, dissolve, and unbuffer by buffDist * -1 using mitre joins
    arrays = grouped[['tempArrayID', 'geometry']].copy()
    arrays['geometry'] = arrays.buffer(buffDist, join_style='mitre', mitre_limit=10.0)
    arrays = arrays.dissolve(by='tempArrayID', as_index=False)
    arrays['geometry'] = arrays.buffer(buffDist * -1, join_style='mitre', mitre_limit=10.0)

    # Repair outlines that the mitre unbuffer left self-intersecting (rare; GEOS cannot union them with the panels). Valid outlines are unchanged.
    arrays['geometry'] = arrays.make_valid()

    # Union the panels back into their array so no panel is clipped by the mitre unbuffer. An array that the mitre unbuffer splits at a corner stays one (multipart) array.
    panelUnion = grouped.dissolve(by='tempArrayID')['geometry']
    arrays['geometry'] = [g.union(panelUnion.loc[k]) for k, g in zip(arrays['tempArrayID'], arrays.geometry)]

    # Remove collinear vertices left by the union with panel edges (1 cm tolerance)
    arrays['geometry'] = arrays.simplify(0.01)

    # Remove erroneous geometries (e.g., linestrings) the mitre outline and union can create
    arrays = checkArrayGeometries(arrays, config)

    # Carry the user-provided dissolveID onto the arrays (not needed for the temporary dissolveID)
    if dissolveID != 'tempDissolveID':
        arrays = arrays.merge(roundArrays[['tempArrayID', 'grpKey']].rename(columns={'grpKey': dissolveID}), on='tempArrayID', how='left')

    # ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ Array stats

    # If getArrayStats is True, calculate the number of panels and total panel area within each array
    if getArrayStats:
        panelStats = grouped.groupby('tempArrayID').agg(numPanels=('geometry', 'size'), pnlArea=(areaID, 'sum')).reset_index()
        arrays = arrays.merge(panelStats, on='tempArrayID', how='left')

    # Reset index and drop temporary columns
    arrays = gpd.GeoDataFrame(arrays, geometry='geometry', crs=panels.crs)
    arrays = arrays.drop(columns=['tempArrayID', 'tempDissolveID', 'grpKey'], errors='ignore')
    arrays = arrays.reset_index(drop=True)
    return arrays

# Function to create a project boundary for each array: outline the array, add a mitred outward buffer, fill holes, simplify, and split neighbor overlaps at the midline.
# Arrays are never combined. Returns one row per input array, with all input attributes, the project polygon as geometry, and totProjArea (m2).
# Buffer by the array's own capacity: below capCutoff the IFC 10 ft (3 m) vegetation clearance, at or above it the IFC 20 ft fire access road plus margin (7 m).
# Only arrays delineated from panel-rows (bufferFlag column True) are buffered; others keep their outline.
def createProjectsFromArrays(arraysGDF, config, buffDist=None, projectBuff=(3, 7), capField='capMWDC', capCutoff=0.3, bufferFlag=None):
    '''
    Requires the following code before the function is run: 
    # Flag arrays delineated from panel-rows (manually by Source, or by our approach with newBound = 1); only their projects are buffered
    arrayBoundariesSources = config['arrayBoundariesSources']
    gmseus_arrays['panelBound'] = (gmseus_arrays['newBound'] == 1) | gmseus_arrays['Source'].isin(arrayBoundariesSources)
    '''

    import shapely
    from shapely.geometry import Polygon

    # Grouping distance used to close gaps between the pieces of one multipart array
    buffDist = buffDist or config['panelArrayBuff'] * 2

    # Outline each array on its own (one ID per array, so arrays are never combined). No minimum part area: minPanelRowArea is for panel-rows.
    arrays = arraysGDF.reset_index(drop=True)
    outline = createArrayFromPanels(arrays[['geometry']].assign(rid=arrays.index), buffDist, 'rid', {**config, 'minPanelRowArea': 0}, '', False)
    projects = gpd.GeoDataFrame(geometry=outline.set_index('rid').geometry.reindex(arrays.index).values, crs=arrays.crs)

    # Buffer distance per array from its own flag and capacity (0 = not buffered), and a simplification tolerance just below it
    # (so the simplified outline can never reach the array)
    small, utility = projectBuff
    flag = arrays[bufferFlag].astype(bool).values if bufferFlag else np.ones(len(arrays), bool)
    buff = np.where(~flag, 0, np.where(arrays[capField] < capCutoff, small, utility)).astype(float)

    # Mitred outward buffer, drop interior holes, then simplify (Douglas-Peucker removes the row-end sawtooth)
    arrayOutline = projects.geometry.values
    projects['geometry'] = shapely.buffer(projects.geometry.values, buff, join_style='mitre', mitre_limit=10.0)
    projects['geometry'] = projects.geometry.apply(lambda g: unary_union([Polygon(p.exterior) for p in getattr(g, 'geoms', [g])]))
    projects['geometry'] = shapely.simplify(projects.geometry.values, np.maximum(buff - 1, 0), preserve_topology=True)

    # Split overlaps between neighbors at the midline: each overlap goes to whichever array is nearest.
    # Nearest is found with Voronoi cells of the array-outline vertices (plus a point every 5 m) near the overlaps.
    hits = gpd.sjoin(projects[['geometry']], projects[['geometry']], predicate='intersects')
    hits = hits[hits.index < hits['index_right']]
    if not hits.empty:
        geoms = projects.geometry.values.copy()
        left, right = hits.index.values, hits['index_right'].values
        pairOverlap = np.asarray(shapely.intersection(geoms[left], geoms[right]))
        near = shapely.get_parts(unary_union(pairOverlap).buffer(utility + 1))
        ids = np.unique(np.r_[left, right])

        # Points along each outline near an overlap. Only the nearby areas are used for each outline, which is much faster than all of them at once.
        nearTree = shapely.STRtree(near)
        def getOutlinePoints(k):
            boundary = arrayOutline[k].boundary
            nearby = shapely.multipolygons(near[nearTree.query(boundary, predicate='intersects')])
            return shapely.get_coordinates(shapely.segmentize(boundary.intersection(nearby), 5.0))
        xy = [getOutlinePoints(k) for k in ids]
        owner = np.repeat(ids, [len(c) for c in xy])
        xy, first = np.unique(np.concatenate(xy).round(3), axis=0, return_index=True)  # Voronoi needs distinct points
        cells = np.array(shapely.voronoi_polygons(shapely.multipoints(xy), extend_to=shapely.box(*shapely.total_bounds(near)), ordered=True).geoms)
        cellsOf = pd.Series(np.arange(len(cells))).groupby(owner[first]).indices
        pairsOf = pd.Series(np.r_[np.arange(len(left)), np.arange(len(left))]).groupby(np.r_[left, right])
        for k, rows in pairsOf:
            geoms[k] = geoms[k].difference(unary_union(pairOverlap[rows.values]).difference(unary_union(cells[cellsOf.get(k, [])])))
        projects['geometry'] = geoms

    # Remove erroneous geometries (e.g., linestrings) the mitre outline and union can create. If nothing is left of a project
    # (e.g., its array is covered by another array), use the array outline, so there is always one project polygon per array.
    checked = checkArrayGeometries(projects.assign(rid=projects.index), config).set_index('rid').geometry.reindex(projects.index)
    projects['geometry'] = np.where(checked.isna(), arrayOutline, checked.values)

    # Same rows and attributes as the input, with the project polygon as geometry and its area in m2
    out = arraysGDF.copy()
    out[out.geometry.name] = projects.geometry.values
    out['totProjArea'] = out.geometry.area.round(2)
    return out

# Function to get the distinctive words of a project name, so the same site matches across sources (e.g., 'Northfield Solar (CSG)' and 'Northfield Solar CSG').
# Numbers and letters are kept, since they separate neighboring projects (e.g., 'Pleinmont Solar 1' and 'Pleinmont Solar 2').
def getSiteWords(name):
    genericWords = {'solar', 'farm', 'project', 'plant', 'park', 'power', 'energy', 'center', 'facility', 'station', 'array', 'field', 'llc', 'inc', 'lp', 'co', 'corp', 'company', 'csg',
                    'community', 'garden', 'pv', 'photovoltaic', 'hybrid', 'rooftop', 'storage', 'ng', 'the', 'and', 'of', 'at', 'a'}
    if pd.isna(name) or str(name).lower() in ('', 'none', 'unknown', 'nan', '-9999'):
        return frozenset()
    return frozenset(''.join(c if c.isalnum() else ' ' for c in str(name).lower()).split()) - genericWords

# Function to join projects from different sources that are the same site: the same name, within maxDist of each other. The same site is otherwise listed twice,
# and its reported capacity (which is for the whole site) is counted twice.
def joinSameNameProjects(arrays, projectCol, boundarySources, maxDist=1000):
    '''
    arrays: GeoDataFrame of arrays with projectCol, name, Source, capMWDC, and capMWAC (-9999 where missing)
    projectCol: column of the temporary project ID
    boundarySources: sources with project boundaries. Two of these projects are never joined to each other.
    maxDist: largest distance (m) between projects of the same site

    Only projects with a reported capacity are joined. Names are compared with getSiteWords. Returns the arrays with projectCol updated.
    '''
    arrays = arrays.copy()

    # Get one row per project: whether it has a reported capacity, whether it has a project boundary, and the name of its largest named array
    df = arrays[[projectCol, 'name', 'geometry']].copy()
    df['reported'] = (arrays[['capMWDC', 'capMWAC']] > 0).any(axis=1)
    df['bounded'] = arrays['Source'].isin(boundarySources)
    df['area'] = df.geometry.area
    df['words'] = df['name'].map(getSiteWords)
    projects = df[[projectCol, 'reported', 'bounded', 'geometry']].dissolve(projectCol, aggfunc='any')
    words = df[df['words'].map(len) > 0].sort_values('area', ascending=False, kind='stable').drop_duplicates(projectCol).set_index(projectCol)['words']
    projects['words'] = [words.get(i, frozenset()) for i in projects.index]
    projects = projects.reset_index()

    # Get pairs of projects with the same name. A name with only a number or a single letter left (e.g., 'Solar 1') is not compared.
    hasName = projects['words'].map(lambda siteWords: any(len(word) > 1 and not any(c.isdigit() for c in word) for word in siteWords))
    named = projects[projects['reported'] & hasName]
    pairs = gpd.sjoin(named[['geometry']], named[['geometry']], predicate='dwithin', distance=maxDist)
    matches = []
    for i, j in zip(pairs.index, pairs['index_right']):
        if i < j and projects.at[i, 'words'] == projects.at[j, 'words']:
            matches.append((projects.geometry[i].distance(projects.geometry[j]), i, j))

    # Join pairs from nearest to farthest, unless both sites already include a project with a boundary
    site, siteBounded = np.arange(len(projects)), projects['bounded'].to_numpy(dtype=bool, copy=True)
    for _, i, j in sorted(matches):
        i, j = site[i], site[j]
        if i != j and not (siteBounded[i] and siteBounded[j]):
            siteBounded[i] |= siteBounded[j]
            site[site == j] = i
    projects['site'] = site

    # Give every project the ID of its site: the project with a boundary if there is one, else the first
    siteIDs = projects.sort_values('bounded', ascending=False, kind='stable').groupby('site')[projectCol].first()
    arrays[projectCol] = arrays[projectCol].map(projects.set_index(projectCol)['site'].map(siteIDs)).astype(int)
    print('Number of projects joined to a project of the same name from another source:', len(projects) - projects['site'].nunique())
    return arrays

# Define a function that groups solar panels by mount type and proximity
def groupArrayByVariableAndProximity(gdf, buffer_distance, variable):
    # Set a temporary gdf to buffer
    gdfBuffer = gdf.copy()

    # If variable is not defined (function only has two arguments), create a dummy variable column
    if variable is None or variable == '':
        gdfBuffer['tempVar'] = 1
        variable = 'tempVar'

    # Create a buffered version of the geometries
    gdfBuffer['geometry'] = gdfBuffer.buffer(buffer_distance)

    # Dissolve by mount
    gdfBuffer = gdfBuffer.dissolve(by = variable, dropna = False).reset_index()

    # Explode the dissolved gdf
    gdfBuffer = gdfBuffer.explode(index_parts=False).reset_index(drop = True)

    # Assign a temp ID to the gdfBuffer
    gdfBuffer['tempDissolveID'] = range(0, len(gdfBuffer))

    # Assign each panel the corresponding tempDissolveID and total panel num in array by spatial join.
    gdfOut = gpd.sjoin(gdf, gdfBuffer[['tempDissolveID', 'geometry']], how='left', predicate='intersects').drop(columns='index_right')

    # Group polygons into multiploygons by array ID. Keep the column
    gdfOut = gdfOut.dissolve(by = 'tempDissolveID').reset_index()

    # Drop the tempDissolveID column and the temporary variable column if it was created
    gdfOut = gdfOut.drop(columns='tempDissolveID', errors='ignore')
    gdfOut = gdfOut.drop(columns='tempVar', errors='ignore')
    return gdfOut

# Function to drop self-overlapping geometries in a GeoDataFrame
def dropSelfOverlapGDF(gdf: gpd.GeoDataFrame, unbuffer_m: float = 1.0) -> gpd.GeoDataFrame:
    # Check for empty GeoDataFrame and projected CRS
    if gdf.empty:
        return gdf.copy()
    if gdf.crs is None or gdf.crs.is_geographic:
        raise ValueError("dropSelfOverlapGDF expects a projected CRS in meters. Reproject first (e.g., to EPSG:5070).")

    # Drop exact duplicates first, keeping the first. Shapes narrower than unbuffer_m * 2 (e.g., narrow panel-rows) disappear in the unbuffer step below, so their duplicates are only caught here.
    # Multipolygons with one part are compared as polygons, since geopackages can save the same shape as either.
    geoms = np.array(gdf.geometry.values, dtype=object)
    onePart = (shapely.get_type_id(geoms) == 6) & (shapely.get_num_geometries(geoms) == 1)
    geoms[onePart] = shapely.get_geometry(geoms[onePart], 0)
    base = gdf[~pd.Series(shapely.to_wkb(shapely.normalize(geoms)), index=gdf.index).duplicated()].copy()

    # Create a temporary ID column
    base["tempID"] = range(len(base))

    # Unbuffer by 1 m (or set unbuffer_m). Fix invalids first to avoid buffer errors.
    tmp = base[["tempID", "geometry"]].copy()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tmp["geometry"] = tmp.geometry.buffer(0)                    # light make-valid
        tmp["geometry"] = tmp.geometry.buffer(-abs(unbuffer_m))     # negative buffer

    # Remove both missing and empty geometries produced by the unbuffer step. Use .array.isna() to avoid a FutureWarning.
    valid_geometry = (~tmp.geometry.array.isna() & ~tmp.geometry.is_empty.to_numpy())
    tmp = tmp.loc[valid_geometry].copy()

    # Check if the temporary GeoDataFrame is empty
    if tmp.empty:
        # Nothing to collide with after unbuffer → keep everything
        out = base.drop(columns=["tempID"]).reset_index(drop=True)
        return out

    # Self spatial join on unbuffered shapes
    hits = gpd.sjoin(
        tmp, tmp[["tempID", "geometry"]],
        how="left", predicate="intersects",
        lsuffix="l", rsuffix="r"
    )

    # Only care about *other* shapes, not self
    hits = hits[hits["tempID_l"] != hits["tempID_r"]].copy()
    if hits.empty:
        out = base.drop(columns=["tempID"]).reset_index(drop=True)
        return out

    # Mark rows that intersect ANY earlier (smaller tempID) row → those should be dropped
    hits["has_prior"] = hits["tempID_r"] < hits["tempID_l"]
    to_drop_ids = set(hits.groupby("tempID_l")["has_prior"].any().pipe(lambda s: s[s].index))
    
    # Return the original gdf minus the to-drop rows
    out = base[~base["tempID"].isin(to_drop_ids)].copy()
    out = out.drop(columns=["tempID"]).reset_index(drop=True)
    return out

# Function to buffer point data
def bufferFacilityPointData(gdf, bufferDist):
    gdf_buffer = gdf.copy()
    gdf_buffer['geometry'] = gdf_buffer.buffer(bufferDist)
    return gdf_buffer

# Function to preferentially filter overlapping polygons across multiple GeoDataFrames
def preferentialSpatialFilter(gdfList, predicate="intersects", ensure_same_crs=True, return_type="accepted"):
    """
    Preferentially keep polygons by list order. For each layer (after the first),
    drop features that spatially intersect anything already kept from earlier layers.

    Parameters
    ----------
    gdf_list : list[gpd.GeoDataFrame]
        Ordered by priority (0 = highest). Must be polygonal (or at least area-ish).
    predicate : str
        Spatial predicate to use (e.g., "intersects", "overlaps", "touches", "within").
    ensure_same_crs : bool
        If True, reproject all to the CRS of the first GDF.
    copy : bool
        If True, work on copies (leaves inputs untouched).

    Returns
    -------
    kept_layers : list[gpd.GeoDataFrame]
        Filtered GDFs in the same order as input.
    accepted_all : gpd.GeoDataFrame
        Concatenation of all kept features across layers (priority-resolved).
    masks : list[pd.Series]
        Boolean masks aligned to each *original* GDF index indicating which rows were kept.
    """
    if not gdfList:
        return [], gpd.GeoDataFrame(geometry=[], crs=None), []

    # Normalize CRS
    crs0 = gdfList[0].crs
    layers = []
    for g in gdfList:
        gi = g.copy()
        if ensure_same_crs and gi.crs != crs0:
            gi = gi.to_crs(crs0)
        # GeoPandas sometimes dislikes non-unique indices in sjoin;
        # keep original index for mask, but use a temporary, unique index for operations.
        gi = gi.copy()
        gi["_tmp_rowid"] = range(len(gi))
        layers.append(gi)

    kept_layers = []
    masks = []
    accepted = None  # grows as we go

    for i, cur in enumerate(layers):
        if i == 0 or (accepted is None or accepted.empty):
            kept = cur
            mask = pd.Series(True, index=gdfList[i].index)
        else:
            # sjoin to find rows that intersect any already-accepted feature
            # Left join: rows with a match (index_right notna) are conflicts and get dropped
            joined = gpd.sjoin(cur[["_tmp_rowid", "geometry"]],
                               accepted[["geometry"]],
                               how="left",
                               predicate=predicate)

            to_drop = joined["index_right"].notna()
            # keep the ones with NO match in accepted
            kept_rowids = set(joined.loc[~to_drop, "_tmp_rowid"])
            kept = cur[cur["_tmp_rowid"].isin(kept_rowids)]

            # Build a boolean mask aligned to original index
            mask = cur.set_index(gdfList[i].index).index.to_series().map(
                lambda idx: cur.loc[idx, "_tmp_rowid"] in kept_rowids
                if idx in cur.index else False
            )
            # If the original had non-unique indices, map by position instead:
            if mask.isna().any():
                # fallback: positional mask
                pos_mask = cur["_tmp_rowid"].isin(kept_rowids).values
                mask = pd.Series(pos_mask, index=gdfList[i].index)

        # Clean temp column for the outward-facing result
        kept = kept.drop(columns=["_tmp_rowid"], errors="ignore")

        kept_layers.append(kept)
        masks.append(mask)

        # Grow the accepted pool for the next iteration.
        accepted = kept if accepted is None else pd.concat([accepted, kept], ignore_index=True)

    # Finalize accepted_all CRS
    accepted_all = accepted.set_crs(crs0, allow_override=True)

    # Select return type
    if return_type == "kept":
        return kept_layers
    elif return_type == "accepted":
        return accepted_all
    elif return_type == "masks":
        return masks
    elif return_type == "all":
        return kept_layers, accepted_all, masks
    else:
        raise ValueError("Invalid return_type. Must be one of {'kept', 'accepted', 'masks', 'all'}.")

# Function to fill missing attributes in target from an overlapping source
def fillMetadataByOverlap(target, source, aggConfig, predicate='intersects'):
    """
    Fill attributes in `target` from overlapping `source` features based on aggConfig.

    Parameters
    ----------
    target, source : GeoDataFrame
        Input GeoDataFrames with same CRS and valid geometries.
    aggConfig : dict
        Mapping of column name -> (aggregator, kind, override)
        - aggregator: 'mode' | 'mean' | 'median' | 'first' | callable(series)->scalar
        - kind: 'num' | 'text' (determines cleaning/coercion)
        - override: bool (True = overwrite even if target already has a value)
    predicate : str
        Spatial predicate for matching ('intersects', 'overlaps', etc.)

    Returns
    -------
    GeoDataFrame : target with filled/overwritten attributes.
    """
    if target is None or source is None or target.empty or source.empty:
        return target

    tgt = target.copy().reset_index(drop=False).rename(columns={'index': '_i'})
    src = source.copy()
    cols = list(aggConfig.keys())

    # Ensure all columns exist
    for c in cols:
        if c not in tgt.columns: tgt[c] = np.nan
        if c not in src.columns: src[c] = np.nan

    # Spatial join (many sources per target)
    j = gpd.sjoin(
        tgt[['_i', 'geometry']],
        src[cols + ['geometry']],
        how='left',
        predicate=predicate)
    if j.empty:
        return gpd.GeoDataFrame(tgt.drop(columns=['_i']), geometry='geometry', crs=target.crs)

    # Cleaning helpers
    def _clean_num(s: pd.Series) -> pd.Series:
        s = pd.Series(s)                          # ensure Series
        s = s.mask(s.isin([-9999, ""]))           # set sentinels to NaN
        return pd.to_numeric(s, errors="coerce").dropna()
    def _clean_txt(s: pd.Series) -> pd.Series:
        s = pd.Series(s, dtype="object")
        s = s.mask(s.isin([-9999, ""]))           # set sentinels to NaN
        return s.dropna()

    # Define aggregators
    def _agg_mode(s: pd.Series, kind: str):
        s2 = _clean_num(s) if kind == "num" else _clean_txt(s)
        if s2.empty:
            return np.nan
        m = s2.mode()
        v = (m.iloc[0] if not m.empty else (s2.median() if kind == "num" else np.nan))
        # enforce type
        if kind == "num":
            v = float(v)  # ensure numeric scalar
        else:
            v = str(v)
        return v
    def _agg_mean(s: pd.Series, kind: str):
        s2 = _clean_num(s)
        return float(s2.mean()) if not s2.empty else np.nan
    def _agg_median(s: pd.Series, kind: str):
        s2 = _clean_num(s)
        return float(s2.median()) if not s2.empty else np.nan
    def _agg_first(s: pd.Series, kind: str):
        s2 = _clean_num(s) if kind == "num" else _clean_txt(s)
        if s2.empty:
            return np.nan
        v = s2.iloc[0]
        return float(v) if kind == "num" else str(v)
    agg_registry = {
        'mode': _agg_mode,
        'mean': _agg_mean,
        'median': _agg_median,
        'first': _agg_first}

    # Build per-column aggregator wrappers
    agg_funcs = {}
    for col, (agg, kind, _) in aggConfig.items():
        if callable(agg):
            def make_user_fn(user_fn, kind):
                def wrapper(s):
                    cleaned = _clean_num(s) if kind == 'num' else _clean_txt(s)
                    return np.nan if cleaned.empty else user_fn(cleaned)
                return wrapper
            agg_funcs[col] = make_user_fn(agg, kind)
        else:
            base = agg_registry.get(agg, _agg_mode)
            agg_funcs[col] = (lambda base=base, kind=kind: (lambda s: base(s, kind)))()

    # Aggregate overlapping values per target geometry
    agg = j.groupby('_i').agg(agg_funcs)

    # Fill or overwrite target
    tgt = tgt.set_index('_i')
    for col, (_, _, override) in aggConfig.items():
        vals = agg.get(col)
        if vals is None:
            continue
        # Identify rows to fill
        if override:
            to_fill = vals.index[vals.notna()]
        else:
            miss = tgt[col].isna() | (tgt[col] == -9999) | (tgt[col] == "")
            to_fill = miss.index[miss.loc[miss.index] & vals.loc[miss.index].notna()]
        
        # Before update: relax dtype so assignment is compatible
        if aggConfig[col][1] == "num":
            # allow floats during filling
            tgt[col] = pd.to_numeric(tgt[col], errors="coerce").astype("float64")
        else:
            tgt[col] = tgt[col].astype("string")  # pandas nullable string

        # Update
        tgt.loc[to_fill, col] = vals.loc[to_fill]

        # After update: tighten dtype again
        if aggConfig[col][1] == "num":
            if col == "instYr":
                # year should be integer; round then set nullable integer
                tgt[col] = pd.to_numeric(tgt[col], errors="coerce").round().astype("Int64")
            else:
                tgt[col] = pd.to_numeric(tgt[col], errors="coerce").astype("float64")
        else:
            tgt[col] = tgt[col].astype("string")

    return gpd.GeoDataFrame(tgt.reset_index(drop=True),geometry='geometry', crs=target.crs)

# Function to fill metadata gaps across multiple GeoDataFrames based on a provided preference order and overlap
# Starting at the lowest preference dataset, fill metadata gaps in gdfAll moving up the preference list. Function to iterate through preference list. 
def iterateFillMetadataByOverlap(gdfAll, gdfMetadataPriorityList, aggConfig):
    # Iterate through the gdfList in reverse order (from lowest to highest preference)
    for gdf in reversed(gdfMetadataPriorityList):
        gdfAll = fillMetadataByOverlap(gdfAll, gdf, aggConfig)
    return gdfAll

# Function to read in the shapefiles/geojsons from folder and return a processed panel geodataframe
def getPanels_method(path, config):

    # config: dict from load_config(), loaded once by the caller
    gee_crs = config['gee_crs'] # native projection of Google Earth Engine exports
    toCRS = config['to_crs']  # EPSG:6350 NAD83 (2011)

    # Append toCRS with the EPSG prefix for use in GeoPandas
    toCRS = f'EPSG:{toCRS}'

    # Function to load geodataframes if different files are present in the folder
    def load_gdf(path, extension, target_crs):
        files = [f for f in os.listdir(os.path.join(path)) if f.endswith(f'.{extension}')]
        dfs = [gpd.read_file(os.path.join(path, file)) for file in files]
        # Directly concatenate, set crs, and reproject
        return gpd.GeoDataFrame(pd.concat(dfs, ignore_index=True)).set_crs(gee_crs).to_crs(target_crs)
    
    # Handle both GeoJson and Shp files, both may be present depending on script4 output requirements (vertex limit of geojson)
    # Check what file extensions are present in the folder (either/or geojson or shapefile). 
    # If both are present, load both and concatenate. If only one is present, load that one.
    geoJsonFileNum = len([f for f in os.listdir(os.path.join(path)) if f.endswith('.geojson')])
    shpFileNum = len([f for f in os.listdir(os.path.join(path)) if f.endswith('.shp')])
    if geoJsonFileNum > 0 and shpFileNum > 0:
        solarPanelsJSON = load_gdf(path, 'geojson', toCRS)
        solarPanelsSHP = load_gdf(path, 'shp', toCRS)
        solarPanels = pd.concat([solarPanelsJSON, solarPanelsSHP], ignore_index=True)
        print('Both geojson and shapefile found in the folder. Concatenating both.')
    elif geoJsonFileNum > 0:
        solarPanels = load_gdf(path, 'geojson', toCRS)
    elif shpFileNum > 0:
        solarPanels = load_gdf(path, 'shp', toCRS)
    else:
        raise ValueError('No valid file extensions found in the folder. Please provide either a geojson or shapefile.')

    # ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ Explode arrays into panels, remove array with missing panels

    # Keep only rows where pnlsPres == "Yes" (arrays with no panels, "No", or that failed in script3, "Error", have the array outline as geometry)
    solarPanels = solarPanels[solarPanels['pnlsPres'] == 'Yes']

    # Remove rows where pnlNum is 1
    solarPanels = solarPanels[solarPanels['pnlNum'] > 1]

    # Explode the multipolygons
    solarPanels = solarPanels.explode(index_parts=False)

    # Reset the index
    solarPanels = solarPanels.reset_index(drop=True)

    # Drop the subset, pnlsPres columns
    solarPanels = solarPanels.drop(columns='pnlsPres')

    # Set area
    solarPanels['area'] = solarPanels.geometry.area

    # Return the geodataframe
    return solarPanels

# Function to give a gdf list that is in preferential order for spatial filtering, and create merged panel datasets
def preferentialSpatialPanelRowFilter(gdfList, config):

    # config: dict from load_config(), loaded once by the caller
    panelArrayBuff = config['panelArrayBuff']  # Buffer distance between panels and arrays in meters
    toCRS = config['to_crs']  # EPSG:6350 NAD83 (2011)

    # Append toCRS with the EPSG prefix for use in GeoPandas
    toCRS = f'EPSG:{toCRS}'

    # Check that both GeoDataFrames have the toCRS
    for i in range(len(gdfList)):
        if gdfList[i].crs != toCRS:
            gdfList[i] = gdfList[i].to_crs(toCRS)

    # Set desired panel columns prior to merging
    panelColumns = ['nativeID', 'Source', 'area', 'geometry']
    for i in range(len(gdfList)):
        gdfList[i] = gdfList[i][panelColumns].reset_index(drop=True)

    # Create arrays from panels for each GeoDataFrame
    arrayGdfList = []
    for i in range(len(gdfList)):
        arrayGdf = createArrayFromPanels(gdfList[i], panelArrayBuff, '', config, '', False)
        arrayGdfList.append(arrayGdf)

    # Set source columns WITHIN GDF to compare after preferential spatial filtering
    # tmpPnlSource = gdf_1 for the first GeoDataFrame in the list, and so on
    for i in range(len(gdfList)):
        gdfList[i]['tmpPnlSource'] = f'gdf_{i+1}'
    for i in range(len(arrayGdfList)):
        arrayGdfList[i]['pnlArrSource'] = f'gdf_{i+1}'

    # Perform preferential spatial filtering on the array gdfs
    prefArrays = preferentialSpatialFilter(arrayGdfList)

    # Perform spatial join for each original panel GDF → preferred arrays
    # Keep only panels whose tmpPnlSource matches pnlArrSource
    filteredPanelsList = []
    for i in range(len(gdfList)):
        joined = gpd.sjoin(
            gdfList[i],
            prefArrays[['pnlArrSource', 'geometry']],
            how='left',
            predicate='intersects'
        )

        # Keep only rows where the panel's source matches the chosen array source
        keep = joined[joined['tmpPnlSource'] == joined['pnlArrSource']].copy()

        # Keep each panel-row once (the join repeats a panel-row that touches more than one array)
        keep = keep[~keep.index.duplicated()]

        # Drop sjoin artifacts and the temporary source columns
        keep = keep.drop(columns=['index_right', 'tmpPnlSource', 'pnlArrSource'], errors='ignore')

        filteredPanelsList.append(keep)

    # Merge all preferentially filtered panels into a single GeoDataFrame
    mergedPanels = pd.concat(filteredPanelsList, ignore_index=True)
    mergedPanels = gpd.GeoDataFrame(mergedPanels, geometry='geometry', crs=toCRS)
    mergedPanels = mergedPanels.reset_index(drop=True)

    # Set the final panelID as 1 through n for the entire dataset
    mergedPanels['panelID'] = range(1, len(mergedPanels) + 1)
    return mergedPanels

# Create a function to calculate the inter-row spacing of each panel-row: the horizontal gap between its edge and the facing edge of the nearest row in the same array.
# Row width + row spacing is the pitch (the distance from one row to the next).
# Fixed- and single-axis: three lines are drawn straight across each row, and only parallel rows that a line reaches are considered. Rows in the same line (end to end) are not reached.
# Dual-axis: the nearest row in any direction.
# Rows without another row within panelArrayBuff * 2 (20 m) are NaN.
def calculateRowSpacing(gdf, config):
    # config: dict from load_config(), loaded once by the caller
    maxSpacing = config['panelArrayBuff'] * 2 # rows further apart than this are not in the same array
    minParallel = np.cos(np.radians(15))      # rows within 15 degrees of each other are parallel
    linePositions = [-0.35, 0, 0.35]          # where the lines cross the row, as a proportion of its length from the center
    chunkSize = 200000                        # rows processed at once, to limit memory

    # Order by array
    gdf = gdf.sort_values('arrayID')
    rows, arrayIDs, isDual = gdf.geometry.values, gdf['arrayID'].to_numpy(), (gdf['rowMount'] == 'dual_axis').to_numpy()

    # Get the center, length, width, and direction of the long edge of each row, from its minimum rotated rectangle (erroneous rows without an area stay NaN)
    rectangles = shapely.minimum_rotated_rectangle(rows)
    valid = (shapely.get_type_id(rectangles) == 3) & (shapely.get_num_coordinates(rectangles) == 5)
    corners = np.full((len(gdf), 5, 2), np.nan)
    corners[valid] = shapely.get_coordinates(rectangles[valid]).reshape(-1, 5, 2)
    edge1, edge2 = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 1]
    length1, length2 = np.hypot(edge1[:, 0], edge1[:, 1]), np.hypot(edge2[:, 0], edge2[:, 1])
    length, width = np.maximum(length1, length2), np.minimum(length1, length2)
    along = np.where((length1 >= length2)[:, None], edge1, edge2) / length[:, None]
    across = np.column_stack([-along[:, 1], along[:, 0]])
    center = corners[:, :4].mean(axis=1)

    # For each row, keep the smallest gap to another row in the same array. Rows that touch or overlap are not separate rows, so gaps of 0 are ignored.
    tree = shapely.STRtree(rows)
    spacing = np.full(len(gdf), np.inf)
    def keepSmallest(row, other):
        sameArray = (row != other) & (arrayIDs[row] == arrayIDs[other])
        row, other = row[sameArray], other[sameArray]
        gap = shapely.distance(rows[row], rows[other])
        np.minimum.at(spacing, row[gap > 0], gap[gap > 0])

    for start in range(0, len(gdf), chunkSize):
        chunk = np.arange(start, min(start + chunkSize, len(gdf)))

        # Fixed- and single-axis: rows that are parallel, and reached by a line across the row
        fixedOrSingle = chunk[valid[chunk] & ~isDual[chunk]]
        for position in linePositions:
            middle = center[fixedOrSingle] + along[fixedOrSingle] * (length[fixedOrSingle] * position)[:, None]
            reach = across[fixedOrSingle] * (width[fixedOrSingle] / 2 + maxSpacing)[:, None]
            row, other = tree.query(shapely.linestrings(np.stack([middle - reach, middle + reach], axis=1)), predicate='intersects')
            row = fixedOrSingle[row]
            parallel = np.abs((along[row] * along[other]).sum(axis=1)) >= minParallel
            keepSmallest(row[parallel], other[parallel])

        # Dual-axis: rows in any direction
        dual = chunk[isDual[chunk]]
        row, other = tree.query(rows[dual], predicate='dwithin', distance=maxSpacing)
        keepSmallest(dual[row], other)

    # Rows without a neighbor are NaN
    gdf['rowSpace'] = np.where(np.isinf(spacing) | (spacing > maxSpacing), np.nan, spacing)
    return gdf

# Get array mount type from the majority class, or create a mixed class if no majority. Result is fixed_axis, single_axis, dual_axis, or mixed_[unique_classes] if there is not a 90% majority class.
def getArrayMount(group):
    counts = group.value_counts()
    total = counts.sum()
    # Check if any class makes up more than 75% of the total
    if (counts / total).max() > 0.75:
        return counts.idxmax()  # Majority class
    else:
        # If mixed, create the "mixed_" label with sorted unique classes that are only the first letter of each class in the group
        unique_classes = ''.join(sorted({g[0] for g in group.unique()}))
        return f'mixed_{unique_classes}'

# Get array azimuth from panel-row azimuths depdending on mount. Fixed- and dual-axis arrays have an avgAzimuth of the median of rowAzimuth. Single-axis arrays have an avgAzimuth of the median of rowAzimuth IF rowAzimuth is  + 90 degrees. Mixed arrays should be ignored, but have an avearge azimuth of the median of rowAzimuth.
def getArrayAzimuth(group):
    # Get most common mount type in group (fixed_axis, single_axis, dual_axis, mixed_[unique_classes])
    mount_type = getArrayMount(group['rowMount'])
    row_azimuth = group['rowAzimuth']
    if mount_type in ['fixed_axis', 'dual_axis']:
        # Median for fixed and dual-axis
        return np.median(row_azimuth)
    elif mount_type == 'single_axis':
        # If single-axis, azimuths could be east (90 to 120) or west (240 to 270). Separate by east and west, take the median for each, then convert the west average azimuth to the equivalent southfacing east average azimuth, and get the average of the two.
        # For example, if west azimuth average is 260 and east azimuth average if 105, the adjusted west azimuth average would be 90+(270-westAvgAzimuth) = 100. The average azimuth would be (100+105)/2 = 102.5
        east_azimuths = row_azimuth[(row_azimuth >= 90) & (row_azimuth <= 120)]
        west_azimuths = row_azimuth[(row_azimuth >= 240) & (row_azimuth <= 270)]
        east_avg = np.median(east_azimuths)
        west_avg = np.median(west_azimuths)
        west_avg_adj = 90 + (270 - west_avg)
        return np.nanmean([east_avg, west_avg_adj])
    elif mount_type.startswith('mixed'):
        # Median for mixed arrays (ignore NaN)
        return np.median(row_azimuth)
    else:
        return np.median(row_azimuth)
    
# Create a multiple linear regression model between latitude and longitude to predict GCR1 and GCR2 for each mountType and modType
def spatiallyExtrapolateGCR(df):
    '''
    Spatially extrapolate GCR1 and GCR2 values for arrays missing GCR data based on latitude and longitude using 
    logistic regression for fixed-axis mounts and linear regression for single- and dual-axis mounts.
    Mount relationship and bounds are based on [Tonita et al., 2023](https://doi.org/10.1016/j.solener.2023.04.038).
    '''
    # Define logit and inverse logit functions for GCR scaling between bounds a and b for fixed-axis mounts
    EPS = 1e-6  # prevents infs in logit
    def to_logit_gcr(y, a, b, eps=EPS):
        # scale to (0,1) then logit
        p = (y - a) / (b - a)
        p = np.clip(p, eps, 1 - eps)
        return np.log(p / (1 - p))
    def from_logit_gcr(z, a, b):
        # logistic then rescale back to [a,b]
        p = 1 / (1 + np.exp(-z))
        return a + (b - a) * p

    # Define mount GCR extrapolation bounds
    mountBounds = {
        'fixed_axis':  (0.1, 0.8),
        'single_axis': (0.1, 0.7),
        'dual_axis':   (0.2, 0.8),
        'else':        (0.1, 0.8)}

    # Define PV and CSP mod type groups. Everything that is not CSP is PV (c-si, all thin-film types, and unknown), so that every array gets an estimate
    isCSP = {'PV': False, 'CSP': True}

    # Get unique mount types
    mountTypes = df['mount'].unique()

    # Iterate over each mount type -- Select mount data to consdier for spatial extrapolation
    for mountType in mountTypes:
        # Get GCR bounds for the current mount type
        if mountType in mountBounds:
            a, b = mountBounds[mountType]
        else:
            a, b = mountBounds['else']
        
        # Filter data for the current mount type
        # Consider all data if mountType is unknown
        if mountType == 'unknown':
            print("Not all arrays contain a mount type. For these, we will use arrays of all mount types for training and prediction.")
            mountData = df.copy()
        # Else, if mountType contains 'mixed', set mountType to 'mixed' and filter all df rows with mountType containing 'mixed'
        elif 'mixed' in mountType:
            print("Mixed mount type detected. For these, we will use arrays of all mount types for training and prediction.")
            mountData = df[df['mount'].str.contains('mixed')].reset_index(drop=True)
        # Else, filter data for the current mount type (fixed_axis, single_axis, or dual_axis)
        else:
            print(f"Mount type assessed: {mountType}")
            # df rows with mountType and gcr is not null
            mountData = df[(df['mount'] == mountType)].reset_index(drop=True)

        # Iterate over PV and CSP mod type groups
        for modGroup, csp in isCSP.items():
            # Filter data for the current mod type group
            modData = mountData[(mountData['modType'] == 'csp') == csp]

            # Separate into withGCR and withoutGCR subsets (with GCR1 and GCR2)
            # withGCR = modData[modData['numRow'] > 0].reset_index(drop=True)
            # withoutGCR = modData[modData['numRow'] <= 0].reset_index(drop=True)
            withGCR = modData[modData['GCR1'].notna() & modData['GCR2'].notna()].reset_index(drop=True)
            withoutGCR = modData[modData['GCR1'].isna() | modData['GCR2'].isna()].reset_index(drop=True)

            # Train on a broader dataset if there are no GCRs for this mod group: first all arrays of the mount type, then all arrays
            if withGCR.empty and not withoutGCR.empty:
                print(f"- Insufficient data for mount: {mountType}, modGroup: {modGroup}. Using broader dataset.")
                withGCR = mountData.dropna(subset=['GCR1', 'GCR2'])
                if withGCR.empty:
                    withGCR = df.dropna(subset=['GCR1', 'GCR2'])

            # Drop rows with missing latitude, longitude, GCR1, or GCR2
            withGCR = withGCR.dropna(subset=['latitude', 'longitude', 'GCR1', 'GCR2'])
            withoutGCR = withoutGCR.dropna(subset=['latitude', 'longitude'])

            # Proceed if we have training and prediction data
            if not withGCR.empty and not withoutGCR.empty:
                
                # Get training and prediction data
                xTrain = withGCR[['latitude', 'longitude']]
                yTrainGCR1 = withGCR['GCR1']
                yTrainGCR2 = withGCR['GCR2']
                xPredict = withoutGCR[['latitude', 'longitude']]
                
                # If mountType is fixed_axis, use logit transformation for GCR1 and GCR2
                if mountType == 'fixed_axis':
                    # Train regression models for GCR1 and GCR2 with logit transformation
                    zTrain1 = to_logit_gcr(yTrainGCR1.values, a=a, b=b)
                    modelGCR1 = LinearRegression().fit(xTrain, zTrain1)
                    zPred1 = modelGCR1.predict(xPredict)
                    withoutGCR['GCR1'] = from_logit_gcr(zPred1, a=a, b=b)
                    zTrain2 = to_logit_gcr(yTrainGCR2.values, a=a, b=b)
                    modelGCR2 = LinearRegression().fit(xTrain, zTrain2)
                    zPred2 = modelGCR2.predict(xPredict)
                    withoutGCR['GCR2'] = from_logit_gcr(zPred2, a=a, b=b)
                
                # Else, use straight linear regression for other mount types 
                else:
                    # Train regression models for GCR1 and GCR2
                    modelGCR1 = LinearRegression().fit(xTrain, yTrainGCR1)
                    modelGCR2 = LinearRegression().fit(xTrain, yTrainGCR2)
                    withoutGCR['GCR1'] = modelGCR1.predict(xPredict)
                    withoutGCR['GCR2'] = modelGCR2.predict(xPredict)

                    # Enforce mount-specific bounds
                    withoutGCR['GCR1'] = withoutGCR['GCR1'].clip(lower=a, upper=b)
                    withoutGCR['GCR2'] = withoutGCR['GCR2'].clip(lower=a, upper=b)

                # Merge the updated rows back
                df = df.merge(
                    withoutGCR[['arrayID', 'GCR1', 'GCR2']],
                    on='arrayID',
                    how='left',
                    suffixes=('', '_new'))
                df['GCR1'] = df['GCR1_new'].combine_first(df['GCR1'])
                df['GCR2'] = df['GCR2_new'].combine_first(df['GCR2'])
                df = df.drop(columns=['GCR1_new', 'GCR2_new'])

    # As a check, set the max GCR1 and GCR2 values from zero to one
    df['GCR1'] = df['GCR1'].clip(lower=0, upper=1)
    df['GCR2'] = df['GCR2'].clip(lower=0, upper=1)

    # Round GCR1 and GCR2 to four decimal places
    df['GCR1'] = df['GCR1'].round(4)
    df['GCR2'] = df['GCR2'].round(4)

    return df

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ GM-SEUS Plotting Functions

# Create a function to merge raster files in a folder. This function will merge all TIFF files in a folder and reproject the merged raster to the specified CRS
def mergeRaster(folder_path, plotCRS, output_file):
    # Find all TIFF files in the folder
    tiff_files = glob.glob(os.path.join(folder_path, '*.tif'))
    
    # Open and read the TIFF files
    src_files_to_mosaic = []
    for tif_file in tiff_files:
        src = rasterio.open(tif_file)
        src_files_to_mosaic.append(src)
    
    # Merge the TIFF files into a single mosaic
    mosaic, out_trans = merge(src_files_to_mosaic)
    
    # Get metadata of the first file to use for output metadata
    out_meta = src_files_to_mosaic[0].meta.copy()
    
    # Update the metadata with new dimensions, transform, and CRS
    out_meta.update({
        "driver": "GTiff",
        "height": mosaic.shape[1],
        "width": mosaic.shape[2],
        "transform": out_trans,
        "crs": src_files_to_mosaic[0].crs
    })
    
    # Reproject the mosaic to the specified CRS
    dest_crs = plotCRS

    # Calculate the bounding box of the mosaic
    bounds = rasterio.transform.array_bounds(mosaic.shape[1], mosaic.shape[2], out_trans)

    # Calculate the transformation for reprojection
    transform, width, height = calculate_default_transform(
        src_files_to_mosaic[0].crs, dest_crs, mosaic.shape[2], mosaic.shape[1], *bounds)
    
    # Update metadata with the new CRS, width, and height
    out_meta.update({
        'crs': dest_crs,
        'transform': transform,
        'width': width,
        'height': height
    })

    # Create a new raster to save the reprojected data
    with rasterio.open(output_file, "w", **out_meta) as dest:
        # Reproject the mosaic to the destination CRS
        for i in range(1, mosaic.shape[0] + 1):
            reproject(
                source=mosaic[i - 1],
                destination=rasterio.band(dest, i),
                src_transform=out_trans,
                src_crs=src_files_to_mosaic[0].crs,
                dst_transform=transform,
                dst_crs=dest_crs,
                resampling=ResamplingEnum.nearest)

    # Close all open source files
    for src in src_files_to_mosaic:
        src.close()

    print(f"Mosaic created and saved to {output_file}")

# Create a read raster function. This function will read a raster file and reproject it to the specified CRS
def readRaster(raster_path, plotCRS, fromGEE=False):
    # Open the raster file and reproject it to Albers Equal Area
    with rasterio.open(raster_path) as src:
        transform, width, height = rasterio.warp.calculate_default_transform(
            src.crs, plotCRS, src.width, src.height, *src.bounds)
        kwargs = src.meta.copy()
        kwargs.update({
            'crs': plotCRS,
            'transform': transform,
            'width': width,
            'height': height
        })

        # Reproject the raster
        raster = np.zeros((height, width), dtype=rasterio.float32)
        rasterio.warp.reproject(
            source=rasterio.band(src, 1),
            destination=raster,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=transform,
            dst_crs=plotCRS,
            resampling=Resampling.nearest
        )

    return raster, kwargs

# Rasterize the CONUS_union boundary
def create_boundary_mask(geometry, raster_shape, transform):
    """
    Rasterize a geometry to match the raster dimensions.
    """
    boundary_mask = rasterize(
        [(geometry, 1)],  # Geometry to rasterize
        out_shape=raster_shape,  # Match raster dimensions
        transform=transform,  # Match raster transform
        fill=0,  # Background pixels (outside geometry)
        dtype='uint8'
    )
    return boundary_mask

# Create a function to plot a raster image with a scale bar
def convert_tif_to_png_with_scalebar(tif_file, output_png, dpi=600, add_scalebar=False, rgb=True):
    # Load the image using rasterio
    with rasterio.open(tif_file) as src:

        # If the image is RGB, read all bands and stack them, else, read the first band
        if rgb:
            img = src.read([1, 2, 3])  # Read the first three bands (Red, Green, Blue)
            img = np.stack([img[0], img[1], img[2]], axis=-1)  # Stack bands along the last dimension
        else:
            img = src.read(1)
        
        # Normalize pixel values to [0, 1] range for matplotlib
        img = img.astype(float)
        img -= img.min()
        img /= img.max()
    
    # Create a figure and axis to plot the image
    fig, ax = plt.subplots()
    ax.imshow(img)
    ax.axis('off')  # Turn off the axis

    # Add scale bar if required
    if add_scalebar:
        scalebar = ScaleBar(1, units='m', location='lower right')  # Adjust units and location as needed
        ax.add_artist(scalebar)

    # Save the plot as a PNG
    fig.savefig(output_png, dpi=dpi, bbox_inches='tight', pad_inches=0)
    plt.close(fig)

# Example usage to process multiple files
def process_multiple_tif_files(tif_folder, output_folder, dpi=600):
    tif_files = [os.path.join(tif_folder, f) for f in os.listdir(tif_folder) if f.endswith('.tif')]
    output_pngs = [os.path.join(output_folder, f.replace('.tif', '.png')) for f in os.listdir(tif_folder) if f.endswith('.tif')]

    for i, tif_file in enumerate(tif_files):
        # If tif_file contains the string 'trueColor', set rgb=True, else, set rgb=False
        rgbTemp = 'trueColor' in tif_file
        output_png = output_pngs[i]
        convert_tif_to_png_with_scalebar(tif_file, output_png, dpi=dpi, add_scalebar=(i == 0), rgb=rgbTemp)  # Add scale bar to the first file

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ GM-SEUS LULC Module Functions

# Function to map each element in an array to the corresponding GMSEUS class
def mapClass(npArray, schema, className):
    # Ensure schema lookup dictionary for faster mapping
    value_to_class = schema.set_index('Value')[className].to_dict()

    # Convert input array to NumPy array if it's not already
    npArray = np.asarray(npArray, dtype=object)  # Keep object dtype to avoid coercion issues

    # Map values, handling missing entries safely
    return np.array([value_to_class.get(val, np.nan) for val in npArray], dtype=object)

# Function to classify the most commen land use type (mode) based on 5 years of data
def mostCommonLandUse(npArray):
    # Set NaN value
    lulcNaN = np.nan
    # Get the mode of the array, ignoring NaN values. If only one value is present, it will be returned.
    mode = pd.Series(npArray).mode(dropna=True)
    # Drop "nan" and NaN from the mode series
    mode = mode[mode != 'nan']
    mode = mode[mode.notna()]
    # If mode is empty, return NaN
    if mode.empty:
        return lulcNaN
    else:
        return mode[0]

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ Google Earth Engine (GEE) request limits

# Function to check if an error is GEE rejecting a request because too many are running (the request itself is fine, and can be sent again)
def isGeeBusy(error):
    return any(text in str(error) for text in ['Too Many Requests', 'concurrency limit', 'HttpError 429'])

# Function to get the number of parallel GEE requests to use. Run after ee.Initialize.
# GEE does not report Restricted Mode directly, but names it when it rejects a request. So, send 10 trivial requests at once: they are all accepted
# in normal mode (40 allowed), and some are rejected in Restricted Mode. See https://developers.google.com/earth-engine/guides/noncommercial_tiers#restricted_mode
def getGeeWorkers(config):
    import ee
    from concurrent.futures import ThreadPoolExecutor
    def probe(number):
        try:
            ee.Number(number).add(1).getInfo()
            return ''
        except Exception as error:
            return str(error)
    ee.data.setMaxRetries(0) # see rejections instead of retrying them
    try:
        with ThreadPoolExecutor(10) as pool:
            errors = [error for error in pool.map(probe, range(10)) if error]
    finally:
        ee.data.setMaxRetries(5) # GEE default
    otherErrors = [error for error in errors if not isGeeBusy(error)]
    if otherErrors:
        raise RuntimeError(f'GEE check failed: {otherErrors[0]}')
    restricted = any('Restricted Mode' in error for error in errors)
    nWorkers = config['geeWorkersRestricted'] if restricted else config['geeWorkers']
    print(f"GEE project is in {'RESTRICTED' if restricted else 'normal'} mode: using {nWorkers} parallel requests")
    return nWorkers

# Function to run a GEE request, waiting and sending it again while GEE is too busy to accept it. Any other error is raised.
def runGeeRequest(request, maxWaitHours=2):
    import time, random
    start, wait = time.time(), 5
    while True:
        try:
            return request()
        except Exception as error:
            if not isGeeBusy(error) or time.time() - start > maxWaitHours * 3600:
                raise
            time.sleep(wait * random.uniform(0.5, 1.5))
            wait = min(wait * 2, 60)
