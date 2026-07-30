"""Unit tests for filename parsing without requiring a Maya installation."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from types import ModuleType
import unittest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "maya_pbr_wrangler.py"

maya = ModuleType("maya")
maya.cmds = ModuleType("maya.cmds")
maya.mel = ModuleType("maya.mel")
sys.modules.setdefault("maya", maya)
sys.modules.setdefault("maya.cmds", maya.cmds)
sys.modules.setdefault("maya.mel", maya.mel)

spec = spec_from_file_location("maya_pbr_wrangler", MODULE_PATH)
wrangler = module_from_spec(spec)
spec.loader.exec_module(wrangler)


class TextureDetectionTests(unittest.TestCase):
    def test_standard_texture_set(self):
        paths = [
            "wood_basecolor.png",
            "wood_roughness.jpg",
            "wood_metallic.exr",
            "wood_normal.png",
            "wood_height.exr",
            "wood_ao.png",
        ]

        result = wrangler._classify_texture_paths(paths)

        self.assertEqual(result["base_color"], "wood_basecolor.png")
        self.assertEqual(result["roughness"], "wood_roughness.jpg")
        self.assertEqual(result["metallic"], "wood_metallic.exr")
        self.assertEqual(result["normal"], "wood_normal.png")
        self.assertEqual(result["displacement"], "wood_height.exr")
        self.assertEqual(result["ambient_occlusion"], "wood_ao.png")

    def test_specific_map_wins_over_generic_color_token(self):
        result = wrangler._classify_texture_paths(
            ["skin_subsurface_color.png", "screen_emission_color.exr"]
        )

        self.assertEqual(result["subsurface_color"], "skin_subsurface_color.png")
        self.assertEqual(result["emission"], "screen_emission_color.exr")
        self.assertNotIn("base_color", result)

    def test_camel_case_and_resolution_digits_are_ignored(self):
        result = wrangler._classify_texture_paths(
            ["RockBaseColor_4K.png", "RockNormalGL_2048.png"]
        )

        self.assertEqual(result["base_color"], "RockBaseColor_4K.png")
        self.assertEqual(result["normal"], "RockNormalGL_2048.png")

    def test_unknown_files_are_ignored(self):
        self.assertEqual(
            wrangler._classify_texture_paths(["preview.png", "readme.jpg"]),
            {},
        )


if __name__ == "__main__":
    unittest.main()
