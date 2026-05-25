# Seedream 4.5 / 5.0-lite Prompt Guide

Condensed reference for writing `prompt` text for Seedream image generation on BytePlus ModelArk.
Source (scraped 2026-05-25): https://docs.byteplus.com/en/docs/ModelArk/1829186 (4.0–4.5) and https://docs.byteplus.com/en/docs/ModelArk/1824121 (4.0–5.0 tutorial).

## 1. General rules

From the Seedream 4.0–4.5 prompt guide, paraphrased and tightened:

1. **Use coherent natural language.** Subject + action + environment in one prose sentence beats a tag list. Add style / color / lighting / composition descriptors only when aesthetics matter.
   - ✅ "A girl in a lavish dress walking under a parasol along a tree-lined path, in the style of a Monet oil painting."
   - ❌ "Girl, umbrella, tree-lined street, oil painting texture."

2. **State the application scenario** if you have one (logo, poster, infographic, app icon, storyboard frame). The model's layout heuristics are different per scenario.

3. **Render text with double quotation marks.** Anything you want to appear in the image must be quoted: `Generate a poster with the title "Seedream 4.5".` Without quotes, text becomes plausible-looking gibberish.

4. **Editing prompts: name what changes AND what stays.** Vague pronouns ("that one") fail. Use concrete subject + action + which other elements remain unchanged.
   - ✅ "Dress the tallest panda in pink Peking Opera costume and headgear, keeping its pose unchanged."
   - ❌ "Put that one in pink clothes."

5. **Concise > ornate** for 4.5 / 5.0-lite. Quote from the docs: "*using concise and precise prompts is usually better than repeatedly stacking ornate and complex vocabulary.*" These models have stronger prompt understanding than 3.0 — the wash-out problem is gone, so don't over-decorate.

## 2. Length

The docs recommend keeping the prompt **under 600 English words**. Long prompts dilute the model's attention; details get dropped first. For most cases ~50–150 words is plenty. Multi-image storyboards can run longer because each scene needs its own beat.

## 3. Languages

Officially: **English** is what the docs target. Multilingual capability is not enumerated for Seedream the way it is for Seedance — when in doubt, write English. If you need rendered text in another script (e.g. Japanese subtitle on a poster), put that text in double-quotes; the model will render the glyphs but English-language framing of the rest of the prompt is safer.

## 4. The four task modes

### a) Text-to-image (T2I)

Single rich sentence. Include style, lighting, composition cues if they matter. The "cluttered office desk" example in the docs shows that you can pack many discrete objects into one prompt and the model places them coherently — but each object needs its own clause ("On the desk, there is...", "Next to it,...").

### b) Single-image edit (I2I)

Send the source image as `image` and write the edit instruction. Operations the docs name: **add / delete / replace / modify**. Patterns:

- Add: `Add matching silver earrings and a necklace to the girl in the image.`
- Delete: `Remove the girl's hat.`
- Replace: `Replace the largest bread man with a croissant man, keeping the action and expression unchanged.`
- Modify: `Turn the three robots into transparent crystal, colored red, yellow and green from left to right.`

When the area is hard to describe in words, draw on the source image first (red box, doodle, arrow) and reference it: `Insert a TV where the red area is marked.` This is documented and is more reliable than long positional prose.

### c) Reference-based generation

Source image acts as a style or subject reference, not the canvas to edit. Prompt must spell out **what to extract** vs **what to generate fresh**. Pattern:

```
Based on the [character|style|product] in the reference image,
[generate scene description]. The overall style should be consistent
with the reference image.
```

This is the mode we use to fix Seedance's reference-mismatch bug: render a still that *exactly* matches the textual subject (husky, not Shiba), then describe it faithfully when handing it to Seedance.

### d) Multi-image input (2–14 refs)

Pass `image` as an array. Refer to each as `Image 1`, `Image 2`, … in the prompt — same convention as Seedance.

```
Replace the subject in Image 1 with the subject from Image 2.
Apply the style of Image 3 to the result.
```

Total `inputs + outputs ≤ 15`.

## 5. Multi-image output (batch generation)

When you need a *set* of related images (storyboard, app icon set, day-of-the-week wallpapers), enable batch and trigger it lexically:

- Set `sequential_image_generation: "auto"` in the request.
- Set `sequential_image_generation_options.max_images` to the cap you want.
- In the prompt, use phrases like `a set of`, `a series of`, or specify a count: `Generate seven mobile phone wallpapers for Monday through Sunday...`

The model decides the actual count up to your cap, balanced with your input ref count: `inputs + outputs ≤ 15`.

## 6. Patterns from in-house testing

Seeded from the corresponding `prompt-guide.md` for Seedance (which has hundreds of in-house generations behind it). For Seedream specifically, expect to confirm-or-overwrite these as we accumulate samples.

### Editing a generated image to vary lighting / time-of-day (the matched-pair use case)

Seedream's image edit mode is the way we produce **same-scene first/last frames** for Seedance's `first_last_frame`. The pattern:

1. T2I render of the scene at *the start condition*. Save locally.
2. Edit pass: `image=<the saved file>`, prompt `same scene as the reference image, but at midnight with a full moon. Keep camera position, framing, and composition identical. Only change lighting and sky.`

The "Keep camera position, framing, and composition identical" clause is critical. Without it the model often re-renders the scene from a slightly different vantage, which defeats the matched-pair goal.

### Render-then-describe for reference-driven Seedance rounds

When you need a reference image for `image_to_video` or `multi_reference_composition`:

1. Generate the reference with Seedream.
2. *Read your own prompt back* and use it verbatim (or near-verbatim) as the Seedance prompt's reference description, so text and visual agree. (See `seedance-2-0/references/prompt-guide.md` §10 — "Reference labels override reference visuals.")

### What likely will hold for Seedream too (carried over from Seedance / general AIGC)

- Numbers are sticky — "exactly four" beats "several".
- Negative clauses help — "no glass body, no rendered text".
- For people / animals, describe breed / color / pattern explicitly to avoid label-vs-visual drift on downstream Seedance steps.

## 7. Examples (verbatim from docs)

T2I (cluttered desk — packs ~12 objects in one prompt):

```
A cluttered office desk. On the desk, there is an open laptop with a screen
displaying green code. Next to it, a mug with the word "Developer" on it,
with steam rising from the top. An open book lies on the desk, with pages
showing a Venn diagram illustrating the nesting relationships of three circles
in gray, blue, and light green. ...
```

Edit (replacement, with constraint):

```
Replace the largest bread man with a croissant man, keeping the action and
expression unchanged.
```

Reference-based (extract character, generate new scene):

```
Based on the character in the reference image, create an anime figure and
place it on a desk. Behind it, place a birthday gift box printed with the
character's image. ... The overall style should be consistent with the
reference image, maintaining a cinematic photographic feel.
```

Multi-image fusion:

```
Dress the character in Image 1 with the outfit from Image 2.
```

Batch series:

```
Refer to this logo, create a set of visual designs for an outdoor sports
brand named "GREEN". The products include packaging bags, hats, cards,
wristbands, cartons, lanyards. The main visual color is green, with a simple
and modern style.
```

## 8. See also

- `api.md` — request body, size grid, error codes
- `models-and-pricing.md` — which features are on which model
- `seedance-2-0/references/prompt-guide.md` §10 — reference-label / anatomy / multi-shot pitfalls that matter when feeding Seedream output into Seedance
