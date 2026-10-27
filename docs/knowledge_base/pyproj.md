# pyproj — local API reference


<a id="https-pyproj4-github-io-pyproj-stable-api-crs-crs-html"></a>

## Source: https://pyproj4.github.io/pyproj/stable/api/crs/crs.html

# CRS[¶](#crs "Link to this heading")

## CRS[¶](#id2 "Link to this heading")

*class* pyproj.crs.CRS(*projparams: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *\*\*kwargs*)[[source]](../../_modules/pyproj/crs/crs.html#CRS)[¶](#pyproj.crs.CRS "Link to this definition")
:   A pythonic Coordinate Reference System manager.

    Added in version 2.0.0.

    See: [`proj_create()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_create "(in PROJ v9.6)")

    The functionality is based on other fantastic projects:

    * [rasterio](https://github.com/mapbox/rasterio/blob/c13f0943b95c0eaa36ff3f620bd91107aa67b381/rasterio/_crs.pyx)
    * [opendatacube](https://github.com/opendatacube/datacube-core/blob/83bae20d2a2469a6417097168fd4ede37fd2abe5/datacube/utils/geometry/_base.py)

    srs[¶](#pyproj.crs.CRS.srs "Link to this definition")
    :   The string form of the user input used to create the CRS.

        Type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    \_\_init\_\_(*projparams: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *\*\*kwargs*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.__init__)[¶](#pyproj.crs.CRS.__init__ "Link to this definition")
    :   Initialize a CRS class instance with:
        :   * PROJ string
            * Dictionary of PROJ parameters
            * PROJ keyword arguments for parameters
            * JSON string with PROJ parameters
            * CRS WKT string
            * An authority string [i.e. ‘epsg:4326’]
            * An EPSG integer code [i.e. 4326]
            * A tuple of (“auth\_name”: “auth\_code”) [i.e (‘epsg’, ‘4326’)]
            * An object with a to\_wkt method.
            * A [`pyproj.crs.CRS`](#pyproj.crs.CRS "pyproj.crs.CRS") class

        Example usage:

        ```
        >>> from pyproj import CRS
        >>> crs_utm = CRS.from_user_input(26915)
        >>> crs_utm
        <Projected CRS: EPSG:26915>
        Name: NAD83 / UTM zone 15N
        Axis Info [cartesian]:
        - E[east]: Easting (metre)
        - N[north]: Northing (metre)
        Area of Use:
        - name: North America - 96°W to 90°W and NAD83 by country
        - bounds: (-96.0, 25.61, -90.0, 84.0)
        Coordinate Operation:
        - name: UTM zone 15N
        - method: Transverse Mercator
        Datum: North American Datum 1983
        - Ellipsoid: GRS 1980
        - Prime Meridian: Greenwich

        >>> crs_utm.area_of_use.bounds
        (-96.0, 25.61, -90.0, 84.0)
        >>> crs_utm.ellipsoid
        ELLIPSOID["GRS 1980",6378137,298.257222101,
            LENGTHUNIT["metre",1],
            ID["EPSG",7019]]
        >>> crs_utm.ellipsoid.inverse_flattening
        298.257222101
        >>> crs_utm.ellipsoid.semi_major_metre
        6378137.0
        >>> crs_utm.ellipsoid.semi_minor_metre
        6356752.314140356
        >>> crs_utm.prime_meridian
        PRIMEM["Greenwich",0,
            ANGLEUNIT["degree",0.0174532925199433],
            ID["EPSG",8901]]
        >>> crs_utm.prime_meridian.unit_name
        'degree'
        >>> crs_utm.prime_meridian.unit_conversion_factor
        0.017453292519943295
        >>> crs_utm.prime_meridian.longitude
        0.0
        >>> crs_utm.datum
        DATUM["North American Datum 1983",
            ELLIPSOID["GRS 1980",6378137,298.257222101,
                LENGTHUNIT["metre",1]],
            ID["EPSG",6269]]
        >>> crs_utm.coordinate_system
        CS[Cartesian,2],
            AXIS["(E)",east,
                ORDER[1],
                LENGTHUNIT["metre",1,
                    ID["EPSG",9001]]],
            AXIS["(N)",north,
                ORDER[2],
                LENGTHUNIT["metre",1,
                    ID["EPSG",9001]]]
        >>> print(crs_utm.coordinate_operation.to_wkt(pretty=True))
        CONVERSION["UTM zone 15N",
            METHOD["Transverse Mercator",
                ID["EPSG",9807]],
            PARAMETER["Latitude of natural origin",0,
                ANGLEUNIT["degree",0.0174532925199433],
                ID["EPSG",8801]],
            PARAMETER["Longitude of natural origin",-93,
                ANGLEUNIT["degree",0.0174532925199433],
                ID["EPSG",8802]],
            PARAMETER["Scale factor at natural origin",0.9996,
                SCALEUNIT["unity",1],
                ID["EPSG",8805]],
            PARAMETER["False easting",500000,
                LENGTHUNIT["metre",1],
                ID["EPSG",8806]],
            PARAMETER["False northing",0,
                LENGTHUNIT["metre",1],
                ID["EPSG",8807]],
            ID["EPSG",16015]]
        >>> crs = CRS(proj='utm', zone=10, ellps='WGS84')
        >>> print(crs.to_wkt(pretty=True))
        PROJCRS["unknown",
            BASEGEOGCRS["unknown",
                DATUM["Unknown based on WGS84 ellipsoid",
                    ELLIPSOID["WGS 84",6378137,298.257223563,
                        LENGTHUNIT["metre",1],
                        ID["EPSG",7030]]],
                PRIMEM["Greenwich",0,
                    ANGLEUNIT["degree",0.0174532925199433],
                    ID["EPSG",8901]]],
            CONVERSION["UTM zone 10N",
                METHOD["Transverse Mercator",
                    ID["EPSG",9807]],
                PARAMETER["Latitude of natural origin",0,
                    ANGLEUNIT["degree",0.0174532925199433],
                    ID["EPSG",8801]],
                PARAMETER["Longitude of natural origin",-123,
                    ANGLEUNIT["degree",0.0174532925199433],
                    ID["EPSG",8802]],
                PARAMETER["Scale factor at natural origin",0.9996,
                    SCALEUNIT["unity",1],
                    ID["EPSG",8805]],
                PARAMETER["False easting",500000,
                    LENGTHUNIT["metre",1],
                    ID["EPSG",8806]],
                PARAMETER["False northing",0,
                    LENGTHUNIT["metre",1],
                    ID["EPSG",8807]],
                ID["EPSG",16010]],
            CS[Cartesian,2],
                AXIS["(E)",east,
                    ORDER[1],
                    LENGTHUNIT["metre",1,
                        ID["EPSG",9001]]],
                AXIS["(N)",north,
                    ORDER[2],
                    LENGTHUNIT["metre",1,
                        ID["EPSG",9001]]]]
        >>> geod = crs.get_geod()
        >>> f"+a={geod.a:.0f} +f={geod.f:.8f}"
        '+a=6378137 +f=0.00335281'
        >>> crs.is_projected
        True
        >>> crs.is_geographic
        False
        ```

    *property* area\_of\_use*: [AreaOfUse](../aoi.html#pyproj.aoi.AreaOfUse "pyproj.aoi.AreaOfUse") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.area_of_use "Link to this definition")
    :   returns: The area of use object with associated attributes.
        :rtype: AreaOfUse

    *property* axis\_info*: [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[Axis](coordinate_system.html#pyproj._crs.Axis "pyproj._crs.Axis")]*[¶](#pyproj.crs.CRS.axis_info "Link to this definition")
    :   Retrieves all relevant axis information in the CRS.
        If it is a Bound CRS, it gets the axis list from the Source CRS.
        If it is a Compound CRS, it gets the axis list from the Sub CRS list.

        Returns:
        :   The list of axis information.

        Return type:
        :   [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[Axis](coordinate_system.html#pyproj._crs.Axis "pyproj._crs.Axis")]

    *property* coordinate\_operation*: [CoordinateOperation](coordinate_operation.html#pyproj.crs.CoordinateOperation "pyproj._crs.CoordinateOperation") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.coordinate_operation "Link to this definition")
    :   Added in version 2.2.0.

        Return type:
        :   [CoordinateOperation](coordinate_operation.html#pyproj.crs.CoordinateOperation "pyproj.crs.CoordinateOperation")

    *property* coordinate\_system*: [CoordinateSystem](coordinate_system.html#pyproj.crs.CoordinateSystem "pyproj._crs.CoordinateSystem") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.coordinate_system "Link to this definition")
    :   Added in version 2.2.0.

        Return type:
        :   [CoordinateSystem](coordinate_system.html#pyproj.crs.CoordinateSystem "pyproj.crs.CoordinateSystem")

    cs\_to\_cf() → [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")][[source]](../../_modules/pyproj/crs/crs.html#CRS.cs_to_cf)[¶](#pyproj.crs.CRS.cs_to_cf "Link to this definition")
    :   Added in version 3.0.0.

        This converts all coordinate systems (cs) in the CRS
        to a list of Climate and Forecast (CF) Version 1.8 dicts.

        [Managing CRS to and from CF](../../build_crs_cf.html#build-crs-cf)

        Returns:
        :   CF-1.8 version of the coordinate systems.

        Return type:
        :   [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")]

    *property* datum*: [Datum](datum.html#pyproj.crs.Datum "pyproj._crs.Datum") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.datum "Link to this definition")
    :   Added in version 2.2.0.

        Return type:
        :   [Datum](datum.html#pyproj.crs.Datum "pyproj.crs.Datum")

    *property* ellipsoid*: [Ellipsoid](datum.html#pyproj.crs.Ellipsoid "pyproj._crs.Ellipsoid") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.ellipsoid "Link to this definition")
    :   Added in version 2.2.0.

        Returns:
        :   The ellipsoid object with associated attributes.

        Return type:
        :   [Ellipsoid](datum.html#pyproj.crs.Ellipsoid "pyproj.crs.Ellipsoid")

    equals(*other: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *ignore\_axis\_order: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*) → [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.equals)[¶](#pyproj.crs.CRS.equals "Link to this definition")
    :   Added in version 2.5.0.

        Check if the CRS objects are equivalent.

        Parameters:
        :   * **other** (*Any*) – Check if the other object is equivalent to this object.
              If the other object is not a CRS, it will try to create one.
              On Failure, it will return False.
            * **ignore\_axis\_order** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, it will compare the CRS class and ignore the axis order.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    *classmethod* from\_authority(*auth\_name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*, *code: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)")*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_authority)[¶](#pyproj.crs.CRS.from_authority "Link to this definition")
    :   Added in version 2.2.0.

        Make a CRS from an authority name and authority code

        Parameters:
        :   * **auth\_name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – The name of the authority.
            * **code** ([*int*](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") *or* [*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – The code used by the authority.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *static* from\_cf(*in\_cf: [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")*, *ellipsoidal\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *cartesian\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *vertical\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_cf)[¶](#pyproj.crs.CRS.from_cf "Link to this definition")
    :   Added in version 2.2.0.

        Added in version 3.0.0: ellipsoidal\_cs, cartesian\_cs, vertical\_cs

        This converts a Climate and Forecast (CF) Grid Mapping Version 1.8
        dict to a [`pyproj.crs.CRS`](#pyproj.crs.CRS "pyproj.crs.CRS") object.

        [Managing CRS to and from CF](../../build_crs_cf.html#build-crs-cf)

        Parameters:
        :   * **in\_cf** ([*dict*](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")) – CF version of the projection.
            * **ellipsoidal\_cs** (*Any**,* *optional*) – Input to create an Ellipsoidal Coordinate System.
              Anything accepted by [`pyproj.crs.CoordinateSystem.from_user_input()`](coordinate_system.html#pyproj.crs.CoordinateSystem.from_user_input "pyproj.crs.CoordinateSystem.from_user_input")
              or an Ellipsoidal Coordinate System created from [Coordinate Systems](coordinate_system.html#coordinate-system).
            * **cartesian\_cs** (*Any**,* *optional*) – Input to create a Cartesian Coordinate System.
              Anything accepted by [`pyproj.crs.CoordinateSystem.from_user_input()`](coordinate_system.html#pyproj.crs.CoordinateSystem.from_user_input "pyproj.crs.CoordinateSystem.from_user_input")
              or [`pyproj.crs.coordinate_system.Cartesian2DCS`](coordinate_system.html#pyproj.crs.coordinate_system.Cartesian2DCS "pyproj.crs.coordinate_system.Cartesian2DCS").
            * **vertical\_cs** (*Any**,* *optional*) – Input to create a Vertical Coordinate System accepted by
              [`pyproj.crs.CoordinateSystem.from_user_input()`](coordinate_system.html#pyproj.crs.CoordinateSystem.from_user_input "pyproj.crs.CoordinateSystem.from_user_input")
              or [`pyproj.crs.coordinate_system.VerticalCS`](coordinate_system.html#pyproj.crs.coordinate_system.VerticalCS "pyproj.crs.coordinate_system.VerticalCS")

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *classmethod* from\_dict(*proj\_dict: [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_dict)[¶](#pyproj.crs.CRS.from_dict "Link to this definition")
    :   Added in version 2.2.0.

        Make a CRS from a dictionary of PROJ parameters.

        Parameters:
        :   **proj\_dict** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – PROJ params in dict format.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *classmethod* from\_epsg(*code: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)")*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_epsg)[¶](#pyproj.crs.CRS.from_epsg "Link to this definition")
    :   Make a CRS from an EPSG code

        Parameters:
        :   **code** ([*int*](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") *or* [*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – An EPSG code.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *classmethod* from\_json(*crs\_json: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_json)[¶](#pyproj.crs.CRS.from_json "Link to this definition")
    :   Added in version 2.4.0.

        Create CRS from a CRS JSON string.

        Parameters:
        :   **crs\_json** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – CRS JSON string.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *classmethod* from\_json\_dict(*crs\_dict: [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_json_dict)[¶](#pyproj.crs.CRS.from_json_dict "Link to this definition")
    :   Added in version 2.4.0.

        Create CRS from a JSON dictionary.

        Parameters:
        :   **crs\_dict** ([*dict*](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")) – CRS dictionary.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *classmethod* from\_proj4(*in\_proj\_string: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_proj4)[¶](#pyproj.crs.CRS.from_proj4 "Link to this definition")
    :   Added in version 2.2.0.

        Make a CRS from a PROJ string

        Parameters:
        :   **in\_proj\_string** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – A PROJ string.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *classmethod* from\_string(*in\_crs\_string: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_string)[¶](#pyproj.crs.CRS.from_string "Link to this definition")
    :   Make a CRS from:

        Initialize a CRS class instance with:
        :   * PROJ string
            * JSON string with PROJ parameters
            * CRS WKT string
            * An authority string [i.e. ‘epsg:4326’]

        Parameters:
        :   **in\_crs\_string** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – An EPSG, PROJ, or WKT string.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *classmethod* from\_user\_input(*value: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *\*\*kwargs*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_user_input)[¶](#pyproj.crs.CRS.from_user_input "Link to this definition")
    :   Initialize a CRS class instance with:
        :   * PROJ string
            * Dictionary of PROJ parameters
            * PROJ keyword arguments for parameters
            * JSON string with PROJ parameters
            * CRS WKT string
            * An authority string [i.e. ‘epsg:4326’]
            * An EPSG integer code [i.e. 4326]
            * A tuple of (“auth\_name”: “auth\_code”) [i.e (‘epsg’, ‘4326’)]
            * An object with a to\_wkt method.
            * A [`pyproj.crs.CRS`](#pyproj.crs.CRS "pyproj.crs.CRS") class

        Parameters:
        :   **value** (*obj*) – A Python int, dict, or str.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *classmethod* from\_wkt(*in\_wkt\_string: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.from_wkt)[¶](#pyproj.crs.CRS.from_wkt "Link to this definition")
    :   Added in version 2.2.0.

        Make a CRS from a WKT string

        Parameters:
        :   **in\_wkt\_string** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – A WKT string.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *property* geodetic\_crs*: [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.geodetic_crs "Link to this definition")
    :   Added in version 2.2.0.

        Returns:
        :   The geodeticCRS / geographicCRS from the CRS.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    get\_geod() → [Geod](../geod.html#pyproj.Geod "pyproj.geod.Geod") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.get_geod)[¶](#pyproj.crs.CRS.get_geod "Link to this definition")
    :   Returns:
        :   Geod object based on the ellipsoid.

        Return type:
        :   [pyproj.geod.Geod](../geod.html#pyproj.Geod "pyproj.geod.Geod")

    get\_non\_deprecated() → [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")][[source]](../../_modules/pyproj/crs/crs.html#CRS.get_non_deprecated)[¶](#pyproj.crs.CRS.get_non_deprecated "Link to this definition")
    :   Added in version 3.7.0.

        Return a list of non-deprecated objects related to this.

        Return type:
        :   [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[CRS](#pyproj.crs.CRS "pyproj.crs.CRS")]

    *property* is\_bound*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.crs.CRS.is_bound "Link to this definition")
    :   returns: True if CRS is bound.
        :rtype: bool

    *property* is\_compound*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.crs.CRS.is_compound "Link to this definition")
    :   Added in version 3.1.0.

        Returns:
        :   True if CRS is compound.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    *property* is\_deprecated*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.crs.CRS.is_deprecated "Link to this definition")
    :   Added in version 3.7.0.

        Check if the CRS is deprecated

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    *property* is\_derived[¶](#pyproj.crs.CRS.is_derived "Link to this definition")
    :   Added in version 3.2.0.

        Returns:
        :   True if CRS is a Derived CRS.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    *property* is\_engineering*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.crs.CRS.is_engineering "Link to this definition")
    :   Added in version 2.2.0.

        Returns:
        :   True if CRS is local/engineering.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    is\_exact\_same(*other: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*) → [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.is_exact_same)[¶](#pyproj.crs.CRS.is_exact_same "Link to this definition")
    :   Check if the CRS objects are the exact same.

        Parameters:
        :   **other** (*Any*) – Check if the other CRS is the exact same to this object.
            If the other object is not a CRS, it will try to create one.
            On Failure, it will return False.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    *property* is\_geocentric*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.crs.CRS.is_geocentric "Link to this definition")
    :   This checks if the CRS is geocentric and
        takes into account if the CRS is bound.

        Returns:
        :   True if CRS is in geocentric (x/y) coordinates.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    *property* is\_geographic*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.crs.CRS.is_geographic "Link to this definition")
    :   This checks if the CRS is geographic.
        It will check if it has a geographic CRS
        in the sub CRS if it is a compound CRS and will check if
        the source CRS is geographic if it is a bound CRS.

        Returns:
        :   True if the CRS is in geographic (lon/lat) coordinates.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    *property* is\_projected*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.crs.CRS.is_projected "Link to this definition")
    :   This checks if the CRS is projected.
        It will check if it has a projected CRS
        in the sub CRS if it is a compound CRS and will check if
        the source CRS is projected if it is a bound CRS.

        Returns:
        :   True if CRS is projected.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    *property* is\_vertical*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.crs.CRS.is_vertical "Link to this definition")
    :   Added in version 2.2.0.

        This checks if the CRS is vertical.
        It will check if it has a vertical CRS
        in the sub CRS if it is a compound CRS and will check if
        the source CRS is vertical if it is a bound CRS.

        Returns:
        :   True if CRS is vertical.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    list\_authority(*auth\_name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *min\_confidence: [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") = 70*) → [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[AuthorityMatchInfo][[source]](../../_modules/pyproj/crs/crs.html#CRS.list_authority)[¶](#pyproj.crs.CRS.list_authority "Link to this definition")
    :   Added in version 3.2.0.

        Return the authority names and codes best matching the CRS.

        Example:

        ```
        >>> from pyproj import CRS
        >>> ccs = CRS("EPSG:4328")
        >>> ccs.list_authority()
        [AuthorityMatchInfo(auth_name='EPSG', code='4326', confidence=100)]
        ```

        If the CRS is bound, you can get an authority from
        the source CRS:

        ```
        >>> from pyproj import CRS
        >>> ccs = CRS("+proj=geocent +datum=WGS84 +towgs84=0,0,0")
        >>> ccs.list_authority()
        []
        >>> ccs.source_crs.list_authority()
        [AuthorityMatchInfo(auth_name='EPSG', code='4978', confidence=70)]
        >>> ccs == CRS.from_authorty('EPSG', '4978')
        False
        ```

        Parameters:
        :   * **auth\_name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *optional*) – The name of the authority to filter by.
            * **min\_confidence** ([*int*](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)")*,* *default=70*) – A value between 0-100 where 100 is the most confident.
              [Why does the EPSG code return when using EPSG:xxxx and not with +init=EPSG:xxxx?](../../gotchas.html#min-confidence)

        Returns:
        :   List of authority matches for the CRS.

        Return type:
        :   [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[AuthorityMatchInfo]

    *property* name*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*[¶](#pyproj.crs.CRS.name "Link to this definition")
    :   returns: The name of the CRS (from `proj_get_name()`).
        :rtype: str

    *property* prime\_meridian*: [PrimeMeridian](datum.html#pyproj.crs.PrimeMeridian "pyproj._crs.PrimeMeridian") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.prime_meridian "Link to this definition")
    :   Added in version 2.2.0.

        Returns:
        :   The prime meridian object with associated attributes.

        Return type:
        :   [PrimeMeridian](datum.html#pyproj.crs.PrimeMeridian "pyproj.crs.PrimeMeridian")

    *property* remarks*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*[¶](#pyproj.crs.CRS.remarks "Link to this definition")
    :   Added in version 2.4.0.

        Returns:
        :   Remarks about object.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    *property* scope*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*[¶](#pyproj.crs.CRS.scope "Link to this definition")
    :   Added in version 2.4.0.

        Returns:
        :   Scope of object.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    *property* source\_crs*: [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.source_crs "Link to this definition")
    :   The base CRS of a BoundCRS or a DerivedCRS/ProjectedCRS,
        or the source CRS of a CoordinateOperation.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *property* sub\_crs\_list*: [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")]*[¶](#pyproj.crs.CRS.sub_crs_list "Link to this definition")
    :   If the CRS is a compound CRS, it will return a list of sub CRS objects.

        Return type:
        :   [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[CRS](#pyproj.crs.CRS "pyproj.crs.CRS")]

    *property* target\_crs*: [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.target_crs "Link to this definition")
    :   Added in version 2.2.0.

        Returns:
        :   The hub CRS of a BoundCRS or the target CRS of a CoordinateOperation.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    to\_2d(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_2d)[¶](#pyproj.crs.CRS.to_2d "Link to this definition")
    :   Added in version 3.6.0.

        Convert the current CRS to the 2D version if it makes sense.

        Parameters:
        :   **name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *optional*) – CRS name. Defaults to use the name of the original CRS.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    to\_3d(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_3d)[¶](#pyproj.crs.CRS.to_3d "Link to this definition")
    :   Added in version 3.1.0.

        Convert the current CRS to the 3D version if it makes sense.

        New vertical axis attributes:
        :   * ellipsoidal height
            * oriented upwards
            * metre units

        Parameters:
        :   **name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *optional*) – CRS name. Defaults to use the name of the original CRS.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    to\_authority(*auth\_name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *min\_confidence: [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") = 70*)[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_authority)[¶](#pyproj.crs.CRS.to_authority "Link to this definition")
    :   Added in version 2.2.0.

        Return the authority name and code best matching the CRS
        or None if it a match is not found.

        Example:

        ```
        >>> from pyproj import CRS
        >>> ccs = CRS("EPSG:4328")
        >>> ccs.to_authority()
        ('EPSG', '4328')
        ```

        If the CRS is bound, you can get an authority from
        the source CRS:

        ```
        >>> from pyproj import CRS
        >>> ccs = CRS("+proj=geocent +datum=WGS84 +towgs84=0,0,0")
        >>> ccs.to_authority()
        >>> ccs.source_crs.to_authority()
        ('EPSG', '4978')
        >>> ccs == CRS.from_authorty('EPSG', '4978')
        False
        ```

        Parameters:
        :   * **auth\_name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *optional*) – The name of the authority to filter by.
            * **min\_confidence** ([*int*](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)")*,* *default=70*) – A value between 0-100 where 100 is the most confident.
              [Why does the EPSG code return when using EPSG:xxxx and not with +init=EPSG:xxxx?](../../gotchas.html#min-confidence)

        Returns:
        :   The best matching (<auth\_name>, <code>) for the confidence level.

        Return type:
        :   [tuple](https://docs.python.org/3/library/stdtypes.html#tuple "(in Python v3.13)")([str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)"), [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) or None

    to\_cf(*wkt\_version: [WktVersion](../enums.html#pyproj.enums.WktVersion "pyproj.enums.WktVersion") | [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = WktVersion.WKT2\_2019*, *errcheck: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*) → [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_cf)[¶](#pyproj.crs.CRS.to_cf "Link to this definition")
    :   Added in version 2.2.0.

        This converts a [`pyproj.crs.CRS`](#pyproj.crs.CRS "pyproj.crs.CRS") object
        to a Climate and Forecast (CF) Grid Mapping Version 1.8 dict.

        [Managing CRS to and from CF](../../build_crs_cf.html#build-crs-cf)

        Parameters:
        :   * **wkt\_version** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") *or* [*pyproj.enums.WktVersion*](../enums.html#pyproj.enums.WktVersion "pyproj.enums.WktVersion")) – Version of WKT supported by CRS.to\_wkt.
              Default is [`pyproj.enums.WktVersion.WKT2_2019`](../enums.html#pyproj.enums.WktVersion.WKT2_2019 "pyproj.enums.WktVersion.WKT2_2019").
            * **errcheck** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, will warn when parameters are ignored.

        Returns:
        :   CF-1.8 version of the projection.

        Return type:
        :   [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")

    to\_dict() → [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_dict)[¶](#pyproj.crs.CRS.to_dict "Link to this definition")
    :   Added in version 2.2.0.

        Converts the CRS to dictionary of PROJ parameters.

        Warning

        You will likely lose important projection
        information when converting to a PROJ string from
        another format. See: <https://proj.org/faq.html#what-is-the-best-format-for-describing-coordinate-reference-systems>

        Returns:
        :   PROJ params in dict format.

        Return type:
        :   [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")

    to\_epsg(*min\_confidence: [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") = 70*) → [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_epsg)[¶](#pyproj.crs.CRS.to_epsg "Link to this definition")
    :   Return the EPSG code best matching the CRS
        or None if it a match is not found.

        Example:

        ```
        >>> from pyproj import CRS
        >>> ccs = CRS("EPSG:4328")
        >>> ccs.to_epsg()
        4328
        ```

        If the CRS is bound, you can attempt to get an epsg code from
        the source CRS:

        ```
        >>> from pyproj import CRS
        >>> ccs = CRS("+proj=geocent +datum=WGS84 +towgs84=0,0,0")
        >>> ccs.to_epsg()
        >>> ccs.source_crs.to_epsg()
        4978
        >>> ccs == CRS.from_epsg(4978)
        False
        ```

        Parameters:
        :   **min\_confidence** ([*int*](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)")*,* *default=70*) – A value between 0-100 where 100 is the most confident.
            [Why does the EPSG code return when using EPSG:xxxx and not with +init=EPSG:xxxx?](../../gotchas.html#min-confidence)

        Returns:
        :   The best matching EPSG code matching the confidence level.

        Return type:
        :   [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") | None

    to\_json(*pretty: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *indentation: [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") = 2*) → [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_json)[¶](#pyproj.crs.CRS.to_json "Link to this definition")
    :   Added in version 2.4.0.

        Convert the object to a JSON string.

        Parameters:
        :   * **pretty** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, it will set the output to be a multiline string.
            * **indentation** ([*int*](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)")*,* *default=2*) – If pretty is True, it will set the width of the indentation.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    to\_json\_dict() → [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_json_dict)[¶](#pyproj.crs.CRS.to_json_dict "Link to this definition")
    :   Added in version 2.4.0.

        Convert the object to a JSON dictionary.

        Return type:
        :   [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")

    to\_proj4(*version: [ProjVersion](../enums.html#pyproj.enums.ProjVersion "pyproj.enums.ProjVersion") | [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") = ProjVersion.PROJ\_5*) → [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_proj4)[¶](#pyproj.crs.CRS.to_proj4 "Link to this definition")
    :   Convert the projection to a PROJ string.

        Warning

        You will likely lose important projection
        information when converting to a PROJ string from
        another format. See:
        <https://proj.org/faq.html#what-is-the-best-format-for-describing-coordinate-reference-systems>

        Parameters:
        :   **version** ([*pyproj.enums.ProjVersion*](../enums.html#pyproj.enums.ProjVersion "pyproj.enums.ProjVersion")) – The version of the PROJ string output.
            Default is [`pyproj.enums.ProjVersion.PROJ_4`](../enums.html#pyproj.enums.ProjVersion.PROJ_4 "pyproj.enums.ProjVersion.PROJ_4").

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    to\_string() → [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_string)[¶](#pyproj.crs.CRS.to_string "Link to this definition")
    :   Added in version 2.2.0.

        Convert the CRS to a string.

        It attempts to convert it to the authority string.
        Otherwise, it uses the string format of the user
        input to create the CRS.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    to\_wkt(*version: [WktVersion](../enums.html#pyproj.enums.WktVersion "pyproj.enums.WktVersion") | [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = WktVersion.WKT2\_2019*, *pretty: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *output\_axis\_rule: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CRS.to_wkt)[¶](#pyproj.crs.CRS.to_wkt "Link to this definition")
    :   Convert the projection to a WKT string.

        Version options:
        :   * WKT2\_2015
            * WKT2\_2015\_SIMPLIFIED
            * WKT2\_2019
            * WKT2\_2019\_SIMPLIFIED
            * WKT1\_GDAL
            * WKT1\_ESRI

        Added in version 3.6.0: output\_axis\_rule

        Parameters:
        :   * **version** ([*pyproj.enums.WktVersion*](../enums.html#pyproj.enums.WktVersion "pyproj.enums.WktVersion")*,* *optional*) – The version of the WKT output.
              Default is [`pyproj.enums.WktVersion.WKT2_2019`](../enums.html#pyproj.enums.WktVersion.WKT2_2019 "pyproj.enums.WktVersion.WKT2_2019").
            * **pretty** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, it will set the output to be a multiline string.
            * **output\_axis\_rule** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *optional**,* *default=None*) – If True, it will set the axis rule on any case. If false, never.
              None for AUTO, that depends on the CRS and version.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    *property* type\_name*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*[¶](#pyproj.crs.CRS.type_name "Link to this definition")
    :   returns: The name of the type of the CRS object.
        :rtype: str

    *property* utm\_zone*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CRS.utm_zone "Link to this definition")
    :   Added in version 2.6.0.

        Finds the UTM zone in a Projected CRS, Bound CRS, or Compound CRS

        Returns:
        :   The UTM zone number and letter if applicable.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | None

## GeographicCRS[¶](#geographiccrs "Link to this heading")

*class* pyproj.crs.GeographicCRS(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = 'undefined'*, *datum: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") = 'urn:ogc:def:ensemble:EPSG::6326'*, *ellipsoidal\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*)[[source]](../../_modules/pyproj/crs/crs.html#GeographicCRS)[¶](#pyproj.crs.GeographicCRS "Link to this definition")
:   Bases: [`CustomConstructorCRS`](#pyproj.crs.CustomConstructorCRS "pyproj.crs.crs.CustomConstructorCRS")

    Added in version 2.5.0.

    This class is for building a Geographic CRS

    \_\_init\_\_(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = 'undefined'*, *datum: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") = 'urn:ogc:def:ensemble:EPSG::6326'*, *ellipsoidal\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#GeographicCRS.__init__)[¶](#pyproj.crs.GeographicCRS.__init__ "Link to this definition")
    :   Parameters:
        :   * **name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *default="undefined"*) – Name of the CRS.
            * **datum** (Any, default=”<urn:ogc:def:ensemble:EPSG::6326>”) – Anything accepted by [`pyproj.crs.Datum.from_user_input()`](datum.html#pyproj.crs.Datum.from_user_input "pyproj.crs.Datum.from_user_input") or
              a [`pyproj.crs.datum.CustomDatum`](datum.html#pyproj.crs.datum.CustomDatum "pyproj.crs.datum.CustomDatum").
            * **ellipsoidal\_cs** (*Any**,* *optional*) – Input to create an Ellipsoidal Coordinate System.
              Anything accepted by [`pyproj.crs.CoordinateSystem.from_user_input()`](coordinate_system.html#pyproj.crs.CoordinateSystem.from_user_input "pyproj.crs.CoordinateSystem.from_user_input")
              or an Ellipsoidal Coordinate System created from [Coordinate Systems](coordinate_system.html#coordinate-system).

## DerivedGeographicCRS[¶](#derivedgeographiccrs "Link to this heading")

*class* pyproj.crs.DerivedGeographicCRS(*base\_crs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *conversion: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *ellipsoidal\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = 'undefined'*)[[source]](../../_modules/pyproj/crs/crs.html#DerivedGeographicCRS)[¶](#pyproj.crs.DerivedGeographicCRS "Link to this definition")
:   Bases: [`CustomConstructorCRS`](#pyproj.crs.CustomConstructorCRS "pyproj.crs.crs.CustomConstructorCRS")

    Added in version 2.5.0.

    This class is for building a Derived Geographic CRS

    \_\_init\_\_(*base\_crs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *conversion: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *ellipsoidal\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = 'undefined'*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#DerivedGeographicCRS.__init__)[¶](#pyproj.crs.DerivedGeographicCRS.__init__ "Link to this definition")
    :   Parameters:
        :   * **base\_crs** (*Any*) – Input to create the Geodetic CRS, a [`GeographicCRS`](#pyproj.crs.GeographicCRS "pyproj.crs.GeographicCRS") or
              anything accepted by [`pyproj.crs.CRS.from_user_input()`](#pyproj.crs.CRS.from_user_input "pyproj.crs.CRS.from_user_input").
            * **conversion** (*Any*) – Anything accepted by [`pyproj.crs.CoordinateSystem.from_user_input()`](coordinate_system.html#pyproj.crs.CoordinateSystem.from_user_input "pyproj.crs.CoordinateSystem.from_user_input")
              or a conversion from [Coordinate Operations](coordinate_operation.html#coordinate-operation).
            * **ellipsoidal\_cs** (*Any**,* *optional*) – Input to create an Ellipsoidal Coordinate System.
              Anything accepted by [`pyproj.crs.CoordinateSystem.from_user_input()`](coordinate_system.html#pyproj.crs.CoordinateSystem.from_user_input "pyproj.crs.CoordinateSystem.from_user_input")
              or an Ellipsoidal Coordinate System created from [Coordinate Systems](coordinate_system.html#coordinate-system).
            * **name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *default="undefined"*) – Name of the CRS.

## GeocentricCRS[¶](#geocentriccrs "Link to this heading")

*class* pyproj.crs.GeocentricCRS(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = 'undefined'*, *datum: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") = 'urn:ogc:def:datum:EPSG::6326'*)[[source]](../../_modules/pyproj/crs/crs.html#GeocentricCRS)[¶](#pyproj.crs.GeocentricCRS "Link to this definition")
:   Bases: [`CustomConstructorCRS`](#pyproj.crs.CustomConstructorCRS "pyproj.crs.crs.CustomConstructorCRS")

    Added in version 3.2.0.

    This class is for building a Geocentric CRS

    \_\_init\_\_(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = 'undefined'*, *datum: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") = 'urn:ogc:def:datum:EPSG::6326'*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#GeocentricCRS.__init__)[¶](#pyproj.crs.GeocentricCRS.__init__ "Link to this definition")
    :   Parameters:
        :   * **name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *default="undefined"*) – Name of the CRS.
            * **datum** (Any, default=”<urn:ogc:def:datum:EPSG::6326>”) – Anything accepted by [`pyproj.crs.Datum.from_user_input()`](datum.html#pyproj.crs.Datum.from_user_input "pyproj.crs.Datum.from_user_input") or
              a [`pyproj.crs.datum.CustomDatum`](datum.html#pyproj.crs.datum.CustomDatum "pyproj.crs.datum.CustomDatum").

## ProjectedCRS[¶](#projectedcrs "Link to this heading")

*class* pyproj.crs.ProjectedCRS(*conversion: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = 'undefined'*, *cartesian\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *geodetic\_crs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*)[[source]](../../_modules/pyproj/crs/crs.html#ProjectedCRS)[¶](#pyproj.crs.ProjectedCRS "Link to this definition")
:   Bases: [`CustomConstructorCRS`](#pyproj.crs.CustomConstructorCRS "pyproj.crs.crs.CustomConstructorCRS")

    Added in version 2.5.0.

    This class is for building a Projected CRS.

    \_\_init\_\_(*conversion: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = 'undefined'*, *cartesian\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *geodetic\_crs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#ProjectedCRS.__init__)[¶](#pyproj.crs.ProjectedCRS.__init__ "Link to this definition")
    :   Parameters:
        :   * **conversion** (*Any*) – Anything accepted by [`pyproj.crs.CoordinateSystem.from_user_input()`](coordinate_system.html#pyproj.crs.CoordinateSystem.from_user_input "pyproj.crs.CoordinateSystem.from_user_input")
              or a conversion from [Coordinate Operations](coordinate_operation.html#coordinate-operation).
            * **name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *optional*) – The name of the Projected CRS. Default is undefined.
            * **cartesian\_cs** (*Any**,* *optional*) – Input to create a Cartesian Coordinate System.
              Anything accepted by [`pyproj.crs.CoordinateSystem.from_user_input()`](coordinate_system.html#pyproj.crs.CoordinateSystem.from_user_input "pyproj.crs.CoordinateSystem.from_user_input")
              or [`pyproj.crs.coordinate_system.Cartesian2DCS`](coordinate_system.html#pyproj.crs.coordinate_system.Cartesian2DCS "pyproj.crs.coordinate_system.Cartesian2DCS").
            * **geodetic\_crs** (*Any**,* *optional*) – Input to create the Geodetic CRS, a [`GeographicCRS`](#pyproj.crs.GeographicCRS "pyproj.crs.GeographicCRS") or
              anything accepted by [`pyproj.crs.CRS.from_user_input()`](#pyproj.crs.CRS.from_user_input "pyproj.crs.CRS.from_user_input").

## VerticalCRS[¶](#verticalcrs "Link to this heading")

*class* pyproj.crs.VerticalCRS(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*, *datum: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *vertical\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *geoid\_model: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*)[[source]](../../_modules/pyproj/crs/crs.html#VerticalCRS)[¶](#pyproj.crs.VerticalCRS "Link to this definition")
:   Bases: [`CustomConstructorCRS`](#pyproj.crs.CustomConstructorCRS "pyproj.crs.crs.CustomConstructorCRS")

    Added in version 2.5.0.

    This class is for building a Vertical CRS.

    Warning

    geoid\_model support only exists in PROJ >= 6.3.0

    \_\_init\_\_(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*, *datum: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *vertical\_cs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *geoid\_model: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#VerticalCRS.__init__)[¶](#pyproj.crs.VerticalCRS.__init__ "Link to this definition")
    :   Parameters:
        :   * **name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – The name of the Vertical CRS (e.g. NAVD88 height).
            * **datum** (*Any*) – Anything accepted by [`pyproj.crs.Datum.from_user_input()`](datum.html#pyproj.crs.Datum.from_user_input "pyproj.crs.Datum.from_user_input")
            * **vertical\_cs** (*Any**,* *optional*) – Input to create a Vertical Coordinate System accepted by
              [`pyproj.crs.CoordinateSystem.from_user_input()`](coordinate_system.html#pyproj.crs.CoordinateSystem.from_user_input "pyproj.crs.CoordinateSystem.from_user_input")
              or [`pyproj.crs.coordinate_system.VerticalCS`](coordinate_system.html#pyproj.crs.coordinate_system.VerticalCS "pyproj.crs.coordinate_system.VerticalCS")
            * **geoid\_model** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *optional*) – The name of the GEOID Model (e.g. GEOID12B).

## BoundCRS[¶](#boundcrs "Link to this heading")

*class* pyproj.crs.BoundCRS(*source\_crs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *target\_crs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *transformation: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*)[[source]](../../_modules/pyproj/crs/crs.html#BoundCRS)[¶](#pyproj.crs.BoundCRS "Link to this definition")
:   Bases: [`CustomConstructorCRS`](#pyproj.crs.CustomConstructorCRS "pyproj.crs.crs.CustomConstructorCRS")

    Added in version 2.5.0.

    This class is for building a Bound CRS.

    \_\_init\_\_(*source\_crs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *target\_crs: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *transformation: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#BoundCRS.__init__)[¶](#pyproj.crs.BoundCRS.__init__ "Link to this definition")
    :   Parameters:
        :   * **source\_crs** (*Any*) – Input to create a source CRS.
            * **target\_crs** (*Any*) – Input to create the target CRS.
            * **transformation** (*Any*) – Input to create the transformation.

## CompoundCRS[¶](#compoundcrs "Link to this heading")

*class* pyproj.crs.CompoundCRS(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*, *components: [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")]*)[[source]](../../_modules/pyproj/crs/crs.html#CompoundCRS)[¶](#pyproj.crs.CompoundCRS "Link to this definition")
:   Bases: [`CustomConstructorCRS`](#pyproj.crs.CustomConstructorCRS "pyproj.crs.crs.CustomConstructorCRS")

    Added in version 2.5.0.

    This class is for building a Compound CRS.

    \_\_init\_\_(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*, *components: [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")]*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../../_modules/pyproj/crs/crs.html#CompoundCRS.__init__)[¶](#pyproj.crs.CompoundCRS.__init__ "Link to this definition")
    :   Parameters:
        :   * **name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – The name of the Compound CRS.
            * **components** ([*list*](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")*[**Any**]**,* *optional*) – List of CRS to create a Compound Coordinate System.
              List of anything accepted by [`pyproj.crs.CRS.from_user_input()`](#pyproj.crs.CRS.from_user_input "pyproj.crs.CRS.from_user_input")

## CustomConstructorCRS[¶](#customconstructorcrs "Link to this heading")

*class* pyproj.crs.CustomConstructorCRS(*projparams: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *\*\*kwargs*)[[source]](../../_modules/pyproj/crs/crs.html#CustomConstructorCRS)[¶](#pyproj.crs.CustomConstructorCRS "Link to this definition")
:   Bases: [`CRS`](#pyproj.crs.CRS "pyproj.crs.crs.CRS")

    This class is a base class for CRS classes
    that use a different constructor than the main CRS class.

    Added in version 3.2.0.

    See: <https://github.com/pyproj4/pyproj/issues/847>

    *classmethod* from\_user\_input(*value: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *\*\*kwargs*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CustomConstructorCRS.from_user_input)[¶](#pyproj.crs.CustomConstructorCRS.from_user_input "Link to this definition")
    :   Initialize a CRS class instance with:
        :   * PROJ string
            * Dictionary of PROJ parameters
            * PROJ keyword arguments for parameters
            * JSON string with PROJ parameters
            * CRS WKT string
            * An authority string [i.e. ‘epsg:4326’]
            * An EPSG integer code [i.e. 4326]
            * A tuple of (“auth\_name”: “auth\_code”) [i.e (‘epsg’, ‘4326’)]
            * An object with a to\_wkt method.
            * A [`pyproj.crs.CRS`](#pyproj.crs.CRS "pyproj.crs.CRS") class

        Parameters:
        :   **value** (*obj*) – A Python int, dict, or str.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *property* geodetic\_crs*: [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CustomConstructorCRS.geodetic_crs "Link to this definition")
    :   Added in version 2.2.0.

        Returns:
        :   The geodeticCRS / geographicCRS from the CRS.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *property* source\_crs*: [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CustomConstructorCRS.source_crs "Link to this definition")
    :   The base CRS of a BoundCRS or a DerivedCRS/ProjectedCRS,
        or the source CRS of a CoordinateOperation.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    *property* sub\_crs\_list*: [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")]*[¶](#pyproj.crs.CustomConstructorCRS.sub_crs_list "Link to this definition")
    :   If the CRS is a compound CRS, it will return a list of sub CRS objects.

        Return type:
        :   [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[CRS](#pyproj.crs.CRS "pyproj.crs.CRS")]

    *property* target\_crs*: [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.crs.CustomConstructorCRS.target_crs "Link to this definition")
    :   Added in version 2.2.0.

        Returns:
        :   The hub CRS of a BoundCRS or the target CRS of a CoordinateOperation.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

    to\_3d(*name: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [CRS](#pyproj.crs.CRS "pyproj.crs.crs.CRS")[[source]](../../_modules/pyproj/crs/crs.html#CustomConstructorCRS.to_3d)[¶](#pyproj.crs.CustomConstructorCRS.to_3d "Link to this definition")
    :   Added in version 3.1.0.

        Convert the current CRS to the 3D version if it makes sense.

        New vertical axis attributes:
        :   * ellipsoidal height
            * oriented upwards
            * metre units

        Parameters:
        :   **name** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *optional*) – CRS name. Defaults to use the name of the original CRS.

        Return type:
        :   [CRS](#pyproj.crs.CRS "pyproj.crs.CRS")

## is\_wkt[¶](#is-wkt "Link to this heading")

pyproj.crs.is\_wkt(*str proj\_string*)[¶](#pyproj.crs.is_wkt "Link to this definition")
:   Added in version 2.0.0.

    Check if the input projection string is in the Well-Known Text format.

    Parameters:
    :   **proj\_string** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – The projection string.

    Returns:
    :   **bool**

    Return type:
    :   True if the string is in the Well-Known Text format

## is\_proj[¶](#is-proj "Link to this heading")

pyproj.crs.is\_proj(*str proj\_string*)[¶](#pyproj.crs.is_proj "Link to this definition")
:   Added in version 2.2.2.

    Check if the input projection string is in the PROJ format.

    Parameters:
    :   **proj\_string** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – The projection string.

    Returns:
    :   **bool**

    Return type:
    :   True if the string is in the PROJ format

<a id="https-pyproj4-github-io-pyproj-stable-api-transformer-html"></a>

## Source: https://pyproj4.github.io/pyproj/stable/api/transformer.html

# Transformer[¶](#transformer "Link to this heading")

The pyproj.Transformer has the capabilities of performing 2D, 3D, and 4D (time)
transformations. It can do anything that the PROJ command line programs
[proj](https://proj.org/en/stable/apps/proj.html#proj "(in PROJ v9.6)"), [cs2cs](https://proj.org/en/stable/apps/cs2cs.html#cs2cs "(in PROJ v9.6)"), and [cct](https://proj.org/en/stable/apps/cct.html#cct "(in PROJ v9.6)") can do.
This means that it allows translation between any pair of definable coordinate systems,
including support for datum transformation.

Warning

The axis order may be swapped if the source and destination
CRS’s are defined as having the first coordinate component point in a
northerly direction (See PROJ FAQ on
[axis order](https://proj.org/faq.html#why-is-the-axis-ordering-in-proj-not-consistent)).
You can check the axis order with the [`pyproj.crs.CRS`](crs/crs.html#pyproj.crs.CRS "pyproj.crs.CRS") class. If you prefer to
keep your axis order as always x,y, you can use the always\_xy option when
creating the [`pyproj.transformer.Transformer`](#pyproj.transformer.Transformer "pyproj.transformer.Transformer").

## pyproj.Transformer[¶](#pyproj-transformer "Link to this heading")

*class* pyproj.transformer.Transformer(*transformer\_maker: TransformerMaker | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*)[[source]](../_modules/pyproj/transformer.html#Transformer)[¶](#pyproj.transformer.Transformer "Link to this definition")
:   The Transformer class is for facilitating re-using
    transforms without needing to re-create them. The goal
    is to make repeated transforms faster.

    Additionally, it provides multiple methods for initialization.

    Added in version 2.1.0.

    *property* accuracy*: [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.accuracy "Link to this definition")
    :   Expected accuracy of the transformation. -1 if unknown.

        Type:
        :   [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")

    *property* area\_of\_use*: [AreaOfUse](aoi.html#pyproj.aoi.AreaOfUse "pyproj.aoi.AreaOfUse")*[¶](#pyproj.transformer.Transformer.area_of_use "Link to this definition")
    :   Added in version 2.3.0.

        Returns:
        :   The area of use object with associated attributes.

        Return type:
        :   [AreaOfUse](aoi.html#pyproj.aoi.AreaOfUse "pyproj.aoi.AreaOfUse")

    *property* definition*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.definition "Link to this definition")
    :   Definition of the projection.

        Type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    *property* description*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.description "Link to this definition")
    :   Description of the projection.

        Type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    *static* from\_crs(*crs\_from: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *crs\_to: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *always\_xy: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *area\_of\_interest: [AreaOfInterest](aoi.html#pyproj.aoi.AreaOfInterest "pyproj.aoi.AreaOfInterest") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *authority: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *accuracy: [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *allow\_ballpark: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *force\_over: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *only\_best: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [Transformer](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")[[source]](../_modules/pyproj/transformer.html#Transformer.from_crs)[¶](#pyproj.transformer.Transformer.from_crs "Link to this definition")
    :   Make a Transformer from a [`pyproj.crs.CRS`](crs/crs.html#pyproj.crs.CRS "pyproj.crs.CRS") or input used to create one.

        See:

        * [`proj_create_crs_to_crs()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_create_crs_to_crs "(in PROJ v9.6)")
        * [`proj_create_crs_to_crs_from_pj()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_create_crs_to_crs_from_pj "(in PROJ v9.6)")

        Added in version 2.2.0: always\_xy

        Added in version 2.3.0: area\_of\_interest

        Added in version 3.1.0: authority, accuracy, allow\_ballpark

        Added in version 3.4.0: force\_over

        Added in version 3.5.0: only\_best

        Parameters:
        :   * **crs\_from** ([*pyproj.crs.CRS*](crs/crs.html#pyproj.crs.CRS "pyproj.crs.CRS") *or* *input used to create one*) – Projection of input data.
            * **crs\_to** ([*pyproj.crs.CRS*](crs/crs.html#pyproj.crs.CRS "pyproj.crs.CRS") *or* *input used to create one*) – Projection of output data.
            * **always\_xy** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If true, the transform method will accept as input and return as output
              coordinates using the traditional GIS order, that is longitude, latitude
              for geographic CRS and easting, northing for most projected CRS.
            * **area\_of\_interest** ([`AreaOfInterest`](aoi.html#pyproj.aoi.AreaOfInterest "pyproj.aoi.AreaOfInterest"), optional) – The area of interest to help select the transformation.
            * **authority** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *optional*) – When not specified, coordinate operations from any authority will be
              searched, with the restrictions set in the
              authority\_to\_authority\_preference database table related to the
              authority of the source/target CRS themselves. If authority is set
              to “any”, then coordinate operations from any authority will be
              searched. If authority is a non-empty string different from “any”,
              then coordinate operations will be searched only in that authority
              namespace (e.g. EPSG).
            * **accuracy** ([*float*](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")*,* *optional*) – The minimum desired accuracy (in metres) of the candidate
              coordinate operations.
            * **allow\_ballpark** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *optional*) – Set to False to disallow the use of Ballpark transformation
              in the candidate coordinate operations. Default is to allow.
            * **force\_over** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, it will to force the +over flag on the transformation.
              Requires PROJ 9+.
            * **only\_best** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *optional*) – Can be set to True to cause PROJ to error out if the best
              transformation known to PROJ and usable by PROJ if all grids known and
              usable by PROJ were accessible, cannot be used. Best transformation should
              be understood as the transformation returned by
              [`proj_get_suggested_operation()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_get_suggested_operation "(in PROJ v9.6)") if all known grids were
              accessible (either locally or through network).
              Note that the default value for this option can be also set with the
              `PROJ_ONLY_BEST_DEFAULT` environment variable, or with the
              `only_best_default` setting of [proj.ini](https://proj.org/en/stable/resource_files.html#proj-ini "(in PROJ v9.6)").
              The only\_best kwarg overrides the default value if set.
              Requires PROJ 9.2+.

        Return type:
        :   [Transformer](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")

    *static* from\_pipeline(*proj\_pipeline: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*) → [Transformer](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")[[source]](../_modules/pyproj/transformer.html#Transformer.from_pipeline)[¶](#pyproj.transformer.Transformer.from_pipeline "Link to this definition")
    :   Make a Transformer from a PROJ pipeline string.

        [The pipeline operator](https://proj.org/en/stable/operations/pipeline.html#pipeline "(in PROJ v9.6)")

        See:

        * [`proj_create()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_create "(in PROJ v9.6)")
        * [`proj_create_from_database()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_create_from_database "(in PROJ v9.6)")

        Added in version 3.1.0: AUTH:CODE string support (e.g. EPSG:1671)

        Allowed input:
        :   * a PROJ string
            * a WKT string
            * a PROJJSON string
            * an object code (e.g. “EPSG:1671”
              “urn:ogc:def:coordinateOperation:EPSG::1671”)
            * an object name. e.g “ITRF2014 to ETRF2014 (1)”.
              In that case as uniqueness is not guaranteed,
              heuristics are applied to determine the appropriate best match.
            * a OGC URN combining references for concatenated operations
              (e.g. “<urn:ogc:def:coordinateOperation,coordinateOperation:EPSG::3895>,
              coordinateOperation:EPSG::1618”)

        Parameters:
        :   **proj\_pipeline** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")) – Projection pipeline string.

        Return type:
        :   [Transformer](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")

    *static* from\_proj(*proj\_from: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *proj\_to: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *always\_xy: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *area\_of\_interest: [AreaOfInterest](aoi.html#pyproj.aoi.AreaOfInterest "pyproj.aoi.AreaOfInterest") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*) → [Transformer](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")[[source]](../_modules/pyproj/transformer.html#Transformer.from_proj)[¶](#pyproj.transformer.Transformer.from_proj "Link to this definition")
    :   Make a Transformer from a [`pyproj.Proj`](proj.html#pyproj.Proj "pyproj.Proj") or input used to create one.

        Deprecated since version 3.4.1: [`from_crs()`](#pyproj.transformer.Transformer.from_crs "pyproj.transformer.Transformer.from_crs") is preferred.

        Added in version 2.2.0: always\_xy

        Added in version 2.3.0: area\_of\_interest

        Parameters:
        :   * **proj\_from** ([`pyproj.Proj`](proj.html#pyproj.Proj "pyproj.Proj") or input used to create one) – Projection of input data.
            * **proj\_to** ([`pyproj.Proj`](proj.html#pyproj.Proj "pyproj.Proj") or input used to create one) – Projection of output data.
            * **always\_xy** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If true, the transform method will accept as input and return as output
              coordinates using the traditional GIS order, that is longitude, latitude
              for geographic CRS and easting, northing for most projected CRS.
            * **area\_of\_interest** ([`AreaOfInterest`](aoi.html#pyproj.aoi.AreaOfInterest "pyproj.aoi.AreaOfInterest"), optional) – The area of interest to help select the transformation.

        Return type:
        :   [Transformer](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")

    get\_last\_used\_operation() → [Transformer](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")[[source]](../_modules/pyproj/transformer.html#Transformer.get_last_used_operation)[¶](#pyproj.transformer.Transformer.get_last_used_operation "Link to this definition")
    :   Added in version 3.4.0.

        Note

        Requires PROJ 9.1+

        See: [`proj_trans_get_last_used_operation()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_trans_get_last_used_operation "(in PROJ v9.6)")

        Returns:
        :   The operation used in the transform call.

        Return type:
        :   [Transformer](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")

    *property* has\_inverse*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.has_inverse "Link to this definition")
    :   True if an inverse mapping exists.

        Type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    is\_exact\_same(*other: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*) → [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")[[source]](../_modules/pyproj/transformer.html#Transformer.is_exact_same)[¶](#pyproj.transformer.Transformer.is_exact_same "Link to this definition")
    :   Check if the Transformer objects are the exact same.
        If it is not a Transformer, then it returns False.

        Parameters:
        :   **other** (*Any*)

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    *property* is\_network\_enabled*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.is_network_enabled "Link to this definition")
    :   Added in version 3.0.0.

        Returns:
        :   If the network is enabled.

        Return type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    itransform(*points: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *switch: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *time\_3rd: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *radians: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *errcheck: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *direction: [TransformDirection](enums.html#pyproj.enums.TransformDirection "pyproj.enums.TransformDirection") | [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = TransformDirection.FORWARD*) → [Iterator](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator "(in Python v3.13)")[[Iterable](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable "(in Python v3.13)")][[source]](../_modules/pyproj/transformer.html#Transformer.itransform)[¶](#pyproj.transformer.Transformer.itransform "Link to this definition")
    :   Iterator/generator version of the function pyproj.Transformer.transform.

        See: [`proj_trans_generic()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_trans_generic "(in PROJ v9.6)")

        Added in version 2.1.1: errcheck

        Added in version 2.2.0: direction

        Parameters:
        :   * **points** ([*list*](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")) – List of point tuples.
            * **switch** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True x, y or lon,lat coordinates of points are switched to y, x
              or lat, lon. Default is False.
            * **time\_3rd** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If the input coordinates are 3 dimensional and the 3rd dimension is time.
            * **radians** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, will expect input data to be in radians and will return radians
              if the projection is geographic. Otherwise, it uses degrees.
              Ignored for pipeline transformations with pyproj 2,
              but will work in pyproj 3.
            * **errcheck** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, an exception is raised if the errors are found in the process.
              If False, `inf` is returned for errors.
            * **direction** ([*pyproj.enums.TransformDirection*](enums.html#pyproj.enums.TransformDirection "pyproj.enums.TransformDirection")*,* *optional*) – The direction of the transform.
              Default is [`pyproj.enums.TransformDirection.FORWARD`](enums.html#pyproj.enums.TransformDirection.FORWARD "pyproj.enums.TransformDirection.FORWARD").

        Example

        ```
        >>> from pyproj import Transformer
        >>> transformer = Transformer.from_crs(4326, 2100)
        >>> points = [(22.95, 40.63), (22.81, 40.53), (23.51, 40.86)]
        >>> for pt in transformer.itransform(points): '{:.3f} {:.3f}'.format(*pt)
        '2221638.801 2637034.372'
        '2212924.125 2619851.898'
        '2238294.779 2703763.736'
        >>> pipeline_str = (
        ...     "+proj=pipeline +step +proj=longlat +ellps=WGS84 "
        ...     "+step +proj=unitconvert +xy_in=rad +xy_out=deg"
        ... )
        >>> pipe_trans = Transformer.from_pipeline(pipeline_str)
        >>> for pt in pipe_trans.itransform([(2.1, 0.001)]):
        ...     '{:.3f} {:.3f}'.format(*pt)
        '2.100 0.001'
        >>> transproj = Transformer.from_crs(
        ...     {"proj":'geocent', "ellps":'WGS84', "datum":'WGS84'},
        ...     "EPSG:4326",
        ...     always_xy=True,
        ... )
        >>> for pt in transproj.itransform(
        ...     [(-2704026.010, -4253051.810, 3895878.820)],
        ...     radians=True,
        ... ):
        ...     '{:.3f} {:.3f} {:.3f}'.format(*pt)
        '-2.137 0.661 -20.531'
        >>> transprojr = Transformer.from_crs(
        ...     "EPSG:4326",
        ...     {"proj":'geocent', "ellps":'WGS84', "datum":'WGS84'},
        ...     always_xy=True,
        ... )
        >>> for pt in transprojr.itransform(
        ...     [(-2.137, 0.661, -20.531)],
        ...     radians=True
        ... ):
        ...     '{:.3f} {:.3f} {:.3f}'.format(*pt)
        '-2704214.394 -4254414.478 3894270.731'
        >>> transproj_eq = Transformer.from_crs(
        ...     'EPSG:4326',
        ...     '+proj=longlat +datum=WGS84 +no_defs +type=crs',
        ...     always_xy=True,
        ... )
        >>> for pt in transproj_eq.itransform([(-2.137, 0.661)]):
        ...     '{:.3f} {:.3f}'.format(*pt)
        '-2.137 0.661'
        ```

    *property* name*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.name "Link to this definition")
    :   Name of the projection.

        Type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    *property* operations*: [tuple](https://docs.python.org/3/library/stdtypes.html#tuple "(in Python v3.13)")[[CoordinateOperation](crs/coordinate_operation.html#pyproj.crs.CoordinateOperation "pyproj._crs.CoordinateOperation")] | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.operations "Link to this definition")
    :   Added in version 2.4.0.

        Returns:
        :   The operations in a concatenated operation.

        Return type:
        :   [tuple](https://docs.python.org/3/library/stdtypes.html#tuple "(in Python v3.13)")[[CoordinateOperation](crs/coordinate_operation.html#pyproj.crs.CoordinateOperation "pyproj.crs.CoordinateOperation")]

    *property* remarks*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.remarks "Link to this definition")
    :   Added in version 2.4.0.

        Returns:
        :   Remarks about object.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    *property* scope*: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.scope "Link to this definition")
    :   Added in version 2.4.0.

        Returns:
        :   Scope of object.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    *property* source\_crs*: [CRS](crs/crs.html#pyproj.crs.CRS "pyproj.crs.crs.CRS") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.source_crs "Link to this definition")
    :   Added in version 3.3.0.

        Returns:
        :   The source CRS of a CoordinateOperation.

        Return type:
        :   [CRS](crs/crs.html#pyproj.crs.CRS "pyproj.crs.CRS") | None

    *property* target\_crs*: [CRS](crs/crs.html#pyproj.crs.CRS "pyproj.crs.crs.CRS") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")*[¶](#pyproj.transformer.Transformer.target_crs "Link to this definition")
    :   Added in version 3.3.0.

        Returns:
        :   The target CRS of a CoordinateOperation.

        Return type:
        :   [CRS](crs/crs.html#pyproj.crs.CRS "pyproj.crs.CRS") | None

    to\_json(*pretty: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *indentation: [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") = 2*) → [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")[[source]](../_modules/pyproj/transformer.html#Transformer.to_json)[¶](#pyproj.transformer.Transformer.to_json "Link to this definition")
    :   Convert the projection to a JSON string.

        Added in version 2.4.0.

        Parameters:
        :   * **pretty** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, it will set the output to be a multiline string.
            * **indentation** ([*int*](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)")*,* *default=2*) – If pretty is True, it will set the width of the indentation.

        Returns:
        :   The JSON string.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    to\_json\_dict() → [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")[[source]](../_modules/pyproj/transformer.html#Transformer.to_json_dict)[¶](#pyproj.transformer.Transformer.to_json_dict "Link to this definition")
    :   Convert the projection to a JSON dictionary.

        Added in version 2.4.0.

        Returns:
        :   The JSON dictionary.

        Return type:
        :   [dict](https://docs.python.org/3/library/stdtypes.html#dict "(in Python v3.13)")

    to\_proj4(*version: [ProjVersion](enums.html#pyproj.enums.ProjVersion "pyproj.enums.ProjVersion") | [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = ProjVersion.PROJ\_5*, *pretty: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*) → [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")[[source]](../_modules/pyproj/transformer.html#Transformer.to_proj4)[¶](#pyproj.transformer.Transformer.to_proj4 "Link to this definition")
    :   Convert the projection to a PROJ string.

        Added in version 3.1.0.

        Parameters:
        :   * **version** ([*pyproj.enums.ProjVersion*](enums.html#pyproj.enums.ProjVersion "pyproj.enums.ProjVersion")) – The version of the PROJ string output.
              Default is [`pyproj.enums.ProjVersion.PROJ_5`](enums.html#pyproj.enums.ProjVersion.PROJ_5 "pyproj.enums.ProjVersion.PROJ_5").
            * **pretty** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, it will set the output to be a multiline string.

        Returns:
        :   The PROJ string.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    to\_wkt(*version: [WktVersion](enums.html#pyproj.enums.WktVersion "pyproj.enums.WktVersion") | [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = WktVersion.WKT2\_2019*, *pretty: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*) → [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")[[source]](../_modules/pyproj/transformer.html#Transformer.to_wkt)[¶](#pyproj.transformer.Transformer.to_wkt "Link to this definition")
    :   Convert the projection to a WKT string.

        Version options:
        :   * WKT2\_2015
            * WKT2\_2015\_SIMPLIFIED
            * WKT2\_2019
            * WKT2\_2019\_SIMPLIFIED
            * WKT1\_GDAL
            * WKT1\_ESRI

        Parameters:
        :   * **version** ([*pyproj.enums.WktVersion*](enums.html#pyproj.enums.WktVersion "pyproj.enums.WktVersion")*,* *optional*) – The version of the WKT output.
              Default is [`pyproj.enums.WktVersion.WKT2_2019`](enums.html#pyproj.enums.WktVersion.WKT2_2019 "pyproj.enums.WktVersion.WKT2_2019").
            * **pretty** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, it will set the output to be a multiline string.

        Returns:
        :   The WKT string.

        Return type:
        :   [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")

    transform(*xx: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *yy: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *radians: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *errcheck: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *direction: [TransformDirection](enums.html#pyproj.enums.TransformDirection "pyproj.enums.TransformDirection") | [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = TransformDirection.FORWARD*, *inplace: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*) → [tuple](https://docs.python.org/3/library/stdtypes.html#tuple "(in Python v3.13)")[[Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)"), [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")][[source]](../_modules/pyproj/transformer.html#Transformer.transform)[¶](#pyproj.transformer.Transformer.transform "Link to this definition")

    transform(*xx: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *yy: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *zz: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *radians: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *errcheck: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *direction: [TransformDirection](enums.html#pyproj.enums.TransformDirection "pyproj.enums.TransformDirection") | [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = TransformDirection.FORWARD*, *inplace: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*) → [tuple](https://docs.python.org/3/library/stdtypes.html#tuple "(in Python v3.13)")[[Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)"), [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)"), [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")]

    transform(*xx: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *yy: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *zz: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *tt: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *radians: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *errcheck: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *direction: [TransformDirection](enums.html#pyproj.enums.TransformDirection "pyproj.enums.TransformDirection") | [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = TransformDirection.FORWARD*, *inplace: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*) → [tuple](https://docs.python.org/3/library/stdtypes.html#tuple "(in Python v3.13)")[[Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)"), [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)"), [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)"), [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")]
    :   Transform points between two coordinate systems.

        See: [`proj_trans_generic()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_trans_generic "(in PROJ v9.6)")

        Added in version 2.1.1: errcheck

        Added in version 2.2.0: direction

        Added in version 3.2.0: inplace

        Accepted numeric scalar or array:

        * [`int`](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)")
        * [`float`](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")
        * [`numpy.floating`](https://numpy.org/doc/stable/reference/arrays.scalars.html#numpy.floating "(in NumPy v2.3)")
        * [`numpy.integer`](https://numpy.org/doc/stable/reference/arrays.scalars.html#numpy.integer "(in NumPy v2.3)")
        * [`list`](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")
        * [`tuple`](https://docs.python.org/3/library/stdtypes.html#tuple "(in Python v3.13)")
        * [`array.array`](https://docs.python.org/3/library/array.html#array.array "(in Python v3.13)")
        * [`numpy.ndarray`](https://numpy.org/doc/stable/reference/generated/numpy.ndarray.html#numpy.ndarray "(in NumPy v2.3)")
        * [`xarray.DataArray`](https://docs.xarray.dev/en/stable/generated/xarray.DataArray.html#xarray.DataArray "(in xarray v2025.7.2)")
        * [`pandas.Series`](https://pandas.pydata.org/docs/reference/api/pandas.Series.html#pandas.Series "(in pandas v2.3.1)")

        Parameters:
        :   * **xx** (*scalar* *or* *array*) – Input x coordinate(s).
            * **yy** (*scalar* *or* *array*) – Input y coordinate(s).
            * **zz** (*scalar* *or* *array**,* *optional*) – Input z coordinate(s).
            * **tt** (*scalar* *or* *array**,* *optional*) – Input time coordinate(s).
            * **radians** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, will expect input data to be in radians and will return radians
              if the projection is geographic. Otherwise, it uses degrees.
              Ignored for pipeline transformations with pyproj 2,
              but will work in pyproj 3.
            * **errcheck** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, an exception is raised if the errors are found in the process.
              If False, `inf` is returned for errors.
            * **direction** ([*pyproj.enums.TransformDirection*](enums.html#pyproj.enums.TransformDirection "pyproj.enums.TransformDirection")*,* *optional*) – The direction of the transform.
              Default is [`pyproj.enums.TransformDirection.FORWARD`](enums.html#pyproj.enums.TransformDirection.FORWARD "pyproj.enums.TransformDirection.FORWARD").
            * **inplace** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, will attempt to write the results to the input array
              instead of returning a new array. This will fail if the input
              is not an array in C order with the double data type.

        Example

        ```
        >>> from pyproj import Transformer
        >>> transformer = Transformer.from_crs("EPSG:4326", "EPSG:3857")
        >>> x3, y3 = transformer.transform(33, 98)
        >>> f"{x3:.3f}  {y3:.3f}"
        '10909310.098  3895303.963'
        >>> pipeline_str = (
        ...     "+proj=pipeline +step +proj=longlat +ellps=WGS84 "
        ...     "+step +proj=unitconvert +xy_in=rad +xy_out=deg"
        ... )
        >>> pipe_trans = Transformer.from_pipeline(pipeline_str)
        >>> xt, yt = pipe_trans.transform(2.1, 0.001)
        >>> f"{xt:.3f}  {yt:.3f}"
        '2.100  0.001'
        >>> transproj = Transformer.from_crs(
        ...     {"proj":'geocent', "ellps":'WGS84', "datum":'WGS84'},
        ...     "EPSG:4326",
        ...     always_xy=True,
        ... )
        >>> xpj, ypj, zpj = transproj.transform(
        ...     -2704026.010,
        ...     -4253051.810,
        ...     3895878.820,
        ...     radians=True,
        ... )
        >>> f"{xpj:.3f} {ypj:.3f} {zpj:.3f}"
        '-2.137 0.661 -20.531'
        >>> transprojr = Transformer.from_crs(
        ...     "EPSG:4326",
        ...     {"proj":'geocent', "ellps":'WGS84', "datum":'WGS84'},
        ...     always_xy=True,
        ... )
        >>> xpjr, ypjr, zpjr = transprojr.transform(xpj, ypj, zpj, radians=True)
        >>> f"{xpjr:.3f} {ypjr:.3f} {zpjr:.3f}"
        '-2704026.010 -4253051.810 3895878.820'
        >>> transformer = Transformer.from_crs("EPSG:4326", 4326)
        >>> xeq, yeq = transformer.transform(33, 98)
        >>> f"{xeq:.0f}  {yeq:.0f}"
        '33  98'
        ```

    transform\_bounds(*left: [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")*, *bottom: [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")*, *right: [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")*, *top: [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")*, *densify\_pts: [int](https://docs.python.org/3/library/functions.html#int "(in Python v3.13)") = 21*, *radians: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *errcheck: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *direction: [TransformDirection](enums.html#pyproj.enums.TransformDirection "pyproj.enums.TransformDirection") | [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") = TransformDirection.FORWARD*) → [tuple](https://docs.python.org/3/library/stdtypes.html#tuple "(in Python v3.13)")[[float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)"), [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)"), [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)"), [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")][[source]](../_modules/pyproj/transformer.html#Transformer.transform_bounds)[¶](#pyproj.transformer.Transformer.transform_bounds "Link to this definition")
    :   Added in version 3.1.0.

        See: [`proj_trans_bounds()`](https://proj.org/en/stable/development/reference/functions.html#c.proj_trans_bounds "(in PROJ v9.6)")

        Transform boundary densifying the edges to account for nonlinear
        transformations along these edges and extracting the outermost bounds.

        If the destination CRS is geographic and right < left then the bounds
        crossed the antimeridian. In this scenario there are two polygons,
        one on each side of the antimeridian. The first polygon should be
        constructed with (left, bottom, 180, top) and the second with
        (-180, bottom, top, right).

        To construct the bounding polygons with shapely:

        ```
        def bounding_polygon(left, bottom, right, top):
            if right < left:
                return shapely.geometry.MultiPolygon(
                    [
                        shapely.geometry.box(left, bottom, 180, top),
                        shapely.geometry.box(-180, bottom, right, top),
                    ]
                )
            return shapely.geometry.box(left, bottom, right, top)
        ```

        Parameters:
        :   * **left** ([*float*](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")) – Minimum bounding coordinate of the first axis in source CRS
              (or the target CRS if using the reverse direction).
            * **bottom** ([*float*](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")) – Minimum bounding coordinate of the second axis in source CRS.
              (or the target CRS if using the reverse direction).
            * **right** ([*float*](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")) – Maximum bounding coordinate of the first axis in source CRS.
              (or the target CRS if using the reverse direction).
            * **top** ([*float*](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")) – Maximum bounding coordinate of the second axis in source CRS.
              (or the target CRS if using the reverse direction).
            * **densify\_points** (*uint**,* *default=21*) – Number of points to add to each edge to account for nonlinear edges
              produced by the transform process. Large numbers will produce worse
              performance.
            * **radians** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, will expect input data to be in radians and will return radians
              if the projection is geographic. Otherwise, it uses degrees.
            * **errcheck** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, an exception is raised if the errors are found in the process.
              If False, `inf` is returned for errors.
            * **direction** ([*pyproj.enums.TransformDirection*](enums.html#pyproj.enums.TransformDirection "pyproj.enums.TransformDirection")*,* *optional*) – The direction of the transform.
              Default is [`pyproj.enums.TransformDirection.FORWARD`](enums.html#pyproj.enums.TransformDirection.FORWARD "pyproj.enums.TransformDirection.FORWARD").

        Returns:
        :   **left, bottom, right, top** – Outermost coordinates in target coordinate reference system.

        Return type:
        :   [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")

## pyproj.transformer.TransformerGroup[¶](#pyproj-transformer-transformergroup "Link to this heading")

*class* pyproj.transformer.TransformerGroup(*crs\_from: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *crs\_to: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *always\_xy: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *area\_of\_interest: [AreaOfInterest](aoi.html#pyproj.aoi.AreaOfInterest "pyproj.aoi.AreaOfInterest") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *authority: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *accuracy: [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *allow\_ballpark: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = True*, *allow\_superseded: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*)[[source]](../_modules/pyproj/transformer.html#TransformerGroup)[¶](#pyproj.transformer.TransformerGroup "Link to this definition")
:   The TransformerGroup is a set of possible transformers from one CRS to another.

    Added in version 2.3.0.

    Warning

    CoordinateOperation and Transformer objects
    returned are not thread-safe.

    From PROJ docs:

    ```
    The operations are sorted with the most relevant ones first: by
    descending area (intersection of the transformation area with the
    area of interest, or intersection of the transformation with the
    area of use of the CRS), and by increasing accuracy. Operations
    with unknown accuracy are sorted last, whatever their area.
    ```

    \_\_init\_\_(*crs\_from: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *crs\_to: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *always\_xy: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *area\_of\_interest: [AreaOfInterest](aoi.html#pyproj.aoi.AreaOfInterest "pyproj.aoi.AreaOfInterest") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *authority: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *accuracy: [float](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *allow\_ballpark: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = True*, *allow\_superseded: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../_modules/pyproj/transformer.html#TransformerGroup.__init__)[¶](#pyproj.transformer.TransformerGroup.__init__ "Link to this definition")
    :   Get all possible transformations from a [`pyproj.crs.CRS`](crs/crs.html#pyproj.crs.CRS "pyproj.crs.CRS")
        or input used to create one.

        Added in version 3.4.0: authority, accuracy, allow\_ballpark

        Added in version 3.6.0: allow\_superseded

        Parameters:
        :   * **crs\_from** ([*pyproj.crs.CRS*](crs/crs.html#pyproj.crs.CRS "pyproj.crs.CRS") *or* *input used to create one*) – Projection of input data.
            * **crs\_to** ([*pyproj.crs.CRS*](crs/crs.html#pyproj.crs.CRS "pyproj.crs.CRS") *or* *input used to create one*) – Projection of output data.
            * **always\_xy** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If true, the transform method will accept as input and return as output
              coordinates using the traditional GIS order, that is longitude, latitude
              for geographic CRS and easting, northing for most projected CRS.
            * **area\_of\_interest** ([`AreaOfInterest`](aoi.html#pyproj.aoi.AreaOfInterest "pyproj.aoi.AreaOfInterest"), optional) – The area of interest to help order the transformations based on the
              best operation for the area.
            * **authority** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)")*,* *optional*) – When not specified, coordinate operations from any authority will be
              searched, with the restrictions set in the
              authority\_to\_authority\_preference database table related to the
              authority of the source/target CRS themselves. If authority is set
              to “any”, then coordinate operations from any authority will be
              searched. If authority is a non-empty string different from “any”,
              then coordinate operations will be searched only in that authority
              namespace (e.g. EPSG).
            * **accuracy** ([*float*](https://docs.python.org/3/library/functions.html#float "(in Python v3.13)")*,* *optional*) – The minimum desired accuracy (in metres) of the candidate
              coordinate operations.
            * **allow\_ballpark** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=True*) – Set to False to disallow the use of Ballpark transformation
              in the candidate coordinate operations. Default is to allow.
            * **allow\_superseded** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – Set to True to allow the use of superseded (but not deprecated)
              transformations in the candidate coordinate operations. Default is
              to disallow.

    *property* best\_available*: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*[¶](#pyproj.transformer.TransformerGroup.best_available "Link to this definition")
    :   If True, the best possible transformer is available.

        Type:
        :   [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")

    download\_grids(*directory: [str](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") | [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *open\_license: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = True*, *verbose: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*) → [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)")[[source]](../_modules/pyproj/transformer.html#TransformerGroup.download_grids)[¶](#pyproj.transformer.TransformerGroup.download_grids "Link to this definition")
    :   Added in version 3.0.0.

        Download missing grids that can be downloaded automatically.

        Warning

        There are cases where the URL to download the grid is missing.
        In those cases, you can enable enable
        [Debugging Internal PROJ](../advanced_examples.html#debugging-internal-proj) and perform a
        transformation. The logs will show the grids PROJ searches for.

        Parameters:
        :   * **directory** ([*str*](https://docs.python.org/3/library/stdtypes.html#str "(in Python v3.13)") *or* *Path**,* *optional*) – The directory to download the grids to.
              Defaults to [`pyproj.datadir.get_user_data_dir()`](datadir.html#pyproj.datadir.get_user_data_dir "pyproj.datadir.get_user_data_dir")
            * **open\_license** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=True*) – If True, will only download grids with an open license.
            * **verbose** ([*bool*](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)")*,* *default=False*) – If True, will print information about grids downloaded.

    *property* transformers*: [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[Transformer](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")]*[¶](#pyproj.transformer.TransformerGroup.transformers "Link to this definition")
    :   list[[`Transformer`](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")]:
        List of available [`Transformer`](#pyproj.transformer.Transformer "pyproj.transformer.Transformer")
        associated with the transformation.

    *property* unavailable\_operations*: [list](https://docs.python.org/3/library/stdtypes.html#list "(in Python v3.13)")[[CoordinateOperation](crs/coordinate_operation.html#pyproj.crs.CoordinateOperation "pyproj._crs.CoordinateOperation")]*[¶](#pyproj.transformer.TransformerGroup.unavailable_operations "Link to this definition")
    :   list[[`pyproj.crs.CoordinateOperation`](crs/coordinate_operation.html#pyproj.crs.CoordinateOperation "pyproj.crs.CoordinateOperation")]:
        List of [`pyproj.crs.CoordinateOperation`](crs/coordinate_operation.html#pyproj.crs.CoordinateOperation "pyproj.crs.CoordinateOperation") that are not
        available due to missing grids.

## pyproj.transform[¶](#pyproj-transform "Link to this heading")

pyproj.transformer.transform(*p1: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *p2: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *x: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *y: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *z: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *tt: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)") | [None](https://docs.python.org/3/library/constants.html#None "(in Python v3.13)") = None*, *radians: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *errcheck: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *always\_xy: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*)[[source]](../_modules/pyproj/transformer.html#transform)[¶](#pyproj.transformer.transform "Link to this definition")
:   Added in version 2.2.0: always\_xy

    Deprecated since version 2.6.1: This function is deprecated. See: [Upgrading to pyproj 2 from pyproj 1](../gotchas.html#upgrade-transformer)

    x2, y2, z2 = transform(p1, p2, x1, y1, z1)

    Transform points between two coordinate systems defined by the
    Proj instances p1 and p2.

    The points x1,y1,z1 in the coordinate system defined by p1 are
    transformed to x2,y2,z2 in the coordinate system defined by p2.

    z1 is optional, if it is not set it is assumed to be zero (and
    only x2 and y2 are returned). If the optional keyword
    ‘radians’ is True (default is False), then all input and
    output coordinates will be in radians instead of the default
    of degrees for geographic input/output projections.
    If the optional keyword ‘errcheck’ is set to True an
    exception is raised if the transformation is
    invalid. By default errcheck=False and `inf` is returned for an
    invalid transformation (and no exception is raised).
    If always\_xy is toggled, the transform method will accept as
    input and return as output coordinates using the traditional GIS order,
    that is longitude, latitude for geographic CRS and easting,
    northing for most projected CRS.

    In addition to converting between cartographic and geographic
    projection coordinates, this function can take care of datum
    shifts (which cannot be done using the \_\_call\_\_ method of the
    Proj instances). It also allows for one of the coordinate
    systems to be geographic (proj = ‘latlong’).

    x,y and z can be numpy or regular python arrays, python
    lists/tuples or scalars. Arrays are fastest. For projections in
    geocentric coordinates, values of x and y are given in meters.
    z is always meters.

## pyproj.itransform[¶](#pyproj-itransform "Link to this heading")

pyproj.transformer.itransform(*p1: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *p2: [Any](https://docs.python.org/3/library/typing.html#typing.Any "(in Python v3.13)")*, *points: [Iterable](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable "(in Python v3.13)")[[Iterable](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable "(in Python v3.13)")]*, *switch: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *time\_3rd: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *radians: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *errcheck: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*, *always\_xy: [bool](https://docs.python.org/3/library/functions.html#bool "(in Python v3.13)") = False*)[[source]](../_modules/pyproj/transformer.html#itransform)[¶](#pyproj.transformer.itransform "Link to this definition")
:   Added in version 2.2.0: always\_xy

    Deprecated since version 2.6.1: This function is deprecated. See: [Upgrading to pyproj 2 from pyproj 1](../gotchas.html#upgrade-transformer)

    points2 = itransform(p1, p2, points1)
    Iterator/generator version of the function pyproj.transform.
    Transform points between two coordinate systems defined by the
    Proj instances p1 and p2. This function can be used as an alternative
    to pyproj.transform when there is a need to transform a big number of
    coordinates lazily, for example when reading and processing from a file.
    Points1 is an iterable/generator of coordinates x1,y1(,z1) or lon1,lat1(,z1)
    in the coordinate system defined by p1. Points2 is an iterator that returns tuples
    of x2,y2(,z2) or lon2,lat2(,z2) coordinates in the coordinate system defined by p2.
    z are provided optionally.

    Points1 can be:
    :   * a tuple/list of tuples/lists i.e. for 2d points: [(xi,yi),(xj,yj),….(xn,yn)]
        * a Nx3 or Nx2 2d numpy array where N is the point number
        * a generator of coordinates (xi,yi) for 2d points or (xi,yi,zi) for 3d

    If optional keyword ‘switch’ is True (default is False) then x, y or lon,lat
    coordinates of points are switched to y, x or lat, lon.
    If the optional keyword ‘radians’ is True (default is False),
    then all input and output coordinates will be in radians instead
    of the default of degrees for geographic input/output projections.
    If the optional keyword ‘errcheck’ is set to True an
    exception is raised if the transformation is
    invalid. By default errcheck=False and `inf` is returned for an
    invalid transformation (and no exception is raised).
    If always\_xy is toggled, the transform method will accept as
    input and return as output coordinates using the traditional GIS order,
    that is longitude, latitude for geographic CRS and easting, northing
    for most projected CRS.

    Example usage:

    ```
    >>> from pyproj import Proj, itransform
    >>> # projection 1: WGS84
    >>> # (defined by epsg code 4326)
    >>> p1 = Proj('epsg:4326', preserve_units=False)
    >>> # projection 2: GGRS87 / Greek Grid
    >>> p2 = Proj('epsg:2100', preserve_units=False)
    >>> # Three points with coordinates lon, lat in p1
    >>> points = [(22.95, 40.63), (22.81, 40.53), (23.51, 40.86)]
    >>> # transform this point to projection 2 coordinates.
    >>> for pt in itransform(p1,p2,points, always_xy=True): '%6.3f %7.3f' % pt
    '411050.470 4497928.574'
    '399060.236 4486978.710'
    '458553.243 4523045.485'
    >>> for pt in itransform(4326, 4326, [(30, 60)]):
    ...     '{:.0f} {:.0f}'.format(*pt)
    '30 60'
    ```

<a id="installed-api-introspected"></a>

## Installed Package API & Signatures (Introspected)

**Installed Version:** `3.8.0`  
**Local Package Path:** `C:\Users\emilb\Documents\GitHub\RayLabel\.pixi\envs\default\Lib\site-packages\pyproj`

<a id="introspect-pyproj"></a>
### `pyproj`

```python
pyproj: Python interface to PROJ (https://proj.org),
```

Python interface to PROJ (https://proj.org),
cartographic projections and coordinate transformations library.

Download: http://python.org/pypi/pyproj

Requirements: Python 10+.

<a id="introspect-pyproj-crs"></a>
### `pyproj.CRS`

```python
pyproj.CRS(projparams: typing.Any | None = None, **kwargs) -> None
```

A pythonic Coordinate Reference System manager.

    .. versionadded:: 2.0.0

    See: :c:func:`proj_create`

    The functionality is based on other fantastic projects:

**Key Attributes & Methods:**

- `area_of_use`
- `axis_info`
- `coordinate_operation`
- `coordinate_system`
- `cs_to_cf(self) -> list[dict]`
- `datum`
- `ellipsoid`
- `equals(self, other: Any, ignore_axis_order: bool = False) -> bool`
- `from_authority(auth_name: str, code: str | int) -> 'CRS'`
- `from_cf(in_cf: dict, ellipsoidal_cs: typing.Any | None = None, cartesian_cs: typing.Any | None = None, vertical_cs: typing.Any | None = None) -> 'CRS'`
- `from_dict(proj_dict: dict[str, typing.Any]) -> 'CRS'`
- `from_epsg(code: str | int) -> 'CRS'`
- `from_json(crs_json: str) -> 'CRS'`
- `from_json_dict(crs_dict: dict) -> 'CRS'`
- `from_proj4(in_proj_string: str) -> 'CRS'`
- `from_string(in_crs_string: str) -> 'CRS'`
- `from_user_input(value: Any, **kwargs) -> 'CRS'`
- `from_wkt(in_wkt_string: str) -> 'CRS'`
- `geodetic_crs`
- `get_geod(self) -> pyproj.geod.Geod | None`


<a id="introspect-pyproj-transformer"></a>
### `pyproj.Transformer`

```python
pyproj.Transformer(transformer_maker: pyproj.transformer.TransformerMaker | None = None) -> None
```

The Transformer class is for facilitating reusing
    transforms without needing to re-create them. The goal
    is to make repeated transforms faster.

    Additionally, it provides multiple methods for initialization.

    .. versionadded:: 2.1.0

**Key Attributes & Methods:**

- `accuracy`
- `area_of_use`
- `definition`
- `description`
- `from_crs(crs_from: Any, crs_to: Any, always_xy: bool = False, area_of_interest: pyproj.aoi.AreaOfInterest | None = None, authority: str | None = None, accuracy: float | None = None, allow_ballpark: bool | None = None, force_over: bool = False, only_best: bool | None = None) -> 'Transformer'`
- `from_pipeline(proj_pipeline: str, always_xy: bool = False) -> 'Transformer'`
- `from_proj(proj_from: Any, proj_to: Any, always_xy: bool = False, area_of_interest: pyproj.aoi.AreaOfInterest | None = None) -> 'Transformer'`
- `get_last_used_operation(self) -> 'Transformer'`
- `has_inverse`
- `is_exact_same(self, other: Any) -> bool`
- `is_network_enabled`
- `itransform(self, points: Any, switch: bool = False, time_3rd: bool = False, radians: bool = False, errcheck: bool = False, direction: pyproj.enums.TransformDirection | str = <TransformDirection.FORWARD: 'FORWARD'>) -> collections.abc.Iterator[collections.abc.Iterable]`
- `name`
- `operations`
- `remarks`
- `scope`
- `source_crs`
- `target_crs`
- `to_json(self, pretty: bool = False, indentation: int = 2) -> str`
- `to_json_dict(self) -> dict`


<a id="introspect-pyproj-transformer-from-crs"></a>
### `pyproj.Transformer.from_crs`

```python
pyproj.Transformer.from_crs(crs_from: Any, crs_to: Any, always_xy: bool = False, area_of_interest: pyproj.aoi.AreaOfInterest | None = None, authority: str | None = None, accuracy: float | None = None, allow_ballpark: bool | None = None, force_over: bool = False, only_best: bool | None = None) -> 'Transformer'
```

Make a Transformer from a :obj:`pyproj.crs.CRS` or input used to create one.

        See:

        - :c:func:`proj_create_crs_to_crs`
        - :c:func:`proj_create_crs_to_crs_from_pj`

        .. versionadded:: 2.2.0 always_xy
