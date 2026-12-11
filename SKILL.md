---
name: paper-lightbox
description: >-
  Turn ANY photo, illustration, cartoon, architecture shot, pet/portrait, or landscape into a
  museum-grade 6–8 layer laser-cuttable SVG set AND an interactive Three.js 3D Paper-Cut Lightbox
  (纸雕灯). Uses per-subject high-resolution B&W AI stencil generation (Nano Banana 2 / Gemini 3.1
  Flash Image via ModelGo) + OpenCV interior/cutout craft separation + vtracer vectorization +
  2-tier 3D stacked paper relief. Trigger whenever the user asks to make a 纸雕灯, paper-cut
  lightbox, shadow box, layered paper art, 激光切割纸雕 SVG, or turn an image/photo into a 3D
  layered paper lamp, even if they only drop an image and say "做成纸雕灯" or "做个纸雕灯效果".
---

# Paper-Cut Lightbox Generator (`paper-lightbox`)

Convert any single input image (real photo, 3D render, cartoon, architecture, or existing lightbox reference) into **laser-cuttable multi-layer SVGs** and an **interactive Three.js 3D Paper-Cut Lightbox** with authentic pure-white matte cardstock aesthetics, glowing backlit cutouts, and 3D stacked micro-relief.

## Core Philosophy: Per-Subject AI Stencils ("思路 2")

Never try to chop raw pixels or hand-code guessed Bezier curves for complex subjects, and never slap the raw JPEG onto flat silhouettes ("printed sticker"). Instead:
1. **Decompose** the input image spatially into 6–8 depth layers (L1 front frame → mid-ground hero → background forest/skyline → furthest translucent vellum sky).
2. **Generate dedicated high-contrast pure B&W orthographic paper-cut stencils** for each major subject using `scripts/generate_stencils.py` (ModelGo `gemini-3.1-flash-image` / Nano Banana 2, with built-in `image-generator` as fallback).
3. **Separate cutouts vs. optional same-color relief** via `scripts/assemble_lightbox.py`: default to **pure laser cutouts (`all_cutout`)** so warm backlight naturally sculpts the scene across 6–8 physical layers (use `auto_bridge: true` to preserve enclosed faces/letters/rosettes); reserve same-color 3D paper relief (`relief`) strictly for optional surface texture (wood planks, snow ledges, foliage) where cutouts would sever structural silhouettes.
4. **Vectorize** cleanly with `vtracer` (verbatim paths inside `<g transform="scale(0.5)">`) and enforce **zero floating islands**.
5. **Visually inspect** the rendered `inspect_layers.png` via headless Edge (`scripts/capture_inspect.ps1`) + `read_file` before presenting to the user.

---

## The 5 Papercraft Craft Rules (5 条纸雕工艺铁律)

Apply these strictly on every project:

1. **物理依附律 (Physical Attachment)**: Attached sub-structures (front stairs of a building, character sitting on a roof, boat on water) stay on the **same layer** as their parent — never float stairs or hats onto a distant layer.
2. **纯素白镂空优先 & 前景透气 (Pure-White Cutout First & Airy Foreground)**:
   - Default to **100% pure matte ivory cardstock** sculpted purely by **true laser cutouts (`all_cutout`) + 6–8 physical Z-layers + warm backlit shadows** — never paint dark-grey/black ink lines over white paper.
   - **Avoid heavy dead-white foreground blobs**: for foreground characters, letters, or ornate frames, keep interior lineart as **delicate laser micro-cutouts** with `"auto_bridge": true` (automatically bridges enclosed faces/counters to surrounding paper), and keep foreground ground strips light so backlight shines through.
   - **Strict 1:1 Fidelity (禁止 AI 擅自重绘)**: In stencil prompts, explicitly lock the reference subject's exact geometry, window layout, asymmetry, and proportions — never let AI invent extra structures or symmetrize the original scene.
   - **Same-Frame Registration**: When splitting one subject across adjacent depth layers, keep both stencils in the same full-frame coordinate system (`mode: stretch`) rather than guessing independent `tight_crop` offsets.
3. **材质与空气透视律 (Vellum Far Layers)**: Foreground and hero layers use opaque matte 250g ivory cardstock (`vellum: false`); furthest sky/clouds/sun/stars use translucent vellum (`vellum: true, opacity: 0.78–0.86`).
4. **窗洞/光源避让律 (Backlight Clearance)**: Layers behind the hero keep open clearance (`clear_boxes` or a tight sky window) strictly behind the hero's glowing cutouts so backlight shines brightly with **zero side light leak**.
5. **零孤岛物理连通律 & 舞台平视构图 (Zero Floating Islands & Stage Orthographic Composition)**:
   - Every base paper piece connects physically to the outer shadowbox frame (`keep_connected_to_frame`). Remove watermarks and clutter.
   - Paper-cut lightboxes are parallel 2.5D stage planes. Frontal/orthographic scenes work best; if the user provides a strong one-point-perspective street photo, either warn them or ask the AI stencil prompts to **de-perspectivize** the scene into parallel stage wings rather than slicing receding walls flat.

## Frontend Presentation Standard (`assets/index.html`)

The bundled gallery-grade Three.js viewer (`assets/index.html`) is automatically copied by `assemble_lightbox.py`:
- **Minimal cute title**: Top-left floating pill in rounded display font (`ZCOOL KuaiLe`) showing ONLY `<主题名>纸雕灯` — no technical subtitles, no layer-count jargon, no bottom interaction hint bar.
- **Collapsible right drawer**: Top-right toggle button smoothly slides the warm-glass control drawer in/out for full-screen gallery viewing; reference image card stays hidden until toggled.
- **Clean depth ladder**: Connected vertical layer list (`01` → `0N`) with solo-focus click, eye visibility toggle, and per-layer SVG download, plus dynamic camera distance framing for any aspect ratio.

---

## Step-by-Step Workflow

### Step 1 — Inspect the Input Image & Plan 6–8 Depth Layers

Read the user's input image with `read_file`. Choose the canvas aspect ratio (`width` × `height`, e.g., `600×720` portrait, `600×800` tall, `600×600` square, `800×600` landscape) and design 6–8 layers:

| Layer Role | Typical Subjects | Interior Rule | Material |
| :--- | :--- | :--- | :--- |
| **L1 最前景框景** | Foreground characters / ground / branches / botanical frame | `all_cutout` (+ `auto_bridge: true` if enclosed faces/text) | Opaque ivory (`#ffffff`) |
| **L2 近景陪衬** | Foreground trees / bushes / railings / flanking foliage | `all_cutout` (+ `auto_bridge: true` if needed) | Opaque warm white (`#faf8f3`) |
| **L3–L4 中景主体 (Hero)** | Main building / characters / pet / landmark (+ attached props) | `all_cutout` (or `smart_bulbs` + same-color `relief` for dense siding) | Opaque ivory (`#f3efe8`) |
| **L5–L6 中远景衬托** | Secondary skyline / pine forest / hills (`clear_boxes` behind hero!) | `all_cutout` | Cool light ivory-grey (`#e4e2dc`) |
| **L7–L8 最远景天空** | Mountains / clouds / sun / moon / stars (tight window behind hero) | `raw_svg_paths` or stencil | **Translucent vellum** (`vellum: true`, `opacity: 0.80–0.86`) |

### Step 2 — Generate Per-Subject B&W Stencils

Create a `stencils_spec.json` in the project directory listing 2–5 focused subject stencils. Keep prompts crisp:
- Specify: *"museum-grade pure black-and-white laser-cut paper-cut stencil of ONLY `<subject>`"*.
- Specify: *"100% faithful to the reference image's proportions, faces/architecture, and poses. Pure solid white paper shapes on a pure solid black background, flat 2D orthographic front view, crisp vector-like edges, no grey gradients, no photorealistic shading."*
- Explicitly instruct what to **omit** (e.g., remove background clutter, hoodie strings, or foreground occluders; leave center black on background forest layers).

Run `generate_stencils.py` (Python env: `D:\my_conda_envs\pytorch_env\python.exe`):
```powershell
& 'D:\my_conda_envs\pytorch_env\python.exe' `
  'C:\Users\Administrator.DESKTOP-1OBI06T\.gemini\config\skills\paper-lightbox\scripts\generate_stencils.py' `
  --ref '<path_to_input_image>' `
  --spec '<project_dir>\stencils_spec.json' `
  --out '<project_dir>'
```
Inspect every generated `ai_stencil_*.png` with `read_file`. If any stencil is cropped, shaded grey, or off-proportion, adjust its prompt and re-generate that single stencil before assembling.

> **Fallback**: If ModelGo returns an error, you may use the built-in `image-generator` subagent with the exact same prompt. Never commit or embed API keys into output HTML/JS files; keep `MODELGO_API_KEY` only in the skill's `.env`.

### Step 3 — Write `project.json` & Assemble SVGs + 3D Viewer

Write `<project_dir>\project.json`:
```json
{
  "title": "项目中文标题",
  "subtitle": "副标题说明",
  "ref_image": "./原图.jpg",
  "width": 600,
  "height": 720,
  "margin": 14,
  "supersample": 2,
  "layers": [
    {
      "id": "layer_01_foreground",
      "name": "L1 最前景 · ...",
      "en_name": "Foreground",
      "color": "#fafbfe",
      "craftColor": "#f4f7fb",
      "stencil": "ai_stencil_fg.png",
      "placement": { "mode": "stretch", "threshold": 140 },
      "auto_bridge": true,
      "interior_rule": { "mode": "all_cutout" }
    },
    {
      "id": "layer_03_hero",
      "name": "L3 中景主体 · ...",
      "en_name": "Hero Centerpiece",
      "color": "#f3efe8",
      "craftColor": "#d9453a",
      "stencil": "ai_stencil_hero.png",
      "placement": { "mode": "stretch", "threshold": 140 },
      "ground_to_bottom": true,
      "interior_rule": { "mode": "smart_bulbs", "y_min_frac": 0.30, "min_area": 300, "max_area": 80000 },
      "relief_tier": "relief"
    },
    {
      "id": "layer_05_forest",
      "name": "L5 中远景 · ...",
      "en_name": "Background Forest",
      "color": "#d5dae3",
      "craftColor": "#223d58",
      "stencil": "ai_stencil_bg.png",
      "placement": { "mode": "stretch", "crop_border_frac": 0.045 },
      "clear_boxes": [[0.32, 0.0, 0.72, 0.85]],
      "interior_rule": { "mode": "all_cutout" }
    },
    {
      "id": "layer_06_sky_vellum",
      "name": "L6 最远景 · 星空硫酸纸",
      "en_name": "Vellum Sky",
      "type": "raw_svg_paths",
      "color": "#a8bbd4",
      "craftColor": "#1b2d50",
      "vellum": true,
      "opacity": 0.84,
      "paths": ["M 0,0 L 600,0 L 600,720 L 0,720 Z M 185,435 L 175,605 L 402,605 L 392,435 Z ..."]
    }
  ]
}
```

Run `assemble_lightbox.py`:
```powershell
& 'D:\my_conda_envs\pytorch_env\python.exe' `
  'C:\Users\Administrator.DESKTOP-1OBI06T\.gemini\config\skills\paper-lightbox\scripts\assemble_lightbox.py' `
  --config '<project_dir>\project.json'
```
This automatically outputs `svg_layers/*.svg`, `svg_layers/preview_all_layers.svg`, `layers_data.js`, `index.html`, and `layers_inspect.html`.

### Step 4 — Mandatory Visual Verification Gate

Capture a full inspection screenshot using `scripts/capture_inspect.ps1` (safely handles Windows Chinese paths):
```powershell
powershell -ExecutionPolicy Bypass -File `
  'C:\Users\Administrator.DESKTOP-1OBI06T\.gemini\config\skills\paper-lightbox\scripts\capture_inspect.ps1' `
  -HtmlPath '<project_dir>\layers_inspect.html' `
  -OutPng '<project_dir>\inspect_layers.png'
```
Inspect `<project_dir>\inspect_layers.png` via `read_file` and verify:
- [ ] Hero proportions & structural details match the original image faithfully — watch for `[WARN] ... island filter dropped >5%` in stdout (increase `close_k` or enable `auto_bridge: true` if any upper silhouette or interior detail was severed).
- [ ] Cross-layer registration: verify front layers align cleanly and do not unintentionally occlude key hero openings behind them.
- [ ] Glowing cutouts (lights/windows/stars) shine cleanly without leaking out the sides of the hero.
- [ ] No floating islands, no jagged artifacts, no unwanted background clutter.
- [ ] Pure-white composite preview reads immediately as refined papercraft art.

If anything looks off, tweak `project.json` (or regenerate one stencil), re-run Steps 3–4, and re-inspect before delivering.

### Step 5 — Deliver to User

Provide clickable `file:///` links to:
- `inspect_layers.png` (逐层对比总览图)
- `svg_layers/preview_all_layers.svg` (叠加暖光预览)
- `index.html` (3D 交互纸雕灯) & `layers_inspect.html` (逐层检视与 SVG 下载)
- Remind the user they can preview locally via `python -m http.server 8082` in the project directory (or `Ctrl + F5` if already running).
