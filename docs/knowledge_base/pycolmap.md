# pycolmap — local API reference


<a id="https-colmap-github-io-pycolmap-pycolmap-html"></a>

## Source: https://colmap.github.io/pycolmap/pycolmap.html

# pycolmap[#](#module-pycolmap "Link to this heading")

class pycolmap.Device(*\*args*, *\*\*kwargs*)[#](#pycolmap.Device "Link to this definition")
:   Members:

    auto

    cpu

    cuda

    Overloaded function.

    1. `__init__(self: pycolmap.Device, value: typing.SupportsInt | typing.SupportsIndex) → None`
    2. `__init__(self: pycolmap.Device, name: str) → None`

    property name[#](#pycolmap.Device.name "Link to this definition")

    property value[#](#pycolmap.Device.value "Link to this definition")

    auto = Device.auto[#](#pycolmap.Device.auto "Link to this definition")

    cpu = Device.cpu[#](#pycolmap.Device.cpu "Link to this definition")

    cuda = Device.cuda[#](#pycolmap.Device.cuda "Link to this definition")

class pycolmap.CancellationToken(*self: [pycolmap.CancellationToken](#pycolmap.CancellationToken "pycolmap.CancellationToken")*)[#](#pycolmap.CancellationToken "Link to this definition")
:   cancel(*self: [pycolmap.CancellationToken](#pycolmap.CancellationToken "pycolmap.CancellationToken")*) → None[#](#pycolmap.CancellationToken.cancel "Link to this definition")

    property is\_cancelled[#](#pycolmap.CancellationToken.is_cancelled "Link to this definition")

class pycolmap.SensorType(*\*args*, *\*\*kwargs*)[#](#pycolmap.SensorType "Link to this definition")
:   Members:

    INVALID

    CAMERA

    IMU

    Overloaded function.

    1. `__init__(self: pycolmap.SensorType, value: typing.SupportsInt | typing.SupportsIndex) → None`
    2. `__init__(self: pycolmap.SensorType, name: str) → None`

    property name[#](#pycolmap.SensorType.name "Link to this definition")

    property value[#](#pycolmap.SensorType.value "Link to this definition")

    INVALID = SensorType.INVALID[#](#pycolmap.SensorType.INVALID "Link to this definition")

    CAMERA = SensorType.CAMERA[#](#pycolmap.SensorType.CAMERA "Link to this definition")

    IMU = SensorType.IMU[#](#pycolmap.SensorType.IMU "Link to this definition")

class pycolmap.sensor\_t(*\*args*, *\*\*kwargs*)[#](#pycolmap.sensor_t "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.sensor_t) → None`
    2. `__init__(self: pycolmap.sensor_t, type: pycolmap.SensorType, id: typing.SupportsInt | typing.SupportsIndex) → None`
    3. `__init__(self: pycolmap.sensor_t, arg0: dict) → None`
    4. `__init__(self: pycolmap.sensor_t, **kwargs) → None`

    property type[#](#pycolmap.sensor_t.type "Link to this definition")
    :   (SensorType, default: SensorType.INVALID)

    property id[#](#pycolmap.sensor_t.id "Link to this definition")
    :   (int, default: 4294967295)

    summary(*self: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*, *write\_type: bool = False*) → str[#](#pycolmap.sensor_t.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.sensor_t.mergedict "Link to this definition")

    todict(*self: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*, *recursive: bool = True*) → dict[#](#pycolmap.sensor_t.todict "Link to this definition")

class pycolmap.data\_t(*\*args*, *\*\*kwargs*)[#](#pycolmap.data_t "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.data_t) → None`
    2. `__init__(self: pycolmap.data_t, sensor_id: pycolmap.sensor_t, id: typing.SupportsInt | typing.SupportsIndex) → None`
    3. `__init__(self: pycolmap.data_t, arg0: dict) → None`
    4. `__init__(self: pycolmap.data_t, **kwargs) → None`

    property sensor\_id[#](#pycolmap.data_t.sensor_id "Link to this definition")
    :   (sensor\_t, default: sensor\_t(type=SensorType.INVALID, id=4294967295))

    property id[#](#pycolmap.data_t.id "Link to this definition")
    :   (int, default: 4294967295)

    summary(*self: [pycolmap.data\_t](#pycolmap.data_t "pycolmap.data_t")*, *write\_type: bool = False*) → str[#](#pycolmap.data_t.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.data_t.mergedict "Link to this definition")

    todict(*self: [pycolmap.data\_t](#pycolmap.data_t "pycolmap.data_t")*, *recursive: bool = True*) → dict[#](#pycolmap.data_t.todict "Link to this definition")

pycolmap.image\_pair\_to\_pair\_id( : *image\_id1: SupportsInt | SupportsIndex*, : *image\_id2: SupportsInt | SupportsIndex*, ) → int[#](#pycolmap.image_pair_to_pair_id "Link to this definition")

pycolmap.pair\_id\_to\_image\_pair(*pair\_id: SupportsInt | SupportsIndex*) → tuple[int, int][#](#pycolmap.pair_id_to_image_pair "Link to this definition")

pycolmap.should\_swap\_image\_pair( : *image\_id1: SupportsInt | SupportsIndex*, : *image\_id2: SupportsInt | SupportsIndex*, ) → bool[#](#pycolmap.should_swap_image_pair "Link to this definition")

pycolmap.seconds\_from\_timestamp(*t: SupportsInt | SupportsIndex*) → float[#](#pycolmap.seconds_from_timestamp "Link to this definition")

pycolmap.timestamp\_from\_seconds(*s: SupportsFloat | SupportsIndex*) → int[#](#pycolmap.timestamp_from_seconds "Link to this definition")

pycolmap.timestamp\_diff\_seconds( : *t1: SupportsInt | SupportsIndex*, : *t0: SupportsInt | SupportsIndex*, ) → float[#](#pycolmap.timestamp_diff_seconds "Link to this definition")

class pycolmap.logging[#](#pycolmap.logging "Link to this definition")
:   class Level(*self: [pycolmap.logging.Level](#pycolmap.logging.Level "pycolmap.logging.Level")*, *value: SupportsInt | SupportsIndex*)[#](#pycolmap.logging.Level "Link to this definition")
    :   Members:

        INFO

        WARNING

        ERROR

        FATAL

        ERROR = <Level.ERROR: 2>[#](#pycolmap.logging.Level.ERROR "Link to this definition")

        FATAL = <Level.FATAL: 3>[#](#pycolmap.logging.Level.FATAL "Link to this definition")

        INFO = <Level.INFO: 0>[#](#pycolmap.logging.Level.INFO "Link to this definition")

        WARNING = <Level.WARNING: 1>[#](#pycolmap.logging.Level.WARNING "Link to this definition")

        property name[#](#pycolmap.logging.Level.name "Link to this definition")

        property value[#](#pycolmap.logging.Level.value "Link to this definition")

    INFO = <Level.INFO: 0>[#](#pycolmap.logging.INFO "Link to this definition")

    WARNING = <Level.WARNING: 1>[#](#pycolmap.logging.WARNING "Link to this definition")

    ERROR = <Level.ERROR: 2>[#](#pycolmap.logging.ERROR "Link to this definition")

    FATAL = <Level.FATAL: 3>[#](#pycolmap.logging.FATAL "Link to this definition")

    minloglevel = 0[#](#pycolmap.logging.minloglevel "Link to this definition")

    stderrthreshold = 2[#](#pycolmap.logging.stderrthreshold "Link to this definition")

    log\_dir = ''[#](#pycolmap.logging.log_dir "Link to this definition")

    logtostderr = False[#](#pycolmap.logging.logtostderr "Link to this definition")

    alsologtostderr = True[#](#pycolmap.logging.alsologtostderr "Link to this definition")

    verbose\_level = 0[#](#pycolmap.logging.verbose_level "Link to this definition")

    static set\_log\_destination(*level: [pycolmap.logging.Level](#pycolmap.logging.Level "pycolmap.logging.Level")*, *path: os.PathLike | str | bytes*) → None[#](#pycolmap.logging.set_log_destination "Link to this definition")

    static verbose(*level: SupportsInt | SupportsIndex*, *message: str*) → None[#](#pycolmap.logging.verbose "Link to this definition")

    static info(*message: str*) → None[#](#pycolmap.logging.info "Link to this definition")

    static warning(*message: str*) → None[#](#pycolmap.logging.warning "Link to this definition")

    static error(*message: str*) → None[#](#pycolmap.logging.error "Link to this definition")

    static fatal(*message: str*) → None[#](#pycolmap.logging.fatal "Link to this definition")

    logtostdout = False[#](#pycolmap.logging.logtostdout "Link to this definition")

    colorlogtostdout = False[#](#pycolmap.logging.colorlogtostdout "Link to this definition")

    colorlogtostderr = False[#](#pycolmap.logging.colorlogtostderr "Link to this definition")

class pycolmap.Timer(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*)[#](#pycolmap.Timer "Link to this definition")
:   start(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → None[#](#pycolmap.Timer.start "Link to this definition")

    restart(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → None[#](#pycolmap.Timer.restart "Link to this definition")

    pause(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → None[#](#pycolmap.Timer.pause "Link to this definition")

    resume(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → None[#](#pycolmap.Timer.resume "Link to this definition")

    reset(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → None[#](#pycolmap.Timer.reset "Link to this definition")

    elapsed\_micro\_seconds(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → float[#](#pycolmap.Timer.elapsed_micro_seconds "Link to this definition")

    elapsed\_seconds(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → float[#](#pycolmap.Timer.elapsed_seconds "Link to this definition")

    elapsed\_minutes(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → float[#](#pycolmap.Timer.elapsed_minutes "Link to this definition")

    elapsed\_hours(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → float[#](#pycolmap.Timer.elapsed_hours "Link to this definition")

    print\_seconds(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → None[#](#pycolmap.Timer.print_seconds "Link to this definition")

    print\_minutes(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → None[#](#pycolmap.Timer.print_minutes "Link to this definition")

    print\_hours(*self: [pycolmap.Timer](#pycolmap.Timer "pycolmap.Timer")*) → None[#](#pycolmap.Timer.print_hours "Link to this definition")

class pycolmap.Rotation3d(*\*args*, *\*\*kwargs*)[#](#pycolmap.Rotation3d "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Rotation3d) → None`
    2. `__init__(self: pycolmap.Rotation3d, xyzw: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[4, 1]"]) → None`

    Quaternion in [x,y,z,w] format.

    3. `__init__(self: pycolmap.Rotation3d, matrix: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 3]"]) → None`

    3x3 rotation matrix.

    4. `__init__(self: pycolmap.Rotation3d, axis_angle: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 1]"]) → None`

    Axis-angle 3D vector.

    5. `__init__(self: pycolmap.Rotation3d, arg0: dict) → None`
    6. `__init__(self: pycolmap.Rotation3d, **kwargs) → None`

    static from\_buffer(*array: Annotated[numpy.typing.ArrayLike, numpy.float64]*) → [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")[#](#pycolmap.Rotation3d.from_buffer "Link to this definition")
    :   Create from numpy array view (zero-copy if contiguous).

    property quat[#](#pycolmap.Rotation3d.quat "Link to this definition")
    :   Quaternion in [x,y,z,w] format. (ndarray, default: array([0., 0., 0., 1.]))

    normalize(*self: [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")*) → None[#](#pycolmap.Rotation3d.normalize "Link to this definition")

    matrix(*self: [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 3]'][#](#pycolmap.Rotation3d.matrix "Link to this definition")

    norm(*self: [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")*) → float[#](#pycolmap.Rotation3d.norm "Link to this definition")

    angle(*self: [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")*) → float[#](#pycolmap.Rotation3d.angle "Link to this definition")

    angle\_to(*self: [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")*, *other: [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")*) → float[#](#pycolmap.Rotation3d.angle_to "Link to this definition")

    inverse(*self: [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")*) → [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")[#](#pycolmap.Rotation3d.inverse "Link to this definition")

    summary(*self: [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")*, *write\_type: bool = False*) → str[#](#pycolmap.Rotation3d.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.Rotation3d.mergedict "Link to this definition")

    todict(*self: [pycolmap.Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")*, *recursive: bool = True*) → dict[#](#pycolmap.Rotation3d.todict "Link to this definition")

class pycolmap.AlignedBox3d(*\*args*, *\*\*kwargs*)[#](#pycolmap.AlignedBox3d "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.AlignedBox3d) → None`
    2. `__init__(self: pycolmap.AlignedBox3d, min: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 1]"], max: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 1]"]) → None`
    3. `__init__(self: pycolmap.AlignedBox3d, arg0: dict) → None`
    4. `__init__(self: pycolmap.AlignedBox3d, **kwargs) → None`

    property min[#](#pycolmap.AlignedBox3d.min "Link to this definition")
    :   (ndarray, default: array([1.79769313e+308, 1.79769313e+308, 1.79769313e+308]))

    property max[#](#pycolmap.AlignedBox3d.max "Link to this definition")
    :   (ndarray, default: array([-1.79769313e+308, -1.79769313e+308, -1.79769313e+308]))

    diagonal(*self: [pycolmap.AlignedBox3d](#pycolmap.AlignedBox3d "pycolmap.AlignedBox3d")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 1]'][#](#pycolmap.AlignedBox3d.diagonal "Link to this definition")

    contains\_point( : *self: [pycolmap.AlignedBox3d](#pycolmap.AlignedBox3d "pycolmap.AlignedBox3d")*, : *point: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 1]']*, ) → bool[#](#pycolmap.AlignedBox3d.contains_point "Link to this definition")

    contains\_bbox(*self: [pycolmap.AlignedBox3d](#pycolmap.AlignedBox3d "pycolmap.AlignedBox3d")*, *other: [pycolmap.AlignedBox3d](#pycolmap.AlignedBox3d "pycolmap.AlignedBox3d")*) → bool[#](#pycolmap.AlignedBox3d.contains_bbox "Link to this definition")

    summary(*self: [pycolmap.AlignedBox3d](#pycolmap.AlignedBox3d "pycolmap.AlignedBox3d")*, *write\_type: bool = False*) → str[#](#pycolmap.AlignedBox3d.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.AlignedBox3d.mergedict "Link to this definition")

    todict(*self: [pycolmap.AlignedBox3d](#pycolmap.AlignedBox3d "pycolmap.AlignedBox3d")*, *recursive: bool = True*) → dict[#](#pycolmap.AlignedBox3d.todict "Link to this definition")

class pycolmap.Rigid3d(*\*args*, *\*\*kwargs*)[#](#pycolmap.Rigid3d "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Rigid3d) → None`
    2. `__init__(self: pycolmap.Rigid3d, rotation: Rotation3d, translation: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 1]"]) → None`
    3. `__init__(self: pycolmap.Rigid3d, matrix: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 4]"]) → None`

    3x4 transformation matrix.

    4. `__init__(self: pycolmap.Rigid3d, arg0: dict) → None`
    5. `__init__(self: pycolmap.Rigid3d, **kwargs) → None`

    property params[#](#pycolmap.Rigid3d.params "Link to this definition")
    :   (ndarray, default: array([0., 0., 0., 1., 0., 0., 0.]))

    property rotation[#](#pycolmap.Rigid3d.rotation "Link to this definition")
    :   (Rotation3d, default: Rotation3d(xyzw=[0, 0, 0, 1]))

    property translation[#](#pycolmap.Rigid3d.translation "Link to this definition")
    :   (ndarray, default: array([0., 0., 0.]))

    matrix(*self: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 4]'][#](#pycolmap.Rigid3d.matrix "Link to this definition")

    tgt\_origin\_in\_src(*self: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 1]'][#](#pycolmap.Rigid3d.tgt_origin_in_src "Link to this definition")

    adjoint(*self: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[6, 6]'][#](#pycolmap.Rigid3d.adjoint "Link to this definition")

    adjoint\_inverse(*self: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[6, 6]'][#](#pycolmap.Rigid3d.adjoint_inverse "Link to this definition")

    inverse(*self: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*) → [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")[#](#pycolmap.Rigid3d.inverse "Link to this definition")

    static interpolate( : *cam\_from\_world1: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, : *cam\_from\_world2: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, : *t: SupportsFloat | SupportsIndex*, ) → [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")[#](#pycolmap.Rigid3d.interpolate "Link to this definition")

    summary(*self: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, *write\_type: bool = False*) → str[#](#pycolmap.Rigid3d.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.Rigid3d.mergedict "Link to this definition")

    todict(*self: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, *recursive: bool = True*) → dict[#](#pycolmap.Rigid3d.todict "Link to this definition")

pycolmap.get\_covariance\_for\_inverse( : *rigid3d: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, : *covar: Annotated[numpy.typing.ArrayLike, numpy.float64, '[6, 6]']*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[6, 6]'][#](#pycolmap.get_covariance_for_inverse "Link to this definition")

pycolmap.get\_covariance\_for\_composed\_rigid3d( : *left\_rigid3d: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, : *joint\_covar: Annotated[numpy.typing.ArrayLike, numpy.float64, '[12, 12]']*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[6, 6]'][#](#pycolmap.get_covariance_for_composed_rigid3d "Link to this definition")

pycolmap.get\_covariance\_for\_relative\_rigid3d( : *base\_rigid3d: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, : *target\_rigid3d: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, : *joint\_covar: Annotated[numpy.typing.ArrayLike, numpy.float64, '[12, 12]']*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[6, 6]'][#](#pycolmap.get_covariance_for_relative_rigid3d "Link to this definition")

pycolmap.average\_quaternions( : *quats: collections.abc.Sequence[[Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")]*, : *weights: collections.abc.Sequence[SupportsFloat | SupportsIndex]*, ) → [Rotation3d](#pycolmap.Rotation3d "pycolmap.Rotation3d")[#](#pycolmap.average_quaternions "Link to this definition")

pycolmap.interpolate\_camera\_poses( : *cam1\_from\_world: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, : *cam2\_from\_world: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, : *t: SupportsFloat | SupportsIndex*, ) → [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")[#](#pycolmap.interpolate_camera_poses "Link to this definition")

class pycolmap.Sim3d(*\*args*, *\*\*kwargs*)[#](#pycolmap.Sim3d "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Sim3d) → None`
    2. `__init__(self: pycolmap.Sim3d, scale: typing.SupportsFloat | typing.SupportsIndex, rotation: Rotation3d, translation: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 1]"]) → None`
    3. `__init__(self: pycolmap.Sim3d, matrix: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 4]"]) → None`

    3x4 transformation matrix.

    4. `__init__(self: pycolmap.Sim3d, arg0: dict) → None`
    5. `__init__(self: pycolmap.Sim3d, **kwargs) → None`

    property params[#](#pycolmap.Sim3d.params "Link to this definition")
    :   (ndarray, default: array([0., 0., 0., 1., 0., 0., 0., 1.]))

    property scale[#](#pycolmap.Sim3d.scale "Link to this definition")
    :   (ndarray, default: array(1.))

    property rotation[#](#pycolmap.Sim3d.rotation "Link to this definition")
    :   (Rotation3d, default: Rotation3d(xyzw=[0, 0, 0, 1]))

    property translation[#](#pycolmap.Sim3d.translation "Link to this definition")
    :   (ndarray, default: array([0., 0., 0.]))

    matrix(*self: [pycolmap.Sim3d](#pycolmap.Sim3d "pycolmap.Sim3d")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 4]'][#](#pycolmap.Sim3d.matrix "Link to this definition")

    transform\_camera\_world(*self: [pycolmap.Sim3d](#pycolmap.Sim3d "pycolmap.Sim3d")*, *cam\_from\_world: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*) → [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")[#](#pycolmap.Sim3d.transform_camera_world "Link to this definition")

    inverse(*self: [pycolmap.Sim3d](#pycolmap.Sim3d "pycolmap.Sim3d")*) → [pycolmap.Sim3d](#pycolmap.Sim3d "pycolmap.Sim3d")[#](#pycolmap.Sim3d.inverse "Link to this definition")

    summary(*self: [pycolmap.Sim3d](#pycolmap.Sim3d "pycolmap.Sim3d")*, *write\_type: bool = False*) → str[#](#pycolmap.Sim3d.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.Sim3d.mergedict "Link to this definition")

    todict(*self: [pycolmap.Sim3d](#pycolmap.Sim3d "pycolmap.Sim3d")*, *recursive: bool = True*) → dict[#](#pycolmap.Sim3d.todict "Link to this definition")

class pycolmap.PosePriorCoordinateSystem(*\*args*, *\*\*kwargs*)[#](#pycolmap.PosePriorCoordinateSystem "Link to this definition")
:   Members:

    UNDEFINED

    WGS84

    CARTESIAN

    Overloaded function.

    1. `__init__(self: pycolmap.PosePriorCoordinateSystem, value: typing.SupportsInt | typing.SupportsIndex) → None`
    2. `__init__(self: pycolmap.PosePriorCoordinateSystem, name: str) → None`

    property name[#](#pycolmap.PosePriorCoordinateSystem.name "Link to this definition")

    property value[#](#pycolmap.PosePriorCoordinateSystem.value "Link to this definition")

    UNDEFINED = PosePriorCoordinateSystem.UNDEFINED[#](#pycolmap.PosePriorCoordinateSystem.UNDEFINED "Link to this definition")

    WGS84 = PosePriorCoordinateSystem.WGS84[#](#pycolmap.PosePriorCoordinateSystem.WGS84 "Link to this definition")

    CARTESIAN = PosePriorCoordinateSystem.CARTESIAN[#](#pycolmap.PosePriorCoordinateSystem.CARTESIAN "Link to this definition")

class pycolmap.PosePrior(*\*args*, *\*\*kwargs*)[#](#pycolmap.PosePrior "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.PosePrior) → None`
    2. `__init__(self: pycolmap.PosePrior, arg0: dict) → None`
    3. `__init__(self: pycolmap.PosePrior, **kwargs) → None`

    property pose\_prior\_id[#](#pycolmap.PosePrior.pose_prior_id "Link to this definition")
    :   (int, default: 4294967295)

    property corr\_data\_id[#](#pycolmap.PosePrior.corr_data_id "Link to this definition")
    :   (data\_t, default: data\_t(sensor\_id=sensor\_t(type=SensorType.INVALID, id=4294967295), id=4294967295))

    property position[#](#pycolmap.PosePrior.position "Link to this definition")
    :   (ndarray, default: array([nan, nan, nan]))

    property position\_covariance[#](#pycolmap.PosePrior.position_covariance "Link to this definition")
    :   (ndarray, default: array([[nan, nan, nan],
        [nan, nan, nan],
        [nan, nan, nan]]))

    property coordinate\_system[#](#pycolmap.PosePrior.coordinate_system "Link to this definition")
    :   (PosePriorCoordinateSystem, default: PosePriorCoordinateSystem.UNDEFINED)

    property gravity[#](#pycolmap.PosePrior.gravity "Link to this definition")
    :   (ndarray, default: array([nan, nan, nan]))

    has\_position(*self: [pycolmap.PosePrior](#pycolmap.PosePrior "pycolmap.PosePrior")*) → bool[#](#pycolmap.PosePrior.has_position "Link to this definition")

    has\_position\_cov(*self: [pycolmap.PosePrior](#pycolmap.PosePrior "pycolmap.PosePrior")*) → bool[#](#pycolmap.PosePrior.has_position_cov "Link to this definition")

    has\_gravity(*self: [pycolmap.PosePrior](#pycolmap.PosePrior "pycolmap.PosePrior")*) → bool[#](#pycolmap.PosePrior.has_gravity "Link to this definition")

    summary(*self: [pycolmap.PosePrior](#pycolmap.PosePrior "pycolmap.PosePrior")*, *write\_type: bool = False*) → str[#](#pycolmap.PosePrior.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.PosePrior.mergedict "Link to this definition")

    todict(*self: [pycolmap.PosePrior](#pycolmap.PosePrior "pycolmap.PosePrior")*, *recursive: bool = True*) → dict[#](#pycolmap.PosePrior.todict "Link to this definition")

pycolmap.compute\_rot90\_from\_gravity(*gravity: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 1]']*) → int[#](#pycolmap.compute_rot90_from_gravity "Link to this definition")
:   Compute number of 90 deg CCW rotations to make sensor upright.

class pycolmap.GPSTransformEllipsoid(*\*args*, *\*\*kwargs*)[#](#pycolmap.GPSTransformEllipsoid "Link to this definition")
:   Members:

    GRS80

    WGS84

    Overloaded function.

    1. `__init__(self: pycolmap.GPSTransformEllipsoid, value: typing.SupportsInt | typing.SupportsIndex) → None`
    2. `__init__(self: pycolmap.GPSTransformEllipsoid, name: str) → None`

    property name[#](#pycolmap.GPSTransformEllipsoid.name "Link to this definition")

    property value[#](#pycolmap.GPSTransformEllipsoid.value "Link to this definition")

    GRS80 = GPSTransformEllipsoid.GRS80[#](#pycolmap.GPSTransformEllipsoid.GRS80 "Link to this definition")

    WGS84 = GPSTransformEllipsoid.WGS84[#](#pycolmap.GPSTransformEllipsoid.WGS84 "Link to this definition")

class pycolmap.GPSTransform(*self: [pycolmap.GPSTransform](#pycolmap.GPSTransform "pycolmap.GPSTransform")*, *ellipsoid: [pycolmap.GPSTransformEllipsoid](#pycolmap.GPSTransformEllipsoid "pycolmap.GPSTransformEllipsoid") = GPSTransformEllipsoid.GRS80*)[#](#pycolmap.GPSTransform "Link to this definition")
:   ellipsoid\_to\_ecef( : *self: [pycolmap.GPSTransform](#pycolmap.GPSTransform "pycolmap.GPSTransform")*, : *lat\_lon\_alt: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[m, 3]'][#](#pycolmap.GPSTransform.ellipsoid_to_ecef "Link to this definition")

    ecef\_to\_ellipsoid( : *self: [pycolmap.GPSTransform](#pycolmap.GPSTransform "pycolmap.GPSTransform")*, : *xyz\_in\_ecef: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[m, 3]'][#](#pycolmap.GPSTransform.ecef_to_ellipsoid "Link to this definition")

    ellipsoid\_to\_enu( : *self: [pycolmap.GPSTransform](#pycolmap.GPSTransform "pycolmap.GPSTransform")*, : *lat\_lon\_alt: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, : *ref\_lat: SupportsFloat | SupportsIndex*, : *ref\_lon: SupportsFloat | SupportsIndex*, : *ref\_alt: SupportsFloat | SupportsIndex*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[m, 3]'][#](#pycolmap.GPSTransform.ellipsoid_to_enu "Link to this definition")

    ecef\_to\_enu( : *self: [pycolmap.GPSTransform](#pycolmap.GPSTransform "pycolmap.GPSTransform")*, : *xyz\_in\_ecef: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, : *ref\_ecef: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 1]']*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[m, 3]'][#](#pycolmap.GPSTransform.ecef_to_enu "Link to this definition")

    enu\_to\_ellipsoid( : *self: [pycolmap.GPSTransform](#pycolmap.GPSTransform "pycolmap.GPSTransform")*, : *xyz\_in\_enu: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, : *ref\_lat: SupportsFloat | SupportsIndex*, : *ref\_lon: SupportsFloat | SupportsIndex*, : *ref\_alt: SupportsFloat | SupportsIndex*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[m, 3]'][#](#pycolmap.GPSTransform.enu_to_ellipsoid "Link to this definition")

    enu\_to\_ecef( : *self: [pycolmap.GPSTransform](#pycolmap.GPSTransform "pycolmap.GPSTransform")*, : *xyz\_in\_enu: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, : *ref\_lat: SupportsFloat | SupportsIndex*, : *ref\_lon: SupportsFloat | SupportsIndex*, : *ref\_alt: SupportsFloat | SupportsIndex*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[m, 3]'][#](#pycolmap.GPSTransform.enu_to_ecef "Link to this definition")

    ellipsoid\_to\_utm( : *self: [pycolmap.GPSTransform](#pycolmap.GPSTransform "pycolmap.GPSTransform")*, : *lat\_lon\_alt: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, ) → tuple[Annotated[numpy.typing.NDArray[numpy.float64], '[m, 3]'], int][#](#pycolmap.GPSTransform.ellipsoid_to_utm "Link to this definition")

    utm\_to\_ellipsoid( : *self: [pycolmap.GPSTransform](#pycolmap.GPSTransform "pycolmap.GPSTransform")*, : *xyz\_in\_utm: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, : *zone: SupportsInt | SupportsIndex*, : *is\_north: bool*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[m, 3]'][#](#pycolmap.GPSTransform.utm_to_ellipsoid "Link to this definition")

pycolmap.pose\_from\_homography\_matrix( : *H: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 3]']*, : *K1: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 3]']*, : *K2: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 3]']*, : *cam\_rays1: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, : *cam\_rays2: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, ) → dict[#](#pycolmap.pose_from_homography_matrix "Link to this definition")
:   Recover the most probable pose from the given homography matrix using the cheirality check.

pycolmap.essential\_matrix\_from\_pose( : *cam2\_from\_cam1: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 3]'][#](#pycolmap.essential_matrix_from_pose "Link to this definition")
:   Construct essential matrix from relative pose.

pycolmap.triangulate\_point(*\*args*, *\*\*kwargs*)[#](#pycolmap.triangulate_point "Link to this definition")
:   Overloaded function.

    1. `triangulate_point(cam1_from_world: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 4]"], cam2_from_world: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 4]"], cam_point1: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[2, 1]"], cam_point2: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[2, 1]"]) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[3, 1]"] | None`

    Triangulate point in world from two-view observation.

    2. `triangulate_point(cam1_from_world: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 4]"], cam2_from_world: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 4]"], cam_ray1: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 1]"], cam_ray2: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 1]"]) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[3, 1]"] | None`

    Triangulate point in world from two-view bearing-vector observation.

pycolmap.triangulate\_multi\_view\_point( : *cams\_from\_world: collections.abc.Sequence[Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 4]']]*, : *cam\_rays: Annotated[numpy.typing.ArrayLike, numpy.float64, '[m, 3]']*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 1]'] | None[#](#pycolmap.triangulate_multi_view_point "Link to this definition")
:   Triangulate point in world from multi-view bearing-vector observations.

pycolmap.calculate\_triangulation\_angle( : *proj\_center1: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 1]']*, : *proj\_center2: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 1]']*, : *point3D: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 1]']*, ) → float[#](#pycolmap.calculate_triangulation_angle "Link to this definition")
:   Calculate triangulation angle in radians.

pycolmap.triangulate\_mid\_point( : *cam2\_from\_cam1: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, : *cam\_ray1: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 1]']*, : *cam\_ray2: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 1]']*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 1]'] | None[#](#pycolmap.triangulate_mid_point "Link to this definition")
:   Triangulate mid-point in first camera from two-view observation.

class pycolmap.RANSACOptions(*\*args*, *\*\*kwargs*)[#](#pycolmap.RANSACOptions "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.RANSACOptions) → None`
    2. `__init__(self: pycolmap.RANSACOptions, arg0: dict) → None`
    3. `__init__(self: pycolmap.RANSACOptions, **kwargs) → None`

    property max\_error[#](#pycolmap.RANSACOptions.max_error "Link to this definition")
    :   (float, default: 4.0)

    property min\_inlier\_ratio[#](#pycolmap.RANSACOptions.min_inlier_ratio "Link to this definition")
    :   (float, default: 0.01)

    property confidence[#](#pycolmap.RANSACOptions.confidence "Link to this definition")
    :   (float, default: 0.9999)

    property dyn\_num\_trials\_multiplier[#](#pycolmap.RANSACOptions.dyn_num_trials_multiplier "Link to this definition")
    :   (float, default: 3.0)

    property min\_num\_trials[#](#pycolmap.RANSACOptions.min_num_trials "Link to this definition")
    :   (int, default: 1000)

    property max\_num\_trials[#](#pycolmap.RANSACOptions.max_num_trials "Link to this definition")
    :   (int, default: 100000)

    property random\_seed[#](#pycolmap.RANSACOptions.random_seed "Link to this definition")
    :   (int, default: -1)

    property num\_threads[#](#pycolmap.RANSACOptions.num_threads "Link to this definition")
    :   (int, default: 1)

    check(*self: [pycolmap.RANSACOptions](#pycolmap.RANSACOptions "pycolmap.RANSACOptions")*) → None[#](#pycolmap.RANSACOptions.check "Link to this definition")

    summary(*self: [pycolmap.RANSACOptions](#pycolmap.RANSACOptions "pycolmap.RANSACOptions")*, *write\_type: bool = False*) → str[#](#pycolmap.RANSACOptions.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.RANSACOptions.mergedict "Link to this definition")

    todict(*self: [pycolmap.RANSACOptions](#pycolmap.RANSACOptions "pycolmap.RANSACOptions")*, *recursive: bool = True*) → dict[#](#pycolmap.RANSACOptions.todict "Link to this definition")

class pycolmap.BitmapRescaleFilter(*\*args*, *\*\*kwargs*)[#](#pycolmap.BitmapRescaleFilter "Link to this definition")
:   Members:

    BILINEAR

    BOX

    Overloaded function.

    1. `__init__(self: pycolmap.BitmapRescaleFilter, value: typing.SupportsInt | typing.SupportsIndex) → None`
    2. `__init__(self: pycolmap.BitmapRescaleFilter, name: str) → None`

    property name[#](#pycolmap.BitmapRescaleFilter.name "Link to this definition")

    property value[#](#pycolmap.BitmapRescaleFilter.value "Link to this definition")

    BILINEAR = BitmapRescaleFilter.BILINEAR[#](#pycolmap.BitmapRescaleFilter.BILINEAR "Link to this definition")

    BOX = BitmapRescaleFilter.BOX[#](#pycolmap.BitmapRescaleFilter.BOX "Link to this definition")

class pycolmap.Bitmap(*\*args*, *\*\*kwargs*)[#](#pycolmap.Bitmap "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Bitmap) → None`
    2. `__init__(self: pycolmap.Bitmap, width: typing.SupportsInt | typing.SupportsIndex, height: typing.SupportsInt | typing.SupportsIndex, as_rgb: bool, linear_colorspace: bool = False) → None`

    to\_array(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → numpy.typing.NDArray[numpy.uint8][#](#pycolmap.Bitmap.to_array "Link to this definition")

    static from\_array( : *array: Annotated[numpy.typing.ArrayLike, numpy.uint8]*, : *linear\_colorspace: bool = False*, ) → [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")[#](#pycolmap.Bitmap.from_array "Link to this definition")
    :   Create bitmap as a copy of array. Returns RGB bitmap, if array has shape (H, W, 3), or grayscale bitmap, if array has shape (H, W[, 1]).

    write(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*, *path: os.PathLike | str | bytes*, *delinearize\_colorspace: bool = True*) → bool[#](#pycolmap.Bitmap.write "Link to this definition")
    :   Write bitmap to file at given path. Defaults to converting to sRGB colorspace for file storage.

    static read(*path: os.PathLike | str | bytes*, *as\_rgb: bool*, *linearize\_colorspace: bool = False*) → [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap") | None[#](#pycolmap.Bitmap.read "Link to this definition")
    :   Read bitmap at given path and convert to grey- or colorscale. Defaults to keeping the original colorspace (potentially non-linear) for image processing.

    rescale( : *self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*, : *new\_width: SupportsInt | SupportsIndex*, : *new\_height: SupportsInt | SupportsIndex*, : *filter: [pycolmap.BitmapRescaleFilter](#pycolmap.BitmapRescaleFilter "pycolmap.BitmapRescaleFilter") = BitmapRescaleFilter.BILINEAR*, ) → None[#](#pycolmap.Bitmap.rescale "Link to this definition")
    :   Rescale image to the new dimensions.

    thumbnail( : *self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*, : *max\_image\_size: SupportsInt | SupportsIndex*, : *filter: [pycolmap.BitmapRescaleFilter](#pycolmap.BitmapRescaleFilter "pycolmap.BitmapRescaleFilter") = BitmapRescaleFilter.BILINEAR*, ) → float[#](#pycolmap.Bitmap.thumbnail "Link to this definition")
    :   Downscale the image so neither dimension exceeds max\_image\_size, preserving the aspect ratio. Images already within the bound are left unchanged. Returns the applied scale factor (1 if no rescaling was necessary).

    rot90(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*, *arg0: SupportsInt | SupportsIndex*) → None[#](#pycolmap.Bitmap.rot90 "Link to this definition")
    :   Rotate image by k \* 90 degrees counter-clockwise.

    property width[#](#pycolmap.Bitmap.width "Link to this definition")
    :   Width of the image.

    property height[#](#pycolmap.Bitmap.height "Link to this definition")
    :   Height of the image.

    property channels[#](#pycolmap.Bitmap.channels "Link to this definition")
    :   Number of channels of the image.

    property is\_rgb[#](#pycolmap.Bitmap.is_rgb "Link to this definition")
    :   Whether the image is colorscale.

    property is\_grey[#](#pycolmap.Bitmap.is_grey "Link to this definition")
    :   Whether the image is greyscale.

    property is\_empty[#](#pycolmap.Bitmap.is_empty "Link to this definition")
    :   Whether the image is empty.

    property bits\_per\_pixel[#](#pycolmap.Bitmap.bits_per_pixel "Link to this definition")
    :   Number of bits per pixel (8 for grey, 24 for RGB).

    property pitch[#](#pycolmap.Bitmap.pitch "Link to this definition")
    :   Scan line size in bytes (stride).

    clone(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")[#](#pycolmap.Bitmap.clone "Link to this definition")
    :   Clone the image to a new bitmap.

    clone\_as\_grey(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")[#](#pycolmap.Bitmap.clone_as_grey "Link to this definition")
    :   Clone the image as grayscale.

    clone\_as\_rgb(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")[#](#pycolmap.Bitmap.clone_as_rgb "Link to this definition")
    :   Clone the image as RGB.

    set\_jpeg\_quality(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*, *quality: SupportsInt | SupportsIndex*) → None[#](#pycolmap.Bitmap.set_jpeg_quality "Link to this definition")
    :   Set compression quality when writing to JPEG in the range [1, 100]. Lower values reduce quality and file size. By default, bitmaps are written in superb (100) quality, if not otherwise specified.

    exif\_orientation(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → int | None[#](#pycolmap.Bitmap.exif_orientation "Link to this definition")
    :   Extract EXIF orientation. Returns None if not available.

    exif\_camera\_model(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → str | None[#](#pycolmap.Bitmap.exif_camera_model "Link to this definition")
    :   Extract EXIF camera model. Returns None if not available.

    exif\_focal\_length(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → float | None[#](#pycolmap.Bitmap.exif_focal_length "Link to this definition")
    :   Extract EXIF focal length. Returns None if not available.

    exif\_latitude(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → float | None[#](#pycolmap.Bitmap.exif_latitude "Link to this definition")
    :   Extract EXIF latitude. Returns None if not available.

    exif\_longitude(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → float | None[#](#pycolmap.Bitmap.exif_longitude "Link to this definition")
    :   Extract EXIF longitude. Returns None if not available.

    exif\_altitude(*self: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*) → float | None[#](#pycolmap.Bitmap.exif_altitude "Link to this definition")
    :   Extract EXIF altitude. Returns None if not available.

class pycolmap.Rig(*\*args*, *\*\*kwargs*)[#](#pycolmap.Rig "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Rig) → None`
    2. `__init__(self: pycolmap.Rig, arg0: dict) → None`
    3. `__init__(self: pycolmap.Rig, **kwargs) → None`

    property rig\_id[#](#pycolmap.Rig.rig_id "Link to this definition")
    :   Unique identifier of the rig. (int, default: 4294967295)

    add\_ref\_sensor(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, *arg0: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*) → None[#](#pycolmap.Rig.add_ref_sensor "Link to this definition")
    :   sensor\_idAdd reference sensor.

    add\_sensor(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, *arg0: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*, *arg1: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d") | None*) → None[#](#pycolmap.Rig.add_sensor "Link to this definition")
    :   sensor\_idAdd non-reference sensor.

    has\_sensor(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, *arg0: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*) → bool[#](#pycolmap.Rig.has_sensor "Link to this definition")
    :   Whether the rig has a specific sensor.

    is\_ref\_sensor(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, *arg0: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*) → bool[#](#pycolmap.Rig.is_ref_sensor "Link to this definition")
    :   Check whether the given sensor is the reference sensor.

    has\_sensor\_from\_rig(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, *sensor\_id: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*) → bool[#](#pycolmap.Rig.has_sensor_from_rig "Link to this definition")
    :   Check if sensor has calibrated transformation from rig.

    num\_sensors(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*) → int[#](#pycolmap.Rig.num_sensors "Link to this definition")
    :   The number of sensors in the rig.

    property ref\_sensor\_id[#](#pycolmap.Rig.ref_sensor_id "Link to this definition")
    :   The reference sensor’s identifier. (sensor\_t, default: sensor\_t(type=SensorType.INVALID, id=4294967295))

    sensor\_ids(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*) → set[[pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")][#](#pycolmap.Rig.sensor_ids "Link to this definition")
    :   Get all sensor ids (including the reference sensor) in the rig.

    sensor\_from\_rig(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, *sensor\_id: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*) → [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d") | None[#](#pycolmap.Rig.sensor_from_rig "Link to this definition")
    :   The transformation from rig to the sensor.

    set\_sensor\_from\_rig( : *self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, : *sensor\_id: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*, : *sensor\_from\_rig: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d") | None*, ) → None[#](#pycolmap.Rig.set_sensor_from_rig "Link to this definition")
    :   Set the sensor\_from\_rig transformation.

    reset\_sensor\_from\_rig(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, *sensor\_id: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*) → None[#](#pycolmap.Rig.reset_sensor_from_rig "Link to this definition")
    :   Reset the sensor’s calibration.

    property non\_ref\_sensors[#](#pycolmap.Rig.non_ref_sensors "Link to this definition")
    :   Access all sensors in the rig except for reference sensor (dict, default: {})

    summary(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, *write\_type: bool = False*) → str[#](#pycolmap.Rig.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.Rig.mergedict "Link to this definition")

    todict(*self: [pycolmap.Rig](#pycolmap.Rig "pycolmap.Rig")*, *recursive: bool = True*) → dict[#](#pycolmap.Rig.todict "Link to this definition")

class pycolmap.RigMap(*self: [pycolmap.RigMap](#pycolmap.RigMap "pycolmap.RigMap")*)[#](#pycolmap.RigMap "Link to this definition")
:   keys(*self: [pycolmap.RigMap](#pycolmap.RigMap "pycolmap.RigMap")*) → [pycolmap.KeysView](#pycolmap.KeysView "pycolmap.KeysView")[#](#pycolmap.RigMap.keys "Link to this definition")

    values(*self: [pycolmap.RigMap](#pycolmap.RigMap "pycolmap.RigMap")*) → [pycolmap.ValuesView](#pycolmap.ValuesView "pycolmap.ValuesView")[#](#pycolmap.RigMap.values "Link to this definition")

    items(*self: [pycolmap.RigMap](#pycolmap.RigMap "pycolmap.RigMap")*) → [pycolmap.ItemsView](#pycolmap.ItemsView "pycolmap.ItemsView")[#](#pycolmap.RigMap.items "Link to this definition")

class pycolmap.KeysView[#](#pycolmap.KeysView "Link to this definition")

class pycolmap.ValuesView[#](#pycolmap.ValuesView "Link to this definition")

class pycolmap.ItemsView[#](#pycolmap.ItemsView "Link to this definition")

class pycolmap.FeatureExtractorType(*self: [pycolmap.FeatureExtractorType](#pycolmap.FeatureExtractorType "pycolmap.FeatureExtractorType")*, *value: SupportsInt | SupportsIndex*)[#](#pycolmap.FeatureExtractorType "Link to this definition")
:   Members:

    UNDEFINED

    SIFT

    ALIKED\_N16ROT

    ALIKED\_N32

    LOMA\_B

    LOMA\_B128

    property name[#](#pycolmap.FeatureExtractorType.name "Link to this definition")

    property value[#](#pycolmap.FeatureExtractorType.value "Link to this definition")

    UNDEFINED = <FeatureExtractorType.UNDEFINED: -1>[#](#pycolmap.FeatureExtractorType.UNDEFINED "Link to this definition")

    SIFT = <FeatureExtractorType.SIFT: 0>[#](#pycolmap.FeatureExtractorType.SIFT "Link to this definition")

    ALIKED\_N16ROT = <FeatureExtractorType.ALIKED\_N16ROT: 1>[#](#pycolmap.FeatureExtractorType.ALIKED_N16ROT "Link to this definition")

    ALIKED\_N32 = <FeatureExtractorType.ALIKED\_N32: 2>[#](#pycolmap.FeatureExtractorType.ALIKED_N32 "Link to this definition")

    LOMA\_B = <FeatureExtractorType.LOMA\_B: 3>[#](#pycolmap.FeatureExtractorType.LOMA_B "Link to this definition")

    LOMA\_B128 = <FeatureExtractorType.LOMA\_B128: 4>[#](#pycolmap.FeatureExtractorType.LOMA_B128 "Link to this definition")

class pycolmap.FeatureDescriptors(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureDescriptors "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.FeatureDescriptors) → None`
    2. `__init__(self: pycolmap.FeatureDescriptors, type: pycolmap.FeatureExtractorType, data: typing.Annotated[numpy.typing.ArrayLike, numpy.uint8, "[m, n]"]) → None`
    3. `__init__(self: pycolmap.FeatureDescriptors, arg0: dict) → None`
    4. `__init__(self: pycolmap.FeatureDescriptors, **kwargs) → None`

    property type[#](#pycolmap.FeatureDescriptors.type "Link to this definition")
    :   (FeatureExtractorType, default: <FeatureExtractorType.UNDEFINED: -1>)

    property data[#](#pycolmap.FeatureDescriptors.data "Link to this definition")
    :   (ndarray, default: array([], shape=(0, 0), dtype=uint8))

    static from\_float(*float\_desc: [pycolmap.FeatureDescriptorsFloat](#pycolmap.FeatureDescriptorsFloat "pycolmap.FeatureDescriptorsFloat")*) → [pycolmap.FeatureDescriptors](#pycolmap.FeatureDescriptors "pycolmap.FeatureDescriptors")[#](#pycolmap.FeatureDescriptors.from_float "Link to this definition")
    :   Create from float descriptors by reinterpreting float32 data as uint8 bytes.

    to\_float(*self: [pycolmap.FeatureDescriptors](#pycolmap.FeatureDescriptors "pycolmap.FeatureDescriptors")*) → [pycolmap.FeatureDescriptorsFloat](#pycolmap.FeatureDescriptorsFloat "pycolmap.FeatureDescriptorsFloat")[#](#pycolmap.FeatureDescriptors.to_float "Link to this definition")
    :   Convert to float descriptors by reinterpreting uint8 data as float32.

    summary(*self: [pycolmap.FeatureDescriptors](#pycolmap.FeatureDescriptors "pycolmap.FeatureDescriptors")*, *write\_type: bool = False*) → str[#](#pycolmap.FeatureDescriptors.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.FeatureDescriptors.mergedict "Link to this definition")

    todict(*self: [pycolmap.FeatureDescriptors](#pycolmap.FeatureDescriptors "pycolmap.FeatureDescriptors")*, *recursive: bool = True*) → dict[#](#pycolmap.FeatureDescriptors.todict "Link to this definition")

class pycolmap.FeatureDescriptorsFloat(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureDescriptorsFloat "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.FeatureDescriptorsFloat) → None`
    2. `__init__(self: pycolmap.FeatureDescriptorsFloat, type: pycolmap.FeatureExtractorType, data: typing.Annotated[numpy.typing.ArrayLike, numpy.float32, "[m, n]"]) → None`
    3. `__init__(self: pycolmap.FeatureDescriptorsFloat, arg0: dict) → None`
    4. `__init__(self: pycolmap.FeatureDescriptorsFloat, **kwargs) → None`

    property type[#](#pycolmap.FeatureDescriptorsFloat.type "Link to this definition")
    :   (FeatureExtractorType, default: <FeatureExtractorType.UNDEFINED: -1>)

    property data[#](#pycolmap.FeatureDescriptorsFloat.data "Link to this definition")
    :   (ndarray, default: array([], shape=(0, 0), dtype=float32))

    static from\_bytes(*byte\_desc: [pycolmap.FeatureDescriptors](#pycolmap.FeatureDescriptors "pycolmap.FeatureDescriptors")*) → [pycolmap.FeatureDescriptorsFloat](#pycolmap.FeatureDescriptorsFloat "pycolmap.FeatureDescriptorsFloat")[#](#pycolmap.FeatureDescriptorsFloat.from_bytes "Link to this definition")
    :   Create from byte descriptors by reinterpreting uint8 data as float32.

    to\_bytes(*self: [pycolmap.FeatureDescriptorsFloat](#pycolmap.FeatureDescriptorsFloat "pycolmap.FeatureDescriptorsFloat")*) → [pycolmap.FeatureDescriptors](#pycolmap.FeatureDescriptors "pycolmap.FeatureDescriptors")[#](#pycolmap.FeatureDescriptorsFloat.to_bytes "Link to this definition")
    :   Convert to byte descriptors by reinterpreting float32 data as uint8.

    summary(*self: [pycolmap.FeatureDescriptorsFloat](#pycolmap.FeatureDescriptorsFloat "pycolmap.FeatureDescriptorsFloat")*, *write\_type: bool = False*) → str[#](#pycolmap.FeatureDescriptorsFloat.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.FeatureDescriptorsFloat.mergedict "Link to this definition")

    todict(*self: [pycolmap.FeatureDescriptorsFloat](#pycolmap.FeatureDescriptorsFloat "pycolmap.FeatureDescriptorsFloat")*, *recursive: bool = True*) → dict[#](#pycolmap.FeatureDescriptorsFloat.todict "Link to this definition")

class pycolmap.FeatureKeypoint(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureKeypoint "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.FeatureKeypoint) → None`
    2. `__init__(self: pycolmap.FeatureKeypoint, arg0: dict) → None`
    3. `__init__(self: pycolmap.FeatureKeypoint, **kwargs) → None`

    property x[#](#pycolmap.FeatureKeypoint.x "Link to this definition")
    :   (float, default: 0.0)

    property y[#](#pycolmap.FeatureKeypoint.y "Link to this definition")
    :   (float, default: 0.0)

    property a11[#](#pycolmap.FeatureKeypoint.a11 "Link to this definition")
    :   (float, default: 1.0)

    property a12[#](#pycolmap.FeatureKeypoint.a12 "Link to this definition")
    :   (float, default: 0.0)

    property a21[#](#pycolmap.FeatureKeypoint.a21 "Link to this definition")
    :   (float, default: 0.0)

    property a22[#](#pycolmap.FeatureKeypoint.a22 "Link to this definition")
    :   (float, default: 1.0)

    static from\_shape\_parameters( : *arg0: SupportsFloat | SupportsIndex*, : *arg1: SupportsFloat | SupportsIndex*, : *arg2: SupportsFloat | SupportsIndex*, : *arg3: SupportsFloat | SupportsIndex*, : *arg4: SupportsFloat | SupportsIndex*, : *arg5: SupportsFloat | SupportsIndex*, ) → [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")[#](#pycolmap.FeatureKeypoint.from_shape_parameters "Link to this definition")

    rescale(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureKeypoint.rescale "Link to this definition")
    :   Overloaded function.

        1. `rescale(self: pycolmap.FeatureKeypoint, arg0: typing.SupportsFloat | typing.SupportsIndex) → None`
        2. `rescale(self: pycolmap.FeatureKeypoint, arg0: typing.SupportsFloat | typing.SupportsIndex, arg1: typing.SupportsFloat | typing.SupportsIndex) → None`

    compute\_scale(*self: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*) → float[#](#pycolmap.FeatureKeypoint.compute_scale "Link to this definition")

    compute\_scale\_x(*self: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*) → float[#](#pycolmap.FeatureKeypoint.compute_scale_x "Link to this definition")

    compute\_scale\_y(*self: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*) → float[#](#pycolmap.FeatureKeypoint.compute_scale_y "Link to this definition")

    compute\_orientation(*self: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*) → float[#](#pycolmap.FeatureKeypoint.compute_orientation "Link to this definition")

    compute\_shear(*self: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*) → float[#](#pycolmap.FeatureKeypoint.compute_shear "Link to this definition")

    summary(*self: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*, *write\_type: bool = False*) → str[#](#pycolmap.FeatureKeypoint.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.FeatureKeypoint.mergedict "Link to this definition")

    todict(*self: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*, *recursive: bool = True*) → dict[#](#pycolmap.FeatureKeypoint.todict "Link to this definition")

class pycolmap.FeatureKeypoints(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureKeypoints "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.FeatureKeypoints) → None`
    2. `__init__(self: pycolmap.FeatureKeypoints, arg0: pycolmap.FeatureKeypoints) → None`

    Copy constructor

    3. `__init__(self: pycolmap.FeatureKeypoints, arg0: collections.abc.Iterable) → None`

    count(*self: [pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints")*, *x: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*) → int[#](#pycolmap.FeatureKeypoints.count "Link to this definition")
    :   Return the number of times `x` appears in the list

    remove(*self: [pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints")*, *x: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*) → None[#](#pycolmap.FeatureKeypoints.remove "Link to this definition")
    :   Remove the first item from the list whose value is x. It is an error if there is no such item.

    append(*self: [pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints")*, *x: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*) → None[#](#pycolmap.FeatureKeypoints.append "Link to this definition")
    :   Add an item to the end of the list

    clear(*self: [pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints")*) → None[#](#pycolmap.FeatureKeypoints.clear "Link to this definition")
    :   Clear the contents

    extend(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureKeypoints.extend "Link to this definition")
    :   Overloaded function.

        1. `extend(self: pycolmap.FeatureKeypoints, L: pycolmap.FeatureKeypoints) → None`

        Extend the list by appending all the items in the given list

        2. `extend(self: pycolmap.FeatureKeypoints, L: collections.abc.Iterable) → None`

        Extend the list by appending all the items in the given list

    insert( : *self: [pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints")*, : *i: SupportsInt | SupportsIndex*, : *x: [pycolmap.FeatureKeypoint](#pycolmap.FeatureKeypoint "pycolmap.FeatureKeypoint")*, ) → None[#](#pycolmap.FeatureKeypoints.insert "Link to this definition")
    :   Insert an item at a given position.

    pop(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureKeypoints.pop "Link to this definition")
    :   Overloaded function.

        1. `pop(self: pycolmap.FeatureKeypoints) → pycolmap.FeatureKeypoint`

        Remove and return the last item

        2. `pop(self: pycolmap.FeatureKeypoints, i: typing.SupportsInt | typing.SupportsIndex) → pycolmap.FeatureKeypoint`

        Remove and return the item at index `i`

class pycolmap.FeatureMatch(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureMatch "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.FeatureMatch) → None`
    2. `__init__(self: pycolmap.FeatureMatch, arg0: typing.SupportsInt | typing.SupportsIndex, arg1: typing.SupportsInt | typing.SupportsIndex) → None`
    3. `__init__(self: pycolmap.FeatureMatch, arg0: dict) → None`
    4. `__init__(self: pycolmap.FeatureMatch, **kwargs) → None`

    property point2D\_idx1[#](#pycolmap.FeatureMatch.point2D_idx1 "Link to this definition")
    :   (int, default: 4294967295)

    property point2D\_idx2[#](#pycolmap.FeatureMatch.point2D_idx2 "Link to this definition")
    :   (int, default: 4294967295)

    summary(*self: [pycolmap.FeatureMatch](#pycolmap.FeatureMatch "pycolmap.FeatureMatch")*, *write\_type: bool = False*) → str[#](#pycolmap.FeatureMatch.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.FeatureMatch.mergedict "Link to this definition")

    todict(*self: [pycolmap.FeatureMatch](#pycolmap.FeatureMatch "pycolmap.FeatureMatch")*, *recursive: bool = True*) → dict[#](#pycolmap.FeatureMatch.todict "Link to this definition")

class pycolmap.FeatureMatches(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureMatches "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.FeatureMatches) → None`
    2. `__init__(self: pycolmap.FeatureMatches, arg0: pycolmap.FeatureMatches) → None`

    Copy constructor

    3. `__init__(self: pycolmap.FeatureMatches, arg0: collections.abc.Iterable) → None`

    count(*self: [pycolmap.FeatureMatches](#pycolmap.FeatureMatches "pycolmap.FeatureMatches")*, *x: [pycolmap.FeatureMatch](#pycolmap.FeatureMatch "pycolmap.FeatureMatch")*) → int[#](#pycolmap.FeatureMatches.count "Link to this definition")
    :   Return the number of times `x` appears in the list

    remove(*self: [pycolmap.FeatureMatches](#pycolmap.FeatureMatches "pycolmap.FeatureMatches")*, *x: [pycolmap.FeatureMatch](#pycolmap.FeatureMatch "pycolmap.FeatureMatch")*) → None[#](#pycolmap.FeatureMatches.remove "Link to this definition")
    :   Remove the first item from the list whose value is x. It is an error if there is no such item.

    append(*self: [pycolmap.FeatureMatches](#pycolmap.FeatureMatches "pycolmap.FeatureMatches")*, *x: [pycolmap.FeatureMatch](#pycolmap.FeatureMatch "pycolmap.FeatureMatch")*) → None[#](#pycolmap.FeatureMatches.append "Link to this definition")
    :   Add an item to the end of the list

    clear(*self: [pycolmap.FeatureMatches](#pycolmap.FeatureMatches "pycolmap.FeatureMatches")*) → None[#](#pycolmap.FeatureMatches.clear "Link to this definition")
    :   Clear the contents

    extend(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureMatches.extend "Link to this definition")
    :   Overloaded function.

        1. `extend(self: pycolmap.FeatureMatches, L: pycolmap.FeatureMatches) → None`

        Extend the list by appending all the items in the given list

        2. `extend(self: pycolmap.FeatureMatches, L: collections.abc.Iterable) → None`

        Extend the list by appending all the items in the given list

    insert( : *self: [pycolmap.FeatureMatches](#pycolmap.FeatureMatches "pycolmap.FeatureMatches")*, : *i: SupportsInt | SupportsIndex*, : *x: [pycolmap.FeatureMatch](#pycolmap.FeatureMatch "pycolmap.FeatureMatch")*, ) → None[#](#pycolmap.FeatureMatches.insert "Link to this definition")
    :   Insert an item at a given position.

    pop(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureMatches.pop "Link to this definition")
    :   Overloaded function.

        1. `pop(self: pycolmap.FeatureMatches) → pycolmap.FeatureMatch`

        Remove and return the last item

        2. `pop(self: pycolmap.FeatureMatches, i: typing.SupportsInt | typing.SupportsIndex) → pycolmap.FeatureMatch`

        Remove and return the item at index `i`

pycolmap.keypoints\_to\_matrix( : *keypoints: [pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints")*, ) → Annotated[numpy.typing.NDArray[numpy.float32], '[m, 4]'][#](#pycolmap.keypoints_to_matrix "Link to this definition")
:   Convert FeatureKeypoints to an Nx4 matrix [x, y, scale, orientation].

pycolmap.keypoints\_from\_matrix( : *keypoints: Annotated[numpy.typing.NDArray[numpy.float32], '[m, 4]', 'flags.c\_contiguous']*, ) → [pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints")[#](#pycolmap.keypoints_from_matrix "Link to this definition")
:   Convert an Nx4 matrix [x, y, scale, orientation] to FeatureKeypoints.

pycolmap.matches\_to\_matrix(*matches: [pycolmap.FeatureMatches](#pycolmap.FeatureMatches "pycolmap.FeatureMatches")*) → Annotated[numpy.typing.NDArray[numpy.uint32], '[m, 2]'][#](#pycolmap.matches_to_matrix "Link to this definition")
:   Convert FeatureMatches to an Nx2 matrix of point2D indices.

pycolmap.matches\_from\_matrix( : *matches: Annotated[numpy.typing.NDArray[numpy.uint32], '[m, 2]', 'flags.c\_contiguous']*, ) → [pycolmap.FeatureMatches](#pycolmap.FeatureMatches "pycolmap.FeatureMatches")[#](#pycolmap.matches_from_matrix "Link to this definition")
:   Convert an Nx2 matrix of point2D indices to FeatureMatches.

class pycolmap.Point2D(*\*args*, *\*\*kwargs*)[#](#pycolmap.Point2D "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Point2D) → None`
    2. `__init__(self: pycolmap.Point2D, xy: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[2, 1]"], point3D_id: typing.SupportsInt | typing.SupportsIndex = pycolmap.INVALID_POINT3D_ID) → None`
    3. `__init__(self: pycolmap.Point2D, arg0: dict) → None`
    4. `__init__(self: pycolmap.Point2D, **kwargs) → None`

    property xy[#](#pycolmap.Point2D.xy "Link to this definition")
    :   (ndarray, default: array([0., 0.]))

    x(*self: [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")*) → float[#](#pycolmap.Point2D.x "Link to this definition")

    y(*self: [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")*) → float[#](#pycolmap.Point2D.y "Link to this definition")

    property point3D\_id[#](#pycolmap.Point2D.point3D_id "Link to this definition")
    :   (int, default: 18446744073709551615)

    has\_point3D(*self: [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")*) → bool[#](#pycolmap.Point2D.has_point3D "Link to this definition")

    summary(*self: [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")*, *write\_type: bool = False*) → str[#](#pycolmap.Point2D.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.Point2D.mergedict "Link to this definition")

    todict(*self: [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")*, *recursive: bool = True*) → dict[#](#pycolmap.Point2D.todict "Link to this definition")

class pycolmap.Point2DList(*\*args*, *\*\*kwargs*)[#](#pycolmap.Point2DList "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Point2DList) → None`
    2. `__init__(self: pycolmap.Point2DList, arg0: pycolmap.Point2DList) → None`

    Copy constructor

    3. `__init__(self: pycolmap.Point2DList, arg0: collections.abc.Iterable) → None`

    count(*self: [pycolmap.Point2DList](#pycolmap.Point2DList "pycolmap.Point2DList")*, *x: [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")*) → int[#](#pycolmap.Point2DList.count "Link to this definition")
    :   Return the number of times `x` appears in the list

    remove(*self: [pycolmap.Point2DList](#pycolmap.Point2DList "pycolmap.Point2DList")*, *x: [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")*) → None[#](#pycolmap.Point2DList.remove "Link to this definition")
    :   Remove the first item from the list whose value is x. It is an error if there is no such item.

    append(*self: [pycolmap.Point2DList](#pycolmap.Point2DList "pycolmap.Point2DList")*, *x: [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")*) → None[#](#pycolmap.Point2DList.append "Link to this definition")
    :   Add an item to the end of the list

    clear(*self: [pycolmap.Point2DList](#pycolmap.Point2DList "pycolmap.Point2DList")*) → None[#](#pycolmap.Point2DList.clear "Link to this definition")
    :   Clear the contents

    extend(*\*args*, *\*\*kwargs*)[#](#pycolmap.Point2DList.extend "Link to this definition")
    :   Overloaded function.

        1. `extend(self: pycolmap.Point2DList, L: pycolmap.Point2DList) → None`

        Extend the list by appending all the items in the given list

        2. `extend(self: pycolmap.Point2DList, L: collections.abc.Iterable) → None`

        Extend the list by appending all the items in the given list

    insert( : *self: [pycolmap.Point2DList](#pycolmap.Point2DList "pycolmap.Point2DList")*, : *i: SupportsInt | SupportsIndex*, : *x: [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")*, ) → None[#](#pycolmap.Point2DList.insert "Link to this definition")
    :   Insert an item at a given position.

    pop(*\*args*, *\*\*kwargs*)[#](#pycolmap.Point2DList.pop "Link to this definition")
    :   Overloaded function.

        1. `pop(self: pycolmap.Point2DList) → pycolmap.Point2D`

        Remove and return the last item

        2. `pop(self: pycolmap.Point2DList, i: typing.SupportsInt | typing.SupportsIndex) → pycolmap.Point2D`

        Remove and return the item at index `i`

class pycolmap.CameraModelId(*\*args*, *\*\*kwargs*)[#](#pycolmap.CameraModelId "Link to this definition")
:   Members:

    INVALID

    SIMPLE\_PINHOLE

    PINHOLE

    SIMPLE\_RADIAL

    SIMPLE\_RADIAL\_FISHEYE

    RADIAL

    RADIAL\_FISHEYE

    OPENCV

    OPENCV\_FISHEYE

    FULL\_OPENCV

    FOV

    THIN\_PRISM\_FISHEYE

    RAD\_TAN\_THIN\_PRISM\_FISHEYE

    SIMPLE\_DIVISION

    DIVISION

    SIMPLE\_FISHEYE

    FISHEYE

    EUCM

    SKEWED\_PINHOLE

    EQUIRECTANGULAR

    Overloaded function.

    1. `__init__(self: pycolmap.CameraModelId, value: typing.SupportsInt | typing.SupportsIndex) → None`
    2. `__init__(self: pycolmap.CameraModelId, name: str) → None`

    property name[#](#pycolmap.CameraModelId.name "Link to this definition")

    property value[#](#pycolmap.CameraModelId.value "Link to this definition")

    INVALID = CameraModelId.INVALID[#](#pycolmap.CameraModelId.INVALID "Link to this definition")

    SIMPLE\_PINHOLE = CameraModelId.SIMPLE\_PINHOLE[#](#pycolmap.CameraModelId.SIMPLE_PINHOLE "Link to this definition")

    PINHOLE = CameraModelId.PINHOLE[#](#pycolmap.CameraModelId.PINHOLE "Link to this definition")

    SIMPLE\_RADIAL = CameraModelId.SIMPLE\_RADIAL[#](#pycolmap.CameraModelId.SIMPLE_RADIAL "Link to this definition")

    SIMPLE\_RADIAL\_FISHEYE = CameraModelId.SIMPLE\_RADIAL\_FISHEYE[#](#pycolmap.CameraModelId.SIMPLE_RADIAL_FISHEYE "Link to this definition")

    RADIAL = CameraModelId.RADIAL[#](#pycolmap.CameraModelId.RADIAL "Link to this definition")

    RADIAL\_FISHEYE = CameraModelId.RADIAL\_FISHEYE[#](#pycolmap.CameraModelId.RADIAL_FISHEYE "Link to this definition")

    OPENCV = CameraModelId.OPENCV[#](#pycolmap.CameraModelId.OPENCV "Link to this definition")

    OPENCV\_FISHEYE = CameraModelId.OPENCV\_FISHEYE[#](#pycolmap.CameraModelId.OPENCV_FISHEYE "Link to this definition")

    FULL\_OPENCV = CameraModelId.FULL\_OPENCV[#](#pycolmap.CameraModelId.FULL_OPENCV "Link to this definition")

    FOV = CameraModelId.FOV[#](#pycolmap.CameraModelId.FOV "Link to this definition")

    THIN\_PRISM\_FISHEYE = CameraModelId.THIN\_PRISM\_FISHEYE[#](#pycolmap.CameraModelId.THIN_PRISM_FISHEYE "Link to this definition")

    RAD\_TAN\_THIN\_PRISM\_FISHEYE = CameraModelId.RAD\_TAN\_THIN\_PRISM\_FISHEYE[#](#pycolmap.CameraModelId.RAD_TAN_THIN_PRISM_FISHEYE "Link to this definition")

    SIMPLE\_DIVISION = CameraModelId.SIMPLE\_DIVISION[#](#pycolmap.CameraModelId.SIMPLE_DIVISION "Link to this definition")

    DIVISION = CameraModelId.DIVISION[#](#pycolmap.CameraModelId.DIVISION "Link to this definition")

    SIMPLE\_FISHEYE = CameraModelId.SIMPLE\_FISHEYE[#](#pycolmap.CameraModelId.SIMPLE_FISHEYE "Link to this definition")

    FISHEYE = CameraModelId.FISHEYE[#](#pycolmap.CameraModelId.FISHEYE "Link to this definition")

    EUCM = CameraModelId.EUCM[#](#pycolmap.CameraModelId.EUCM "Link to this definition")

    SKEWED\_PINHOLE = CameraModelId.SKEWED\_PINHOLE[#](#pycolmap.CameraModelId.SKEWED_PINHOLE "Link to this definition")

    EQUIRECTANGULAR = CameraModelId.EQUIRECTANGULAR[#](#pycolmap.CameraModelId.EQUIRECTANGULAR "Link to this definition")

class pycolmap.CameraSource(*\*args*, *\*\*kwargs*)[#](#pycolmap.CameraSource "Link to this definition")
:   Members:

    BEST

    UNKNOWN

    USER

    GUESS

    EXIF

    SINGLE\_VIEW

    VIEW\_GRAPH

    Overloaded function.

    1. `__init__(self: pycolmap.CameraSource, value: typing.SupportsInt | typing.SupportsIndex) → None`
    2. `__init__(self: pycolmap.CameraSource, name: str) → None`

    property name[#](#pycolmap.CameraSource.name "Link to this definition")

    property value[#](#pycolmap.CameraSource.value "Link to this definition")

    BEST = CameraSource.BEST[#](#pycolmap.CameraSource.BEST "Link to this definition")

    UNKNOWN = CameraSource.UNKNOWN[#](#pycolmap.CameraSource.UNKNOWN "Link to this definition")

    USER = CameraSource.USER[#](#pycolmap.CameraSource.USER "Link to this definition")

    GUESS = CameraSource.GUESS[#](#pycolmap.CameraSource.GUESS "Link to this definition")

    EXIF = CameraSource.EXIF[#](#pycolmap.CameraSource.EXIF "Link to this definition")

    SINGLE\_VIEW = CameraSource.SINGLE\_VIEW[#](#pycolmap.CameraSource.SINGLE_VIEW "Link to this definition")

    VIEW\_GRAPH = CameraSource.VIEW\_GRAPH[#](#pycolmap.CameraSource.VIEW_GRAPH "Link to this definition")

class pycolmap.Camera(*\*args*, *\*\*kwargs*)[#](#pycolmap.Camera "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Camera) → None`
    2. `__init__(self: pycolmap.Camera, arg0: dict) → None`
    3. `__init__(self: pycolmap.Camera, **kwargs) → None`

    static create\_from\_model\_id( : *camera\_id: SupportsInt | SupportsIndex*, : *model: [pycolmap.CameraModelId](#pycolmap.CameraModelId "pycolmap.CameraModelId")*, : *focal\_length: SupportsFloat | SupportsIndex*, : *width: SupportsInt | SupportsIndex*, : *height: SupportsInt | SupportsIndex*, : *source: [pycolmap.CameraSource](#pycolmap.CameraSource "pycolmap.CameraSource") = CameraSource.UNKNOWN*, ) → [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")[#](#pycolmap.Camera.create_from_model_id "Link to this definition")

    static create\_from\_model\_name( : *camera\_id: SupportsInt | SupportsIndex*, : *model\_name: str*, : *focal\_length: SupportsFloat | SupportsIndex*, : *width: SupportsInt | SupportsIndex*, : *height: SupportsInt | SupportsIndex*, : *source: [pycolmap.CameraSource](#pycolmap.CameraSource "pycolmap.CameraSource") = CameraSource.UNKNOWN*, ) → [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")[#](#pycolmap.Camera.create_from_model_name "Link to this definition")
    :   Create camera from model name string.

    property camera\_id[#](#pycolmap.Camera.camera_id "Link to this definition")
    :   Unique identifier of the camera. (int, default: 4294967295)

    property sensor\_id[#](#pycolmap.Camera.sensor_id "Link to this definition")
    :   Unique identifier of the sensor. (sensor\_t, default: sensor\_t(type=SensorType.CAMERA, id=4294967295))

    property model[#](#pycolmap.Camera.model "Link to this definition")
    :   Camera model. (CameraModelId, default: CameraModelId.INVALID)

    property model\_name[#](#pycolmap.Camera.model_name "Link to this definition")
    :   Camera model name as string. (str, default: ‘’)

    property width[#](#pycolmap.Camera.width "Link to this definition")
    :   Width of camera sensor. (int, default: 0)

    property height[#](#pycolmap.Camera.height "Link to this definition")
    :   Height of camera sensor. (int, default: 0)

    mean\_focal\_length(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → float[#](#pycolmap.Camera.mean_focal_length "Link to this definition")

    property focal\_length[#](#pycolmap.Camera.focal_length "Link to this definition")

    property focal\_length\_x[#](#pycolmap.Camera.focal_length_x "Link to this definition")

    property focal\_length\_y[#](#pycolmap.Camera.focal_length_y "Link to this definition")

    property has\_prior\_focal\_length[#](#pycolmap.Camera.has_prior_focal_length "Link to this definition")
    :   (bool, default: False)

    property source[#](#pycolmap.Camera.source "Link to this definition")
    :   Origin/source of the camera calibration. (CameraSource, default: CameraSource.UNKNOWN)

    property principal\_point\_x[#](#pycolmap.Camera.principal_point_x "Link to this definition")

    property principal\_point\_y[#](#pycolmap.Camera.principal_point_y "Link to this definition")

    focal\_length\_idxs(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → list[int][#](#pycolmap.Camera.focal_length_idxs "Link to this definition")
    :   Indices of focal length parameters in params property.

    principal\_point\_idxs(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → list[int][#](#pycolmap.Camera.principal_point_idxs "Link to this definition")
    :   Indices of principal point parameters in params property.

    extra\_params\_idxs(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → list[int][#](#pycolmap.Camera.extra_params_idxs "Link to this definition")
    :   Indices of extra parameters in params property.

    metadata\_params\_idxs(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → list[int][#](#pycolmap.Camera.metadata_params_idxs "Link to this definition")
    :   Indices of metadata parameters in params property (only spherical models have these; empty for perspective models).

    calibration\_matrix(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 3]'][#](#pycolmap.Camera.calibration_matrix "Link to this definition")
    :   Compute calibration matrix from params.

    property params\_info[#](#pycolmap.Camera.params_info "Link to this definition")
    :   Get human-readable information about the parameter vector ordering.

    property params[#](#pycolmap.Camera.params "Link to this definition")
    :   Camera parameters. (ndarray, default: array([], dtype=float64))

    params\_to\_string(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → str[#](#pycolmap.Camera.params_to_string "Link to this definition")
    :   Concatenate parameters as comma-separated list.

    set\_params\_from\_string(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*, *params: str*) → bool[#](#pycolmap.Camera.set_params_from_string "Link to this definition")
    :   Set camera parameters from comma-separated list.

    verify\_params(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → bool[#](#pycolmap.Camera.verify_params "Link to this definition")
    :   Check whether parameters are valid, i.e. the parameter vector has the correct dimensions that match the specified camera model and contains only finite values.

    has\_bogus\_params( : *self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*, : *min\_focal\_length\_ratio: SupportsFloat | SupportsIndex*, : *max\_focal\_length\_ratio: SupportsFloat | SupportsIndex*, : *max\_extra\_param: SupportsFloat | SupportsIndex*, ) → bool[#](#pycolmap.Camera.has_bogus_params "Link to this definition")
    :   Check whether camera has bogus parameters.

    is\_undistorted(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → bool[#](#pycolmap.Camera.is_undistorted "Link to this definition")
    :   Check whether camera is already undistorted.

    is\_perspective(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → bool[#](#pycolmap.Camera.is_perspective "Link to this definition")
    :   Whether the camera model is perspective, i.e. has a focal length and a finite pinhole image plane (so positive-depth cheirality applies). Omnidirectional models such as EQUIRECTANGULAR are not perspective.

    is\_spherical(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → bool[#](#pycolmap.Camera.is_spherical "Link to this definition")
    :   Whether the camera model is spherical (equirectangular omnidirectional panorama).

    is\_perspective\_fisheye(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → bool[#](#pycolmap.Camera.is_perspective_fisheye "Link to this definition")
    :   Whether the camera model is perspective and fisheye.

    is\_perspective\_pinhole(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*) → bool[#](#pycolmap.Camera.is_perspective_pinhole "Link to this definition")
    :   Whether the camera model is perspective and not fisheye.

    cam\_from\_img(*\*args*, *\*\*kwargs*)[#](#pycolmap.Camera.cam_from_img "Link to this definition")
    :   Overloaded function.

        1. `cam_from_img(self: pycolmap.Camera, image_point: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[2, 1]"]) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[2, 1]"] | None`

        Unproject point in image plane to camera frame.

        2. `cam_from_img(self: pycolmap.Camera, image_points: typing.Annotated[numpy.typing.NDArray[numpy.float64], "[m, 2]"]) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[m, 2]"]`

        Unproject list of points in image plane to camera frame.

        3. `cam_from_img(self: pycolmap.Camera, image_points: pycolmap.Point2DList) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[m, 2]"]`

        Unproject list of points in image plane to camera frame.

    cam\_ray\_from\_img(*\*args*, *\*\*kwargs*)[#](#pycolmap.Camera.cam_ray_from_img "Link to this definition")
    :   Overloaded function.

        1. `cam_ray_from_img(self: pycolmap.Camera, image_point: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[2, 1]"]) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[3, 1]"] | None`

        Unproject point in image plane to a unit bearing vector in the camera frame. Unlike cam\_from\_img, this supports back-facing rays of omnidirectional cameras.

        2. `cam_ray_from_img(self: pycolmap.Camera, image_points: typing.Annotated[numpy.typing.NDArray[numpy.float64], "[m, 2]"]) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[m, 3]"]`

        Unproject list of points in image plane to unit bearing vectors in the camera frame.

        3. `cam_ray_from_img(self: pycolmap.Camera, image_points: pycolmap.Point2DList) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[m, 3]"]`

        Unproject list of points in image plane to unit bearing vectors in the camera frame.

    cam\_from\_img\_threshold(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*, *threshold: SupportsFloat | SupportsIndex*) → float[#](#pycolmap.Camera.cam_from_img_threshold "Link to this definition")
    :   Convert pixel threshold in image plane to world space.

    img\_from\_cam(*\*args*, *\*\*kwargs*)[#](#pycolmap.Camera.img_from_cam "Link to this definition")
    :   Overloaded function.

        1. `img_from_cam(self: pycolmap.Camera, cam_point: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[3, 1]"], check_cheirality: bool = True) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[2, 1]"] | None`

        Project point from camera frame to image plane. Without cheirality check, points behind the camera are projected as well.

        2. `img_from_cam(self: pycolmap.Camera, cam_points: typing.Annotated[numpy.typing.NDArray[numpy.float64], "[m, 3]"], check_cheirality: bool = True) → typing.Annotated[numpy.typing.NDArray[numpy.float64], "[m, 2]"]`

        Project list of points from camera frame to image plane. Without cheirality check, points behind the camera are projected as well.

    rescale(*\*args*, *\*\*kwargs*)[#](#pycolmap.Camera.rescale "Link to this definition")
    :   Overloaded function.

        1. `rescale(self: pycolmap.Camera, new_width: typing.SupportsInt | typing.SupportsIndex, new_height: typing.SupportsInt | typing.SupportsIndex) → None`

        Rescale the camera dimensions and accordingly the focal length and the principal point.

        2. `rescale(self: pycolmap.Camera, scale: typing.SupportsFloat | typing.SupportsIndex) → None`

        Rescale the camera dimensions and accordingly the focal length and the principal point.

    summary(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*, *write\_type: bool = False*) → str[#](#pycolmap.Camera.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.Camera.mergedict "Link to this definition")

    todict(*self: [pycolmap.Camera](#pycolmap.Camera "pycolmap.Camera")*, *recursive: bool = True*) → dict[#](#pycolmap.Camera.todict "Link to this definition")

class pycolmap.CameraMap(*self: [pycolmap.CameraMap](#pycolmap.CameraMap "pycolmap.CameraMap")*)[#](#pycolmap.CameraMap "Link to this definition")
:   keys(*self: [pycolmap.CameraMap](#pycolmap.CameraMap "pycolmap.CameraMap")*) → [pycolmap.KeysView](#pycolmap.KeysView "pycolmap.KeysView")[#](#pycolmap.CameraMap.keys "Link to this definition")

    values(*self: [pycolmap.CameraMap](#pycolmap.CameraMap "pycolmap.CameraMap")*) → [pycolmap.ValuesView](#pycolmap.ValuesView "pycolmap.ValuesView")[#](#pycolmap.CameraMap.values "Link to this definition")

    items(*self: [pycolmap.CameraMap](#pycolmap.CameraMap "pycolmap.CameraMap")*) → [pycolmap.ItemsView](#pycolmap.ItemsView "pycolmap.ItemsView")[#](#pycolmap.CameraMap.items "Link to this definition")

class pycolmap.Frame(*\*args*, *\*\*kwargs*)[#](#pycolmap.Frame "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Frame) → None`
    2. `__init__(self: pycolmap.Frame, arg0: dict) → None`
    3. `__init__(self: pycolmap.Frame, **kwargs) → None`

    property frame\_id[#](#pycolmap.Frame.frame_id "Link to this definition")
    :   Unique identifier of the frame. (int, default: 4294967295)

    property rig\_id[#](#pycolmap.Frame.rig_id "Link to this definition")
    :   Unique identifier of the rig. (int, default: 4294967295)

    has\_rig\_id(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*) → bool[#](#pycolmap.Frame.has_rig_id "Link to this definition")
    :   Check whether the rig\_id is set.

    add\_data\_id(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*, *arg0: [pycolmap.data\_t](#pycolmap.data_t "pycolmap.data_t")*) → None[#](#pycolmap.Frame.add_data_id "Link to this definition")
    :   Associate data with frame.

    num\_data\_ids(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*) → int[#](#pycolmap.Frame.num_data_ids "Link to this definition")
    :   Number of associated data items in frame.

    has\_data(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*, *arg0: [pycolmap.data\_t](#pycolmap.data_t "pycolmap.data_t")*) → bool[#](#pycolmap.Frame.has_data "Link to this definition")
    :   Check whether frame has associated data.

    clear\_data\_ids(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*) → None[#](#pycolmap.Frame.clear_data_ids "Link to this definition")
    :   Clear all the associated data.

    finalize\_data\_ids(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*) → None[#](#pycolmap.Frame.finalize_data_ids "Link to this definition")
    :   Finalize data ids, preventing further modifications.

    has\_final\_data\_ids(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*) → bool[#](#pycolmap.Frame.has_final_data_ids "Link to this definition")
    :   Check whether data ids have been finalized.

    property data\_ids[#](#pycolmap.Frame.data_ids "Link to this definition")
    :   The associated data. (set, default: set())

    data\_ids\_by\_sensor(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*, *type: [pycolmap.SensorType](#pycolmap.SensorType "pycolmap.SensorType")*) → list[[pycolmap.data\_t](#pycolmap.data_t "pycolmap.data_t")][#](#pycolmap.Frame.data_ids_by_sensor "Link to this definition")
    :   The associated data for a given sensor type.

    property image\_ids[#](#pycolmap.Frame.image_ids "Link to this definition")
    :   The associated image data. (list, default: [])

    property rig[#](#pycolmap.Frame.rig "Link to this definition")
    :   The associated rig object. (NoneType, default: None)

    reset\_rig\_ptr(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*) → None[#](#pycolmap.Frame.reset_rig_ptr "Link to this definition")
    :   Make the rig pointer a nullptr.

    property rig\_from\_world[#](#pycolmap.Frame.rig_from_world "Link to this definition")
    :   The pose of the frame, defined as the transformation from world to rig space. (NoneType, default: None)

    has\_pose(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*) → bool[#](#pycolmap.Frame.has_pose "Link to this definition")
    :   Whether the frame has a valid pose.

    reset\_pose(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*) → None[#](#pycolmap.Frame.reset_pose "Link to this definition")
    :   Invalidate the pose of the frame.

    sensor\_from\_world(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*, *sensor\_id: [pycolmap.sensor\_t](#pycolmap.sensor_t "pycolmap.sensor_t")*) → [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")[#](#pycolmap.Frame.sensor_from_world "Link to this definition")
    :   The transformation from the world to a specific sensor.

    set\_cam\_from\_world( : *self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*, : *camera\_id: SupportsInt | SupportsIndex*, : *cam\_from\_world: [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")*, ) → None[#](#pycolmap.Frame.set_cam_from_world "Link to this definition")
    :   Set the world to frame from the given camera from world transformation.

    summary(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*, *write\_type: bool = False*) → str[#](#pycolmap.Frame.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.Frame.mergedict "Link to this definition")

    todict(*self: [pycolmap.Frame](#pycolmap.Frame "pycolmap.Frame")*, *recursive: bool = True*) → dict[#](#pycolmap.Frame.todict "Link to this definition")

class pycolmap.FrameMap(*self: [pycolmap.FrameMap](#pycolmap.FrameMap "pycolmap.FrameMap")*)[#](#pycolmap.FrameMap "Link to this definition")
:   keys(*self: [pycolmap.FrameMap](#pycolmap.FrameMap "pycolmap.FrameMap")*) → [pycolmap.KeysView](#pycolmap.KeysView "pycolmap.KeysView")[#](#pycolmap.FrameMap.keys "Link to this definition")

    values(*self: [pycolmap.FrameMap](#pycolmap.FrameMap "pycolmap.FrameMap")*) → [pycolmap.ValuesView](#pycolmap.ValuesView "pycolmap.ValuesView")[#](#pycolmap.FrameMap.values "Link to this definition")

    items(*self: [pycolmap.FrameMap](#pycolmap.FrameMap "pycolmap.FrameMap")*) → [pycolmap.ItemsView](#pycolmap.ItemsView "pycolmap.ItemsView")[#](#pycolmap.FrameMap.items "Link to this definition")

class pycolmap.Image(*\*args*, *\*\*kwargs*)[#](#pycolmap.Image "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.Image) → None`
    2. `__init__(self: pycolmap.Image, name: str = '', points2D: pycolmap.Point2DList = Point2DList(), camera_id: typing.SupportsInt | typing.SupportsIndex = pycolmap.INVALID_CAMERA_ID, image_id: typing.SupportsInt | typing.SupportsIndex = pycolmap.INVALID_IMAGE_ID) → None`
    3. `__init__(self: pycolmap.Image, name: str = '', keypoints: typing.Annotated[numpy.typing.ArrayLike, numpy.float64, "[m, 2]"] = array([], shape=(0, 2), dtype=float64), camera_id: typing.SupportsInt | typing.SupportsIndex = pycolmap.INVALID_CAMERA_ID, image_id: typing.SupportsInt | typing.SupportsIndex = pycolmap.INVALID_IMAGE_ID) → None`
    4. `__init__(self: pycolmap.Image, arg0: dict) → None`
    5. `__init__(self: pycolmap.Image, **kwargs) → None`

    property image\_id[#](#pycolmap.Image.image_id "Link to this definition")
    :   Unique identifier of the image. (int, default: 4294967295)

    property camera\_id[#](#pycolmap.Image.camera_id "Link to this definition")
    :   Unique identifier of the camera. (int, default: 4294967295)

    property frame\_id[#](#pycolmap.Image.frame_id "Link to this definition")
    :   Unique identifier of the frame. (int, default: 4294967295)

    property data\_id[#](#pycolmap.Image.data_id "Link to this definition")
    :   Unique identifier of the data. (data\_t, default: data\_t(sensor\_id=sensor\_t(type=SensorType.CAMERA, id=4294967295), id=4294967295))

    property camera[#](#pycolmap.Image.camera "Link to this definition")
    :   The associated camera object. (NoneType, default: None)

    property frame[#](#pycolmap.Image.frame "Link to this definition")
    :   The associated frame object. (NoneType, default: None)

    property name[#](#pycolmap.Image.name "Link to this definition")
    :   Name of the image. (str, default: ‘’)

    cam\_from\_world(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → [pycolmap.Rigid3d](#pycolmap.Rigid3d "pycolmap.Rigid3d")[#](#pycolmap.Image.cam_from_world "Link to this definition")
    :   The pose of the image, defined as the transformation from world to camera space. This method is read-only and support non-trivial frame (rig).

    property has\_pose[#](#pycolmap.Image.has_pose "Link to this definition")
    :   Whether the image has a valid pose. (bool, default: False)

    property points2D[#](#pycolmap.Image.points2D "Link to this definition")
    :   Array of Points2D (=keypoints). (Point2DList, default: Point2DList[])

    point2D(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*, *point2D\_idx: SupportsInt | SupportsIndex*) → [pycolmap.Point2D](#pycolmap.Point2D "pycolmap.Point2D")[#](#pycolmap.Image.point2D "Link to this definition")
    :   Direct accessor for a point2D.

    set\_point3D\_for\_point2D( : *self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*, : *point2D\_Idx: SupportsInt | SupportsIndex*, : *point3D\_id: SupportsInt | SupportsIndex*, ) → None[#](#pycolmap.Image.set_point3D_for_point2D "Link to this definition")
    :   Set the point as triangulated, i.e. it is part of a 3D point track.

    reset\_point3D\_for\_point2D(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*, *point2D\_idx: SupportsInt | SupportsIndex*) → None[#](#pycolmap.Image.reset_point3D_for_point2D "Link to this definition")
    :   Set the point as not triangulated, i.e. it is not part of a 3D point track

    has\_point3D(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*, *point3D\_id: SupportsInt | SupportsIndex*) → bool[#](#pycolmap.Image.has_point3D "Link to this definition")
    :   Check whether one of the image points is part of a 3D point track.

    projection\_center(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 1]'][#](#pycolmap.Image.projection_center "Link to this definition")
    :   Extract the projection center in world space.

    viewing\_direction(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → Annotated[numpy.typing.NDArray[numpy.float64], '[3, 1]'][#](#pycolmap.Image.viewing_direction "Link to this definition")
    :   Extract the viewing direction of the image.

    project\_point( : *self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*, : *point3D: Annotated[numpy.typing.ArrayLike, numpy.float64, '[3, 1]']*, ) → Annotated[numpy.typing.NDArray[numpy.float64], '[2, 1]'] | None[#](#pycolmap.Image.project_point "Link to this definition")
    :   Project 3D point onto the image

    has\_camera\_id(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → bool[#](#pycolmap.Image.has_camera_id "Link to this definition")
    :   Check whether identifier of camera has been set.

    has\_camera\_ptr(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → bool[#](#pycolmap.Image.has_camera_ptr "Link to this definition")
    :   Check whether the camera pointer has been set.

    reset\_camera\_ptr(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → None[#](#pycolmap.Image.reset_camera_ptr "Link to this definition")
    :   Make the camera pointer a nullptr.

    has\_frame\_id(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → bool[#](#pycolmap.Image.has_frame_id "Link to this definition")
    :   Check whether identifier of frame has been set.

    has\_frame\_ptr(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → bool[#](#pycolmap.Image.has_frame_ptr "Link to this definition")
    :   Check whether the frame pointer has been set.

    reset\_frame\_ptr(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → None[#](#pycolmap.Image.reset_frame_ptr "Link to this definition")
    :   Make the frame pointer a nullptr.

    is\_ref\_in\_frame(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → bool[#](#pycolmap.Image.is_ref_in_frame "Link to this definition")
    :   Check if the image was captured by the reference sensor in the rig.

    num\_points2D(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → int[#](#pycolmap.Image.num_points2D "Link to this definition")
    :   Get the number of image points (keypoints).

    property num\_points3D[#](#pycolmap.Image.num_points3D "Link to this definition")
    :   Get the number of triangulations, i.e. the number of points that
        are part of a 3D point track. (int, default: 0)

    get\_observation\_point2D\_idxs(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → list[int][#](#pycolmap.Image.get_observation_point2D_idxs "Link to this definition")
    :   Get the indices of 2D points that observe a 3D point.

    get\_observation\_points2D(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*) → [pycolmap.Point2DList](#pycolmap.Point2DList "pycolmap.Point2DList")[#](#pycolmap.Image.get_observation_points2D "Link to this definition")
    :   Get the 2D points that observe a 3D point.

    summary(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*, *write\_type: bool = False*) → str[#](#pycolmap.Image.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.Image.mergedict "Link to this definition")

    todict(*self: [pycolmap.Image](#pycolmap.Image "pycolmap.Image")*, *recursive: bool = True*) → dict[#](#pycolmap.Image.todict "Link to this definition")

class pycolmap.ImageMap(*self: [pycolmap.ImageMap](#pycolmap.ImageMap "pycolmap.ImageMap")*)[#](#pycolmap.ImageMap "Link to this definition")
:   keys(*self: [pycolmap.ImageMap](#pycolmap.ImageMap "pycolmap.ImageMap")*) → [pycolmap.KeysView](#pycolmap.KeysView "pycolmap.KeysView")[#](#pycolmap.ImageMap.keys "Link to this definition")

    values(*self: [pycolmap.ImageMap](#pycolmap.ImageMap "pycolmap.ImageMap")*) → [pycolmap.ValuesView](#pycolmap.ValuesView "pycolmap.ValuesView")[#](#pycolmap.ImageMap.values "Link to this definition")

    items(*self: [pycolmap.ImageMap](#pycolmap.ImageMap "pycolmap.ImageMap")*) → [pycolmap.ItemsView](#pycolmap.ItemsView "pycolmap.ItemsView")[#](#pycolmap.ImageMap.items "Link to this definition")

class pycolmap.TwoViewGeometryConfiguration(*\*args*, *\*\*kwargs*)[#](#pycolmap.TwoViewGeometryConfiguration "Link to this definition")
:   Members:

    UNDEFINED

    DEGENERATE

    CALIBRATED

    CALIBRATED\_RIG

    UNCALIBRATED

    PLANAR

    PANORAMIC

    PLANAR\_OR\_PANORAMIC

    WATERMARK

    MULTIPLE

    Overloaded function.

    1. `__init__(self: pycolmap.TwoViewGeometryConfiguration, value: typing.SupportsInt | typing.SupportsIndex) → None`
    2. `__init__(self: pycolmap.TwoViewGeometryConfiguration, name: str) → None`

    property name[#](#pycolmap.TwoViewGeometryConfiguration.name "Link to this definition")

    property value[#](#pycolmap.TwoViewGeometryConfiguration.value "Link to this definition")

    UNDEFINED = TwoViewGeometryConfiguration.UNDEFINED[#](#pycolmap.TwoViewGeometryConfiguration.UNDEFINED "Link to this definition")

    DEGENERATE = TwoViewGeometryConfiguration.DEGENERATE[#](#pycolmap.TwoViewGeometryConfiguration.DEGENERATE "Link to this definition")

    CALIBRATED = TwoViewGeometryConfiguration.CALIBRATED[#](#pycolmap.TwoViewGeometryConfiguration.CALIBRATED "Link to this definition")

    CALIBRATED\_RIG = TwoViewGeometryConfiguration.CALIBRATED\_RIG[#](#pycolmap.TwoViewGeometryConfiguration.CALIBRATED_RIG "Link to this definition")

    UNCALIBRATED = TwoViewGeometryConfiguration.UNCALIBRATED[#](#pycolmap.TwoViewGeometryConfiguration.UNCALIBRATED "Link to this definition")

    PLANAR = TwoViewGeometryConfiguration.PLANAR[#](#pycolmap.TwoViewGeometryConfiguration.PLANAR "Link to this definition")

    PANORAMIC = TwoViewGeometryConfiguration.PANORAMIC[#](#pycolmap.TwoViewGeometryConfiguration.PANORAMIC "Link to this definition")

    PLANAR\_OR\_PANORAMIC = TwoViewGeometryConfiguration.PLANAR\_OR\_PANORAMIC[#](#pycolmap.TwoViewGeometryConfiguration.PLANAR_OR_PANORAMIC "Link to this definition")

    WATERMARK = TwoViewGeometryConfiguration.WATERMARK[#](#pycolmap.TwoViewGeometryConfiguration.WATERMARK "Link to this definition")

    MULTIPLE = TwoViewGeometryConfiguration.MULTIPLE[#](#pycolmap.TwoViewGeometryConfiguration.MULTIPLE "Link to this definition")

class pycolmap.TwoViewGeometry(*\*args*, *\*\*kwargs*)[#](#pycolmap.TwoViewGeometry "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.TwoViewGeometry) → None`
    2. `__init__(self: pycolmap.TwoViewGeometry, arg0: dict) → None`
    3. `__init__(self: pycolmap.TwoViewGeometry, **kwargs) → None`

    property config[#](#pycolmap.TwoViewGeometry.config "Link to this definition")
    :   (int, default: 0)

    property E[#](#pycolmap.TwoViewGeometry.E "Link to this definition")
    :   (NoneType, default: None)

    property F[#](#pycolmap.TwoViewGeometry.F "Link to this definition")
    :   (NoneType, default: None)

    property H[#](#pycolmap.TwoViewGeometry.H "Link to this definition")
    :   (NoneType, default: None)

    property cam2\_from\_cam1[#](#pycolmap.TwoViewGeometry.cam2_from_cam1 "Link to this definition")
    :   (NoneType, default: None)

    property camera1[#](#pycolmap.TwoViewGeometry.camera1 "Link to this definition")
    :   (NoneType, default: None)

    property camera2[#](#pycolmap.TwoViewGeometry.camera2 "Link to this definition")
    :   (NoneType, default: None)

    property inlier\_matches[#](#pycolmap.TwoViewGeometry.inlier_matches "Link to this definition")
    :   (ndarray, default: array([], shape=(0, 2), dtype=uint32))

    property tri\_angle[#](#pycolmap.TwoViewGeometry.tri_angle "Link to this definition")
    :   (float, default: -1.0)

    invert(*self: [pycolmap.TwoViewGeometry](#pycolmap.TwoViewGeometry "pycolmap.TwoViewGeometry")*) → None[#](#pycolmap.TwoViewGeometry.invert "Link to this definition")

    summary(*self: [pycolmap.TwoViewGeometry](#pycolmap.TwoViewGeometry "pycolmap.TwoViewGeometry")*, *write\_type: bool = False*) → str[#](#pycolmap.TwoViewGeometry.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.TwoViewGeometry.mergedict "Link to this definition")

    todict(*self: [pycolmap.TwoViewGeometry](#pycolmap.TwoViewGeometry "pycolmap.TwoViewGeometry")*, *recursive: bool = True*) → dict[#](#pycolmap.TwoViewGeometry.todict "Link to this definition")

class pycolmap.Normalization(*\*args*, *\*\*kwargs*)[#](#pycolmap.Normalization "Link to this definition")
:   Members:

    L1\_ROOT : L1-normalizes each descriptor followed by element-wise square rooting. This normalization is usually better than standard L2-normalization. See ‘Three things everyone should know to improve object retrieval’, Relja Arandjelovic and Andrew Zisserman, CVPR 2012.

    L2 : Each vector is L2-normalized.

    Overloaded function.

    1. `__init__(self: pycolmap.Normalization, value: typing.SupportsInt | typing.SupportsIndex) → None`
    2. `__init__(self: pycolmap.Normalization, name: str) → None`

    property name[#](#pycolmap.Normalization.name "Link to this definition")

    property value[#](#pycolmap.Normalization.value "Link to this definition")

    L1\_ROOT = Normalization.L1\_ROOT[#](#pycolmap.Normalization.L1_ROOT "Link to this definition")

    L2 = Normalization.L2[#](#pycolmap.Normalization.L2 "Link to this definition")

class pycolmap.SiftExtractionOptions(*\*args*, *\*\*kwargs*)[#](#pycolmap.SiftExtractionOptions "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.SiftExtractionOptions) → None`
    2. `__init__(self: pycolmap.SiftExtractionOptions, arg0: dict) → None`
    3. `__init__(self: pycolmap.SiftExtractionOptions, **kwargs) → None`

    property max\_num\_features[#](#pycolmap.SiftExtractionOptions.max_num_features "Link to this definition")
    :   Maximum number of features to detect, keeping larger-scale features. (int, default: 8192)

    property first\_octave[#](#pycolmap.SiftExtractionOptions.first_octave "Link to this definition")
    :   First octave in the pyramid, i.e. -1 upsamples the image by one level. (int, default: -1)

    property num\_octaves[#](#pycolmap.SiftExtractionOptions.num_octaves "Link to this definition")
    :   (int, default: 4)

    property octave\_resolution[#](#pycolmap.SiftExtractionOptions.octave_resolution "Link to this definition")
    :   Number of levels per octave. (int, default: 3)

    property peak\_threshold[#](#pycolmap.SiftExtractionOptions.peak_threshold "Link to this definition")
    :   Peak threshold for detection. (float, default: 0.006666666666666667)

    property edge\_threshold[#](#pycolmap.SiftExtractionOptions.edge_threshold "Link to this definition")
    :   Edge threshold for detection. (float, default: 10.0)

    property estimate\_affine\_shape[#](#pycolmap.SiftExtractionOptions.estimate_affine_shape "Link to this definition")
    :   Estimate affine shape of SIFT features in the form of oriented ellipses as opposed to original SIFT which estimates oriented disks. (bool, default: False)

    property max\_num\_orientations[#](#pycolmap.SiftExtractionOptions.max_num_orientations "Link to this definition")
    :   Maximum number of orientations per keypoint if not estimate\_affine\_shape. (int, default: 2)

    property upright[#](#pycolmap.SiftExtractionOptions.upright "Link to this definition")
    :   Fix the orientation to 0 for upright features (bool, default: False)

    property darkness\_adaptivity[#](#pycolmap.SiftExtractionOptions.darkness_adaptivity "Link to this definition")
    :   Whether to adapt the feature detection depending on the image darkness. only available on GPU. (bool, default: False)

    property domain\_size\_pooling[#](#pycolmap.SiftExtractionOptions.domain_size_pooling "Link to this definition")
    :   “Domain-Size Pooling in Local Descriptors and NetworkArchitectures”, J. Dong and S. Soatto, CVPR 2015 (bool, default: False)

    property dsp\_min\_scale[#](#pycolmap.SiftExtractionOptions.dsp_min_scale "Link to this definition")
    :   (float, default: 0.16666666666666666)

    property dsp\_max\_scale[#](#pycolmap.SiftExtractionOptions.dsp_max_scale "Link to this definition")
    :   (float, default: 3.0)

    property dsp\_num\_scales[#](#pycolmap.SiftExtractionOptions.dsp_num_scales "Link to this definition")
    :   (int, default: 10)

    property normalization[#](#pycolmap.SiftExtractionOptions.normalization "Link to this definition")
    :   L1\_ROOT or L2 descriptor normalization (Normalization, default: Normalization.L1\_ROOT)

    check(*self: [pycolmap.SiftExtractionOptions](#pycolmap.SiftExtractionOptions "pycolmap.SiftExtractionOptions")*) → bool[#](#pycolmap.SiftExtractionOptions.check "Link to this definition")

    summary(*self: [pycolmap.SiftExtractionOptions](#pycolmap.SiftExtractionOptions "pycolmap.SiftExtractionOptions")*, *write\_type: bool = False*) → str[#](#pycolmap.SiftExtractionOptions.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.SiftExtractionOptions.mergedict "Link to this definition")

    todict(*self: [pycolmap.SiftExtractionOptions](#pycolmap.SiftExtractionOptions "pycolmap.SiftExtractionOptions")*, *recursive: bool = True*) → dict[#](#pycolmap.SiftExtractionOptions.todict "Link to this definition")

class pycolmap.FeatureExtractionOptions(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureExtractionOptions "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.FeatureExtractionOptions, type: pycolmap.FeatureExtractorType = <FeatureExtractorType.SIFT: 0>) → None`
    2. `__init__(self: pycolmap.FeatureExtractionOptions, arg0: dict) → None`
    3. `__init__(self: pycolmap.FeatureExtractionOptions, **kwargs) → None`

    property type[#](#pycolmap.FeatureExtractionOptions.type "Link to this definition")
    :   (FeatureExtractorType, default: <FeatureExtractorType.SIFT: 0>)

    property max\_image\_size[#](#pycolmap.FeatureExtractionOptions.max_image_size "Link to this definition")
    :   Maximum image size, otherwise image will be down-scaled. If max\_image\_size is non-positive, the appropriate size is selected automatically based on the extractor type. (int, default: -1)

    property num\_threads[#](#pycolmap.FeatureExtractionOptions.num_threads "Link to this definition")
    :   Number of threads for feature matching and geometric verification. (int, default: -1)

    property use\_gpu[#](#pycolmap.FeatureExtractionOptions.use_gpu "Link to this definition")
    :   (bool, default: False)

    property gpu\_index[#](#pycolmap.FeatureExtractionOptions.gpu_index "Link to this definition")
    :   Index of the GPU used for feature matching. For multi-GPU matching, you should separate multiple GPU indices by comma, e.g., ‘0,1,2,3’. (str, default: ‘-1’)

    property sift[#](#pycolmap.FeatureExtractionOptions.sift "Link to this definition")
    :   (SiftExtractionOptions, default: SiftExtractionOptions(max\_num\_features=8192, first\_octave=-1, num\_octaves=4, octave\_resolution=3, peak\_threshold=0.006666666666666667, edge\_threshold=10.0, estimate\_affine\_shape=False, max\_num\_orientations=2, upright=False, darkness\_adaptivity=False, domain\_size\_pooling=False, dsp\_min\_scale=0.16666666666666666, dsp\_max\_scale=3.0, dsp\_num\_scales=10, normalization=Normalization.L1\_ROOT))

    requires\_rgb(*self: [pycolmap.FeatureExtractionOptions](#pycolmap.FeatureExtractionOptions "pycolmap.FeatureExtractionOptions")*) → bool[#](#pycolmap.FeatureExtractionOptions.requires_rgb "Link to this definition")

    requires\_opengl(*self: [pycolmap.FeatureExtractionOptions](#pycolmap.FeatureExtractionOptions "pycolmap.FeatureExtractionOptions")*) → bool[#](#pycolmap.FeatureExtractionOptions.requires_opengl "Link to this definition")

    eff\_max\_image\_size(*self: [pycolmap.FeatureExtractionOptions](#pycolmap.FeatureExtractionOptions "pycolmap.FeatureExtractionOptions")*) → int[#](#pycolmap.FeatureExtractionOptions.eff_max_image_size "Link to this definition")

    check(*self: [pycolmap.FeatureExtractionOptions](#pycolmap.FeatureExtractionOptions "pycolmap.FeatureExtractionOptions")*) → bool[#](#pycolmap.FeatureExtractionOptions.check "Link to this definition")

    summary(*self: [pycolmap.FeatureExtractionOptions](#pycolmap.FeatureExtractionOptions "pycolmap.FeatureExtractionOptions")*, *write\_type: bool = False*) → str[#](#pycolmap.FeatureExtractionOptions.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.FeatureExtractionOptions.mergedict "Link to this definition")

    todict(*self: [pycolmap.FeatureExtractionOptions](#pycolmap.FeatureExtractionOptions "pycolmap.FeatureExtractionOptions")*, *recursive: bool = True*) → dict[#](#pycolmap.FeatureExtractionOptions.todict "Link to this definition")

class pycolmap.FeatureExtractor[#](#pycolmap.FeatureExtractor "Link to this definition")
:   static create( : *options: [pycolmap.FeatureExtractionOptions](#pycolmap.FeatureExtractionOptions "pycolmap.FeatureExtractionOptions") | None = None*, : *device: [pycolmap.Device](#pycolmap.Device "pycolmap.Device") = Device.auto*, ) → [pycolmap.FeatureExtractor](#pycolmap.FeatureExtractor "pycolmap.FeatureExtractor")[#](#pycolmap.FeatureExtractor.create "Link to this definition")

    extract( : *self: [pycolmap.FeatureExtractor](#pycolmap.FeatureExtractor "pycolmap.FeatureExtractor")*, : *bitmap: [pycolmap.Bitmap](#pycolmap.Bitmap "pycolmap.Bitmap")*, ) → tuple[[pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints"), [pycolmap.FeatureDescriptors](#pycolmap.FeatureDescriptors "pycolmap.FeatureDescriptors")][#](#pycolmap.FeatureExtractor.extract "Link to this definition")
    :   Extract features from a Bitmap. Returns (FeatureKeypoints, FeatureDescriptors).

    extract\_from\_uint8\_array( : *self: [pycolmap.FeatureExtractor](#pycolmap.FeatureExtractor "pycolmap.FeatureExtractor")*, : *image: Annotated[numpy.typing.ArrayLike, numpy.uint8]*, ) → tuple[[pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints"), [pycolmap.FeatureDescriptors](#pycolmap.FeatureDescriptors "pycolmap.FeatureDescriptors")][#](#pycolmap.FeatureExtractor.extract_from_uint8_array "Link to this definition")
    :   Extract features from a uint8 numpy array with shape (H, W) or (H, W, 3). Returns (FeatureKeypoints, FeatureDescriptors).

    extract\_from\_float32\_array( : *self: [pycolmap.FeatureExtractor](#pycolmap.FeatureExtractor "pycolmap.FeatureExtractor")*, : *image: Annotated[numpy.typing.ArrayLike, numpy.float32]*, ) → tuple[[pycolmap.FeatureKeypoints](#pycolmap.FeatureKeypoints "pycolmap.FeatureKeypoints"), [pycolmap.FeatureDescriptors](#pycolmap.FeatureDescriptors "pycolmap.FeatureDescriptors")][#](#pycolmap.FeatureExtractor.extract_from_float32_array "Link to this definition")
    :   Extract features from a float32 numpy array with values in [0, 1] and shape (H, W) or (H, W, 3). Returns (FeatureKeypoints, FeatureDescriptors).

class pycolmap.FeatureMatcherType(*self: [pycolmap.FeatureMatcherType](#pycolmap.FeatureMatcherType "pycolmap.FeatureMatcherType")*, *value: SupportsInt | SupportsIndex*)[#](#pycolmap.FeatureMatcherType "Link to this definition")
:   Members:

    UNDEFINED

    SIFT\_BRUTEFORCE

    SIFT\_LIGHTGLUE

    ALIKED\_BRUTEFORCE

    ALIKED\_LIGHTGLUE

    LOMA\_BRUTEFORCE

    LOMA\_B

    LOMA\_B128

    LOMA\_R

    LOMA\_L

    LOMA\_G

    property name[#](#pycolmap.FeatureMatcherType.name "Link to this definition")

    property value[#](#pycolmap.FeatureMatcherType.value "Link to this definition")

    UNDEFINED = <FeatureMatcherType.UNDEFINED: -1>[#](#pycolmap.FeatureMatcherType.UNDEFINED "Link to this definition")

    SIFT\_BRUTEFORCE = <FeatureMatcherType.SIFT\_BRUTEFORCE: 0>[#](#pycolmap.FeatureMatcherType.SIFT_BRUTEFORCE "Link to this definition")

    SIFT\_LIGHTGLUE = <FeatureMatcherType.SIFT\_LIGHTGLUE: 1>[#](#pycolmap.FeatureMatcherType.SIFT_LIGHTGLUE "Link to this definition")

    ALIKED\_BRUTEFORCE = <FeatureMatcherType.ALIKED\_BRUTEFORCE: 2>[#](#pycolmap.FeatureMatcherType.ALIKED_BRUTEFORCE "Link to this definition")

    ALIKED\_LIGHTGLUE = <FeatureMatcherType.ALIKED\_LIGHTGLUE: 3>[#](#pycolmap.FeatureMatcherType.ALIKED_LIGHTGLUE "Link to this definition")

    LOMA\_BRUTEFORCE = <FeatureMatcherType.LOMA\_BRUTEFORCE: 4>[#](#pycolmap.FeatureMatcherType.LOMA_BRUTEFORCE "Link to this definition")

    LOMA\_B = <FeatureMatcherType.LOMA\_B: 5>[#](#pycolmap.FeatureMatcherType.LOMA_B "Link to this definition")

    LOMA\_B128 = <FeatureMatcherType.LOMA\_B128: 6>[#](#pycolmap.FeatureMatcherType.LOMA_B128 "Link to this definition")

    LOMA\_R = <FeatureMatcherType.LOMA\_R: 7>[#](#pycolmap.FeatureMatcherType.LOMA_R "Link to this definition")

    LOMA\_L = <FeatureMatcherType.LOMA\_L: 8>[#](#pycolmap.FeatureMatcherType.LOMA_L "Link to this definition")

    LOMA\_G = <FeatureMatcherType.LOMA\_G: 9>[#](#pycolmap.FeatureMatcherType.LOMA_G "Link to this definition")

class pycolmap.SiftMatchingOptions(*\*args*, *\*\*kwargs*)[#](#pycolmap.SiftMatchingOptions "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.SiftMatchingOptions) → None`
    2. `__init__(self: pycolmap.SiftMatchingOptions, arg0: dict) → None`
    3. `__init__(self: pycolmap.SiftMatchingOptions, **kwargs) → None`

    property max\_ratio[#](#pycolmap.SiftMatchingOptions.max_ratio "Link to this definition")
    :   Maximum distance ratio between first and second best match. (float, default: 0.8)

    property max\_distance[#](#pycolmap.SiftMatchingOptions.max_distance "Link to this definition")
    :   Maximum distance to best match. (float, default: 0.7)

    property cross\_check[#](#pycolmap.SiftMatchingOptions.cross_check "Link to this definition")
    :   Whether to enable cross checking in matching. (bool, default: True)

    property cpu\_brute\_force\_matcher[#](#pycolmap.SiftMatchingOptions.cpu_brute_force_matcher "Link to this definition")
    :   Whether to use brute-force instead of faiss based CPU matching. (bool, default: False)

    check(*self: [pycolmap.SiftMatchingOptions](#pycolmap.SiftMatchingOptions "pycolmap.SiftMatchingOptions")*) → bool[#](#pycolmap.SiftMatchingOptions.check "Link to this definition")

    summary(*self: [pycolmap.SiftMatchingOptions](#pycolmap.SiftMatchingOptions "pycolmap.SiftMatchingOptions")*, *write\_type: bool = False*) → str[#](#pycolmap.SiftMatchingOptions.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.SiftMatchingOptions.mergedict "Link to this definition")

    todict(*self: [pycolmap.SiftMatchingOptions](#pycolmap.SiftMatchingOptions "pycolmap.SiftMatchingOptions")*, *recursive: bool = True*) → dict[#](#pycolmap.SiftMatchingOptions.todict "Link to this definition")

class pycolmap.FeatureMatchingOptions(*\*args*, *\*\*kwargs*)[#](#pycolmap.FeatureMatchingOptions "Link to this definition")
:   Overloaded function.

    1. `__init__(self: pycolmap.FeatureMatchingOptions, type: pycolmap.FeatureMatcherType = <FeatureMatcherType.SIFT_BRUTEFORCE: 0>) → None`
    2. `__init__(self: pycolmap.FeatureMatchingOptions, arg0: dict) → None`
    3. `__init__(self: pycolmap.FeatureMatchingOptions, **kwargs) → None`

    property type[#](#pycolmap.FeatureMatchingOptions.type "Link to this definition")
    :   (FeatureMatcherType, default: <FeatureMatcherType.SIFT\_BRUTEFORCE: 0>)

    property num\_threads[#](#pycolmap.FeatureMatchingOptions.num_threads "Link to this definition")
    :   (int, default: -1)

    property use\_gpu[#](#pycolmap.FeatureMatchingOptions.use_gpu "Link to this definition")
    :   (bool, default: False)

    property gpu\_index[#](#pycolmap.FeatureMatchingOptions.gpu_index "Link to this definition")
    :   Index of the GPU used for feature matching. For multi-GPU matching, you should separate multiple GPU indices by comma, e.g., “0,1,2,3”. (str, default: ‘-1’)

    property max\_num\_matches[#](#pycolmap.FeatureMatchingOptions.max_num_matches "Link to this definition")
    :   Maximum number of matches. (int, default: 32768)

    property guided\_matching[#](#pycolmap.FeatureMatchingOptions.guided_matching "Link to this definition")
    :   Whether to perform guided matching, if geometric verification succeeds. (bool, default: False)

    property skip\_geometric\_verification[#](#pycolmap.FeatureMatchingOptions.skip_geometric_verification "Link to this definition")
    :   Skips the geometric verification stage and forwards matches unchanged. Ignored when guided matching is enabled, because guided matching depends on the two-view geometry produced by geometric verification. (bool, default: False)

    property rig\_verification[#](#pycolmap.FeatureMatchingOptions.rig_verification "Link to this definition")
    :   Whether to perform geometric verification using rig constraints between pairs of non-trivial frames. If disabled, performs geometric two-view verification for non-trivial frames without rig constraints. Ignored when skip\_geometric\_verification is enabled. (bool, default: False)

    property skip\_image\_pairs\_in\_same\_frame[#](#pycolmap.FeatureMatchingOptions.skip_image_pairs_in_same_frame "Link to this definition")
    :   Whether to skip matching images within the same frame. This is useful for the case of non-overlapping cameras in a rig. (bool, default: False)

    property sift[#](#pycolmap.FeatureMatchingOptions.sift "Link to this definition")
    :   (SiftMatchingOptions, default: SiftMatchingOptions(max\_ratio=0.8, max\_distance=0.7, cross\_check=True, cpu\_brute\_force\_matcher=False))

    check(*self: [pycolmap.FeatureMatchingOptions](#pycolmap.FeatureMatchingOptions "pycolmap.FeatureMatchingOptions")*) → bool[#](#pycolmap.FeatureMatchingOptions.check "Link to this definition")

    summary(*self: [pycolmap.FeatureMatchingOptions](#pycolmap.FeatureMatchingOptions "pycolmap.FeatureMatchingOptions")*, *write\_type: bool = False*) → str[#](#pycolmap.FeatureMatchingOptions.summary "Link to this definition")

    mergedict(*self: object*, *kwargs: dict*) → None[#](#pycolmap.FeatureMatchingOptions.mergedict "Link to this definition")

    todict(*self: [pycolmap.FeatureMatchingOptions](#pycolmap.FeatureMatchingOptions "pycolmap.FeatureMatchingOptions")*, *recursive: bool = True*) → dict[#](#pycolmap.FeatureMatchingOptions.todict "Link to this definition")

class pycolmap.FeatureMatcher[#](#pycolmap.FeatureMatcher "Link to this definition")
:   static create( : *options: [pycolmap.FeatureMatchingOptions](#pycolmap.FeatureMatchingOptions "pycolmap.Featur

<a id="https-colmap-github-io-pycolmap-index-html"></a>

## Source: https://colmap.github.io/pycolmap/index.html

# PyCOLMAP[#](#pycolmap "Link to this heading")

PyCOLMAP exposes to Python most capabilities of COLMAP.

## Installation[#](#installation "Link to this heading")

Pre-built wheels for Linux, macOS, and Windows can be installed using pip:

```
pip install pycolmap
```

The wheels are automatically built and pushed to [PyPI](https://pypi.org/project/pycolmap/) at each release.
To benefit from GPU acceleration, wheels built for CUDA 12 (only for Linux - for now)
are available under the [package pycolmap-cuda12](https://pypi.org/project/pycolmap-cuda12/).

To build PyCOLMAP from source, follow these steps:

1. Install COLMAP from source following [Installation](../install.html#installation).
2. Build PyCOLMAP:

   * On Linux and macOS:

     ```
     python -m pip install .
     ```
   * On Windows, after installing COLMAP via VCPKG, run in powershell:

     ```
     python -m pip install . `
         --cmake.define.CMAKE_TOOLCHAIN_FILE="$VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake" `
         --cmake.define.VCPKG_TARGET_TRIPLET="x64-windows"
     ```

Some features, such as cost functions, require that [PyCeres](https://github.com/cvg/pyceres) is installed in the same manner as PyCOLMAP,
so either from PyPI or from source.

## API[#](#api "Link to this heading")

* [pycolmap](pycolmap.html)
  + [`Device`](pycolmap.html#pycolmap.Device)
  + [`CancellationToken`](pycolmap.html#pycolmap.CancellationToken)
  + [`SensorType`](pycolmap.html#pycolmap.SensorType)
  + [`sensor_t`](pycolmap.html#pycolmap.sensor_t)
  + [`data_t`](pycolmap.html#pycolmap.data_t)
  + [`image_pair_to_pair_id()`](pycolmap.html#pycolmap.image_pair_to_pair_id)
  + [`pair_id_to_image_pair()`](pycolmap.html#pycolmap.pair_id_to_image_pair)
  + [`should_swap_image_pair()`](pycolmap.html#pycolmap.should_swap_image_pair)
  + [`seconds_from_timestamp()`](pycolmap.html#pycolmap.seconds_from_timestamp)
  + [`timestamp_from_seconds()`](pycolmap.html#pycolmap.timestamp_from_seconds)
  + [`timestamp_diff_seconds()`](pycolmap.html#pycolmap.timestamp_diff_seconds)
  + [`logging`](pycolmap.html#pycolmap.logging)
  + [`Timer`](pycolmap.html#pycolmap.Timer)
  + [`Rotation3d`](pycolmap.html#pycolmap.Rotation3d)
  + [`AlignedBox3d`](pycolmap.html#pycolmap.AlignedBox3d)
  + [`Rigid3d`](pycolmap.html#pycolmap.Rigid3d)
  + [`get_covariance_for_inverse()`](pycolmap.html#pycolmap.get_covariance_for_inverse)
  + [`get_covariance_for_composed_rigid3d()`](pycolmap.html#pycolmap.get_covariance_for_composed_rigid3d)
  + [`get_covariance_for_relative_rigid3d()`](pycolmap.html#pycolmap.get_covariance_for_relative_rigid3d)
  + [`average_quaternions()`](pycolmap.html#pycolmap.average_quaternions)
  + [`interpolate_camera_poses()`](pycolmap.html#pycolmap.interpolate_camera_poses)
  + [`Sim3d`](pycolmap.html#pycolmap.Sim3d)
  + [`PosePriorCoordinateSystem`](pycolmap.html#pycolmap.PosePriorCoordinateSystem)
  + [`PosePrior`](pycolmap.html#pycolmap.PosePrior)
  + [`compute_rot90_from_gravity()`](pycolmap.html#pycolmap.compute_rot90_from_gravity)
  + [`GPSTransformEllipsoid`](pycolmap.html#pycolmap.GPSTransformEllipsoid)
  + [`GPSTransform`](pycolmap.html#pycolmap.GPSTransform)
  + [`pose_from_homography_matrix()`](pycolmap.html#pycolmap.pose_from_homography_matrix)
  + [`essential_matrix_from_pose()`](pycolmap.html#pycolmap.essential_matrix_from_pose)
  + [`triangulate_point()`](pycolmap.html#pycolmap.triangulate_point)
  + [`triangulate_multi_view_point()`](pycolmap.html#pycolmap.triangulate_multi_view_point)
  + [`calculate_triangulation_angle()`](pycolmap.html#pycolmap.calculate_triangulation_angle)
  + [`triangulate_mid_point()`](pycolmap.html#pycolmap.triangulate_mid_point)
  + [`RANSACOptions`](pycolmap.html#pycolmap.RANSACOptions)
  + [`BitmapRescaleFilter`](pycolmap.html#pycolmap.BitmapRescaleFilter)
  + [`Bitmap`](pycolmap.html#pycolmap.Bitmap)
  + [`Rig`](pycolmap.html#pycolmap.Rig)
  + [`RigMap`](pycolmap.html#pycolmap.RigMap)
  + [`KeysView`](pycolmap.html#pycolmap.KeysView)
  + [`ValuesView`](pycolmap.html#pycolmap.ValuesView)
  + [`ItemsView`](pycolmap.html#pycolmap.ItemsView)
  + [`FeatureExtractorType`](pycolmap.html#pycolmap.FeatureExtractorType)
  + [`FeatureDescriptors`](pycolmap.html#pycolmap.FeatureDescriptors)
  + [`FeatureDescriptorsFloat`](pycolmap.html#pycolmap.FeatureDescriptorsFloat)
  + [`FeatureKeypoint`](pycolmap.html#pycolmap.FeatureKeypoint)
  + [`FeatureKeypoints`](pycolmap.html#pycolmap.FeatureKeypoints)
  + [`FeatureMatch`](pycolmap.html#pycolmap.FeatureMatch)
  + [`FeatureMatches`](pycolmap.html#pycolmap.FeatureMatches)
  + [`keypoints_to_matrix()`](pycolmap.html#pycolmap.keypoints_to_matrix)
  + [`keypoints_from_matrix()`](pycolmap.html#pycolmap.keypoints_from_matrix)
  + [`matches_to_matrix()`](pycolmap.html#pycolmap.matches_to_matrix)
  + [`matches_from_matrix()`](pycolmap.html#pycolmap.matches_from_matrix)
  + [`Point2D`](pycolmap.html#pycolmap.Point2D)
  + [`Point2DList`](pycolmap.html#pycolmap.Point2DList)
  + [`CameraModelId`](pycolmap.html#pycolmap.CameraModelId)
  + [`CameraSource`](pycolmap.html#pycolmap.CameraSource)
  + [`Camera`](pycolmap.html#pycolmap.Camera)
  + [`CameraMap`](pycolmap.html#pycolmap.CameraMap)
  + [`Frame`](pycolmap.html#pycolmap.Frame)
  + [`FrameMap`](pycolmap.html#pycolmap.FrameMap)
  + [`Image`](pycolmap.html#pycolmap.Image)
  + [`ImageMap`](pycolmap.html#pycolmap.ImageMap)
  + [`TwoViewGeometryConfiguration`](pycolmap.html#pycolmap.TwoViewGeometryConfiguration)
  + [`TwoViewGeometry`](pycolmap.html#pycolmap.TwoViewGeometry)
  + [`Normalization`](pycolmap.html#pycolmap.Normalization)
  + [`SiftExtractionOptions`](pycolmap.html#pycolmap.SiftExtractionOptions)
  + [`FeatureExtractionOptions`](pycolmap.html#pycolmap.FeatureExtractionOptions)
  + [`FeatureExtractor`](pycolmap.html#pycolmap.FeatureExtractor)
  + [`FeatureMatcherType`](pycolmap.html#pycolmap.FeatureMatcherType)
  + [`SiftMatchingOptions`](pycolmap.html#pycolmap.SiftMatchingOptions)
  + [`FeatureMatchingOptions`](pycolmap.html#pycolmap.FeatureMatchingOptions)
  + [`FeatureMatcher`](pycolmap.html#pycolmap.FeatureMatcher)
  + [`TrackElement`](pycolmap.html#pycolmap.TrackElement)
  + [`Track`](pycolmap.html#pycolmap.Track)
  + [`Point3D`](pycolmap.html#pycolmap.Point3D)
  + [`Point3DMap`](pycolmap.html#pycolmap.Point3DMap)
  + [`Correspondence`](pycolmap.html#pycolmap.Correspondence)
  + [`CorrespondenceRange`](pycolmap.html#pycolmap.CorrespondenceRange)
  + [`CorrespondenceGraph`](pycolmap.html#pycolmap.CorrespondenceGraph)
  + [`Database`](pycolmap.html#pycolmap.Database)
  + [`DatabaseTransaction`](pycolmap.html#pycolmap.DatabaseTransaction)
  + [`DatabaseCacheOptions`](pycolmap.html#pycolmap.DatabaseCacheOptions)
  + [`DatabaseCache`](pycolmap.html#pycolmap.DatabaseCache)
  + [`Reconstruction`](pycolmap.html#pycolmap.Reconstruction)
  + [`ReconstructionManager`](pycolmap.html#pycolmap.ReconstructionManager)
  + [`RigConfigCamera`](pycolmap.html#pycolmap.RigConfigCamera)
  + [`RigConfig`](pycolmap.html#pycolmap.RigConfig)
  + [`read_rig_config()`](pycolmap.html#pycolmap.read_rig_config)
  + [`apply_rig_config()`](pycolmap.html#pycolmap.apply_rig_config)
  + [`SyntheticDatasetMatchConfig`](pycolmap.html#pycolmap.SyntheticDatasetMatchConfig)
  + [`SyntheticDatasetOptions`](pycolmap.html#pycolmap.SyntheticDatasetOptions)
  + [`synthesize_dataset()`](pycolmap.html#pycolmap.synthesize_dataset)
  + [`SyntheticNoiseOptions`](pycolmap.html#pycolmap.SyntheticNoiseOptions)
  + [`synthesize_noise()`](pycolmap.html#pycolmap.synthesize_noise)
  + [`SyntheticImageOptions`](pycolmap.html#pycolmap.SyntheticImageOptions)
  + [`synthesize_images()`](pycolmap.html#pycolmap.synthesize_images)
  + [`PoseGraphEdge`](pycolmap.html#pycolmap.PoseGraphEdge)
  + [`PoseGraphEdgeMap`](pycolmap.html#pycolmap.PoseGraphEdgeMap)
  + [`PoseGraph`](pycolmap.html#pycolmap.PoseGraph)
  + [`ImuCalibration`](pycolmap.html#pycolmap.ImuCalibration)
  + [`ImuMeasurement`](pycolmap.html#pycolmap.ImuMeasurement)
  + [`ImuMeasurements`](pycolmap.html#pycolmap.ImuMeasurements)
  + [`Imu`](pycolmap.html#pycolmap.Imu)
  + [`ImuState`](pycolmap.html#pycolmap.ImuState)
  + [`WarpImageOptions`](pycolmap.html#pycolmap.WarpImageOptions)
  + [`UndistortCameraOptions`](pycolmap.html#pycolmap.UndistortCameraOptions)
  + [`undistort_camera()`](pycolmap.html#pycolmap.undistort_camera)
  + [`undistort_image()`](pycolmap.html#pycolmap.undistort_image)
  + [`AbsolutePoseEstimationOptions`](pycolmap.html#pycolmap.AbsolutePoseEstimationOptions)
  + [`AbsolutePoseRefinementOptions`](pycolmap.html#pycolmap.AbsolutePoseRefinementOptions)
  + [`estimate_absolute_pose()`](pycolmap.html#pycolmap.estimate_absolute_pose)
  + [`refine_absolute_pose()`](pycolmap.html#pycolmap.refine_absolute_pose)
  + [`estimate_and_refine_absolute_pose()`](pycolmap.html#pycolmap.estimate_and_refine_absolute_pose)
  + [`estimate_relative_pose()`](pycolmap.html#pycolmap.estimate_relative_pose)
  + [`refine_relative_pose()`](pycolmap.html#pycolmap.refine_relative_pose)
  + [`estimate_affine2d()`](pycolmap.html#pycolmap.estimate_affine2d)
  + [`estimate_affine2d_robust()`](pycolmap.html#pycolmap.estimate_affine2d_robust)
  + [`ImageAlignmentError`](pycolmap.html#pycolmap.ImageAlignmentError)
  + [`align_reconstructions_via_reprojections()`](pycolmap.html#pycolmap.align_reconstructions_via_reprojections)
  + [`align_reconstructions_via_proj_centers()`](pycolmap.html#pycolmap.align_reconstructions_via_proj_centers)
  + [`align_reconstructions_via_points()`](pycolmap.html#pycolmap.align_reconstructions_via_points)
  + [`align_reconstruction_to_locations()`](pycolmap.html#pycolmap.align_reconstruction_to_locations)
  + [`compare_reconstructions()`](pycolmap.html#pycolmap.compare_reconstructions)
  + [`align_reconstruction_to_orig_rig_scales()`](pycolmap.html#pycolmap.align_reconstruction_to_orig_rig_scales)
  + [`BundleAdjustmentTerminationType`](pycolmap.html#pycolmap.BundleAdjustmentTerminationType)
  + [`BundleAdjustmentSummary`](pycolmap.html#pycolmap.BundleAdjustmentSummary)
  + [`CeresBundleAdjustmentSummary`](pycolmap.html#pycolmap.CeresBundleAdjustmentSummary)
  + [`BundleAdjustmentGauge`](pycolmap.html#pycolmap.BundleAdjustmentGauge)
  + [`BundleAdjustmentBackend`](pycolmap.html#pycolmap.BundleAdjustmentBackend)
  + [`BundleAdjustmentConfig`](pycolmap.html#pycolmap.BundleAdjustmentConfig)
  + [`LossFunctionType`](pycolmap.html#pycolmap.LossFunctionType)
  + [`create_ceres_loss_function()`](pycolmap.html#pycolmap.create_ceres_loss_function)
  + [`CeresBundleAdjustmentOptions`](pycolmap.html#pycolmap.CeresBundleAdjustmentOptions)
  + [`CasparBundleAdjustmentOptions`](pycolmap.html#pycolmap.CasparBundleAdjustmentOptions)
  + [`BundleAdjustmentOptions`](pycolmap.html#pycolmap.BundleAdjustmentOptions)
  + [`CeresPosePriorBundleAdjustmentOptions`](pycolmap.html#pycolmap.CeresPosePriorBundleAdjustmentOptions)
  + [`PosePriorBundleAdjustmentOptions`](pycolmap.html#pycolmap.PosePriorBundleAdjustmentOptions)
  + [`BundleAdjuster`](pycolmap.html#pycolmap.BundleAdjuster)
  + [`CeresBundleAdjuster`](pycolmap.html#pycolmap.CeresBundleAdjuster)
  + [`create_default_bundle_adjuster()`](pycolmap.html#pycolmap.create_default_bundle_adjuster)
  + [`create_default_ceres_bundle_adjuster()`](pycolmap.html#pycolmap.create_default_ceres_bundle_adjuster)
  + [`create_pose_prior_bundle_adjuster()`](pycolmap.html#pycolmap.create_pose_prior_bundle_adjuster)
  + [`create_pose_prior_ceres_bundle_adjuster()`](pycolmap.html#pycolmap.create_pose_prior_ceres_bundle_adjuster)
  + [`BACovarianceOptionsParams`](pycolmap.html#pycolmap.BACovarianceOptionsParams)
  + [`ExperimentalPoseParam`](pycolmap.html#pycolmap.ExperimentalPoseParam)
  + [`BACovarianceOptions`](pycolmap.html#pycolmap.BACovarianceOptions)
  + [`BACovariance`](pycolmap.html#pycolmap.BACovariance)
  + [`estimate_ba_covariance()`](pycolmap.html#pycolmap.estimate_ba_covariance)
  + [`estimate_ba_covariance_from_problem()`](pycolmap.html#pycolmap.estimate_ba_covariance_from_problem)
  + [`estimate_essential_matrix()`](pycolmap.html#pycolmap.estimate_essential_matrix)
  + [`estimate_fundamental_matrix()`](pycolmap.html#pycolmap.estimate_fundamental_matrix)
  + [`estimate_generalized_absolute_pose()`](pycolmap.html#pycolmap.estimate_generalized_absolute_pose)
  + [`refine_generalized_absolute_pose()`](pycolmap.html#pycolmap.refine_generalized_absolute_pose)
  + [`estimate_and_refine_generalized_absolute_pose()`](pycolmap.html#pycolmap.estimate_and_refine_generalized_absolute_pose)
  + [`estimate_scaled_generalized_absolute_pose()`](pycolmap.html#pycolmap.estimate_scaled_generalized_absolute_pose)
  + [`refine_scaled_generalized_absolute_pose()`](pycolmap.html#pycolmap.refine_scaled_generalized_absolute_pose)
  + [`estimate_and_refine_scaled_generalized_absolute_pose()`](pycolmap.html#pycolmap.estimate_and_refine_scaled_generalized_absolute_pose)
  + [`estimate_generalized_relative_pose()`](pycolmap.html#pycolmap.estimate_generalized_relative_pose)
  + [`estimate_homography_matrix()`](pycolmap.html#pycolmap.estimate_homography_matrix)
  + [`estimate_rigid3d()`](pycolmap.html#pycolmap.estimate_rigid3d)
  + [`estimate_rigid3d_robust()`](pycolmap.html#pycolmap.estimate_rigid3d_robust)
  + [`estimate_sim3d()`](pycolmap.html#pycolmap.estimate_sim3d)
  + [`estimate_sim3d_robust()`](pycolmap.html#pycolmap.estimate_sim3d_robust)
  + [`TriangulationResidualType`](pycolmap.html#pycolmap.TriangulationResidualType)
  + [`EstimateTriangulationOptions`](pycolmap.html#pycolmap.EstimateTriangulationOptions)
  + [`estimate_triangulation()`](pycolmap.html#pycolmap.estimate_triangulation)
  + [`TwoViewGeometryOptions`](pycolmap.html#pycolmap.TwoViewGeometryOptions)
  + [`estimate_calibrated_two_view_geometry()`](pycolmap.html#pycolmap.estimate_calibrated_two_view_geometry)
  + [`estimate_two_view_geometry()`](pycolmap.html#pycolmap.estimate_two_view_geometry)
  + [`estimate_two_view_geometry_pose()`](pycolmap.html#pycolmap.estimate_two_view_geometry_pose)
  + [`compute_squared_sampson_error()`](pycolmap.html#pycolmap.compute_squared_sampson_error)
  + [`CeresRotationAveragerOptions`](pycolmap.html#pycolmap.CeresRotationAveragerOptions)
  + [`GravityRefinerOptions`](pycolmap.html#pycolmap.GravityRefinerOptions)
  + [`run_gravity_refinement()`](pycolmap.html#pycolmap.run_gravity_refinement)
  + [`RotationWeightType`](pycolmap.html#pycolmap.RotationWeightType)
  + [`RotationAveragingReweighting`](pycolmap.html#pycolmap.RotationAveragingReweighting)
  + [`RotationAveragingBackend`](pycolmap.html#pycolmap.RotationAveragingBackend)
  + [`L1IrlsRotationAveragerOptions`](pycolmap.html#pycolmap.L1IrlsRotationAveragerOptions)
  + [`RotationEstimatorOptions`](pycolmap.html#pycolmap.RotationEstimatorOptions)
  + [`run_rotation_averaging()`](pycolmap.html#pycolmap.run_rotation_averaging)
  + [`GlobalPositionerOptions`](pycolmap.html#pycolmap.GlobalPositionerOptions)
  + [`GlobalPositioner`](pycolmap.html#pycolmap.GlobalPositioner)
  + [`create_default_global_positioner()`](pycolmap.html#pycolmap.create_default_global_positioner)
  + [`run_global_positioning()`](pycolmap.html#pycolmap.run_global_positioning)
  + [`CeresRotationAverager`](pycolmap.html#pycolmap.CeresRotationAverager)
  + [`create_default_ceres_rotation_averager()`](pycolmap.html#pycolmap.create_default_ceres_rotation_averager)
  + [`ImageScore`](pycolmap.html#pycolmap.ImageScore)
  + [`VisualIndex`](pycolmap.html#pycolmap.VisualIndex)
  + [`ImagePairStat`](pycolmap.html#pycolmap.ImagePairStat)
  + [`ReprojectionErrorType`](pycolmap.html#pycolmap.ReprojectionErrorType)
  + [`ObservationManager`](pycolmap.html#pycolmap.ObservationManager)
  + [`IncrementalTriangulatorOptions`](pycolmap.html#pycolmap.IncrementalTriangulatorOptions)
  + [`IncrementalTriangulator`](pycolmap.html#pycolmap.IncrementalTriangulator)
  + [`ImageSelectionMethod`](pycolmap.html#pycolmap.ImageSelectionMethod)
  + [`IncrementalMapperOptions`](pycolmap.html#pycolmap.IncrementalMapperOptions)
  + [`LocalBundleAdjustmentReport`](pycolmap.html#pycolmap.LocalBundleAdjustmentReport)
  + [`IncrementalMapper`](pycolmap.html#pycolmap.IncrementalMapper)
  + [`IncrementalPipelineOptions`](pycolmap.html#pycolmap.IncrementalPipelineOptions)
  + [`IncrementalPipelineCallback`](pycolmap.html#pycolmap.IncrementalPipelineCallback)
  + [`IncrementalPipelineStatus`](pycolmap.html#pycolmap.IncrementalPipelineStatus)
  + [`IncrementalPipeline`](pycolmap.html#pycolmap.IncrementalPipeline)
  + [`SceneClusteringOptions`](pycolmap.html#pycolmap.SceneClusteringOptions)
  + [`HierarchicalPipelineOptions`](pycolmap.html#pycolmap.HierarchicalPipelineOptions)
  + [`HierarchicalPipeline`](pycolmap.html#pycolmap.HierarchicalPipeline)
  + [`GlobalMapperOptions`](pycolmap.html#pycolmap.GlobalMapperOptions)
  + [`GlobalPipelineOptions`](pycolmap.html#pycolmap.GlobalPipelineOptions)
  + [`GlobalPipelineCallback`](pycolmap.html#pycolmap.GlobalPipelineCallback)
  + [`GlobalPipeline`](pycolmap.html#pycolmap.GlobalPipeline)
  + [`DepthMap`](pycolmap.html#pycolmap.DepthMap)
  + [`NormalMap`](pycolmap.html#pycolmap.NormalMap)
  + [`MVSModel`](pycolmap.html#pycolmap.MVSModel)
  + [`CameraMode`](pycolmap.html#pycolmap.CameraMode)
  + [`ImageReaderOptions`](pycolmap.html#pycolmap.ImageReaderOptions)
  + [`FileCopyType`](pycolmap.html#pycolmap.FileCopyType)
  + [`import_images()`](pycolmap.html#pycolmap.import_images)
  + [`infer_camera_from_image()`](pycolmap.html#pycolmap.infer_camera_from_image)
  + [`undistort_images()`](pycolmap.html#pycolmap.undistort_images)
  + [`extract_features()`](pycolmap.html#pycolmap.extract_features)
  + [`ExhaustivePairingOptions`](pycolmap.html#pycolmap.ExhaustivePairingOptions)
  + [`SpatialPairingOptions`](pycolmap.html#pycolmap.SpatialPairingOptions)
  + [`VocabTreePairingOptions`](pycolmap.html#pycolmap.VocabTreePairingOptions)
  + [`SequentialPairingOptions`](pycolmap.html#pycolmap.SequentialPairingOptions)
  + [`ImportedPairingOptions`](pycolmap.html#pycolmap.ImportedPairingOptions)
  + [`ExistingMatchedPairingOptions`](pycolmap.html#pycolmap.ExistingMatchedPairingOptions)
  + [`GeometricVerifierOptions`](pycolmap.html#pycolmap.GeometricVerifierOptions)
  + [`match_exhaustive()`](pycolmap.html#pycolmap.match_exhaustive)
  + [`match_spatial()`](pycolmap.html#pycolmap.match_spatial)
  + [`match_vocabtree()`](pycolmap.html#pycolmap.match_vocabtree)
  + [`match_sequential()`](pycolmap.html#pycolmap.match_sequential)
  + [`match_image_pairs()`](pycolmap.html#pycolmap.match_image_pairs)
  + [`verify_matches()`](pycolmap.html#pycolmap.verify_matches)
  + [`geometric_verification()`](pycolmap.html#pycolmap.geometric_verification)
  + [`guided_geometric_verification()`](pycolmap.html#pycolmap.guided_geometric_verification)
  + [`PairGenerator`](pycolmap.html#pycolmap.PairGenerator)
  + [`ExhaustivePairGenerator`](pycolmap.html#pycolmap.ExhaustivePairGenerator)
  + [`VocabTreePairGenerator`](pycolmap.html#pycolmap.VocabTreePairGenerator)
  + [`SequentialPairGenerator`](pycolmap.html#pycolmap.SequentialPairGenerator)
  + [`SpatialPairGenerator`](pycolmap.html#pycolmap.SpatialPairGenerator)
  + [`ImportedPairGenerator`](pycolmap.html#pycolmap.ImportedPairGenerator)
  + [`ViewGraphCalibrationOptions`](pycolmap.html#pycolmap.ViewGraphCalibrationOptions)
  + [`triangulate_points()`](pycolmap.html#pycolmap.triangulate_points)
  + [`incremental_mapping()`](pycolmap.html#pycolmap.incremental_mapping)
  + [`global_mapping()`](pycolmap.html#pycolmap.global_mapping)
  + [`hierarchical_mapping()`](pycolmap.html#pycolmap.hierarchical_mapping)
  + [`calibrate_view_graph()`](pycolmap.html#pycolmap.calibrate_view_graph)
  + [`bundle_adjustment()`](pycolmap.html#pycolmap.bundle_adjustment)
  + [`PatchMatchOptions`](pycolmap.html#pycolmap.PatchMatchOptions)
  + [`patch_match_stereo()`](pycolmap.html#pycolmap.patch_match_stereo)
  + [`StereoFusionOptions`](pycolmap.html#pycolmap.StereoFusionOptions)
  + [`stereo_fusion()`](pycolmap.html#pycolmap.stereo_fusion)
  + [`PoissonMeshingOptions`](pycolmap.html#pycolmap.PoissonMeshingOptions)
  + [`DelaunayMeshingOptions`](pycolmap.html#pycolmap.DelaunayMeshingOptions)
  + [`poisson_meshing()`](pycolmap.html#pycolmap.poisson_meshing)
  + [`MeshSimplificationOptions`](pycolmap.html#pycolmap.MeshSimplificationOptions)
  + [`simplify_mesh()`](pycolmap.html#pycolmap.simplify_mesh)
  + [`set_random_seed()`](pycolmap.html#pycolmap.set_random_seed)
  + [`ostream`](pycolmap.html#pycolmap.ostream)
* [Cost Functions](cost_functions.html)
  + [`ReprojErrorCost()`](cost_functions.html#pycolmap.cost_functions.ReprojErrorCost)
  + [`RigReprojErrorCost()`](cost_functions.html#pycolmap.cost_functions.RigReprojErrorCost)
  + [`ScaledRigReprojErrorCost()`](cost_functions.html#pycolmap.cost_functions.ScaledRigReprojErrorCost)
  + [`SampsonErrorCost()`](cost_functions.html#pycolmap.cost_functions.SampsonErrorCost)
  + [`AbsolutePosePriorCost()`](cost_functions.html#pycolmap.cost_functions.AbsolutePosePriorCost)
  + [`AbsolutePosePositionPriorCost()`](cost_functions.html#pycolmap.cost_functions.AbsolutePosePositionPriorCost)
  + [`RelativeRotationCost()`](cost_functions.html#pycolmap.cost_functions.RelativeRotationCost)
  + [`RelativePosePriorCost()`](cost_functions.html#pycolmap.cost_functions.RelativePosePriorCost)
  + [`Point3DAlignmentCost()`](cost_functions.html#pycolmap.cost_functions.Point3DAlignmentCost)

<a id="https-colmap-github-io-cli-html"></a>

## Source: https://colmap.github.io/cli.html

# Command-line Interface[#](#command-line-interface "Link to this heading")

The command-line interface provides access to all of COLMAP’s functionality for
automated scripting. Each core functionality is implemented as a command to the
`colmap` executable. Run `colmap -h` to list the available commands (or
`COLMAP.bat -h` under Windows). Note that if you run COLMAP from the CMake
build folder, the executable is located at `./src/colmap/exe/colmap`. To start the
graphical user interface, run `colmap gui`.

## Example[#](#example "Link to this heading")

Assuming you stored the images of your project in the following structure:

```
/path/to/project/...
+── images
│   +── image1.jpg
│   +── image2.jpg
│   +── ...
│   +── imageN.jpg
```

The command for the automatic reconstruction tool would be:

```
# The project folder must contain a folder "images" with all the images.
$ DATASET_PATH=/path/to/project

$ colmap automatic_reconstructor \
    --workspace_path $DATASET_PATH \
    --image_path $DATASET_PATH/images
```

Note that any command lists all available options using the `-h,--help`
command-line argument. In case you need more control over the individual
parameters of the reconstruction process, you can execute the following sequence
of commands as an alternative to the automatic reconstruction command:

```
# The project folder must contain a folder "images" with all the images.
$ DATASET_PATH=/path/to/dataset

$ colmap feature_extractor \
   --database_path $DATASET_PATH/database.db \
   --image_path $DATASET_PATH/images

# Optionally replace intrinsics with learned single-view
# calibration (AnyCalib) before matching and geometric verification.
$ colmap single_view_calibrator \
   --database_path $DATASET_PATH/database.db \
   --image_path $DATASET_PATH/images

$ colmap exhaustive_matcher \
   --database_path $DATASET_PATH/database.db

$ mkdir -p $DATASET_PATH/sparse

$ colmap mapper \
    --database_path $DATASET_PATH/database.db \
    --image_path $DATASET_PATH/images \
    --output_path $DATASET_PATH/sparse

$ mkdir -p $DATASET_PATH/dense

$ colmap image_undistorter \
    --image_path $DATASET_PATH/images \
    --input_path $DATASET_PATH/sparse/0 \
    --output_path $DATASET_PATH/dense \
    --output_type COLMAP \
    --max_image_size 2000

$ colmap patch_match_stereo \
    --workspace_path $DATASET_PATH/dense \
    --workspace_format COLMAP \
    --PatchMatchStereo.geom_consistency true

$ colmap stereo_fusion \
    --workspace_path $DATASET_PATH/dense \
    --workspace_format COLMAP \
    --input_type geometric \
    --output_path $DATASET_PATH/dense/fused.ply

$ colmap poisson_mesher \
    --input_path $DATASET_PATH/dense/fused.ply \
    --output_path $DATASET_PATH/dense/meshed-poisson.ply

$ colmap delaunay_mesher \
    --input_path $DATASET_PATH/dense \
    --output_path $DATASET_PATH/dense/meshed-delaunay.ply

$ colmap advancing_front_mesher \
    --input_path $DATASET_PATH/dense \
    --output_path $DATASET_PATH/dense/meshed-advancing-front.ply

# Optionally simplify a dense mesh to reduce its size.
$ colmap mesh_simplifier \
    --input_path $DATASET_PATH/dense/meshed-poisson.ply \
    --output_path $DATASET_PATH/dense/meshed-poisson-simplified.ply \
    --MeshSimplification.target_face_ratio 0.25

# Optionally texture a mesh using the undistorted images.
$ colmap mesh_texturer \
    --workspace_path $DATASET_PATH/dense \
    --input_path $DATASET_PATH/dense/meshed-poisson.ply \
    --output_path $DATASET_PATH/dense/textured
```

## Graceful shutdown and resuming[#](#graceful-shutdown-and-resuming "Link to this heading")

The feature extraction and matching commands, `mapper`,
`pose_prior_mapper`, `bundle_adjuster`, `point_triangulator`,
`image_registrator`, `single_view_calibrator`, the image undistortion commands,
`patch_match_stereo`, and `stereo_fusion` handle `SIGINT` and `SIGTERM`
cooperatively. `automatic_reconstructor` supports graceful shutdown when
using the incremental mapper. The first signal stops work at a safe point and
writes any usable in-progress results. The process then exits with status 130
for `SIGINT` or 143 for `SIGTERM`. A second signal terminates immediately
and may interrupt an output write.

Feature extraction and matching can be resumed by rerunning the same command
against the same database. PatchMatch can likewise be rerun against the same
workspace; complete depth and normal maps are skipped. An interrupted
incremental reconstruction is written to its normal numbered model directory
and can be continued with `--input_path`:

```
$ colmap mapper \
    --database_path $DATASET_PATH/database.db \
    --image_path $DATASET_PATH/images \
    --input_path $DATASET_PATH/sparse/0 \
    --output_path $DATASET_PATH/sparse/0
```

Point triangulation, image registration, and bundle adjustment write their
usable partial results before exiting. Stereo fusion writes non-empty partial
results to a sibling path containing `.partial` so that an existing completed
result is not overwritten. Interrupted image undistortion can be restarted by
rerunning the same command. Ceres optimizations stop between iterations. The
Caspar bundle-adjustment backend can only stop after its current solver
invocation. The global mapper does not support graceful shutdown because its
intermediate reconstructions cannot currently be resumed.

The equivalent pycolmap functions automatically handle `SIGINT` (Ctrl-C) by
performing a graceful shutdown and raising `KeyboardInterrupt`. For other
termination events, they accept an optional `cancellation_token`. Explicit
cancellation finishes cleanup and then raises `InterruptedError`. This allows
applications to connect cloud-preemption signals (like `SIGTERM`) to the token
without pycolmap replacing the host application’s signal handlers. Automatic
`SIGINT` handling requires calling the pycolmap function from Python’s main
thread; use a cancellation token when calling it from another thread:

```
import signal
import pycolmap

token = pycolmap.CancellationToken()
signal.signal(signal.SIGTERM, lambda *_: token.cancel())
pycolmap.incremental_mapping(
    database_path,
    image_path,
    output_path,
    cancellation_token=token,
)
```

To use the global SfM pipeline instead of the incremental mapper, replace the
`mapper` step with `global_mapper`. The global mapper depends on good focal
length priors, so if reliable intrinsics are not available (e.g., from EXIF or
lab calibration), you should run `view_graph_calibrator` first. This step is
optional but recommended to improve the quality of global SfM, as was always
the default in [GLOMAP](https://github.com/colmap/glomap). Alternatively,
`single_view_calibrator` can provide learned intrinsics from the images alone
before matching. Note that `view_graph_calibrator` modifies camera
intrinsics and two-view geometries in the database in-place, so it is
recommended to work on a copy of the database:

```
$ colmap feature_extractor \
   --database_path $DATASET_PATH/database.db \
   --image_path $DATASET_PATH/images

$ colmap exhaustive_matcher \
   --database_path $DATASET_PATH/database.db

# Optional but often needed: calibrate intrinsics from the view graph.
# This modifies the database in-place, so work on a copy.
$ cp $DATASET_PATH/database.db $DATASET_PATH/database_global.db
$ colmap view_graph_calibrator \
    --database_path $DATASET_PATH/database_global.db

$ mkdir -p $DATASET_PATH/sparse

$ colmap global_mapper \
    --database_path $DATASET_PATH/database_global.db \
    --image_path $DATASET_PATH/images \
    --output_path $DATASET_PATH/sparse
```

If you want to run COLMAP on a computer without an attached display (e.g.,
cluster or cloud service), COLMAP automatically switches to use CUDA if
supported by your system. If no CUDA enabled device is available, you can
manually select to use CPU-based feature extraction and matching by setting the
`--FeatureExtraction.use_gpu 0` and `--FeatureMatching.use_gpu 0` options.

## Help[#](#help "Link to this heading")

The available commands can be listed using the command:

```
$ colmap help

    Usage:
      colmap [command] [options]

    Documentation:
      https://colmap.github.io/

    Example usage:
      colmap help [ -h, --help ]
      colmap gui
      colmap gui -h [ --help ]
      colmap automatic_reconstructor -h [ --help ]
      colmap automatic_reconstructor --image_path IMAGES --workspace_path WORKSPACE
      colmap feature_extractor --image_path IMAGES --database_path DATABASE
      colmap exhaustive_matcher --database_path DATABASE
      colmap mapper --image_path IMAGES --database_path DATABASE --output_path MODEL
      ...

    Available commands:
      help
      gui
      automatic_reconstructor
      bundle_adjuster
      single_view_calibrator
      color_extractor
      database_cleaner
      database_creator
      database_merger
      delaunay_mesher
      exhaustive_matcher
      feature_extractor
      feature_importer
      geometric_verifier
      global_mapper
      guided_geometric_verifier
      hierarchical_mapper
      image_deleter
      image_filterer
      image_rectifier
      image_registrator
      image_undistorter
      image_undistorter_standalone
      mapper
      matches_importer
      mesh_simplifier
      mesh_texturer
      model_aligner
      model_analyzer
      model_clusterer
      model_comparer
      model_converter
      model_cropper
      model_merger
      model_orientation_aligner
      model_splitter
      model_transformer
      patch_match_stereo
      point_filtering
      point_triangulator
      pose_prior_mapper
      poisson_mesher
      project_generator
      rig_configurator
      rotation_averager
      sequential_matcher
      spatial_matcher
      stereo_fusion
      transitive_matcher
      view_graph_calibrator
      vocab_tree_builder
      vocab_tree_matcher
      vocab_tree_retriever
```

And each command has a `-h,--help` command-line argument to show the usage and
the available options, e.g.:

```
$ colmap feature_extractor -h

    Options can either be specified via command-line or by defining
    them in a .ini project file passed to ``--project_path``.

        -h [ --help ]
        --default_random_seed arg (=0)
        --log_target arg (=stderr_and_file)   {stderr, stdout, file, stderr_and_file}
        --log_path arg
        --log_level arg (=0)
        --log_severity arg (=0)               {INFO = 0, WARNING = 1, ERROR = 2, FATAL = 3}
        --log_color arg (=1)
        --project_path arg
        --database_path arg
        --image_path arg
        --camera_mode arg (=-1)
        --image_list_path arg
        --descriptor_normalization arg (=L1_ROOT)
                                              {L1_ROOT, L2}
        --ImageReader.mask_path arg
        --ImageReader.camera_model arg (=SIMPLE_RADIAL)
                                              {SIMPLE_PINHOLE, PINHOLE, SIMPLE_RADIAL, RADIAL, OPENCV, OPENCV_FISHEYE,
                                              FULL_OPENCV, FOV, SIMPLE_RADIAL_FISHEYE, RADIAL_FISHEYE, THIN_PRISM_FISHEYE,
                                              RAD_TAN_THIN_PRISM_FISHEYE, SIMPLE_DIVISION, DIVISION, SIMPLE_FISHEYE, FISHEYE,
                                              EUCM, EQUIRECTANGULAR, SKEWED_PINHOLE}
        --ImageReader.single_camera arg (=0)
        --ImageReader.single_camera_per_folder arg (=0)
        --ImageReader.single_camera_per_image arg (=0)
        --ImageReader.existing_camera_id arg (=-1)
        --ImageReader.camera_params arg
        --ImageReader.default_focal_length_factor arg (=1.2)
        --ImageReader.camera_mask_path arg
        --FeatureExtraction.type arg (=SIFT)  {SIFT, ALIKED_N16ROT, ALIKED_N32, LOMA_B, LOMA_B128}
        --FeatureExtraction.max_image_size arg (=3200)
        --FeatureExtraction.num_threads arg (=-1)
        --FeatureExtraction.use_gpu arg (=1)
        --FeatureExtraction.gpu_index arg (=-1)
        --SiftExtraction.max_num_features arg (=8192)
        --SiftExtraction.first_octave arg (=-1)
        --SiftExtraction.num_octaves arg (=4)
        --SiftExtraction.octave_resolution arg (=3)
        --SiftExtraction.peak_threshold arg (=0.0066666666666666671)
        --SiftExtraction.edge_threshold arg (=10)
        --SiftExtraction.estimate_affine_shape arg (=0)
        --SiftExtraction.max_num_orientations arg (=2)
        --SiftExtraction.upright arg (=0)
        --SiftExtraction.domain_size_pooling arg (=0)
        --SiftExtraction.dsp_min_scale arg (=0.16666666666666666)
        --SiftExtraction.dsp_max_scale arg (=3)
        --SiftExtraction.dsp_num_scales arg (=10)
```

The available options can either be provided directly from the command-line or
through a `.ini` file provided to `--project_path`.

## Commands[#](#commands "Link to this heading")

The following list briefly documents the functionality of each command, that is
available as `colmap [command]`:

* `gui`: The graphical user interface, see
  [Graphical User Interface](gui.html#gui) for more information.
* `automatic_reconstructor`: Automatically reconstruct sparse and dense model
  for a set of input images. Key options include `--quality` (LOW, MEDIUM,
  HIGH, EXTREME), `--data_type` (INDIVIDUAL, VIDEO, INTERNET) to tune settings
  for different capture scenarios, `--feature` (SIFT, ALIKED, LOMA, LOMA128)
  to select the feature extraction algorithm, `--mapper` (INCREMENTAL,
  HIERARCHICAL, GLOBAL) to choose the SfM pipeline, and `--mesher` (POISSON,
  DELAUNAY, ADVANCING\_FRONT) to select the surface reconstruction method.
  `--single_view_calibration` enables learned single-view calibration
  after feature extraction (ignored if explicit `--camera_params` are given);
  `--SingleViewCalibration.*` tunes the calibration backend.
* `project_generator`: Generate project files at different quality settings.
* `feature_extractor`, `feature_importer`: Perform feature extraction or
  import features for a set of images.
* `exhaustive_matcher`, `vocab_tree_matcher`, `sequential_matcher`,
  `spatial_matcher`, `transitive_matcher`, `matches_importer`:
  Perform feature matching after performing feature extraction.
* `geometric_verifier`: Run standalone geometric verification on existing
  feature matches in the database. This estimates two-view geometries
  (fundamental/essential matrices, homographies) for matched image pairs.
* `guided_geometric_verifier`: Run geometric verification guided by an
  existing sparse reconstruction. Uses the known relative camera poses to
  improve match verification results.
* `mapper`: Sparse 3D reconstruction / mapping of the dataset using SfM after
  performing feature extraction and matching.
* `global_mapper`: Sparse 3D reconstruction using the global SfM pipeline.
  Unlike the incremental `mapper`, the global approach solves for all camera
  poses simultaneously using rotation averaging and global positioning. This
  can be faster for large datasets but may be less robust to outliers.
  The global mapper depends on reasonably good focal length priors to perform
  well. Run `view_graph_calibrator` before `global_mapper` to calibrate
  camera intrinsics and estimate relative poses from the view graph, or provide
  camera calibrations manually.
* `pose_prior_mapper`: Sparse 3D reconstruction / mapping using pose priors.
* `hierarchical_mapper`: Sparse 3D reconstruction / mapping of the dataset
  using hierarchical SfM after performing feature extraction and matching.
  This parallelizes the reconstruction process by partitioning the scene into
  overlapping submodels and then reconstructing each submodel independently.
  Finally, the overlapping submodels are merged into a single reconstruction.
  It is recommended to run a few rounds of point triangulation and bundle
  adjustment after this step.
* `image_undistorter`: Undistort images and/or export them for MVS or to
  external dense reconstruction software, such as CMVS/PMVS.
* `image_rectifier`: Stereo rectify cameras and undistort images for stereo
  disparity estimation.
* `image_filterer`: Filter images from a sparse reconstruction.
* `image_deleter`: Delete specific images from a sparse reconstruction.
* `patch_match_stereo`: Dense 3D reconstruction / mapping using MVS after
  running the `image_undistorter` to initialize the workspace.
* `stereo_fusion`: Fusion of `patch_match_stereo` results into to a colored
  point cloud.
* `poisson_mesher`: Meshing of the fused point cloud using Poisson
  surface reconstruction.
* `delaunay_mesher`: Meshing of the reconstructed sparse or dense point cloud
  using a graph cut on the Delaunay triangulation and visibility voting.
* `advancing_front_mesher`: Meshing of the fused point cloud using advancing
  front surface reconstruction. Supports visibility-based filtering and
  block-wise parallel processing for large-scale scenes. Requires CGAL.
* `mesh_simplifier`: Simplify a triangle mesh (PLY format) using Quadric Error
  Metric (QEM) decimation. This reduces the number of faces in a mesh while
  preserving its overall shape and appearance. Key options include
  `--MeshSimplification.target_face_ratio` to control the fraction of faces
  to retain (default 0.1), `--MeshSimplification.max_error` to set a maximum
  quadric error threshold (0 = disabled), and
  `--MeshSimplification.boundary_weight` to control boundary edge preservation
  (default 1000). Supports multi-threaded initialization via
  `--MeshSimplification.num_threads`.
* `mesh_texturer`: Produce a texture atlas and UV coordinates for a triangle
  mesh using calibrated multi-view images.
* `image_registrator`: Register new images in the database against an existing
  model, e.g., when extracting features and matching newly added images in a
  database after running `mapper`. Note that no bundle adjustment or
  triangulation is performed.
* `point_triangulator`: Triangulate all observations of registered images in
  an existing model using the feature matches in a database.
* `point_filtering`: Filter sparse points in model by enforcing criteria,
  such as minimum track length, maximum reprojection error, etc.
* `bundle_adjuster`: Run global bundle adjustment on a reconstructed scene,
  e.g., when a refinement of the intrinsics is needed or
  after running the `image_registrator`. The solver backend is selected via
  `--BundleAdjustment.backend` (`CERES` or `CASPAR`). Caspar [[caspar]](bibliography.html#caspar) is
  an experimental GPU-accelerated backend; see [Frequently Asked Questions](faq.html) for details and
  limitations.
* `database_cleaner`: Clean specific or all database tables.
* `database_creator`: Create an empty COLMAP SQLite database with the
  necessary database schema information.
* `database_merger`: Merge two databases into a new database. Note that the
  cameras will not be merged and that the unique camera and image identifiers
  might change during the merging process.
* `model_analyzer`: Print statistics about reconstructions.
* `model_clusterer`: Split a reconstruction into smaller
  sub-model clusters. Useful for managing and processing large-scale
  reconstructions.
* `model_aligner`: Align/geo-register model to coordinate system of given
  camera centers.
* `model_orientation_aligner`: Align the coordinate axis of a model using a
  Manhattan world assumption.
* `model_comparer`: Compare statistics of two reconstructions.
* `model_converter`: Convert the COLMAP export format to another format,
  such as PLY or NVM.
* `model_cropper`: Crop model to specific bounding box described in GPS or
  model coordinate system.
* `model_merger`: Attempt to merge two disconnected reconstructions,
  if they have common registered images.
* `model_splitter`: Divide model in rectangular sub-models specified from
  file containing bounding box coordinates, or max extent of sub-model, or
  number of subdivisions in each dimension.
* `model_transformer`: Transform coordinate frame of a model.
* `color_extractor`: Extract mean colors for all 3D points of a model.
* `rig_configurator`: Configure rigs and frames after feature extraction.
* `vocab_tree_builder`: Create a vocabulary tree from a database with
  extracted images. This is an offline procedure and can be run once, while the
  same vocabulary tree can be reused for other datasets. Note that, as a rule of
  thumb, you should use at least 10-100 times more features than visual words.
  Pre-trained trees can be downloaded from <https://demuc.de/colmap/>.
  This is useful if you want to build a custom tree with a different trade-off
  in terms of precision/recall vs. speed.
* `vocab_tree_retriever`: Perform vocabulary tree based image retrieval.
* `rotation_averager`: Run standalone rotation averaging on the view graph.
  Estimates global camera rotations from pairwise relative rotations.
* `view_graph_calibrator`: Calibrate camera intrinsics using the view graph.
  Estimates focal lengths and other intrinsic parameters from pairwise
  geometric relations. Should be run before `global_mapper`, if no good
  prior camera intrinsics are known, since the global mapper
  depends on reasonably good focal length priors to perform well.
* `single_view_calibrator`: Calibrate camera intrinsics from single images with a
  learned model (AnyCalib), replacing e.g. EXIF-based initialization. Run
  after `feature_extractor` and before matching and mapping, or enable
  `--single_view_calibration` in `automatic_reconstructor`. Supports
  `--image_list_path` to calibrate a subset of the database images. Each
  camera keeps its existing model unless `--SingleViewCalibration.camera_model`
  explicitly converts all cameras to the given model.

## Visualization[#](#visualization "Link to this heading")

If you want to quickly visualize the outputs of the sparse or dense
reconstruction pipelines, COLMAP offers you the following possibilities:

* The sparse point cloud obtained with the `mapper` can be visualized via the
  COLMAP GUI by importing the model files: choose `File > Import Model`
  and select the folder containing the sparse model files (`cameras.txt`,
  `images.txt`, `points3D.txt`, etc.).
* The dense point cloud obtained with the `stereo_fusion` can be visualized
  via the COLMAP GUI by importing `fused.ply`: choose
  `File > Import Model from...` and then select the file `fused.ply`.
* The dense mesh model `meshed-*.ply` obtained with the `poisson_mesher` or
  the `delaunay_mesher` can currently not be visualized with COLMAP, instead
  you can use an external viewer, such as Meshlab. Use the `mesh_simplifier`
  command to reduce the mesh size for faster visualization or downstream
  processing. Use the `mesh_texturer` command to produce a textured mesh
  with a texture atlas that can be visualized in Meshlab or other 3D viewers.

<a id="https-colmap-github-io-cameras-html"></a>

## Source: https://colmap.github.io/cameras.html

# Camera Models[#](#camera-models "Link to this heading")

COLMAP implements different camera models of varying complexity. If no intrinsic
parameters are known a priori, it is generally best to use the simplest camera
model that is complex enough to model the distortion effects:

* `SIMPLE_PINHOLE`, `PINHOLE`: Use these camera models, if your images are
  undistorted a priori. These use one and two focal length parameters,
  respectively. Note that even in the case of undistorted images, COLMAP could
  try to improve the intrinsics with a more complex camera model.
* `SIMPLE_RADIAL`, `RADIAL`: This should be the camera model of choice, if the
  intrinsics are unknown and every image has a different camera calibration,
  e.g., in the case of Internet photos. Both models are simplified versions of
  the `OPENCV` model only modeling radial distortion effects with one and two
  parameters, respectively.
* `OPENCV`, `FULL_OPENCV`: Use these camera models, if you know the calibration
  parameters a priori. You can also try to let COLMAP estimate the parameters,
  if you share the intrinsics for multiple images. Note that the automatic
  estimation of parameters will most likely fail, if every image has a separate
  set of intrinsic parameters.
* `SIMPLE_RADIAL_FISHEYE`, `RADIAL_FISHEYE`, `OPENCV_FISHEYE`, `FOV`,
  `THIN_PRISM_FISHEYE`, `RAD_TAN_THIN_PRISM_FISHEYE`: Use these camera models
  for fisheye lenses and note that all other models are not really capable of
  modeling the distortion effects of fisheye lenses. The `FOV` model is used by
  Google Project Tango (make sure to not initialize `omega` to zero).
* `SIMPLE_FISHEYE`, `FISHEYE`: Use these camera models for fisheye
  lenses with equidistant projection where distortion can be ignored
  or has been pre-corrected. These models use the equidistant projection
  (theta = atan(r)) without any distortion parameters. `SIMPLE_FISHEYE`
  has a single focal length (f), while `FISHEYE` has two (fx, fy).
* `SIMPLE_DIVISION`, `DIVISION`: Use these camera models, if you know the
  calibration parameters a priori. Similar to `SIMPLE_RADIAL` and `RADIAL`
  models, they can model simple radial distortion effects. The two models
  have first-order local equivalence for small distortions.
* `EUCM`: Use this camera model for wide-angle fisheye cameras and catadioptric
  systems. It represents radial distortion using two
  parameters in addition to the standard pinhole parameters.
* `SKEWED_PINHOLE`: Use this camera model, if your images are undistorted a
  priori but the pixel axes are not orthogonal. It extends the `PINHOLE`
  model by a skew parameter `s` (in pixels), giving the most general linear
  calibration matrix. Typical sources are cameras synthesized from other
  sensor models, e.g. perspective approximations of pushbroom satellite
  imagery.

You can inspect the estimated intrinsic parameters by double-clicking specific
images in the model viewer or by exporting the model and opening the
`cameras.txt` file.

## Projection[#](#projection "Link to this heading")

All perspective camera models map a 3D point in the camera coordinate system to
a 2D pixel coordinate in three steps: perspective division, distortion, and the
intrinsic transform (focal length and principal point). COLMAP uses a
corner-based pixel convention, in which the center of the top-left pixel is at
`(0.5, 0.5)` (see [Database Format](database.html)).

Taking `SIMPLE_RADIAL` (parameter list `f, cx, cy, k`) as a worked example, a
point \((X, Y, Z)\) in the camera frame, which looks down the positive
\(Z\) axis, is projected as follows:

1. Perspective division onto the normalized image plane:

   \[u = X / Z, \qquad v = Y / Z\]
2. Radial distortion with \(r^2 = u^2 + v^2\):

   \[u' = u \, (1 + k \, r^2), \qquad v' = v \, (1 + k \, r^2)\]
3. Focal length and principal point, giving the pixel coordinate:

   \[x = f \, u' + c\_x, \qquad y = f \, v' + c\_y\]

The inverse mapping (pixel to normalized camera ray) subtracts the principal
point, divides by the focal length, and then removes the distortion iteratively.

All other perspective models share this three-step structure and differ only in
the number of focal length parameters (a single shared `f` or separate `fx`,
`fy`) and in the distortion function, e.g. `RADIAL` adds a second radial term
`k2` and `OPENCV` adds tangential terms `p1, p2`. The fisheye models
instead replace the perspective division with an equidistant projection. The
`SKEWED_PINHOLE` model has no distortion step but adds a skew term to the
intrinsic transform, \(x = f\_x \, u + s \, v + c\_x\). The exact parameter
list of every model is given by its `params_info` string and defined in the
camera models header:
[colmap/colmap](https://github.com/colmap/colmap/blob/main/src/colmap/sensor/models.h)

## Configuration[#](#configuration "Link to this heading")

To achieve optimal reconstruction results, you might have to try different
camera models for your problem. Generally, when the reconstruction fails and the
estimated focal length values / distortion coefficients are grossly wrong, it is
a sign of using a too complex camera model. Contrary, if COLMAP uses many
iterative local and global bundle adjustments, it is a sign of using a too
simple camera model that is not able to fully model the distortion effects.

You can also share intrinsics between multiple
images to obtain more reliable results
(see [Share intrinsic camera parameters](faq.html#faq-share-intrinsics)) or you can
fix the intrinsic parameters during the reconstruction
(see [Fix intrinsic camera parameters](faq.html#faq-fix-intrinsics)).

<a id="https-colmap-github-io-format-html"></a>

## Source: https://colmap.github.io/format.html

# Output Format[#](#output-format "Link to this heading")

## Binary File Format[#](#binary-file-format "Link to this heading")

Note that all binary data is stored using little endian byte ordering. All x86
processors are little endian and thus no special care has to be taken when
reading COLMAP binary data on most platforms. The data can be most conveniently
parsed using the C++ reconstruction API under `src/colmap/scene/reconstruction_io.h`
or using the Python API provided by pycolmap.

## Indices and Identifiers[#](#indices-and-identifiers "Link to this heading")

Any variable name ending with `*_idx` should be considered as an ordered,
contiguous zero-based index. In general, any variable name ending with `*_id`
should be considered as an unordered, non-contiguous identifier.

For example, the unique identifiers of cameras (`CAMERA_ID`), images
(`IMAGE_ID`), and 3D points (`POINT3D_ID`) are unordered and are most likely not
contiguous. This also means that the maximum `POINT3D_ID` does not necessarily
correspond to the number 3D points, since some `POINT3D_ID`’s are missing due to
filtering during the reconstruction, etc.

## Sparse Reconstruction[#](#sparse-reconstruction "Link to this heading")

By default, COLMAP uses a binary file format (machine-readable, fast) for
storing sparse models. In addition, COLMAP provides the option to store the
sparse models as text files (human-readable, slow). In both cases, the
information is split into multiples files for the information about `rigs`,
`cameras`, `frames`, `images`, and `points`. Any directory containing these
files constitutes a sparse model. The binary files have the file extension
`.bin` and the text files the file extension `.txt`. Note that when loading a
model from a directory which contains both binary and text files, COLMAP prefers
the binary format.

Note that older versions of COLMAP had no rig support and thus the `rigs` and
`frames` files may be missing. The reconstruction I/O routines in COLMAP are
fully backwards compatible in that models without these files can be read and
trivial rigs and frames will be automatically initialized. Furthermore, newer
output reconstructions’ `cameras` and `images` files are fully compatible with
old outputs.

To export the currently selected model in the GUI, choose `File > Export
model`. To export all reconstructed models in the current dataset, choose
`File > Export all`. The selected folder then contains the model files, and
for convenience, the current project configuration for importing the model to
COLMAP. To import the exported models, e.g., for visualization or to resume the
reconstruction, choose `File > Import model` and select the folder containing
the `rigs`, `cameras`, `frames`, `images`, and `points3D` files.

To convert between the binary and text format in the GUI, you can load the model
using `File > Import model` and then export the model in the desired output
format using `File > Export model` (binary) or `File > Export model as text`
(text). In addition, you can export sparse models to other formats, such as
VisualSfM’s NVM, Bundler files, PLY, VRML, etc., using `File > Export as...`.
To convert between various formats from the CLI, use the `model_converter`
executable.

The sparse reconstructions can be conveniently read using pycolmap in Python.

### Text Format[#](#text-format "Link to this heading")

COLMAP exports the following text files for every reconstructed model:
`rigs.txt`, `cameras.txt`, `frames.txt`, `images.txt`, and `points3D.txt`.
Comments start with a leading “#” character and are ignored. The first comment
lines briefly describe the format of the text files, as described in more
detailed on this page.

#### rigs.txt[#](#rigs-txt "Link to this heading")

This file contains the configured rigs and sensors, e.g.:

```
# Rig calib list with one line of data per calib:
#   RIG_ID, NUM_SENSORS, REF_SENSOR_TYPE, REF_SENSOR_ID, SENSORS[] as (SENSOR_TYPE, SENSOR_ID, HAS_POSE, [QW, QX, QY, QZ, TX, TY, TZ])
# Number of rigs: 1
1 2 CAMERA 1 CAMERA 2 1 -0.9999701516465348 -0.0011120266840749639 -0.0075347911527510894 0.0012985125893421306 -0.19316906391350164 0.00085222218993398979 0.0070758955539026785
2 1 CAMERA 3
```

Here, the dataset contains two rigs: the first rig has two cameras and the second
one has 1 camera.

#### cameras.txt[#](#cameras-txt "Link to this heading")

This file contains the intrinsic parameters of all reconstructed cameras in the
dataset using one line per camera, e.g.:

```
# Camera list with one line of data per camera:
#   CAMERA_ID, MODEL, WIDTH, HEIGHT, PARAMS[]
# Number of cameras: 3
1 SIMPLE_PINHOLE 3072 2304 2559.81 1536 1152
2 PINHOLE 3072 2304 2560.56 2560.56 1536 1152
3 SIMPLE_RADIAL 3072 2304 2559.69 1536 1152 -0.0218531
```

Here, the dataset contains 3 cameras based on different distortion models
with the same sensor dimensions (width: 3072, height: 2304). The length of
parameters is variable and depends on the camera model. For the first camera,
there are 3 parameters with a single focal length of 2559.81 pixels and a
principal point at pixel location `(1536, 1152)`. The intrinsic parameters of a
camera can be shared by multiple images, which refer to cameras using the unique
identifier `CAMERA_ID`.

#### frames.txt[#](#frames-txt "Link to this heading")

This file contains the frames, where a frame defines a specific
instance of a rig with all or a subset of sensors exposed at the same time, e.g.:

```
# Frame list with one line of data per frame:
#   FRAME_ID, RIG_ID, RIG_FROM_WORLD[QW, QX, QY, QZ, TX, TY, TZ], NUM_DATA_IDS, DATA_IDS[] as (SENSOR_TYPE, SENSOR_ID, DATA_ID)
# Number of frames: 151
1 1 0.99801363919752195 0.040985139360073107 0.041890917712361225 -0.023111584553400576 -5.2666546897987896 -0.17120007823690631 0.12300519697527648 2 CAMERA 1 1 CAMERA 2 2
2 2 0.99816472047267968 0.037605501383281774 0.043101511724657163 -0.019881568259519072 -5.1956060695789192 -0.20794508616745555 0.14967533910764824 1 CAMERA 3 3
```

Here, the dataset contains two frames, where frame 1 is an instance of rig 1 and
frame 2 an instance of rig 2.

#### images.txt[#](#images-txt "Link to this heading")

This file contains the pose and keypoints of all reconstructed images in the
dataset using two lines per image, e.g.:

```
# Image list with two lines of data per image:
#   IMAGE_ID, QW, QX, QY, QZ, TX, TY, TZ, CAMERA_ID, NAME
#   POINTS2D[] as (X, Y, POINT3D_ID)
# Number of images: 2, mean observations per image: 2
1 0.851773 0.0165051 0.503764 -0.142941 -0.737434 1.02973 3.74354 1 P1180141.JPG
2362.39 248.498 58396 1784.7 268.254 59027 1784.7 268.254 -1
2 0.851773 0.0165051 0.503764 -0.142941 -0.737434 1.02973 3.74354 1 P1180142.JPG
1190.83 663.957 23056 1258.77 640.354 59070
```

Here, the first two lines define the information of the first image, and so on.
The reconstructed pose of an image is specified as the projection from world to
the camera coordinate system of an image using a quaternion `(QW, QX, QY, QZ)`
and a translation vector `(TX, TY, TZ)`. The quaternion is defined using the
Hamilton convention, which is, for example, also used by the Eigen library. The
coordinates of the projection/camera center are given by `-R^t * T`, where
`R^t` is the inverse/transpose of the 3x3 rotation matrix composed from the
quaternion and `T` is the translation vector. The local camera coordinate
system of an image is defined in a way that the X axis points to the right, the
Y axis to the bottom, and the Z axis to the front as seen from the image.

Both images in the example above use the same camera model and share intrinsics
(`CAMERA_ID = 1`). The image name is relative to the selected base image folder
of the project. The first image has 3 keypoints and the second image has 2
keypoints, while the location of the keypoints is specified in pixel
coordinates. Both images observe 2 3D points and note that the last keypoint of
the first image does not observe a 3D point in the reconstruction as the 3D
point identifier is -1.

#### points3D.txt[#](#points3d-txt "Link to this heading")

This file contains the information of all reconstructed 3D points in the
dataset using one line per point, e.g.:

```
# 3D point list with one line of data per point:
#   POINT3D_ID, X, Y, Z, R, G, B, ERROR, TRACK[] as (IMAGE_ID, POINT2D_IDX)
# Number of points: 3, mean track length: 3.3334
63390 1.67241 0.292931 0.609726 115 121 122 1.33927 16 6542 15 7345 6 6714 14 7227
63376 2.01848 0.108877 -0.0260841 102 209 250 1.73449 16 6519 15 7322 14 7212 8 3991
63371 1.71102 0.28566 0.53475 245 251 249 0.612829 118 4140 117 4473
```

Here, there are three reconstructed 3D points, where `POINT2D_IDX` defines the
zero-based index of the keypoint in the `images.txt` file. The error is given in
pixels of reprojection error and is only updated after global bundle adjustment.

## Dense Reconstruction[#](#dense-reconstruction "Link to this heading")

COLMAP uses the following workspace folder structure:

```
+── images
│   +── image1.jpg
│   +── image2.jpg
│   +── ...
+── sparse
│   +── cameras.txt
│   +── images.txt
│   +── points3D.txt
+── stereo
│   +── consistency_graphs
│   │   +── image1.jpg.photometric.bin
│   │   +── image2.jpg.photometric.bin
│   │   +── ...
│   +── depth_maps
│   │   +── image1.jpg.photometric.bin
│   │   +── image2.jpg.photometric.bin
│   │   +── ...
│   +── normal_maps
│   │   +── image1.jpg.photometric.bin
│   │   +── image2.jpg.photometric.bin
│   │   +── ...
│   +── patch-match.cfg
│   +── fusion.cfg
+── fused.ply
+── meshed-poisson.ply
+── meshed-delaunay.ply
+── textured
│   +── mesh.ply
│   +── texture.png
+── run-colmap-geometric.sh
+── run-colmap-photometric.sh
```

Here, the `images` folder contains the undistorted images, the `sparse` folder
contains the sparse reconstruction with undistorted cameras, the `stereo` folder
contains the stereo reconstruction results, `fused.ply`, `meshed-poisson.ply`,
and `meshed-delaunay.ply` are the results of the fusion and meshing procedure,
the `textured` folder contains the textured mesh (`mesh.ply` with per-face UV
coordinates and `texture.png` with the texture atlas) produced by
`mesh_texturer`, and `run-colmap-geometric.sh` and
`run-colmap-photometric.sh` contain example command-line usage to perform the
dense reconstruction.

### Depth and Normal Maps[#](#depth-and-normal-maps "Link to this heading")

The depth maps are stored as mixed text and binary files. The text header
defines the dimensions of the image in the format `width&height&channels&`
followed by row-major `float32` binary data. For depth maps `channels=1` and
for normal maps `channels=3`. The depth and normal maps can be conveniently
read with Python using pycolmap.

### Consistency Graphs[#](#consistency-graphs "Link to this heading")

The consistency graph defines, for all pixels in an image, the source images a
pixel is consistent with. The graph is stored as a mixed text and binary file,
while the text part is equivalent to the depth and normal maps and the binary
part is a continuous list of `int32` values in the format
`<row><col><N><image_idx1>...<image_idxN>`. Here, `(row, col)` defines the
location of the pixel in the image followed by a list of `N` image indices.
The indices are specified w.r.t. the ordering in the `images.txt` file.

<a id="installed-api-introspected"></a>

## Installed Package API & Signatures (Introspected)

**Installed Version:** `4.2.1`  
**Local Package Path:** `C:\Users\emilb\Documents\GitHub\RayLabel\.pixi\envs\default\Lib\site-packages\pycolmap`

<a id="introspect-pycolmap"></a>
### `pycolmap`

```python
pycolmap: Initialize self.  See help(type(self)) for accurate signature.
```

<a id="introspect-pycolmap-reconstruction"></a>
### `pycolmap.Reconstruction`

```python
pycolmap.Reconstruction: __init__(*args, **kwargs)
```

**Key Attributes & Methods:**

- `add_camera`
- `add_camera_with_trivial_rig`
- `add_frame`
- `add_image`
- `add_image_with_trivial_frame`
- `add_observation`
- `add_point3D`
- `add_point3D_with_id`
- `add_rig`
- `camera`
- `cameras`
- `compute_bounding_box`
- `compute_centroid`
- `compute_mean_observations_per_reg_image`
- `compute_mean_reprojection_error`
- `compute_mean_track_length`
- `compute_num_observations`
- `create_image_dirs`
- `crop`
- `delete_all_points2D_and_points3D`


<a id="introspect-pycolmap-camera"></a>
### `pycolmap.Camera`

```python
pycolmap.Camera: __init__(*args, **kwargs)
```

**Key Attributes & Methods:**

- `calibration_matrix`
- `cam_from_img`
- `cam_from_img_threshold`
- `cam_ray_from_img`
- `camera_id`
- `create`
- `create_from_model_id`
- `create_from_model_name`
- `extra_params_idxs`
- `focal_length`
- `focal_length_idxs`
- `focal_length_x`
- `focal_length_y`
- `has_bogus_params`
- `has_prior_focal_length(bool, default: False)`
- `height`
- `img_from_cam`
- `is_perspective`
- `is_perspective_fisheye`
- `is_perspective_pinhole`


<a id="introspect-pycolmap-image"></a>
### `pycolmap.Image`

```python
pycolmap.Image: __init__(*args, **kwargs)
```

**Key Attributes & Methods:**

- `cam_from_world`
- `camera`
- `camera_id`
- `data_id`
- `frame`
- `frame_id`
- `get_observation_point2D_idxs`
- `get_observation_points2D`
- `has_camera_id`
- `has_camera_ptr`
- `has_frame_id`
- `has_frame_ptr`
- `has_point3D`
- `has_pose`
- `image_id`
- `is_ref_in_frame`
- `mergedict`
- `name`
- `num_points2D`
- `num_points3D`


<a id="introspect-pycolmap-rigid3d"></a>
### `pycolmap.Rigid3d`

```python
pycolmap.Rigid3d: __init__(*args, **kwargs)
```

**Key Attributes & Methods:**

- `adjoint`
- `adjoint_inverse`
- `interpolate`
- `inverse`
- `matrix`
- `mergedict`
- `params(ndarray, default: [0. 0. 0. 1. 0. 0. 0.])`
- `rotation(Rotation3d, default: Rotation3d(xyzw=[0, 0, 0, 1]))`
- `summary`
- `tgt_origin_in_src`
- `todict`
- `translation(ndarray, default: [0. 0. 0.])`


<a id="introspect-pycolmap-cameramodelid"></a>
### `pycolmap.CameraModelId`

```python
pycolmap.CameraModelId: __init__(*args, **kwargs)
```

Members:

  INVALID

  SIMPLE_PINHOLE

  PINHOLE

**Key Attributes & Methods:**

- `DIVISION`
- `EQUIRECTANGULAR`
- `EUCM`
- `FISHEYE`
- `FOV`
- `FULL_OPENCV`
- `INVALID`
- `OPENCV`
- `OPENCV_FISHEYE`
- `PINHOLE`
- `RADIAL`
- `RADIAL_FISHEYE`
- `RAD_TAN_THIN_PRISM_FISHEYE`
- `SIMPLE_DIVISION`
- `SIMPLE_FISHEYE`
- `SIMPLE_PINHOLE`
- `SIMPLE_RADIAL`
- `SIMPLE_RADIAL_FISHEYE`
- `THIN_PRISM_FISHEYE`
- `name`

