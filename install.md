# Installing the seedream skill

This skill orchestrates BytePlus ModelArk's Seedream image generation (4.5 and 5.0-lite). To use it on a new machine you need (a) the skill folder copied in, (b) a BytePlus account with ModelArk enabled, (c) a `config.json` with the API key.

The skill itself is stdlib-only Python — no `pip install`, no Node, no deps.

If you already installed `seedance-2-0`, you can reuse the same `credentials` block — they share the BytePlus account.

---

## 1. Copy the skill folder

```bash
cp -r /path/to/source/.claude/skills/seedream \
      /path/to/your-project/.claude/skills/seedream
```

For a global install (every Claude Code session), copy to `~/.claude/skills/seedream/` instead.

---

## 2. BytePlus account & ModelArk

If you've already set up Seedance, skip to step 3 — same account, same keys.

1. Sign up at https://console.byteplus.com (region **ap-southeast-1**, Singapore).
2. Console → search **ModelArk** → open it.
3. Top up your account or activate a free trial — image generation is billed per successfully-generated image.

The asset library / "advanced creation rights" step from Seedance's `install.md` is only needed if you want to send **human-face references** to Seedream. For object/scene/animal refs you don't need it.

---

## 3. Get the API key

Used by `generate_image.py` to call the image-generation API.

1. Console → ModelArk → **API key management** (sidebar)
2. **Create API key** — copy the UUID (e.g. `807ac131-57a8-4722-b508-9e1534b63bee`)
3. This is your `credentials.api_key`

If you have one from the Seedance setup, that *same* key works here — they're per-account, not per-product. Don't create a duplicate.

This skill only uses `api_key`. If you need to send a **human-face reference** (which has to go through the asset library), use Seedance's `upload_asset.py` from the sibling `seedance-2-0` skill — that's where the `access_key` / `secret_key` (Signature V4) live.

---

## 4. Create `config.json`

Inside the skill folder:

```bash
cd /path/to/your-project/.claude/skills/seedream
cp config.example.json config.json
```

Then edit `config.json` and fill in the credentials:

```json
{
  "credentials": {
    "api_key": "807ac131-57a8-4722-b508-9e1534b63bee"
  },
  "models": {
    "default": "seedream-5-0-lite",
    "seedream-5-0-lite": { "model_id": "seedream-5-0-lite-260128", "endpoint_id": "", "supports_output_format": true },
    "seedream-4-5":      { "model_id": "seedream-4-5-251128",      "endpoint_id": "", "supports_output_format": false }
  },
  "defaults": { ... }
}
```

You can leave `endpoint_id` empty — the script falls back to `model_id`. Set `endpoint_id` only if you've created a custom inference endpoint in the console (Online inference) and want monitoring or per-endpoint rate limits.

To switch the default model:

```json
"models": { "default": "seedream-4-5", ... }
```

`config.json` contains live secrets — keep it gitignored. The repo root `.gitignore` already has `.claude/skills/*/config.json` covered.

---

## 5. Verify

Run a tiny T2I:

```bash
python3 .claude/skills/seedream/scripts/generate_image.py \
  --prompt 'A calm tabby kitten yawning in soft morning light, photoreal' \
  --size 2K \
  --out /tmp/seedream-smoke.png
```

A 2048×2048 PNG should land at `/tmp/seedream-smoke.png` in ~5 seconds. (For a smaller / faster smoke test pass an explicit `--size 1024x1024` instead — the API rejects the `1K` shorthand even though the docs page lists it.) If you see `[Saved]   /tmp/seedream-smoke.png ...` on stderr, you're wired.

Then test the matched-pair pattern that motivates this skill:

```bash
# Same scene, midnight variant
python3 .claude/skills/seedream/scripts/generate_image.py \
  --prompt 'Same scene as the reference image, but at midnight under a full moon. Keep camera position, framing, and composition identical. Only change lighting and sky.' \
  --image /tmp/seedream-smoke.png \
  --out /tmp/seedream-smoke-night.png

# Hand both into Seedance for a true tween
python3 .claude/skills/seedance-2-0/scripts/generate_video.py \
  --prompt 'smooth time-lapse from morning to night, locked camera' \
  --first-frame /tmp/seedream-smoke.png \
  --last-frame  /tmp/seedream-smoke-night.png \
  --duration 5
```

If the resulting mp4 has no hard cut at midpoint, both skills are working together.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `missing .../config.json` | You haven't copied `config.example.json` to `config.json` |
| `credentials.api_key missing from config.json` | The `api_key` field is empty |
| `unknown model alias 'X'` | `--model-alias` doesn't match any key under `models` in `config.json` |
| `HTTP 401` on generate | API key wrong or expired |
| `HTTP 400 InvalidParameter` on `size` | Asked for `1K` on 4.5 (4.5's minimum is 2K). Switch to `2K` or `5-0-lite`. |
| Edit returned a different scene | Add "Keep camera position, framing, and composition identical" to the edit prompt — see `references/prompt-guide.md` §6 |

---

## What other people see

When someone with this skill installed asks Claude in a new session:

> "Generate an image of a husky on a wooden floor"

Claude auto-loads `SKILL.md`, picks T2I, runs the script. They never need to remember CLI flags.

When the user wants a matched first/last frame for Seedance:

> "I want a video that fades from day to night of the same scene"

Claude generates the day shot with Seedream, edits it to a night variant (same scene, only lighting changes), then hands both into Seedance's `--first-frame` / `--last-frame` flow. This is the workflow that motivated this skill in the first place.
