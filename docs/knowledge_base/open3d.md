# open3d — local API reference


<a id="cs-release-python-api-open3d-t-geometry-raycastingscene-html"></a>

## Source: https://www.open3d.org/docs/release/python_api/open3d.t.geometry.RaycastingScene.html

# open3d.t.geometry.RaycastingScene[#](#open3d-t-geometry-raycastingscene "Permalink to this heading")

*class* open3d.t.geometry.RaycastingScene[#](#open3d.t.geometry.RaycastingScene "Permalink to this definition")
:   A scene class with basic ray casting and closest point queries.

    The RaycastingScene allows to compute ray intersections with triangle meshes
    or compute the closest point on the surface of a mesh with respect to one
    or more query points.
    It builds an internal acceleration structure to speed up those queries.

    This class supports the CPU device and SYCL GPU device.

    The following shows how to create a scene and compute ray intersections:

    ```
    import open3d as o3d
    import matplotlib.pyplot as plt

    cube = o3d.t.geometry.TriangleMesh.from_legacy(
                                        o3d.geometry.TriangleMesh.create_box())

    # Create scene and add the cube mesh
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(cube)

    # Rays are 6D vectors with origin and ray direction.
    # Here we use a helper function to create rays for a pinhole camera.
    rays = scene.create_rays_pinhole(fov_deg=60,
                                     center=[0.5,0.5,0.5],
                                     eye=[-1,-1,-1],
                                     up=[0,0,1],
                                     width_px=320,
                                     height_px=240)

    # Compute the ray intersections.
    ans = scene.cast_rays(rays)

    # Visualize the hit distance (depth)
    plt.imshow(ans['t_hit'].numpy())
    ```

    \_\_init\_\_(*self: open3d.t.geometry.RaycastingScene*, *nthreads: int = 0*, *device: open3d.core.Device = CPU:0*) → None[#](#open3d.t.geometry.RaycastingScene.__init__ "Permalink to this definition")
    :   Create a RaycastingScene.

        Parameters:
        :   * **nthreads** (*int*) â The number of threads to use for building the scene. Set to 0 for automatic.
            * **device** ([*open3d.core.Device*](open3d.core.Device.html#open3d.core.Device "open3d.core.Device")) â The device to use. Currently CPU and SYCL devices are supported.

    add\_triangles(*\*args*, *\*\*kwargs*)[#](#open3d.t.geometry.RaycastingScene.add_triangles "Permalink to this definition")
    :   Overloaded function.

        1. add\_triangles(self: open3d.t.geometry.RaycastingScene, vertex\_positions: open3d.core.Tensor, triangle\_indices: open3d.core.Tensor) -> int

        Add a triangle mesh to the scene.

        Parameters:
        :   * **vertices** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â Vertices as Tensor of dim {N,3} and dtype
              Float32.
            * **triangles** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â Triangles as Tensor of dim {M,3} and dtype
              UInt32.

        Returns:
        :   The geometry ID of the added mesh.

        2. add\_triangles(self: open3d.t.geometry.RaycastingScene, mesh: open3d.t.geometry.TriangleMesh) -> int

        Add a triangle mesh to the scene.

        Parameters:
        :   **mesh** ([*open3d.t.geometry.TriangleMesh*](open3d.t.geometry.TriangleMesh.html#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")) â A triangle mesh.

        Returns:
        :   The geometry ID of the added mesh.

    cast\_rays(*self: [open3d.t.geometry.RaycastingScene](#open3d.t.geometry.RaycastingScene "open3d.t.geometry.RaycastingScene")*, *rays: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *nthreads: int = 0*) → dict[str, [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")][#](#open3d.t.geometry.RaycastingScene.cast_rays "Permalink to this definition")
    :   Computes the first intersection of the rays with the scene.

        Parameters:
        :   * **rays** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A tensor with >=2 dims, shape {.., 6}, and Dtype
              Float32 describing the rays.
              {..} can be any number of dimensions, e.g., to organize rays for
              creating an image the shape can be {height, width, 6}. The last
              dimension must be 6 and has the format [ox, oy, oz, dx, dy, dz]
              with [ox,oy,oz] as the origin and [dx,dy,dz] as the direction. It is
              not necessary to normalize the direction but the returned hit distance
              uses the length of the direction vector as unit.
            * **nthreads** (*int*) â The number of threads to use. Set to 0 for automatic.

        Returns:
        :   A dictionary which contains the following keys

            t\_hit
            :   A tensor with the distance to the first hit. The shape is {..}. If there
                is no intersection the hit distance is *inf*.

            geometry\_ids
            :   A tensor with the geometry IDs. The shape is {..}. If there
                is no intersection the ID is *INVALID\_ID*.

            primitive\_ids
            :   A tensor with the primitive IDs, which corresponds to the triangle
                index. The shape is {..}. If there is no intersection the ID is
                *INVALID\_ID*.

            primitive\_uvs
            :   A tensor with the barycentric coordinates of the hit points within the
                hit triangles. The shape is {.., 2}.

            primitive\_normals
            :   A tensor with the normals of the hit triangles. The shape is {.., 3}.

    compute\_closest\_points(*self: [open3d.t.geometry.RaycastingScene](#open3d.t.geometry.RaycastingScene "open3d.t.geometry.RaycastingScene")*, *query\_points: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *nthreads: int = 0*) → dict[str, [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")][#](#open3d.t.geometry.RaycastingScene.compute_closest_points "Permalink to this definition")
    :   Computes the closest points on the surfaces of the scene.

        Parameters:
        :   * **query\_points** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A tensor with >=2 dims, shape {.., 3},
              and Dtype Float32 describing the query points.
              {..} can be any number of dimensions, e.g., to organize the query\_point
              to create a 3D grid the shape can be {depth, height, width, 3}.
              The last dimension must be 3 and has the format [x, y, z].
            * **nthreads** (*int*) â The number of threads to use. Set to 0 for automatic.

        Returns:
        :   The returned dictionary contains

            points
            :   A tensor with the closest surface points. The shape is {..}.

            geometry\_ids
            :   A tensor with the geometry IDs. The shape is {..}.

            primitive\_ids
            :   A tensor with the primitive IDs, which corresponds to the triangle
                index. The shape is {..}.

            primitive\_uvs
            :   A tensor with the barycentric coordinates of the closest points within
                the triangles. The shape is {.., 2}.

            primitive\_normals
            :   A tensor with the normals of the closest triangle . The shape is
                {.., 3}.

    compute\_distance(*self: [open3d.t.geometry.RaycastingScene](#open3d.t.geometry.RaycastingScene "open3d.t.geometry.RaycastingScene")*, *query\_points: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *nthreads: int = 0*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.RaycastingScene.compute_distance "Permalink to this definition")
    :   Computes the distance to the surface of the scene.

        Parameters:
        :   * **query\_points** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A tensor with >=2 dims, shape {.., 3},
              and Dtype Float32 describing the query points.
              {..} can be any number of dimensions, e.g., to organize the
              query points to create a 3D grid the shape can be
              {depth, height, width, 3}.
              The last dimension must be 3 and has the format [x, y, z].
            * **nthreads** (*int*) â The number of threads to use. Set to 0 for automatic.

        Returns:
        :   A tensor with the distances to the surface. The shape is {..}.

    compute\_occupancy(*self: [open3d.t.geometry.RaycastingScene](#open3d.t.geometry.RaycastingScene "open3d.t.geometry.RaycastingScene")*, *query\_points: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *nthreads: int = 0*, *nsamples: int = 1*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.RaycastingScene.compute_occupancy "Permalink to this definition")
    :   Computes the occupancy at the query point positions.

        This function computes whether the query points are inside or outside.
        The function assumes that all meshes are watertight and that there are
        no intersections between meshes, i.e., inside and outside must be well
        defined. The function determines if a point is inside by counting the
        intersections of a rays starting at the query points.

        Parameters:
        :   * **query\_points** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A tensor with >=2 dims, shape {.., 3},
              and Dtype Float32 describing the query points.
              {..} can be any number of dimensions, e.g., to organize the
              query points to create a 3D grid the shape can be
              {depth, height, width, 3}.
              The last dimension must be 3 and has the format [x, y, z].
            * **nthreads** (*int*) â The number of threads to use. Set to 0 for automatic.
            * **nsamples** (*int*) â The number of rays used for determining the inside.
              This must be an odd number. The default is 1. Use a higher value if you
              notice errors in the occupancy values. Errors can occur when rays hit
              exactly an edge or vertex in the scene.

        Returns:
        :   A tensor with the occupancy values. The shape is {..}. Values are either 0
            or 1. A point is occupied or inside if the value is 1.

    compute\_signed\_distance(*self: [open3d.t.geometry.RaycastingScene](#open3d.t.geometry.RaycastingScene "open3d.t.geometry.RaycastingScene")*, *query\_points: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *nthreads: int = 0*, *nsamples: int = 1*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.RaycastingScene.compute_signed_distance "Permalink to this definition")
    :   Computes the signed distance to the surface of the scene.

        This function computes the signed distance to the meshes in the scene.
        The function assumes that all meshes are watertight and that there are
        no intersections between meshes, i.e., inside and outside must be well
        defined. The function determines the sign of the distance by counting
        the intersections of a rays starting at the query points.

        Parameters:
        :   * **query\_points** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A tensor with >=2 dims, shape {.., 3},
              and Dtype Float32 describing the query\_points.
              {..} can be any number of dimensions, e.g., to organize the
              query points to create a 3D grid the shape can be
              {depth, height, width, 3}.
              The last dimension must be 3 and has the format [x, y, z].
            * **nthreads** (*int*) â The number of threads to use. Set to 0 for automatic.
            * **nsamples** (*int*) â The number of rays used for determining the inside.
              This must be an odd number. The default is 1. Use a higher value if you
              notice sign flipping, which can occur when rays hit exactly an edge or
              vertex in the scene.

        Returns:
        :   A tensor with the signed distances to the surface. The shape is {..}.
            Negative distances mean a point is inside a closed surface.

    count\_intersections(*self: [open3d.t.geometry.RaycastingScene](#open3d.t.geometry.RaycastingScene "open3d.t.geometry.RaycastingScene")*, *rays: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *nthreads: int = 0*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.RaycastingScene.count_intersections "Permalink to this definition")
    :   Computes the number of intersection of the rays with the scene.

        Parameters:
        :   * **rays** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A tensor with >=2 dims, shape {.., 6}, and Dtype
              Float32 describing the rays.
              {..} can be any number of dimensions, e.g., to organize rays for
              creating an image the shape can be {height, width, 6}.
              The last dimension must be 6 and has the format [ox, oy, oz, dx, dy, dz]
              with [ox,oy,oz] as the origin and [dx,dy,dz] as the direction. It is not
              necessary to normalize the direction.
            * **nthreads** (*int*) â The number of threads to use. Set to 0 for automatic.

        Returns:
        :   A tensor with the number of intersections. The shape is {..}.

    *static* create\_rays\_pinhole(*\*args*, *\*\*kwargs*)[#](#open3d.t.geometry.RaycastingScene.create_rays_pinhole "Permalink to this definition")
    :   Overloaded function.

        1. create\_rays\_pinhole(intrinsic\_matrix: open3d.core.Tensor, extrinsic\_matrix: open3d.core.Tensor, width\_px: int, height\_px: int) -> open3d.core.Tensor

        Creates rays for the given camera parameters.

        Parameters:
        :   * **intrinsic\_matrix** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â The upper triangular intrinsic matrix
              with shape {3,3}.
            * **extrinsic\_matrix** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â The 4x4 world to camera SE(3)
              transformation matrix.
            * **width\_px** (*int*) â The width of the image in pixels.
            * **height\_px** (*int*) â The height of the image in pixels.

        Returns:
        :   A tensor of shape {height\_px, width\_px, 6} with the rays.

        2. create\_rays\_pinhole(fov\_deg: float, center: open3d.core.Tensor, eye: open3d.core.Tensor, up: open3d.core.Tensor, width\_px: int, height\_px: int) -> open3d.core.Tensor

        Creates rays for the given camera parameters.

        Parameters:
        :   * **fov\_deg** (*float*) â The horizontal field of view in degree.
            * **center** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â The point the camera is looking at with shape
              {3}.
            * **eye** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â The position of the camera with shape {3}.
            * **up** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â The up-vector with shape {3}.
            * **width\_px** (*int*) â The width of the image in pixels.
            * **height\_px** (*int*) â The height of the image in pixels.

        Returns:
        :   A tensor of shape {height\_px, width\_px, 6} with the rays.

    list\_intersections(*self: [open3d.t.geometry.RaycastingScene](#open3d.t.geometry.RaycastingScene "open3d.t.geometry.RaycastingScene")*, *rays: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *nthreads: int = 0*) → dict[str, [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")][#](#open3d.t.geometry.RaycastingScene.list_intersections "Permalink to this definition")
    :   Lists the intersections of the rays with the scene:

        ```
        import open3d as o3d
        import numpy as np

        # Create scene and add the monkey model.
        scene = o3d.t.geometry.RaycastingScene()
        d = o3d.data.MonkeyModel()
        mesh = o3d.t.io.read_triangle_mesh(d.path)
        mesh_id = scene.add_triangles(mesh)

        # Create a grid of rays covering the bounding box
        bb_min = mesh.vertex['positions'].min(dim=0).numpy()
        bb_max = mesh.vertex['positions'].max(dim=0).numpy()
        x,y = np.linspace(bb_min, bb_max, num=10)[:,:2].T
        xv, yv = np.meshgrid(x,y)
        orig = np.stack([xv, yv, np.full_like(xv, bb_min[2]-1)], axis=-1).reshape(-1,3)
        dest = orig + np.full(orig.shape, (0,0,2+bb_max[2]-bb_min[2]),dtype=np.float32)
        rays = np.concatenate([orig, dest-orig], axis=-1).astype(np.float32)

        # Compute the ray intersections.
        lx = scene.list_intersections(rays)
        lx = {k:v.numpy() for k,v in lx.items()}

        # Calculate intersection coordinates using the primitive uvs and the mesh
        v = mesh.vertex['positions'].numpy()
        t = mesh.triangle['indices'].numpy()
        tidx = lx['primitive_ids']
        uv = lx['primitive_uvs']
        w = 1 - np.sum(uv, axis=1)
        c = \
        v[t[tidx, 1].flatten(), :] * uv[:, 0][:, None] + \
        v[t[tidx, 2].flatten(), :] * uv[:, 1][:, None] + \
        v[t[tidx, 0].flatten(), :] * w[:, None]

        # Calculate intersection coordinates using ray_ids
        c = rays[lx['ray_ids']][:,:3] + rays[lx['ray_ids']][:,3:]*lx['t_hit'][...,None]

        # Visualize the rays and intersections.
        lines = o3d.t.geometry.LineSet()
        lines.point.positions = np.hstack([orig,dest]).reshape(-1,3)
        lines.line.indices = np.arange(lines.point.positions.shape[0]).reshape(-1,2)
        lines.line.colors = np.full((lines.line.indices.shape[0],3), (1,0,0))
        x = o3d.t.geometry.PointCloud(positions=c)
        o3d.visualization.draw([mesh, lines, x], point_size=8)
        ```

        Parameters:
        :   * **rays** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A tensor with >=2 dims, shape {.., 6}, and Dtype
              Float32 describing the rays; {..} can be any number of dimensions.
              The last dimension must be 6 and has the format [ox, oy, oz, dx, dy, dz]
              with [ox,oy,oz] as the origin and [dx,dy,dz] as the direction. It is not
              necessary to normalize the direction although it should be normalised if
              t\_hit is to be calculated in coordinate units.
            * **nthreads** (*int*) â The number of threads to use. Set to 0 for automatic.

        Returns:
        :   The returned dictionary contains

            ray\_splits
            :   A tensor with ray intersection splits. Can be used to iterate over all intersections for each ray. The shape is {num\_rays + 1}.

            ray\_ids
            :   A tensor with ray IDs. The shape is {num\_intersections}.

            t\_hit
            :   A tensor with the distance to the hit. The shape is {num\_intersections}.

            geometry\_ids
            :   A tensor with the geometry IDs. The shape is {num\_intersections}.

            primitive\_ids
            :   A tensor with the primitive IDs, which corresponds to the triangle
                index. The shape is {num\_intersections}.

            primitive\_uvs
            :   A tensor with the barycentric coordinates of the intersection points within
                the triangles. The shape is {num\_intersections, 2}.

        An example of using ray\_splits:

        ```
        ray_splits: [0, 2, 3, 6, 6, 8] # note that the length of this is num_rays+1
        t_hit: [t1, t2, t3, t4, t5, t6, t7, t8]

        for ray_id, (start, end) in enumerate(zip(ray_splits[:-1], ray_splits[1:])):
            for i,t in enumerate(t_hit[start:end]):
                print(f'ray {ray_id}, intersection {i} at {t}')
        ```

    test\_occlusions(*self: [open3d.t.geometry.RaycastingScene](#open3d.t.geometry.RaycastingScene "open3d.t.geometry.RaycastingScene")*, *rays: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *tnear: float = 0.0*, *tfar: float = inf*, *nthreads: int = 0*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.RaycastingScene.test_occlusions "Permalink to this definition")
    :   Checks if the rays have any intersection with the scene.

        Parameters:
        :   * **rays** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A tensor with >=2 dims, shape {.., 6}, and Dtype
              Float32 describing the rays.
              {..} can be any number of dimensions, e.g., to organize rays for
              creating an image the shape can be {height, width, 6}.
              The last dimension must be 6 and has the format [ox, oy, oz, dx, dy, dz]
              with [ox,oy,oz] as the origin and [dx,dy,dz] as the direction. It is not
              necessary to normalize the direction.
            * **tnear** (*float*) â The tnear offset for the rays. The default is 0.
            * **tfar** (*float*) â The tfar value for the ray. The default is infinity.
            * **nthreads** (*int*) â The number of threads to use. Set to 0 for automatic.

        Returns:
        :   A boolean tensor which indicates if the ray is occluded by the scene (true)
            or not (false).

    INVALID\_ID *= 4294967295*[#](#open3d.t.geometry.RaycastingScene.INVALID_ID "Permalink to this definition")

<a id="-docs-release-python-api-open3d-t-geometry-trianglemesh-html"></a>

## Source: https://www.open3d.org/docs/release/python_api/open3d.t.geometry.TriangleMesh.html

# open3d.t.geometry.TriangleMesh[#](#open3d-t-geometry-trianglemesh "Permalink to this heading")

*class* open3d.t.geometry.TriangleMesh[#](#open3d.t.geometry.TriangleMesh "Permalink to this definition")
:   A triangle mesh contains vertices and triangles. The triangle mesh class stores
    the attribute data in key-value maps. There are two maps: the vertex attributes
    map, and the triangle attribute map.

    The attributes of the triangle mesh have different levels:

    ```
    import open3d as o3d

    device = o3d.core.Device("CPU:0")
    dtype_f = o3d.core.float32
    dtype_i = o3d.core.int32

    # Create an empty triangle mesh
    # Use mesh.vertex to access the vertices' attributes
    # Use mesh.triangle to access the triangles' attributes
    mesh = o3d.t.geometry.TriangleMesh(device)

    # Default attribute: vertex.positions, triangle.indices
    # These attributes is created by default and is required by all triangle
    # meshes. The shape of both must be (N, 3). The device of "positions"
    # determines the device of the triangle mesh.
    mesh.vertex.positions = o3d.core.Tensor([[0, 0, 0],
                                                [0, 0, 1],
                                                [0, 1, 0],
                                                [0, 1, 1]], dtype_f, device)
    mesh.triangle.indices = o3d.core.Tensor([[0, 1, 2],
                                                [0, 2, 3]]], dtype_i, device)

    # Common attributes: vertex.colors  , vertex.normals
    #                    triangle.colors, triangle.normals
    # Common attributes are used in built-in triangle mesh operations. The
    # spellings must be correct. For example, if "normal" is used instead of
    # "normals", some internal operations that expects "normals" will not work.
    # "normals" and "colors" must have shape (N, 3) and must be on the same
    # device as the triangle mesh.
    mesh.vertex.normals = o3d.core.Tensor([[0, 0, 1],
                                              [0, 1, 0],
                                              [1, 0, 0],
                                              [1, 1, 1]], dtype_f, device)
    mesh.vertex.colors = o3d.core.Tensor([[0.0, 0.0, 0.0],
                                             [0.1, 0.1, 0.1],
                                             [0.2, 0.2, 0.2],
                                             [0.3, 0.3, 0.3]], dtype_f, device)
    mesh.triangle.normals = o3d.core.Tensor(...)
    mesh.triangle.colors = o3d.core.Tensor(...)

    # User-defined attributes
    # You can also attach custom attributes. The value tensor must be on the
    # same device as the triangle mesh. The are no restrictions on the shape and
    # dtype, e.g.,
    pcd.vertex.labels = o3d.core.Tensor(...)
    pcd.triangle.features = o3d.core.Tensor(...)
    ```

    \_\_init\_\_(*\*args*, *\*\*kwargs*)[#](#open3d.t.geometry.TriangleMesh.__init__ "Permalink to this definition")
    :   Overloaded function.

        1. \_\_init\_\_(self: open3d.t.geometry.TriangleMesh, device: open3d.core.Device = CPU:0) -> None

        Construct an empty trianglemesh on the provided `device` (default: âCPU:0â).

        2. \_\_init\_\_(self: open3d.t.geometry.TriangleMesh, vertex\_positions: open3d.core.Tensor, triangle\_indices: open3d.core.Tensor) -> None
        3. \_\_init\_\_(self: open3d.t.geometry.TriangleMesh, arg0: open3d.t.geometry.TriangleMesh) -> None

        Copy constructor

    bake\_triangle\_attr\_textures(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *size: int*, *triangle\_attr: set[str]*, *margin: float = 2.0*, *fill: float = 0.0*, *update\_material: bool = True*) → dict[str, [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")][#](#open3d.t.geometry.TriangleMesh.bake_triangle_attr_textures "Permalink to this definition")
    :   Bake triangle attributes into textures.

        This function assumes a triangle attribute with name âtexture\_uvsâ.

        This function always uses the CPU device.

        Parameters:
        :   * **size** (*int*) â The width and height of the texture in pixels. Only square
              textures are supported.
            * **triangle\_attr** (*set*) â The vertex attributes for which textures should be
              generated.
            * **margin** (*float*) â The margin in pixels. The recommended value is 2. The margin
              are additional pixels around the UV islands to avoid discontinuities.
            * **fill** (*float*) â The value used for filling texels outside the UV islands.
            * **update\_material** (*bool*) â If true updates the material of the mesh.
              Baking a vertex attribute with the name âalbedoâ will become the albedo
              texture in the material. Existing textures in the material will be
              overwritten.

        Returns:
        :   A dictionary of tensors that store the baked textures.

        Example

        We generate a texture visualizing the index of the triangle to which the
        texel belongs to:

        ```
        import open3d as o3d
        from matplotlib import pyplot as plt

        box = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
        box = o3d.t.geometry.TriangleMesh.from_legacy(box)
        # Creates a triangle attribute 'albedo' which is the triangle index
        # multiplied by (255//12).
        box.triangle['albedo'] = (255//12)*np.arange(box.triangle.indices.shape[0], dtype=np.uint8)

        # Initialize material and bake the 'albedo' triangle attribute to a
        # texture. The texture will be automatically added to the material of
        # the object.
        box.material.set_default_properties()
        texture_tensors = box.bake_triangle_attr_textures(128, {'albedo'})

        # Shows the textured cube.
        o3d.visualization.draw([box])

        # Plot the tensor with the texture.
        plt.imshow(texture_tensors['albedo'].numpy())
        ```

    bake\_vertex\_attr\_textures(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *size: int*, *vertex\_attr: set[str]*, *margin: float = 2.0*, *fill: float = 0.0*, *update\_material: bool = True*) → dict[str, [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")][#](#open3d.t.geometry.TriangleMesh.bake_vertex_attr_textures "Permalink to this definition")
    :   Bake vertex attributes into textures.

        This function assumes a triangle attribute with name âtexture\_uvsâ.
        Only float type attributes can be baked to textures.

        This function always uses the CPU device.

        Parameters:
        :   * **size** (*int*) â The width and height of the texture in pixels. Only square
              textures are supported.
            * **vertex\_attr** (*set*) â The vertex attributes for which textures should be
              generated.
            * **margin** (*float*) â The margin in pixels. The recommended value is 2. The margin
              are additional pixels around the UV islands to avoid discontinuities.
            * **fill** (*float*) â The value used for filling texels outside the UV islands.
            * **update\_material** (*bool*) â If true updates the material of the mesh.
              Baking a vertex attribute with the name âalbedoâ will become the albedo
              texture in the material. Existing textures in the material will be
              overwritten.

        Returns:
        :   A dictionary of tensors that store the baked textures.

        Example

        We generate a texture storing the xyz coordinates for each texel:

        ```
        import open3d as o3d
        from matplotlib import pyplot as plt

        box = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
        box = o3d.t.geometry.TriangleMesh.from_legacy(box)
        box.vertex['albedo'] = box.vertex.positions

        # Initialize material and bake the 'albedo' vertex attribute to a
        # texture. The texture will be automatically added to the material of
        # the object.
        box.material.set_default_properties()
        texture_tensors = box.bake_vertex_attr_textures(128, {'albedo'})

        # Shows the textured cube.
        o3d.visualization.draw([box])

        # Plot the tensor with the texture.
        plt.imshow(texture_tensors['albedo'].numpy())
        ```

    boolean\_difference(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *mesh: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *tolerance: float = 1e-06*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.boolean_difference "Permalink to this definition")
    :   Computes the mesh that encompasses the volume after subtracting the volume of the second operand.
        Both meshes should be manifold.

        This function always uses the CPU device.

        Parameters:
        :   * **mesh** ([*open3d.t.geometry.TriangleMesh*](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")) â This is the second operand for the
              boolean operation.
            * **tolerance** (*float*) â Threshold which determines when point distances are
              considered to be 0.

        Returns:
        :   The mesh describing the difference volume.

        Example

        This subtracts the sphere from the cube volume:

        ```
        box = o3d.geometry.TriangleMesh.create_box()
        box = o3d.t.geometry.TriangleMesh.from_legacy(box)
        sphere = o3d.geometry.TriangleMesh.create_sphere(0.8)
        sphere = o3d.t.geometry.TriangleMesh.from_legacy(sphere)

        ans = box.boolean_difference(sphere)

        o3d.visualization.draw([{'name': 'difference', 'geometry': ans}])
        ```

    boolean\_intersection(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *mesh: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *tolerance: float = 1e-06*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.boolean_intersection "Permalink to this definition")
    :   Computes the mesh that encompasses the intersection of the volumes of two meshes.
        Both meshes should be manifold.

        This function always uses the CPU device.

        Parameters:
        :   * **mesh** ([*open3d.t.geometry.TriangleMesh*](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")) â This is the second operand for the
              boolean operation.
            * **tolerance** (*float*) â Threshold which determines when point distances are
              considered to be 0.

        Returns:
        :   The mesh describing the intersection volume.

        Example

        This copmutes the intersection of a sphere and a cube:

        ```
        box = o3d.geometry.TriangleMesh.create_box()
        box = o3d.t.geometry.TriangleMesh.from_legacy(box)
        sphere = o3d.geometry.TriangleMesh.create_sphere(0.8)
        sphere = o3d.t.geometry.TriangleMesh.from_legacy(sphere)

        ans = box.boolean_intersection(sphere)

        o3d.visualization.draw([{'name': 'intersection', 'geometry': ans}])
        ```

    boolean\_union(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *mesh: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *tolerance: float = 1e-06*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.boolean_union "Permalink to this definition")
    :   Computes the mesh that encompasses the union of the volumes of two meshes.
        Both meshes should be manifold.

        This function always uses the CPU device.

        Parameters:
        :   * **mesh** ([*open3d.t.geometry.TriangleMesh*](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")) â This is the second operand for the
              boolean operation.
            * **tolerance** (*float*) â Threshold which determines when point distances are
              considered to be 0.

        Returns:
        :   The mesh describing the union volume.

        Example

        This copmutes the union of a sphere and a cube:

        ```
        box = o3d.geometry.TriangleMesh.create_box()
        box = o3d.t.geometry.TriangleMesh.from_legacy(box)
        sphere = o3d.geometry.TriangleMesh.create_sphere(0.8)
        sphere = o3d.t.geometry.TriangleMesh.from_legacy(sphere)

        ans = box.boolean_union(sphere)

        o3d.visualization.draw([{'name': 'union', 'geometry': ans}])
        ```

    clear(*self: [open3d.t.geometry.Geometry](open3d.t.geometry.Geometry.html#open3d.t.geometry.Geometry "open3d.t.geometry.Geometry")*) → [open3d.t.geometry.Geometry](open3d.t.geometry.Geometry.html#open3d.t.geometry.Geometry "open3d.t.geometry.Geometry")[#](#open3d.t.geometry.TriangleMesh.clear "Permalink to this definition")
    :   Clear all elements in the geometry.

        Returns:
        :   open3d.t.geometry.Geometry

    clip\_plane(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *point: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *normal: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.clip_plane "Permalink to this definition")
    :   Returns a new triangle mesh clipped with the plane.

        This method clips the triangle mesh with the specified plane.
        Parts of the mesh on the positive side of the plane will be kept and triangles
        intersected by the plane will be cut.

        Parameters:
        :   * **point** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A point on the plane.
            * **normal** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â The normal of the plane. The normal points to
              the positive side of the plane for which the geometry will be kept.

        Returns:
        :   New triangle mesh clipped with the plane.

        This example shows how to create a hemisphere from a sphere:

        ```
        import open3d as o3d

        sphere = o3d.t.geometry.TriangleMesh.from_legacy(o3d.geometry.TriangleMesh.create_sphere())
        hemisphere = sphere.clip_plane(point=[0,0,0], normal=[1,0,0])

        o3d.visualization.draw(hemisphere)
        ```

    clone(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.clone "Permalink to this definition")
    :   Returns copy of the triangle mesh on the same device.

    compute\_convex\_hull(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *joggle\_inputs: bool = False*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.compute_convex_hull "Permalink to this definition")
    :   Compute the convex hull of a point cloud using qhull. This runs on the CPU.

        Parameters:
        :   **joggle\_inputs** (*bool with default False*) â Handle precision problems by
            randomly perturbing the input data. Set to True if perturbing the input
            iis acceptable but you need convex simplicial output. If False,
            neighboring facets may be merged in case of precision problems. See
            [`QHull docs <http://www.qhull.org/html/qh-impre.htm#joggle`\_\_](#id1) for more
            details.

        Returns:
        :   TriangleMesh representing the convexh hull. This contains an
            extra vertex property âpoint\_indicesâ that contains the index of the
            corresponding vertex in the original mesh.

        Example

        We will load the Stanford Bunny dataset, compute and display itâs convex hull:

        ```
        bunny = o3d.data.BunnyMesh()
        mesh = o3d.t.geometry.TriangleMesh.from_legacy(o3d.io.read_triangle_mesh(bunny.path))
        hull = mesh.compute_convex_hull()
        o3d.visualization.draw([{'name': 'bunny', 'geometry': mesh}, {'name': 'convex hull', 'geometry': hull}])
        ```

    compute\_metrics(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *mesh2: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *metrics: list[[open3d.t.geometry.Metric](open3d.t.geometry.Metric.html#open3d.t.geometry.Metric "open3d.t.geometry.Metric")]*, *params: [open3d.t.geometry.MetricParameters](open3d.t.geometry.MetricParameters.html#open3d.t.geometry.MetricParameters "open3d.t.geometry.MetricParameters")*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.TriangleMesh.compute_metrics "Permalink to this definition")
    :   Compute various metrics between two triangle meshes.

        This uses ray casting for distance computations between a sampled point cloud
        and a triangle mesh. Currently, Chamfer distance, Hausdorff distance and
        F-Score [[Knapitsch2017]](../tutorial/reference.html#Knapitsch2017) are supported.
        The Chamfer distance is the sum of the mean distance to the nearest neighbor from
        the sampled surface points of the first mesh to the second mesh and vice versa.
        The F-Score at the fixed threshold radius is the harmonic mean of the Precision
        and Recall. Recall is the percentage of surface points from the first mesh that
        have the second mesh within the threshold radius, while Precision is the
        percentage of sampled points from the second mesh that have the first mesh
        surface within the threhold radius.

        \begin{align}
        \text{Chamfer Distance: } d\_{CD}(X,Y) &= \frac{1}{|X|}\sum\_{i \in X} || x\_i - n(x\_i, Y) || + \frac{1}{|Y|}\sum\_{i \in Y} || y\_i - n(y\_i, X) ||\\
        \text{Hausdorff distance: } d\_H(X,Y) &= \max \left\{ \max\_{i \in X} || x\_i - n(x\_i, Y) ||, \max\_{i \in Y} || y\_i - n(y\_i, X) || \right\}\\
        \text{Precision: } P(X,Y|d) &= \frac{100}{|X|} \sum\_{i \in X} || x\_i - n(x\_i, Y) || < d \\
        \text{Recall: } R(X,Y|d) &= \frac{100}{|Y|} \sum\_{i \in Y} || y\_i - n(y\_i, X) || < d \\
        \text{F-Score: } F(X,Y|d) &= \frac{2 P(X,Y|d) R(X,Y|d)}{P(X,Y|d) + R(X,Y|d)} \\
        \end{align}

        As a side effect, the triangle areas are saved in the âareasâ attribute.

        Parameters:
        :   * **mesh2** ([*t.geometry.TriangleMesh*](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")) â Other triangle mesh to compare with.
            * **metrics** (*Sequence**[*[*t.geometry.Metric*](open3d.t.geometry.Metric.html#open3d.t.geometry.Metric "open3d.t.geometry.Metric")*]*) â List of Metrics to compute. Multiple metrics can be computed at once for efficiency.
            * **params** ([*t.geometry.MetricParameters*](open3d.t.geometry.MetricParameters.html#open3d.t.geometry.MetricParameters "open3d.t.geometry.MetricParameters")) â This holds parameters required by different metrics.

        Returns:
        :   Tensor containing the requested metrics.

        Example:

        ```
        from open3d.t.geometry import TriangleMesh, Metric, MetricParameters
        # box is a cube with one vertex at the origin and a side length 1
        box1 = TriangleMesh.create_box()
        box2 = TriangleMesh.create_box()
        box2.vertex.positions *= 1.1

        # 3 faces of the cube are the same, and 3 are shifted up by 0.1
        metric_params = MetricParameters(fscore_radius=o3d.utility.FloatVector(
            (0.05, 0.15)), n_sampled_points=100000)
        metrics = box1.compute_metrics(
            box2, (Metric.ChamferDistance, Metric.HausdorffDistance, Metric.FScore),
            metric_params)

        print(metrics)
        np.testing.assert_allclose(metrics.cpu().numpy(), (0.1, 0.17, 50, 100),
                                   rtol=0.05)
        ```

    compute\_triangle\_areas(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.compute_triangle_areas "Permalink to this definition")
    :   Compute triangle areas and save it as "areas" triangle attribute.

        Returns:
        :   The mesh.

        Example

        This code computes the overall surface area of a box:

        ```
        import open3d as o3d
        box = o3d.t.geometry.TriangleMesh.create_box()
        surface_area = box.compute_triangle_areas().triangle.areas.sum()
        ```

    compute\_triangle\_normals(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *normalized: bool = True*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.compute_triangle_normals "Permalink to this definition")
    :   Function to compute triangle normals, usually called before rendering.

    compute\_uvatlas(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *size: int = 512*, *gutter: float = 1.0*, *max\_stretch: float = 0.1666666716337204*, *parallel\_partitions: int = 1*, *nthreads: int = 0*) → tuple[float, int, int][#](#open3d.t.geometry.TriangleMesh.compute_uvatlas "Permalink to this definition")
    :   Creates an UV atlas and adds it as triangle attr âtexture\_uvsâ to the mesh.

        Input meshes must be manifold for this method to work.
        The algorithm is based on:
        Zhou et al, âIso-charts: Stretch-driven Mesh Parameterization using Spectral Analysisâ, Eurographics Symposium on Geometry Processing (2004)
        Sander et al. âSignal-Specialized Parametrizationâ Europgraphics 2002
        This function always uses the CPU device.

        Parameters:
        :   * **size** (*int*) â The target size of the texture (size x size). The uv coordinates
              will still be in the range [0..1] but parameters like gutter use pixels
              as units.
            * **gutter** (*float*) â This is the space around the uv islands in pixels.
            * **max\_stretch** (*float*) â The maximum amount of stretching allowed. The parameter
              range is [0..1] with 0 meaning no stretch allowed.
            * **parallel\_partitions** (*int*) â The approximate number of partitions created
              before computing the UV atlas for parallelizing the computation.
              Parallelization can be enabled with values > 1. Note that
              parallelization increases the number of UV islands and can lead to results
              with lower quality.
            * **nthreads** (*int*) â The number of threads used when parallel\_partitions
              is > 1. Set to 0 for automatic number of thread detection.

        Returns:
        :   This function creates a face attribute âtexture\_uvsâ and returns a tuple
            with (max stretch, num\_charts, num\_partitions) storing the
            actual amount of stretch, the number of created charts, and the number of
            parallel partitions created.

        Example

        This code creates a uv map for the Stanford Bunny mesh:

        ```
        import open3d as o3d
        bunny = o3d.data.BunnyMesh()
        mesh = o3d.t.geometry.TriangleMesh.from_legacy(o3d.io.read_triangle_mesh(bunny.path))
        mesh.compute_uvatlas()

        # Add a wood texture and visualize
        texture_data = o3d.data.WoodTexture()
        mesh.material.material_name = 'defaultLit'
        mesh.material.texture_maps['albedo'] = o3d.t.io.read_image(texture_data.albedo_texture_path)
        o3d.visualization.draw(mesh)
        ```

    compute\_vertex\_normals(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *normalized: bool = True*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.compute_vertex_normals "Permalink to this definition")
    :   Function to compute vertex normals, usually called before rendering.

    cpu(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.cpu "Permalink to this definition")
    :   Transfer the triangle mesh to CPU. If the triangle mesh is already on CPU, no copy will be performed.

    *static* create\_arrow(*cylinder\_radius: float = 1.0*, *cone\_radius: float = 1.5*, *cylinder\_height: float = 5.0*, *cone\_height: float = 4.0*, *resolution: int = 20*, *cylinder\_split: int = 4*, *cone\_split: int = 1*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_arrow "Permalink to this definition")
    :   Create a arrow mesh.

        Parameters:
        :   * **cylinder\_radius** (*float**,* *optional**,* *default=1.0*) â The radius of the cylinder.
            * **cone\_radius** (*float**,* *optional**,* *default=1.5*) â The radius of the cone.
            * **cylinder\_height** (*float**,* *optional**,* *default=5.0*) â The height of the cylinder. The cylinder is from (0, 0, 0) to (0, 0, cylinder\_height)
            * **cone\_height** (*float**,* *optional**,* *default=4.0*) â The height of the cone. The axis of the cone will be from (0, 0, cylinder\_height) to (0, 0, cylinder\_height + cone\_height)
            * **resolution** (*int**,* *optional**,* *default=20*) â The cone will be split into `resolution` segments.
            * **cylinder\_split** (*int**,* *optional**,* *default=4*) â The `cylinder_height` will be split into `cylinder_split` segments.
            * **cone\_split** (*int**,* *optional**,* *default=1*) â The `cone_height` will be split into `cone_split` segments.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create octahedron.
            * **optional** â 0): Device of the create octahedron.
            * **default=CPU** â 0): Device of the create octahedron.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_box(*height: float = 1.0*, *depth: float = 1.0*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_box "Permalink to this definition")
    :   Parameters:
        :   * **height** (*float**,* *optional**,* *default=1.0*) â y-directional length.
            * **depth** (*float**,* *optional**,* *default=1.0*) â z-directional length.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create mesh.
            * **optional** â 0): Device of the create mesh.
            * **default=CPU** â 0): Device of the create mesh.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_cone(*radius: float = 1.0*, *height: float = 2.0*, *resolution: int = 20*, *split: int = 1*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_cone "Permalink to this definition")
    :   Create a cone mesh.

        Parameters:
        :   * **radius** (*float**,* *optional**,* *default=1.0*) â The radius of the cone.
            * **height** (*float**,* *optional**,* *default=2.0*) â The height of the cone. The axis of the cone will be from (0, 0, 0) to (0, 0, height).
            * **resolution** (*int**,* *optional**,* *default=20*) â The circle will be split into `resolution` segments
            * **split** (*int**,* *optional**,* *default=1*) â The `height` will be split into `split` segments.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create octahedron.
            * **optional** â 0): Device of the create octahedron.
            * **default=CPU** â 0): Device of the create octahedron.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_coordinate\_frame(*size: float = 1.0*, *origin: numpy.ndarray[numpy.float64[3*, *1]] = array([0.*, *0.*, *0.])*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_coordinate_frame "Permalink to this definition")
    :   Create a coordinate frame mesh.

        Parameters:
        :   * **size** (*float**,* *optional**,* *default=1.0*) â The size of the coordinate frame.
            * **origin** (*numpy.ndarray**[**numpy.float64**[**3**,* *1**]**]**,* *optional**,* *default=array**(**[**0.**,* *0.**,* *0.**]**)*) â The origin of the coordinate frame.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create octahedron.
            * **optional** â 0): Device of the create octahedron.
            * **default=CPU** â 0): Device of the create octahedron.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_cylinder(*radius: float = 1.0*, *height: float = 2.0*, *resolution: int = 20*, *split: int = 4*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_cylinder "Permalink to this definition")
    :   Create a cylinder mesh.

        Parameters:
        :   * **radius** (*float**,* *optional**,* *default=1.0*) â The radius of the cylinder.
            * **height** (*float**,* *optional**,* *default=2.0*) â The height of the cylinder.The axis of the cylinder will be from (0, 0, -height/2) to (0, 0, height/2).
            * **resolution** (*int**,* *optional**,* *default=20*) â The circle will be split into `resolution` segments
            * **split** (*int**,* *optional**,* *default=4*) â The `height` will be split into `split` segments.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create octahedron.
            * **optional** â 0): Device of the create octahedron.
            * **default=CPU** â 0): Device of the create octahedron.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_icosahedron(*radius: float = 1.0*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_icosahedron "Permalink to this definition")
    :   Create a icosahedron mesh centered at (0, 0, 0).

        Parameters:
        :   * **radius** (*float**,* *optional**,* *default=1.0*) â Distance from centroid to mesh vetices.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create octahedron.
            * **optional** â 0): Device of the create octahedron.
            * **default=CPU** â 0): Device of the create octahedron.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_isosurfaces(*volume: open3d.core.Tensor, contour\_values: list[float] = [0.0], device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_isosurfaces "Permalink to this definition")
    :   Create a mesh from a 3D scalar field (volume) by computing the
        isosurface.

        This method uses the Flying Edges dual contouring method that computes the
        isosurface similar to Marching Cubes. The center of the first voxel of the
        volume is at the origin (0,0,0). The center of the voxel at index [z,y,x]
        will be at (x,y,z).

        Parameters:
        :   * **volume** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â 3D tensor with the volume.
            * **contour\_values** (*list*) â A list of contour values at which isosurfaces will
              be generated. The default value is 0.
            * **device** (*o3d.core.Device*) â The device for the returned mesh.

        Returns:
        :   A TriangleMesh with the extracted isosurfaces.

        This example shows how to create a sphere from a volume:

        ```
        import open3d as o3d
        import numpy as np

        grid_coords = np.stack(np.meshgrid(*3*[np.linspace(-1,1,num=64)], indexing='ij'), axis=-1)
        vol = 0.5 - np.linalg.norm(grid_coords, axis=-1)
        mesh = o3d.t.geometry.TriangleMesh.create_isosurfaces(vol)
        o3d.visualization.draw(mesh)
        ```

        This example shows how to convert a mesh to a signed distance field (SDF) and back to a mesh:

        ```
        import open3d as o3d
        import numpy as np

        mesh1 = o3d.t.geometry.TriangleMesh.create_torus()
        grid_coords = np.stack(np.meshgrid(*3*[np.linspace(-2,2,num=64, dtype=np.float32)], indexing='ij'), axis=-1)

        scene = o3d.t.geometry.RaycastingScene()
        scene.add_triangles(mesh1)
        sdf = scene.compute_signed_distance(grid_coords)
        mesh2 = o3d.t.geometry.TriangleMesh.create_isosurfaces(sdf)

        # Flip the triangle orientation for SDFs with negative values as "inside" and positive values as "outside"
        mesh2.triangle.indices = mesh2.triangle.indices[:,[2,1,0]]

        o3d.visualization.draw(mesh2)
        ```

    *static* create\_mobius(*length\_split: int = 70*, *width\_split: int = 15*, *twists: int = 1*, *raidus: float = 1*, *flatness: float = 1*, *width: float = 1*, *scale: float = 1*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_mobius "Permalink to this definition")
    :   Create a Mobius strip.

        Parameters:
        :   * **length\_split** (*int**,* *optional**,* *default=70*) â The number of segments along the Mobius strip.
            * **width\_split** (*int**,* *optional**,* *default=15*) â The number of segments along the width of the Mobius strip.
            * **twists** (*int**,* *optional**,* *default=1*) â Number of twists of the Mobius strip.
            * **raidus** (*float**,* *optional**,* *default=1*) â
            * **flatness** (*float**,* *optional**,* *default=1*) â Controls the flatness/height of the Mobius strip.
            * **width** (*float**,* *optional**,* *default=1*) â Width of the Mobius strip.
            * **scale** (*float**,* *optional**,* *default=1*) â Scale the complete Mobius strip.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create octahedron.
            * **optional** â 0): Device of the create octahedron.
            * **default=CPU** â 0): Device of the create octahedron.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_octahedron(*radius: float = 1.0*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_octahedron "Permalink to this definition")
    :   Create a octahedron mesh centered at (0, 0, 0).

        Parameters:
        :   * **radius** (*float**,* *optional**,* *default=1.0*) â Distance from centroid to mesh vetices.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create octahedron.
            * **optional** â 0): Device of the create octahedron.
            * **default=CPU** â 0): Device of the create octahedron.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_sphere(*radius: float = 1.0*, *resolution: int = 20*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_sphere "Permalink to this definition")
    :   Create a sphere mesh centered at (0, 0, 0).

        Parameters:
        :   * **radius** (*float**,* *optional**,* *default=1.0*) â The radius of the sphere.
            * **resolution** (*int**,* *optional**,* *default=20*) â The resolution of the sphere.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create sphere.
            * **optional** â 0): Device of the create sphere.
            * **default=CPU** â 0): Device of the create sphere.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_tetrahedron(*radius: float = 1.0*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_tetrahedron "Permalink to this definition")
    :   Create a tetrahedron mesh centered at (0, 0, 0).

        Parameters:
        :   * **radius** (*float**,* *optional**,* *default=1.0*) â Distance from centroid to mesh vetices.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create tetrahedron.
            * **optional** â 0): Device of the create tetrahedron.
            * **default=CPU** â 0): Device of the create tetrahedron.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    *static* create\_text(*text: str*, *depth: float = 0.0*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_text "Permalink to this definition")
    :   Create a triangle mesh from a text string.

        Parameters:
        :   * **text** (*str*) â The text for generating the mesh. ASCII characters 32-126 are
              supported (includes alphanumeric characters and punctuation). In
              addition the line feed ânâ is supported to start a new line.
            * **depth** (*float*) â The depth of the generated mesh. If depth is 0 then a flat mesh will be generated.
            * **float\_dtype** (*o3d.core.Dtype*) â Float type for the vertices. Either Float32 or Float64.
            * **int\_dtype** (*o3d.core.Dtype*) â Int type for the triangle indices. Either Int32 or Int64.
            * **device** (*o3d.core.Device*) â The device for the returned mesh.

        Returns:
        :   Text as triangle mesh.

        Example

        This shows how to simplifify the Stanford Bunny mesh:

        ```
        import open3d as o3d

        mesh = o3d.t.geometry.TriangleMesh.create_text('Open3D', depth=1)
        o3d.visualization.draw([{'name': 'text', 'geometry': mesh}])
        ```

    *static* create\_torus(*torus\_radius: float = 1.0*, *tube\_radius: float = 0.5*, *radial\_resolution: int = 30*, *tubular\_resolution: int = 20*, *float\_dtype: open3d.core.Dtype = Float32*, *int\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.create_torus "Permalink to this definition")
    :   Create a torus mesh.

        Parameters:
        :   * **torus\_radius** (*float**,* *optional**,* *default=1.0*) â The radius from the center of the torus to the center of the tube.
            * **tube\_radius** (*float**,* *optional**,* *default=0.5*) â The radius of the torus tube.
            * **radial\_resolution** (*int**,* *optional**,* *default=30*) â The number of segments along the radial direction.
            * **tubular\_resolution** (*int**,* *optional**,* *default=20*) â The number of segments along the tubular direction.
            * **float\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Float32*) â Float\_dtype, Float32 or Float64.
            * **int\_dtype** ([*open3d.core.Dtype*](open3d.core.Dtype.html#open3d.core.Dtype "open3d.core.Dtype")*,* *optional**,* *default=Int64*) â Int\_dtype, Int32 or Int64.
            * **(****open3d.core.Device** (*device*) â 0): Device of the create octahedron.
            * **optional** â 0): Device of the create octahedron.
            * **default=CPU** â 0): Device of the create octahedron.

        Returns:
        :   open3d.t.geometry.TriangleMesh

    cuda(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *device\_id: int = 0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.cuda "Permalink to this definition")
    :   Transfer the triangle mesh to a CUDA device. If the triangle mesh is already on the specified CUDA device, no copy will be performed.

    extrude\_linear(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *vector: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *scale: float = 1.0*, *capping: bool = True*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.extrude_linear "Permalink to this definition")
    :   Sweeps the line set along a direction vector.
        :param vector: The direction vector.
        :type vector: open3d.core.Tensor
        :param scale: Scalar factor which essentially scales the direction vector.
        :type scale: float

        Returns:
        :   A triangle mesh with the result of the sweep operation.

        Example

        This code generates a wedge from a triangle:

        ```
        import open3d as o3d
        triangle = o3d.t.geometry.TriangleMesh([[1.0,1.0,0.0], [0,1,0], [1,0,0]], [[0,1,2]])
        wedge = triangle.extrude_linear([0,0,1])
        o3d.visualization.draw([{'name': 'wedge', 'geometry': wedge}])
        ```

    extrude\_rotation(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *angle: float*, *axis: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *resolution: int = 16*, *translation: float = 0.0*, *capping: bool = True*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.extrude_rotation "Permalink to this definition")
    :   Sweeps the triangle mesh rotationally about an axis.
        :param angle: The rotation angle in degree.
        :type angle: float
        :param axis: The rotation axis.
        :type axis: open3d.core.Tensor
        :param resolution: The resolution defines the number of intermediate sweeps

        > about the rotation axis.

        Parameters:
        :   **translation** (*float*) â The translation along the rotation axis.

        Returns:
        :   A triangle mesh with the result of the sweep operation.

        Example

        This code generates a spring with a triangle cross-section:

        ```
        import open3d as o3d

        mesh = o3d.t.geometry.TriangleMesh([[1,1,0], [0.7,1,0], [1,0.7,0]], [[0,1,2]])
        spring = mesh.extrude_rotation(3*360, [0,1,0], resolution=3*16, translation=2)
        o3d.visualization.draw([{'name': 'spring', 'geometry': spring}])
        ```

    fill\_holes(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *hole\_size: float = 1000000.0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.fill_holes "Permalink to this definition")
    :   Fill holes by triangulating boundary edges.

        This function always uses the CPU device.

        Parameters:
        :   **hole\_size** (*float*) â This is the approximate threshold for filling holes.
            The value describes the maximum radius of holes to be filled.

        Returns:
        :   New mesh after filling holes.

        Example

        Fill holes at the bottom of the Stanford Bunny mesh:

        ```
        bunny = o3d.data.BunnyMesh()
        mesh = o3d.t.geometry.TriangleMesh.from_legacy(o3d.io.read_triangle_mesh(bunny.path))
        filled = mesh.fill_holes()
        o3d.visualization.draw([{'name': 'filled', 'geometry': ans}])
        ```

    *static* from\_legacy(*mesh\_legacy: open3d.geometry.TriangleMesh*, *vertex\_dtype: open3d.core.Dtype = Float32*, *triangle\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.from_legacy "Permalink to this definition")
    :   Create a TriangleMesh from a legacy Open3D TriangleMesh.

    *static* from\_triangle\_mesh\_model(*model: open3d.visualization.rendering.TriangleMeshModel*, *vertex\_dtype: open3d.core.Dtype = Float32*, *triangle\_dtype: open3d.core.Dtype = Int64*, *device: open3d.core.Device = CPU:0*) → dict[str, [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")][#](#open3d.t.geometry.TriangleMesh.from_triangle_mesh_model "Permalink to this definition")
    :   Convert a TriangleMeshModel (e.g. as read from a file with
        open3d.io.read\_triangle\_mesh\_model()) to a dictionary of mesh names to
        triangle meshes with the specified vertex and triangle dtypes and moved to the
        specified device. Only a single material per mesh is supported. Materials common
        to multiple meshes will be duplicated. Textures (as t.geometry.Image) will use
        shared storage on the CPU (GPU resident images for textures is not yet supported).

        Returns:
        :   Dictionary of names to triangle meshes.

        Example

        Converting the FlightHelmetModel to a dictionary of triangle meshes:

        ```
        flight_helmet = o3d.data.FlightHelmetModel()
        model = o3d.io.read_triangle_model(flight_helmet.path)
        mesh_dict = o3d.t.geometry.TriangleMesh.from_triangle_mesh_model(model)
        o3d.visualization.draw(list({"name": name, "geometry": tmesh} for
            (name, tmesh) in mesh_dict.items()))
        ```

    get\_axis\_aligned\_bounding\_box(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.t.geometry.AxisAlignedBoundingBox](open3d.t.geometry.AxisAlignedBoundingBox.html#open3d.t.geometry.AxisAlignedBoundingBox "open3d.t.geometry.AxisAlignedBoundingBox")[#](#open3d.t.geometry.TriangleMesh.get_axis_aligned_bounding_box "Permalink to this definition")
    :   Create an axis-aligned bounding box from vertex attribute âpositionsâ.

    get\_center(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.TriangleMesh.get_center "Permalink to this definition")
    :   Returns the center for point coordinates.

    get\_max\_bound(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.TriangleMesh.get_max_bound "Permalink to this definition")
    :   Returns the max bound for point coordinates.

    get\_min\_bound(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.TriangleMesh.get_min_bound "Permalink to this definition")
    :   Returns the min bound for point coordinates.

    get\_non\_manifold\_edges(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *allow\_boundary\_edges: bool = True*) → [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")[#](#open3d.t.geometry.TriangleMesh.get_non_manifold_edges "Permalink to this definition")
    :   Returns the list consisting of non-manifold edges.

    get\_oriented\_bounding\_box(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.t.geometry.OrientedBoundingBox](open3d.t.geometry.OrientedBoundingBox.html#open3d.t.geometry.OrientedBoundingBox "open3d.t.geometry.OrientedBoundingBox")[#](#open3d.t.geometry.TriangleMesh.get_oriented_bounding_box "Permalink to this definition")
    :   Create an oriented bounding box from vertex attribute âpositionsâ.

    get\_surface\_area(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → float[#](#open3d.t.geometry.TriangleMesh.get_surface_area "Permalink to this definition")
    :   Computes the surface area of the mesh, i.e., the sum of the individual triangle surfaces.

        Example

        This computes the surface area of the Stanford Bunny::
        :   bunny = o3d.data.BunnyMesh()
            mesh = o3d.t.io.read\_triangle\_mesh(bunny.path)
            print(âThe surface area isâ, mesh.get\_surface\_area())

        Returns:
        :   A scalar describing the surface area of the mesh.

    has\_valid\_material(*self: [open3d.t.geometry.DrawableGeometry](open3d.t.geometry.DrawableGeometry.html#open3d.t.geometry.DrawableGeometry "open3d.t.geometry.DrawableGeometry")*) → bool[#](#open3d.t.geometry.TriangleMesh.has_valid_material "Permalink to this definition")
    :   Returns true if the geometryâs material is valid.

    is\_empty(*self: [open3d.t.geometry.Geometry](open3d.t.geometry.Geometry.html#open3d.t.geometry.Geometry "open3d.t.geometry.Geometry")*) → bool[#](#open3d.t.geometry.TriangleMesh.is_empty "Permalink to this definition")
    :   Returns `True` iff the geometry is empty.

        Returns:
        :   bool

    normalize\_normals(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.normalize_normals "Permalink to this definition")
    :   Normalize both triangle normals and vertex normals to length 1.

    pca\_partition(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *max\_faces: int*) → int[#](#open3d.t.geometry.TriangleMesh.pca_partition "Permalink to this definition")
    :   Partition the mesh by recursively doing PCA.

        This function creates a new face attribute with the name âpartition\_idsâ storing
        the partition id for each face.

        Parameters:
        :   **max\_faces** (*int*) â The maximum allowed number of faces in a partition.

        Example

        This code partitions a mesh such that each partition contains at most 20k
        faces:

        ```
        import open3d as o3d
        import numpy as np
        bunny = o3d.data.BunnyMesh()
        mesh = o3d.t.geometry.TriangleMesh.from_legacy(o3d.io.read_triangle_mesh(bunny.path))
        num_partitions = mesh.pca_partition(max_faces=20000)

        # print the partition ids and the number of faces for each of them.
        print(np.unique(mesh.triangle.partition_ids.numpy(), return_counts=True))
        ```

    project\_images\_to\_albedo(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *images: list[[open3d.t.geometry.Image](open3d.t.geometry.Image.html#open3d.t.geometry.Image "open3d.t.geometry.Image")]*, *intrinsic\_matrices: list[[open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")]*, *extrinsic\_matrices: list[[open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")]*, *tex\_size: int = 1024*, *update\_material: bool = True*) → [open3d.t.geometry.Image](open3d.t.geometry.Image.html#open3d.t.geometry.Image "open3d.t.geometry.Image")[#](#open3d.t.geometry.TriangleMesh.project_images_to_albedo "Permalink to this definition")
    :   Create an albedo for the triangle mesh using calibrated images. The triangle
        mesh must have texture coordinates (âtexture\_uvsâ triangle attribute). This works
        by back projecting the images onto the texture surface. Overlapping images are
        blended together in the resulting albedo. For best results, use images captured
        with exposure and white balance lock to reduce the chance of seams in the output
        texture.

        This function is only supported on the CPU.

        Parameters:
        :   * **images** (*List**[*[*open3d.t.geometry.Image*](open3d.t.geometry.Image.html#open3d.t.geometry.Image "open3d.t.geometry.Image")*]*) â List of images.
            * **intrinsic\_matrices** (*List**[*[*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*]*) â List of (3,3) intrinsic matrices describing
              the pinhole camera.
            * **extrinsic\_matrices** (*List**[*[*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*]*) â List of (4,4) extrinsic matrices describing
              the position and orientation of the camera.
            * **tex\_size** (*int*) â Output albedo texture size. This is a square image, so
              only one side is needed.
            * **update\_material** (*bool*) â Whether to update the material of the triangle
              mesh, possibly overwriting an existing albedo texture.

        Returns:
        :   Image with albedo texture.

    remove\_non\_manifold\_edges(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.remove_non_manifold_edges "Permalink to this definition")
    :   Function that removes all non-manifold edges, by
        successively deleting triangles with the smallest surface
        area adjacent to the non-manifold edge until the number of
        adjacent triangles to the edge is <= 2.

        Returns:
        :   The mesh.

    remove\_unreferenced\_vertices(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.remove_unreferenced_vertices "Permalink to this definition")
    :   Removes unreferenced vertices from the mesh in-place.

    rotate(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *R: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *center: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.rotate "Permalink to this definition")
    :   Rotate points and normals (if exist).

    sample\_points\_uniformly(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *number\_of\_points: int*, *use\_triangle\_normal: bool = False*) → [open3d.t.geometry.PointCloud](open3d.t.geometry.PointCloud.html#open3d.t.geometry.PointCloud "open3d.t.geometry.PointCloud")[#](#open3d.t.geometry.TriangleMesh.sample_points_uniformly "Permalink to this definition")
    :   Sample points uniformly from the triangle mesh surface and return as a PointCloud. Normals and colors are interpolated from the triangle mesh. If texture\_uvs and albedo are present, these are used to estimate the sampled point color, otherwise vertex colors are used, if present. During sampling, triangle areas are computed and saved in the âareasâ attribute.

        Parameters:
        :   * **number\_of\_points** (*int*) â The number of points to sample.
            * **use\_triangle\_normal** (*bool*) â If true, use the triangle normal as the normal of the sampled point. By default, the vertex normals are interpolated instead.

        Returns:
        :   Sampled point cloud, with colors and normals, if available.

        Example:

        ```
        mesh = o3d.t.geometry.TriangleMesh.create_box()
        mesh.vertex.colors = mesh.vertex.positions.clone()
        pcd = mesh.sample_points_uniformly(100000)
        o3d.visualization.draw([mesh, pcd], point_size=5, show_ui=True, show_skybox=False)
        ```

    scale(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *scale: float*, *center: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.scale "Permalink to this definition")
    :   Scale points.

    select\_by\_index(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *indices: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *copy\_attributes: bool = True*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.select_by_index "Permalink to this definition")
    :   Returns a new mesh with the vertices selected according to the indices list.
        If an item from the indices list exceeds the max vertex number of the mesh
        or has a negative value, it is ignored.

        Parameters:
        :   * **indices** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â An integer list of indices. Duplicates are
            * **allowed** â
            * **accepted.** (*but ignored. Signed and unsigned integral types are*) â
            * **copy\_attributes** (*bool*) â Indicates if vertex attributes (other than
            * **attributes** (*positions**)* *and triangle*) â
            * **mesh.** (*the returned*) â

        Returns:
        :   A new mesh with the selected vertices and faces built from these vertices.
            If the original mesh is empty, return an empty mesh.

        Example

        This code selects the top face of a box, which has indices [2, 3, 6, 7]:

        ```
        import open3d as o3d
        import numpy as np
        box = o3d.t.geometry.TriangleMesh.create_box()
        top_face = box.select_by_index([2, 3, 6, 7])
        ```

    select\_faces\_by\_mask(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *mask: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.select_faces_by_mask "Permalink to this definition")
    :   Returns a new mesh with the faces selected by a boolean mask.

        Parameters:
        :   **mask** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A boolean mask with the shape (N) with N as the
            number of faces in the mesh.

        Returns:
        :   A new mesh with the selected faces. If the original mesh is empty, return an empty mesh.

        Example

        This code partitions the mesh using PCA and then visualized the individual
        parts:

        ```
        import open3d as o3d
        import numpy as np
        bunny = o3d.data.BunnyMesh()
        mesh = o3d.t.geometry.TriangleMesh.from_legacy(o3d.io.read_triangle_mesh(bunny.path))
        num_partitions = mesh.pca_partition(max_faces=20000)

        parts = []
        for i in range(num_partitions):
            mask = mesh.triangle.partition_ids == i
            part = mesh.select_faces_by_mask(mask)
            part.vertex.colors = np.tile(np.random.rand(3), (part.vertex.positions.shape[0],1))
            parts.append(part)

        o3d.visualization.draw(parts)
        ```

    simplify\_quadric\_decimation(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *target\_reduction: float*, *preserve\_volume: bool = True*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.simplify_quadric_decimation "Permalink to this definition")
    :   Function to simplify mesh using Quadric Error Metric Decimation by Garland and Heckbert.

        This function always uses the CPU device.

        Parameters:
        :   * **target\_reduction** (*float*) â The factor of triangles to delete, i.e., setting
              this to 0.9 will return a mesh with about 10% of the original triangle
              count. It is not guaranteed that the target reduction factor will be
              reached.
            * **preserve\_volume** (*bool*) â If set to True this enables volume preservation
              which reduces the error in triangle normal direction.

        Returns:
        :   Simplified TriangleMesh.

        Example

        This shows how to simplifify the Stanford Bunny mesh:

        ```
        bunny = o3d.data.BunnyMesh()
        mesh = o3d.t.geometry.TriangleMesh.from_legacy(o3d.io.read_triangle_mesh(bunny.path))
        simplified = mesh.simplify_quadric_decimation(0.99)
        o3d.visualization.draw([{'name': 'bunny', 'geometry': simplified}])
        ```

    slice\_plane(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *point: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *normal: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *contour\_values: list[float] = [0.0]*) → [open3d.t.geometry.LineSet](open3d.t.geometry.LineSet.html#open3d.t.geometry.LineSet "open3d.t.geometry.LineSet")[#](#open3d.t.geometry.TriangleMesh.slice_plane "Permalink to this definition")
    :   Returns a line set with the contour slices defined by the plane and values.

        This method generates slices as LineSet from the mesh at specific contour
        values with respect to a plane.

        Parameters:
        :   * **point** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â A point on the plane.
            * **normal** ([*open3d.core.Tensor*](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")) â The normal of the plane.
            * **contour\_values** (*list*) â A list of contour values at which slices will be
              generated. The value describes the signed distance to the plane.

        Returns:
        :   LineSet with the extracted contours.

        This example shows how to create a hemisphere from a sphere:

        ```
        import open3d as o3d
        import numpy as np

        bunny = o3d.data.BunnyMesh()
        mesh = o3d.t.geometry.TriangleMesh.from_legacy(o3d.io.read_triangle_mesh(bunny.path))
        contours = mesh.slice_plane([0,0,0], [0,1,0], np.linspace(0,0.2))
        o3d.visualization.draw([{'name': 'bunny', 'geometry': contours}])
        ```

    to(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *device: [open3d.core.Device](open3d.core.Device.html#open3d.core.Device "open3d.core.Device")*, *copy: bool = False*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.to "Permalink to this definition")
    :   Transfer the triangle mesh to a specified device.

    to\_legacy(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*) → [open3d.geometry.TriangleMesh](open3d.geometry.TriangleMesh.html#open3d.geometry.TriangleMesh "open3d.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.to_legacy "Permalink to this definition")
    :   Convert to a legacy Open3D TriangleMesh.

    to\_mitsuba(*name*, *bsdf=None*)[#](#open3d.t.geometry.TriangleMesh.to_mitsuba "Permalink to this definition")
    :   Convert Open3D TriangleMesh to Mitsuba Mesh.

        Converts an Open3D TriangleMesh to a Mitsuba Mesh which can be used directly
        in a Mitsbua scene. The TriangleMeshâs material will be converted to a
        Mitsuba Principled BSDF and assigned to the Mitsuba Mesh. Optionally, the
        user may provide a Mitsuba BSDF to be used instead of converting the Open3D
        material.

        Parameters:
        :   * **name** (*str*) â Name for the Mitsuba Mesh. Used by Mitsuba as an identifier
            * **bsdf** (*default None*) â If a Mitsuba BSDF is supplied it will be used as
            * **Otherwise** (*the BSDF for the converted mesh.*) â
            * **material** (*the TriangleMesh's*) â
            * **BSDF.** (*will be converted to Mitsuba Principled*) â

        Returns:
        :   A Mitsuba Mesh (with associated BSDF) ready for use in a Mitsuba scene.

    transform(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *transformation: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.transform "Permalink to this definition")
    :   Transforms the points and normals (if exist).

    translate(*self: [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")*, *translation: [open3d.core.Tensor](open3d.core.Tensor.html#open3d.core.Tensor "open3d.core.Tensor")*, *relative: bool = True*) → [open3d.t.geometry.TriangleMesh](#open3d.t.geometry.TriangleMesh "open3d.t.geometry.TriangleMesh")[#](#open3d.t.geometry.TriangleMesh.translate "Permalink to this definition")
    :   Translates points.

    *property* device[#](#open3d.t.geometry.TriangleMesh.device "Permalink to this definition")
    :   Returns the device of the geometry.

    *property* is\_cpu[#](#open3d.t.geometry.TriangleMesh.is_cpu "Permalink to this definition")
    :   Returns true if the geometry is on CPU.

    *property* is\_cuda[#](#open3d.t.geometry.TriangleMesh.is_cuda "Permalink to this definition")
    :   Returns true if the geometry is on CUDA.

    *property* material[#](#open3d.t.geometry.TriangleMesh.material "Permalink to this definition")

    *property* triangle[#](#open3d.t.geometry.TriangleMesh.triangle "Permalink to this definition")

    *property* vertex[#](#open3d.t.geometry.TriangleMesh.vertex "Permalink to this definition")

<a id="rg-docs-release-python-api-open3d-io-read-triangle-mesh-html"></a>

## Source: https://www.open3d.org/docs/release/python_api/open3d.io.read_triangle_mesh.html

# open3d.io.read\_triangle\_mesh[#](#open3d-io-read-triangle-mesh "Permalink to this heading")

open3d.io.read\_triangle\_mesh(*filename: os.PathLike*, *enable\_post\_processing: bool = False*, *print\_progress: bool = False*) → [open3d.geometry.TriangleMesh](open3d.geometry.TriangleMesh.html#open3d.geometry.TriangleMesh "open3d.geometry.TriangleMesh")[#](#open3d.io.read_triangle_mesh "Permalink to this definition")
:   Function to read TriangleMesh from file

    Parameters:
    :   * **filename** (*os.PathLike*) â Path to file.
        * **enable\_post\_processing** (*bool**,* *optional**,* *default=False*) â
        * **print\_progress** (*bool**,* *optional**,* *default=False*) â If set to true a progress bar is visualized in the console

    Returns:
    :   open3d.geometry.TriangleMesh

<a id="w-open3d-org-docs-release-tutorial-geometry-ray-casting-html"></a>

## Source: https://www.open3d.org/docs/release/tutorial/geometry/ray_casting.html

# Ray Casting[#](#Ray-Casting "Permalink to this heading")

The `RaycastingScene` class in Open3D provides basic ray casting functionality. In this tutorial we show how to create a scene and do ray intersection tests. You can also use `RaycastingScene` to create a virtual point cloud from a mesh, such as from a CAD model.

**Initialization**

As the first step we initialize a `RaycastingScene` with one or more triangle meshes.

```
[2]:
```

```
# Load mesh and convert to open3d.t.geometry.TriangleMesh
cube = o3d.geometry.TriangleMesh.create_box().translate([0, 0, 0])
cube = o3d.t.geometry.TriangleMesh.from_legacy(cube)
```

```
[3]:
```

```
# Create a scene and add the triangle mesh
scene = o3d.t.geometry.RaycastingScene()
cube_id = scene.add_triangles(cube)
```

`add_triangles()` returns the ID for the added geometry. This ID can be used to identify which mesh is hit by a ray.

```
[4]:
```

```
print(cube_id)
```

```
0
```

**Casting rays**

We can now generate rays which are 6D vectors with origin and direction.

```
[5]:
```

```
# We create two rays:
# The first ray starts at (0.5,0.5,10) and has direction (0,0,-1).
# The second ray start at (-1,-1,-1) and has direction (0,0,-1).
rays = o3d.core.Tensor([[0.5, 0.5, 10, 0, 0, -1], [-1, -1, -1, 0, 0, -1]],
                       dtype=o3d.core.Dtype.Float32)

ans = scene.cast_rays(rays)
```

The result contains information about a possible intersection with the geometry in the scene.

```
[6]:
```

```
print(ans.keys())
```

```
dict_keys(['primitive_uvs', 'primitive_ids', 'geometry_ids', 'primitive_normals', 't_hit'])
```

* **t\_hit** is the distance to the intersection. The unit is defined by the length of the ray direction. If there is no intersection this is *inf*
* **geometry\_ids** gives the id of the geometry hit by the ray. If no geometry was hit this is `RaycastingScene.INVALID_ID`
* **primitive\_ids** is the triangle index of the triangle that was hit or `RaycastingScene.INVALID_ID`
* **primitive\_uvs** is the barycentric coordinates of the intersection point within the triangle.
* **primitive\_normals** is the normal of the hit triangle.

We can see from **t\_hit** and **geometry\_ids** that the first ray did hit the mesh but the second ray missed.

```
[7]:
```

```
print(ans['t_hit'].numpy(), ans['geometry_ids'].numpy())
```

```
[8.999999      inf] [         0 4294967295]
```

**Creating images**

We now create a scene with multiple objects

```
[8]:
```

```
# Create meshes and convert to open3d.t.geometry.TriangleMesh
cube = o3d.geometry.TriangleMesh.create_box().translate([0, 0, 0])
cube = o3d.t.geometry.TriangleMesh.from_legacy(cube)
torus = o3d.geometry.TriangleMesh.create_torus().translate([0, 0, 2])
torus = o3d.t.geometry.TriangleMesh.from_legacy(torus)
sphere = o3d.geometry.TriangleMesh.create_sphere(radius=0.5).translate(
    [1, 2, 3])
sphere = o3d.t.geometry.TriangleMesh.from_legacy(sphere)

scene = o3d.t.geometry.RaycastingScene()
scene.add_triangles(cube)
scene.add_triangles(torus)
_ = scene.add_triangles(sphere)
```

`RaycastingScene` allows to organize rays with an arbitrary number of leading dimensions. For instance we can generate an array with shape `[h,w,6]` to organize rays for creating an image. The class also provides helper functions for creating rays for a pinhole camera. The following creates rays Tensor with shape `[480,640,6]`.

```
[9]:
```

```
rays = o3d.t.geometry.RaycastingScene.create_rays_pinhole(
    fov_deg=90,
    center=[0, 0, 2],
    eye=[2, 3, 0],
    up=[0, 1, 0],
    width_px=640,
    height_px=480,
)
# We can directly pass the rays tensor to the cast_rays function.
ans = scene.cast_rays(rays)
```

The output tensors preserve the shape of the rays and we can directly visualize the hit distance with matplotlib to get a depth map.

```
[10]:
```

```
import matplotlib.pyplot as plt
plt.imshow(ans['t_hit'].numpy())
```

```
[10]:
```

```
<matplotlib.image.AxesImage at 0x7f45ba16b5d0>
```

![../../_images/tutorial_geometry_ray_casting_23_1.png](../../_images/tutorial_geometry_ray_casting_23_1.png)

Further we can plot the other results to visualize the primitive normals, ..

```
[11]:
```

```
# use abs to avoid negative values
plt.imshow(np.abs(ans['primitive_normals'].numpy()))
```

```
[11]:
```

```
<matplotlib.image.AxesImage at 0x7f45ba29ae10>
```

![../../_images/tutorial_geometry_ray_casting_25_1.png](../../_images/tutorial_geometry_ray_casting_25_1.png)

```
[12]:
```

```
plt.imshow(ans['geometry_ids'].numpy(), vmax=3)
```

```
[12]:
```

```
<matplotlib.image.AxesImage at 0x7f45b82bf450>
```

![../../_images/tutorial_geometry_ray_casting_27_1.png](../../_images/tutorial_geometry_ray_casting_27_1.png)

## Creating a virtual point cloud[#](#Creating-a-virtual-point-cloud "Permalink to this heading")

We can also use the hit distance to calculate the XYZ coordinates of the intersection points. These are the points that you would get by placing a virtual 3D sensor at the point of origin of the rays.

```
[13]:
```

```
hit = ans['t_hit'].isfinite()
points = rays[hit][:,:3] + rays[hit][:,3:]*ans['t_hit'][hit].reshape((-1,1))
pcd = o3d.t.geometry.PointCloud(points)
# Press Ctrl/Cmd-C in the visualization window to copy the current viewpoint
o3d.visualization.draw_geometries([pcd.to_legacy()],
                                  front=[0.5, 0.86, 0.125],
                                  lookat=[0.23, 0.5, 2],
                                  up=[-0.63, 0.45, -0.63],
                                  zoom=0.7)
# o3d.visualization.draw([pcd]) # new API
```

```
[Open3D WARNING] GLFW Error: Failed to detect any supported platform
[Open3D WARNING] GLFW initialized for headless rendering.
```

![../../_images/tutorial_geometry_ray_casting_29_1.png](../../_images/tutorial_geometry_ray_casting_29_1.png)

<a id="installed-api-introspected"></a>

## Installed Package API & Signatures (Introspected)

**Installed Version:** `0.20.0`  
**Local Package Path:** `C:\Users\emilb\Documents\GitHub\RayLabel\.pixi\envs\default\Lib\site-packages\open3d`

<a id="introspect-open3d"></a>
### `open3d`

```python
open3d: Initialize self.  See help(type(self)) for accurate signature.
```

<a id="introspect-open3d-t-geometry-raycastingscene"></a>
### `open3d.t.geometry.RaycastingScene`

```python
open3d.t.geometry.RaycastingScene: __init__(self: open3d.pybind.t.geometry.RaycastingScene, nthreads: typing.SupportsInt | typing.SupportsIndex = 0, device: open3d.pybind.core.Device = Device("CPU", 0)) -> None
```

A scene class with basic ray casting and closest point queries.

The RaycastingScene allows to compute ray intersections with triangle meshes
or compute the closest point on the surface of a mesh with respect to one
or more query points.
It builds an internal acceleration structure to speed up those queries.

**Key Attributes & Methods:**

- `INVALID_ID`
- `add_triangles`
- `cast_rays`
- `compute_closest_points`
- `compute_distance`
- `compute_occupancy`
- `compute_signed_distance`
- `count_intersections`
- `create_rays_pinhole`
- `list_intersections`
- `test_occlusions`


<a id="introspect-open3d-t-geometry-trianglemesh"></a>
### `open3d.t.geometry.TriangleMesh`

```python
open3d.t.geometry.TriangleMesh: __init__(*args, **kwargs)
```

A triangle mesh contains vertices and triangles. The triangle mesh class stores
the attribute data in key-value maps. There are two maps: the vertex attributes
map, and the triangle attribute map.

The attributes of the triangle mesh have different levels::

    import open3d as o3d

**Key Attributes & Methods:**

- `bake_triangle_attr_textures`
- `bake_vertex_attr_textures`
- `boolean_difference`
- `boolean_intersection`
- `boolean_union`
- `clear`
- `clip_plane`
- `clone`
- `compute_ambient_occlusion`
- `compute_convex_hull`
- `compute_metrics`
- `compute_tangent_space`
- `compute_triangle_areas`
- `compute_triangle_normals`
- `compute_uvatlas`
- `compute_vertex_normals`
- `cpu`
- `create_arrow`
- `create_box`
- `create_cone`


<a id="introspect-open3d-core-tensor"></a>
### `open3d.core.Tensor`

```python
open3d.core.Tensor: __init__(*args, **kwargs)
```

A Tensor is a view of a data Blob with shape, stride, data_ptr.

**Key Attributes & Methods:**

- `T`
- `abs`
- `abs_`
- `add`
- `add_`
- `all`
- `allclose`
- `any`
- `append`
- `arange`
- `argmax`
- `argmin`
- `blob`
- `ceil`
- `clip`
- `clip_`
- `clone`
- `contiguous`
- `cos`
- `cos_`


<a id="introspect-open3d-core-dtype"></a>
### `open3d.core.Dtype`

```python
open3d.core.Dtype: __init__(self: open3d.pybind.core.Dtype, arg0: open3d.pybind.core.Dtype.DtypeCode, arg1: typing.SupportsInt | typing.SupportsIndex, arg2: str) -> None
```

Open3D data types.

**Key Attributes & Methods:**

- `Bool`
- `DtypeCode(*values)`
- `Float32`
- `Float64`
- `Int16`
- `Int32`
- `Int64`
- `Int8`
- `UInt16`
- `UInt32`
- `UInt64`
- `UInt8`
- `Undefined`
- `byte_code`
- `byte_size`


<a id="introspect-open3d-core-device"></a>
### `open3d.core.Device`

```python
open3d.core.Device: __init__(*args, **kwargs)
```

Device context specifying device type and device id.

**Key Attributes & Methods:**

- `CPU`
- `CUDA`
- `DeviceType(*values)`
- `SYCL`
- `get_id`
- `get_type`


<a id="introspect-open3d-io-read-triangle-mesh"></a>
### `open3d.io.read_triangle_mesh`

```python
open3d.io.read_triangle_mesh: read_triangle_mesh(filename: os.PathLike , enable_post_processing: bool = False, print_progress: bool = False) -> open3d.pybind.geometry.TriangleMesh
```

Function to read TriangleMesh from file

Args:
    filename (os.PathLike ): Path to file.
    enable_post_processing (bool, optional, default=False)
    print_progress (bool, optional, default=False): If set to true a progress bar is visualized in the console

<a id="introspect-open3d-io-write-triangle-mesh"></a>
### `open3d.io.write_triangle_mesh`

```python
open3d.io.write_triangle_mesh: write_triangle_mesh(filename: os.PathLike , mesh: open3d.pybind.geometry.TriangleMesh, write_ascii: bool = False, compressed: bool = False, write_vertex_normals: bool = True, write_vertex_colors: bool = True, write_triangle_uvs: bool = True, print_progress: bool = False) -> bool
```

Function to write TriangleMesh to file

Args:
    filename (os.PathLike ): Path to file.
    mesh (open3d.pybind.geometry.TriangleMesh): The ``TriangleMesh`` object for I/O
    write_ascii (bool, optional, default=False): Set to ``True`` to output in ascii format, otherwise binary format will be used.
    compressed (bool, optional, default=False): Set to ``True`` to write in compressed format.
