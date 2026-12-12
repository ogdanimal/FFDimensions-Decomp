# Boot, title and menu flow (B6)

Written 2026-12-07 by worker B. Addresses are image offsets; `GameClass+X` fields are byte offsets.
**V** = verified in code, **I** = inferred. This is static reading; A reports (12-07) that New Game runs as far as the opening story text.

## Start-up (V)

`GameClass::run` (`0x3d7830`) calls `Initialize` (`0x3d7cfc`) once per logic tick until it returns true.
Step counter at `GameClass+0x18`:

| Step | Work | Java calls |
|---|---|---|
| 0 | font, language | `getFontHeight`, `getLanguage` |
| 1 | create `save.bin` | |
| 2 | create `ffl.bin` | (`CreateUUID` later, when the UUID is first needed) |
| 3, 5 | system block, `FJ00` magic | |
| 6 | resource download gate | `IsResourceDLExec`, `IsResourceDLSuccess`, `IsResourceDLNowDownload`, `IsResourceDLError`, `GetResourceDLCount`, `GetResourceLDCountMax` |
| 7 | open the pack, create sound objects, enter boot scene | `GetFileCode`, `getPackFileName` |

Then `BootScene` (`0x3da824`): logo fades (the first one only for Japanese), `LoadBootData` (failure goes to
the error scene), and a wipe to the title. A tap or key skips ahead.

## Title (`TitleScene`, `0x3daaf0`)

State at `GameClass+0x17634` (V): 0–2 intro, **3 menu active**, 10/11 opening the load screen, 4 quit
confirm, 1500 waiting for cloud, 2000 web-link popup (no setter was looked for).

### Buttons (V: `SetTitleSceneSelectMode`, `0x3e098c`)

Built top to bottom, only these four ids:

| Id | Shown when | Action |
|---|---|---|
| 2 resume | a suspend save is valid | load screen, mode 3 (`LoadSuspendData`) |
| 1 load | any of the 15 slots is valid | load screen, mode 1 (`LoadGameData(slot)`) |
| 0 new game | always | stop BGM, `FieldClass::FieldMapStart(startMapId, wipe)` |
| 6 help | always | menu system, page 0xb |

(Labels are message ids 375 + button id; the names above are from the behaviour.)

- **A button needs two taps:** the first selects it (`GameClass+0x16a0c` remembers it), a second tap on the
  same button activates it (V).
- Geometry in the 640x384 space: x 448, width 144, height 40. With a fresh save there are two buttons:
  **new game at y 240**, help at y 288. On a 1280x720 surface the centre of new game is about
  pixel (1015, 488) (V arithmetic, not clicked).
- A tap rule: release with at most 6 units of movement (see INPUT.md; keep the press at least one tick).
- There is **no shop, ad or options button on the title.** Ids 13 (purchase) and 14 (trade-show demo mode)
  have handlers but are never added (V).
- A tap on one other spot calls `startCloud` (state 1500). With `isCloudActive` false the title just
  refreshes its buttons and carries on (V).

## New game to the first field scene

`SetMapChange` (`0x3afde4`) stores the destination in `FieldClass`, starts a wipe, and the main mode becomes
field (3). The start map id comes from `chara_set.dat` data read by `ReadStartData` (V for the calls, I for
the file). `FieldSceneInit` then loads the map. The opening events run before control is handed to the
player (I).

Name entry (`MenuClass::NameInputFunc` → `MtxTextInputControl`) can come up (V that this is its only user,
I when): see `createEditText` below.

## Java callbacks along the way: what to return

| Call | Return | Note |
|---|---|---|
| `getDataPathBytes`, `getStoragePathBytes` | writable directory paths | saves live here |
| `getLanguage` | 0 ja, 1 en, 2 fr, 6 zh-Hans, 7 zh-Hant, 8 ko | 3–5 (de, it, es) fall back to English data |
| `getFontHeight`, `drawFont` | see TEXT.md | |
| `IsResourceDLSuccess` | **true** | required to pass step 6 |
| other `IsResourceDL*`, `IsFileCheckExec`, counts | false / 0 | |
| `GetFileCode` | 0x14 | 0 silently skips the pack |
| `getPackFileName` | the pack's name | Java's real form is `<name>.116.<package>.obb`; the host's `loadAsset` decides what it opens |
| `loadAsset(offset, size)`, `loadRawResourceBuffer`, `loadTexture` | file data / decoded PNG | already in the runtime |
| `CreateUUID` | UUID text bytes | |
| `setupLevelTbl` | nothing | |
| `getKeyEvent`, `assignBackButton` | see INPUT.md | |
| `createEditText(default, maxLen)` | nothing | open a text box |
| `isEditTextExec` | true while the box is open, **and until a result string exists** | |
| `getEditText` | the entered string | the current stub gives null; return the default name when there is no UI |
| `isCloudActive` / `startCloud` / `webTo` | false / nothing / nothing | |

Store, billing and HTTP calls are not reachable in normal play: every content check returns "owned", so the
chapter-boundary prompt just continues (details in JNI.md).
