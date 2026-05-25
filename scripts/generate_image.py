#!/usr/bin/env python3
"""Generate a Seedream image via the BytePlus ModelArk image-generation API.

Reads credentials and runtime defaults from ``config.json`` next to ``SKILL.md``
(``../config.json`` from this script). Submits a single synchronous request,
downloads the resulting image to ``--out``.

Two models are configured by default in ``config.json`` and selectable with
``--model-alias``:

  - ``seedream-5-0-lite`` (default) — supports 1K / 2K / 4K and PNG output
  - ``seedream-4-5``                — 2K / 4K, JPEG only

Behavior:
  - text-to-image when no ``--image`` is passed
  - single-image edit when one ``--image`` is passed
  - multi-image blending when ``--image`` is repeated (up to 14)
  - batch generation when ``--max-images`` > 1 (sets sequential_image_generation=auto)

Like Seedance's ``generate_video.py``, ``--quiet`` prints only the resulting
local file path on stdout (loop-friendly).

Exit codes:
  0  ok
  1  config / arg error
  2  API error or moderation failure
"""

from __future__ import annotations

import argparse
import base64
import datetime
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://ark.ap-southeast.bytepluses.com/api/v3"
GEN_URL = f"{BASE_URL}/images/generations"


def log(msg: str, quiet: bool) -> None:
    if not quiet:
        print(msg, file=sys.stderr, flush=True)


def load_config() -> dict:
    skill_root = Path(__file__).resolve().parent.parent
    config_path = skill_root / "config.json"
    if not config_path.exists():
        print(
            f"missing {config_path}\n"
            f"copy {skill_root / 'config.example.json'} to {config_path} and fill in the values",
            file=sys.stderr,
        )
        sys.exit(1)
    try:
        return json.loads(config_path.read_text())
    except json.JSONDecodeError as e:
        print(f"{config_path} is not valid JSON: {e}", file=sys.stderr)
        sys.exit(1)


def resolve_model(config: dict, alias_override: str | None, raw_model_override: str | None) -> tuple[str, dict]:
    """Returns (model_id_for_request, alias_config_dict).

    Priority: --model > --model-alias > config.models.default.
    """
    models = config.get("models", {}) or {}
    if raw_model_override:
        return raw_model_override, {}
    alias = alias_override or models.get("default") or "seedream-5-0-lite"
    cfg = models.get(alias)
    if not cfg:
        print(f"unknown model alias {alias!r}; available: {sorted(k for k in models if k != 'default')}", file=sys.stderr)
        sys.exit(1)
    model_id = cfg.get("endpoint_id") or cfg.get("model_id")
    if not model_id:
        print(f"models.{alias} has neither model_id nor endpoint_id set in config.json", file=sys.stderr)
        sys.exit(1)
    return model_id, cfg


def maybe_b64_image(arg: str) -> str:
    """If arg points to a local file, return a data: URI; else return arg unchanged."""
    if arg.startswith(("http://", "https://", "asset://", "data:")):
        return arg
    p = Path(arg)
    if not p.exists():
        return arg  # let the API reject it; surfaces a clearer error than us pre-rejecting
    suffix = p.suffix.lower().lstrip(".")
    if suffix == "jpg":
        suffix = "jpeg"
    if suffix not in {"jpeg", "png", "webp", "bmp", "tiff", "gif", "heic", "heif"}:
        print(f"unsupported local image extension: .{suffix} (file: {p})", file=sys.stderr)
        sys.exit(1)
    encoded = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/{suffix};base64,{encoded}"


def request_json(method: str, url: str, api_key: str, body: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Authorization": f"Bearer {api_key}"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            raw = resp.read().decode("utf-8")
            status = resp.status
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        status = e.code

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return status, {"_raw": raw}
    return status, parsed


def write_image(item: dict, out: Path, quiet: bool) -> None:
    if "url" in item:
        log(f"[Download] {item['url'][:80]}...", quiet)
        urllib.request.urlretrieve(item["url"], out)
    elif "b64_json" in item:
        log("[Decode]   base64 → file", quiet)
        out.write_bytes(base64.b64decode(item["b64_json"]))
    else:
        print(f"unexpected response item: {json.dumps(item)[:200]}", file=sys.stderr)
        sys.exit(2)


def main() -> int:
    config = load_config()
    creds = config.get("credentials", {})
    defaults = config.get("defaults", {})

    api_key = creds.get("api_key")
    if not api_key:
        print("credentials.api_key missing from config.json", file=sys.stderr)
        return 1

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", required=True, help="prompt text")
    parser.add_argument(
        "--image",
        action="append",
        default=None,
        help="reference image: https URL, asset:// URI, or local file path (repeat for 2–14 refs)",
    )
    parser.add_argument("--size", default=defaults.get("size", "2K"), help="2K|4K|1K (5.0-lite) or WxH in pixels")
    parser.add_argument(
        "--max-images",
        type=int,
        default=int(defaults.get("max_images", 1)),
        help="cap for batch generation (1 = single, 2–15 = sequential_image_generation=auto)",
    )
    parser.add_argument("--watermark", dest="watermark", action="store_true", default=None)
    parser.add_argument("--no-watermark", dest="watermark", action="store_false")
    parser.add_argument(
        "--output-format",
        default=defaults.get("output_format", "png"),
        choices=["png", "jpeg"],
        help="png|jpeg — only honored on seedream-5-0-lite",
    )
    parser.add_argument(
        "--model-alias",
        default=None,
        help="alias from config.json models block (default: models.default)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="raw model id or endpoint id; bypasses --model-alias and config.json model block",
    )
    parser.add_argument("--out", default=None, help="output image path (default: seedream-<ts>.<ext>)")
    parser.add_argument("--quiet", action="store_true", help="print only the output path on stdout")
    args = parser.parse_args()

    model_id, alias_cfg = resolve_model(config, args.model_alias, args.model)
    supports_output_format = bool(alias_cfg.get("supports_output_format", False))

    images = [maybe_b64_image(s) for s in (args.image or [])]
    image_field: str | list[str] | None
    if not images:
        image_field = None
    elif len(images) == 1:
        image_field = images[0]
    else:
        image_field = images

    body: dict = {
        "model": model_id,
        "prompt": args.prompt,
        "size": args.size,
        "response_format": defaults.get("response_format", "url"),
    }
    if image_field is not None:
        body["image"] = image_field

    if args.max_images and args.max_images > 1:
        body["sequential_image_generation"] = "auto"
        body["sequential_image_generation_options"] = {"max_images": args.max_images}
    else:
        body["sequential_image_generation"] = defaults.get("sequential_image_generation", "disabled")

    watermark = args.watermark if args.watermark is not None else defaults.get("watermark", False)
    body["watermark"] = bool(watermark)

    if supports_output_format:
        body["output_format"] = args.output_format

    log(f"[Create]  model={model_id}", args.quiet)
    log(f"          prompt={args.prompt!r}", args.quiet)
    log(f"          size={body['size']} watermark={body['watermark']} batch_max={args.max_images}", args.quiet)
    if images:
        for i, img in enumerate(images, 1):
            preview = img[:64] + "..." if len(img) > 64 else img
            log(f"          image[{i}]={preview}", args.quiet)
    if supports_output_format:
        log(f"          output_format={args.output_format}", args.quiet)

    status, parsed = request_json("POST", GEN_URL, api_key, body)
    if status >= 400 or parsed.get("error") or "_raw" in parsed:
        print(f"[Create]  FAIL HTTP {status}", file=sys.stderr)
        print(json.dumps(parsed, indent=2), file=sys.stderr)
        return 2

    items = parsed.get("data") or []
    if not items:
        print("response had no data items", file=sys.stderr)
        print(json.dumps(parsed, indent=2), file=sys.stderr)
        return 2

    ext = args.output_format if (supports_output_format and args.output_format == "png") else "jpg"
    if args.out:
        out_arg = Path(args.out)
    else:
        ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        out_arg = Path.cwd() / f"seedream-{ts}.{ext}"

    written: list[Path] = []
    for idx, item in enumerate(items):
        if "error" in item:
            log(f"[Skip {idx}] moderation/error: {item['error']}", args.quiet)
            continue
        if len(items) == 1:
            target = out_arg
        else:
            target = out_arg.with_name(f"{out_arg.stem}-{idx:02d}{out_arg.suffix}")
        write_image(item, target, args.quiet)
        size_kb = target.stat().st_size / 1024
        log(f"[Saved]   {target}  ({size_kb:.1f} KB, dims={item.get('size', '?')})", args.quiet)
        written.append(target)

    if not written:
        print("all items failed (moderation?)", file=sys.stderr)
        return 2

    usage = parsed.get("usage") or {}
    if usage:
        log(f"[Usage]   {usage}", args.quiet)

    if args.quiet:
        # one path per line — caller can `head -n1` for the typical single-image case
        for p in written:
            print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
