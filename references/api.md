# Seedream Image Generation API

Condensed reference for `POST /api/v3/images/generations` on BytePlus ModelArk.
Source (scraped 2026-05-25): https://docs.byteplus.com/en/docs/ModelArk/1541523

## 1. Endpoint and auth

```
POST https://ark.ap-southeast.bytepluses.com/api/v3/images/generations
Authorization: Bearer <ARK_API_KEY>
Content-Type: application/json
```

- Region `ap-southeast-1` (default for this skill). `seedream-5-0-lite` is also available in `eu-west-1` at `https://ark.eu-west.bytepluses.com/api/v3`; `seedream-4-5` is not (per scrape, `06-tutorial.json`).
- Same Bearer-token auth as Seedance — the API key from `seedance-2-0/config.json` works here too.

## 2. Request body — Seedream 4.5 / 5.0-lite (the two we support)

| Field | Type | Required | Notes |
|---|---|---|---|
| `model` | string | yes | model ID (e.g. `seedream-5-0-lite-260128`) **or** an inference endpoint ID |
| `prompt` | string | yes | English recommended. Keep < 600 words. |
| `image` | string \| array | no | Base64 (`data:image/<fmt>;base64,...`) or accessible https URL. Single or up to **14** for multi-ref blending. |
| `size` | string | no | See §3. Default `2048x2048`. |
| `sequential_image_generation` | string | no | `auto` (batch) \| `disabled` (single, default). |
| `sequential_image_generation_options.max_images` | int | no | 1–15 when batching. `inputs + outputs ≤ 15`. |
| `stream` | bool | no | Default `false`. Streaming returns each image as it is generated. |
| `output_format` | string | no | **`seedream-5-0-lite` only**: `png` \| `jpeg` (default `jpeg`). 4.5 is jpeg-only. |
| `response_format` | string | no | `url` (default, link valid 24h) \| `b64_json`. |
| `watermark` | bool | no | Default `true` ("AI generated" stamp, bottom-right). Set `false` for clean output. |
| `optimize_prompt_options.mode` | string | no | `standard` (default) on 5.0-lite/4.5. |

### Fields **not** supported on 5.0-lite / 4.5

- `seed` — only on legacy `seedream-3-0-t2i` and `seededit-3-0-i2i`. The new lineup is non-deterministic. **You cannot reproduce an exact image; expect drift across runs even with identical prompts.**
- `guidance_scale` — only on the legacy 3.0 / seededit lineup.

If you need determinism (e.g. matched first/last frame pairs for Seedance), generate the base image once, save it locally, and reuse the file — don't try to regenerate via seed.

## 3. `size` — two methods (mutually exclusive)

### Method 1 — resolution shorthand (model picks W×H from your prompt's aspect cues)

| Model | Allowed values (verified against the live API on 2026-05-25) |
|---|---|
| `seedream-5-0-lite` | `2K`, `3K`, `4K` (case-insensitive — `2k`/`3k`/`4k` also accepted) |
| `seedream-4-5` | `2K`, `4K` |

**Note:** the Method-2 grid below claims a `1K` row for 5.0-lite, but the live API rejects `1K` with "size must be one of 'WIDTHxHEIGHT', '2k', '3k', or '4k'". Use Method 2 (`1024x1024`, `1280x720`, etc.) if you actually need ~1K-area output on 5.0-lite — the pixel range there does start at 921,600.

### Method 2 — explicit `WxH` in pixels

Both constraints must hold simultaneously:

| Model | Total-pixel range | Aspect ratio |
|---|---|---|
| `seedream-5-0-lite` | `[921,600, 16,777,216]` (i.e. 1280x720 to 4096x4096) | `[1/16, 16]` |
| `seedream-4-5` | `[3,686,400, 16,777,216]` (2560x1440 to 4096x4096) | `[1/16, 16]` |

Default is `2048x2048` for both. Recommended preset grid (per docs):

| Resolution | 1:1 | 4:3 | 3:4 | 16:9 | 9:16 | 3:2 | 2:3 | 21:9 |
|---|---|---|---|---|---|---|---|---|
| 1K (5.0-lite only) | 1024×1024 | 864×1152 | 1152×864 | 1280×720 | 720×1280 | 832×1248 | 1248×832 | 1512×648 |
| 2K | 2048×2048 | 2304×1728 | 1728×2304 | 2848×1600 | 1600×2848 | 2496×1664 | 1664×2496 | 3136×1344 |
| 4K | 4096×4096 | 4704×3520 | 3520×4704 | 5504×3040 | 3040×5504 | 4992×3328 | 3328×4992 | 6240×2656 |

## 4. Input image constraints (`image` field)

| | Value |
|---|---|
| Formats | jpeg, png, webp, bmp, tiff, gif, heic, heif |
| Max file size | **30 MB** (raised from 10 MB in 2026-04) |
| Aspect ratio | `[1/16, 16]` |
| Min width / height | > 14 px |
| Total pixels | ≤ 36,000,000 (6000×6000) |
| Max number of refs | 14 (multi-image blending) |

When passing a URL the host must be reachable from BytePlus servers. For human-face references you must upload to the asset library first (see §6 of `SKILL.md`).

## 5. Response shape

Non-streaming (the default this skill uses):

```json
{
  "model": "seedream-5-0-260128",
  "created": 1757323224,
  "data": [
    { "url": "https://...", "size": "1760x2368" }
  ],
  "usage": {
    "generated_images": 1,
    "output_tokens": 16280,
    "total_tokens": 16280
  }
}
```

- `data[i].url` is valid for 24 h — the script downloads it before returning.
- `data[i].size` is the actual `WxH` of that image (may differ from request, since Method 1 lets the model pick).
- For batch (`sequential_image_generation: auto`): mixed objects in `data`. A failure due to content moderation produces `{ "error": { "code": ..., "message": ... } }` for that slot but does not stop the rest.
- Billing: by `usage.generated_images` (successful only). `output_tokens = sum(W*H)/256` rounded.

## 6. Common error codes

| HTTP / code | Meaning | Fix |
|---|---|---|
| 400 `InvalidParameter` | size violates pixel/ratio range | check §3 grid |
| 400 `InvalidImageURL` | URL unreachable / wrong format | host on a public URL or upload to asset library |
| 400 `ImageTooLarge` | > 30 MB or > 36M total px | downscale |
| 400 `RateLimitExceeded` | > 500 IPM | back off |
| 403 `ContentFilter` | moderation rejected the prompt or output | reword; for human faces use asset library |

(The full error code page is linked from the API docs but was not scraped — these are the recurring ones from the response/error sections of the API page.)

## 7. Sample request

```bash
curl https://ark.ap-southeast.bytepluses.com/api/v3/images/generations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ARK_API_KEY" \
  -d '{
    "model": "seedream-5-0-260128",
    "prompt": "A calm tabby kitten yawning in soft morning light, photoreal, shallow depth of field",
    "size": "2K",
    "output_format": "png",
    "watermark": false
  }'
```

## 8. See also

- `prompt-guide.md` — prompt structure for 4.5 / 5.0-lite, examples, edit / reference / multi-image patterns
- `models-and-pricing.md` — model ID / capability matrix and which knobs each variant accepts
- `../scripts/generate_image.py` — the CLI that wraps this endpoint
