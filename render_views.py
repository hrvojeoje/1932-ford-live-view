#!/usr/bin/env python3
"""
render_views.py — Blender headless renderer za 1932 Ford Coupe 1:14 Live-View

Generira u out-dir (npr. docs/models/):
  - render_3d.png     (realistični izometrijski 3D prikaz, Cycles CPU)
  - nacrt_front.png   (ortografski nacrt sprijeda, YZ ravnina, s mjerama)
  - tlocrt_top.png    (ortografski tlocrt odozgo, XY ravnina, s mjerama)
  - bokocrt_side.png  (ortografski bokocrt, XZ ravnina, s mjerama)

Pokretanje:
  blender --background --python render_views.py -- \
      --stl docs/models/latest.stl --out-dir docs/models
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


# Zaključane mjere 1:14 za kotiranje na tehničkim prikazima
DIM_LENGTH = 290.0
DIM_WIDTH = 68.0
DIM_HEIGHT = 26.5
DIM_WB = 227.0
DIM_FRONT_AXLE_X = 19.0
DIM_REAR_AXLE_X = 246.0
DIM_GROUND_Z = -33.0


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="Blender headless render + ortografske projekcije")
    parser.add_argument("--stl", required=True, type=Path, help="Putanja do binarnog STL modela")
    parser.add_argument("--out-dir", required=True, type=Path, help="Izlazni direktorij (docs/models)")
    parser.add_argument("--res-x", type=int, default=1280)
    parser.add_argument("--res-y", type=int, default=720)
    parser.add_argument("--samples", type=int, default=20)
    return parser.parse_args(argv)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_stl(stl_path: Path) -> bpy.types.Object:
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(stl_path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(stl_path))
    objs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not objs:
        raise RuntimeError(f"STL nema mesh geometrije: {stl_path}")
    if len(objs) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = "Model_1932_Ford"
    return obj


def world_bbox(obj: bpy.types.Object) -> tuple[Vector, Vector, Vector, Vector, list[Vector]]:
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    bmin = Vector((min(xs), min(ys), min(zs)))
    bmax = Vector((max(xs), max(ys), max(zs)))
    size = bmax - bmin
    center = (bmin + bmax) * 0.5
    return bmin, bmax, size, center, corners


def setup_material(obj: bpy.types.Object) -> None:
    mat = bpy.data.materials.new(name="SteelChassisMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.34, 0.39, 0.46, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.75
        bsdf.inputs["Roughness"].default_value = 0.32
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_ground_plane(center: Vector, size: Vector, z_level: float) -> bpy.types.Object:
    bpy.ops.mesh.primitive_plane_add(
        size=max(size.x, size.y, 350.0) * 2.5,
        location=(center.x, center.y, z_level),
    )
    plane = bpy.context.active_object
    plane.name = "GroundRef"
    mat = bpy.data.materials.new(name="GroundMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.08, 0.11, 0.16, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.78
        bsdf.inputs["Metallic"].default_value = 0.05
    plane.data.materials.append(mat)
    return plane


def setup_renderer(res_x: int, res_y: int, samples: int, bg_rgb=(0.06, 0.09, 0.15)) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
        bg.inputs["Strength"].default_value = 1.0


def update_ortho_render_settings(samples: int, bg_rgb=(0.09, 0.13, 0.21)) -> None:
    """Ažurira samo postojeći World (boja pozadine) i broj sampleova bez stvaranja novog World objekta."""
    scene = bpy.context.scene
    scene.cycles.samples = samples
    if scene.world and scene.world.use_nodes:
        bg = scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
            bg.inputs["Strength"].default_value = 1.0


def setup_lights(center: Vector, max_dim: float) -> None:
    def add_area(name: str, loc: tuple[float, float, float], energy: float, size: float, color=(1, 1, 1)):
        light_data = bpy.data.lights.new(name=name, type="AREA")
        light_data.energy = energy
        light_data.size = size
        light_data.color = color
        light_obj = bpy.data.objects.new(name=name, object_data=light_data)
        bpy.context.collection.objects.link(light_obj)
        light_obj.location = loc
        direction = center - light_obj.location
        light_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    add_area("KeyLight", (center.x - max_dim * 0.9, center.y - max_dim * 1.1, center.z + max_dim * 1.1), 1.8e6, max_dim * 0.9, (1.0, 0.98, 0.95))
    add_area("FillLight", (center.x + max_dim * 1.2, center.y + max_dim * 0.9, center.z + max_dim * 0.6), 9.0e5, max_dim * 1.2, (0.78, 0.88, 1.0))
    add_area("RimLight", (center.x + max_dim * 0.4, center.y - max_dim * 0.2, center.z + max_dim * 1.5), 7.5e5, max_dim * 0.7, (0.92, 0.96, 1.0))


def aim_camera(cam: bpy.types.Object, location: Vector, target: Vector, up: str = "Y") -> None:
    cam.location = location
    direction = target - location
    cam.rotation_euler = direction.to_track_quat("-Z", up).to_euler()


def project_to_pixel(scene: bpy.types.Scene, cam: bpy.types.Object, world_pt: Vector, res_x: int, res_y: int) -> tuple[int, int]:
    """Projicira 3D svjetsku točku u 2D piksel koordinate (ishodište gore-lijevo za Pillow)."""
    ndc = world_to_camera_view(scene, cam, world_pt)
    px = int(round(ndc.x * res_x))
    py = int(round((1.0 - ndc.y) * res_y))
    return px, py


def projected_bbox(
    scene: bpy.types.Scene,
    cam: bpy.types.Object,
    corners: list[Vector],
    res_x: int,
    res_y: int,
) -> tuple[int, int, int, int]:
    bpy.context.view_layer.update()
    pts = [project_to_pixel(scene, cam, c, res_x, res_y) for c in corners]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0 = max(16, min(xs))
    y0 = max(64, min(ys))
    x1 = min(res_x - 16, max(xs))
    y1 = min(res_y - 16, max(ys))
    return (x0, y0, x1, y1)


def get_font(size: int = 18):
    if not HAS_PIL:
        return None
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def annotate_ortho(
    img_path: Path,
    title: str,
    lines: list[str],
    dim_box: tuple[int, int, int, int] | None = None,
    dim_h_label: str = "",
    dim_v_label: str = "",
    extra_markers: list[tuple[int, int, str]] | None = None,
) -> None:
    if not HAS_PIL:
        print(f"[INFO] Pillow nije dostupan, preskačem tekstualne kote na {img_path.name}")
        return

    img = Image.open(img_path).convert("RGBA")
    draw = ImageDraw.Draw(img)
    w, h = img.size
    font_title = get_font(22)
    font_small = get_font(16)

    draw.rectangle([16, 16, w - 16, 56], fill=(15, 23, 42, 210), outline=(56, 189, 248, 220), width=2)
    draw.text((28, 24), title, fill=(248, 250, 252, 255), font=font_title)

    panel_h = 20 + 24 * len(lines)
    draw.rectangle([16, h - panel_h - 16, 540, h - 16], fill=(15, 23, 42, 210), outline=(71, 85, 105, 220), width=1)
    for i, text in enumerate(lines):
        draw.text((28, h - panel_h - 6 + i * 24), text, fill=(226, 232, 240, 255), font=font_small)

    if dim_box:
        x0, y0, x1, y1 = dim_box
        c = (56, 189, 248, 240)
        if dim_h_label:
            yh = min(h - panel_h - 32, y1 + 26)
            draw.line([(x0, yh), (x1, yh)], fill=c, width=2)
            draw.line([(x0, y1 + 6), (x0, yh + 6)], fill=c, width=1)
            draw.line([(x1, y1 + 6), (x1, yh + 6)], fill=c, width=1)
            draw.text(((x0 + x1) // 2 - 58, yh + 6), dim_h_label, fill=c, font=font_small)
        if dim_v_label:
            xv = min(w - 130, x1 + 24)
            draw.line([(xv, y0), (xv, y1)], fill=c, width=2)
            draw.line([(x1 + 6, y0), (xv + 6, y0)], fill=c, width=1)
            draw.line([(x1 + 6, y1), (xv + 6, y1)], fill=c, width=1)
            draw.text((xv + 8, (y0 + y1) // 2 - 10), dim_v_label, fill=c, font=font_small)

    if extra_markers:
        mc = (250, 204, 21, 240)
        for mx, my, label in extra_markers:
            draw.line([(mx, my - 22), (mx, my + 22)], fill=mc, width=2)
            draw.text((mx - 28, my - 42), label, fill=mc, font=font_small)

    img.convert("RGB").save(img_path, "PNG")


def main() -> int:
    args = parse_args()
    if not args.stl.exists():
        print(f"GREŠKA: STL ne postoji: {args.stl}", file=sys.stderr)
        return 1
    args.out_dir.mkdir(parents=True, exist_ok=True)

    clear_scene()
    scene = bpy.context.scene
    obj = import_stl(args.stl)
    setup_material(obj)
    bmin, bmax, size, center, corners = world_bbox(obj)
    max_dim = max(size.x, size.y, size.z, 10.0)
    ground_z = min(DIM_GROUND_Z, bmin.z - 0.5)

    ground = add_ground_plane(center, size, ground_z)
    setup_renderer(args.res_x, args.res_y, args.samples, bg_rgb=(0.06, 0.09, 0.15))
    setup_lights(center, max_dim)

    cam_data = bpy.data.cameras.new(name="MainCam")
    cam = bpy.data.objects.new(name="MainCam", object_data=cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    # 1) Realistični 3D prikaz (izometrija)
    cam_data.type = "PERSP"
    cam_data.lens = 48.0
    iso_loc = Vector((
        center.x - max_dim * 0.85,
        center.y - max_dim * 1.05,
        center.z + max_dim * 0.62,
    ))
    aim_camera(cam, iso_loc, center, up="Y")
    out_3d = args.out_dir / "render_3d.png"
    scene.render.filepath = str(out_3d)
    bpy.ops.render.render(write_still=True)
    print(f"Generirano: {out_3d}")

    # Ortografske projekcije — sakrijemo pod i ažuriramo postojeći World
    ground.hide_render = True
    update_ortho_render_settings(max(8, args.samples // 2), bg_rgb=(0.09, 0.13, 0.21))
    cam_data.type = "ORTHO"
    aspect = args.res_x / args.res_y

    def ortho_scale_for(span_h: float, span_v: float, margin: float = 1.45) -> float:
        return max(span_h, span_v * aspect) * margin

    # 2) Nacrt (sprijeda, -X prema +X, YZ ravnina)
    cam_data.ortho_scale = ortho_scale_for(size.y, size.z, 1.8)
    aim_camera(cam, Vector((bmin.x - max_dim * 1.5, center.y, center.z)), center, up="Y")
    front_box = projected_bbox(scene, cam, corners, args.res_x, args.res_y)
    out_front = args.out_dir / "nacrt_front.png"
    scene.render.filepath = str(out_front)
    bpy.ops.render.render(write_still=True)
    annotate_ortho(
        out_front,
        "NACRT SPRIJEDA (FRONT VIEW) — 1:14",
        [
            f"Izmjereno: Y={size.y:.1f} mm  Z={size.z:.1f} mm  (min Z={bmin.z:.1f} mm)",
            f"Zaključano: Širina {DIM_WIDTH:.1f} mm | Visina {DIM_HEIGHT:.1f} mm",
            f"Referenca tla: Z = {DIM_GROUND_Z:.1f} mm",
        ],
        dim_box=front_box,
        dim_h_label=f"{size.y:.1f} mm",
        dim_v_label=f"{size.z:.1f} mm",
    )
    print(f"Generirano: {out_front}")

    # 3) Tlocrt (odozgo, +Z prema -Z, XY ravnina)
    cam_data.ortho_scale = ortho_scale_for(size.x, size.y, 1.35)
    aim_camera(cam, Vector((center.x, center.y, bmax.z + max_dim * 1.5)), center, up="X")
    cam.rotation_euler = (0.0, 0.0, 0.0)
    top_box = projected_bbox(scene, cam, corners, args.res_x, args.res_y)
    top_fx, top_fy = project_to_pixel(scene, cam, Vector((DIM_FRONT_AXLE_X, center.y, center.z)), args.res_x, args.res_y)
    top_rx, top_ry = project_to_pixel(scene, cam, Vector((DIM_REAR_AXLE_X, center.y, center.z)), args.res_x, args.res_y)
    out_top = args.out_dir / "tlocrt_top.png"
    scene.render.filepath = str(out_top)
    bpy.ops.render.render(write_still=True)
    annotate_ortho(
        out_top,
        "TLOCRT (TOP VIEW) — 1:14",
        [
            f"Izmjereno: X={size.x:.1f} mm  Y={size.y:.1f} mm",
            f"Zaključano: {DIM_LENGTH:.1f} x {DIM_WIDTH:.1f} mm | WB = {DIM_WB:.1f} mm",
            f"Osovine: prednja X={DIM_FRONT_AXLE_X:.1f} mm | stražnja X={DIM_REAR_AXLE_X:.1f} mm",
        ],
        dim_box=top_box,
        dim_h_label=f"{size.x:.1f} mm",
        dim_v_label=f"{size.y:.1f} mm",
        extra_markers=[
            (top_fx, top_box[1], f"X={DIM_FRONT_AXLE_X:.0f}"),
            (top_rx, top_box[1], f"X={DIM_REAR_AXLE_X:.0f}"),
        ],
    )
    print(f"Generirano: {out_top}")

    # 4) Bokocrt (sa strane, -Y prema +Y, XZ ravnina)
    cam_data.ortho_scale = ortho_scale_for(size.x, size.z, 1.38)
    aim_camera(cam, Vector((center.x, bmin.y - max_dim * 1.5, center.z)), center, up="Y")
    side_box = projected_bbox(scene, cam, corners, args.res_x, args.res_y)
    side_fx, _ = project_to_pixel(scene, cam, Vector((DIM_FRONT_AXLE_X, center.y, center.z)), args.res_x, args.res_y)
    side_rx, _ = project_to_pixel(scene, cam, Vector((DIM_REAR_AXLE_X, center.y, center.z)), args.res_x, args.res_y)
    out_side = args.out_dir / "bokocrt_side.png"
    scene.render.filepath = str(out_side)
    bpy.ops.render.render(write_still=True)
    annotate_ortho(
        out_side,
        "BOKOCRT (SIDE VIEW) — 1:14",
        [
            f"Izmjereno: X={size.x:.1f} mm  Z={size.z:.1f} mm",
            f"WB = {DIM_WB:.1f} mm (X={DIM_FRONT_AXLE_X:.0f} .. X={DIM_REAR_AXLE_X:.0f} mm)",
            f"Tlo: Z = {DIM_GROUND_Z:.1f} mm | Visina šasije: {DIM_HEIGHT:.1f} mm",
        ],
        dim_box=side_box,
        dim_h_label=f"{size.x:.1f} mm (WB {DIM_WB:.0f})",
        dim_v_label=f"{size.z:.1f} mm",
        extra_markers=[
            (side_fx, side_box[1], f"X={DIM_FRONT_AXLE_X:.0f}"),
            (side_rx, side_box[1], f"X={DIM_REAR_AXLE_X:.0f}"),
        ],
    )
    print(f"Generirano: {out_side}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
