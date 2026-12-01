# NovelAI Diffusion V5 Storyboard & Composition Handbook

> Concise prompting reference for **NovelAI Diffusion V5 (Full)** comic storyboards and multi-character single-image compositions.

---

## 1. Character Accuracy & `alternate hairstyle` Rule

- **Verify fanart characters first**: For characters from existing anime, games, or novels, search to confirm their exact **Danbooru character tag**, canonical hair/eye color, default hairstyle, signature outfit, and personality quirks so every panel stays on-model.
- **`alternate hairstyle` iron rule**:
  - Use `1.3::alternate hairstyle, [new hairstyle], [hair ornament] ::` **ONLY when changing a canonical fanart character's default hairstyle** (pair with negative weighting of their default hairstyle in global UC or per-character `-1.2::... ::`; if it still reverts, slightly lower the character tag to `0.85::character name ::`).
  - **NEVER use `alternate hairstyle`** for original characters (OCs) or when keeping a canonical character's default hairstyle.

---

## 2. Two Modes

### Mode A: Comic Storyboard Mode (Default)
- **Prioritize visual storytelling over rigid grids**:
  - If the user supplies locked panel coordinates, follow them strictly without adding, removing, or rearranging panels.
  - Otherwise design panel pacing around emotion and eye flow: contrast wide establishing shots with tall impact panels, narrow close-up strips for eyes/hands/footsteps (`extreme close-up narrow strip panel of eyes`), quiet beats, or optional panel-breaking frames (`character breaking out of panel border`) when it enhances drama.
- **Reading order**: Default Japanese manga right-to-left (`rtl`: top-right → top-left → bottom-right → bottom-left) unless the user asks for `ltr` or vertical strip (`4koma`).

### Mode B: Single-Image Composition & Pose Mode
- **Forbid comic tokens**: Do NOT put `comic`, `manga`, `multiple panels`, `4koma`, `gutters`, or `speech bubble` in positive prompts (unless the user explicitly wants embedded text), and add them to global `uc`.
- Focus on lighting, camera angle and framing (`cowboy shot`, `close-up`, `from above`, `dutch angle`, `depth of field`), physical interaction, and clean multi-character `(x, y)` coordinates across the 5×5 anchor grid (`A1`–`E5`).

---

## 3. Core NovelAI V5 Prompting Rules

1. **Two-Layer Architecture & Token Budget (Target 600–900 tokens total)**
   - **Base Prompt (~120–150 tokens)**:
     - Full-bleed color manga header:
       `full color, color manga page, cel shading, full-bleed comic page, edge-to-edge panels, no outer white margin, thin white gutters between panels only, right-to-left reading order, vertical Japanese text`
     - Monochrome screentone manga header:
       `monochrome, greyscale, manga, screentones, high contrast ink lineart, full-bleed comic page, edge-to-edge panels, no outer white margin, thin white gutters between panels only, right-to-left reading order, vertical Japanese text`
     - Summarize total panel count, row structure, framing, lighting, and character count per panel. **Never dump individual character hair/eye/outfit details into Base Prompt.**
   - **Character Prompts (Add Character)**:
     - Comic mode: **one box per character per panel** (prefix with short anchor such as `Panel 1 right`).
     - Single-image mode: **one box per character**.
     - **Prune out-of-frame details**: remove skirts/shoes/bags in close-ups; remove eye color and front facial details in back-view shots.
     - Keep shared negative tags in global `uc` rather than repeating them across every character box.

2. **Physical Micro-Actions Over Abstract Emotions**
   - Avoid vague labels like "gentle", "shy", or "distant".
   - Translate emotion into observable anatomy: eyebrow shape, eyelid openness, gaze direction, mouth curve, head tilt, posture weight shift, and hand contact (e.g., `half-lidded eyes, knitted eyebrows, lightly puffed cheeks, small pout, fingers gripping sleeve`).

3. **Natural, Concise Japanese Speech Bubbles**
   - Place spoken lines at the end of the speaker's character box: `White speech bubble: "..."` (use `no text` for silent closing beats).
   - **Write natural conversational Japanese**: normal everyday simple kanji (e.g., `今日`, `行く`, `待って`, `好き`) are fine; only substitute hiragana or shorter phrasing for dense, high-stroke kanji that blur in generation.
   - Keep each bubble to ~10 characters / 1–2 short vertical lines; for long dialogue, use `blank speech bubbles, no text` for post-typesetting.

4. **Precise Reference Reminder**
   - NovelAI V5 does not support mounting two character reference images simultaneously; when using a single character reference image, omit that character's canonical name tag from their character box.

---

## 4. Reference Comic Panel Template IDs (Optional Baselines)

Use `"template_id": "custom"` whenever custom proportions fit the scene better, or reference standard baselines:
- `1_full_splash` (Full-page splash)
- `2_vertical_35_65` (Top setup + large bottom)
- `2_horizontal_equal` (Left / right confrontation)
- `3_top_wide_bottom_2` (Wide top + 2 bottom panels)
- `3_top_2_bottom_wide` (2 top panels + wide bottom)
- `3_tall_right_2_left` (Tall right panel + 2 stacked left panels)
- `4_manga_rhythm_1_2_1` (1 top + 2 middle + 1 bottom)
- `4_grid_2x2` (2×2 grid)
- `4_koma_strip` (Vertical 4-koma)
- `5_manga_2_1_2` (2 top + 1 middle wide + 2 bottom)
- `6_grid_2x3` / `6_manga_1_2_3`

---

## 5. Unified Card JSON Schema (`rk_storyboard_card_v1`)

- Coordinates `x` / `y` are normalized floats in `0.05`–`0.95` (NovelAI Custom Coordinates).
- Panel rectangles `rect: {x, y, w, h}` are normalized floats in `0.0`–`1.0`.
- For monochrome manga, remove `monochrome, greyscale` from global `uc`.
- For single-image mode, set `"mode": "single"` and `"layout": null`.
