# Flexible controls (Bandicoot fork, experimental)

This fork adds configurable controls without requiring ROM modifications. The
settings are saved in the normal Vampire Night user profile and are passed to
the locally compiled Windows runtime when the game starts.

## Configure in the launcher

Open **Settings → Controls**.

- **Player 1:** keyboard/mouse actions (Shoot, Reload, Coin, Start, Fullscreen
  and Screenshot) remain rebindable. A new **Player 1 controller buttons**
  section lets you choose any supported gamepad button for Shoot, Reload,
  Coin, Start or Pause. **Default** preserves the original two-button
  Shoot/Reload shortcuts.
- **Player 2:** the existing gamepad button mappings remain available. A new
  keyboard section exposes independent key bindings for Shoot, Reload, Coin,
  Start, Up, Down, Left and Right, plus aim speed.
- **Player input → Mouse + Keyboard (Player 2):** Player 1 uses the mouse and
  keyboard, while Player 2 aims and acts with the separately assigned
  keyboard keys. The gamepad input for both seats is disabled in this mode.
- **Automatic / Mouse + Controller / Two Light Guns / Single Player / Solo P2**
  retain their previous behavior, except that P1 gamepad button mappings are
  now configurable where the gamepad is used.

Defaults for Player 2 keyboard mode:

| Action | Key |
| --- | --- |
| Aim | I, J, K, L |
| Shoot | Right Ctrl |
| Reload | Right Shift |
| Coin | 6 |
| Start | P |

Gamepad support uses the same raylib/GLFW gamepad interface as the existing
runtime. This does **not** yet provide MAME-level input remapping for arbitrary
HID axes, individual gun triggers, multiple simultaneous bindings per action,
or per-device GUID assignments. Two-gun Raw Input support is unchanged.

## Build and verification

The Windows build applies `work/apply_flexible_controls.py` to the freshly
patched PS2Recomp checkout before compilation. This is intentionally separate
from the large upstream patch. The script checks anchors and can run repeatedly
without duplicating changes.

The `Flexible controls checks` workflow validates Python syntax, patch
anchors, and idempotence without game data. A real Windows compilation and
physical controller/light-gun test are still required before treating the
changes as stable.

For example, the runtime recognizes these environment variables:

```text
VPN3_PLAYER_MODE=5
VPN3_P1_PAD_SHOOT=12
VPN3_P1_PAD_RELOAD=10
VPN3_P2_KEY_SHOOT=345
VPN3_P2_KEY_RELOAD=344
VPN3_P2_KEY_SPEED=65
```

These are normally generated automatically by the launcher.
