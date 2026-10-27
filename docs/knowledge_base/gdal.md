# gdal — local API reference


<a id="https-gdal-org-en-stable-api-python-utilities-html"></a>

## Source: https://gdal.org/en/stable/api/python/utilities.html

# Utilities / Algorithms API[](#utilities-algorithms-api "Link to this heading")

## Raster Utilities[](#raster-utilities "Link to this heading")

osgeo.gdal.AutoCreateWarpedVRT(*src\_ds*, *src\_wkt=None*, *dst\_wkt=None*, *eResampleAlg=GRA\_NearestNeighbour*, *maxerror=0.0*) → [Dataset](raster_api.html#osgeo.gdal.Dataset "osgeo.gdal.Dataset")[](#osgeo.gdal.AutoCreateWarpedVRT "Link to this definition")

osgeo.gdal.BuildVRT(*destName*, *srcDSOrSrcDSTab*, *\*\*kwargs*)[](#osgeo.gdal.BuildVRT "Link to this definition")
:   Build a VRT from a list of datasets.

    Parameters:
    :   * **destName** (*any*) -- Output dataset name.
        * **srcDSOrSrcDSTab** (*any*) -- An array of Dataset objects or filenames, or a Dataset object or a filename.
        * **\*\*kwargs** (*any*) -- options: return of gdal.BuildVRTOptions(), string or array of strings,
          other keywords arguments of gdal.BuildVRTOptions().
          If options is provided as a gdal.BuildVRTOptions() object,
          other keywords are ignored.

osgeo.gdal.BuildVRTOptions(*options=None*, *resolution=None*, *outputBounds=None*, *xRes=None*, *yRes=None*, *targetAlignedPixels=None*, *separate=None*, *bandList=None*, *addAlpha=None*, *resampleAlg=None*, *outputSRS=None*, *allowProjectionDifference=None*, *srcNodata=None*, *VRTNodata=None*, *hideNodata=None*, *nodataMaxMaskThreshold=None*, *strict=False*, *writeAbsolutePath=False*, *pixelFunction=None*, *pixelFunctionArgs=None*, *creationOptions=None*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.BuildVRTOptions "Link to this definition")
:   Create a BuildVRTOptions() object that can be passed to gdal.BuildVRT()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **resolution** (*any*) -- 'highest', 'lowest', 'average', 'user'.
        * **outputBounds** (*any*) -- output bounds as (minX, minY, maxX, maxY) in target SRS.
        * **xRes** (*any*) -- output resolution in target SRS.
        * **yRes** (*any*) -- output resolution in target SRS.
        * **targetAlignedPixels** (*any*) -- whether to force output bounds to be multiple of output resolution.
        * **separate** (*any*) -- whether each source file goes into a separate stacked band in the VRT band.
        * **bandList** (*any*) -- array of band numbers (index start at 1).
        * **addAlpha** (*any*) -- whether to add an alpha mask band to the VRT when the source raster have none.
        * **resampleAlg** (*any*) -- resampling mode.
        * **outputSRS** (*any*) -- assigned output SRS.
        * **allowProjectionDifference** (*any*) -- whether to accept input datasets have not the same projection.
          Note: they will *not* be reprojected.
        * **srcNodata** (*any*) -- source nodata value(s).
        * **VRTNodata** (*any*) -- nodata values at the VRT band level.
        * **hideNodata** (*any*) -- whether to make the VRT band not report the NoData value.
        * **nodataMaxMaskThreshold** (*any*) -- value of the mask band of a source below which the source band values should be replaced by VRTNodata (or 0 if not specified)
        * **strict** (*any*) -- set to True if warnings should be failures
        * **pixelFunction** (*any*) -- a pixel function to use to calculate output pixel values when multiple
          sources overlap. For a list of available pixel functions, see
          [Built-in Pixel Functions](../../drivers/raster/vrt.html#builtin-pixel-functions).
        * **pixelFunctionArgs** (*any*) -- list or dict of pixel function arguments
        * **creationOptions** (*any*) -- list or dict of creation options
        * **writeAbsolutePath** (*any*) -- Enables writing the absolute path of the input datasets. By default, input filenames are written in a relative way with respect to the VRT filename (when possible)
        * **callback** (*any*) -- callback method.
        * **callback\_data** (*any*) -- user data for callback.

osgeo.gdal.ComputeProximity(*srcBand*, *proximityBand*, *options=None*, *callback=0*, *callback\_data=None*) → int[](#osgeo.gdal.ComputeProximity "Link to this definition")

osgeo.gdal.Contour(*destNameOrDestDS*, *srcDS*, *\*\*kwargs*)[](#osgeo.gdal.Contour "Link to this definition")
:   Create contour lines or polygons from raster data.

    Parameters:
    :   * **destNameOrDestDS** (*any*) --

          Output dataset name or object

          If passed as a dataset name, a potentially existing output dataset of
          the same name will be overwritten. To update an existing output dataset,
          it must be passed as a dataset object.
        * **srcDS** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.ContourOptions(), string or array of strings,
          other keywords arguments of gdal.ContourOptions().
          If options is provided as a gdal.ContourOptions() object, other keywords are ignored.

osgeo.gdal.ContourOptions(*options=None*, *format=None*, *band=1*, *elevationName=None*, *minName=None*, *maxName=None*, *with3d=False*, *srcNodata=None*, *offset=None*, *datasetCreationOptions=None*, *layerCreationOptions=None*, *interval=None*, *fixedLevels=None*, *exponentialBase=None*, *layerName='contour'*, *polygonize=False*, *groupTransactions=100000*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.ContourOptions "Link to this definition")
:   Create a ContourOptions() object that can be passed to gdal.Contour()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **format** (*any*) -- output format ("ESRI Shapefile", etc...)
        * **band** (*any*) -- band number to use (default = 1)
        * **elevationName** (*any*) -- name of the attribute in which to put the elevation.
          If not provided no elevation attribute is attached.
          Ignored in polygonal contouring (polygonize) mode.
        * **minName** (*any*) -- name for the attribute in which to put the minimum elevation of contour polygon.
          If not provided no minimum elevation attribute is attached.
          Ignored in default line contouring mode.
        * **maxName** (*any*) -- name for the attribute in which to put the maximum elevation of contour polygon.
          If not provided no maximum elevation attribute is attached.
          Ignored in default line contouring mode.
        * **with3d** (*any*) -- Force production of 3D vectors instead of 2D. Includes elevation at every vertex.
        * **srcNodata** (*any*) -- Input pixel value to treat as "nodata".
        * **offset** (*any*) -- Offset to apply to the elevation values.
        * **datasetCreationOptions** (*any*) -- List or dict of dataset creation options.
        * **layerCreationOptions** (*any*) -- List or dict of layer creation options.
        * **interval** (*any*) -- Elevation interval between contours. Must specify either "interval" or "fixedLevels" or "exponentialBase".
        * **fixedLevels** (*any*) -- Name one or more "fixed levels" to extract. Must specify either "interval" or "fixedLevels" or "exponentialBase".
        * **exponentialBase** (*any*) -- Generate levels on an exponential scale: base ^ k, for k an integer. Must specify either. Must specify either "interval" or "fixedLevels" or "exponentialBase".
        * **layerName** (*any*) -- Name for the output vector layer, defaults to "contour".
        * **polygonize** (*any*) -- Produce polygons instead of lines (default = False).
        * **groupTransactions** (*any*) -- Group n features per transaction (default 100 000). Increase the value for better performance when writing into
          DBMS drivers that have transaction support. n can be set to unlimited to load the data into a single transaction.
          If set to 0, no explicit transaction is done.
        * **callback** (*any*) -- Callback method.
        * **callback\_data** (*any*) -- User data for callback.

osgeo.gdal.ContourGenerate(*srcBand*, *contourInterval*, *contourBase*, *fixedLevelCount*, *useNoData*, *noDataValue*, *dstLayer*, *idField*, *elevField*, *callback=0*, *callback\_data=None*) → int[](#osgeo.gdal.ContourGenerate "Link to this definition")

osgeo.gdal.ContourGenerateEx(*srcBand*, *dstLayer*, *options=None*, *callback=0*, *callback\_data=None*) → int[](#osgeo.gdal.ContourGenerateEx "Link to this definition")

osgeo.gdal.CreatePansharpenedVRT(*pszXML*, *panchroBand*, *nInputSpectralBands*) → [Dataset](raster_api.html#osgeo.gdal.Dataset "osgeo.gdal.Dataset")[](#osgeo.gdal.CreatePansharpenedVRT "Link to this definition")

osgeo.gdal.DEMProcessing(*destName*, *srcDS*, *processing*, *\*\*kwargs*)[](#osgeo.gdal.DEMProcessing "Link to this definition")
:   Apply a DEM processing.

    Parameters:
    :   * **destName** (*any*) -- Output dataset name
        * **srcDS** (*any*) -- a Dataset object or a filename
        * **processing** (*any*) -- one of "hillshade", "slope", "aspect", "color-relief", "TRI", "TPI", "Roughness"
        * **\*\*kwargs** (*any*) -- options: return of gdal.DEMProcessingOptions(), string or array of strings,
          other keywords arguments of gdal.DEMProcessingOptions().
          If options is provided as a gdal.DEMProcessingOptions() object,
          other keywords are ignored.

osgeo.gdal.DEMProcessingOptions(*options=None*, *colorFilename=None*, *format=None*, *creationOptions=None*, *computeEdges=False*, *alg=None*, *band=1*, *zFactor=None*, *scale=None*, *xscale=None*, *yscale=None*, *azimuth=None*, *altitude=None*, *combined=False*, *multiDirectional=False*, *igor=False*, *slopeFormat=None*, *trigonometric=False*, *zeroForFlat=False*, *addAlpha=None*, *colorSelection=None*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.DEMProcessingOptions "Link to this definition")
:   Create a DEMProcessingOptions() object that can be passed to gdal.DEMProcessing()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **colorFilename** (*any*) -- (mandatory for "color-relief") name of file that contains palette definition for the "color-relief" processing.
        * **format** (*any*) -- output format ("GTiff", etc...)
        * **creationOptions** (*any*) -- list or dict of creation options
        * **computeEdges** (*any*) -- whether to compute values at raster edges.
        * **alg** (*any*) -- 'Horn' (default) or 'ZevenbergenThorne' for hillshade, slope or aspect. 'Wilson' (default) or 'Riley' for TRI
        * **band** (*any*) -- source band number to use
        * **zFactor** (*any*) -- (hillshade only) vertical exaggeration used to pre-multiply the elevations.
        * **scale** (*any*) -- ratio of vertical units to horizontal.
        * **xscale** (*any*) -- Ratio of vertical units to horizontal X axis units.
        * **yscale** (*any*) -- Ratio of vertical units to horizontal Y axis units.
        * **azimuth** (*any*) -- (hillshade only) azimuth of the light, in degrees. 0 if it comes from the top of the raster, 90 from the east, ... The default value, 315, should rarely be changed as it is the value generally used to generate shaded maps.
        * **altitude** (*any*) -- (hillshade only) altitude of the light, in degrees. 90 if the light comes from above the DEM, 0 if it is raking light.
        * **combined** (*any*) -- (hillshade only) whether to compute combined shading, a combination of slope and oblique shading. Only one of combined, multiDirectional and igor can be specified.
        * **multiDirectional** (*any*) -- (hillshade only) whether to compute multi-directional shading. Only one of combined, multiDirectional and igor can be specified.
        * **igor** (*any*) -- (hillshade only) whether to use Igor's hillshading from Maperitive. Only one of combined, multiDirectional and igor can be specified.
        * **slopeFormat** (*any*) -- (slope only) "degree" or "percent".
        * **trigonometric** (*any*) -- (aspect only) whether to return trigonometric angle instead of azimuth. Thus 0deg means East, 90deg North, 180deg West, 270deg South.
        * **zeroForFlat** (*any*) -- (aspect only) whether to return 0 for flat areas with slope=0, instead of -9999.
        * **addAlpha** (*any*) -- adds an alpha band to the output file (only for processing = 'color-relief')
        * **colorSelection** (*any*) -- (color-relief only) Determines how color entries are selected from an input value. Can be "nearest\_color\_entry", "exact\_color\_entry" or "linear\_interpolation". Defaults to "linear\_interpolation"
        * **callback** (*any*) -- callback method
        * **callback\_data** (*any*) -- user data for callback

osgeo.gdal.Footprint(*destNameOrDestDS*, *srcDS*, *\*\*kwargs*)[](#osgeo.gdal.Footprint "Link to this definition")
:   Compute the footprint of a raster

    Parameters:
    :   * **destNameOrDestDS** (*any*) --

          Output dataset name or object

          If passed as a dataset name, a potentially existing output dataset of
          the same name will be overwritten. To update an existing output dataset,
          it must be passed as a dataset object.
        * **srcDS** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.FootprintOptions(), string or array of strings,
          other keywords arguments of gdal.FootprintOptions()
          If options is provided as a gdal.FootprintOptions() object, other keywords are ignored.

    Examples

    1. Special mode to get deserialized GeoJSON (in EPSG:4326 if dstSRS not specified):

    ```
    >>> deserialized_geojson = gdal.Footprint(None, src_ds, format="GeoJSON")
    ```

    2. Special mode to get WKT:

    ```
    >>> wkt = gdal.Footprint(None, src_ds, format="WKT")
    ```

    3. Get result in a GeoPackage

    ```
    >>> gdal.Footprint("out.gpkg", src_ds, format="GPKG")
    <osgeo.gdal.Dataset; proxy of <Swig Object of type 'GDALDatasetShadow *' at 0x...> >
    ```

osgeo.gdal.FootprintOptions(*options=None*, *format=None*, *bands=None*, *combineBands=None*, *srcNodata=None*, *ovr=None*, *targetCoordinateSystem=None*, *dstSRS=None*, *splitPolys=None*, *convexHull=None*, *densify=None*, *simplify=None*, *maxPoints=None*, *minRingArea=None*, *layerName=None*, *locationFieldName='location'*, *writeAbsolutePath=False*, *layerCreationOptions=None*, *datasetCreationOptions=None*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.FootprintOptions "Link to this definition")
:   Create a FootprintOptions() object that can be passed to gdal.Footprint()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **format** (*any*) -- output format ("GeoJSON", etc...)
        * **bands** (*any*) -- list of output bands to burn values into
        * **combineBands** (*any*) -- how to combine bands: "union" (default) or "intersection"
        * **srcNodata** (*any*) -- source nodata value(s).
        * **ovr** (*any*) -- overview index.
        * **targetCoordinateSystem** (*any*) -- "pixel" or "georef"
        * **dstSRS** (*any*) -- output SRS
        * **datasetCreationOptions** (*any*) -- list or dict of dataset creation options
        * **layerCreationOptions** (*any*) -- list or dict of layer creation options
        * **splitPolys** (*any*) -- whether to split multipolygons as several polygons
        * **convexHull** (*any*) -- whether to compute the convex hull of polygons/multipolygons
        * **densify** (*any*) -- tolerance value for polygon densification
        * **simplify** (*any*) -- tolerance value for polygon simplification
        * **maxPoints** (*any*) -- maximum number of points (100 by default, "unlimited" for unlimited)
        * **minRingArea** (*any*) -- Minimum value for the area of a ring The unit of the area is in square pixels if targetCoordinateSystem equals "pixel", or otherwise in georeferenced units of the target vector dataset. This option is applied after the reprojection implied by dstSRS
        * **locationFieldName** (*any*) -- Specifies the name of the field in the resulting vector dataset where the path of the input dataset will be stored. The default field name is "location". Can be set to None to disable creation of such field.
        * **writeAbsolutePath** (*any*) -- Enables writing the absolute path of the input dataset. By default, the filename is written in the location field exactly as the dataset name.
        * **layerName** (*any*) -- output layer name
        * **callback** (*any*) -- callback method
        * **callback\_data** (*any*) -- user data for callback

osgeo.gdal.FillNodata(*targetBand*, *maskBand*, *maxSearchDist*, *smoothingIterations*, *options=None*, *callback=0*, *callback\_data=None*) → int[](#osgeo.gdal.FillNodata "Link to this definition")
:   Fill selected raster regions by interpolation from the edges.

    This algorithm will interpolate values for all designated
    nodata pixels (marked by zeros in `maskBand`). For each pixel
    a four direction conic search is done to find values to interpolate
    from (using inverse distance weighting by default). Once all values are
    interpolated, zero or more smoothing iterations (3x3 average
    filters on interpolated pixels) are applied to smooth out
    artifacts.

    This algorithm is generally suitable for interpolating missing
    regions of fairly continuously varying rasters (such as elevation
    models for instance). It is also suitable for filling small holes
    and cracks in more irregularly varying images (like airphotos). It
    is generally not so great for interpolating a raster from sparse
    point data. See [`Grid()`](#osgeo.gdal.Grid "osgeo.gdal.Grid") for that case.

    See [`GDALFillNodata()`](../gdal_alg.html#_CPPv414GDALFillNodata15GDALRasterBandH15GDALRasterBandHdiiPPc16GDALProgressFuncPv "GDALFillNodata").

    Parameters:
    :   * **targetBand** ([*Band*](raster_api.html#osgeo.gdal.Band "osgeo.gdal.Band")) -- Band containing values to fill. Will be modified in-place.
        * **maskBand** ([*Band*](raster_api.html#osgeo.gdal.Band "osgeo.gdal.Band")) -- Mask band with a value of 0 indicating values that should be filled.
          If not specified, the mask band associated with `targetBand` will be used.
        * **maxSearchDist** (*float*) -- the maximum number of pixels to search in all directions to find values to interpolate from.
        * **smoothingIterations** (*int*) -- the number of 3x3 smoothing filter passes to run (0 or more)
        * **options** (*dict* *or* *list**,* *optional*) -- A dict or list of name=value options. Available options are
          described in [`GDALFillNodata()`](../gdal_alg.html#_CPPv414GDALFillNodata15GDALRasterBandH15GDALRasterBandHdiiPPc16GDALProgressFuncPv "GDALFillNodata").
        * **callback** (*callable**,* *optional*) -- A progress callback function
        * **callback\_data** (*any**,* *optional*) -- Optional data to be passed to callback function

    Returns:
    :   `CE_None` on success or `CE_Failure` on failure.

    Return type:
    :   int

    Examples

    ```
    >>> import numpy as np
    >>> data = np.array([[1, 2], [9, 9], [9, 9], [3, 4]], dtype=np.float32)
    >>> ds = gdal.GetDriverByName('MEM').Create('', 2, 4, eType=gdal.GDT_Float32)
    >>> ds.WriteArray(data)
    0
    >>> mask = data != 9  # replace pixels with value = 9
    >>> mask_ds = gdal.GetDriverByName('MEM').Create('', 2, 4, eType=gdal.GDT_Byte)
    >>> mask_ds.WriteArray(mask)
    0
    >>> gdal.FillNodata(ds.GetRasterBand(1), mask_ds.GetRasterBand(1), 5, 0)
    0
    >>> ds.ReadAsArray()
    array([[1.       , 2.       ],
           [2.1485982, 2.6666667],
           [2.721169 , 3.3333333],
           [3.       , 4.       ]], dtype=float32)
    >>> gdal.FillNodata(ds.GetRasterBand(1), mask_ds.GetRasterBand(1), 5, 0, {'INTERPOLATION':'NEAREST'})
    0
    >>> ds.ReadAsArray()
    array([[1., 2.],
           [1., 2.],
           [3., 4.],
           [3., 4.]], dtype=float32)
    ```

osgeo.gdal.Grid(*destName*, *srcDS*, *\*\*kwargs*)[](#osgeo.gdal.Grid "Link to this definition")
:   Create raster from the scattered data.

    Parameters:
    :   * **destName** (*any*) -- Output dataset name
        * **srcDS** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.GridOptions(), string or array of strings,
          other keywords arguments of gdal.GridOptions()
          If options is provided as a gdal.GridOptions() object, other keywords are ignored.

osgeo.gdal.GridOptions(*options=None*, *format=None*, *outputType=0*, *width=0*, *height=0*, *creationOptions=None*, *outputBounds=None*, *outputSRS=None*, *noData=None*, *algorithm=None*, *layers=None*, *SQLStatement=None*, *where=None*, *spatFilter=None*, *zfield=None*, *z\_increase=None*, *z\_multiply=None*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.GridOptions "Link to this definition")
:   Create a GridOptions() object that can be passed to gdal.Grid()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **format** (*any*) -- output format ("GTiff", etc...)
        * **outputType** (*any*) -- output type (gdalconst.GDT\_Byte, etc...)
        * **width** (*any*) -- width of the output raster in pixel
        * **height** (*any*) -- height of the output raster in pixel
        * **creationOptions** (*any*) -- list or dict of creation options
        * **outputBounds** (*any*) -- assigned output bounds:
          [ulx, uly, lrx, lry]
        * **outputSRS** (*any*) -- assigned output SRS
        * **noData** (*any*) -- nodata value
        * **algorithm** (*any*) -- e.g "invdist:power=2.0:smoothing=0.0:radius1=0.0:radius2=0.0:angle=0.0:max\_points=0:min\_points=0:nodata=0.0"
        * **layers** (*any*) -- list of layers to convert
        * **SQLStatement** (*any*) -- SQL statement to apply to the source dataset
        * **where** (*any*) -- WHERE clause to apply to source layer(s)
        * **spatFilter** (*any*) -- spatial filter as (minX, minY, maxX, maxY) bounding box
        * **zfield** (*any*) -- Identifies an attribute field on the features to be used to get a Z value from.
          This value overrides Z value read from feature geometry record.
        * **z\_increase** (*any*) -- Addition to the attribute field on the features to be used to get a Z value from.
          The addition should be the same unit as Z value. The result value will be
          Z value + Z increase value. The default value is 0.
        * **z\_multiply** (*any*) -- Multiplication ratio for Z field. This can be used for shift from e.g. foot to meters
          or from elevation to deep. The result value will be
          (Z value + Z increase value) \* Z multiply value. The default value is 1.
        * **callback** (*any*) -- callback method
        * **callback\_data** (*any*) -- user data for callback

osgeo.gdal.Info(*ds*, *\*\*kwargs*)[](#osgeo.gdal.Info "Link to this definition")
:   Return information on a raster dataset.

    Parameters:
    :   * **ds** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.InfoOptions(), string or array of strings
          other keywords arguments of gdal.InfoOptions().
          If options is provided as a gdal.InfoOptions() object, other keywords are ignored.

osgeo.gdal.InfoOptions(*options=None*, *format='text'*, *deserialize=True*, *computeMinMax=False*, *reportHistograms=False*, *reportProj4=False*, *stats=False*, *approxStats=False*, *computeChecksum=False*, *showGCPs=True*, *showMetadata=True*, *showRAT=True*, *showColorTable=True*, *showNodata=True*, *showMask=True*, *listMDD=False*, *showFileList=True*, *allMetadata=False*, *extraMDDomains=None*, *wktFormat=None*)[](#osgeo.gdal.InfoOptions "Link to this definition")
:   Create a InfoOptions() object that can be passed to gdal.Info()
    options can be an array of strings, a string or let empty and filled from other keywords.

osgeo.gdal.Nearblack(*destNameOrDestDS*, *srcDS*, *\*\*kwargs*)[](#osgeo.gdal.Nearblack "Link to this definition")
:   Convert nearly black/white borders to exact value.

    Parameters:
    :   * **destNameOrDestDS** (*any*) --

          Output dataset name or object

          If passed as a dataset name, a potentially existing output dataset of
          the same name will be overwritten. To update an existing output dataset,
          it must be passed as a dataset object.
        * **srcDS** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.NearblackOptions(), string or array of strings,
          other keywords arguments of gdal.NearblackOptions().
          If options is provided as a gdal.NearblackOptions() object, other keywords are ignored.

osgeo.gdal.NearblackOptions(*options=None*, *format=None*, *creationOptions=None*, *white=False*, *colors=None*, *maxNonBlack=None*, *nearDist=None*, *setAlpha=False*, *setMask=False*, *alg=None*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.NearblackOptions "Link to this definition")
:   Create a NearblackOptions() object that can be passed to gdal.Nearblack()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **format** (*any*) -- output format ("GTiff", etc...)
        * **creationOptions** (*any*) -- list or dict of creation options
        * **white** (*any*) -- whether to search for nearly white (255) pixels instead of nearly black pixels.
        * **colors** (*any*) -- list of colors to search for, e.g. ((0,0,0),(255,255,255)). The pixels that are considered as the collar are set to 0
        * **maxNonBlack** (*any*) -- number of non-black (or other searched colors specified with white / colors) pixels that can be encountered before the giving up search inwards. Defaults to 2.
        * **nearDist** (*any*) -- select how far from black, white or custom colors the pixel values can be and still considered near black, white or custom color. Defaults to 15.
        * **setAlpha** (*any*) -- adds an alpha band to the output file.
        * **setMask** (*any*) -- adds a mask band to the output file.
        * **alg** (*any*) -- "twopasses" (default), or "floodfill"
        * **callback** (*any*) -- callback method
        * **callback\_data** (*any*) -- user data for callback

osgeo.gdal.Polygonize(*srcBand*, *maskBand*, *outLayer*, *iPixValField*, *options=None*, *callback=0*, *callback\_data=None*) → int[](#osgeo.gdal.Polygonize "Link to this definition")

osgeo.gdal.Rasterize(*destNameOrDestDS*, *srcDS*, *\*\*kwargs*)[](#osgeo.gdal.Rasterize "Link to this definition")
:   Burns vector geometries into a raster

    Parameters:
    :   * **destNameOrDestDS** (*any*) --

          Output dataset name or object.

          If passed as a dataset name, a potentially existing output dataset of
          the same name will be overwritten. To update an existing output dataset,
          it must be passed as a dataset object.
        * **srcDS** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.RasterizeOptions(), string or array of strings,
          other keywords arguments of gdal.RasterizeOptions()
          If options is provided as a gdal.RasterizeOptions() object, other keywords are ignored.

osgeo.gdal.RasterizeOptions(*options=None*, *format=None*, *outputType=0*, *creationOptions=None*, *noData=None*, *initValues=None*, *outputBounds=None*, *outputSRS=None*, *transformerOptions=None*, *width=None*, *height=None*, *xRes=None*, *yRes=None*, *targetAlignedPixels=False*, *bands=None*, *inverse=False*, *allTouched=False*, *burnValues=None*, *attribute=None*, *useZ=False*, *layers=None*, *SQLStatement=None*, *SQLDialect=None*, *where=None*, *optim=None*, *add=None*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.RasterizeOptions "Link to this definition")
:   Create a RasterizeOptions() object that can be passed to gdal.Rasterize()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **format** (*any*) -- output format ("GTiff", etc...)
        * **outputType** (*any*) -- output type (gdalconst.GDT\_Byte, etc...)
        * **creationOptions** (*any*) -- list or dict of creation options
        * **outputBounds** (*any*) -- assigned output bounds : any
          [minx, miny, maxx, maxy]
        * **outputSRS** (*any*) -- assigned output SRS
        * **transformerOptions** (*any*) -- list or dict of transformer options
        * **width** (*any*) -- width of the output raster in pixel
        * **height** (*any*) -- height of the output raster in pixel
        * **xRes** (*any*) -- output resolution in target SRS
        * **yRes** (*any*) -- output resolution in target SRS
        * **targetAlignedPixels** (*any*) -- whether to force output bounds to be multiple of output resolution
        * **noData** (*any*) -- nodata value
        * **initValues** (*any*) --

          Value or list of values to pre-initialize the output image bands with.
          :   However, it is not marked as the nodata value in the output file.
              :   If only one value is given, the same value is used in all the bands.
        * **bands** (*any*) -- list of output bands to burn values into
        * **inverse** (*any*) -- whether to invert rasterization, i.e. burn the fixed burn value, or the
          burn value associated with the first feature into all parts of the image
          not inside the provided a polygon.
        * **allTouched** (*any*) -- whether to enable the ALL\_TOUCHED rasterization option so that all pixels
          touched by lines or polygons will be updated, not just those on the line
          render path, or whose center point is within the polygon.
        * **burnValues** (*any*) -- list of fixed values to burn into each band for all objects.
          Exclusive with attribute.
        * **attribute** (*any*) -- identifies an attribute field on the features to be used for a burn-in value.
          The value will be burned into all output bands. Exclusive with burnValues.
        * **useZ** (*any*) -- whether to indicate that a burn value should be extracted from the "Z" values
          of the feature. These values are added to the burn value given by burnValues
          or attribute if provided. As of now, only points and lines are drawn in 3D.
        * **layers** (*any*) -- list of layers from the datasource that will be used for input features.
        * **SQLStatement** (*any*) -- SQL statement to apply to the source dataset
        * **SQLDialect** (*any*) -- SQL dialect ('OGRSQL', 'SQLITE', ...)
        * **where** (*any*) -- WHERE clause to apply to source layer(s)
        * **optim** (*any*) -- optimization mode ('RASTER', 'VECTOR')
        * **add** (*any*) -- set to True to use additive mode instead of replace when burning values
        * **callback** (*any*) -- callback method
        * **callback\_data** (*any*) -- user data for callback

osgeo.gdal.RasterizeLayer(*dataset*, *bands*, *layer*, *pfnTransformer=None*, *pTransformArg=None*, *burn\_values=0*, *options=None*, *callback=0*, *callback\_data=None*) → int[](#osgeo.gdal.RasterizeLayer "Link to this definition")

osgeo.gdal.SieveFilter(*srcBand*, *maskBand*, *dstBand*, *threshold*, *connectedness=4*, *options=None*, *callback=0*, *callback\_data=None*) → int[](#osgeo.gdal.SieveFilter "Link to this definition")

osgeo.gdal.SuggestedWarpOutput(*\*args*)[](#osgeo.gdal.SuggestedWarpOutput "Link to this definition")
:   Suggest output dataset size and extent.

    SuggestedWarpOutput(src: Dataset, transformer: Transformer) -> SuggestedWarpOutputRes
    SuggestedWarpOutput(src: Dataset, options: list[str]) -> SuggestedWarpOutputRes

    This function is used to suggest the size, and georeferenced extents
    appropriate given the indicated transformation and input file. It walks
    the edges of the input file (approximately 20 sample points along each
    edge) transforming into output coordinates in order to get an extents box.

    Then a resolution is computed with the intent that the length of the
    distance from the top left corner of the output imagery to the bottom right
    corner would represent the same number of pixels as in the source image.
    Note that if the image is somewhat rotated the diagonal taken isn't of the
    whole output bounding rectangle, but instead of the locations where the
    top/left and bottom/right corners transform. The output pixel size is
    always square. This is intended to approximately preserve the resolution
    of the input data in the output file.

    There are 2 forms of this method:

    * one that takes the output of gdal.Transformer(src, dst, options) as the second argument.
      The src argument of the gdal.Transformer() call should nominally be the src
      argument passed to this function.
      The dst argument of the gdal.Transformer() call should nominally be None
      The third argument of the gdal.Transformer() call should be a list of strings,
      that are transforming options accepted by
      [`GDALCreateGenImgProjTransformer2()`](../gdal_alg.html#_CPPv432GDALCreateGenImgProjTransformer212GDALDatasetH12GDALDatasetH12CSLConstList "GDALCreateGenImgProjTransformer2") (e.g `DST_SRS`)
    * one that takes a list of strings as the second argument. Those strings
      are the transforming options accepted by
      [`GDALCreateGenImgProjTransformer2()`](../gdal_alg.html#_CPPv432GDALCreateGenImgProjTransformer212GDALDatasetH12GDALDatasetH12CSLConstList "GDALCreateGenImgProjTransformer2") (e.g `DST_SRS`)

    Parameters:
    :   * **src** ([*Dataset*](raster_api.html#osgeo.gdal.Dataset "osgeo.gdal.Dataset")) -- Source dataset
        * **transformer** (*Transformer*) -- The return value of gdal.Transformer(src, None, options)
          (exclusive with below options parameter)
        * **options** (*list**[**str**]*) -- List of strings that are the transforming options accepted by
          [`GDALCreateGenImgProjTransformer2()`](../gdal_alg.html#_CPPv432GDALCreateGenImgProjTransformer212GDALDatasetH12GDALDatasetH12CSLConstList "GDALCreateGenImgProjTransformer2") (e.g `DST_SRS`)
          (exclusive with above transformer parameter)

    Returns:
    :   An instance of the SuggestedWarpOutputRes class with the following members:

        * `width` (int): Number of pixels in width of the output dataset.
        * `height` (int): Number of pixels in height of the output dataset.
        * `xmin` (float): Minimum value of the georeferenced X coordinates.
        * `ymin` (float): Minimum value of the georeferenced Y coordinates.
        * `xmax` (float): Maximum value of the georeferenced X coordinates.
        * `ymax` (float): Maximum value of the georeferenced Y coordinates.
        * `geotransform` (tuple of 6 floats): Affine geotransformation matrix.

    Return type:
    :   [SuggestedWarpOutputRes](osgeo.gdal.html#osgeo.gdal.SuggestedWarpOutputRes "osgeo.gdal.SuggestedWarpOutputRes")

    Examples

    ```
    >>> ds = gdal.Open("byte.tif")
    >>> res = gdal.SuggestedWarpOutput(ds, ["DST_SRS=EPSG:4326"])
    >>> print(res.width, res.height, res.xmin, res.ymin, res.xmax, res.ymax, res.geotransform)
        22 18 -117.642 33.891 -117.629 33.902 (-117.642, 0.000598, 0.0, 33.902, 0.0, -0.000598)
    ```

osgeo.gdal.TileIndex(*destName*, *srcFilenames*, *\*\*kwargs*)[](#osgeo.gdal.TileIndex "Link to this definition")
:   Build a tileindex from a list of datasets.

    Parameters:
    :   * **destName** (*any*) -- Output dataset name.
        * **srcFilenames** (*any*) -- An array of filenames.
        * **\*\*kwargs** (*any*) -- options: return of gdal.TileIndexOptions(), string or array of strings,
          other keywords arguments of gdal.TileIndexOptions().
          If options is provided as a gdal.TileIndexOptions() object,
          other keywords are ignored.

osgeo.gdal.TileIndexOptions(*options=None*, *overwrite=None*, *recursive=None*, *filenameFilter=None*, *minPixelSize=None*, *maxPixelSize=None*, *format=None*, *layerName=None*, *layerCreationOptions=None*, *locationFieldName='location'*, *outputSRS=None*, *writeAbsolutePath=None*, *skipDifferentProjection=None*, *gtiFilename=None*, *xRes=None*, *yRes=None*, *outputBounds=None*, *colorInterpretation=None*, *noData=None*, *bandCount=None*, *mask=None*, *metadataOptions=None*, *fetchMD=None*)[](#osgeo.gdal.TileIndexOptions "Link to this definition")
:   Create a TileIndexOptions() object that can be passed to gdal.TileIndex()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **overwrite** (*any*) -- Whether to overwrite the existing tile index
        * **recursive** (*any*) -- Whether directories specified in source filenames should be explored recursively
        * **filenameFilter** (*any*) -- Pattern that the filenames contained in directories pointed by <file\_or\_dir> should follow. '\*' and '?' wildcard can be used. String or list of strings.
        * **minPixelSize** (*any*) -- Minimum pixel size in term of geospatial extent per pixel (resolution) that a raster should have to be selected.
        * **maxPixelSize** (*any*) -- Maximum pixel size in term of geospatial extent per pixel (resolution) that a raster should have to be selected.
        * **format** (*any*) -- output format ("ESRI Shapefile", "GPKG", etc...)
        * **layerName** (*any*) -- output layer name
        * **layerCreationOptions** (*any*) -- list or dict of layer creation options
        * **locationFieldName** (*any*) -- Specifies the name of the field in the resulting vector dataset where the path of the input dataset will be stored. The default field name is "location". Can be set to None to disable creation of such field.
        * **outputSRS** (*any*) -- assigned output SRS
        * **writeAbsolutePath** (*any*) -- Enables writing the absolute path of the input dataset. By default, the filename is written in the location field exactly as the dataset name.
        * **skipDifferentProjection** (*any*) -- Whether to skip sources that have a different SRS
        * **gtiFilename** (*any*) -- Filename of the GDAL XML Tile Index file
        * **xRes** (*any*) -- output horizontal resolution
        * **yRes** (*any*) -- output vertical resolution
        * **outputBounds** (*any*) -- output bounds as [minx, miny, maxx, maxy]
        * **colorInterpretation** (*any*) -- Tile color interpretation, as a single value or a list, of the following values ("red", "green", "blue", "alpha", "grey", "undefined", etc.) or their GCI\_xxxx symbolic names
        * **noData** (*any*) -- tile nodata value, as a single value or a list
        * **bandCount** (*any*) -- number of band of tiles in the index
        * **mask** (*any*) -- whether tiles have a band mask
        * **metadataOptions** (*any*) -- list or dict of metadata options
        * **fetchMD** (*any*) -- Fetch a metadata item from the raster tile and write it as a field in the
          tile index.
          Tuple (raster metadata item name, target field name, target field type), or list of such tuples, with target field type in "String", "Integer", "Integer64", "Real", "Date", "DateTime";

osgeo.gdal.Translate(*destName*, *srcDS*, *\*\*kwargs*)[](#osgeo.gdal.Translate "Link to this definition")
:   Convert a dataset.

    Parameters:
    :   * **destName** (*str*) -- Output dataset name
        * **srcDS** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.TranslateOptions(), string or array of strings
          other keywords arguments of gdal.TranslateOptions().
          If options is provided as a gdal.TranslateOptions() object, other keywords are ignored.

osgeo.gdal.TranslateOptions(*options=None*, *format=None*, *outputType=0*, *bandList=None*, *maskBand=None*, *width=0*, *height=0*, *widthPct=0.0*, *heightPct=0.0*, *xRes=0.0*, *yRes=0.0*, *creationOptions=None*, *srcWin=None*, *projWin=None*, *projWinSRS=None*, *strict=False*, *unscale=False*, *scaleParams=None*, *exponents=None*, *outputBounds=None*, *outputGeotransform=None*, *metadataOptions=None*, *outputSRS=None*, *nogcp=False*, *GCPs=None*, *noData=None*, *rgbExpand=None*, *stats=False*, *rat=True*, *xmp=True*, *resampleAlg=None*, *overviewLevel='AUTO'*, *colorInterpretation=None*, *callback=None*, *callback\_data=None*, *domainMetadataOptions=None*, *errorIfWindowOutsideSource=False*)[](#osgeo.gdal.TranslateOptions "Link to this definition")
:   Create a TranslateOptions() object that can be passed to gdal.Translate()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **format** (*str*) -- output format ("GTiff", etc...)
        * **outputType** (*any*) -- output type (gdalconst.GDT\_Byte, etc...)
        * **bandList** (*any*) -- array of band numbers (index start at 1)
        * **maskBand** (*any*) -- mask band to generate or not ("none", "auto", "mask", 1, ...)
        * **width** (*int*) -- width of the output raster in pixel
        * **height** (*int*) -- height of the output raster in pixel
        * **widthPct** (*any*) -- width of the output raster in percentage (100 = original width)
        * **heightPct** (*any*) -- height of the output raster in percentage (100 = original height)
        * **xRes** (*int*) -- output horizontal resolution
        * **yRes** (*int*) -- output vertical resolution
        * **creationOptions** (*list* *or* *dict*) -- list or dict of creation options
        * **srcWin** (*any*) -- subwindow in pixels to extract: [left\_x, top\_y, width, height]
        * **projWin** (*any*) -- subwindow in projected coordinates to extract: [ulx, uly, lrx, lry]
        * **projWinSRS** (*any*) -- SRS in which projWin is expressed
        * **strict** (*any*) -- strict mode
        * **unscale** (*any*) -- unscale values with scale and offset metadata
        * **scaleParams** (*any*) -- list of scale parameters, each of the form [src\_min,src\_max] or [src\_min,src\_max,dst\_min,dst\_max]
        * **exponents** (*any*) -- list of exponentiation parameters
        * **outputBounds** (*any*) -- assigned output bounds: [ulx, uly, lrx, lry]
        * **outputGeotransform** (*any*) -- assigned geotransform matrix (array of 6 values) (mutually exclusive with outputBounds)
        * **metadataOptions** (*any*) -- list or dict of metadata options
        * **outputSRS** (*any*) -- assigned output SRS
        * **nogcp** (*any*) -- ignore GCP in the raster
        * **GCPs** (*any*) -- list of GCPs
        * **noData** (*any*) -- nodata value (or "none" to unset it)
        * **rgbExpand** (*any*) -- Color palette expansion mode: "gray", "rgb", "rgba"
        * **stats** (*any*) -- whether to calculate statistics
        * **rat** (*any*) -- whether to write source RAT
        * **xmp** (*any*) -- whether to copy XMP metadata
        * **resampleAlg** (*any*) -- resampling mode
        * **overviewLevel** (*any*) -- To specify which overview level of source files must be used
        * **colorInterpretation** (*any*) -- Band color interpretation, as a single value or a list, of the following values ("red", "green", "blue", "alpha", "grey", "undefined", etc.) or their GCI\_xxxx symbolic names
        * **callback** (*any*) -- callback method
        * **callback\_data** (*any*) -- user data for callback
        * **domainMetadataOptions** (*any*) -- list or dict of domain-specific metadata options
        * **errorIfWindowOutsideSource** (*{True**,* *False**,* *"partially"**,* *"completely"}**,* *default=True*) -- raise an error if the requested window is partially or completely outside the source dataset. ("True" is a synonym for "partially"). This corresponds to the `-epo` and `-eco` options of `gdal_translate`.

osgeo.gdal.ViewshedGenerate(*srcBand*, *driverName*, *targetRasterName*, *creationOptions*, *observerX*, *observerY*, *observerHeight*, *targetHeight*, *visibleVal*, *invisibleVal*, *outOfRangeVal*, *noDataVal*, *dfCurvCoeff*, *mode*, *maxDistance*, *callback=0*, *callback\_data=None*, *heightMode=GVOT\_NORMAL*, *options=None*) → [Dataset](raster_api.html#osgeo.gdal.Dataset "osgeo.gdal.Dataset")[](#osgeo.gdal.ViewshedGenerate "Link to this definition")

osgeo.gdal.Warp(*destNameOrDestDS*, *srcDSOrSrcDSTab*, *\*\*kwargs*)[](#osgeo.gdal.Warp "Link to this definition")
:   Warp one or several datasets.

    Parameters:
    :   * **destNameOrDestDS** (*any*) --

          Output dataset name or object.

          If passed as a dataset name, a potentially existing output dataset of
          the same name will be overwritten. To update an existing output dataset,
          it must be passed as a dataset object.
        * **srcDSOrSrcDSTab** (*any*) -- an array of Dataset objects or filenames, or a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.WarpOptions(), string or array of strings,
          other keywords arguments of gdal.WarpOptions().
          If options is provided as a gdal.WarpOptions() object, other keywords are ignored.

osgeo.gdal.WarpOptions(*options=None*, *format=None*, *srcBands=None*, *dstBands=None*, *outputBounds=None*, *outputBoundsSRS=None*, *xRes=None*, *yRes=None*, *targetAlignedPixels=False*, *width=0*, *height=0*, *srcSRS=None*, *dstSRS=None*, *coordinateOperation=None*, *srcAlpha=None*, *dstAlpha=False*, *warpOptions=None*, *errorThreshold=None*, *warpMemoryLimit=None*, *creationOptions=None*, *outputType=0*, *workingType=0*, *resampleAlg=None*, *srcNodata=None*, *dstNodata=None*, *multithread=False*, *tps=False*, *rpc=False*, *geoloc=False*, *polynomialOrder=None*, *transformerOptions=None*, *cutlineDSName=None*, *cutlineWKT=None*, *cutlineSRS=None*, *cutlineLayer=None*, *cutlineWhere=None*, *cutlineSQL=None*, *cutlineBlend=None*, *cropToCutline=False*, *copyMetadata=True*, *metadataConflictValue=None*, *setColorInterpretation=False*, *overviewLevel='AUTO'*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.WarpOptions "Link to this definition")
:   Create a WarpOptions() object that can be passed to gdal.Warp()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **format** (*str*) -- output format ("GTiff", etc...)
        * **srcBands** (*any*) -- list of source band numbers (between 1 and the number of input bands)
        * **dstBands** (*any*) -- list of output band numbers
        * **outputBounds** (*any*) -- output bounds as (minX, minY, maxX, maxY) in target SRS
        * **outputBoundsSRS** (*any*) -- SRS in which output bounds are expressed, in the case they are not expressed in dstSRS
        * **xRes** (*any*) -- output resolution in target SRS
        * **yRes** (*any*) -- output resolution in target SRS
        * **targetAlignedPixels** (*any*) -- whether to force output bounds to be multiple of output resolution
        * **width** (*int*) -- width of the output raster in pixel
        * **height** (*int*) -- height of the output raster in pixel
        * **srcSRS** (*any*) -- source SRS
        * **dstSRS** (*any*) -- output SRS
        * **coordinateOperation** (*any*) -- coordinate operation as a PROJ string or WKT string
        * **srcAlpha** (*any*) -- whether to force the last band of the input dataset to be considered as an alpha band.
          If set to False, source alpha warping will be disabled.
        * **dstAlpha** (*any*) -- whether to force the creation of an output alpha band
        * **outputType** (*any*) -- output type (gdalconst.GDT\_Byte, etc...)
        * **workingType** (*any*) -- working type (gdalconst.GDT\_Byte, etc...)
        * **warpOptions** (*any*) -- list or dict of warping options. For a list of available options, see [`GDALWarpOptions::papszWarpOptions`](../gdalwarp_cpp.html#_CPPv4N15GDALWarpOptions16papszWarpOptionsE "GDALWarpOptions::papszWarpOptions").
        * **errorThreshold** (*any*) -- error threshold for approximation transformer (in pixels)
        * **warpMemoryLimit** (*any*) -- size of working buffer in MB
        * **resampleAlg** (*any*) -- resampling mode
        * **creationOptions** (*list* *or* *dict*) -- list or dict of creation options
        * **srcNodata** (*any*) -- source nodata value(s)
        * **dstNodata** (*any*) -- output nodata value(s)
        * **multithread** (*any*) -- whether to multithread computation and I/O operations
        * **tps** (*any*) -- whether to use Thin Plate Spline GCP transformer
        * **rpc** (*any*) -- whether to use RPC transformer
        * **geoloc** (*any*) -- whether to use GeoLocation array transformer
        * **polynomialOrder** (*any*) -- order of polynomial GCP interpolation
        * **transformerOptions** (*any*) -- list or dict of transformer options
        * **cutlineDSName** (*any*) -- cutline dataset name (mutually exclusive with cutlineWKT)
        * **cutlineWKT** (*any*) -- cutline WKT geometry (POLYGON or MULTIPOLYGON) (mutually exclusive with cutlineDSName)
        * **cutlineSRS** (*any*) -- set/override cutline SRS
        * **cutlineLayer** (*any*) -- cutline layer name
        * **cutlineWhere** (*any*) -- cutline WHERE clause
        * **cutlineSQL** (*any*) -- cutline SQL statement
        * **cutlineBlend** (*any*) -- cutline blend distance in pixels
        * **cropToCutline** (*any*) -- whether to use cutline extent for output bounds
        * **copyMetadata** (*any*) -- whether to copy source metadata
        * **metadataConflictValue** (*any*) -- metadata data conflict value
        * **setColorInterpretation** (*any*) -- whether to force color interpretation of input bands to output bands
        * **overviewLevel** (*any*) -- To specify which overview level of source files must be used
        * **callback** (*any*) -- callback method
        * **callback\_data** (*any*) -- user data for callback

## Multidimensional Raster Utilities[](#multidimensional-raster-utilities "Link to this heading")

osgeo.gdal.MultiDimInfo(*ds*, *\*\*kwargs*)[](#osgeo.gdal.MultiDimInfo "Link to this definition")
:   Return information on a dataset.

    Parameters:
    :   * **ds** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.MultiDimInfoOptions(), string or array of strings
          other keywords arguments of gdal.MultiDimInfoOptions().
          If options is provided as a gdal.MultiDimInfoOptions() object, other keywords are ignored.

osgeo.gdal.MultiDimInfoOptions(*options=None*, *detailed=False*, *array=None*, *arrayoptions=None*, *limit=None*, *as\_text=False*)[](#osgeo.gdal.MultiDimInfoOptions "Link to this definition")
:   Create a MultiDimInfoOptions() object that can be passed to gdal.MultiDimInfo()
    options can be an array of strings, a string or let empty and filled from other keywords.

osgeo.gdal.MultiDimTranslate(*destName*, *srcDSOrSrcDSTab*, *\*\*kwargs*)[](#osgeo.gdal.MultiDimTranslate "Link to this definition")
:   MultiDimTranslate one or several datasets.

    Parameters:
    :   * **destName** (*any*) -- Output dataset name
        * **srcDSOrSrcDSTab** (*any*) -- an array of Dataset objects or filenames, or a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.MultiDimTranslateOptions(), string or array of strings
          other keywords arguments of gdal.MultiDimTranslateOptions().
          If options is provided as a gdal.MultiDimTranslateOptions() object,
          other keywords are ignored.

osgeo.gdal.MultiDimTranslateOptions(*options=None*, *format=None*, *creationOptions=None*, *arraySpecs=None*, *arrayOptions=None*, *groupSpecs=None*, *subsetSpecs=None*, *scaleAxesSpecs=None*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.MultiDimTranslateOptions "Link to this definition")
:   Create a MultiDimTranslateOptions() object that can be passed to gdal.MultiDimTranslate()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **format** (*any*) -- output format ("GTiff", etc...)
        * **creationOptions** (*any*) -- list or dict of creation options
        * **arraySpecs** (*any*) -- list of array specifications, each of them being an array name or
          "name={src\_array\_name},dstname={dst\_name},transpose=[1,0],view=[:,::-1]"
        * **arrayOptions** (*any*) -- list of options passed to GDALGroup.GetMDArrayNames to filter reported arrays.
        * **groupSpecs** (*any*) -- list of group specifications, each of them being a group name or
          "name={src\_array\_name},dstname={dst\_name},recursive=no"
        * **subsetSpecs** (*any*) -- list of subset specifications, each of them being like
          "{dim\_name}({min\_val},{max\_val})" or "{dim\_name}({slice\_va})"
        * **scaleAxesSpecs** (*any*) -- list of dimension scaling specifications, each of them being like
          "{dim\_name}({scale\_factor})"
        * **callback** (*any*) -- callback method
        * **callback\_data** (*any*) -- user data for callback

## Vector Utilities[](#vector-utilities "Link to this heading")

osgeo.gdal.VectorInfo(*ds*, *\*\*kwargs*)[](#osgeo.gdal.VectorInfo "Link to this definition")
:   Return information on a vector dataset.

    Parameters:
    :   * **ds** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.VectorInfoOptions(), string or array of strings
          other keywords arguments of gdal.VectorInfoOptions().
          If options is provided as a gdal.VectorInfoOptions() object, other keywords are ignored.

osgeo.gdal.VectorInfoOptions(*options=None*, *format='text'*, *deserialize=True*, *layers=None*, *dumpFeatures=False*, *limit=None*, *featureCount=True*, *extent=True*, *SQLStatement=None*, *SQLDialect=None*, *where=None*, *wktFormat=None*)[](#osgeo.gdal.VectorInfoOptions "Link to this definition")
:   Create a VectorInfoOptions() object that can be passed to gdal.VectorInfo()
    options can be an array of strings, a string or let empty and filled from other keywords.

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other keywords.
        * **format** (*any*) -- "text" or "json"
        * **deserialize** (*any*) -- if JSON output should be returned as a Python dictionary. Otherwise as a serialized representation.
        * **SQLStatement** (*str*) -- SQL statement to apply to the source dataset
        * **SQLDialect** (*str*) -- SQL dialect ('OGRSQL', 'SQLITE', ...)
        * **where** (*str*) -- WHERE clause to apply to source layer(s)
        * **layers** (*any*) -- list of layers of interest
        * **featureCount** (*any*) -- whether to compute and display the feature count
        * **extent** (*any*) -- whether to compute and display the layer extent. Can also be set to the string '3D' to request a 3D extent
        * **dumpFeatures** (*any*) -- set to True to get the dump of all features
        * **limit** (*int*) -- maximum number of features to read per layer

osgeo.gdal.VectorTranslate(*destNameOrDestDS*, *srcDS*, *\*\*kwargs*)[](#osgeo.gdal.VectorTranslate "Link to this definition")
:   Convert one vector dataset

    Parameters:
    :   * **destNameOrDestDS** (*any*) --

          Output dataset name or object

          If passed as a dataset name, a potentially existing output dataset of
          the same name will be overwritten. To update an existing output dataset,
          it must be passed as a dataset object. Note that the accessMode parameter
          also controls, at the layer level, if existing layers must be overwritten
          or updated.
        * **srcDS** (*any*) -- a Dataset object or a filename
        * **\*\*kwargs** (*any*) -- options: return of gdal.VectorTranslateOptions(), string or array of strings,
          other keywords arguments of gdal.VectorTranslateOptions().
          If options is provided as a gdal.VectorTranslateOptions() object,
          other keywords are ignored.

osgeo.gdal.VectorTranslateOptions(*options=None*, *format=None*, *accessMode=None*, *srcSRS=None*, *dstSRS=None*, *reproject=True*, *coordinateOperation=None*, *coordinateOperationOptions=None*, *SQLStatement=None*, *SQLDialect=None*, *where=None*, *selectFields=None*, *addFields=False*, *relaxedFieldNameMatch=False*, *forceNullable=False*, *emptyStrAsNull=False*, *spatFilter=None*, *spatSRS=None*, *datasetCreationOptions=None*, *layerCreationOptions=None*, *layers=None*, *layerName=None*, *geometryType=None*, *dim=None*, *transactionSize=None*, *clipSrc=None*, *clipSrcSQL=None*, *clipSrcLayer=None*, *clipSrcWhere=None*, *clipDst=None*, *clipDstSQL=None*, *clipDstLayer=None*, *clipDstWhere=None*, *preserveFID=False*, *simplifyTolerance=None*, *segmentizeMaxDist=None*, *makeValid=False*, *skipInvalid=False*, *mapFieldType=None*, *explodeCollections=False*, *zField=None*, *resolveDomains=False*, *skipFailures=False*, *limit=None*, *xyRes=None*, *zRes=None*, *mRes=None*, *setCoordPrecision=True*, *quiet=False*, *callback=None*, *callback\_data=None*)[](#osgeo.gdal.VectorTranslateOptions "Link to this definition")
:   Create a VectorTranslateOptions() object that can be passed to
    gdal.VectorTranslate()

    Parameters:
    :   * **options** (*any*) -- can be an array of strings, a string or let empty and filled from other
          keywords.
        * **format** (*str*) -- format ("ESRI Shapefile", etc...)
        * **accessMode** (*any*) -- None for creation, 'update', 'append', 'upsert', 'overwrite'
        * **srcSRS** (*any*) -- source SRS
        * **dstSRS** (*any*) -- output SRS (with reprojection if reproject = True)
        * **coordinateOperation** (*any*) -- coordinate operation as a PROJ string or WKT string
        * **coordinateOperationOptions** (*any*) -- list or dict of coordinate operation options (ALLOW\_BALLPARK=NO, ONLY\_BEST=YES, WARN\_ABOUT\_DIFFERENT\_COORD\_OP=NO)
        * **reproject** (*any*) -- whether to do reprojection
        * **SQLStatement** (*any*) -- SQL statement to apply to the source dataset
        * **SQLDialect** (*any*) -- SQL dialect ('OGRSQL', 'SQLITE', ...)
        * **where** (*any*) -- WHERE clause to apply to source layer(s)
        * **selectFields** (*any*) -- list of fields to select
        * **addFields** (*any*) -- whether to add new fields found in source layers (to be used with
          accessMode == 'append' or 'upsert')
        * **relaxedFieldNameMatch** (*any*) -- Do field name matching between source and existing target layer in a more relaxed way if the target driver has an implementation for it.
        * **forceNullable** (*any*) -- whether to drop NOT NULL constraints on newly created fields
        * **emptyStrAsNull** (*any*) -- whether to treat empty string values as NULL
        * **spatFilter** (*any*) -- spatial filter as (minX, minY, maxX, maxY) bounding box
        * **spatSRS** (*any*) -- SRS in which the spatFilter is expressed. If not specified, it is assumed to be
          the one of the layer(s)
        * **datasetCreationOptions** (*any*) -- list or dict of dataset creation options
        * **layerCreationOptions** (*any*) -- list or dict of layer creation options
        * **layers** (*any*) -- list of layers to convert
        * **layerName** (*any*) -- output layer name
        * **geometryType** (*any*) -- output layer geometry type ('POINT', ....). May be an array of strings
          when using a special value like 'PROMOTE\_TO\_MULTI', 'CONVERT\_TO\_LINEAR',
          'CONVERT\_TO\_CURVE' combined with another one or a geometry type.
        * **dim** (*any*) -- output dimension ('XY', 'XYZ', 'XYM', 'XYZM', 'layer\_dim')
        * **transactionSize** (*any*) -- number of features to save per transaction (default 100 000). Increase the value
          for better performance when writing into DBMS drivers that have transaction
          support. Set to "unlimited" to load the data into a single transaction.
        * **clipSrc** (*any*) -- clip geometries to the specified bounding box (expressed in source SRS),
          WKT geometry (POLYGON or MULTIPOLYGON), from a datasource or to the spatial
          extent of the -spat option if you use the "spat\_extent" keyword. When
          specifying a datasource, you will generally want to use it in combination with
          the clipSrcLayer, clipSrcWhere or clipSrcSQL options.
        * **clipSrcSQL** (*any*) -- select desired geometries using an SQL query instead.
        * **clipSrcLayer** (*any*) -- select the named layer from the source clip datasource.
        * **clipSrcWhere** (*any*) -- restrict desired geometries based on attribute query.
        * **clipDst** (*any*) -- clip geometries after reprojection to the specified bounding box (expressed in
          dest SRS), WKT geometry (POLYGON or MULTIPOLYGON) or from a datasource. When
          specifying a datasource, you will generally want to use it in combination of
          the clipDstLayer, clipDstWhere or clipDstSQL options.
        * **clipDstSQL** (*any*) -- select desired geometries using an SQL query instead.
        * **clipDstLayer** (*any*) -- select the named layer from the destination clip datasource.
        * **clipDstWhere** (*any*) -- restrict desired geometries based on attribute query.
        * **simplifyTolerance** (*any*) -- distance tolerance for simplification. The algorithm used preserves topology per
          feature, in particular for polygon geometries, but not for a whole layer.
        * **segmentizeMaxDist** (*any*) -- maximum distance between consecutive nodes of a line geometry
        * **makeValid** (*any*) -- run MakeValid() on geometries
        * **skipInvalid** (*any*) -- whether to skip features with invalid geometries regarding the rules of
          the Simple Features specification.
        * **mapFieldType** (*any*) -- converts any field of the specified type to another type. Valid types are:
          Integer, Integer64, Real, String, Date, Time, DateTime, Binary, IntegerList,
          Integer64List, RealList, StringList. Types can also include subtype between
          parenthesis, such as Integer(Boolean), Real(Float32),... Special value All can
          be used to convert all fields to another type. This is an alternate way to using
          the CAST operator of OGR SQL, that may avoid typing a long SQL query.
          Note that this does not influence the field types used by the source driver,
          and is only an afterwards conversion.
        * **explodeCollections** (*any*) -- produce one feature for each geometry in any kind of geometry collection in the
          source file, applied after any -sql option. This option is not compatible with
          preserveFID but a SQLStatement (e.g. SELECT fid AS original\_fid, \* FROM ...)
          can be used to store the original FID if needed.
        * **preserveFID** (*any*) -- Use the FID of the source features instead of letting the output driver automatically
          assign a new one (for formats that require a FID). If not in append mode, this behavior
          is the default if the output driver has a FID layer creation option, in which case
          the name of the source FID column will be used and source feature IDs will be attempted
          to be preserved. This behavior can be disabled by setting -unsetFid.
          This option is not compatible with explodeCollections
        * **zField** (*any*) -- name of field to use to set the Z component of geometries
        * **resolveDomains** (*any*) -- whether to create an additional field for each field associated with a coded
          field domain.
        * **skipFailures** (*any*) -- whether to skip failures
        * **limit** (*int*) -- maximum number of features to read per layer
        * **xyRes** (*any*) -- Geometry X,Y coordinate resolution. Numeric value, or numeric value suffixed with " m", " mm" or "deg".
        * **zRes** (*any*) -- Geometry Z coordinate resolution. Numeric value, or numeric value suffixed with " m" or " mm".
        * **mRes** (*any*) -- Geometry M coordinate resolution. Numeric value.
        * **setCoordPrecision** (*any*) -- Set to False to unset the geometry coordinate precision.
        * **quiet** (*bool*) -- Whether to suppress some warnings
        * **callback** (*any*) -- callback method
        * **callback\_data** (*any*) -- user data for callback

## Algorithms[](#algorithms "Link to this heading")

*class* osgeo.gdal.Algorithm(*\*path*)[](#osgeo.gdal.Algorithm "Link to this definition")
:   Python proxy of a `GDALAlgorithm`.

    Finalize(*self*) → bool[](#osgeo.gdal.Algorithm.Finalize "Link to this definition")
    :   Close any dataset arguments or outputs of the algorithm.

        Return type:
        :   bool

    GetActualAlgorithm(*self*) → [Algorithm](#osgeo.gdal.Algorithm "osgeo.gdal.Algorithm")[](#osgeo.gdal.Algorithm.GetActualAlgorithm "Link to this definition")
    :   Return the actual algorithm that is going to be invoked, if the
        current algorithm has sub-algorithms.

        Return type:
        :   [Algorithm](#osgeo.gdal.Algorithm "osgeo.gdal.Algorithm")

        Examples

        ```
        >>> alg = gdal.GetGlobalAlgorithmRegistry().InstantiateAlg("raster")
        >>> alg.ParseCommandLineArguments(["convert" ,"--input", "byte.tif", "--output",  "/tmp/byte.png"])
        True
        >>> alg.GetActualAlgorithm().GetDescription()
        'Convert a raster dataset.'
        ```

    GetArg(*self*, *argName*) → [AlgorithmArg](#osgeo.gdal.AlgorithmArg "osgeo.gdal.AlgorithmArg")[](#osgeo.gdal.Algorithm.GetArg "Link to this definition")
    :   Get an [`AlgorithmArg`](#osgeo.gdal.AlgorithmArg "osgeo.gdal.AlgorithmArg") object that can be queried for information about an argument.

        Parameters:
        :   **argName** (*str*)

        Return type:
        :   [AlgorithmArg](#osgeo.gdal.AlgorithmArg "osgeo.gdal.AlgorithmArg")

        Examples

        ```
        >>> alg = gdal.Algorithm("raster", "polygonize")
        >>> arg = alg.GetArg("connect-diagonal-pixels")
        >>> arg.GetDescription()
        'Consider diagonal pixels as connected'
        ```

    GetArgDependencies(*self*, *argName*) → char \*\*[](#osgeo.gdal.Algorithm.GetArgDependencies "Link to this definition")

    GetArgNames(*self*) → char \*\*[](#osgeo.gdal.Algorithm.GetArgNames "Link to this definition")
    :   Get a list of arguments understood by the Algorithm.

        Return type:
        :   list

        Examples

        ```
        >>> alg = gdal.Algorithm("raster", "convert")
        >>> sorted(alg.GetArgNames())
        ['append', 'config', 'creation-option', ..., 'progress', 'quiet']
        ```

    GetDescription(*self*) → char const \*[](#osgeo.gdal.Algorithm.GetDescription "Link to this definition")
    :   Get a human-readable description of the Algorithm.

        Return type:
        :   str

        Examples

        ```
        >>> alg = gdal.Algorithm("raster", "convert")
        >>> alg.GetDescription()
        'Convert a raster dataset.'
        ```

    GetHelpFullURL(*self*) → char const \*[](#osgeo.gdal.Algorithm.GetHelpFullURL "Link to this definition")
    :   Get a URL for the algorithm's documentation.

        Return type:
        :   str

        Examples

        ```
        >>> alg = gdal.Algorithm("raster", "convert")
        >>> alg.GetHelpFullURL()
        'https://gdal.org/programs/gdal_raster_convert.html'
        ```

    GetName(*self*) → char const \*[](#osgeo.gdal.Algorithm.GetName "Link to this definition")
    :   Get the name of the algorithm.

        Return type:
        :   str

        Examples

        ```
        >>> gdal.Algorithm("raster", "info").GetName()
        'info'
        ```

    GetSubAlgorithmNames(*self*) → char \*\*[](#osgeo.gdal.Algorithm.GetSubAlgorithmNames "Link to this definition")
    :   Return a list of names of sub-algorithms.

        Return type:
        :   list or None

        Examples

        ```
        >>> alg = gdal.Algorithm("raster")
        >>> alg.GetSubAlgorithmNames()
        ['as-features', 'aspect', ..., 'viewshed', 'zonal-stats']
        ```

    GetUsageAsJSON(*self*) → retStringAndCPLFree \*[](#osgeo.gdal.Algorithm.GetUsageAsJSON "Link to this definition")
    :   Returns a JSON representation of an algorithm's usage information, serialized to a string.

        Return type:
        :   str

        Examples

        ```
        >>> import json
        >>> import pprint
        >>> usage = json.loads(gdal.Algorithm("vector", "info").GetUsageAsJSON())
        >>> pprint.pprint(usage)
        {'description': 'Return information on a vector dataset.',
         'full_path': ['gdal', 'vector', 'info'],
         'input_arguments': [{'category': 'Base',
                              'choices': ['json', 'text'],
                              'description': 'Output format',
                              'name': 'output-format',
                              'required': False,
                              'type': 'string'},
                             {'category': 'Advanced',
                              'description': 'Open options',
                              'max_count': 2147483647,
                              'metavar': '<KEY>=<VALUE>',
                              'min_count': 0,
                              'name': 'open-option',
                              'packed_values_allowed': False,
                              'repeated_arg_allowed': True,
                              'required': False,
                              'type': 'string_list'},
                             {'category': 'Advanced',
                              'description': 'Input formats',
                              'max_count': 2147483647,
                              'metadata': {'required_capabilities': ['DCAP_VECTOR']},
                              'min_count': 0,
                              'name': 'input-format',
                              'packed_values_allowed': True,
                              'repeated_arg_allowed': True,
                              'required': False,
                              'type': 'string_list'},
                             {'category': 'Base',
                              'dataset_type': ['vector'],
                              'description': 'Input vector datasets',
                              'input_flags': ['name', 'dataset'],
                              'max_count': 2147483647,
                              'min_count': 0,
                              'name': 'input',
                              'packed_values_allowed': False,
                              'repeated_arg_allowed': True,
                              'required': True,
                              'type': 'dataset_list'},
                             {'category': 'Base',
                              'description': 'Input layer name',
                              'max_count': 2147483647,
                              'min_count': 0,
                              'mutual_exclusion_group': 'layer-sql',
                              'name': 'input-layer',
                              'packed_values_allowed': True,
                              'repeated_arg_allowed': True,
                              'required': False,
                              'type': 'string_list'},
                             {'category': 'Base',
                              'description': 'List all features (beware of RAM '
                                             'consumption on large layers)',
                              'mutual_exclusion_group': 'summary-features',
                              'name': 'features',
                              'required': False,
                              'type': 'boolean'},
                             {'category': 'Base',
                              'description': 'List the layer names and the geometry '
                                             'type',
                              'mutual_exclusion_group': 'summary-features',
                              'name': 'summary',
                              'required': False,
                              'type': 'boolean'},
                             {'category': 'Base',
                              'description': 'Limit the number of features per layer '
                                             '(implies --features)',
                              'metavar': 'FEATURE-COUNT',
                              'min_value': 0,
                              'min_value_is_included': True,
                              'name': 'limit',
                              'required': False,
                              'type': 'integer'},
                             {'category': 'Base',
                              'description': 'Execute the indicated SQL statement and '
                                             'return the result',
                              'metavar': '<statement>|@<filename>',
                              'mutual_exclusion_group': 'layer-sql',
                              'name': 'sql',
                              'required': False,
                              'type': 'string'},
                             {'category': 'Base',
                              'description': 'Attribute query in a restricted form of '
                                             'the queries used in the SQL WHERE '
                                             'statement',
                              'metavar': '<WHERE>|@<filename>',
                              'name': 'where',
                              'required': False,
                              'type': 'string'},
                             {'category': 'Base',
                              'description': 'Feature identifier',
                              'mutual_exclusion_group': 'layer-sql',
                              'name': 'fid',
                              'required': False,
                              'type': 'integer'},
                             {'category': 'Base',
                              'description': 'SQL dialect',
                              'name': 'dialect',
                              'required': False,
                              'type': 'string'},
                             {'category': 'Esoteric',
                              'choices': ['AUTO', 'WKT2', 'PROJJSON'],
                              'default': 'AUTO',
                              'description': 'Which format to use to report CRS',
                              'name': 'crs-format',
                              'required': False,
                              'type': 'string'}],
         'input_output_arguments': [],
         'name': 'info',
         'output_arguments': [{'category': 'Base',
                               'description': 'Output string, in which the result is '
                                              'placed',
                               'name': 'output-string',
                               'required': False,
                               'type': 'string'}],
         'short_url': '/programs/gdal_vector_info.html',
         'sub_algorithms': [],
         'supports_streamed_output': True,
         'url': 'https://gdal.org/programs/gdal_vector_info.html'}
        ```

    HasSubAlgorithms(*self*) → bool[](#osgeo.gdal.Algorithm.HasSubAlgorithms "Link to this definition")
    :   Returns whether the algorithm has sub-algorithms.

        Return type:
        :   bool

        Examples

        ```
        >>> alg = gdal.Algorithm("raster")
        >>> alg.HasSubAlgorithms()
        True
        >>> subalg = alg.InstantiateSubAlgorithm("convert")
        >>> subalg.HasSubAlgorithms()
        False
        ```

    InstantiateSubAlgorithm(*self*, *algName*) → [Algorithm](#osgeo.gdal.Algorithm "osgeo.gdal.Algorithm")[](#osgeo.gdal.Algorithm.InstantiateSubAlgorithm "Link to this definition")
    :   Instantiate a sub-algorithm if available.

        Return type:
        :   [Algorithm](#osgeo.gdal.Algorithm "osgeo.gdal.Algorithm") or None

        Examples

        ```
        >>> alg = gdal.Algorithm("raster")
        >>> alg.InstantiateSubAlgorithm("convert")
        <osgeo.gdal.Algorithm; proxy of <Swig Object of type 'GDALAlgorithmHS *' at ...> >
        >>> subalg = alg.InstantiateSubAlgorithm("does_not_exist")
        ```

    Output(*parse\_json=True*)[](#osgeo.gdal.Algorithm.Output "Link to this definition")
    :   Return the single output value of this algorithm, after it has been run.

        If there are multiple output values, this method will raise an exception,
        and the [`Outputs()`](#osgeo.gdal.Algorithm.Outputs "osgeo.gdal.Algorithm.Outputs") (plural) method should be called instead.

        Arguments of type GAAT\_DATASET are returned as a
        [`osgeo.gdal.Dataset`](raster_api.html#osgeo.gdal.Dataset "osgeo.gdal.Dataset") instance.

        Parameters:
        :   **parse\_json** (*bool**,* *default=True*) -- Whether a JSON string should be returned as a dict or list (instead of a string).

        Returns:
        :   The single output argument value.

        Return type:
        :   any

        Examples

        ```
        >>> with gdal.Run("raster", "info", input="byte.tif") as alg:
        ...    print(alg.Output()["bands"])
        [{'band': 1, 'block': [20, 20], 'type': 'Byte', 'colorInterpretation': 'Gray', 'metadata': {}}]
        ```

    Outputs(*parse\_json=True*)[](#osgeo.gdal.Algorithm.Outputs "Link to this definition")
    :   Return the output value(s) of this algorithm as a dict, after it has been run.

        Most algorithms only return a single output, in which case the [`Output()`](#osgeo.gdal.Algorithm.Output "osgeo.gdal.Algorithm.Output")
        method (singular) is preferable for easier use.

        Arguments of type GAAT\_DATASET are returned as a
        [`osgeo.gdal.Dataset`](raster_api.html#osgeo.gdal.Dataset "osgeo.gdal.Dataset") instance.

        Parameters:
        :   **parse\_json** (*bool**,* *default=True*) -- Whether a JSON string should be returned as a dict or list (instead of a string).

        Returns:
        :   A dict whose keys are arguments that have outputs and whose values
            are the argument values.

        Return type:
        :   dict

        Examples

        ```
        >>> with gdal.Run("raster", "reproject", input="byte.tif", output_format="MEM", dst_crs="EPSG:4326") as alg:
        ...    print(alg.Outputs()["output"].ReadAsArray())
        [[107 123 132 ... 115 99 107]]
        ```

    ParseCommandLineArguments(*self*, *args*) → bool[](#osgeo.gdal.Algorithm.ParseCommandLineArguments "Link to this definition")
    :   Parse a list of arguments for the algorithm, setting the appropriate parameters. May only be called once per algorithm.

        Parameters:
        :   **args** (*list*) -- List of named or positional arguments

        Returns:
        :   Whether the arguments were successfully parsed

        Return type:
        :   bool

        Examples

        ```
        >>> alg = gdal.Algorithm("vector", "info")
        >>> alg.ParseCommandLineArguments(['poly.shp', '--format', 'text'])
        True
        ```

    ParseRunAndFinalize(*self*, *args*, *callback=0*, *callback\_data=None*) → bool[](#osgeo.gdal.Algorithm.ParseRunAndFinalize "Link to this definition")
    :   Convenience method that calls [`ParseCommandLineArguments()`](#osgeo.gdal.Algorithm.ParseCommandLineArguments "osgeo.gdal.Algorithm.ParseCommandLineArguments"), [`Run()`](../../programs/gdal_cli_from_python.html#Run "Run"), and [`Finalize()`](#osgeo.gdal.Algorithm.Finalize "osgeo.gdal.Algorithm.Finalize").

        This method must be called at most once per instance.

        Parameters:
        :   * **args** (*list*) -- List of command line arguments
            * **callback** (*callable**,* *optional*) -- Optional progress callback function
            * **callback\_data** -- Optional value to be provided as final argument to callback function

        Returns:
        :   `True` if the algorithm succeeded, `False` otherwise

        Return type:
        :   bool

    Run(*self*, *callback=0*, *callback\_data=None*) → bool[](#osgeo.gdal.Algorithm.Run "Link to this definition")

*class* osgeo.gdal.AlgorithmArg(*\*args*, *\*\*kwargs*)[](#osgeo.gdal.AlgorithmArg "Link to this definition")
:   Proxy of C++ GDALAlgorithmArgHS class.

    Get()[](#osgeo.gdal.AlgorithmArg.Get "Link to this definition")
    :   Return the argument value in its native type.

        Note: using the `[]` operator of Algorithm is also a convenient
        way of getting the value of an argument.

        Examples

        ```
        >>> alg = gdal.Algorithm("raster convert")
        >>> arg = alg.GetArg("output")
        >>> arg.Get()
        <osgeo.gdal.ArgDatasetValue; proxy of <Swig Object of type 'GDALArgDatasetValueHS *' at 0x...> >
        ```

    GetAliases(*self*) → char \*\*[](#osgeo.gdal.AlgorithmArg.GetAliases "Link to this definition")

    GetAsBoolean(*self*) → bool[](#osgeo.gdal.AlgorithmArg.GetAsBoolean "Link to this definition")

    GetAsDatasetValue(*self*) → [ArgDatasetValue](osgeo.gdal.html#osgeo.gdal.ArgDatasetValue "osgeo.gdal.ArgDatasetValue")[](#osgeo.gdal.AlgorithmArg.GetAsDatasetValue "Link to this definition")

    GetAsDouble(*self*) → double[](#osgeo.gdal.AlgorithmArg.GetAsDouble "Link to this definition")

    GetAsDoubleList(*self*)[](#osgeo.gdal.AlgorithmArg.GetAsDoubleList "Link to this definition")

    GetAsInteger(*self*) → int[](#osgeo.gdal.AlgorithmArg.GetAsInteger "Link to this definition")

    GetAsIntegerList(*self*)[](#osgeo.gdal.AlgorithmArg.GetAsIntegerList "Link to this definition")

    GetAsString(*self*) → char const \*[](#osgeo.gdal.AlgorithmArg.GetAsString "Link to this definition")

    GetAsStringList(*self*) → char \*\*[](#osgeo.gdal.AlgorithmArg.GetAsStringList "Link to this definition")

    GetCategory(*self*) → char const \*[](#osgeo.gdal.AlgorithmArg.GetCategory "Link to this definition")

    GetChoices(*self*) → char \*\*[](#osgeo.gdal.AlgorithmArg.GetChoices "Link to this definition")

    GetDatasetInputFlags(*self*) → int[](#osgeo.gdal.AlgorithmArg.GetDatasetInputFlags "Link to this definition")

    GetDatasetOutputFlags(*self*) → int[](#osgeo.gdal.AlgorithmArg.GetDatasetOutputFlags "Link to this definition")

    GetDatasetType(*self*) → int[](#osgeo.gdal.AlgorithmArg.GetDatasetType "Link to this definition")

    GetDefaultAsBoolean(*self*) → bool[](#osgeo.gdal.AlgorithmArg.GetDefaultAsBoolean "Link to this definition")

    GetDefaultAsDouble(*self*) → double[](#osgeo.gdal.AlgorithmArg.GetDefaultAsDouble "Link to this definition")

    GetDefaultAsDoubleList(*self*)[](#osgeo.gdal.AlgorithmArg.GetDefaultAsDoubleList "Link to this definition")

    GetDefaultAsInteger(*self*) → int[](#osgeo.gdal.AlgorithmArg.GetDefaultAsInteger "Link to this definition")

    GetDefaultAsIntegerList(*self*)[](#osgeo.gdal.AlgorithmArg.GetDefaultAsIntegerList "Link to this definition")

    GetDefaultAsString(*self*) → char const \*[](#osgeo.gdal.AlgorithmArg.GetDefaultAsString "Link to this definition")

    GetDefaultAsStringList(*self*) → char \*\*[](#osgeo.gdal.AlgorithmArg.GetDefaultAsStringList "Link to this definition")

    GetDescription(*self*) → char const \*[](#osgeo.gdal.AlgorithmArg.GetDescription "Link to this definition")

    GetDirectDependencies(*self*) → char \*\*[](#osgeo.gdal.AlgorithmArg.GetDirectDependencies "Link to this definition")

    GetMaxCount(*self*) → int[](#osgeo.gdal.AlgorithmArg.GetMaxCount "Link to this definition")

    GetMetaVar(*self*) → char const \*[](#osgeo.gdal.AlgorithmArg.GetMetaVar "Link to this definition")

    GetMetadataItem(*self*, *item*) → char \*\*[](#osgeo.gdal.AlgorithmArg.GetMetadataItem "Link to this definition")

    GetMinCount(*self*) → int[](#osgeo.gdal.AlgorithmArg.GetMinCount "Link to this definition")

    GetMutualDependencyGroup(*self*) → char const \*[](#osgeo.gdal.AlgorithmArg.GetMutualDependencyGroup "Link to this definition")

    GetMutualExclusionGroup(*self*) → char const \*[](#osgeo.gdal.AlgorithmArg.GetMutualExclusionGroup "Link to this definition")

    GetName(*self*) → char const \*[](#osgeo.gdal.AlgorithmArg.GetName "Link to this definition")

    GetPackedValuesAllowed(*self*) → bool[](#osgeo.gdal.AlgorithmArg.GetPackedValuesAllowed "Link to this definition")

    GetRepeatedArgAllowed(*self*) → bool[](#osgeo.gdal.AlgorithmArg.GetRepeatedArgAllowed "Link to this definition")

    GetShortName(*self*) → char const \*[](#osgeo.gdal.AlgorithmArg.GetShortName "Link to this definition")

    GetType(*self*) → GDALAlgorithmArgType[](#osgeo.gdal.AlgorithmArg.GetType "Link to this definition")

    HasDefaultValue(*self*) → bool[](#osgeo.gdal.AlgorithmArg.HasDefaultValue "Link to this definition")

    IsAvailableInPipelineStep(*self*) → bool[](#osgeo.gdal.AlgorithmArg.IsAvailableInPipelineStep "Link to this definition")

    IsExplicitlySet(*self*) → bool[](#osgeo.gdal.AlgorithmArg.IsExplicitlySet "Link to this definition")

    IsHidden(*self*) → bool[](#osgeo.gdal.AlgorithmArg.IsHidden "Link to this definition")

    IsHiddenForAPI(*self*) → bool[](#osgeo.gdal.AlgorithmArg.IsHiddenForAPI "Link to this definition")

    IsHiddenForCLI(*self*) → bool[](#osgeo.gdal.AlgorithmArg.IsHiddenForCLI "Link to this definition")

    IsInput(*self*) → bool[](#osgeo.gdal.AlgorithmArg.IsInput "Link to this definition")

    IsOutput(*self*) → bool[](#osgeo.gdal.AlgorithmArg.IsOutput "Link to this definition")

    IsPositional(*self*) → bool[](#osgeo.gdal.AlgorithmArg.IsPositional "Link to this definition")

    IsRequired(*self*) → bool[](#osgeo.gdal.AlgorithmArg.IsRequired "Link to this definition")

    Set(*value*)[](#osgeo.gdal.AlgorithmArg.Set "Link to this definition")
    :   Sets the value of an argument.

        Note: using the `[]` operator of Algorithm is also a convenient
        way of setting the value of an argument.

        Returns:
        :   `True` if the argument was successfully set

        Return type:
        :   bool

        Examples

        ```
        >>> alg = gdal.Algorithm("raster info")
        >>> arg = alg.GetArg("input")
        >>> arg.Set("in.tif")
        True
        ```

    SetAsBoolean(*self*, *value*) → bool[](#osgeo.gdal.AlgorithmArg.SetAsBoolean "Link to this definition")

    SetAsDatasetValue(*self*, *value*) → bool[](#osgeo.gdal.AlgorithmArg.SetAsDatasetValue "Link to this definition")

    SetAsDouble(*self*, *value*) → bool[](#osgeo.gdal.AlgorithmArg.SetAsDouble "Link to this definition")

    SetAsDoubleList(*self*, *nList*) → bool[](#osgeo.gdal.AlgorithmArg.SetAsDoubleList "Link to this definition")

    SetAsInteger(*self*, *value*) → bool[](#osgeo.gdal.AlgorithmArg.SetAsInteger "Link to this definition")

    SetAsIntegerList(*self*, *nList*) → bool[](#osgeo.gdal.AlgorithmArg.SetAsIntegerList "Link to this definition")

    SetAsString(*self*, *value*) → bool[](#osgeo.gdal.AlgorithmArg.SetAsString "Link to this definition")

    SetAsStringList(*self*, *value*) → bool[](#osgeo.gdal.AlgorithmArg.SetAsStringList "Link to this definition")

    SetDataset(*self*, *ds*) → bool[](#osgeo.gdal.AlgorithmArg.SetDataset "Link to this definition")

    SetDatasetNames(*self*, *names*) → bool[](#osgeo.gdal.AlgorithmArg.SetDatasetNames "Link to this definition")

    SetDatasets(*self*, *object\_list\_count*) → bool[](#osgeo.gdal.AlgorithmArg.SetDatasets "Link to this definition")

osgeo.gdal.AlgorithmArgTypeIsList(*type*) → bool[](#osgeo.gdal.AlgorithmArgTypeIsList "Link to this definition")
:   Test whether an argument type represents a list.

    Parameters:
    :   **type** (*int*)

    Return type:
    :   bool

    Examples

    ```
    >>> gdal.AlgorithmArgTypeIsList(gdal.GAAT_REAL)
    False
    >>> gdal.AlgorithmArgTypeIsList(gdal.GAAT_REAL_LIST)
    True
    ```

osgeo.gdal.AlgorithmArgTypeName(*type*) → char const \*[](#osgeo.gdal.AlgorithmArgTypeName "Link to this definition")
:   Return a text representation of an argument type code.

    Parameters:
    :   **type** (*int*)

    Return type:
    :   str

    Examples

    ```
    >>> gdal.AlgorithmArgTypeName(gdal.GAAT_REAL)
    'real'
    ```

*class* osgeo.gdal.AlgorithmRegistry(*\*args*, *\*\*kwargs*)[](#osgeo.gdal.AlgorithmRegistry "Link to this definition")
:   Python proxy of a `GDALAlgorithmRegistry`.
    Typically, the global algorithm registry is used (accessed via [`GetGlobalAlgorithmRegistry()`](#osgeo.gdal.GetGlobalAlgorithmRegistry "osgeo.gdal.GetGlobalAlgorithmRegistry").)

    GetAlgNames(*self*) → char \*\*[](#osgeo.gdal.AlgorithmRegistry.GetAlgNames "Link to this definition")
    :   Return the names of available algorithms.

        Return type:
        :   list

        Examples

        ```
        >>> gdal.GetGlobalAlgorithmRegistry().GetAlgNames()
        ['convert', 'dataset', 'info', 'mdim', 'pipeline', 'raster', 'vector', 'vsi']
        ```

    InstantiateAlg(*self*, *algName*) → [Algorithm](#osgeo.gdal.Algorithm "osgeo.gdal.Algorithm")[](#osgeo.gdal.AlgorithmRegistry.InstantiateAlg "Link to this definition")
    :   Instantiate an [`Algorithm`](#osgeo.gdal.Algorithm "osgeo.gdal.Algorithm").

        Most useful algorithms are accessed as a sub-algorithm of another algorithm.
        For example, `polygonize` is a sub-algorithm of `raster` and can be
        instantiated by first instantiating the primary algorithm, then using
        [`Algorithm.InstantiateSubAlgorithm()`](#osgeo.gdal.Algorithm.InstantiateSubAlgorithm "osgeo.gdal.Algorithm.InstantiateSubAlgorithm").

        Return type:
        :   [Algorithm](#osgeo.gdal.Algorithm "osgeo.gdal.Algorithm")

        Examples

        ```
        >>> alg = gdal.GetGlobalAlgorithmRegistry().InstantiateAlg('pipeline')    # or alg= gdal.Algorithm("pipeline")
        >>> alg.GetName()
        'pipeline'
        >>> alg.GetArgNames()
        ['help', 'help-doc', 'json-usage', 'config', 'quiet', 'progress', 'input', 'output', 'output-format', 'pipeline', 'output-string', 'stdout']
        ```

        ```
        >>> subalg = gdal.GetGlobalAlgorithmRegistry().InstantiateAlg('raster').InstantiateSubAlgorithm('polygonize')
        >>> subalg.GetArgNames()
        ['help', 'help-doc', 'json-usage', 'config', 'quiet', 'progress', 'input-format', 'open-option', 'input', 'output-format', 'output-open-option', 'output', 'creation-option', 'layer-creation-option', 'overwrite', 'update', 'overwrite-layer', 'append', 'output-layer', 'band', 'attribute-name', 'connect-diagonal-pixels', 'commit-interval']
        ```

osgeo.gdal.GetGlobalAlgorithmRegistry() → [AlgorithmRegistry](#osgeo.gdal.AlgorithmRegistry "osgeo.gdal.AlgorithmRegistry")[](#osgeo.gdal.GetGlobalAlgorithmRegistry "Link to this definition")
:   Return the default algorithm registry.

    Return type:
    :   [AlgorithmRegistry](#osgeo.gdal.AlgorithmRegistry "osgeo.gdal.AlgorithmRegistry")

osgeo.gdal.Run(*\*alg*, *arguments={}*, *progress=None*, *\*\*kwargs*)[](#osgeo.gdal.Run "Link to this definition")
:   Run a GDAL algorithm and return it.

    Added in version 3.11.

    This method can also be used within a context manager, in which case
    [`osgeo.gdal.Algorithm.Finalize()`](#osgeo.gdal.Algorithm.Finalize "osgeo.gdal.Algorithm.Finalize") will be called at the exit of the
    context manager. An exception will be raised if the algorithm fails,
    even if [`osgeo.gdal.UseExceptions()`](general.html#osgeo.gdal.UseExceptions "osgeo.gdal.UseExceptions") has not been called.

    This method must be called at most once per instance.

    Parameters:
    :   * **alg** (*str**,* *list**[**str**]**,* *tuple**[**str**] or* [*Algorithm*](#osgeo.gdal.Algorithm "osgeo.gdal.Algorithm")) -- Path to the algorithm or algorithm instance itself. For example "raster info", ["raster", "info"] or "raster", "info".
        * **arguments** (*dict*) -- Input arguments of the algorithm. For example {"format": "json", "input": "byte.tif"}
        * **progress** (*callable*) -- Progress function whose arguments are a progress ratio, a string and a user data
        * **\*\*kwargs** (*any*) -- Instead of using the `arguments` parameter, it is possible to pass
          algorithm arguments directly as named parameters of gdal.Run().
          If the named argument has dash characters in it, the corresponding
          parameter must replace them with an underscore character.
          For example `dst_crs` as a a parameter of gdal.Run(), instead of
          `dst-crs` which is the name to use on the command line.

    Return type:
    :   [Algorithm](#osgeo.gdal.Algorithm "osgeo.gdal.Algorithm")

    Examples

    ```
    >>> alg = gdal.Run(["raster", "info"], {"input": "byte.tif"})
    >>> print(alg.Output()["bands"])
    [{'band': 1, 'block': [20, 20], 'type': 'Byte', 'colorInterpretation': 'Gray', 'metadata': {}}]
    ```

    ```
    >>> with gdal.Run("raster", "reproject", input="byte.tif", output_format="MEM", dst_crs="EPSG:4326") as alg:
    ...     print(alg.Output().ReadAsArray().shape)
    (18, 22)
    ```

<a id="https-gdal-org-en-stable-programs-gdal-grid-html"></a>

## Source: https://gdal.org/en/stable/programs/gdal_grid.html

# gdal\_grid[](#gdal-grid "Link to this heading")

Creates regular grid from the scattered data.

## Synopsis[](#synopsis "Link to this heading")

```
gdal_grid [--help] [--help-general]
          [-ot {Byte/Int16/UInt16/UInt32/Int32/Float32/Float64/
          CInt16/CInt32/CFloat32/CFloat64}]
          [-oo <NAME>=<VALUE>]...
          [-of <format>] [-co <NAME>=<VALUE>]...
          [-zfield <field_name>] [-z_increase <increase_value>] [-z_multiply <multiply_value>]
          [-a_srs <srs_def>] [-spat <xmin> <ymin> <xmax> <ymax>]
          [-clipsrc <xmin> <ymin> <xmax> <ymax>|<WKT>|<datasource>|spat_extent]
          [-clipsrcsql <sql_statement>] [-clipsrclayer <layer>]
          [-clipsrcwhere <expression>]
          [-l <layername>]... [-where <expression>] [-sql <select_statement>]
          [-txe <xmin> <xmax>] [-tye <ymin> <ymax>] [-tr <xres> <yres>] [-outsize <xsize> <ysize>]
          [-a {<algorithm>[[:<parameter1>=<value1>]...]}] [-q]
          <src_datasource> <dst_filename>
```

## Description[](#description "Link to this heading")

This program creates a regular grid (raster) from the scattered data read from
the OGR datasource. Input data will be interpolated to fill grid nodes with
values, you can choose from various interpolation methods.

It is possible to set the [`GDAL_NUM_THREADS`](../user/configoptions.html#config-GDAL_NUM_THREADS)
configuration option to parallelize the processing. The value to specify is
the number of worker threads, or `ALL_CPUS` to use all the cores/CPUs of the
computer.

Tip

Equivalent in new "gdal" command line interface:

See [gdal vector grid](gdal_vector_grid.html#gdal-vector-grid).

--help[](#cmdoption-gdal_grid-help "Link to this definition")
:   Show this help message and exit

--help-general[](#cmdoption-gdal_grid-help-general "Link to this definition")
:   Gives a brief usage message for the generic GDAL commandline options and exit.

-q, --quiet[](#cmdoption-gdal_grid-q "Link to this definition")
:   Suppress progress messages and other non-error output.

-ot <type>[](#cmdoption-gdal_grid-ot "Link to this definition")
:   Force the output image bands to have a specific data type supported by the
    driver, which may be one of the following: `Byte`, `Int8`, `UInt16`,
    `Int16`, `UInt32`, `Int32`, `UInt64`, `Int64`, `Float32`, `Float64`, `CInt16`,
    `CInt32`, `CFloat32` or `CFloat64`.

If not set then a default type is used, which might not be supported
by the relevant driver, causing a error.

-of <format>[](#cmdoption-gdal_grid-of "Link to this definition")
:   Select the output format. If not specified, the format is guessed from the
    extension. Use the short format name.

-txe <xmin> <xmax>[](#cmdoption-gdal_grid-txe "Link to this definition")
:   Set georeferenced X extents of output file to be created.

-tye <ymin> <ymax>[](#cmdoption-gdal_grid-tye "Link to this definition")
:   Set georeferenced Y extents of output file to be created.

-tr <xres> <yres>[](#cmdoption-gdal_grid-tr "Link to this definition")
:   Set output file resolution (in target georeferenced units).
    Note that [`-tr`](#cmdoption-gdal_grid-tr) just works in combination with a valid input from [`-txe`](#cmdoption-gdal_grid-txe) and [`-tye`](#cmdoption-gdal_grid-tye)

    Added in version 3.2.

-outsize <xsize> <ysize>[](#cmdoption-gdal_grid-outsize "Link to this definition")
:   Set the size of the output file in pixels and lines.
    Note that [`-outsize`](#cmdoption-gdal_grid-outsize) cannot be used with [`-tr`](#cmdoption-gdal_grid-tr)

-a\_srs <srs\_def>[](#cmdoption-gdal_grid-a_srs "Link to this definition")
:   Override the projection for the
    output file. The *srs\_def* may be any of the usual GDAL/OGR forms,
    complete WKT, PROJ.4, EPSG:n or a file containing the WKT.
    No reprojection is done.

-zfield <field\_name>[](#cmdoption-gdal_grid-zfield "Link to this definition")
:   Identifies an attribute field
    on the features to be used to get a Z value from. This value overrides the Z value
    read from the feature geometry record (naturally, if you have a Z value in
    the geometry, otherwise you have no choice and should specify a field name
    containing a Z value).

-z\_increase <increase\_value>[](#cmdoption-gdal_grid-z_increase "Link to this definition")
:   Addition to the attribute field
    on the features to be used to get a Z value from. The addition should be the same
    unit as the Z value. The result value will be Z value + Z increase value. The default value is 0.

-z\_multiply <multiply\_value>[](#cmdoption-gdal_grid-z_multiply "Link to this definition")
:   This is multiplication
    ratio for the Z field. This can be used for a shift from e.g. feet to meters or from
    elevation to depth. The result value will be (Z value + Z increase value) \* Z multiply value.
    The default value is 1.

-a {<algorithm>[[:<parameter1>=<value1>]...]}[](#cmdoption-gdal_grid-a "Link to this definition")
:   Set the interpolation algorithm or data metric name and (optionally)
    its parameters. See the [Interpolation algorithms](#interpolation-algorithms) and [Data metrics](#data-metrics)
    sections for further discussion of available options.

-spat <xmin> <ymin> <xmax> <ymax>[](#cmdoption-gdal_grid-spat "Link to this definition")
:   Adds a spatial filter
    to select only features contained within the bounding box described by
    (xmin, ymin) - (xmax, ymax).

-clipsrc [<xmin> <ymin> <xmax> <ymax>]|<WKT>|<datasource>|spat\_extent[](#cmdoption-gdal_grid-clipsrc "Link to this definition")
:   Adds a spatial filter to select only features contained within the
    specified bounding box (expressed in source SRS), WKT geometry (POLYGON or
    MULTIPOLYGON), from a datasource or to the spatial extent of the [`-spat`](#cmdoption-gdal_grid-spat)
    option if you use the `spat_extent` keyword. When specifying a
    datasource, you will generally want to use it in combination with the
    [`-clipsrclayer`](#cmdoption-gdal_grid-clipsrclayer), [`-clipsrcwhere`](#cmdoption-gdal_grid-clipsrcwhere) or [`-clipsrcsql`](#cmdoption-gdal_grid-clipsrcsql)
    options.

-clipsrcsql <sql\_statement>[](#cmdoption-gdal_grid-clipsrcsql "Link to this definition")
:   Select desired geometries using an SQL query instead.

-clipsrclayer <layername>[](#cmdoption-gdal_grid-clipsrclayer "Link to this definition")
:   Select the named layer from the source clip datasource.

-clipsrcwhere <expression>[](#cmdoption-gdal_grid-clipsrcwhere "Link to this definition")
:   Restrict desired geometries based on an attribute query.

-l <layername>[](#cmdoption-gdal_grid-l "Link to this definition")
:   Indicates the layer(s) from the
    datasource that will be used for input features. May be specified multiple
    times, but at least one layer name or a [`-sql`](#cmdoption-gdal_grid-sql) option must be
    specified.

-where <expression>[](#cmdoption-gdal_grid-where "Link to this definition")
:   An optional SQL WHERE style query expression to be applied to select features
    to process from the input layer(s).

-sql <select\_statement>[](#cmdoption-gdal_grid-sql "Link to this definition")
:   An SQL statement to be evaluated against the datasource to produce a
    virtual layer of features to be processed.

-oo <NAME>=<VALUE>[](#cmdoption-gdal_grid-oo "Link to this definition")
:   Added in version 3.7.

    Source dataset open option (format specific)

-co <NAME>=<VALUE>[](#cmdoption-gdal_grid-co "Link to this definition")
:   Many formats have one or more optional creation options that can be
    used to control particulars about the file created. For instance,
    the GeoTIFF driver supports creation options to control compression,
    and whether the file should be tiled.

    The creation options available vary by format driver, and some
    simple formats have no creation options at all. A list of options
    supported for a format can be listed with the
    [--format](raster_common_options.html#raster-common-options-format)
    command line option but the documentation for the format is the
    definitive source of information on driver creation options.
    See [Raster drivers](../drivers/raster/index.html#raster-drivers) format
    specific documentation for legal creation options for each format.

<src\_datasource>[](#cmdoption-gdal_grid-arg-src_datasource "Link to this definition")
:   Any OGR supported readable datasource.

<dst\_filename>[](#cmdoption-gdal_grid-arg-dst_filename "Link to this definition")
:   The GDAL supported output file.

## Interpolation algorithms[](#interpolation-algorithms "Link to this heading")

There are a number of interpolation algorithms to choose from.

More details about them can also be found in [GDAL Grid Tutorial](../tutorials/gdal_grid_tut.html#gdal-grid-tut)

### invdist[](#invdist "Link to this heading")

Inverse distance to a power. This is the default algorithm. It has the following
parameters:

* `power`: Weighting power (default 2.0).
* `smoothing`: Smoothing parameter (default 0.0).
* `radius1`: The first radius (X axis if rotation angle is 0)
  of the search ellipse. Set this parameter to zero to use the whole point array.
  Default is 0.0.
* `radius2`: The second radius (Y axis if rotation angle is 0)
  of the search ellipse. Set this parameter to zero to use the whole point array.
  Default is 0.0.
* `radius`: Set first and second radius (mutually exclusive with radius1 and radius2).
  Default is 0.0. Added in GDAL 3.6
* `angle`: Angle of search ellipse rotation in degrees
  (counter clockwise, default 0.0).
* `max_points`: Maximum number of data points to use. Do not
  search for more points than this number. This is only used if the search ellipse
  is set (both radii are non-zero). Zero means that all found points should
  be used. Default is 0.
* `min_points`: Minimum number of data points to use. If less
  amount of points found the grid node considered empty and will be filled with
  NODATA marker. This is only used if search ellipse is set (both radii are
  non-zero). Default is 0.
* `max_points_per_quadrant`: Maximum number of data points to use per quadrant.
  Default is 0. Added in GDAL 3.6.
  When specified, this actually uses invdistnn implementation.
* `min_points_per_quadrant`: Minimum number of data points to use per quadrant.
  Default is 0. Added in GDAL 3.6.
  When specified, this actually uses invdistnn implementation.
* `nodata`: NODATA marker to fill empty points (default
  0.0).

### invdistnn[](#invdistnn "Link to this heading")

Inverse distance to a power with nearest neighbor searching, ideal when
max\_points is used. It has following parameters:

* `power`: Weighting power (default 2.0).
* `smoothing`: Smoothing parameter (default 0.0).
* `radius`: The radius of the search circle, which should be
  non-zero. Default is 1.0.
* `max_points`: Maximum number of data points to use. Do not
  search for more points than this number. Found points will be ranked from
  nearest to furthest distance when weighting. Default is 12.
* `min_points`: Minimum number of data points to use. If less
  amount of points found the grid node is considered empty and will be filled
  with NODATA marker. Default is 0.
* `max_points_per_quadrant`: Maximum number of data points to use per quadrant.
  Default is 0. Added in GDAL 3.6.
  When specified, the algorithm will only take into account up to max\_points\_per\_quadrant
  points for each of the right-top, left-top, right-bottom and right-top quadrant
  relative to the point being interpolated.
* `min_points_per_quadrant`: Minimum number of data points to use per quadrant.
  Default is 0. Added in GDAL 3.6.
  If that number is not reached, the point being interpolated will be set with
  the NODATA marker.
  When specified, the algorithm will collect at least min\_points\_per\_quadrant
  points for each of the right-top, left-top, right-bottom and right-top quadrant
  relative to the point being interpolated.
* `nodata`: NODATA marker to fill empty points (default
  0.0).

When `min_points_per_quadrant` or `max_points_per_quadrant` is specified, the
search will start with the closest point to the point being interpolated
from the first quadrant, then the closest point to the point being interpolated
from the second quadrant, etc. up to the 4th quadrant, and will continue with
the next closest point in the first quadrant, etc. until `max_points` and/or
`max_points_per_quadrant` thresholds are reached.

### average[](#average "Link to this heading")

Moving average algorithm. It has following parameters:

* `radius1`: The first radius (X axis if rotation angle is 0)
  of search ellipse. Set this parameter to zero to use whole point array.
  Default is 0.0.
* `radius2`: The second radius (Y axis if rotation angle is 0)
  of search ellipse. Set this parameter to zero to use whole point array.
  Default is 0.0.
* `radius`: Set first and second radius (mutually exclusive with radius1 and radius2).
  Default is 0.0. Added in GDAL 3.6
* `angle`: Angle of search ellipse rotation in degrees
  (counter clockwise, default 0.0).
* `max_points`: Maximum number of data points to use. Do not
  search for more points than this number. Found points will be ranked from
  nearest to furthest distance when weighting. Default is 0. Added in GDAL 3.6
  Only taken into account if one or both of `min_points_per_quadrant` or `max_points_per_quadrant`
  is specified
* `min_points`: Minimum number of data points to use. If less
  amount of points found the grid node considered empty and will be filled with
  NODATA marker. Default is 0.
* `max_points_per_quadrant`: Maximum number of data points to use per quadrant.
  Default is 0. Added in GDAL 3.6.
  When specified, the algorithm will only take into account up to max\_points\_per\_quadrant
  points for each of the right-top, left-top, right-bottom and right-top quadrant
  relative to the point being interpolated.
* `min_points_per_quadrant`: Minimum number of data points to use per quadrant.
  Default is 0. Added in GDAL 3.6.
  If that number is not reached, the point being interpolated will be set with
  the NODATA marker.
  When specified, the algorithm will collect at least min\_points\_per\_quadrant
  points for each of the right-top, left-top, right-bottom and right-top quadrant
  relative to the point being interpolated.
* `nodata`: NODATA marker to fill empty points (default
  0.0).

Note, that it is essential to set search ellipse for moving average method. It
is a window that will be averaged when computing grid nodes values.

When `min_points_per_quadrant` or `max_points_per_quadrant` is specified, the
search will start with the closest point to the point being interpolated
from the first quadrant, then the closest point to the point being interpolated
from the second quadrant, etc. up to the 4th quadrant, and will continue with
the next closest point in the first quadrant, etc. until `max_points` and/or
`max_points_per_quadrant` thresholds are reached.

### nearest[](#nearest "Link to this heading")

Nearest neighbor algorithm. It has following parameters:

* `radius1`: The first radius (X axis if rotation angle is 0)
  of search ellipse. Set this parameter to zero to use whole point array.
  Default is 0.0.
* `radius2`: The second radius (Y axis if rotation angle is 0)
  of search ellipse. Set this parameter to zero to use whole point array.
  Default is 0.0.
* `radius`: Set first and second radius (mutually exclusive with radius1 and radius2).
  Default is 0.0. Added in GDAL 3.6
* `angle`: Angle of search ellipse rotation in degrees
  (counter clockwise, default 0.0).
* `nodata`: NODATA marker to fill empty points (default
  0.0).

### linear[](#linear "Link to this heading")

Linear interpolation algorithm.

The Linear method performs linear interpolation by computing a Delaunay
triangulation of the point cloud, finding in which triangle of the triangulation
the point is, and by doing linear interpolation from its barycentric coordinates
within the triangle.
If the point is not in any triangle, depending on the radius, the
algorithm will use the value of the nearest point or the nodata value.

It has following parameters:

* `radius`: In case the point to be interpolated does not fit
  into a triangle of the Delaunay triangulation, use that maximum distance to search a nearest
  neighbour, or use nodata otherwise. If set to -1, the search distance is infinite.
  If set to 0, nodata value will be always used. Default is -1.
* `nodata`: NODATA marker to fill empty points (default
  0.0).

## Data metrics[](#data-metrics "Link to this heading")

Besides the interpolation functionality **gdal\_grid** can be used to compute
some data metrics using the specified window and output grid geometry. These
metrics are:

* `minimum`: Minimum value found in grid node search ellipse.
* `maximum`: Maximum value found in grid node search ellipse.
* `range`: A difference between the minimum and maximum values
  found in grid node search ellipse.
* `count`: A number of data points found in grid node search ellipse.
* `average_distance`: An average distance between the grid
  node (center of the search ellipse) and all of the data points found in grid
  node search ellipse.
* `average_distance_pts`: An average distance between the data
  points found in grid node search ellipse. The distance between each pair of
  points within ellipse is calculated and average of all distances is set as a
  grid node value.

All the metrics have the same set of options:

* `radius1`: The first radius (X axis if rotation angle is 0)
  of search ellipse. Set this parameter to zero to use whole point array.
  Default is 0.0.
* `radius2`: The second radius (Y axis if rotation angle is 0)
  of search ellipse. Set this parameter to zero to use whole point array.
  Default is 0.0.
* `radius`: Set first and second radius (mutually exclusive with radius1 and radius2).
  Default is 0.0. Added in GDAL 3.6
* `angle`: Angle of search ellipse rotation in degrees
  (counter clockwise, default 0.0).
* `min_points`: Minimum number of data points to use. If less
  amount of points found the grid node considered empty and will be filled with
  NODATA marker. This is only used if search ellipse is set (both radii are
  non-zero). Default is 0.
* `max_points_per_quadrant`: Maximum number of data points to use per quadrant.
  Default is 0. Added in GDAL 3.6.
  When specified, the algorithm will only take into account up to max\_points\_per\_quadrant
  points for each of the right-top, left-top, right-bottom and right-top quadrant
  relative to the point being interpolated.
* `min_points_per_quadrant`: Minimum number of data points to use per quadrant.
  Default is 0. Added in GDAL 3.6.
  If that number is not reached, the point being interpolated will be set with
  the NODATA marker.
  When specified, the algorithm will collect at least min\_points\_per\_quadrant
  points for each of the right-top, left-top, right-bottom and right-top quadrant
  relative to the point being interpolated.
* `nodata`: NODATA marker to fill empty points (default
  0.0).

When `min_points_per_quadrant` or `max_points_per_quadrant` is specified, the
search will start with the closest point to the point being interpolated
from the first quadrant, then the closest point to the point being interpolated
from the second quadrant, etc. up to the 4th quadrant, and will continue with
the next closest point in the first quadrant, etc. until `max_points` and/or
`max_points_per_quadrant` thresholds are reached.

## Reading comma separated values[](#reading-comma-separated-values "Link to this heading")

Often you have a text file with a list of comma separated XYZ values to work
with (so called CSV file). You can easily use that kind of data source in
**gdal\_grid**. All you need is to create a virtual dataset header (VRT) for your CSV
file and use it as an input datasource for **gdal\_grid**. You can find details
on the VRT format on the [VRT -- OGR Virtual Format](../drivers/vector/vrt.html#vector-vrt) description page.

Here is a small example. Let's say we have a CSV file called *dem.csv*
containing

```
Easting,Northing,Elevation
86943.4,891957,139.13
87124.3,892075,135.01
86962.4,892321,182.04
87077.6,891995,135.01
...
```

For the above data we will create a *dem.vrt* header with the following
content:

```
<OGRVRTDataSource>
    <OGRVRTLayer name="dem">
        <SrcDataSource>dem.csv</SrcDataSource>
        <GeometryType>wkbPoint</GeometryType>
        <GeometryField encoding="PointFromColumns" x="Easting" y="Northing" z="Elevation"/>
    </OGRVRTLayer>
</OGRVRTDataSource>
```

This description specifies so called 2.5D geometry with three coordinates
X, Y and Z. The Z value will be used for interpolation. Now you can
use *dem.vrt* with all OGR programs (start with [ogrinfo](ogrinfo.html#ogrinfo) to test that
everything works fine). The datasource will contain a single layer called
*"dem"* filled with point features constructed from values in the CSV file.
Using this technique you can handle CSV files with more than three
columns, switch columns, etc. OK, now the final step:

```
gdal_grid dem.vrt demv.tif
```

Or, if we do not wish to use a VRT file:

```
gdal_grid -l dem -oo X_POSSIBLE_NAMES=Easting \
-oo Y_POSSIBLE_NAMES=Northing -zfield Elevation dem.csv dem.tif
```

If your CSV file does not contain column headers then it can be handled
in the VRT file in the following way:

```
<GeometryField encoding="PointFromColumns" x="field_1" y="field_2" z="field_3"/>
```

The [Comma Separated Value (.csv)](../drivers/vector/csv.html#vector-csv) description page contains
details on CSV format supported by GDAL/OGR.

## Creating multiband files[](#creating-multiband-files "Link to this heading")

Creating multiband files is not directly possible with gdal\_grid.
One might use gdal\_grid multiple times to create one band per file,
and then use [gdalbuildvrt](gdalbuildvrt.html#gdalbuildvrt) -separate and then [gdal\_translate](gdal_translate.html#gdal-translate):

```
gdal_grid ... 1.tif; gdal_grid ... 2.tif; gdal_grid ... 3.tif
gdalbuildvrt -separate 123.vrt 1.tif 2.tif 3.tif
gdal_translate 123.vrt 123.tif
```

Or just use [gdal\_merge](gdal_merge.html#gdal-merge), to combine the one-band files into a single one:

```
gdal_grid ... a.tif; gdal_grid ... b.tif; gdal_grid ... c.tif
gdal_merge -separate a.tif b.tif c.tif -o d.tif
```

## Return status code[](#return-status-code "Link to this heading")

The program returns status code 0 in case of success, and non-zero in case of
error (non-blocking errors emitted as warnings are considered as a successful
execution).

## C API[](#c-api "Link to this heading")

This utility is also callable from C with [`GDALGrid()`](../api/gdal_utils.html#_CPPv48GDALGridPKc12GDALDatasetHPK15GDALGridOptionsPi "GDALGrid").

## Examples[](#examples "Link to this heading")

### Example 1: Create a raster from a VRT datasource using inverse distance to a power[](#programs/gdal_grid-1 "Link to this heading")

```
gdal_grid -a invdist:power=2.0:smoothing=1.0 -txe 85000 89000 -tye 894000 890000 \
    -outsize 400 400 -of GTiff -ot Float64 -l dem dem.vrt dem.tiff
```

This example creates a raster TIFF file from the VRT datasource described in
[Reading comma separated values](#reading-comma-separated-values) section using the inverse distance to a power method.
Values to interpolate will be read from Z value of geometry record.

### Example 2: Read values to interpolate from an attribute field[](#programs/gdal_grid-2 "Link to this heading")

```
gdal_grid -zfield "Elevation" -a invdist:power=2.0:smoothing=1.0 -txe 85000 89000 \
    -tye 894000 890000 -outsize 400 400 -of GTiff -ot Float64 -l dem dem.vrt \
    dem.tiff --config GDAL_NUM_THREADS ALL_CPUS
```

This command does the same thing as the previous one, but reads values to
interpolate from the attribute field specified with **-zfield** option
instead of geometry record. So in this case X and Y coordinates are being
taken from geometry and Z is being taken from the *"Elevation"* field.
The [`GDAL_NUM_THREADS`](../user/configoptions.html#config-GDAL_NUM_THREADS) is also set to parallelize the computation.

<a id="https-gdal-org-en-stable-drivers-raster-cog-html"></a>

## Source: https://gdal.org/en/stable/drivers/raster/cog.html

# COG -- Cloud Optimized GeoTIFF generator[](#cog-cloud-optimized-geotiff-generator "Link to this heading")

Added in version 3.1.

Driver short name

COG

Driver built-in by default

This driver is built-in by default

This driver supports the creation of Cloud Optimized GeoTIFF (COG)

It essentially relies upon the [GTiff -- GeoTIFF File Format](gtiff.html#raster-gtiff) driver with the
`COPY_SRC_OVERVIEWS=YES` creation option, but automatically does the needed
preprocessing stages (reprojection if asked and creation of overviews on
imagery and/or mask) if not already
done, and also takes care of morphing the input dataset into the expected form
when using some compression types (for example a RGBA dataset will be transparently
converted to a RGB+mask dataset when selecting JPEG compression)

This driver is nominally used through the [`GDALDriver::CreateCopy()`](../../api/gdaldriver_cpp.html#_CPPv4N10GDALDriver10CreateCopyEPKcP11GDALDataseti12CSLConstList16GDALProgressFuncPv "GDALDriver::CreateCopy") method,
that natively does not support random writing but requires a source dataset
to be provided as input. During the writing process, if overviews are generated,
they will be created in a temporary dataset, requiring storage capacity
of roughly one third of the final file size, before being transferred to the
output file.
By default temporary files are created in the same directory as the final file,
if the target file system supports random writing and if the [`CPL_TMPDIR`](../../user/configoptions.html#config-CPL_TMPDIR)
configuration option is not set.

Starting with GDAL 3.13, the [`GDALDriver::Create()`](../../api/gdaldriver_cpp.html#_CPPv4N10GDALDriver6CreateEPKciii12GDALDataType12CSLConstList "GDALDriver::Create") method is also implemented,
by using a temporary GeoTIFF dataset, which means that at least twice the
final size of the file of storage capacity is required. Note that as the
temporary dataset uses lossless compression, if the final COG file uses lossy
compression, more temporary storage may be needed.

Validation whether a TIFF file is a valid COG file can be done with [gdal driver cog validate](../../programs/gdal_driver_cog_validate.html#gdal-driver-cog-validate).

## Driver capabilities[](#driver-capabilities "Link to this heading")

Supports Create()

Added in version 3.13.

Supports CreateCopy()

This driver supports the [`GDALDriver::CreateCopy()`](../../api/gdaldriver_cpp.html#_CPPv4N10GDALDriver10CreateCopyEPKcP11GDALDataseti12CSLConstList16GDALProgressFuncPv "GDALDriver::CreateCopy") operation

Supports Georeferencing

This driver supports georeferencing

Supports VirtualIO

This driver supports [virtual I/O operations (/vsimem/, etc.)](../../user/virtual_file_systems.html#virtual-file-systems)

## Creation Options[](#creation-options "Link to this heading")

Creation options can be specified in command-line tools using the syntax `-co <NAME>=<VALUE>` or by providing the appropriate arguments to [`GDALCreate()`](../../api/raster_c_api.html#_CPPv410GDALCreate11GDALDriverHPKciii12GDALDataType12CSLConstList "GDALCreate") (C) or [`Driver.Create`](../../api/python/raster_api.html#osgeo.gdal.Driver.Create "osgeo.gdal.Driver.Create") (Python).

### General creation options[](#general-creation-options "Link to this heading")

* **BLOCKSIZE=<integer>:**  Defaults to `512`. Sets the tile width and height in pixels. Must be divisible by 16.
* **INTERLEAVE=[BAND​/​PIXEL​/​TILE]:**  (GDAL >= 3.11) Set the interleaving to use. See [Multiband pixel organization (INTERLEAVE metadata item)](../../user/raster_data_model.html#raster-data-model-interleave-mode) for more details.
  + `PIXEL`: for each spatial block, one TIFF tile/strip gathering values for
    all bands is used . This matches the `contiguous` planar configuration in
    TIFF terminology.
    This is also known as a `BIP (Band Interleaved Per Pixel)` organization.
    Such method is the default, and may be slightly less
    efficient than BAND interleaving for some purposes, but some applications
    only support pixel interleaved TIFF files. On the other hand, image-based
    compression methods may perform better using PIXEL interleaving. For JPEG
    PHOTOMETRIC=YCbCr, pixel interleaving is required. It is also required for
    WebP compression.

    Prior to GDAL 3.11, INTERLEAVE=PIXEL was the only possible interleaving
    output by the COG driver.

    Assuming a pixel[band][y][x] indexed array, when using CreateCopy(),
    the pseudo code for the file disposition is:

    ```
    for y in 0 ... numberOfBlocksInHeight - 1:
        for x in 0 ... numberOfTilesInWidth - 1:
            for j in 0 ... blockHeight - 1:
                for i in 0 ... blockWidth -1:
                    start_new_strip_or_tile()
                    for band in 0 ... numberBands -1:
                        write(pixel[band][y*blockHeight+j][x*blockWidth+i])
                    end_new_strip_or_tile()
                end_for
            end_for
        end_for
    end_for
    ```
  + `BAND`: for each spatial block, one TIFF tile/strip is used for each band.
    This matches the contiguous `separate` configuration in TIFF terminology.
    This is also known as a `BSQ (Band SeQuential)` organization.

    In addition to that, when using CreateCopy(), data for the first band is
    written first, followed by data for the second band, etc.
    The pseudo code for the file disposition is:

    ```
    for y in 0 ... numberOfBlocksInHeight - 1:
        for x in 0 ... numberOfTilesInWidth - 1:
            start_new_strip_or_tile()
            for band in 0 ... numberBands -1:
                for j in 0 ... blockHeight - 1:
                    for i in 0 ... blockWidth -1:
                        write(pixel[band][y*blockHeight+j][x*blockWidth+i])
                    end_for
                end_for
            end_new_strip_or_tile()
        end_for
    end_for
    ```
  + `TILE` (added in 3.11): this is a sort of
    compromise between PIXEL and BAND, using the `separate` configuration,
    but where data for a same spatial block is written for all bands, before
    the data of the next spatial block.
    When the block height is 1, this is also known as a
    `BIL (Band Interleaved per Line)` organization.

    Such a layout may be useful for writing hyperspectral datasets (several
    hundred of bands), to get a compromise between efficient spatial query,
    and partial band selection.

    Assuming a pixel[band][y][x] indexed array, when using CreateCopy(),
    the pseudo code for the file disposition is:

    ```
    for y in 0 ... numberOfBlocksInHeight - 1:
        for x in 0 ... numberOfTilesInWidth - 1:
            for band in 0 ... numberBands -1:
                start_new_strip_or_tile()
                for j in 0 ... blockHeight - 1:
                    for i in 0 ... blockWidth -1:
                        write(pixel[band][y*blockHeight+j][x*blockWidth+i])
                    end_for
                end_for
                end_new_strip_or_tile()
            end_for
        end_for
    end_for
    ```

  Starting with GDAL 3.5, when copying from a source dataset with multiple bands
  which advertises a INTERLEAVE metadata item, if the INTERLEAVE creation option
  is not specified, the source dataset INTERLEAVE will be automatically taken
  into account, unless the COMPRESS creation option is specified.
* **COMPRESS=[NONE​/​LZW​/​JPEG​/​DEFLATE​/​ZSTD​/​WEBP​/​LERC​/​LERC\_DEFLATE​/​LERC\_ZSTD​/​LZMA]:**  Defaults to `LZW`. Set the compression to use.
  Defaults to `LZW` starting with GDAL 3.4 (default in previous version is `NONE`).
  + `JPEG` should generally only be used with
    Byte data (8 bit per channel). But if GDAL is built with internal libtiff and
    libjpeg, it is possible to read and write TIFF files with 12bit JPEG compressed TIFF
    files (seen as UInt16 bands with NBITS=12).
    For the COG driver, JPEG compression for 3 or 4-band images automatically
    selects the PHOTOMETRIC=YCBCR colorspace with a 4:2:2 subsampling of the Y,Cb,Cr
    components with the default INTERLEAVE=PIXEL.
    For a input dataset (single-band or 3-band), plus an alpha band,
    the alpha band will be converted as a 1-bit DEFLATE compressed mask.
  + `LZW`, `DEFLATE` and `ZSTD` compressions can be used with the PREDICTOR creation option.
  + `ZSTD` is available when using internal libtiff and if GDAL built against
    libzstd >=1.0, or if built against external libtiff with zstd support.
  + `WEBP` is available when using internal libtiff and if GDAL built against
    libwebp, or if built against external libtiff with WebP support.
    It can only be used with the default INTERLEAVE=PIXEL.
  + `LERC` is available when using internal libtiff.
  + `LERC_ZSTD` is available when `LERC` and `ZSTD` are available.
  + `JXL` is for JPEG-XL, and is only available when using internal libtiff and building GDAL against
    <https://github.com/libjxl/libjxl> . JXL compression may only be used on datasets with 4 bands or less.
    Option added in GDAL 3.4
* **LEVEL=<integer>:** DEFLATE/ZSTD/LERC\_DEFLATE/LERC\_ZSTD/LZMA compression level.
  A lower number will
  result in faster compression but less efficient compression rate.
  1 is the fastest.
  + For DEFLATE/LZMA, 9 is the slowest/higher compression rate
    (or 12 when using a libtiff with libdeflate support). The default is 6.
  + For ZSTD, 22 is the slowest/higher compression rate. The default is 9.
* **MAX\_Z\_ERROR=<threshold>:**  Defaults to `0`. Set the maximum error threshold on values
  for LERC/LERC\_DEFLATE/LERC\_ZSTD compression. The default is 0
  (lossless).
* **MAX\_Z\_ERROR\_OVERVIEW=<threshold>:**  (GDAL >= 3.8) Set the maximum error threshold on values
  for LERC/LERC\_DEFLATE/LERC\_ZSTD compression, on overviews.
  The default is the value of [`MAX_Z_ERROR`](#drivers/raster/cog-co-MAX_Z_ERROR)
* **QUALITY=<integer>:**  Defaults to `75`. JPEG/WEBP quality setting. A value of 100 is best
  quality (least compression), and 1 is worst quality (best compression).
  For WEBP, QUALITY=100 automatically turns on lossless mode.
* **JXL\_LOSSLESS=[YES​/​NO]:**  Defaults to `YES`. Set whether JPEG-XL compression should be lossless
  (YES) or lossy (NO). For lossy compression, the underlying data
  should be either gray, gray+alpha, rgb or rgb+alpha.
* **JXL\_EFFORT=1-9:**  Defaults to `5`. Level of effort for JPEG-XL compression.
  The higher, the smaller file and slower compression time.
* **JXL\_DISTANCE=0.01-25:**  Defaults to `1.0`. (Only applies when JXL\_LOSSLESS=NO)
  Distance level for lossy JPEG-XL compression.
  It is specified in multiples of a just-noticeable difference
  (cf [butteraugli](https://github.com/google/butteraugli) for the definition
  of the distance)
  That is, 0 is mathematically lossless, 1 should be visually lossless, and
  higher distances yield denser and denser files with lower and lower fidelity.
  The recommended range is [0.5,3].
* **JXL\_ALPHA\_DISTANCE=[-1​/​0​/​0.01-25]:**  (GDAL >= 3.7) Defaults to `-1`. (Only applies when JXL\_LOSSLESS=NO)
  (libjxl > 0.8.1)
  Distance level for alpha channel for lossy JPEG-XL compression.
  It is specified in multiples of a just-noticeable difference.
  (cf [butteraugli](https://github.com/google/butteraugli) for the definition
  of the distance)
  That is, 0 is mathematically lossless, 1 should be visually lossless, and
  higher distances yield denser and denser files with lower and lower fidelity.
  For lossy compression, the recommended range is [0.5,3].
  The default value is the special value -1.0, which means to use the same
  distance value as non-alpha channel (ie [`JXL_DISTANCE`](#drivers/raster/cog-co-JXL_DISTANCE)).
* **NUM\_THREADS=[<number\_of\_threads>​/​ALL\_CPUS]:** Enable multi-threaded compression by specifying the number of worker
  threads. Default is compression in the main thread. This also determines
  the number of threads used when reprojection is done with the [`TILING_SCHEME`](#drivers/raster/cog-co-TILING_SCHEME)
  or [`TARGET_SRS`](#drivers/raster/cog-co-TARGET_SRS) creation options. (Overview generation is also multithreaded since
  GDAL 3.2)
* **NBITS=<integer>:**  (GDAL >= 3.7) Create a file with less than 8 bits per sample by
  passing a value from 1 to 7. The apparent pixel type should be Byte.
  Values of n=9...15 (UInt16 type) and n=17...31
  (UInt32 type) are also accepted. n=16 is accepted for
  Float32 type to generate half-precision floating point values.
* **PREDICTOR=[YES​/​NO​/​STANDARD​/​FLOATING\_POINT]:**  Defaults to `NO`. Set the predictor for LZW,
  DEFLATE and ZSTD compression. If YES is specified, then
  standard predictor (Predictor=2) is used for integer data type,
  and floating-point predictor (Predictor=3) for floating point data type (in
  some circumstances, the standard predictor might perform better than the
  floating-point one on floating-point data). STANDARD or FLOATING\_POINT can
  also be used to select the precise algorithm wished.
* **BIGTIFF=[YES​/​NO​/​IF\_NEEDED​/​IF\_SAFER]:** Control whether the created
  file is a BigTIFF or a classic TIFF.
  + `YES` forces BigTIFF.
  + `NO` forces classic TIFF.
  + `IF_NEEDED` will only create a BigTIFF if it is clearly needed (in
    the uncompressed case, and image larger than 4GB. So no effect
    when using a compression).
  + `IF_SAFER` will create BigTIFF if the resulting file \*might\*
    exceed 4GB. Note: this is only a heuristics that might not always
    work depending on compression ratios.

  BigTIFF is a TIFF variant which can contain more than 4GiB of data
  (size of classic TIFF is limited by that value). This option is
  available if GDAL is built with libtiff library version 4.0 or
  higher. The default is IF\_NEEDED.

  When creating a new GeoTIFF with no compression, GDAL computes in
  advance the size of the resulting file. If that computed file size is
  over 4GiB, GDAL will automatically decide to create a BigTIFF file.
  However, when compression is used, it is not possible in advance to
  known the final size of the file, so classical TIFF will be chosen.
  In that case, the user must explicitly require the creation of a
  BigTIFF with BIGTIFF=YES if the final file is anticipated to be too
  big for classical TIFF format. If BigTIFF creation is not explicitly
  asked or guessed and the resulting file is too big for classical
  TIFF, libtiff will fail with an error message like
  "TIFFAppendToStrip:Maximum TIFF file size exceeded".
* **RESAMPLING=[NEAREST​/​AVERAGE​/​BILINEAR​/​CUBIC​/​CUBICSPLINE​/​LANCZOS​/​MODE​/​RMS]:** Resampling method used for overview generation or reprojection.
  For paletted images,
  NEAREST is used by default, otherwise it is CUBIC.
* **OVERVIEW\_RESAMPLING=[NEAREST​/​AVERAGE​/​BILINEAR​/​CUBIC​/​CUBICSPLINE​/​LANCZOS​/​MODE​/​RMS]:**  (GDAL >= 3.2) Resampling method used for overview generation.
  For paletted images, NEAREST is used by default, otherwise it is CUBIC.
  This overrides, for overview generation, the value of [`RESAMPLING`](#drivers/raster/cog-co-RESAMPLING) if it specified.
* **WARP\_RESAMPLING=[NEAREST​/​AVERAGE​/​BILINEAR​/​CUBIC​/​CUBICSPLINE​/​LANCZOS​/​MODE​/​RMS​/​MIN​/​MAX​/​MED​/​Q1​/​Q3]:**  (GDAL >= 3.2) Resampling method used for reprojection.
  For paletted images, NEAREST is used by default, otherwise it is CUBIC.
  This overrides, for reprojection, the value of [`RESAMPLING`](#drivers/raster/cog-co-RESAMPLING) if it specified.
* **OVERVIEWS=[AUTO​/​IGNORE\_EXISTING​/​FORCE\_USE\_EXISTING​/​NONE]:**  Defaults to `AUTO`. Describe the behavior
  regarding overview generation and use of source overviews.
  + `AUTO` (default): source overviews will be used if present.
    If not present, overviews will be automatically generated in the
    output file.
  + `IGNORE_EXISTING`: potential existing overviews on the source dataset will
    be ignored and new overviews will be automatically generated.
  + `FORCE_USE_EXISTING`: potential existing overviews on the source will
    be used.
    If there is no source overview, this is equivalent to specifying `NONE`.
  + `NONE`: potential source overviews will be ignored, and no overview will be
    generated.

    Note

    When using the gdal\_translate utility, source overviews will not be
    available if general options (i.e. options which are not creation options,
    like subsetting, etc.) are used.
* **OVERVIEW\_COUNT=<integer>:**  (GDAL >= 3.6) Number of overview levels to generate. This can be used to increase or decrease
  the number of levels in the COG file (when GDAL computes overviews from the
  full resolution dataset, that is when there are no source overviews or the user
  specifies [`OVERVIEWS=IGNORE_EXISTING`](#drivers/raster/cog-co-OVERVIEWS)), or decrease the number of levels copied
  from the source dataset (in [`OVERVIEWS=AUTO`](#drivers/raster/cog-co-OVERVIEWS) or `FORCE_USE_EXISTING` modes when
  there are such overviews in the source dataset).

  If not specified, the driver will use all the overviews available in the source raster,
  in [`OVERVIEWS=AUTO`](#drivers/raster/cog-co-OVERVIEWS) or `FORCE_USE_EXISTING` modes. In situations where GDAL generates
  overviews, the default number of overview levels is such that the dimensions of
  the smallest overview are smaller or equal to the [`BLOCKSIZE`](#drivers/raster/cog-co-BLOCKSIZE) value.
* **OVERVIEW\_COMPRESS=[AUTO​/​NONE​/​LZW​/​JPEG​/​DEFLATE​/​ZSTD​/​WEBP​/​LERC​/​LERC\_DEFLATE​/​LERC\_ZSTD​/​LZMA]:**  Defaults to `AUTO`. Set the compression method (see `COMPRESS`) to use when storing the overviews in the COG.

  By default (`AUTO`) the overviews will be created with the same compression method as the COG.
* **OVERVIEW\_QUALITY=<integer>:** JPEG/WEBP quality setting. A value of 100 is best
  quality (least compression), and 1 is worst quality (best compression).
  By default the overviews will be created with the same quality as the COG, unless
  the compression type is different then the default is 75.
* **OVERVIEW\_PREDICTOR=[YES​/​NO​/​STANDARD​/​FLOATING\_POINT]:** Set the predictor for LZW,
  DEFLATE and ZSTD overview compression. By default the overviews will be created with the
  same predictor as the COG, unless the compression type of the overview is different,
  then the default is NO.
* **GEOTIFF\_VERSION=[AUTO​/​1.0​/​1.1]:**  Defaults to `AUTO`. Select the version of
  the GeoTIFF standard used to encode georeferencing information. `1.0`
  corresponds to the original
  [1995, GeoTIFF Revision 1.0, by Ritter & Ruth](http://geotiff.maptools.org/spec/geotiffhome.html).
  `1.1` corresponds to the OGC standard 19-008, which is an evolution of 1.0,
  which clear ambiguities and fix inconsistencies mostly in the processing of
  the vertical part of a CRS.
  `AUTO` mode (default value) will generally select 1.0, unless the CRS to
  encode has a vertical component or is a 3D CRS, in which case 1.1 is used.

  Note

  Write support for GeoTIFF 1.1 requires libgeotiff 1.6.0 or later.
* **SPARSE\_OK=[TRUE​/​FALSE]:**  (GDAL >= 3.2) Defaults to `FALSE`. Should empty blocks be
  omitted on disk? When this option is set, any attempt of writing a
  block whose all pixels are 0 or the nodata value will cause it not to
  be written at all (unless there is a corresponding block already
  allocated in the file). Sparse files have 0 tile/strip offsets for
  blocks never written and save space; however, most non-GDAL packages
  cannot read such files.
  On the reading side, the presence of a omitted tile after a non-empty one
  may cause optimized readers to have to issue an extra GET request to the
  TileByteCounts array.
* **STATISTICS=[AUTO​/​YES​/​NO]:**  (GDAL >= 3.8) Defaults to `AUTO`. Whether band statistics should be included in the output file.
  In `AUTO` mode, they will be included only if available in the source
  dataset.
  If setting to `YES`, they will always be included.
  If setting to `NO`, they will be never included.

### Reprojection related creation options[](#reprojection-related-creation-options "Link to this heading")

* **TILING\_SCHEME=[CUSTOM​/​GoogleMapsCompatible​/​...]:**  Defaults to `CUSTOM`. If set to a value different than CUSTOM, the definition of the specified tiling
  scheme will be used to reproject the dataset to its CRS, select the resolution
  corresponding to the closest zoom level and align on tile boundaries at this
  resolution (the actual resolution can be controlled with the [`ZOOM_LEVEL`](#drivers/raster/cog-co-ZOOM_LEVEL) or
  [`ZOOM_LEVEL_STRATEGY`](#drivers/raster/cog-co-ZOOM_LEVEL_STRATEGY) options).

  The tile size indicated in the tiling scheme definition (generally
  256 pixels) will be used, unless the user has specified a value with the
  [`BLOCKSIZE`](#drivers/raster/cog-co-BLOCKSIZE) creation option, in which case the user specified one will be taken
  into account (that is if setting a higher value than 256, the original
  tiling scheme is modified to take into account the size of the HiDPi tiles).

  In non-CUSTOM mode, TARGET\_SRS, RES and EXTENT options are ignored.
  Starting with GDAL 3.2, the value of [`TILING_SCHEME`](#drivers/raster/cog-co-TILING_SCHEME) can also be the filename
  of a JSON file according to the [OGC Two Dimensional Tile Matrix Set standard](#ogc-two-dimensional-tile-matrix-set-standard),
  a URL to such file, the radical of a definition file in the GDAL data directory
  (e.g. `FOO` for a file named `tms_FOO.json`) or the inline JSON definition.
  The list of available tiling schemes can be obtained by looking at values of
  the TILING\_SCHEME option reported by `gdalinfo --format COG`.
* **ZOOM\_LEVEL=<integer>:**  (GDAL >= 3.5) Zoom level number (starting at 0 for
  coarsest zoom level). Only used for [`TILING_SCHEME`](#drivers/raster/cog-co-TILING_SCHEME) different from CUSTOM.
  If this option is specified, [`ZOOM_LEVEL_STRATEGY`](#drivers/raster/cog-co-ZOOM_LEVEL_STRATEGY) is ignored.
* **ZOOM\_LEVEL\_STRATEGY=[AUTO​/​LOWER​/​UPPER]:**  (GDAL >= 3.2) Defaults to `AUTO`. Strategy to determine
  zoom level. Only used for [`TILING_SCHEME`](#drivers/raster/cog-co-TILING_SCHEME) different from CUSTOM.
  LOWER will select the zoom level immediately below the
  theoretical computed non-integral zoom level, leading to subsampling.
  On the contrary, UPPER will select the immediately above zoom level,
  leading to oversampling. Defaults to AUTO which selects the closest
  zoom level.
* **TARGET\_SRS=value:** to force reprojection of the input dataset to another
  SRS. The string can be a WKT string, a EPSG:XXXX code or a PROJ string.
* **RES=value:** Set the resolution of the target raster, in the units of
  [`TARGET_SRS`](#drivers/raster/cog-co-TARGET_SRS). Only taken into account if [`TARGET_SRS`](#drivers/raster/cog-co-TARGET_SRS) is specified.
* **EXTENT=<minx,miny,maxx,maxy>:** Set the extent of the target raster, in the
  units of [`TARGET_SRS`](#drivers/raster/cog-co-TARGET_SRS). Only taken into account if [`TARGET_SRS`](#drivers/raster/cog-co-TARGET_SRS) is specified.
* **ALIGNED\_LEVELS=<integer>:** Number of resolution levels for which GeoTIFF tile and
  tiles defined in the tiling scheme match. When specifying this option, padding tiles will be
  added to the left and top sides of the target raster, when needed, so that
  a GeoTIFF tile matches with a tile of the tiling scheme.
  Only taken into account if [`TILING_SCHEME`](#drivers/raster/cog-co-TILING_SCHEME) is different from CUSTOM.
  Effect of this option is only visible when setting it at 2 or more, since the
  full resolution level is by default aligned with the tiling scheme.
  For a tiling scheme whose consecutive zoom level resolutions differ by a
  factor of 2, care must be taken in setting this value to a high number of
  levels, as up to 2^(ALIGNED\_LEVELS-1) tiles can be added in each dimension.
  The driver enforces a hard limit of 10.
* **ADD\_ALPHA=[YES​/​NO]:**  Defaults to `YES`. Whether an alpha band is added in case of reprojection.

## Update[](#update "Link to this heading")

Updating a COG file generally breaks part of the optimizations, but still
produces a valid GeoTIFF file. Starting with GDAL 3.8, to avoid undesired loss
of the COG characteristics, opening such a file in update mode will be rejected,
unless the IGNORE\_COG\_LAYOUT\_BREAK open option is also explicitly set to YES.

Note that a subset of operations are possible when opening a COG file in
read-only mode, like metadata edition (including statistics storage), that will
be stored in a auxiliary .aux.xml side-car file.

## File format details[](#file-format-details "Link to this heading")

### High level[](#high-level "Link to this heading")

A Cloud optimized GeoTIFF has the following characteristics:

* TIFF or BigTIFF file
* Tiled (512 pixels by default) for imagery, mask and overviews
* Overviews until the maximum dimension of the smallest overview level is
  lower than 512 pixels.
* Compressed or not
* Pixel interleaving for multi-band dataset
* Optimized layout of TIFF sections to minimize the number of GET requests
  needed by a reader doing random read access.

### Low level[](#low-level "Link to this heading")

A COG file is organized as the following (if using libtiff >= 4.0.11 or GDAL
internal libtiff. For other versions, the layout will be different and some of
the optimizations will not be available).

* TIFF/BigTIFF header/signature and pointer to first IFD (Image File Directory)
* "ghost area" with COG optimizations (see [Header ghost area](#header-ghost-area))
* IFD of the full resolution image, followed by TIFF tags values, excluding the
  TileOffsets and TileByteCounts arrays.
* IFD of the mask of the full resolution image, if present, followed by TIFF
  tags values, excluding the TileOffsets and TileByteCounts arrays.
* IFD of the first (largest in dimensions) overview level, if present
* ...
* IFD of the last (smallest) overview level, if present
* IFD of the first (largest in dimensions) overview level of the mask, if present
* ...
* IFD of the last (smallest) overview level of the mask, if present
* TileOffsets and TileByteCounts arrays of the above IFDs
* tile data of the smallest overview, if present (with each tile followed by the
  corresponding tile of mask data, if present),
  with [leader and trailer bytes](#cog-tile-data-leader-trailer)
* ...
* tile data of the largest overview, if present (interleaved with mask data if present)
* tile data of the full resolution image, if present (interleaved with corresponding mask data if present)

### Header ghost area[](#header-ghost-area "Link to this heading")

To describe the specific layout of COG files, a
description of the features used is located at the beginning of the file, so that
optimized readers (like GDAL) can use them and take shortcuts. Those features
are described as ASCII strings "hidden" just after the 8 first bytes of a
ClassicTIFF (or after the 16 first ones for a BigTIFF). That is the first IFD
starts just after those strings. It is completely valid to have *ghost*
areas like this in a TIFF file, and readers will normally skip over them. So
for a COG file with a transparency mask, those strings will be:

```
GDAL_STRUCTURAL_METADATA_SIZE=000174 bytes
LAYOUT=IFDS_BEFORE_DATA
BLOCK_ORDER=ROW_MAJOR
BLOCK_LEADER=SIZE_AS_UINT4
BLOCK_TRAILER=LAST_4_BYTES_REPEATED
KNOWN_INCOMPATIBLE_EDITION=NO
MASK_INTERLEAVED_WITH_IMAGERY=YES
```

Note

* A newline character \n is used to separate those strings.
* A space character is inserted after the newline following KNOWN\_INCOMPATIBLE\_EDITION=NO
* For a COG without mask, the MASK\_INTERLEAVED\_WITH\_IMAGERY item will not be present of course.

The ghost area starts with `GDAL_STRUCTURAL_METADATA_SIZE=XXXXXX bytes\n` (of
a fixed size of 43 bytes) where XXXXXX is a 6-digit number indicating the remaining
size of the section (that is starting after the linefeed character of this starting
line).

* `LAYOUT=IFDS_BEFORE_DATA`: the IFDs are located at the beginning of the file.
  GDAL will also makes sure that the tile index arrays are written
  just after the IFDs and before the imagery, so that a first range request of
  16 KB will always get all the IFDs
* `BLOCK_ORDER=ROW_MAJOR`: (strile is a contraction of 'strip or tile') the
  data for tiles is written in increasing tile id order. Future enhancements
  could possibly implement other layouts.
* `BLOCK_LEADER=SIZE_AS_UINT4`: each tile data is preceded by 4 bytes, in a
  *ghost* area as well, indicating the real tile size (in little endian order).
  See [Tile data leader and trailer](#tile-data-leader-and-trailer) for more details.
* `BLOCK_TRAILER=LAST_4_BYTES_REPEATED`: just after the tile data, the last 4
  bytes of the tile data are repeated. See [Tile data leader and trailer](#tile-data-leader-and-trailer) for more details.
* `KNOWN_INCOMPATIBLE_EDITION=NO`: when a COG is generated this is always
  written. If GDAL is then used to modify the COG file, as most of the changes
  done on an existing COG file, will break the optimized structure, GDAL will
  change this metadata item to KNOWN\_INCOMPATIBLE\_EDITION=YES, and issue a
  warning on writing, and when reopening such file, so that users know they have
  *broken* their COG file
* `MASK_INTERLEAVED_WITH_IMAGERY=YES`: indicates that mask data immediately
  follows imagery data. So when reading data at offset=TileOffset[i] - 4 and
  size=TileOffset[i+1]-TileOffset[i]+4, you'll get a buffer with:

  > + leader with imagery tile size (4 bytes)
  > + imagery data (starting at TileOffsets[i] and of size TileByteCounts[i])
  > + trailer of imagery (4 bytes)
  > + leader with mask tilesize (4 bytes)
  > + mask data (starting at mask.TileOffsets[i] and of size
  >   mask.TileByteCounts[i], but none of them actually need to be read)
  > + trailer of mask data (4 bytes)
  >
  > This is only written if INTERLEAVE=PIXEL.
* `INTERLEAVE=BAND` or `INTERLEAVE=TILE`: (GDAL >= 3.11)
  Reflects the value of the INTERLEAVE creation option.
  Omission implies INTERLEAVE=PIXEL.

Note

The content of the header ghost area can be retrieved by getting the
`GDAL_STRUCTURAL_METADATA` metadata item of the `TIFF` metadata domain
on the dataset object (with GetMetadataItem())

### Tile data leader and trailer[](#tile-data-leader-and-trailer "Link to this heading")

Each tile data is immediately preceded by a leader, consisting of a unsigned 4-byte integer,
in little endian order, giving the number of bytes of *payload* of the tile data
that follows it. This leader is *ghost* in the sense that the
TileOffsets[] array does not point to it, but points to the real payload. Hence
the offset of the leader is TileOffsets[i]-4.

For INTERLEAVE=PIXEL or INTERLEAVE=TILE, an optimized reader seeing the
`BLOCK_LEADER=SIZE_AS_UINT4` metadata item will thus look for TileOffset[i]
and TileOffset[i+1] to deduce it must fetch the data starting at
offset=TileOffset[i] - 4 and of size=TileOffset[i+1]-TileOffset[i]+4. It then
checks the 4 first bytes to see if the size in this leader marker is
consistent with TileOffset[i+1]-TileOffset[i]. When there is no mask, they
should normally be equal (modulo the size taken by BLOCK\_LEADER and
BLOCK\_TRAILER). In the case where there is a mask and
MASK\_INTERLEAVED\_WITH\_IMAGERY=YES, then the tile size indicated in the leader
will be < TileOffset[i+1]-TileOffset[i] since the data for the mask will
follow the imagery data (see MASK\_INTERLEAVED\_WITH\_IMAGERY=YES)

For INTERLEAVE=BAND, the above paragraph applies but the successor of tile i
is not tile i+1, but tile i+nTilesPerBand.

Each tile data is immediately followed by a trailer, consisting of the repetition
of the last 4 bytes of the payload of the tile data. The size of this trailer is
*not* included in the TileByteCounts[] array. The purpose of this trailer is forces
readers to be able to check if TIFF writers, not aware of those optimizations,
have modified the TIFF file in a way that breaks the optimizations. If an optimized reader
detects an inconsistency, it can then fallbacks to the regular/slower method of using
TileOffsets[i] + TileByteCounts[i].

## Examples[](#examples "Link to this heading")

### Example 1: Create a COG with gdalwarp[](#raster.cog-gdalwarp "Link to this heading")

```
$ gdalwarp src1.tif src2.tif out.tif -of COG
```

### Example 2: Create a Web Mercator COG with Google Maps–Compatible Tiling and JPEG Compression[](#drivers/raster/cog-2 "Link to this heading")

```
$ gdal_translate world.tif world_webmerc_cog.tif -of COG -co TILING_SCHEME=GoogleMapsCompatible -co COMPRESS=JPEG
```

### Example 3: Create a blank GeoTIFF from an existing file[](#drivers/raster/cog-3 "Link to this heading")

Use [`SPARSE_OK`](#drivers/raster/cog-co-SPARSE_OK) to create an empty file with the same georeferencing and tiling as the input,
without physically writing zero-filled tiles to disk. In this example, an input of size `7640 × 8133`
produces a ~4 KB file instead of ~242 MB.

Note sparse GeoTIFF files are not widely supported by non-GDAL software.

```
$ gdal raster create --like in.tif out.tif --of COG \
    --co SPARSE_OK=ON \
    --overwrite
```

## See Also[](#see-also "Link to this heading")

* [GTiff -- GeoTIFF File Format](gtiff.html#raster-gtiff) driver
* If your source dataset is an internally tiled geotiff with the desired georeferencing and compression,
  using [cogger](https://github.com/airbusgeo/cogger) (possibly along with gdaladdo to create overviews) will
  be much faster than the COG driver.

<a id="installed-api-introspected"></a>

## Installed Package API & Signatures (Introspected)

**Installed Version:** `3.13.3`  
**Local Package Path:** `C:\Users\emilb\Documents\GitHub\RayLabel\.pixi\envs\default\Lib\site-packages\osgeo\gdal.py`

<a id="introspect-osgeo-gdal"></a>
### `osgeo.gdal`

```python
osgeo.gdal: Initialize self.  See help(type(self)) for accurate signature.
```

<a id="introspect-osgeo-gdal-grid"></a>
### `osgeo.gdal.Grid`

```python
osgeo.gdal.Grid(destName, srcDS, **kwargs)
```

Create raster from the scattered data.

    Parameters
    ----------
    destName : any
        Output dataset name
    srcDS : any
        a Dataset object or a filename

<a id="introspect-osgeo-gdal-translate"></a>
### `osgeo.gdal.Translate`

```python
osgeo.gdal.Translate(destName, srcDS, **kwargs)
```

Convert a dataset.

    Parameters
    ----------
    destName : str
        Output dataset name
    srcDS : any
        a Dataset object or a filename

<a id="introspect-osgeo-gdal-warp"></a>
### `osgeo.gdal.Warp`

```python
osgeo.gdal.Warp(destNameOrDestDS, srcDSOrSrcDSTab, **kwargs)
```

Warp one or several datasets.

    Parameters
    ----------
    destNameOrDestDS : any
        Output dataset name or object.

        If passed as a dataset name, a potentially existing output dataset of

<a id="introspect-osgeo-gdal-getdriverbyname"></a>
### `osgeo.gdal.GetDriverByName`

```python
osgeo.gdal.GetDriverByName(*args)
```

<a id="introspect-osgeo-gdal-open"></a>
### `osgeo.gdal.Open`

```python
osgeo.gdal.Open(*args)
```

Opens a raster file as a :py:class:`Dataset` using default options.
    See :cpp:func:`GDALOpen`.
    For more control over how the file is opened, use :py:func:`OpenEx`.

<a id="introspect-osgeo-osr-spatialreference"></a>
### `osgeo.osr.SpatialReference`

```python
osgeo.osr.SpatialReference(*args, **kwargs)
```

Python proxy of an :cpp:class:`OGRSpatialReference`.

    Create a new spatial reference object. An empty object will be created
    unless exactly one of the following parameters is provided.

    Parameters

**Key Attributes & Methods:**

- `AddGuessedTOWGS84(self, *args)`
- `AutoIdentifyEPSG(self, *args)`
- `Clone(self, *args)`
- `CloneGeogCS(self, *args)`
- `ConvertToOtherProjection(self, *args)`
- `CopyGeogCSFrom(self, *args)`
- `DemoteTo2D(self, *args)`
- `EPSGTreatsAsLatLong(self, *args)`
- `EPSGTreatsAsNorthingEasting(self, *args)`
- `ExportToCF1(self, options={})`
- `ExportToCF1Units(self, *args)`
- `ExportToERM(self, *args)`
- `ExportToMICoordSys(self, *args)`
- `ExportToPCI(self, *args)`
- `ExportToPROJJSON(self, *args)`
- `ExportToPrettyWkt(self, *args)`
- `ExportToProj4(self, *args)`
- `ExportToUSGS(self, *args)`
- `ExportToWkt(self, *args)`
- `ExportToXML(self, *args)`

