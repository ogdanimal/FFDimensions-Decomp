# B34 (12-08): Help list "Controls" row, answers Q63-Q67 and Q29

V = read in the decompile / Capstone scan / data files, I = inferred. Addresses are image offsets (Ghidra - 0x100000). Static only. Own words. Layout records read with a small script from `orig/obb/layout.dat` (14-byte records, B24 format; `GetLayoutDataParam` params 2/3/6/7 = x/y/w/h).

## Q63 (V): what `ResetWidget` case 0xb reads (0x3fae04)

The case splits on page mode `+0x888`.

**Page mode 1 (the list, what M is changing):**
- Eight widgets are added to the widget table (`+0x8a4`), ids 20000..20007, flags 8 (list row), x = record 0x179 x + 2 (= 2), y = record 0x179 y + 2 + k*0x2c (= 26 + 44k), w/h from one packed constant (`DAT_0016f580`, presumably 588x44, matching the 0x24c x 0x2c drawn box; the value itself I did not decode, I). The eight are fixed; the real row count is NOT a widget count. A row that is not one of the eight visible slots only gets a widget by scrolling (the widgets are fixed screen slots, and MoveWidget/DrawWidget map them to row = scroll/44 + k, I).
- Scroll window: `+0xbec` = 0x179 (layout record whose x/y/h feed `MoveWidget` scrollbar and drag), `+0xbf0` = rec 0x179 y + 2 = 26 (window top), `+0xbf8` = rec 0x179 h - 4 = 308 (window height), `+0xbf4` = 0x2c (row pitch), `+0xbfc` = a constant pair (`DAT_0016f438`, scrollbar flags, not decoded).
- Scroll range: `+0xbe8` = `GetHelpColumnCount` = `GameClass+0x7bfd0` (the number of help columns = row count). `MoveWidget` then clamps `+0xbe4` to `0 .. 44*rows - 308` (V, 0x3fadb0 region: upper limit pitch*count - window height, lower limit 0).
- Scroll start: `+0xbe4 = +0xc04` (the value saved when the page view was entered, 0 otherwise).

**Page mode 2 (text page):** same record 0x179 window (+0xbf0 = 26, +0xbf8 = 308), pitch `+0xbf4` = 0x18, `+0xc04 = old +0xbe4` (saves the list scroll), `+0xbe4 = 0`, `+0xbe8` = `GetHelpTotalLineCount(+0x890)` = line count - 1.

Row count source (V): `GetHelpColumnCount` just returns `GameClass+0x7bfd0`, set by `LoadHelp` 0x3dd9b4 from `+0x4de30`, a u16 BE read in `LoadMessageData` 0x3dcc58 from a data blob (the help column table). I did not find the number in the section tail; `+0x4de34` = count - 1 and is the index `DrawHelpPage` treats as special (font size reset) (V). So adding a host row changes nothing here as long as M leaves these alone.

## Q64 (V): space above row 0

Records (virtual 640x384 space):

| rec | what | x | y | w | h |
|---|---|---|---|---|---|
| 0x178 (376) | window, title strip | 0 | 0 | 640 | 24 |
| 0x179 (377) | window, list body | 0 | 24 | 640 | 312 (to y 336) |
| 0x17a (378) | text, string id 159 ("Help"), centred in a 640x24 box | 0 | 0 | 640 | 24 |
| 0x17b (379) | row text origin | 22 | 32 | - | - |
| 0x17c (380) | cursor (hand), drawn at dy = row offset | 6 | 30 | - | - |
| 0x17e (382) | page view title text (header column text) | 0 | 0 | 640 | 24 |

- Row 0's box (DrawBorderWindow) is at x 2, y 26 (list y 24 + 2), 588 x 44, so rows occupy y 26..70, 70..114, ... The text is at x 54 (22 + 0x20), y 40 (32 + 8); the hand at x 6, y 30.
- **There is no free space above row 0 inside the list window.** The body window starts at y 24 and row 0 starts at y 26 (2 px margin). The scissor is x 0, y 26, 640 x 308, so anything drawn there is clipped to rows (a host row must be drawn after `ResetScissor`, or in the strip).
- Visible rows: 308/44 = exactly 7.0 rows at scroll 0; the 8th loop iteration is clipped (I: only full rows 0..6 show).
- `DrawHelpColumn` draws the strip itself only as the text record 0x17a (DrawLayoutData 0x17a after `DrawWidget`); `0x178` (the strip window) is not drawn by Help (V: no call), so the strip is the menu background with centred text "Help" (id 159). The strip is 24 px tall by 640 wide.

Where a host row could go (I, ordered by effort):
1. **In the title strip**, y 0..24 (24 px, 640 wide): a host "Controls" pill (for example x 430..630, y 2..22) beside the centred "Help" text, with a host focus state: Up at row 0 (or a dedicated button) moves focus to it; A opens the host Controls page. No game-side change at all. The game list is untouched; the host just hides the game hand (rec 0x17c draw) while the strip has focus.
2. **Shift the list down 44 px** (rows 26+44 ...): needs a negative scroll, but `MoveWidget` clamps `+0xbe4` to >= 0 every frame (V, store at 0x3fadc0/0x3fadcc). So it would need a patch of that clamp or a drawing/hit-test offset in `DrawHelpColumn` and the widget y stores in `ResetWidget` (0x3fa... rows at `+0x8ac = y + k*0x2c + 2`); larger change, and the row count/`HelpFuncColumn` mod arithmetic stays unchanged since the host row is not an index.
3. **Host row = the first row slot** when scroll is 0, with the real rows pushed: not possible without option 2.

Recommendation: option 1; or draw a full-width host row in a band squeezed into y 24..26 is impossible (2 px).

## Q65 (V): idx 14 special action

In `HelpFuncColumn` (0x405744): when the chosen index (`+0x890`, or the tapped widget 20000+i) is 14 (0xe), instead of opening the page view (`+0x88c = 2`) it calls the Java method `webTo(String)` on the activity (JNI via the JNIEnv/JNIActivity globals) with the URL `http://www.jp.square-enix.com/privacy/` (the Square Enix privacy policy). It plays SE 1 and returns 0. So row 14 is the "Privacy Policy" link row (by the code; I did not check the string in data). The same code runs for both the A press (`KeyTrigger 0x100020`) and a tap of the highlighted row. The page view's "special" row compare in `DrawHelpPage` is a different index (`+0x4de34` = count - 1, V): it only resets the font size when drawing that last entry, so the privacy row (14) is probably also the last (I: count = 15 would match; needs the data count, see static check S1).

## Q66 (V): PLT stubs 0x43e130-0x43e160

All four are 16-byte thunks (`functions.tsv` type `thunk`), PLT-style, into `GameClass`:

| stub | target | target addr | returns here |
|---|---|---|---|
| 0x43e130 | `GameClass::GetHelpColumnCount` | 0x3f3430 | `GameClass+0x7bfd0` (row count n) |
| 0x43e140 | `GameClass::GetHelpPageCount(int idx)` | 0x3f3440 | (lines[idx] + 15) / 17 where `lines` = per-column line array at `+0x7bfd8` |
| 0x43e150 | `GameClass::GetHelpTotalLineCount(int idx)` | 0x3f3470 | lines[idx] - 1 |
| 0x43e160 | `GameClass::GetHelpMessageColumn(int idx)` | 0x3f34c0 | the C string pointer of the first line of column idx (from `+0x7bfe0`), or 0 when idx >= n |

(Whether the stub is literally an `adrp/ldr/br` PLT stub or a direct `b` to the target: the Ghidra function list calls them thunks of those names; I did not disassemble the four bytes. The names are the ones that matter for recompiled-code hooks.) Note the same-named `MenuClass::InitHelpInfo/SetHelp` etc. are separate. `GetHelpColumnCount` is read in `HelpFuncColumn` (the mod n for up/down wrap) and in `ResetWidget` (`+0xbe8`); so a host row stays out of both if the host intercepts keys before the game.

## Q67: `+0x890` reset and `+0xbe4`

- **+0x890 is not reset by `MenuInit` (0x3f6df8) or `InitMenuMode` (0x3f6fa8) (V, Capstone scan of all stores to `[x,#0x890]`: none in either).** The stores are in `SetHelp` 0x405468 and its twin 0x405608 (sets idx = param 1 or 0 when "topStart"), `SetHelpDialog` 0x405538/0x4053cc, `HelpFuncStart` 0x4056a4 (idx 0), `HelpFunc` state 0 (idx 0, `HelpFunc` 0x401dec), and `HelpFuncColumn` (wrap math and tapped widget). Note `SetHelp` (not `InitMenuMode`) is what opens mode 0xb and sets the page mode `+0x888` to 1 (topStart) or 2 (page); then `ResetWidget` runs.
- **`+0xbe4` does not follow `+0x890` anywhere in Help (V).** Every store to `[x,#0xbe4]` in a `MenuClass` function: `InitMenuMode` (zeroes `+0xbe4`/`+0xc04` at entry, 0x3f6ff8 region), `ResetWidget` case 0xb (0x3fb858 sets `+0xbe4 = 0` page mode; 0x3fb8d0 sets `+0xbe4 = +0xc04` list mode), `MoveWidget` (touch drag, inertia, wheel +-8, scrollbar, clamp; 0x3fac54, 0x3fad78..0x3fadcc), plus other screens' functions (Job/Ability/Item/Magic/Equip/shop) and `ScrollTo` 0x4037e8 / `SetScrollPotision` 0x41168c. None of the Help functions (`HelpFunc*`, `DrawHelp*`) writes it, and `ScrollTo` has no Help caller (V by symbol scan above).
- **`+0x8a0` (the "start row - 6" hint set by `SetHelp`/`HelpFuncStart` as `MATH_MAX(idx-6,0)`) is written only and never read (V: no `ldr [x,#0x8a0]` in a `MenuClass`/Help function; the loads at 0x391228..0x43cc94 belong to other classes).** So even entering the list at a row above 7 scrolls nothing.
- Consequence (V for the code, I for what the player sees): with a controller, Up/Down changes `+0x890` only. The highlight (`DrawHelpColumn` draws record 0x17c only for the row equal to `+0x890`) goes off screen past row 6 until something moves `+0xbe4`. Host must follow the index itself: `MenuClass::ScrollTo(this, row)` (0x4037e8) already does the right thing for the 0xbf4=44 pitch (scroll up if the row top is above `+0xbe4`; scroll down if its bottom is below `+0xbe4+308`), and `MoveWidget` clamps afterwards. M's padui path presumably does the same (not checked).

## Q29 (V): `HelpFuncPage` (0x405928), the page view

- **Up/Down do not scroll or turn pages.** The key repeat mask is `0x150070` = L (0x10000) | R (0x40000) | OK (0x100000 + 0x20) | 0x10 | 0x40 (Up 0x20000 and Down 0x80000 are not in it). Direction: previous (-1) if `0x10010` (L / 0x10) is held, otherwise next (+1).
- Turning: `+0x894` (page index) = (page + dir) mod `GetHelpPageCount(idx)`, only if there are at least 2 pages; sound 1.
- Exit: Back (`0x400000` trigger or widget 0x186) or OK/next at the last page (page + dir == page count with an OK press) returns to the list: `+0x88c = +0x89c & 1` (1 = came from the list, so back to the list; 0 = came from a dialog, leaves Help).
- **The page index is not used for drawing.** `+0x894` is read only inside `HelpFuncPage` (V: only two loads, both there); `DrawHelpPage` 0x405cdc draws lines starting at `+0xbe4 / 24` (pitch 0x18) for `+0xbe8` = line count - 1 lines, i.e. the text is a **pixel-scrolled text view, scrolled only by `MoveWidget` (touch drag / scrollbar / wheel)**. So L/R/OK on the page view only play a sound and count; on the pad nothing scrolls. Text height: lines * 24 in a 308 px window.
- Therefore the CONTROLLER-UI H2 plan "up/down Scroll" needs a host write: Up/Down (and L/R as page-ups) should change `+0xbe4` by 24 px (or a page = 12 lines, window 308/24 = 12.8) clamped to `0 .. 24*(lines-1) - 308`, which is exactly what `MoveWidget` clamps at. No game page-turn is needed; hide the drag bar's meaning, or let it show scroll position (it reads `+0xbe4`, so it will move).

## Claims marked I

Static (orchestrator can check):
1. Q63: the packed widget size constant `DAT_0016f580` = (588 wide, 44 high); the scrollbar flag pair `DAT_0016f438`.
2. Q63/Q65: the help column count (n) and that idx 14 is also the last (`+0x4de34` = n-1 = 14, so n = 15). Needs the u16 BE count in the help blob read at `LoadMessageData` 0x3dcc58 (uVar7+0x38).
3. Q64: that record 0x178 is not drawn on the Help screens (a grep for decimal 376 or the literal `0x178` in Help draw code found none; a Capstone scan for `mov w,#0x178` in `DrawMenuBG`/`DrawHelp*` would settle it).
4. Q64: widths: widget w/h = 588 x 44 and exactly 7 full rows visible.
5. Q66: that the four stubs are `adrp/ldr/br` PLT stubs (not `b`) to the named functions (names V from `functions.tsv`; first words not disassembled).
6. Q67: no other store to `+0x890` / `+0xbe4` through a computed address (`add x,#0xbe4` then store; `InitMenuMode` uses this form) in a Help path (the scan matched `[x,#imm]` stores).

Runtime (M checks):
1. Q67: with Down held past row 6 the hand disappears without a host scroll; `ScrollTo(row)` (or an equivalent write to `+0xbe4`) brings it back and `MoveWidget`'s clamp does not undo it.
2. Q64: a host-drawn pill in the strip (y 2..22, right half) shows over the "Help" text without clipping, and the game hand is hidden while the strip has focus.
3. Q29: on the page view, L/R/OK change nothing visible (only exit at the last press), and Up/Down change nothing; a host write to `+0xbe4` scrolls the text and the scrollbar follows.
4. Q65: A on row 14 calls `webTo` and does nothing on a host without that Java method (the recompiled JNI stub): the host should swallow or no-op it in controller mode.

> Orchestrator check 12-08: 0x43e130 is a PLT stub (adrp x16 / ldr x17,[x16,#0x2f0] / br x17), so static I item "stub kind" is **V** (PLT). Java `webTo` (idx 14, privacy link) is already a no-op in our fake JNI (src/runtime/jni.c:191 no-op list), so A on row 14 only plays SE 1 in the port; no swallow needed.
