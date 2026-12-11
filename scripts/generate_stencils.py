"""
Universal AI Paper-Cut Stencil Generator (思路 2 · 分主体高清黑白刀模图生图)
Calls ModelGo Gemini 3.1 Flash Image (Nano Banana 2) via native v1beta generateContent
in parallel to turn a reference photo/illustration into crisp, orthographic pure B&W
laser-cut paper-cut stencils for each depth layer.

Usage:
  python generate_stencils.py --ref <reference_image> --spec <stencils_spec.json> --out <output_dir>

spec.json format:
[
  {"filename": "ai_stencil_hero.png", "prompt": "..."},
  {"filename": "ai_stencil_fg.png", "prompt": "..."}
]
"""

import argparse
import base64
import concurrent.futures
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request


def load_env(skill_dir: str) -> dict:
    env = dict(os.environ)
    env_path = os.path.join(skill_dir, ".env")
    if os.path.isfile(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                env.setdefault(k.strip(), v.strip())
    return env


def generate_one(item: dict, ref_b64: str, ref_mime: str, out_dir: str, endpoint: str, api_key: str) -> str:
    fname = item["filename"]
    prompt = item["prompt"]
    out_path = os.path.join(out_dir, fname)

    parts = []
    if ref_b64 and item.get("use_ref", True):
        parts.append({"inlineData": {"mimeType": ref_mime, "data": ref_b64}})
    parts.append({"text": prompt})

    payload = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for cand in data.get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                if "inlineData" in part:
                    raw = base64.b64decode(part["inlineData"]["data"])
                    with open(out_path, "wb") as fout:
                        fout.write(raw)
                    return f"OK: {fname} ({len(raw):,} bytes)"
        return f"WARN: {fname} — no image part returned"
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:400]
        return f"HTTP {e.code} on {fname}: {body}"
    except Exception as e:
        return f"ERROR on {fname}: {e!r}"


def main():
    ap = argparse.ArgumentParser(description="Generate per-subject B&W paper-cut stencils via ModelGo Gemini 3.1 Flash Image")
    ap.add_argument("--ref", required=True, help="Path to reference photo/illustration")
    ap.add_argument("--spec", required=True, help="Path to JSON list of {filename, prompt}")
    ap.add_argument("--out", required=True, help="Output directory for generated stencil PNGs")
    ap.add_argument("--workers", type=int, default=1, help="Parallel request count (default 1 to avoid ModelGo concurrent balance reservation 402)")
    args = ap.parse_args()

    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = load_env(skill_dir)
    api_key = env.get("MODELGO_API_KEY", "").strip()
    endpoint = env.get(
        "MODELGO_ENDPOINT",
        "https://api.modelgo.ai/v1beta/models/gemini-3.1-flash-image:generateContent",
    ).strip()

    if not api_key:
        print("ERROR: MODELGO_API_KEY not found in environment or skill .env", file=sys.stderr)
        sys.exit(1)

    with open(args.ref, "rb") as f:
        ref_b64 = base64.b64encode(f.read()).decode("ascii")
    ref_mime = mimetypes.guess_type(args.ref)[0] or "image/jpeg"

    with open(args.spec, "r", encoding="utf-8") as f:
        spec = json.load(f)

    os.makedirs(args.out, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = [ex.submit(generate_one, item, ref_b64, ref_mime, args.out, endpoint, api_key) for item in spec]
        for fut in concurrent.futures.as_completed(futs):
            print(fut.result())


if __name__ == "__main__":
    main()
