# Seedream models — capability and pricing

Source (scraped 2026-05-25):
- https://docs.byteplus.com/en/docs/ModelArk/1330310 (model list)
- https://docs.byteplus.com/en/docs/ModelArk/1541523 (image generation API)
- https://docs.byteplus.com/en/docs/ModelArk/1824121 (4.0–5.0 tutorial)

## 1. Active lineup

The image generation endpoint serves five model families. We only target the **two newest** in this skill:

| `model` ID | Skill alias | Status |
|---|---|---|
| `seedream-5-0-lite-260128` | `seedream-5-0-lite` | **active, recommended default** — only "lite" is exposed; the full 5.0 is referenced (`seedream-5-0-260128`) but the doc explicitly says "also supports: seedream-5-0-lite-260128". For our use cases lite is what BytePlus exposes via this endpoint. |
| `seedream-4-5-251128` | `seedream-4-5` | active, prior generation |
| `seedream-3-0-t2i` | — | legacy; t2i only, no edit |
| `seededit-3-0-i2i` | — | legacy; single-image edit only |

Both target models live on the same endpoint and share the same request shape — the only differences are listed in §2.

## 2. Differences that matter (5.0-lite vs 4.5)

| Knob | seedream-5-0-lite | seedream-4-5 |
|---|---|---|
| Method-1 size pool | `2K`, `3K`, `4K` (live API; doc page also lists `1K` but the API rejects it — use Method 2 for ≤ 1K) | `2K`, `4K` |
| Method-2 min total px | 921,600 (≥ 1280×720) | 3,686,400 (≥ 2560×1440) |
| Output formats | **`png` or `jpeg`** (default `jpeg`) | jpeg only, no override |
| `optimize_prompt_options.mode` | `standard` only | `standard` only |
| Region | `ap-southeast-1`, **also `eu-west-1`** | `ap-southeast-1` only |
| Streaming output | yes | yes |
| Batch (`sequential_image_generation: auto`) | yes | yes |
| Multi-image blending (≤ 14 refs) | yes | yes |
| Single-image edit | yes | yes |
| Determinism (`seed` parameter) | NOT supported | NOT supported |

### Why default to 5.0-lite

- Cheapest pixel floor (1K = 1024×1024) — useful for fast iteration during the matched-pair workflow before re-running at 2K.
- PNG output — needed when the downstream Seedance `--first-frame` / `--last-frame` flow expects lossless inputs.
- Region redundancy.

### When to pick 4.5

- You need higher baseline resolution (4.5's *minimum* is 2K) and want the maximum quality 4.x checkpoint without paying 5.0's full price.
- You hit unexpected behavior on 5.0-lite that you suspect is the new model — 4.5 is the closest stable comparison point.

## 3. Knobs **not** in either target model

These exist in the API but are scoped to legacy variants only — the script ignores them:

- `seed` — only on `seedream-3-0-t2i` and `seededit-3-0-i2i`. There is no per-image determinism on 4.5 / 5.0-lite.
- `guidance_scale` — same scoping.

## 4. Limits per request

| | Value |
|---|---|
| Max input image size | 30 MB |
| Max input pixels | 36,000,000 (6000×6000) |
| Max input refs (multi-image) | 14 |
| Output URL TTL | 24 h |
| `inputs + outputs` (batch) | ≤ 15 |
| Rate limit | 500 IPM (images per minute) per model |

## 5. Pricing

The scrape did not yield a Seedream-specific pricing table — the consolidated pricing page (`https://www.byteplus.com/en/pricing`) is mostly marketing copy that requires login or a manual click into the calculator. Two facts we can pin down:

- **Billing dimension:** `usage.generated_images` (successful images only). Failed-due-to-moderation slots in a batch are not billed.
- **Token math (visible in the API response):** `output_tokens = sum(image_width × image_height) / 256`, rounded. So a single 2048×2048 jpeg is ~16,384 tokens.

If exact per-token rates matter, log in to the BytePlus console → ModelArk → Pricing — the rate card is gated behind the user's region and tier.

## 6. Where the model IDs live

Two ways to address a model in `model:` of the request body:

1. The base ID, e.g. `seedream-5-0-lite-260128` — works in every region the model is available.
2. A custom inference endpoint ID like `ep-20260521xxxxxx-xxxxx` — created in console → ModelArk → Online inference. Required if you want per-endpoint rate limits, monitoring, or to pin a specific version.

`config.json` supports both: each model alias has a `model_id` (used by default) and an optional `endpoint_id` (overrides if non-empty). Same pattern as `seedance-2-0/config.json`.

## 7. See also

- `api.md` — request/response shape
- `prompt-guide.md` — prose patterns for the active lineup
- `../config.example.json` — template that reflects this matrix
