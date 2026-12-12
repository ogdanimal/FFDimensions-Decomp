# Gamepad / keypad survey (B19)

Written 2026-12-07 by worker B. Addresses are image offsets (Ghidra address minus 0x100000). **V** = verified in code,
**I** = inferred. "Cursor V/I" = a visible cursor/highlight is drawn for the keypad focus (V: found the draw code that
reads the same index the keys change; I: only indirect evidence).

> **Implemented:** the host gamepad UI lives in `src/runtime/padui.c` (Worker A gen 7, main 73962fa/57994cf); see
> `docs/NOTES.md` "Gamepad UI". Shops (incl. the magic shop), field YES_NO/DIVERGE, the chapter prompt, world map
> viewer and the battle item list were checked on screen in gens 8-11 (NOTES); PurchaseScene/PasswordScene are dead
> code in Android 1.2.0 (NOTES "Gamepad UI", checked in the binary by A gen 11).

## 0. Corrections from on-screen tests (supersede the survey below)

All V (on screen, A gen 7, 12-07):

1. Save-scene Yes/No (SaveSceneExec mode 10: resume/load/save confirm) is not a DialogExec dialog. It is keypad-driven
   through `GameClass+0x4e0f8` (0 = Yes, 1 = No, default No, up/down toggles, A takes it) plus MenuClass zones
   0x142/0x143. Android draws no cursor for it (the host draws one).
2. Formation: cursor flag `+0xb9` is only set in state 1 (after a pick). In state 0 nothing is drawn and keys have no
   visible effect. Picking/swapping goes through the party panel's member items (array at `+0xb0`).
3. Battle target select: battler touch rects are built only on ticks with a touch press/release, not every tick. The
   usable path is the target list (mode 1: first tap selects, a tap on the selection confirms). The command list is
   mode 0 (one tap confirms).
4. Config DOES draw a hand cursor on rows (the survey said none).
5. Title menu needs two taps: the first selects (shows the hand), the second starts.
6. The battle panel's PAUSE puts BattleClass (`GameClass+0x44d80`) into state `+0x6de8` = 5; any touch release resumes.
   ESCAPE is not that state.
7. Main menu: up/down = +-1 as written, but left/right do nothing and the entries are drawn as a 2x5 grid (the host
   remaps left/right = +-1, up/down = +-2).
8. Field YES_NO / DIVERGE (`MoveMessageSelect`, A gen 11): the list is select-first (mode 2) with the hand on the first
   option; there is no cancel key at all (the function reads no keys; the scripts' last option, No / Leave, is the way
   out). Checked by pad at map 505 (inn) and map 902 (Moogle shop DIVERGE).

## 1. The key layer (V)

- Raw words in the App object: `App+0x24` held, `App+0x28` trigger (the Android back key writes `0x400000` there, from
  `MainScene::Run` `0x3f678c`), plus `App+0x2c` held / `App+0x30` trigger that game code ORs in (field slide pad, widgets).
  `GameClass::SetKeyData` (`0x3d8178`) runs once per 30 Hz logic tick: held word `GameClass+0x17544 = 0x24|0x2c`, trigger
  word `+0x17548 = 0x28|0x30`, then clears `0x24/0x28/0x2c/0x30`. So **every bit must be re-written every tick it should be
  held**, and a bit written in tick N is seen in tick N+1.
- Readers: `KeyState(m)` = held, `KeyTrigger(m)` = trigger, `KeyRepeat(m)` = repeat word `+0x1754c` (all "any bit of the mask").
- **Repeat word (V, from SetKeyData):** a new trigger sets repeat = trigger bits and arms a counter of 4. While the *held*
  word equals that first trigger value exactly (a single key held), the counter counts down and after 4 ticks the repeat
  word = held, and then **fires every tick (30/s)**. A trigger-only pulse (no held bit) gives exactly one KeyRepeat step.
  Menus therefore step once per trigger pulse; the host should pulse and make its own repeat rate (see section 6).
- No global "keypad mode" switch exists (V): there is no config option, system-setting read or Java call that turns the keypad
  UI on or off; the keypad code is always live. `IsIPad` (`0x37ff54`) returns 0; `IsE3Mode` only gates Config/Save entries.
  Java only supplies the back key (`getKeyEvent` bit 1 -> `App+0x28 = 0x400000`; `MainActivity.onKeyDown` keyCode 4 only, and
  only while `assignBackButton(1)` is set: set while a dialog, the save scene, the menu or (in battle) some state flags are
  active, so in plain field walking the Android back never reaches the game; the host should bypass Java and write the bit).
- The softkey bar is dead on Android: `ReserveSoft` (`0x3d985c`) only stores two ids at `GameClass+0xa4/+0xa8`; its reader
  `GetSoft` (`0x3ec8a0`) has no caller (V, no `bl`/`b` and no PLT entry).
- **No cursor is hidden on touch builds (V):** the cursor sprite (`GameClass::DrawCursor` `0x3e18d0`, blinking via
  `GameClass+0x17540`) is drawn unconditionally by the screens below, and a touch tap just writes the same index the keys change.
  The only visibility flags are per-widget bytes (`JobsMenuButton+0xb4`, `JobsMenuMemberInfoItem+0xb8/+0xb9`) that the menu
  code itself sets from the keypad focus (e.g. `FormationFunc`, `MenuSelectFunc`); `JobsMenuButton::setEnableCursor`
  (`0x3ac888`) has no caller (V). Nothing to turn on.

### Key bits (V for use, I for the phone-key naming)

| Bit / mask | Meaning in the code |
|---|---|
| `0x1` | digit 0 (not used by menus; battle `BattleScene` state 2 treats Trigger(1) as a stop/leave shortcut, `0x383b08`: **never send it**) (I: debug) |
| `0x2..0x200` | digits 1..9 (`GetInputKey` `0x3ec818` maps them to 0..9). 2 = up, 4 = left, 6 = right, 8 = down, 5 = OK (the masks below pair each direction with its digit) |
| `0x10000` / `0x20000` / `0x40000` / `0x80000` | left / up / right / down |
| `0x100000` | centre OK |
| `0x200000` | secondary / left softkey (swap view, special action; field: open save menu) |
| `0x400000` | right softkey = **cancel/back** in every menu; in the field = **open the main menu**; this is also what Android back becomes |
| Common masks | confirm `0x100020`; left `0x10010`; right `0x40040`; up `0x20004`; down `0x80100`; any of 4 dirs `0xf0154`; up/down `0xa0104`; left/right `0x50050`; "previous member" `0x82` (keys 1+7); "next member" `0x208` (keys 3+9); "any key" `0x7f03fe` (everything but 0) and `0x1f03fe` (digits 1-9, dirs, OK; not 0x200000/0x400000) |

Using only `0x10000/0x20000/0x40000/0x80000/0x100020/0x200000/0x400000` (+`0x82`/`0x208`) covers every context, because
each digit bit is OR'd with its direction in every mask. Exception: `IsBtlWait` (`0x384850`) tests `KeyRepeat(0x100000)`
only, so confirm should always carry `0x100000` as well as `0x20`.

## 2. Per-screen table

Legend: **K** = keypad path exists; **T** = touch only (no key read, checked by listing every `KeyState/Trigger/Repeat` call
and every raw `+0x17544/48/4c` access in the function, and the callers listed in the request). "Cursor" V/I as above.

| Screen | Function (addr) | Keys read | Cursor |
|---|---|---|---|
| Boot logo | `BootScene` `0x3da824` | Trigger `0x100020` skips | n/a |
| Title: press-to-start | `TitleScene` `0x3daaf0` state 1 | Trigger `& 0xff9fffff` (any key except `0x200000/0x400000`) | n/a |
| Title menu (New Game / Continue / ... buttons, cloud button) | `TitleScene` state 3 (`MenuWidget` `+0x169e8`), state 2000 (links menu) | **T**: only `MenuWidget::Update` result (`+0x44` item id) and a touch zone for the cloud button. State `0x3e9` also accepts Trigger `0x100020` (a "tap to continue" prompt) | none |
| Save / Load list (15 slots) | `SaveSceneExec` `0x3d9d1c` state 1 | K: Repeat `0xa0104` up/down (`0x20004` = -1, else +1) wraps over 15 slots (`GameClass+0x4e0f0`), Trigger `0x100020` confirm, Trigger bit 22 or touch id `0x186` back; further states = confirm dialogs (`DialogExec`) | **V** `DrawSaveSlot` `0x3eeb7c` draws the cursor sprite at slot == `+0x4e0f0` |
| Generic dialog (`StartDialog`) | `GameClass::DialogExec` `0x3d9ba8` | K for **back = No** (Trigger bit 22 -> result `0x65`) and for button-less dialogs (`+0x4def4 == 0`) Trigger `0x100020` -> result 100. **Two-button dialogs: Yes (result 100) is touch only** (widget result id 1; id 2 = No) | none (buttons) |
| Name entry (event NAME_INPUT, `0x6c`) | `MenuClass::NameInputFunc` `0x401c50` | **T**: touch on the field starts the Java text box (`createEditText`); buttons `0x162` reset / `0x163` OK are widget ids | none |
| Field text window | `FieldClass::MoveMessage` `0x3c4c3c`, story text `MoveSentence` `0x3c6b44` | K: Trigger `0x1f03fe` speeds/turns the page | n/a |
| Field YES_NO / DIVERGE choice window | `FieldClass::MoveMessageSelect` `0x3c5834` (widget `FieldClass+0xfc00`) | **T**: widget result id 1, chosen index in `+0x48`; no key read in it or `DrawMessageSelect` | none |
| Field: interact | `MovePlayer` `0x3b4eb8`, `CheckRangeEvent` `0x3b528c` | Trigger `0x100020` | n/a |
| Field: open main menu / save menu | `MovePlayer` | Trigger `0x400000` (menu, mode `0x30000`) / `0x200000` (save, mode `0x30005`); both need the "menu enabled" checks to pass. On touch these come from the on-screen buttons (widget results 2 and 3, `MoveMainProcess` `0x3b43c4`) | n/a |
| Field: walking | `MoveCharaControl` `0x3b780c` etc. | KeyState `0x10000/0x20000/0x40000/0x80000` (done by A) | n/a |
| Main menu (10 entries) | `MenuSelectFunc` `0x3fc4e8` state 0 | K: Repeat `0x20004` = cursor-1 (wrap, index `MenuClass+0x20`), Repeat `0x80100` = +1, Trigger `0x100020` confirm, `0x200000` toggles the member display (`+0x5f0`), `0x400000` close. Entries 2,6,7,8,9 (mask `0x3c4`) open directly; others go to member select (state 1: Repeat up/down over party slots `+0x38`, confirm, back = to state 0) | **V** `DrawMainMenu` `0x409e80` draws `DrawCursor` at layout entry `0x33 + +0x20` (dim blink while in member select) |
| Job | `JobFunc` `0x3fcc5c` | K: state 0 member/page select Repeat `0x50050` (left/right), confirm `0x100020` -> list; state 1 list: Repeat left/right/up/down (index `+0x28`), confirm, `0x400000` back; state 2 detail: Trigger `0x100020` apply, `0x50050` flip view, `0x400000` back | **V** `DrawJob` `0x40a70c` |
| Ability | `AbilityFunc` `0x3fd5b8` | K: Trigger `0x100020` confirm, `0x400000` back, `0x200000` extra action, Repeat `0x82` prev / `0x208` next member, Repeat `0x20004/0x80100` list; `0x7f03fe` dismisses message states | **V** `DrawAbility` `0x40b7c4` |
| Item | `ItemFunc` `0x3fe0c0` | K: 2-column grid (`+0x28` index, `+0xbe4` scroll): Repeat left/right = -1/+1, up/down = -2/+2 (clamped, no wrap); confirm `0x100020` (I: state 0 -> use/choose target, state 1 = move), `0x200000` (only when the item has a second action) -> state 4, `0x400000` back; target select (state 5..6): Repeat up/down over party; `0x7f03fe` closes result text | **V** `DrawItem` `0x40c080` (second cursor for the swap source `+0x2c`) |
| Magic | `MagicFunc` `0x3ff258` | K: state 0 up/down (`0x20004/0x80100`); list state 1: Repeat left/right/up/down, `0x82`/`0x208` change member, confirm `0x100020`, back `0x400000`; state 2 (target): Trigger `0x250050`, Repeat `0xa0104`, confirm/back | **V** `DrawMagic` `0x40cf48` |
| Equip | `EquipFunc` `0x3ffec8` | K: confirm `0x100020`, `0x200000` (extra, I: strongest/remove-all), back `0x400000`, Repeat `0x82`/`0x208` member, up/down lists; `0x7f03fe` closes messages | **V** `DrawEquip` `0x40db44` |
| Status | `StatusFunc` `0x400b7c` + `SelectMember` `0x402b8c` | K: `SelectMember`: Repeat `0x82` previous / `0x208` next member, `0x400000` back to the main menu (`MenuClass+0x14 = 0`), Trigger `0x100020` (confirm, no visible effect checked); `StatusFunc`: Trigger left `0x10010` / right `0x40040` flip the page (`+0x3ec` toggles) | no cursor needed (I) |
| Formation | `FormationFunc` `0x400c74` | K for **moving**: Repeat up/down = slot `+0x24` (wrap, 8), Trigger left/right = set row (front/back, flag per member `+0x1a2b4`), `0x400000` back. **Picking and swapping is touch only**: no `0x100020` read; the pick/swap happens on widget result 1 (`MenuWidget+0x48/+0x4c`) | **V** by data flow: it writes the cursor flag (`+0xb9`) of the item at `+0x24`, drawn by `JobsMenuMemberInfoItem::Draw` `0x3ae7fc` (`DrawCursor`) |
| Config | `ConfigFunc` `0x4013d0` | **T** except Trigger `0x400000` back; options are widget toggles/sliders | none |
| Suspend (suspend save) | `SuspendFunc` `0x401968` | only through the dialogs (`DialogExec`): back = No; Yes is touch | none |
| Help list / page | `HelpFuncColumn` `0x405744`, `HelpFuncPage` `0x405928` | K: Repeat `0xa0104` up/down (index `+0x890`), Trigger `0x100020` open, `0x400000` back; page: Repeat `0x150070` any of left/right/OK = turn, `0x10010` previous | I: `DrawHelpColumn` `0x405abc` highlights the row at `+0x890` through layout `0x17c` |
| World map / place picker | `ExecWorldMap` `0x401f10` | **T** except Trigger `0x400000` back (drag/tap on places) | none |
| Shop list (buy/sell select) | `ShopFuncItemBuySelect` `0x406c50`, `ShopFuncItemSealSelect` `0x407478` | K: Repeat up/down (and left/right in sell), confirm `0x100020`, back `0x400000` | **V** `DrawShop` `0x407ca8`, `DrawShopItemBuy` `0x408768`, `DrawShopItemSeal` `0x409214`, `DrawShopTopCursor` `0x408470` |
| Shop buy item / magic / sell item | `0x407118`, `0x407320`, `0x4077d8` | K: Repeat `0xf0154` (any direction) moves, confirm, back; quantity `ShopItemNum` `0x407bcc`: left -1, right +1, up +10, down -10 (clamped) | **V** |
| Shop item detail | `ShopItemDetailFunc` `0x406344` | Trigger `0x200000` toggles, any key (`-1`) closes | n/a |
| Battle: command list (Attack/Skill/Item...) | `BattleMenuMain` `0x39410c` (widget list `BattleClass+0x6e50`) | **T**: result id 3 (command index `+0x48`), id 7 = next character; swipes on the list. The only key hook is in `BattleMenuExec` `0x3861d8`: Trigger `0x82` (keys 1/7) = skip to the next waiting character | list highlight only through touch (list `+0xf8`); no keypad cursor |
| Battle: skill / item / equip-change lists | `BattleMenuSkill` `0x3949d8`, `BattleMenuItem` `0x394f34`, `BattleMenuEquipChange` `0x3954bc` | **T** except Trigger `0x400000` = back to the command list | none |
| Battle: target select | `SelectTargetExec` `0x393434` | **T**: per-target touch rects (`SetTouchRect`, ids = battler slot 0..12, 10000 = background) plus a target list widget; Trigger `0x400000` cancels. `GetCursorMove` (`0x3959a4`, left/right/up/down by Repeat+Trigger, columns `BattleClass+0x6fc4`) has **no caller** (V: no `bl`/`b` and no PLT entry; the keypad cursor was removed) | `DrawTargetCursor` `0x397850` shows the current target but only touch moves it |
| Battle: message waits / result | `IsBtlWait` `0x384850` (`SetWaitKeyPress`), `BattleResult` `0x384a8c` | K: Repeat `0x100000` (centre OK only) or a touch release ends the wait | n/a |
| Number-input dialog | `InputDialogExec` `0x3f2e80`, `StartInputDialog` `0x3f2b24` | dead code: no caller of start, exec or draw in the binary (V) | n/a |

## 3. Screens needing a host fallback (touch only)

Title menu, in-field YES_NO / DIVERGE choices, name entry (and Java text box), battle command list, battle skill/item
lists, battle target select, the Yes button of two-button dialogs, Formation pick/swap, Config, world map, the field's own
on-screen buttons (menu, save, script buttons). Cursor-moving keys do nothing there.

Fallback ideas for A (I, not tested): all of these are `MenuWidget` screens (`MenuWidget::Update` `0x4134a4` compares the
touch position with item rectangles; results land at `MenuWidget+0x40` (1 = ready), `+0x44` id, `+0x48/+0x4c` parameters), so
the host can keep a focus index over the widget's item list, draw a host frame, and on confirm either (a) feed a tap
(`touch` down, hold >= 1 logic tick, up) at the item's centre, or (b) write the result fields. Option (a) is safer. Battle
targets: tap the battler's rect (rects are rebuilt every tick in `SelectTargetExec`).

## 4. Confirm / cancel / menu per context

| Context | Confirm | Cancel/back | Open menu |
|---|---|---|---|
| Field | `0x100020` interact | n/a | `0x400000` (Android back would also work if the host forced `getKeyEvent` bit 1) |
| Menus, shops, save list, help | `0x100020` | `0x400000` | n/a |
| Dialogs | `0x100020` (button-less only) | `0x400000` = No | n/a |
| Text window | any key in `0x1f03fe` | n/a | n/a |
| Battle waits/result | `0x100000` held/pressed | n/a | n/a |
| Battle lists | touch | `0x400000` | n/a |

`0x400000` is the right-softkey/back/clear key (V: written by Android back, the field widget result 2 and read as back in all
menus). `0x200000` is the left softkey: its uses are screen specific, none is destructive except the field save menu.

## 5. Open items

- Exact meaning of `0x200000` in Equip/Ability/Item states (I only).
- The ten main-menu entries' names (layout ids `0x33..0x3c`, not decoded), and mode mapping beyond `idx+1`.
- Whether `MagicFunc` state 2 left/right pages or switches target group (I).
- Nothing was run; all of it is from the decompile and branch checks.

## 6. Recommended host mapping

Write into `App+0x30` (trigger) for one tick per press, and into `App+0x2c` (held) only where the game reads KeyState
(field walking: directions). Do not write held bits in menus (a held single key makes `KeyRepeat` fire every tick = 30 steps/s
after 4 ticks); instead the host repeats: first press immediately, then after ~15 ticks repeat the trigger every ~5 ticks.

| Input | Bits |
|---|---|
| D-pad / left stick (digital) | `0x10000` left, `0x20000` up, `0x40000` right, `0x80000` down (trigger pulses; held too in the field) |
| A / Enter / Z | `0x100020 \| 0x100000` |
| B / Esc / X | `0x400000` (cancel in menus, open menu in the field) |
| Start | `0x400000` in the field (menu) |
| X / C | `0x200000` (secondary; in the field it opens the save menu, so gate it to menus if wanted) |
| L1 / Q | `0x82` (previous member; battle: next waiting character) |
| R1 / E | `0x208` (next member) |
| Anything on the title "press start" | any bit except `0x200000/0x400000` |
| Never | bit 0 (`0x1`) in battle |
