"""Apply Bandicoot flexible cabinet input additions after the pinned upstream patches.

The generated PS2Recomp checkout is not committed to this repository.  Keep these
small modifications separate from the large upstream patch so they can be reviewed
and updated independently. Re-applying to an already modified checkout is safe.
"""
from pathlib import Path
import sys


def replace_once(path: Path, original: str, replacement: str) -> None:
    data = path.read_text(encoding="utf-8")
    if replacement in data:
        return
    count = data.count(original)
    if count != 1:
        raise RuntimeError(f"Flexible controls: expected exactly one anchor in {path}, got {count}: {original[:90]!r}")
    path.write_text(data.replace(original, replacement, 1), encoding="utf-8")


def apply(source: Path) -> None:
    desktop = source / "ps2xRuntime/src/lib/vpn3_desktop.h"
    runtime = source / "ps2xRuntime/src/lib/ps2_runtime.cpp"

    replace_once(desktop,
        """        bool shoot() const { return pressed(GAMEPAD_BUTTON_RIGHT_TRIGGER_2) || pressed(GAMEPAD_BUTTON_RIGHT_FACE_DOWN); }
        bool reload() const { return pressed(GAMEPAD_BUTTON_LEFT_TRIGGER_2) || pressed(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT); }
        bool coin() const { return pressed(GAMEPAD_BUTTON_MIDDLE_LEFT); }
        bool start() const { return pressed(GAMEPAD_BUTTON_MIDDLE_RIGHT); }""",
        """        // A zero binding keeps the original dual-button default. A positive
        // binding selects one raylib gamepad button (1..17).
        bool action(const char *variable, std::initializer_list<int> defaults) const
        {
            const int selected = setting(variable, 0, 0, GAMEPAD_BUTTON_RIGHT_THUMB);
            if (selected)
                return pressed(selected);
            for (const int button : defaults)
                if (pressed(button))
                    return true;
            return false;
        }

        bool shoot() const { return action("VPN3_P1_PAD_SHOOT",
            {GAMEPAD_BUTTON_RIGHT_TRIGGER_2, GAMEPAD_BUTTON_RIGHT_FACE_DOWN}); }
        bool reload() const { return action("VPN3_P1_PAD_RELOAD",
            {GAMEPAD_BUTTON_LEFT_TRIGGER_2, GAMEPAD_BUTTON_RIGHT_FACE_RIGHT}); }
        bool coin() const { return action("VPN3_P1_PAD_COIN", {GAMEPAD_BUTTON_MIDDLE_LEFT}); }
        bool start() const { return action("VPN3_P1_PAD_START", {GAMEPAD_BUTTON_MIDDLE_RIGHT}); }""")

    replace_once(runtime,
        'settings.playerMode = vpn3::setting("VPN3_PLAYER_MODE", vpn3::Automatic, vpn3::Automatic, lastMode);',
        'settings.playerMode = vpn3::setting("VPN3_PLAYER_MODE", vpn3::Automatic, vpn3::Automatic, 5);')

    replace_once(runtime,
        """    bool padOwnsPlayerOne = false;
    auto lastAimPoll = std::chrono::steady_clock::now();""",
        """    bool padOwnsPlayerOne = false;
    vpn3::Point p2KeyboardAim{0.5, 0.5};
    auto lastAimPoll = std::chrono::steady_clock::now();""")

    replace_once(runtime,
        """        const bool mixed = pauseSettings.playerMode == vpn3::MouseAndController;
        const bool soloP2 = pauseSettings.playerMode == vpn3::SoloP2;""",
        """        const bool mixed = pauseSettings.playerMode == vpn3::MouseAndController;
        const bool keyboardP2 = pauseSettings.playerMode == 5;
        const bool soloP2 = pauseSettings.playerMode == vpn3::SoloP2;""")

    replace_once(runtime,
        """            const bool firstPadPause = !mixed && pads[0].pressed(GAMEPAD_BUTTON_RIGHT_FACE_UP);""",
        """            const bool firstPadPause = !mixed && !keyboardP2 &&
                pads[0].action("VPN3_P1_PAD_PAUSE", {GAMEPAD_BUTTON_RIGHT_FACE_UP});""")

    replace_once(runtime,
        """                if (soloP2 || mixed || pads[0].index < 0 || !focused || mouseMoved || shoot[0] || reload[0])""",
        """                if (soloP2 || mixed || keyboardP2 || pads[0].index < 0 || !focused || mouseMoved || shoot[0] || reload[0])""")

    replace_once(runtime,
        """                    !soloP2 && !mixed && pads[0].index >= 0 ? &pads[0] : nullptr,
                    !singlePlayer && second.index >= 0 ? &second : nullptr};""",
        """                    !soloP2 && !mixed && !keyboardP2 && pads[0].index >= 0 ? &pads[0] : nullptr,
                    !singlePlayer && !keyboardP2 && second.index >= 0 ? &second : nullptr};""")

    replace_once(runtime,
        """            // Practice starts seat 0 automatically. Keep service input on the primary seat too.""",
        """            // Optional second-player keyboard: independent digital aim and buttons.
            // Raylib keys are already polled by PollInputEvents once per frame.
            if (keyboardP2 && focused)
            {
                const auto held = [](const char *variable, int fallback)
                {
                    return IsKeyDown(vpn3::setting(variable, fallback, 0, 348));
                };
                const auto pressedKey = [](const char *variable, int fallback)
                {
                    return IsKeyPressed(vpn3::setting(variable, fallback, 0, 348));
                };
                double dx = double(held("VPN3_P2_KEY_RIGHT", KEY_L)) -
                            double(held("VPN3_P2_KEY_LEFT", KEY_J));
                double dy = double(held("VPN3_P2_KEY_DOWN", KEY_K)) -
                            double(held("VPN3_P2_KEY_UP", KEY_I));
                const double magnitude = std::hypot(dx, dy);
                if (magnitude > 1.0)
                {
                    dx /= magnitude;
                    dy /= magnitude;
                }
                const double speed = vpn3::setting("VPN3_P2_KEY_SPEED", 65, 10, 200) / 100.0;
                p2KeyboardAim.x = std::clamp(p2KeyboardAim.x + dx * seconds * speed, 0.0, 1.0);
                p2KeyboardAim.y = std::clamp(p2KeyboardAim.y + dy * seconds * speed, 0.0, 1.0);
                enabled[1] = true;
                drawSight[1] = true;
                pointers[1] = {viewport.x + viewport.width * p2KeyboardAim.x,
                               viewport.y + viewport.height * p2KeyboardAim.y};
                shoot[1] = pressedKey("VPN3_P2_KEY_SHOOT", KEY_RIGHT_CONTROL);
                reload[1] = pressedKey("VPN3_P2_KEY_RELOAD", KEY_RIGHT_SHIFT);
                start[1] = pressedKey("VPN3_P2_KEY_START", KEY_P);
                if (!freePlay && pressedKey("VPN3_P2_KEY_COIN", KEY_SIX))
                    ++coins;
            }
            // Practice starts seat 0 automatically. Keep service input on the primary seat too.""")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_flexible_controls.py <PS2Recomp checkout>")
    apply(Path(sys.argv[1]))
