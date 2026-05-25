---
name: seedream
description: Generate or edit images with BytePlus Seedream (4.5 / 5.0-lite). Use when the user asks to create an image, edit an image, blend multiple references, or produce a matched first/last frame pair to feed into Seedance. Supports text-to-image, single-image edit, and multi-image (≤14) blending.
---

# Seedream image generation

## When to use this skill

| Task | Use this skill |
|---|---|
| "Generate an image of …" | T2I — `generate_image.py --prompt …` |
| "Edit / modify / add / remove / replace something in this image" | I2I — `--image <path-or-url>` + edit prompt |
| "Combine these N images into one" | multi-ref — repeat `--image` (up to 14) |
| "I need two stills of the same scene at different times of day for Seedance" | T2I once, then I2I on the result with the time-of-day change |
| "Generate a set / series / storyboard" | batch — `--max-images N` |

If you actually need a *video*, switch to `seedance-2-0/SKILL.md`. Seedream produces stills only.

## The decision flow

```
User asks for an image
  │
  ├── Text-only
  │     └─→ generate_image.py --prompt "..."
  │
  ├── Single reference
  │     └─→ generate_image.py --prompt "..." --image <local|url|asset://>
  │
  ├── 2–14 references (multi-image blend)
  │     └─→ generate_image.py --prompt "[refer to Image 1, Image 2, ...]" \
  │           --image <ref1> --image <ref2> ...
  │
  └── Reference contains a real human face?
        └─→ Use seedance-2-0/scripts/upload_asset.py first to get an
            asset:// URI; pass that as --image. (Same asset library
            serves Seedance and Seedream — no separate upload helper here.)
```

Direct https URLs of human faces may be rejected by content moderation. The asset library is the supported path; the implementation already lives in the sibling skill, so we re-use it.

## Models (configured in `config.json`)

Two are wired up by default; pick with `--model-alias`:

| Alias | Model ID | Strengths |
|---|---|---|
| `seedream-5-0-lite` *(default)* | `seedream-5-0-lite-260128` | 2K / 3K / 4K (or any `WxH` ≥ 1280×720), PNG output, two regions |
| `seedream-4-5` | `seedream-4-5-251128` | 2K / 4K, JPEG only, prior-generation baseline |

Override per call with `--model-alias seedream-4-5` or supply a raw id with `--model <id-or-endpoint>`. See `references/models-and-pricing.md` for the full capability matrix.

## Configuration

`config.json` lives next to this file. Only `credentials.api_key` is needed — same Bearer key as `seedance-2-0/config.json` (account-scoped, not per-product). If Seedance is already set up, copy that `api_key` over.

| `config.json` key | Used by | Purpose |
|---|---|---|
| `credentials.api_key` | `generate_image.py` | Bearer token for `/api/v3/images/generations` |
| `models.default` | `generate_image.py` | which alias to use when `--model-alias` is omitted |
| `models.<alias>.model_id` | `generate_image.py` | base ID like `seedream-5-0-lite-260128` |
| `models.<alias>.endpoint_id` | `generate_image.py` | optional custom endpoint; takes priority over `model_id` |
| `models.<alias>.supports_output_format` | `generate_image.py` | controls whether `output_format` is sent (5.0-lite only) |
| `defaults.*` | `generate_image.py` | size, watermark, response_format, output_format, batch defaults |

For human-face references (asset library uploads), use `seedance-2-0/scripts/upload_asset.py` — its `config.json` carries the `access_key`/`secret_key` needed for Signature V4.

`config.json` contains live secrets — keep it gitignored. Commit `config.example.json` as the template. Never print the live file into shared channels.

**First-time setup?** Read `install.md` in this folder.

## Quick examples

```bash
# 1. Text-to-image (default model, 2K, PNG)
python3 .claude/skills/seedream/scripts/generate_image.py \
  --prompt 'A calm reddish-brown husky lying on warm wooden floor in soft morning light, photoreal' \
  --out /tmp/husky.png

# 2. Edit the image: same scene, change time of day (matched-pair fix for Seedance first_last_frame)
python3 .claude/skills/seedream/scripts/generate_image.py \
  --prompt 'Same scene as the reference image, but at midnight under a full moon. Keep camera position, framing, and composition identical. Only change lighting and sky.' \
  --image /tmp/husky.png \
  --out /tmp/husky-night.png

# 3. Multi-image blend (up to 14 refs)
python3 .claude/skills/seedream/scripts/generate_image.py \
  --prompt 'Dress the character in Image 1 with the outfit from Image 2.' \
  --image /tmp/character.png \
  --image /tmp/outfit.png \
  --out /tmp/blended.png

# 4. Pick the older 4.5 (e.g., for a baseline comparison)
python3 .claude/skills/seedream/scripts/generate_image.py \
  --prompt '...' --model-alias seedream-4-5 --out /tmp/v45.jpg

# 5. Batch / series (e.g., 4 storyboard frames)
python3 .claude/skills/seedream/scripts/generate_image.py \
  --prompt 'Generate four storyboard frames of a husky exploring a forest at dawn, in cinematic style' \
  --max-images 4 \
  --out /tmp/frames.png
# → writes /tmp/frames-00.png, frames-01.png, frames-02.png, frames-03.png

# 6. Loop-friendly: print only the output path
OUT=$(python3 .claude/skills/seedream/scripts/generate_image.py \
  --prompt '...' --quiet)
# now $OUT is something like /tmp/seedream-20260525-120000.png
```

## Parameter cheat sheet

| Flag | Values | Default | Notes |
|---|---|---|---|
| `--prompt` | string | required | English. Quote text-to-render in `"…"` |
| `--image` | path \| url \| `asset://` | — | Local files are base64-encoded automatically. Repeat for 2–14 refs. |
| `--size` | `2K`/`3K`/`4K` or `WxH` | `2K` | `3K` only on 5.0-lite; for ~1K outputs pass an explicit `WxH` like `1024x1024`. See `references/api.md` §3. |
| `--max-images` | int 1–15 | 1 | When > 1, sets `sequential_image_generation=auto` |
| `--watermark` / `--no-watermark` | flag | `--no-watermark` (config) | "AI generated" stamp bottom-right |
| `--output-format` | `png`/`jpeg` | `png` | Only honored on `seedream-5-0-lite` |
| `--model-alias` | from `config.models` | `models.default` | `seedream-5-0-lite` or `seedream-4-5` |
| `--model` | model_id \| endpoint_id | — | Bypasses alias and config |
| `--out` | path | `seedream-<ts>.<ext>` | For batch, `<stem>-NN<ext>` per image |
| `--quiet` | flag | — | Suppresses progress; prints only the output path(s) on stdout |

## Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| `HTTP 400 InvalidParameter` on `size` | requested `1K` on 4.5, or `WxH` outside the model's pixel range | switch to `2K`/`4K`, or use `5-0-lite` for `1K`. See `references/api.md` §3 |
| `HTTP 400 ImageTooLarge` | input image > 30 MB or > 36M total pixels | downscale before sending |
| `HTTP 403 ContentFilter` on a portrait | direct URL of a human face | upload via `seedance-2-0/scripts/upload_asset.py`, pass `asset://...` |
| Edit pass returns a different scene/vantage | edit prompt didn't pin camera | add "Keep camera position, framing, and composition identical" |
| Generated text is gibberish | text-to-render not quoted | wrap intended on-image text in `"…"` |
| Different image each run with same prompt | seed is not supported on 4.5 / 5.0-lite | save the file once, reuse it. See `references/api.md` §2 |

## When to consult adjacent files

| If you need… | Read |
|---|---|
| First-time setup (account, console, copying credentials) | `install.md` |
| Full request body, response shape, error codes, pixel grid | `references/api.md` |
| Prompt structure, edit/reference patterns, examples | `references/prompt-guide.md` |
| Per-model capability differences and pricing dimension | `references/models-and-pricing.md` |
| Asset library (Signature V4 upload for human faces) | `seedance-2-0/references/asset-library.md` and `seedance-2-0/scripts/upload_asset.py` |

## Out of scope

- Streaming output (`stream: true`) — the API supports it; the CLI does not. Defer until a real consumer needs progressive frames.
- `seed` parameter — not supported by 4.5 / 5.0-lite (only by the legacy 3.0 t2i / seededit-3.0 line). Don't expect determinism; save and reuse files.
- Image upscaling / face-restore — Seedream is generation/edit only; for upscaling use a separate tool.
- Auto-QC of generated images — handled by `aigc-qc/scripts/qc_image.py` (sibling skill); invoke manually or via `seedream-loop`.
