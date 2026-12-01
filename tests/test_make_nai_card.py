"""Standalone regression tests for scripts/make_nai_card.py (requires only Pillow)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'scripts' / 'make_nai_card.py'
sys.path.insert(0, str(ROOT / 'scripts'))

import make_nai_card as card  # noqa: E402


class MakeNaiCardTests(unittest.TestCase):
    def test_unified_comic_card_and_cli_roundtrip(self) -> None:
        payload = {
            'schema': card.STORYBOARD_CARD_SCHEMA,
            'title': 'Rainy Classroom Reunion',
            'mode': 'comic',
            'layout': {
                'schema': card.COMIC_LAYOUT_SCHEMA,
                'template_id': '3_top_wide_bottom_2',
                'name': '3-Panel Top Wide + Bottom Split',
                'canvas': {'width': 832, 'height': 1216, 'reading_order': 'rtl', 'bleed': True, 'margin_px': 0, 'gutter_px': 14},
                'panels': [
                    {'index': 1, 'id': 'panel_1', 'rect': {'x': 0.0, 'y': 0.0, 'w': 1.0, 'h': 0.34}, 'nai_anchor': 'C1', 'role': 'Establishing shot'},
                    {'index': 2, 'id': 'panel_2', 'rect': {'x': 0.5, 'y': 0.34, 'w': 0.5, 'h': 0.66}, 'nai_anchor': 'D4', 'role': 'Girl close-up'},
                    {'index': 3, 'id': 'panel_3', 'rect': {'x': 0.0, 'y': 0.34, 'w': 0.5, 'h': 0.66}, 'nai_anchor': 'B4', 'role': 'Boy reaction'},
                ],
            },
            'nai': {
                'base_prompt': 'full color, color manga page, cel shading, full-bleed comic page, 3 panels, rainy classroom at dusk',
                'uc': card.DEFAULT_UC,
                'width': 832,
                'height': 1216,
                'steps': 28,
                'scale': 5.5,
                'characters': [
                    {'label': 'Panel 2', 'prompt': 'Panel 2, 1girl, silver hair, holding umbrella, White speech bubble: "また会えたね"', 'uc': '', 'panel': 2},
                    {'label': 'Panel 3', 'prompt': 'Panel 3, 1boy, dark hair, widened eyes, turning head', 'uc': '', 'panel': 3},
                ],
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / 'comic.json'
            png_path = Path(tmp) / 'comic.png'
            json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

            proc = subprocess.run(
                [sys.executable, '-X', 'utf8', str(SCRIPT), str(json_path), '-o', str(png_path), '--seed', '12345'],
                capture_output=True,
                text=True,
                encoding='utf-8',
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            report = json.loads(proc.stdout)
            self.assertTrue(report['ok'])
            self.assertTrue(report['verified'])
            self.assertEqual(report['panel_count'], 3)
            self.assertEqual(report['character_count'], 2)
            self.assertTrue(png_path.is_file())

            # Inspect back via CLI --inspect
            insp = subprocess.run(
                [sys.executable, '-X', 'utf8', str(SCRIPT), str(png_path), '--inspect'],
                capture_output=True,
                text=True,
                encoding='utf-8',
                check=False,
            )
            self.assertEqual(insp.returncode, 0, insp.stdout + insp.stderr)
            meta = json.loads(insp.stdout)
            self.assertTrue(meta['ok'])
            self.assertEqual(meta['software'], 'NovelAI')
            self.assertEqual(meta['character_count'], 2)
            self.assertAlmostEqual(meta['characters'][0]['centers'][0]['x'], 0.75, delta=0.02)
            self.assertAlmostEqual(meta['characters'][1]['centers'][0]['x'], 0.25, delta=0.02)

    def test_bare_json_trailing_commas_and_aliases(self) -> None:
        raw = '''{
          "base_caption": "1girl, sunset rooftop, golden hour, cowboy shot, looking back",
          "undesired": "comic, manga, multiple panels, lowres",
          "width": 832,
          "height": 1216,
          "cfg": 5.2,
          "character_prompts": [
            {
              "name": "Heroine",
              "positive": "1girl, long silver hair, windblown hair, gentle smile",
              "anchor": "C3",
            },
          ],
        }'''
        parsed = card.parse_storyboard_text(raw)
        self.assertIsNone(parsed['layout'])
        rec = parsed['recipe']
        self.assertIsNotNone(rec)
        self.assertEqual(rec['scale'], 5.2)
        self.assertEqual(len(rec['characters']), 1)
        self.assertAlmostEqual(rec['characters'][0]['x'], 0.5, delta=0.01)
        self.assertAlmostEqual(rec['characters'][0]['y'], 0.5, delta=0.01)

    def test_invalid_json_exits_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / 'bad.json'
            bad_path.write_text('{"foo": "bar"}', encoding='utf-8')
            proc = subprocess.run(
                [sys.executable, '-X', 'utf8', str(SCRIPT), str(bad_path)],
                capture_output=True,
                text=True,
                encoding='utf-8',
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            err = json.loads(proc.stdout)
            self.assertFalse(err['ok'])
            self.assertTrue(err.get('error'))


if __name__ == '__main__':
    unittest.main()
