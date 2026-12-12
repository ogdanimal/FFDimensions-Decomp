# Input (B3)

Written 2026-12-07 by worker B. Addresses are image offsets. **V** = verified in code, **I** = inferred.

## Entry points (V)

| Native (JNI) | Notes |
|---|---|
| `touch(int action, int id, float x, float y)` (`0x41b47c`) | **Action first, then finger id.** (Earlier notes said `(id, action, …)`; that is wrong.) Action 0 down, 1 move, 2 up (3 and above are treated like move). Ids 0 and 1 only; others ignored. Ignored until the first `render` has run |
| `resetTouch()` (`0x41b4e4`) | Clears all touch state |

- `x`, `y`: **surface pixels, top-left origin**, the same space as `sizeChange(w, h)`. Java only clamps them
  to the surface. On a HiDPI host pass drawable pixels, not window points.
- Java sends these directly from `onTouchEvent` as events arrive; with two fingers a move sends both.

## A quick tap can be lost (V)

`MtxTouchPanel::SetData` (`0x37f7bc`) records state; `Update` (`0x37f858`) samples it once per **30 Hz**
logic tick. If down and up both arrive between two `Update` calls, the press is never seen: no trigger and
no release. The host must hold a press for at least one logic tick before delivering the up (relevant to
mouse clicks, trackpads and scripted input). Queue the up and send it after the next tick that ran logic,
or delay it by about 50 ms.

## Back key (V)

No other keys, and no gamepad handling in Java or native.

- `MainScene::Run` calls `getKeyEvent()` each logic tick: return bit 1 (value 2) if back was pressed since
  the last call, and clear it.
- It then calls `assignBackButton(int enable)` (on while a menu, dialog or save screen is open). When
  disabled, drop any pending press; Android then handles back itself.
- A back press reaches the game as key bit `0x400000` in `App+0x28`.
- Mapping Escape or a controller B button to this is the cheap desktop equivalent.

## Coordinates inside the game (V)

Raw pixels are stored as received. Getters convert on read: `virtual = (raw - viewportOffset) * (640/vpW,
384/vpH)`, using the letterbox values `MainScene::SetViewPort` puts in the panel. UI code therefore works in
the 640x384 space.

## `MtxTouchPanel` layout (V; at `MtxView+0x3c`, from `GetTouchInfo` `0x37ff24`)

| Offset | Field (per-finger fields are [2]) |
|---|---|
| +0x00 | finger count at last `Update` |
| +0x04 | just pressed |
| +0x06 | held |
| +0x08 | ticks held (int) |
| +0x10 | just released |
| +0x14 | tracking since a press; +0x18 ticks since it |
| +0x20 / +0x30 / +0x40 | current / previous / press-start position (float2) |
| +0x50, +0x56, +0x58 | pending count, pending held, pending position (written by `SetData`) |
| +0x68 | hit-rect count; entries of 0x18 bytes from +0x6c (id, shape 1 rect / 2 circle, x, y, w, h), max 64 |
| +0x674 / +0x67c | read-time scale and offset |

## Hit testing (V for the mechanism, I for coverage)

- Battle and some menus register rects each tick (`StartTouchRectCheck`, `SetTouchRect`) and ask
  `GetHitTouchRectID` / `GetHitStartTouchRectID`; the last registered rect wins.
- Menu widgets (`MenuWidget::Update`) test their own rectangles against `GetPosition` and the
  pressed/held/released flags.
- Title screen: a tap is a release with total movement of at most 6 virtual units (`CalcMoveLength`).
- Field walking and dragging (world map, battle lists) use current, start and previous positions
  (`FieldClass::MoveMainProcess`, `MenuClass::ExecWorldMap`).
