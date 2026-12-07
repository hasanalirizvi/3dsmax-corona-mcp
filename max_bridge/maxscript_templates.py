def _escape_ms_string(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def get_scene_summary_script() -> str:
    return """
(
    local rendererName = (classOf renderers.current) as string
    local objCount = objects.count
    local lightCount = lights.count
    local camCount = cameras.count
    local objNames = #()
    local maxList = amin #(objects.count, 40)
    for i = 1 to maxList do (
        append objNames (objects[i].name + " [" + ((classOf objects[i]) as string) + "]")
    )
    local joined = ""
    for i = 1 to objNames.count do (
        joined += objNames[i]
        if i < objNames.count do joined += ", "
    )
    "Renderer: " + rendererName +
    " | Total Objects: " + (objCount as string) +
    " | Lights: " + (lightCount as string) +
    " | Cameras: " + (camCount as string) +
    " | Scene Nodes: [" + joined + "]"
)
"""


def create_primitive_script(
    obj_type: str,
    name: str,
    width: float,
    length: float,
    height: float,
    x: float,
    y: float,
    z: float,
) -> str:
    safe_name = _escape_ms_string(name)
    kind = obj_type.lower().strip()

    if kind == "sphere":
        radius = max(width, length, height) / 2.0
        creation_expr = f'Sphere radius:{radius} segs:32 pos:[{x},{y},{z}] name:"{safe_name}"'
    elif kind == "cylinder":
        radius = max(width, length) / 2.0
        creation_expr = f'Cylinder radius:{radius} height:{height} sides:32 pos:[{x},{y},{z}] name:"{safe_name}"'
    elif kind == "plane":
        creation_expr = f'Plane width:{width} length:{length} pos:[{x},{y},{z}] name:"{safe_name}"'
    else:
        creation_expr = f'Box width:{width} length:{length} height:{height} pos:[{x},{y},{z}] name:"{safe_name}"'

    return f"""
(
    local existing = getNodeByName "{safe_name}"
    if existing != undefined do delete existing
    local obj = {creation_expr}
    select obj
    "Created " + ((classOf obj) as string) + " '" + obj.name + "' at " + (obj.pos as string)
)
"""


def create_room_shell_script(
    room_name: str,
    width: float,
    length: float,
    height: float,
    wall_thickness: float,
) -> str:
    safe_prefix = _escape_ms_string(room_name)
    half_w = width / 2.0
    half_l = length / 2.0
    half_t = wall_thickness / 2.0

    return f"""
(
    local grpName = "{safe_prefix}"
    local createdNodes = #()

    local floorNode = Box width:{width} length:{length} height:{wall_thickness} pos:[0, 0, -{wall_thickness}] name:(grpName + "_Floor")
    local ceilNode  = Box width:{width} length:{length} height:{wall_thickness} pos:[0, 0, {height}] name:(grpName + "_Ceiling")
    local wallBack  = Box width:{width + wall_thickness * 2} length:{wall_thickness} height:{height} pos:[0, {half_l + half_t}, 0] name:(grpName + "_Wall_Back")
    local wallFront = Box width:{width + wall_thickness * 2} length:{wall_thickness} height:{height} pos:[0, -{half_l + half_t}, 0] name:(grpName + "_Wall_Front")
    local wallLeft  = Box width:{wall_thickness} length:{length} height:{height} pos:[-{half_w + half_t}, 0, 0] name:(grpName + "_Wall_Left")
    local wallRight = Box width:{wall_thickness} length:{length} height:{height} pos:[{half_w + half_t}, 0, 0] name:(grpName + "_Wall_Right")

    append createdNodes floorNode
    append createdNodes ceilNode
    append createdNodes wallBack
    append createdNodes wallFront
    append createdNodes wallLeft
    append createdNodes wallRight

    group createdNodes name:grpName
    "Created architectural room shell '" + grpName + "' (" + ({width} as string) + " x " + ({length} as string) + " x " + ({height} as string) + ")"
)
"""


def assign_pbr_material_script(
    object_name: str,
    mat_name: str,
    r: int,
    g: int,
    b: int,
    roughness: float,
    metalness: float,
    ior: float,
) -> str:
    safe_obj = _escape_ms_string(object_name)
    safe_mat = _escape_ms_string(mat_name)
    r_clamped = max(0, min(255, int(r)))
    g_clamped = max(0, min(255, int(g)))
    b_clamped = max(0, min(255, int(b)))
    rough_clamped = max(0.0, min(1.0, float(roughness)))
    gloss_clamped = round(1.0 - rough_clamped, 4)
    metal_clamped = max(0.0, min(1.0, float(metalness)))

    return f"""
(
    local targetObj = getNodeByName "{safe_obj}"
    if targetObj == undefined then (
        throw ("Object not found in scene: {safe_obj}")
    )

    local col = color {r_clamped} {g_clamped} {b_clamped}
    local mat = undefined
    local shaderType = "PhysicalMaterial"

    if (classOf CoronaPhysicalMtl) != UndefinedClass then (
        mat = CoronaPhysicalMtl name:"{safe_mat}"
        mat.baseColor = col
        mat.baseRoughness = {rough_clamped}
        mat.metalnessMode = if {metal_clamped} > 0.5 then 1 else 0
        mat.baseIor = {ior}
        shaderType = "CoronaPhysicalMtl"
    ) else if (classOf VRayMtl) != UndefinedClass then (
        mat = VRayMtl name:"{safe_mat}"
        mat.Diffuse = col
        mat.reflection = color 255 255 255
        mat.reflection_glossiness = {gloss_clamped}
        mat.reflection_ior = {ior}
        mat.metalness = {metal_clamped}
        shaderType = "VRayMtl"
    ) else (
        mat = PhysicalMaterial name:"{safe_mat}"
        mat.base_color = col
        mat.roughness = {rough_clamped}
        mat.metalness = {metal_clamped}
        mat.ior = {ior}
    )

    targetObj.material = mat
    "Assigned " + shaderType + " '" + mat.name + "' to '" + targetObj.name + "'"
)
"""


def setup_lighting_rig_script(
    preset: str,
    intensity: float,
    kelvin: int,
) -> str:
    mode = preset.lower().strip()
    temp_val = max(2000, min(10000, int(kelvin)))

    if mode == "sun_sky":
        return f"""
(
    local created = ""
    if (classOf CoronaSun) != UndefinedClass then (
        local oldSun = getNodeByName "MCP_CoronaSun"
        if oldSun != undefined do delete oldSun
        local sunObj = CoronaSun name:"MCP_CoronaSun" pos:[400, -400, 500] target:(Targetobject pos:[0,0,0])
        sunObj.intensity = {intensity}
        sunObj.sizeMultiplier = 2.0
        if (classOf CoronaSky) != UndefinedClass do (
            environmentMap = CoronaSky()
            useEnvironmentMap = true
        )
        created = "CoronaSun + CoronaSky environment"
    ) else if (classOf VRaySun) != UndefinedClass then (
        local oldSun = getNodeByName "MCP_VRaySun"
        if oldSun != undefined do delete oldSun
        local sunObj = VRaySun name:"MCP_VRaySun" pos:[400, -400, 500] target:(Targetobject pos:[0,0,0])
        sunObj.intensity_multiplier = {intensity}
        if (classOf VRaySky) != UndefinedClass do (
            environmentMap = VRaySky()
            useEnvironmentMap = true
        )
        created = "VRaySun + VRaySky environment"
    ) else (
        local oldSun = getNodeByName "MCP_DirectLight"
        if oldSun != undefined do delete oldSun
        local lgt = TargetDirectionallight name:"MCP_DirectLight" pos:[400, -400, 500] target:(Targetobject pos:[0,0,0])
        lgt.multiplier = {intensity}
        created = "Standard TargetDirectionalLight"
    )
    "Lighting rig configured: " + created
)
"""

    return f"""
(
    local created = ""
    if (classOf CoronaLight) != UndefinedClass then (
        local oldKey = getNodeByName "MCP_CoronaKeyLight"
        if oldKey != undefined do delete oldKey
        local keyLight = CoronaLight name:"MCP_CoronaKeyLight" pos:[-180, -220, 240] target:(Targetobject pos:[0,0,80])
        keyLight.shape = 1
        keyLight.width = 140
        keyLight.height = 140
        keyLight.intensity = {intensity}
        keyLight.colorMode = 1
        keyLight.blackbodyTemp = {temp_val}
        created = "CoronaLight Area Key (" + ({temp_val} as string) + "K)"
    ) else if (classOf VRayLight) != UndefinedClass then (
        local oldKey = getNodeByName "MCP_VRayKeyLight"
        if oldKey != undefined do delete oldKey
        local keyLight = VRayLight name:"MCP_VRayKeyLight" pos:[-180, -220, 240]
        keyLight.type = 0
        keyLight.size0 = 70
        keyLight.size1 = 70
        keyLight.multiplier = {intensity}
        keyLight.color_mode = 1
        keyLight.color_temperature = {temp_val}
        created = "VRayLight Plane Key (" + ({temp_val} as string) + "K)"
    ) else (
        local oldKey = getNodeByName "MCP_OmniKey"
        if oldKey != undefined do delete oldKey
        local keyLight = Omnilight name:"MCP_OmniKey" pos:[-180, -220, 240]
        keyLight.multiplier = {intensity}
        created = "Standard Omni Key Light"
    )
    "Studio lighting configured: " + created
)
"""


def create_camera_script(
    cam_name: str,
    pos_x: float,
    pos_y: float,
    pos_z: float,
    target_x: float,
    target_y: float,
    target_z: float,
    focal_length_mm: float,
) -> str:
    safe_cam = _escape_ms_string(cam_name)
    return f"""
(
    local oldCam = getNodeByName "{safe_cam}"
    if oldCam != undefined do delete oldCam

    local camObj = undefined
    local camLabel = "PhysicalCamera"

    if (classOf CoronaCam) != UndefinedClass then (
        camObj = CoronaCam name:"{safe_cam}" pos:[{pos_x},{pos_y},{pos_z}] target:(Targetobject pos:[{target_x},{target_y},{target_z}])
        camObj.focalLength = {focal_length_mm}
        camLabel = "CoronaCam"
    ) else (
        camObj = Physical_Camera name:"{safe_cam}" pos:[{pos_x},{pos_y},{pos_z}] target:(Targetobject pos:[{target_x},{target_y},{target_z}])
        camObj.focal_length = {focal_length_mm}
    )

    viewport.setCamera camObj
    "Created " + camLabel + " '" + camObj.name + "' (" + ({focal_length_mm} as string) + "mm) and set as active viewport"
)
"""


def render_preview_script(
    output_path: str,
    width: int,
    height: int,
) -> str:
    safe_path = _escape_ms_string(output_path)
    w = max(160, min(3840, int(width)))
    h = max(120, min(2160, int(height)))
    return f"""
(
    renderWidth = {w}
    renderHeight = {h}
    local bmp = render outputwidth:{w} outputheight:{h} outputfile:"{safe_path}" vfb:true
    if bmp != undefined do close bmp
    "Render completed and saved to: {safe_path} (" + ({w} as string) + "x" + ({h} as string) + ")"
)
"""
  
