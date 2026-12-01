---
name: novelai-storyboard-skill
description: Create NovelAI Diffusion V5 (Full) manga/comic storyboards and multi-character single-image compositions as validated storyboard JSON files plus drag-and-drop NovelAI metadata PNG cards. Use whenever the user asks for a NovelAI V5 comic page, fanart storyboard, panel layout prompt, or multi-character single-image prompt card.
---

# NovelAI V5 Storyboard & Metadata Card Workflow

Turn a story idea or single-scene request into:
1. A validated unified storyboard `.json` file (`rk_storyboard_card_v1`), and
2. A self-verified **NovelAI V4/V5 metadata `.png` card** that can be dragged straight onto the NovelAI web interface to auto-populate Base Prompt, Undesired Content (UC), every Character Prompt slot, and exact Custom `(x, y)` coordinates.

## Procedure

1. **Read the Prompting Handbook**
   - Read [references/handbook.md](references/handbook.md) before drafting prompts. Follow its two-layer Base/Character architecture, `alternate hairstyle` rule, physical micro-expression rules, natural Japanese dialogue rules, and token budget.

2. **Verify Existing Characters via Web Search (Fanart)**
   - When the user names existing characters from anime, games, or novels, use web search to confirm canonical **Danbooru character tags**, default hair/eye color, default hairstyle, signature outfit, and personality traits.
   - Never write `alternate hairstyle` for original characters (OCs) or when keeping a canonical character's default hairstyle.

3. **Choose Mode & Layout**
   - **Comic Storyboard Mode (default)**:
     - If the user provides a locked panel layout JSON, preserve its exact panel count, rectangles, and anchors.
     - Otherwise design the page rhythm freely for maximum storytelling impact (contrast panel sizes, narrow eye/hand close-up strips, quiet pauses, or optional panel-breaking impact frames when it serves the beat).
   - **Single-Image Composition Mode** (when the user asks for a single illustration, portrait, or non-comic scene):
     - Set `"mode": "single"` and `"layout": null`.
     - Exclude all comic tags (`comic`, `manga`, `multiple panels`, `4koma`, `gutters`, `speech bubble`) from positive prompts and add them to global `uc`.

4. **Write a Valid Unified JSON Card (`rk_storyboard_card_v1`)**
   - Save to `cards/<YYYY-MM-DD>_<short_slug>.json` (or the user's requested path) using strict UTF-8 JSON (no comments, no trailing commas):

```json
{
  "schema": "rk_storyboard_card_v1",
  "title": "Scene Title",
  "mode": "comic",
  "layout": {
    "schema": "rk_comic_layout_v1",
    "template_id": "custom",
    "name": "4-Panel Rhythm",
    "canvas": {
      "width": 832,
      "height": 1216,
      "reading_order": "rtl",
      "bleed": true,
      "margin_px": 0,
      "gutter_px": 14
    },
    "panels": [
      {
        "index": 1,
        "id": "panel_1",
        "rect": {"x": 0.0, "y": 0.0, "w": 1.0, "h": 0.28},
        "position_zh": "顶部通栏",
        "position_en": "top wide panel",
        "nai_anchor": "C1",
        "role": "Opening establishing beat"
      }
    ]
  },
  "nai": {
    "base_prompt": "full color, color manga page, cel shading, ...",
    "uc": "lowres, bad anatomy, bad hands, extra digits, fused fingers, blurry, white border, thick border, outer margin, page margin, framing, letterboxed, wide gutters, monochrome, greyscale, furigana, ruby text, ふりがな, ルビ, overlapping speech bubbles, watermark, signature",
    "width": 832,
    "height": 1216,
    "steps": 28,
    "scale": 5.5,
    "characters": [
      {
        "label": "Panel 1 right",
        "prompt": "Panel 1 right, 1girl, ...",
        "uc": "",
        "x": 0.75,
        "y": 0.14
      }
    ]
  }
}
```

   - **Key constraints**:
     - Comic mode uses **one character box per character per panel** (a character appearing in 3 panels gets 3 separate boxes with panel-specific `x`, `y` coordinates in `0.05`–`0.95`).
     - Single-image mode uses `"mode": "single"`, `"layout": null`, and one box per character.

5. **Validate and Build the NovelAI Metadata PNG Card**
   - Run the bundled zero-bloat builder script (`scripts/make_nai_card.py`, relative to this skill directory):

```bash
python -X utf8 scripts/make_nai_card.py "<path-to-json>"
```

   - If `Pillow` is not installed in the active Python environment and `uv` is available:

```bash
uv run scripts/make_nai_card.py "<path-to-json>"
```

   - Confirm exit code `0`, `"ok": true`, and `"verified": true`. Fix any validation errors or missing-field warnings and re-run before replying.

6. **Deliver Concise Output**
   - Summarize the panel-by-panel beats and dialogue concisely (omit boilerplate Steps/CFG/resolution advice unless the user explicitly asks).
   - Provide the output paths for both files:
     - `.png` card: drag directly onto the NovelAI web UI to import Base Prompt, UC, all Character Prompts, and Custom Coordinates.
     - `.json` card: easy to edit or drag into visual storyboard tools that support `rk_storyboard_card_v1`.
