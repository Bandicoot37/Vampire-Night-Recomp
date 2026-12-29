"""ROM-free regression checks for the flexible input integration."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from work.apply_flexible_controls import apply

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "patches/ps2recomp.patch"


def extract_post_patch_lines(text: str, relative_path: str) -> str:
    """Collect added and context lines from the relevant upstream patch section."""
    heading = f"diff --git a/{relative_path} b/{relative_path}"
    if text.count(heading) != 1:
        raise AssertionError(f"Expected exactly one {relative_path} section")
    part = text.split(heading, 1)[1].split("\ndiff --git ", 1)[0]
    lines = []
    for line in part.splitlines():
        if line.startswith("+++") or line.startswith("---") or line.startswith("@@"):
            continue
        if line.startswith("+") or line.startswith(" "):
            lines.append(line[1:])
        elif line.startswith("\\ No newline"):
            continue
        else:
            lines.append("")
    return "\n".join(lines) + "\n"


class FlexibleControlsTests(unittest.TestCase):
    def test_patch_anchors_and_idempotence(self):
        patch = PATCH.read_text(encoding="utf-8")
        with TemporaryDirectory() as temporary:
            checkout = Path(temporary)
            for relative in (
                "ps2xRuntime/src/lib/vpn3_desktop.h",
                "ps2xRuntime/src/lib/ps2_runtime.cpp",
            ):
                target = checkout / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(extract_post_patch_lines(patch, relative), encoding="utf-8")
            apply(checkout)
            desktop = (checkout / "ps2xRuntime/src/lib/vpn3_desktop.h").read_text(encoding="utf-8")
            runtime = (checkout / "ps2xRuntime/src/lib/ps2_runtime.cpp").read_text(encoding="utf-8")
            self.assertIn('VPN3_P1_PAD_SHOOT', desktop)
            self.assertIn('VPN3_P1_PAD_PAUSE', runtime)
            self.assertIn('VPN3_P2_KEY_SHOOT', runtime)
            self.assertIn('vpn3::Point p2KeyboardAim', runtime)
            self.assertIn('settings.playerMode = vpn3::setting("VPN3_PLAYER_MODE", vpn3::Automatic, vpn3::Automatic, 5);', runtime)
            apply(checkout)
            self.assertEqual(desktop, (checkout / "ps2xRuntime/src/lib/vpn3_desktop.h").read_text(encoding="utf-8"))
            self.assertEqual(runtime, (checkout / "ps2xRuntime/src/lib/ps2_runtime.cpp").read_text(encoding="utf-8"))

    def test_ingame_menu_supports_keyboard_player_two(self):
        patch = (ROOT / "patches/kzgs.patch").read_text(encoding="utf-8")
        self.assertIn(r"Solo P2 (Mouse + Keyboard)\0Mouse + Keyboard (Player 2)\0", patch)

    def test_launcher_bindings_match_runtime(self):
        launcher = (ROOT / "outputs/Starta-Vampire-Night-snabbare.pyw").read_text(encoding="utf-8")
        for key in ("p1_pad_shoot", "p1_pad_reload", "p1_pad_coin", "p1_pad_start",
                    "p1_pad_pause", "p2_key_shoot", "p2_key_reload", "p2_key_coin",
                    "p2_key_start", "p2_key_up", "p2_key_down", "p2_key_left", "p2_key_right"):
            self.assertIn('"' + key + '"', launcher)
        self.assertIn('"Mouse + Keyboard (Player 2)"', launcher)
        self.assertIn('env["VPN3_P2_KEY_SPEED"]', launcher)


if __name__ == "__main__":
    unittest.main()
