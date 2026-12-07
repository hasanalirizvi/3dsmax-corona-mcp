import os
from mcp.server.fastmcp import FastMCP
from max_bridge import MaxBridgeClient, MaxBridgeError, maxscript_templates

MAX_HOST = os.getenv("MAX_MCP_HOST", "127.0.0.1")
MAX_PORT = int(os.getenv("MAX_MCP_PORT", "9876"))

mcp = FastMCP(
    "3dsmax-corona-mcp",
    instructions=(
        "You control Autodesk 3ds Max (with Corona Renderer, V-Ray, and Physical shaders) "
        "through live MAXScript execution. Always inspect the scene first with get_scene_info "
        "before modifying objects or shaders."
    ),
)

client = MaxBridgeClient(host=MAX_HOST, port=MAX_PORT)


def _run(script: str) -> str:
    try:
        return client.execute_maxscript(script)
    except MaxBridgeError as exc:
        return f"ERROR: {exc}"


@mcp.tool()
def get_scene_info() -> str:
    """
    Inspect the active 3ds Max scene: returns active renderer (Corona, V-Ray, Arnold, etc.),
    object/light/camera counts, and a list of scene nodes.
    """
    return _run(maxscript_templates.get_scene_summary_script())


@mcp.tool()
def create_3d_object(
    obj_type: str = "box",
    name: str = "MCP_Object_01",
    width: float = 100.0,
    length: float = 100.0,
    height: float = 100.0,
    x: float = 0.0,
    y: float = 0.0,
    z: float = 0.0,
) -> str:
    """
    Create a 3D primitive mesh in 3ds Max.
    Args:
        obj_type: One of 'box', 'sphere', 'cylinder', or 'plane'.
        name: Unique node name in the 3ds Max scene.
        width: Width in current scene units.
        length: Length in current scene units.
        height: Height in current scene units.
        x, y, z: World-space coordinates.
    """
    script = maxscript_templates.create_primitive_script(
        obj_type=obj_type,
        name=name,
        width=width,
        length=length,
        height=height,
        x=x,
        y=y,
        z=z,
    )
    return _run(script)


@mcp.tool()
def build_architectural_room(
    room_name: str = "Studio_Room",
    width: float = 500.0,
    length: float = 600.0,
    height: float = 300.0,
    wall_thickness: float = 15.0,
) -> str:
    """
    Generate a complete enclosed architectural room shell (floor, ceiling, and 4 walls)
    grouped neatly in 3ds Max for interior visualization setups.
    """
    script = maxscript_templates.create_room_shell_script(
        room_name=room_name,
        width=width,
        length=length,
        height=height,
        wall_thickness=wall_thickness,
    )
    return _run(script)


@mcp.tool()
def assign_pbr_material(
    object_name: str,
    mat_name: str = "MCP_Material",
    r: int = 200,
    g: int = 200,
    b: int = 200,
    roughness: float = 0.35,
    metalness: float = 0.0,
    ior: float = 1.52,
) -> str:
    """
    Create and assign a physically based shader to an object in 3ds Max.
    Automatically creates CoronaPhysicalMtl if Corona is installed, VRayMtl if V-Ray
    is installed, or PhysicalMaterial as fallback.
    """
    script = maxscript_templates.assign_pbr_material_script(
        object_name=object_name,
        mat_name=mat_name,
        r=r,
        g=g,
        b=b,
        roughness=roughness,
        metalness=metalness,
        ior=ior,
    )
    return _run(script)


@mcp.tool()
def setup_lighting_rig(
    preset: str = "studio",
    intensity: float = 25.0,
    kelvin: int = 4500,
) -> str:
    """
    Configure architectural or studio lighting in 3ds Max using native Corona or V-Ray lights.
    Args:
        preset: 'studio' (warm/cool area key light) or 'sun_sky' (exterior daylight Sun + Sky).
        intensity: Light intensity multiplier.
        kelvin: Color temperature in Kelvin (e.g., 3200 warm, 5500 daylight).
    """
    script = maxscript_templates.setup_lighting_rig_script(
        preset=preset,
        intensity=intensity,
        kelvin=kelvin,
    )
    return _run(script)


@mcp.tool()
def create_camera(
    cam_name: str = "MCP_Cam_01",
    pos_x: float = 0.0,
    pos_y: float = -350.0,
    pos_z: float = 150.0,
    target_x: float = 0.0,
    target_y: float = 0.0,
    target_z: float = 100.0,
    focal_length_mm: float = 28.0,
) -> str:
    """
    Create a CoronaCam or Physical Camera at eye-level or custom coordinates,
    aim it at a target, and switch the active 3ds Max viewport to it.
    """
    script = maxscript_templates.create_camera_script(
        cam_name=cam_name,
        pos_x=pos_x,
        pos_y=pos_y,
        pos_z=pos_z,
        target_x=target_x,
        target_y=target_y,
        target_z=target_z,
        focal_length_mm=focal_length_mm,
    )
    return _run(script)


@mcp.tool()
def render_frame(
    output_path: str = "C:/Temp/mcp_render_preview.png",
    width: int = 1280,
    height: int = 720,
) -> str:
    """
    Trigger a production render in 3ds Max using the active renderer (Corona / V-Ray / Arnold)
    and save the output image to disk.
    """
    script = maxscript_templates.render_preview_script(
        output_path=output_path,
        width=width,
        height=height,
    )
    return _run(script)


@mcp.tool()
def run_custom_maxscript(script: str) -> str:
    """
    Execute arbitrary MAXScript inside 3ds Max for advanced modeling, modifiers,
    Chaos Scatter setups, or scene cleanup.
    """
    return _run(script)


if __name__ == "__main__":
    mcp.run(transport="stdio")
  
