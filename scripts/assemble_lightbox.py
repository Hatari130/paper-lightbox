"""
Universal Multi-Layer Paper-Cut Lightbox Assembler (OpenCV + vtracer)
Turns per-layer B&W stencils (and/or procedural sky/vellum layers) into:
  - Laser-cuttable SVGs (svg_layers/*.svg) with zero floating islands & 3D relief layers
  - Warm-backlit composite SVG preview (svg_layers/preview_all_layers.svg)
  - Web bundle (layers_data.js) + interactive Three.js 3D viewer (index.html) & 2D inspector (layers_inspect.html)

Usage:
  python assemble_lightbox.py --config <project.json>
"""

import argparse
import json
import math
import os
import re
import shutil
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import cv2
import numpy as np
import vtracer


def imread_u(path: str) -> np.ndarray:
    buf = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(f"Cannot decode image: {path}")
    return img


def trace_mask_paths(mask: np.ndarray, filter_speckle: int = 6) -> list:
    """Vectorize binary mask (255 = paper) via vtracer; returns verbatim (d, transform) tuples."""
    inv = np.where(mask > 127, 0, 255).astype(np.uint8)
    ok, png_buf = cv2.imencode(".png", inv)
    if not ok:
        raise RuntimeError("cv2.imencode failed")
    cfg = vtracer.Config.bw()
    cfg.filter_speckle = filter_speckle
    cfg.corner_threshold = 55
    cfg.length_threshold = 3.5
    cfg.splice_threshold = 45
    cfg.path_precision = 2
    svg_str = cfg.convert_bytes(png_buf.tobytes(), format="png")
    root = ET.fromstring(svg_str.encode("utf-8"))
    out = []
    for elem in root.iter():
        if elem.tag.endswith("path"):
            d = elem.attrib.get("d", "").strip()
            tr = elem.attrib.get("transform", "").strip()
            if d:
                out.append((d, tr))
    return out


def add_frame_mask(mask: np.ndarray, border_px: int) -> np.ndarray:
    out = mask.copy()
    out[:border_px, :] = 255
    out[-border_px:, :] = 255
    out[:, :border_px] = 255
    out[:, -border_px:] = 255
    return out


def keep_connected_to_frame(mask: np.ndarray, layer_id: str = "") -> np.ndarray:
    """Enforce zero floating islands: keep only paper connected to the outer frame, with >5% loss warning."""
    before = int((mask > 0).sum())
    _, labels = cv2.connectedComponents(mask, connectivity=8)
    border = (
        set(np.unique(labels[0, :]))
        | set(np.unique(labels[-1, :]))
        | set(np.unique(labels[:, 0]))
        | set(np.unique(labels[:, -1]))
    )
    border.discard(0)
    kept = (np.isin(labels, list(border)).astype(np.uint8)) * 255
    after = int((kept > 0).sum())
    if before > 0:
        lost_pct = (before - after) * 100.0 / before
        if lost_pct > 5.0:
            print(f"  [WARN] {layer_id}: island filter dropped {lost_pct:.1f}% of paper ({before - after} px) — check close_k or enable auto_bridge!")
    return kept


def bridge_enclosed_islands(mask: np.ndarray, half_w: int = 3, max_gap: int = 36) -> np.ndarray:
    """
    Universal laser-cutting bridge primitive: connects enclosed white islands (character faces,
    letter counters like 'O'/'0', petals, rosettes) to surrounding paper via thin bridges so
    zero floating islands are lost when interior lineart is cut through.
    """
    out = mask.copy()
    h, w = out.shape
    for _ in range(3):
        num, labels, stats, _ = cv2.connectedComponentsWithStats(out, connectivity=8)
        grounded = (
            set(np.unique(labels[0, :]))
            | set(np.unique(labels[-1, :]))
            | set(np.unique(labels[:, 0]))
            | set(np.unique(labels[:, -1]))
        )
        grounded.discard(0)
        changed = False
        for i in range(1, num):
            if i in grounded or stats[i, cv2.CC_STAT_AREA] < 40:
                continue
            x0, y0 = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP]
            bw_i, bh_i = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
            cx, cy = int(round(x0 + bw_i * 0.5)), int(round(y0 + bh_i * 0.52))
            # Bridge downward to grounded support if nearby
            for step in range(1, max_gap + 1):
                ny = y0 + bh_i - 1 + step
                if ny >= h:
                    break
                if labels[ny, cx] != 0 and labels[ny, cx] != i:
                    out[y0 + bh_i - 1:ny + 1, max(0, cx - half_w):min(w, cx + half_w + 1)] = 255
                    changed = True
                    break
            # Bridge horizontally left & right across thin cutout outlines
            for direction, sx in [(-1, x0), (1, x0 + bw_i - 1)]:
                for step in range(1, max_gap + 1):
                    nx = sx + direction * step
                    if nx < 0 or nx >= w:
                        break
                    if labels[cy, nx] != 0 and labels[cy, nx] != i:
                        bx0, bx1 = min(sx, nx), max(sx, nx)
                        out[max(0, cy - half_w):min(h, cy + half_w + 1), bx0:bx1 + 1] = 255
                        changed = True
                        break
        if not changed:
            break
    return out


def extract_exterior_solid(binary_white: np.ndarray, close_k: int = 9, exterior_seeds: list = None) -> tuple:
    """Seal thin edge-touching ink lines before flood-filling exterior black background."""
    h, w = binary_white.shape
    sealed = cv2.morphologyEx(
        binary_white,
        cv2.MORPH_CLOSE,
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_k, close_k)),
    )
    ff = sealed.copy()
    mask = np.zeros((h + 2, w + 2), dtype=np.uint8)
    seeds = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    if exterior_seeds:
        for sx_f, sy_f in exterior_seeds:
            seeds.append((max(0, min(w - 1, int(round(sx_f * w)))), max(0, min(h - 1, int(round(sy_f * h))))))
    for sx, sy in seeds:
        if ff[sy, sx] == 0:
            cv2.floodFill(ff, mask, (sx, sy), 128)
    exterior = (ff == 128)
    solid = (~exterior).astype(np.uint8) * 255
    interior = ((~exterior) & (binary_white == 0)).astype(np.uint8) * 255
    return solid, interior


def place_stencil(img: np.ndarray, cw: int, ch: int, placement: dict) -> np.ndarray:
    """Resize/crop and place stencil onto (ch, cw) canvas."""
    thresh = int(placement.get("threshold", 140))
    bw = (img > thresh).astype(np.uint8) * 255
    if placement.get("crop_border_frac"):
        f = float(placement["crop_border_frac"])
        h0, w0 = bw.shape
        bw = bw[int(h0 * f):int(h0 * (1 - f)), int(w0 * f):int(w0 * (1 - f))]
    if placement.get("tight_crop", False):
        ys, xs = np.where(bw > 0)
        if len(ys) > 0:
            bw = bw[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

    mode = placement.get("mode", "stretch")
    if mode == "stretch":
        canvas = cv2.resize(bw, (cw, ch), interpolation=cv2.INTER_AREA)
        return (canvas > 127).astype(np.uint8) * 255

    # fit_height mode: preserve aspect ratio and place centered at (cx_frac, cy_frac)
    sh, sw = bw.shape
    target_h = int(round(ch * float(placement.get("height_frac", 0.65))))
    target_w = int(round(sw * target_h / max(1, sh)))
    resized = cv2.resize(bw, (target_w, target_h), interpolation=cv2.INTER_AREA)
    cx = int(round(cw * float(placement.get("cx_frac", 0.5))))
    cy = int(round(ch * float(placement.get("cy_frac", 0.55))))
    canvas = np.zeros((ch, cw), dtype=np.uint8)
    x0, y0 = cx - target_w // 2, cy - target_h // 2
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    rw, rh = min(target_w - sx0, cw - dx0), min(target_h - sy0, ch - dy0)
    if rw > 0 and rh > 0:
        canvas[dy0:dy0 + rh, dx0:dx0 + rw] = resized[sy0:sy0 + rh, sx0:sx0 + rw]
    return (canvas > 127).astype(np.uint8) * 255


def classify_interior(interior: np.ndarray, rule: dict, cw: int, ch: int) -> tuple:
    """
    Split interior black features into:
      - cutout_holes: true glowing holes punched through base paper (lights, windows, stars)
      - relief_mask:  raised 3D paper relief / dark-shadow character details (eyes, planks, snow lines)
    rule.mode:
      - 'all_cutout': all interior black is cut through
      - 'all_relief': all interior black becomes 3D relief (base stays solid)
      - 'smart_bulbs': compact round shapes in optional y_min_frac..y_max_frac become cutouts, rest become relief
    """
    mode = rule.get("mode", "all_cutout")
    if mode == "all_cutout":
        return interior.copy(), np.zeros_like(interior)
    if mode == "all_relief":
        return np.zeros_like(interior), interior.copy()

    y_min = ch * float(rule.get("y_min_frac", 0.0))
    y_max = ch * float(rule.get("y_max_frac", 1.0))
    min_area = int(rule.get("min_area", 60))
    max_area = int(rule.get("max_area", 2800))
    max_aspect = float(rule.get("max_aspect", 1.6))
    min_fill = float(rule.get("min_fill", 0.52))

    num_c, lbl_c, stats_c, cents_c = cv2.connectedComponentsWithStats(interior, connectivity=8)
    holes = np.zeros_like(interior)
    relief = np.zeros_like(interior)
    hole_cnt = 0
    for i in range(1, num_c):
        area = stats_c[i, cv2.CC_STAT_AREA]
        bw = stats_c[i, cv2.CC_STAT_WIDTH]
        bh = stats_c[i, cv2.CC_STAT_HEIGHT]
        _, cy = cents_c[i]
        if area < 15:
            continue
        aspect = max(bw, bh) / max(1, min(bw, bh))
        fill_ratio = area / max(1, bw * bh)
        if y_min <= cy <= y_max and min_area <= area <= max_area and aspect <= max_aspect and fill_ratio >= min_fill:
            holes[lbl_c == i] = 255
            hole_cnt += 1
        else:
            relief[lbl_c == i] = 255
    print(f"    smart_bulbs: {hole_cnt} glowing cutouts, relief px={int((relief > 0).sum())}")
    return holes, relief


def main():
    ap = argparse.ArgumentParser(description="Assemble multi-layer Paper-Cut Lightbox SVGs + 3D Web Viewer")
    ap.add_argument("--config", required=True, help="Path to project.json")
    args = ap.parse_args()

    with open(args.config, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    out_dir = os.path.dirname(os.path.abspath(args.config))
    svg_dir = os.path.join(out_dir, "svg_layers")
    os.makedirs(svg_dir, exist_ok=True)
    for fn in os.listdir(svg_dir):
        if fn.endswith(".svg"):
            os.remove(os.path.join(svg_dir, fn))

    W = int(cfg.get("width", 600))
    H = int(cfg.get("height", 720))
    M = int(cfg.get("margin", 14))
    S = int(cfg.get("supersample", 2))
    CW, CH = W * S, H * S
    width_mm = cfg.get("width_mm", round(W * 0.25))
    height_mm = cfg.get("height_mm", round(H * 0.25))

    bundle = []
    preview_groups = []

    for lcfg in cfg["layers"]:
        lid = lcfg["id"]
        lname = lcfg["name"]
        en_name = lcfg.get("en_name", lid)
        color = lcfg.get("color", "#f4f2ec")
        craft_color = lcfg.get("craftColor", color)
        is_vellum = bool(lcfg.get("vellum", False))
        opacity = float(lcfg.get("opacity", 0.84 if is_vellum else 1.0))

        base_items, relief_items, accent_items = [], [], []
        is_scaled = True

        if lcfg.get("type", "stencil") == "raw_svg_paths":
            is_scaled = False
            base_items = lcfg.get("paths", [])
            relief_items = lcfg.get("relief_paths", [])
            accent_items = lcfg.get("accent_paths", [])
        else:
            img_path = lcfg["stencil"]
            if not os.path.isabs(img_path):
                img_path = os.path.join(out_dir, img_path)
            raw = imread_u(img_path)
            placed = place_stencil(raw, CW, CH, lcfg.get("placement", {}))
            solid, interior = extract_exterior_solid(
                placed,
                close_k=int(lcfg.get("close_k", 9)),
                exterior_seeds=lcfg.get("exterior_seeds"),
            )

            # Optional grounding plinth to bottom frame
            if lcfg.get("ground_to_bottom", False):
                ys = np.where(solid > 0)[0]
                if len(ys) > 0:
                    y_bot = int(ys.max())
                    row_xs = np.where(solid[max(0, y_bot - 40), :] > 0)[0]
                    if len(row_xs) > 20:
                        solid[max(0, y_bot - 30):, row_xs.min() + 10:row_xs.max() - 10] = 255

            # Optional center-clearance mask (e.g. keep back forest open behind hero cutouts)
            for box in lcfg.get("clear_boxes", []):
                x0, y0, x1, y1 = [int(round(v)) for v in [box[0] * CW, box[1] * CH, box[2] * CW, box[3] * CH]]
                solid[y0:y1, x0:x1] = 0
                interior[y0:y1, x0:x1] = 0

            holes, feat_mask = classify_interior(interior, lcfg.get("interior_rule", {"mode": "all_cutout"}), CW, CH)

            base_mask = add_frame_mask(solid, M * S)
            base_mask[holes > 0] = 0
            if lcfg.get("auto_bridge", False):
                base_mask = bridge_enclosed_islands(
                    base_mask,
                    half_w=int(lcfg.get("bridge_half_w", 3)),
                    max_gap=int(lcfg.get("bridge_max_gap", 36)),
                )
            base_mask = keep_connected_to_frame(base_mask, layer_id=lid)

            sp = int(lcfg.get("filter_speckle", 6))
            base_items = trace_mask_paths(base_mask, filter_speckle=sp)

            if (feat_mask > 0).any():
                feat_mask = cv2.dilate(feat_mask, np.ones((2, 2), np.uint8), iterations=1)
                feat_mask[base_mask == 0] = 0
                traced_feat = trace_mask_paths(feat_mask, filter_speckle=max(3, sp - 2))
                if lcfg.get("relief_tier", "relief") == "accent":
                    accent_items = traced_feat
                else:
                    relief_items = traced_feat

        scale_attr = f' transform="scale({1.0 / S})"' if is_scaled else ""

        def fmt_paths(items, fill_hex):
            res = []
            for item in items:
                if isinstance(item, tuple):
                    d, tr = item
                    tr_attr = f' transform="{tr}"' if tr else ""
                    res.append(f'    <path d="{d}"{tr_attr} fill="{fill_hex}" fill-rule="evenodd" stroke="none" />')
                else:
                    res.append(f'    <path d="{item}" fill="{fill_hex}" fill-rule="evenodd" stroke="none" />')
            return res

        base_elems = fmt_paths(base_items, color)
        rel_block = rel_svg = acc_block = acc_svg = ""
        if relief_items:
            rel_elems = fmt_paths(relief_items, color)
            rel_block = f'\n  <g id="{lid}_relief" data-relief="true"{scale_attr}>\n' + "\n".join(rel_elems) + "\n  </g>"
            rel_svg = (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{width_mm}mm" height="{height_mm}mm">\n'
                f'  <g id="{lid}_relief"{scale_attr}>\n' + "\n".join(rel_elems) + "\n  </g>\n</svg>\n"
            )
        if accent_items:
            acc_elems = fmt_paths(accent_items, color)
            acc_block = f'\n  <g id="{lid}_accent" data-accent-relief="true"{scale_attr}>\n' + "\n".join(acc_elems) + "\n  </g>"
            acc_svg = (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{width_mm}mm" height="{height_mm}mm">\n'
                f'  <g id="{lid}_accent"{scale_attr}>\n' + "\n".join(acc_elems) + "\n  </g>\n</svg>\n"
            )

        base_svg = (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{width_mm}mm" height="{height_mm}mm">\n'
            f'  <title>{escape(lname)} ({escape(en_name)})</title>\n'
            f'  <g id="{lid}" data-layer-name="{escape(lname)}"{scale_attr}>\n'
            + "\n".join(base_elems) + "\n  </g>\n</svg>\n"
        )
        full_svg = (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{width_mm}mm" height="{height_mm}mm">\n'
            f'  <title>{escape(lname)} ({escape(en_name)})</title>\n'
            f'  <g id="{lid}" data-layer-name="{escape(lname)}"{scale_attr}>\n'
            + "\n".join(base_elems) + "\n  </g>" + rel_block + acc_block + "\n</svg>\n"
        )

        with open(os.path.join(svg_dir, f"{lid}.svg"), "w", encoding="utf-8") as fout:
            fout.write(full_svg)
        ET.fromstring(full_svg.encode("utf-8"))
        print(f"Wrote {lid}.svg (base={len(base_items)}, relief={len(relief_items)}, accent={len(accent_items)}, {len(full_svg)//1024} KB)")

        bundle.append({
            "id": lid, "name": lname, "en_name": en_name, "color": color, "craftColor": craft_color,
            "vellum": is_vellum, "opacity": opacity, "width": W, "height": H,
            "svg": base_svg, "reliefSvg": rel_svg, "accentSvg": acc_svg, "fullSvg": full_svg,
        })

        op_attr = f' opacity="{opacity}"' if is_vellum else ""
        grp = f'  <g filter="url(#paperShadow)"{op_attr}{scale_attr}>\n    ' + "\n    ".join(base_elems) + "\n  </g>"
        if rel_block:
            grp += f'\n  <g filter="url(#microRelief)">\n' + rel_block + "\n  </g>"
        if acc_block:
            grp += f'\n  <g filter="url(#accentRelief)">\n' + acc_block + "\n  </g>"
        preview_groups.append(grp)

    title = cfg.get("title", "3D 纸雕灯")
    subtitle = cfg.get("subtitle", "分主体高清 AI 刀模 + 3D 叠纸微浮雕 + 真实镂空背光")
    ref_img = cfg.get("ref_image", "")

    preview_svg = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{width_mm}mm" height="{height_mm}mm">\n'
        f'  <title>{escape(title)} · 叠加预览</title>\n'
        f'  <defs>\n'
        f'    <radialGradient id="warmBacklight" cx="28%" cy="22%" r="76%">\n'
        f'      <stop offset="0%" stop-color="#fff9db" />\n'
        f'      <stop offset="50%" stop-color="#ffd275" />\n'
        f'      <stop offset="100%" stop-color="#e58c30" />\n'
        f'    </radialGradient>\n'
        f'    <filter id="paperShadow" x="-8%" y="-8%" width="116%" height="116%">\n'
        f'      <feDropShadow dx="0" dy="3.6" stdDeviation="4.4" flood-color="#3b2612" flood-opacity="0.38" />\n'
        f'    </filter>\n'
        f'    <filter id="microRelief" x="-5%" y="-5%" width="110%" height="110%">\n'
        f'      <feDropShadow dx="0.8" dy="1.4" stdDeviation="1.3" flood-color="#4a331c" flood-opacity="0.28" />\n'
        f'    </filter>\n'
        f'    <filter id="accentRelief" x="-5%" y="-5%" width="110%" height="110%">\n'
        f'      <feDropShadow dx="1.0" dy="1.8" stdDeviation="1.4" flood-color="#3b2612" flood-opacity="0.34" />\n'
        f'    </filter>\n'
        f'  </defs>\n'
        f'  <rect width="{W}" height="{H}" fill="url(#warmBacklight)" />\n'
        + "\n".join(reversed(preview_groups))
        + "\n</svg>\n"
    )
    with open(os.path.join(svg_dir, "preview_all_layers.svg"), "w", encoding="utf-8") as fout:
        fout.write(preview_svg)
    ET.fromstring(preview_svg.encode("utf-8"))

    assets_meta = {
        "title": title, "subtitle": subtitle, "refImage": ref_img,
        "width": W, "height": H, "widthMm": width_mm, "heightMm": height_mm,
        "layerCount": len(bundle),
    }
    js_path = os.path.join(out_dir, "layers_data.js")
    with open(js_path, "w", encoding="utf-8") as fout:
        fout.write(f"// Generated by paper-lightbox skill\n")
        fout.write(f"window.PAPER_ASSETS = {json.dumps(assets_meta, ensure_ascii=False)};\n")
        fout.write("window.PAPER_LAYERS = ")
        json.dump(bundle, fout, ensure_ascii=False)
        fout.write(";\n")
    print(f"Wrote {js_path} ({os.path.getsize(js_path)//1024} KB)")

    # Copy universal 3D viewer & 2D inspector templates from skill assets
    skill_assets = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    for tpl in ("index.html", "layers_inspect.html"):
        src = os.path.join(skill_assets, tpl)
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(out_dir, tpl))
            print(f"Copied {tpl} -> {out_dir}")


if __name__ == "__main__":
    main()
