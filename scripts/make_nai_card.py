#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10.0"]
# ///
"""Standalone validator, inspector, and NovelAI V4/V5 metadata PNG card builder.

Only external dependency: Pillow (PIL).
Supports unified storyboard card JSON (schema: rk_storyboard_card_v1),
bare nai-json, fenced Markdown code blocks, and optional comic panel overlays.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import random
import re
import struct
import sys
import uuid
import zlib
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

STORYBOARD_CARD_SCHEMA = 'rk_storyboard_card_v1'
COMIC_LAYOUT_SCHEMA = 'rk_comic_layout_v1'
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'

DEFAULT_UC = (
    'lowres, bad anatomy, bad hands, extra digits, fused fingers, blurry, white border, '
    'thick border, outer margin, page margin, framing, letterboxed, wide gutters, '
    'monochrome, greyscale, gradient shading, soft glow, gibberish text, blurred text, '
    'furigana, ruby text, ふりがな, ルビ, overlapping speech bubbles, watermark, signature'
)

MARKER_COLORS = [
    (30, 215, 96),
    (59, 130, 246),
    (245, 158, 11),
    (236, 72, 153),
    (168, 85, 247),
    (20, 184, 166),
    (239, 68, 68),
    (234, 179, 8),
]


def _clamp_coord(value: Any, default: float = 0.5) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return default
    return round(max(0.05, min(0.95, num)), 2)


def _clamp_dim(value: Any, default: int) -> int:
    try:
        num = int(value)
    except (TypeError, ValueError):
        return default
    num = max(256, min(2048, num))
    return max(256, int(round(num / 64.0) * 64))


def _clean_prompt(text: Any) -> str:
    value = str(text or '').strip()
    value = re.sub(r'^```[a-zA-Z0-9_-]*\s*|\s*```$', '', value).strip()
    return value


def _strip_trailing_commas(text: str) -> str:
    return re.sub(r',\s*([}\]])', r'\1', str(text or '').strip())


def _iter_json_dicts(text: str, preferred_fences: tuple[str, ...]) -> list[dict[str, Any]]:
    """Extract parsed JSON dicts from fenced code blocks first, then bare JSON objects."""
    src = str(text or '')
    if not src.strip():
        return []
    found: list[dict[str, Any]] = []
    for fence in preferred_fences:
        pat = rf'```{re.escape(fence)}\s*\n(.*?)```' if fence else r'```\s*\n(.*?)```'
        for match in re.finditer(pat, src, re.S | re.I):
            raw = _strip_trailing_commas(match.group(1))
            try:
                obj = json.loads(raw)
                if isinstance(obj, dict):
                    found.append(obj)
            except ValueError:
                continue

    cleaned = _strip_trailing_commas(src)
    decoder = json.JSONDecoder()
    pos = 0
    n = len(cleaned)
    while pos < n:
        brace = cleaned.find('{', pos)
        if brace < 0:
            break
        try:
            obj, end = decoder.raw_decode(cleaned, brace)
            if isinstance(obj, dict):
                found.append(obj)
            pos = max(end, brace + 1)
        except ValueError:
            pos = brace + 1
    return found


def normalize_layout(raw: Any) -> dict[str, Any] | None:
    """Normalize a comic panel layout dict so panel rectangles and centers are always valid."""
    if not isinstance(raw, dict):
        return None
    raw_panels = raw.get('panels')
    if not isinstance(raw_panels, list) or not raw_panels:
        return None
    canvas_in = raw.get('canvas') if isinstance(raw.get('canvas'), dict) else {}
    width = _clamp_dim(canvas_in.get('width', 832), 832)
    height = _clamp_dim(canvas_in.get('height', 1216), 1216)
    panels: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_panels, start=1):
        if not isinstance(item, dict):
            continue
        r = item.get('rect') if isinstance(item.get('rect'), dict) else {}
        try:
            x = max(0.0, min(0.99, float(r.get('x', 0.0))))
            y = max(0.0, min(0.99, float(r.get('y', 0.0))))
            w = max(0.01, min(1.0 - x, float(r.get('w', 1.0 - x))))
            h = max(0.01, min(1.0 - y, float(r.get('h', 1.0 - y))))
        except (TypeError, ValueError):
            continue
        c_in = item.get('center') if isinstance(item.get('center'), dict) else {}
        cx = _clamp_coord(c_in.get('x', x + w / 2.0), round(x + w / 2.0, 2))
        cy = _clamp_coord(c_in.get('y', y + h / 2.0), round(y + h / 2.0, 2))
        try:
            p_index = int(item.get('index', idx))
        except (TypeError, ValueError):
            p_index = idx
        panels.append({
            'index': p_index,
            'id': str(item.get('id') or f'panel_{p_index}'),
            'rect': {'x': round(x, 4), 'y': round(y, 4), 'w': round(w, 4), 'h': round(h, 4)},
            'center': {'x': cx, 'y': cy},
            'position_zh': str(item.get('position_zh') or ''),
            'position_en': str(item.get('position_en') or ''),
            'nai_anchor': str(item.get('nai_anchor') or ''),
            'role': str(item.get('role') or ''),
        })
    if not panels:
        return None
    return {
        'schema': COMIC_LAYOUT_SCHEMA,
        'template_id': str(raw.get('template_id') or 'custom'),
        'name': str(raw.get('name') or 'Custom Comic Layout'),
        'canvas': {
            'width': width,
            'height': height,
            'reading_order': str(canvas_in.get('reading_order') or 'rtl'),
            'bleed': bool(canvas_in.get('bleed', True)),
            'margin_px': int(canvas_in.get('margin_px', 0) or 0),
            'gutter_px': int(canvas_in.get('gutter_px', 14) or 14),
        },
        'panel_count': len(panels),
        'panels': panels,
    }


def extract_layout(text: str) -> dict[str, Any] | None:
    """Extract a comic layout dict from unified card JSON, fenced rk-comic-layout, or bare layout JSON."""
    candidates = _iter_json_dicts(text, ('rk-comic-layout', 'rk_comic_layout', 'comic-layout', 'json', ''))
    for obj in candidates:
        if isinstance(obj.get('layout'), dict):
            layout = normalize_layout(obj['layout'])
            if layout is not None:
                return layout
        if obj.get('schema') == COMIC_LAYOUT_SCHEMA or isinstance(obj.get('panels'), list):
            layout = normalize_layout(obj)
            if layout is not None:
                return layout
    return None


def _layout_panel_center(hint_text: str, layout: dict[str, Any] | None) -> tuple[float, float] | None:
    if not isinstance(layout, dict):
        return None
    panels = layout.get('panels') or []
    if not panels:
        return None
    m = re.search(r'panel\s*(\d+)|第\s*(\d+)\s*格', str(hint_text or ''), re.I)
    if not m:
        return None
    pnum = int(m.group(1) or m.group(2))
    for p in panels:
        if isinstance(p, dict) and int(p.get('index', 0)) == pnum and isinstance(p.get('center'), dict):
            return _clamp_coord(p['center'].get('x', 0.5)), _clamp_coord(p['center'].get('y', 0.5))
    return None


def _infer_coords(hint_text: str, index: int, total: int, layout: dict[str, Any] | None = None) -> tuple[float, float]:
    text = str(hint_text or '')
    m = re.search(r'\(?\s*(?:x\s*[:=]\s*)?(0?\.\d+|1\.0)\s*[,，/]\s*(?:y\s*[:=]\s*)?(0?\.\d+|1\.0)\s*\)?', text, re.I)
    if m:
        return _clamp_coord(m.group(1)), _clamp_coord(m.group(2))

    panel_center = _layout_panel_center(text, layout)
    if panel_center is not None:
        return panel_center

    anchor_m = re.search(r'\b([A-E])([1-5])\b', text)
    if anchor_m:
        col = 'ABCDE'.index(anchor_m.group(1))
        row = int(anchor_m.group(2)) - 1
        return _clamp_coord((col + 0.5) / 5.0), _clamp_coord((row + 0.5) / 5.0)

    low = text.lower()
    x: float | None = None
    y: float | None = None
    if any(k in low for k in ('top right', 'upper right', '右上')):
        x, y = 0.75, 0.25
    elif any(k in low for k in ('top left', 'upper left', '左上')):
        x, y = 0.25, 0.25
    elif any(k in low for k in ('bottom right', 'lower right', '右下')):
        x, y = 0.75, 0.75
    elif any(k in low for k in ('bottom left', 'lower left', '左下')):
        x, y = 0.25, 0.75
    else:
        if any(k in low for k in ('top', 'upper', '上格', '上排')):
            y = 0.25
        elif any(k in low for k in ('middle', 'mid', '中格', '中排')):
            y = 0.5
        elif any(k in low for k in ('bottom', 'lower', '下格', '下排')):
            y = 0.75
        if any(k in low for k in ('right', '右格', '右侧', '右边')):
            x = 0.75
        elif any(k in low for k in ('left', '左格', '左侧', '左边')):
            x = 0.25
        elif any(k in low for k in ('center', '中央', '居中')):
            x = 0.5

    panel_m = re.search(r'panel\s*(\d+)|第\s*(\d+)\s*格', low)
    if panel_m and (x is None or y is None):
        pnum = int(panel_m.group(1) or panel_m.group(2))
        rtl_grid = {1: (0.75, 0.25), 2: (0.25, 0.25), 3: (0.75, 0.75), 4: (0.25, 0.75)}
        gx, gy = rtl_grid.get(pnum, (0.5, min(0.85, 0.2 + 0.15 * (pnum - 1))))
        if x is None:
            x = gx
        if y is None:
            y = gy

    if x is None:
        x = round((index + 1) / (max(1, total) + 1), 2)
    if y is None:
        y = 0.5
    return _clamp_coord(x), _clamp_coord(y)


def normalize_recipe(data: Any, layout: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate and normalize a NovelAI V4/V5 multi-character prompt recipe dict."""
    if not isinstance(data, dict):
        raise ValueError('Recipe payload must be a JSON object.')
    base = _clean_prompt(data.get('base_prompt') or data.get('prompt') or data.get('base_caption') or '')
    uc = _clean_prompt(
        data.get('uc')
        or data.get('negative_prompt')
        or data.get('undesired')
        or data.get('undesired_content')
        or ''
    )
    default_w = int((layout or {}).get('canvas', {}).get('width', 832)) if isinstance(layout, dict) else 832
    default_h = int((layout or {}).get('canvas', {}).get('height', 1216)) if isinstance(layout, dict) else 1216
    width = _clamp_dim(data.get('width', default_w), default_w)
    height = _clamp_dim(data.get('height', default_h), default_h)
    try:
        steps = max(1, min(50, int(data.get('steps', 28))))
    except (TypeError, ValueError):
        steps = 28
    try:
        scale = round(max(1.0, min(15.0, float(data.get('scale', data.get('guidance', data.get('cfg', 5.5)))))), 2)
    except (TypeError, ValueError):
        scale = 5.5

    raw_chars = data.get('characters') or data.get('character_prompts') or data.get('char_prompts') or []
    if not isinstance(raw_chars, list):
        raw_chars = []
    characters: list[dict[str, Any]] = []
    total = len(raw_chars)
    for idx, ch in enumerate(raw_chars[:22]):
        if isinstance(ch, str):
            prompt = _clean_prompt(ch)
            if not prompt:
                continue
            x, y = _infer_coords(prompt, idx, total, layout=layout)
            characters.append({'label': f'Character {idx + 1}', 'prompt': prompt, 'uc': '', 'x': x, 'y': y})
            continue
        if not isinstance(ch, dict):
            continue
        prompt = _clean_prompt(ch.get('prompt') or ch.get('char_caption') or ch.get('positive') or '')
        if not prompt:
            continue
        label = str(ch.get('label') or ch.get('name') or f'Character {idx + 1}').strip()
        ch_uc = _clean_prompt(ch.get('uc') or ch.get('negative_prompt') or ch.get('undesired') or '')
        if 'x' in ch and 'y' in ch and ch['x'] is not None and ch['y'] is not None:
            x, y = _clamp_coord(ch['x']), _clamp_coord(ch['y'])
        elif isinstance(ch.get('centers'), list) and ch['centers'] and isinstance(ch['centers'][0], dict):
            x = _clamp_coord(ch['centers'][0].get('x', 0.5))
            y = _clamp_coord(ch['centers'][0].get('y', 0.5))
        elif isinstance(ch.get('center'), dict) and 'x' in ch['center'] and 'y' in ch['center']:
            x = _clamp_coord(ch['center'].get('x', 0.5))
            y = _clamp_coord(ch['center'].get('y', 0.5))
        else:
            extra_hint = ' '.join(
                str(v)
                for v in (
                    f'Panel {ch["panel"]}' if ch.get('panel') else '',
                    ch.get('anchor') or ch.get('nai_anchor') or '',
                    label,
                    prompt,
                )
                if v
            )
            x, y = _infer_coords(extra_hint, idx, total, layout=layout)
        characters.append({'label': label, 'prompt': prompt, 'uc': ch_uc, 'x': x, 'y': y})

    use_coords = bool(data.get('use_coords', bool(characters)))
    sampler = str(data.get('sampler') or 'k_euler_ancestral').strip() or 'k_euler_ancestral'
    source_name = str(data.get('source') or 'NovelAI Diffusion V5').strip() or 'NovelAI Diffusion V5'
    return {
        'base_prompt': base,
        'uc': uc,
        'width': width,
        'height': height,
        'steps': steps,
        'scale': scale,
        'sampler': sampler,
        'source': source_name,
        'use_coords': use_coords,
        'characters': characters,
    }


def _coerce_recipe_obj(obj: Any, layout: dict[str, Any] | None = None) -> dict[str, Any] | None:
    if not isinstance(obj, dict):
        return None
    for wrapper_key in ('nai', 'recipe', 'nai_json', 'nai_card'):
        if isinstance(obj.get(wrapper_key), dict):
            nested = _coerce_recipe_obj(obj[wrapper_key], layout=layout)
            if nested is not None:
                return nested
    recipe_keys = ('base_prompt', 'prompt', 'base_caption', 'characters', 'character_prompts', 'char_prompts', 'v4_prompt')
    if not any(k in obj for k in recipe_keys):
        return None
    if 'v4_prompt' in obj and isinstance(obj['v4_prompt'], dict):
        cap = obj['v4_prompt'].get('caption') or {}
        neg_cap = (obj.get('v4_negative_prompt') or {}).get('caption') or {}
        neg_chars = neg_cap.get('char_captions') or []
        chars = []
        for i, c in enumerate(cap.get('char_captions') or []):
            if not isinstance(c, dict):
                continue
            n_uc = neg_chars[i].get('char_caption', '') if i < len(neg_chars) and isinstance(neg_chars[i], dict) else ''
            chars.append({
                'label': f'Character {i + 1}',
                'prompt': c.get('char_caption', ''),
                'uc': n_uc,
                'centers': c.get('centers', []),
            })
        obj = {
            'base_prompt': obj.get('prompt') or cap.get('base_caption', ''),
            'uc': obj.get('uc') or neg_cap.get('base_caption', ''),
            'width': obj.get('width', 832),
            'height': obj.get('height', 1216),
            'steps': obj.get('steps', 28),
            'scale': obj.get('scale', 5.5),
            'use_coords': obj['v4_prompt'].get('use_coords', True),
            'characters': chars,
        }
    recipe = normalize_recipe(obj, layout=layout)
    if recipe['base_prompt'] or recipe['characters']:
        return recipe
    return None


def parse_storyboard_text(text: str) -> dict[str, Any]:
    """Parse raw text (.json / .md / .txt) into optional comic layout + NovelAI V5 recipe."""
    layout = extract_layout(text)
    recipe = None
    for obj in _iter_json_dicts(text, ('nai-json', 'rk-storyboard-card', 'json', '')):
        recipe = _coerce_recipe_obj(obj, layout=layout)
        if recipe is not None:
            break
    return {'layout': layout, 'recipe': recipe}


def build_nai_metadata(recipe: dict[str, Any], seed: int | None = None) -> dict[str, str]:
    """Build NovelAI-compatible PNG text chunks (Title, Description, Software, Source, Comment)."""
    rec = normalize_recipe(recipe)
    if not rec['base_prompt'] and not rec['characters']:
        raise ValueError('Both base_prompt and characters are empty.')
    seed_val = random.randint(1, 2**32 - 1) if seed is None else int(seed)
    pos_chars = []
    neg_chars = []
    for ch in rec['characters']:
        centers = [{'x': ch['x'], 'y': ch['y']}]
        pos_chars.append({'char_caption': ch['prompt'], 'centers': centers})
        neg_chars.append({'char_caption': ch['uc'], 'centers': centers})
    comment = {
        'prompt': rec['base_prompt'],
        'steps': rec['steps'],
        'height': rec['height'],
        'width': rec['width'],
        'scale': rec['scale'],
        'uncond_scale': 0.0,
        'cfg_rescale': 0.0,
        'seed': seed_val,
        'n_samples': 1,
        'hide_debug_overlay': False,
        'noise_schedule': 'karras',
        'legacy_v3_extend': False,
        'reference_information_extracted_multiple': [],
        'reference_strength_multiple': [],
        'v4_prompt': {
            'caption': {
                'base_caption': rec['base_prompt'],
                'char_captions': pos_chars,
            },
            'use_coords': bool(rec['use_coords'] and pos_chars),
            'use_order': True,
        },
        'v4_negative_prompt': {
            'caption': {
                'base_caption': rec['uc'],
                'char_captions': neg_chars,
            },
            'use_coords': False,
            'use_order': False,
        },
        'sampler': rec['sampler'],
        'controlnet_strength': 1.0,
        'controlnet_model': None,
        'dynamic_thresholding': False,
        'dynamic_thresholding_percentile': 0.999,
        'dynamic_thresholding_mimic_scale': 10.0,
        'sm': False,
        'sm_dyn': False,
        'skip_cfg_above_sigma': None,
        'lora_unet_weights': None,
        'lora_clip_weights': None,
        'deliberate_euler_ancestral_bug': False,
        'prefer_brownian': True,
        'cfg_sched_eligibility': 'enable_for_post_summer_samplers',
        'explike_fine_detail': False,
        'minimize_sigma_inf': False,
        'uncond_per_vibe': True,
        'wonky_vibe_correlation': True,
        'stream': 'msgpack',
        'version': 1,
        'uc': rec['uc'],
        'request_type': 'PromptGenerateRequest',
        'signed_hash': '',
    }
    return {
        'Title': 'AI generated image',
        'Description': rec['base_prompt'],
        'Software': 'NovelAI',
        'Source': rec['source'],
        'Comment': json.dumps(comment, ensure_ascii=True, separators=(',', ':')),
    }


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates: list[Path] = []
    if sys.platform == 'win32':
        windir = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
        candidates.extend(windir / name for name in ('msyhbd.ttc', 'msyh.ttc', 'consola.ttf', 'arial.ttf'))
    elif sys.platform == 'darwin':
        candidates.extend([
            Path('/System/Library/Fonts/PingFang.ttc'),
            Path('/System/Library/Fonts/Helvetica.ttc'),
            Path('/Library/Fonts/Arial.ttf'),
        ])
    else:
        candidates.extend([
            Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
            Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
            Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
            Path('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'),
        ])
    for path in candidates:
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def render_blueprint_image(recipe: dict[str, Any], layout: dict[str, Any] | None = None) -> Image.Image:
    """Render a dark coordinate-blueprint PNG with optional comic panel outlines."""
    rec = normalize_recipe(recipe, layout=layout)
    w, h = rec['width'], rec['height']
    img = Image.new('RGB', (w, h), (18, 20, 24))
    draw = ImageDraw.Draw(img)

    # 5x5 NovelAI coordinate grid overlay
    for i in range(1, 5):
        gx = int(w * i / 5)
        gy = int(h * i / 5)
        draw.line([(gx, 0), (gx, h)], fill=(38, 43, 52), width=1)
        draw.line([(0, gy), (w, gy)], fill=(38, 43, 52), width=1)
    draw.line([(w // 2, 0), (w // 2, h)], fill=(54, 62, 74), width=2)
    draw.line([(0, h // 2), (w, h // 2)], fill=(54, 62, 74), width=2)
    draw.rectangle([(4, 4), (w - 5, h - 5)], outline=(48, 56, 68), width=2)

    title_font = _load_font(max(16, int(min(w, h) * 0.025)))
    body_font = _load_font(max(13, int(min(w, h) * 0.018)))
    dot_font = _load_font(max(14, int(min(w, h) * 0.02)))

    if isinstance(layout, dict) and layout.get('panels'):
        for panel in layout['panels']:
            r = panel.get('rect') or {}
            x0 = int(round(float(r.get('x', 0.0)) * w))
            y0 = int(round(float(r.get('y', 0.0)) * h))
            x1 = min(w - 2, int(round((float(r.get('x', 0.0)) + float(r.get('w', 0.0))) * w)))
            y1 = min(h - 2, int(round((float(r.get('y', 0.0)) + float(r.get('h', 0.0))) * h)))
            draw.rectangle([(x0, y0), (x1, y1)], fill=(26, 30, 38), outline=(72, 92, 112), width=2)
            p_idx = panel.get('index', '')
            if p_idx:
                draw.text((x0 + 10, max(58, y0 + 8)), f'P{p_idx}', fill=(116, 138, 162), font=body_font)

    # Header bar
    draw.rectangle([(0, 0), (w, 54)], fill=(24, 27, 33))
    header = (
        f'NovelAI V5 Storyboard Card  ·  {w}x{h}  ·  '
        f'{len(rec["characters"])} Chars  ·  Steps {rec["steps"]} / CFG {rec["scale"]}'
    )
    draw.text((18, 15), header, fill=(235, 240, 245), font=title_font)

    # Character coordinate markers
    radius = max(20, int(min(w, h) * 0.028))
    for idx, ch in enumerate(rec['characters']):
        cx = int(round(ch['x'] * w))
        cy = int(round(ch['y'] * h))
        color = MARKER_COLORS[idx % len(MARKER_COLORS)]
        draw.ellipse([(cx - radius, cy - radius), (cx + radius, cy + radius)], fill=color, outline=(255, 255, 255), width=2)
        tag = f'C{idx + 1}'
        draw.text((cx - radius // 2, cy - radius // 2 + 2), tag, fill=(10, 12, 16), font=dot_font)
        coord_txt = f'({ch["x"]:.2f}, {ch["y"]:.2f})'
        tx = min(w - 130, max(12, cx - 38))
        ty = min(h - 90, cy + radius + 6)
        draw.text((tx, ty), coord_txt, fill=(205, 214, 224), font=body_font)

    # Footer bar
    footer_h = 74
    draw.rectangle([(0, h - footer_h), (w, h)], fill=(24, 27, 33))
    snippet = rec['base_prompt'].replace('\n', ' ')
    if len(snippet) > 95:
        snippet = snippet[:95] + '...'
    draw.text((18, h - footer_h + 12), 'Drag this PNG onto NovelAI (Import Metadata)', fill=(30, 215, 96), font=body_font)
    draw.text((18, h - footer_h + 38), snippet or '(No Base Prompt)', fill=(185, 194, 204), font=body_font)
    return img


def _split_png_chunks(raw: bytes) -> list[tuple[bytes, bytes]]:
    if not raw.startswith(PNG_SIGNATURE):
        raise ValueError('Invalid PNG signature.')
    pos = len(PNG_SIGNATURE)
    parts: list[tuple[bytes, bytes]] = []
    while pos + 12 <= len(raw):
        length = struct.unpack('>I', raw[pos:pos + 4])[0]
        kind = raw[pos + 4:pos + 8]
        data_end = pos + 8 + length
        payload = raw[pos + 8:data_end]
        pos = data_end + 4
        parts.append((kind, payload))
        if kind == b'IEND':
            break
    return parts


def _pack_png_chunk(kind: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
    return struct.pack('>I', len(payload)) + kind + payload + struct.pack('>I', crc)


def _encode_nai_text_chunks(metadata: dict[str, str]) -> list[tuple[bytes, bytes]]:
    encoded: list[tuple[bytes, bytes]] = []
    for key, value in metadata.items():
        key_bytes = str(key).encode('latin-1')
        val_str = value if isinstance(value, str) else json.dumps(value, ensure_ascii=True, separators=(',', ':'))
        if val_str.isascii():
            encoded.append((b'tEXt', key_bytes + b'\x00' + val_str.encode('latin-1')))
        else:
            encoded.append((b'iTXt', key_bytes + b'\x00\x00\x00\x00\x00' + val_str.encode('utf-8')))
    return encoded


def inspect_nai_png(png_path: Path) -> dict[str, Any]:
    """Read back and verify NovelAI V4/V5 metadata from a PNG file."""
    with Image.open(png_path) as im:
        im.load()
        text_map = dict(getattr(im, 'text', {}) or {})
        width, height = im.size
    raw_comment = text_map.get('Comment')
    if not raw_comment:
        raise ValueError('PNG does not contain a NovelAI Comment chunk.')
    comment = json.loads(raw_comment)
    v4 = comment.get('v4_prompt') or {}
    cap = v4.get('caption') or {}
    chars = cap.get('char_captions') or []
    return {
        'png': str(png_path.resolve()),
        'software': text_map.get('Software', ''),
        'source': text_map.get('Source', ''),
        'width': width,
        'height': height,
        'prompt': comment.get('prompt', ''),
        'uc': comment.get('uc', ''),
        'steps': comment.get('steps'),
        'scale': comment.get('scale'),
        'use_coords': bool(v4.get('use_coords')),
        'character_count': len(chars),
        'characters': chars,
    }


def write_nai_png(
    recipe: dict[str, Any],
    destination: Path,
    *,
    seed: int | None = None,
    layout: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Render blueprint PNG, inject NovelAI metadata chunks, atomically save, and self-verify."""
    rec = normalize_recipe(recipe, layout=layout)
    metadata = build_nai_metadata(rec, seed=seed)
    img = render_blueprint_image(rec, layout=layout)

    buf = io.BytesIO()
    img.save(buf, format='PNG', compress_level=6)
    parts = _split_png_chunks(buf.getvalue())

    out_bytes = bytearray(PNG_SIGNATURE)
    for kind, payload in parts:
        if kind == b'IEND':
            for ck, cp in _encode_nai_text_chunks(metadata):
                out_bytes.extend(_pack_png_chunk(ck, cp))
        out_bytes.extend(_pack_png_chunk(kind, payload))

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_name(f'.{destination.name}.{uuid.uuid4().hex}.tmp')
    try:
        temp.write_bytes(bytes(out_bytes))
        temp.replace(destination)
    finally:
        temp.unlink(missing_ok=True)

    verified = inspect_nai_png(destination)
    if verified['prompt'] != rec['base_prompt'] or verified['character_count'] != len(rec['characters']):
        raise RuntimeError('Self-verification failed: embedded metadata mismatch.')
    return {
        'path': str(destination.resolve()),
        'recipe': rec,
        'verified': True,
    }


def build_card(
    input_path: Path,
    output_path: Path | None = None,
    *,
    validate_only: bool = False,
    seed: int | None = None,
) -> dict[str, Any]:
    if not input_path.is_file():
        raise FileNotFoundError(f'Input file not found: {input_path}')
    raw = input_path.read_text(encoding='utf-8-sig')
    parsed = parse_storyboard_text(raw)
    layout = parsed['layout']
    recipe = parsed['recipe']

    if validate_only:
        if layout is None and recipe is None:
            raise ValueError('No valid rk_storyboard_card_v1, rk_comic_layout_v1, or nai-json payload found.')
    elif recipe is None:
        raise ValueError('No valid NovelAI recipe found (requires base_prompt / characters).')

    warnings: list[str] = []
    if recipe is not None:
        if len(recipe['base_prompt']) < 20:
            warnings.append('base_prompt is quite short; verify scene/style tags are complete.')
        if not recipe['characters']:
            warnings.append('characters list is empty (safe to ignore for pure scenery).')

    report: dict[str, Any] = {
        'ok': True,
        'input': str(input_path.resolve()),
        'png': None,
        'verified': False,
        'has_layout': layout is not None,
        'layout_name': layout['name'] if isinstance(layout, dict) else None,
        'panel_count': int(layout['panel_count']) if isinstance(layout, dict) else 0,
        'character_count': len(recipe['characters']) if isinstance(recipe, dict) else 0,
        'width': int(recipe['width']) if isinstance(recipe, dict) else 0,
        'height': int(recipe['height']) if isinstance(recipe, dict) else 0,
        'warnings': warnings,
    }

    if not validate_only and recipe is not None:
        target = output_path if output_path is not None else input_path.with_suffix('.png')
        written = write_nai_png(recipe, target, seed=seed, layout=layout)
        report['png'] = written['path']
        report['verified'] = written['verified']

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description='Validate a storyboard card (.json/.md/.txt) and build a NovelAI V4/V5 importable metadata PNG.',
    )
    parser.add_argument('input', help='Input storyboard card path (.json/.md/.txt) or PNG path when using --inspect')
    parser.add_argument('-o', '--output', default=None, help='Output PNG path (default: <input_stem>.png)')
    parser.add_argument('--validate-only', action='store_true', help='Validate input without writing a PNG')
    parser.add_argument('--inspect', action='store_true', help='Inspect NovelAI metadata embedded in a PNG file')
    parser.add_argument('--seed', type=int, default=None, help='Optional deterministic integer seed')
    args = parser.parse_args(argv)

    input_path = Path(args.input)
    try:
        if args.inspect:
            result = {'ok': True, **inspect_nai_png(input_path)}
        else:
            output_path = Path(args.output) if args.output else None
            result = build_card(
                input_path,
                output_path,
                validate_only=args.validate_only,
                seed=args.seed,
            )
    except Exception as exc:
        print(json.dumps({'ok': False, 'input': str(input_path), 'error': str(exc)}, ensure_ascii=False, indent=2))
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
