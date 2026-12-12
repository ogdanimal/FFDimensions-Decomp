# Java callbacks (B11)

Written 2026-12-07 by worker B. **V** = verified in code, **I** = inferred. The native side looks up **50
static methods** on `MainActivity` by name at each use (`GetStaticMethodID`), no instance methods, plus
`http2data` / `http2data_c`. "Reach" = can normal play get there.

## Headline: nothing needs buying (V)

- `GameClass::IsPaymentItemEnable` (`0x3eaebc`) is just "return 1". Every content check passes.
- The field script's command 0x53 (`SetConnectCertify`) opens a chapter-boundary prompt with two choices
  (continue / save). "Continue" sees the item as owned and returns to the field. The branches that would open
  the purchase scene cannot be taken.
- The title's purchase button (id 13) is never added, and `PasswordScene` has no references in the binary.
- The decompiled Java in `analysis/java` has no store methods at all (`addContentID` ... `getSqexPoint`), so
  on Android these paths were already dead (I).

So **no store, network or password screen is reachable in normal play** (I, resting on the three points
above and the caller lists). Stubs only need to fail cleanly.

## Reachable in normal play

| Method | When / arguments | Host returns | Notes |
|---|---|---|---|
| `getDataPathBytes()`, `getStoragePathBytes()` | start | UTF-8 path bytes, writable directories | |
| `getLanguage()` | init step 0 | 0, 1, 2, 6, 7 or 8 | TEXT.md |
| `getFreeMemory()`, `getTotalMemory()` (long) | `App::initApp` only | any plausible size | logging only (I) |
| `getFontHeight(float size)` | font create / size change | line height | TEXT.md |
| `drawFont(String ch, int cell, float size, int 0)` | new glyph | int[] {advance, h, h*h ARGB} | TEXT.md. The stub's advance uses the UTF-8 byte length, which is wrong for non-ASCII |
| `loadAsset(int off, int size)` | every file open | bytes of the pack | |
| `loadRawResourceBuffer(int 0..2)` | download-screen art | `person.anmb2`, `r_chocobo.png`, `moogle.png` | |
| `loadTexture(byte[] png)` | image loads | int[] {w, h, ARGB...}, exact decode | |
| `getPackFileName()` | init, file manager | pack name bytes | |
| `GetFileCode()` | init step 7 | 0x14 | 0 skips the pack silently |
| `IsResourceDLSuccess()` | init step 6 | **true** | the only thing that must be true |
| `IsResourceDLExec/NowDownload/Error()`, `IsFileCheckExec()` | same screen | false | |
| `GetResourceDLCount()`, `GetResourceLDCountMax()`, `GetFileCheckCount()`, `GetFileCheckMax()` | same screen | 0 | |
| `CreateUUID()` | first `GetUUID` with empty `ffl.bin` | text bytes of a UUID | Android used a random one; any fixed value works offline |
| `setupLevelTbl(byte[])` | boot data load | nothing | Java kept it for cloud save only (I) |
| `getKeyEvent()` | each logic tick | bit 1 (value 2) = back pressed since last call | INPUT.md |
| `assignBackButton(int)` | each logic tick | nothing | |
| `createEditText(String def, int maxLen)` | name entry | nothing; open a text box, clear the result | |
| `isEditTextExec()` | polled while entering | true until the box is closed **and** a result exists | |
| `getEditText()` | once the above is false | the string, **never null** | native copies it with `strlen`/`strcpy`. Current stub returns null: fix before reaching name entry |
| `startCloud()` | a tap on the title's cloud spot | nothing | |
| `isCloudActive()` | polled after `startCloud` | **false** | true keeps the title waiting |
| `webTo(String url)` | help menu (privacy page) | nothing, or open the browser | |

## Never called in this build

| Methods | Why |
|---|---|
| `playSound`, `stopSound` | no callers; sound goes through OpenSL (AUDIO.md) |
| `IsBuySuccessContentID` | only `PurchaseScene::UpdateConnect`, which has no callers by name |

## Unreachable screens: safe stub values

Keep these so a mistake shows an error instead of hanging.

| Method | Return | Effect (V for how the value is read) |
|---|---|---|
| `isStoreConnecting()` | false | |
| `isStoreConnectError()` | **true** | manager state 3 = error (all false would mean "success") |
| `isStoreErrorMessageEnable()` | false | |
| `addContentID(String)`, `initContentList()`, `requestContentID()`, `buyContent(String)` | nothing | |
| `isContentEnable(String)`, `isContentHave(String)` | false | |
| `getContentMoney(String)`, `getSqexPoint()` | 0 | |
| `http2data(String, String)`, `http2data_c(...)` | nothing | |
| `isConnecting()` | false | with success false, the connection records an error at once |
| `isConnectSuccess()` | false | |
| `getConnectResultBuffer()` | null | handled |
| `GetVersionCode()`, `GetBinaryCode()` | short text bytes | used only to build store requests |
| `AddClipBoard(String)` | false | |

There are no review-prompt or advertising callbacks in the native library (V: none among the names).
