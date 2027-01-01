"""Overlay Studio - Custom project save/load/export + composition builder.

A custom project is a folder in %APPDATA%/OverlayStudio/CustomOverlays/<slug>/ with:
  overlay.json  - formatVersion 1, id (custom-<slug>), name, entry=index.html, window
  project.json  - objects[] with assetId,x,y,scale,rotation,opacity,animation,z + version
  index.html    - generated standalone overlay: transparent, positions each sprite
  preview.svg   - thumbnail for the Custom Overlay gallery
"""
import os, sys, json, re, shutil

from src import paths

STATE_DIR = paths.state_dir()
CUSTOM_DIR = paths.custom_dir()
PROJECT_VERSION = 1

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; user-select: none; }}
html, body {{ width: 100%; height: 100%; overflow: hidden; background: transparent; pointer-events: none; }}
.object {{ position: absolute; pointer-events: none; }}
.pixel {{ image-rendering: pixelated; shape-rendering: crispEdges; display: block; }}
@keyframes os-walk {{ 0%,100% {{ transform: translateX(0); }} 50% {{ transform: translateX({walk_span}px); }} }}
@keyframes os-hop {{ 0%,100% {{ transform: translateY(0); }} 40% {{ transform: translateY(-10px); }} }}
@keyframes os-drift {{ 0% {{ transform: translate(0,0) scale(1); }} 33% {{ transform: translate(25px,-12px) scale(1.05); }} 66% {{ transform: translate(-15px,-4px) scale(0.95); }} 100% {{ transform: translate(40px,-16px) scale(1.02); }} }}
@keyframes os-fly {{ 0% {{ transform: translate(0,0); }} 100% {{ transform: translate({fly_span}px,-20px); }} }}
.anim-walk {{ animation: os-walk 8s ease-in-out infinite; }}
.anim-hop {{ animation: os-hop 0.4s infinite ease-in-out; }}
.anim-drift {{ animation: os-drift 4s infinite ease-in-out alternate; }}
.anim-fly {{ animation: os-fly 7s linear infinite; }}
</style>
</head>
<body>
{objects}
</body>
</html>"""

OBJ_TEMPLATE = ('<div class="object{anim_cls}" style="left:{x}px; top:{y}px; '
                'transform: rotate({rot}deg); opacity:{op}; z-index:{z};">{svg}</div>')


def slugify(name):
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-")
    return slug or "project"


def _svg_for(asset):
    # Strip width/height attrs; keep viewBox so scale works via CSS
    svg = asset["svg"]
    svg = re.sub(r'\swidth="[^"]*"', "", svg, count=1)
    svg = re.sub(r'\sheight="[^"]*"', "", svg, count=1)
    return svg


def build_objects_html(objects):
    parts = []
    for o in objects:
        asset = _asset(o["assetId"])
        if asset is None:
            continue
        w = asset["w"] * o.get("scale", 1.0)
        h = asset["h"] * o.get("scale", 1.0)
        svg = _svg_for(asset)
        svg = re.sub(r"<svg ", f'<svg width="{w:.0f}" height="{h:.0f}" ', svg, count=1)
        anim = o.get("animation") or ""
        anim_cls = (" anim-" + anim) if anim in ("walk", "hop", "drift", "fly") else ""
        parts.append(OBJ_TEMPLATE.format(
            anim_cls=anim_cls, x=int(o["x"]), y=int(o["y"]),
            rot=o.get("rotation", 0), op=o.get("opacity", 1.0),
            z=int(o.get("z", 0)), svg=svg))
    return "\n".join(parts)


def _asset(asset_id):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from asset_library import get
    return get(asset_id)


def max_spans(objects):
    walk_span = fly_span = 0
    for o in objects:
        a = (o.get("animation") or "")
        if a == "walk":
            walk_span = max(walk_span, 120)
        if a == "fly":
            fly_span = max(fly_span, 200)
    return walk_span, fly_span


def save_project(name, objects, base_dir=None):
    """Write a complete custom overlay project. Returns (id, folder_path)."""
    slug = slugify(name)
    base = base_dir or CUSTOM_DIR
    out = os.path.join(base, slug)
    os.makedirs(out, exist_ok=True)

    overlay = {
        "formatVersion": PROJECT_VERSION,
        "id": f"custom-{slug}",
        "name": name,
        "version": "1.0.0",
        "category": "custom",
        "description": f"Manual Studio composition ({len(objects)} objects)",
        "author": "Overlay Studio user",
        "entry": "index.html",
        "window": {"width": 1920, "height": 400, "clickThrough": True},
        "props": {},
    }
    with open(os.path.join(out, "overlay.json"), "w", encoding="utf-8") as f:
        json.dump(overlay, f, indent=2)

    project = {"projectVersion": PROJECT_VERSION, "name": name, "objects": objects}
    with open(os.path.join(out, "project.json"), "w", encoding="utf-8") as f:
        json.dump(project, f, indent=2)

    walk_span, fly_span = max_spans(objects)
    html = HTML_TEMPLATE.format(
        title=name,
        objects=build_objects_html(objects),
        walk_span=walk_span, fly_span=fly_span)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)

    write_preview(out, name, objects)
    return overlay["id"], out


def write_preview(out_dir, name, objects):
    """Render a thumbnail SVG from placed objects."""
    W, H = 240, 140
    parts = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">',
             f'<rect width="{W}" height="{H}" fill="#101218"/>']
    xs = [o["x"] for o in objects] or [0]
    ys = [o["y"] for o in objects] or [0]
    min_x, min_y = min(xs), min(ys)
    for o in objects[:40]:
        asset = _asset(o["assetId"])
        if asset is None:
            continue
        scale = 0.5 * o.get("scale", 1.0)
        w, h = asset["w"] * scale, asset["h"] * scale
        if w > W or h > H:
            scale *= min(W / (asset["w"] * o.get("scale", 1.0)), H / (asset["h"] * o.get("scale", 1.0)))
            scale *= 0.45
            w, h = asset["w"] * scale, asset["h"] * scale
        px = min(max((o["x"] - min_x) * scale, 4), W - w - 4)
        py = min(max((o["y"] - min_y) * scale, 4), H - h - 4)
        svg = _svg_for(asset)
        svg = re.sub(r"<svg ", f'<svg x="{px:.0f}" y="{py:.0f}" width="{w:.0f}" height="{h:.0f}" ', svg, count=1)
        svg = svg.replace("<svg ", '<svg style="position:absolute" ', 1) if False else svg
        parts.append(f'<g transform="translate({px:.0f},{py:.0f})">{svg}</g>')
    parts.append("</svg>")
    with open(os.path.join(out_dir, "preview.svg"), "w", encoding="utf-8") as f:
        f.write("\n".join(parts))


def load_project(folder_path):
    """Load a saved project. Returns project dict or raises ValueError."""
    pj = os.path.join(folder_path, "project.json")
    if not os.path.isfile(pj):
        raise ValueError("missing project.json")
    with open(pj, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("invalid project.json")
    ver = data.get("projectVersion", 0)
    if ver > PROJECT_VERSION:
        raise ValueError(f"project version {ver} is newer than supported {PROJECT_VERSION}")
    objs = data.get("objects", [])
    if not isinstance(objs, list):
        raise ValueError("objects must be a list")
    clean = []
    for o in objs:
        if not isinstance(o, dict) or "assetId" not in o or _asset(o["assetId"]) is None:
            continue  # skip unknown/missing assets gracefully
        clean.append({
            "assetId": o["assetId"],
            "x": float(o.get("x", 0)), "y": float(o.get("y", 0)),
            "scale": float(o.get("scale", 1.0)),
            "rotation": float(o.get("rotation", 0)),
            "opacity": float(o.get("opacity", 1.0)),
            "animation": o.get("animation") or "",
            "z": int(o.get("z", 0)),
        })
    data["objects"] = clean
    data["folder"] = folder_path

    # Try to get the actual overlay ID from overlay.json
    manifest_path = os.path.join(folder_path, "overlay.json")
    oid = os.path.basename(folder_path)
    if os.path.isfile(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                mdata = json.load(f)
                oid = mdata.get("id", oid)
        except Exception:
            pass
    data["overlay_id"] = oid
    return data


def list_projects():
    out = []
    if not os.path.isdir(CUSTOM_DIR):
        return out
    for folder in sorted(os.listdir(CUSTOM_DIR)):
        fp = os.path.join(CUSTOM_DIR, folder)
        if not os.path.isdir(fp):
            continue
        # Accept both project.json (Studio compositions) and overlay.json (user overlays)
        has_project = os.path.isfile(os.path.join(fp, "project.json"))
        has_overlay = os.path.isfile(os.path.join(fp, "overlay.json"))
        if has_project:
            try:
                out.append(load_project(fp))
            except Exception as e:
                print(f"[custom] skip {folder}: {e}")
        elif has_overlay:
            # Load as overlay project without objects
            try:
                with open(os.path.join(fp, "overlay.json"), "r", encoding="utf-8") as f:
                    mdata = json.load(f)
                preview_path = os.path.join(fp, "preview.svg")
                data = {
                    "projectVersion": PROJECT_VERSION,
                    "name": mdata.get("name", folder),
                    "objects": [],
                    "folder": fp,
                    "preview_path": preview_path if os.path.exists(preview_path) else None,
                    "overlay_id": mdata.get("id", f"custom-{folder}"),
                }
                out.append(data)
            except Exception as e:
                print(f"[custom] skip {folder}: {e}")
    return out


def delete_project(slug):
    fp = os.path.join(CUSTOM_DIR, slug)
    if os.path.isdir(fp):
        shutil.move(fp, fp + ".deleted-" + str(os.getpid()))  # safe, recoverable


def export_project(slug, dest_dir):
    src = os.path.join(CUSTOM_DIR, slug)
    if not os.path.isdir(src):
        raise ValueError("project not found")
    dst = os.path.join(dest_dir, slug)
    shutil.copytree(src, dst, dirs_exist_ok=True)
    return dst
