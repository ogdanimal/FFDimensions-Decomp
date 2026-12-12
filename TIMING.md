# Time and threads (B12)

Written 2026-12-07 by worker B. Addresses are image offsets. **V** = verified in code, **I** = inferred.

## Threads: the game creates none (V)

- The only `pthread_create` call is in `MtxThread::Run` (`0x37f6e0`), which has **no references in the
  binary**; its thread body `RunThread` is therefore never started. `ThreadSleep` is unreferenced too.
- `SoundCtrlClass::StartUpdateThread` (`0x419fb8`), called at init, only returns 1. Sound is updated by
  `SoundCtrlClass::SyncUpdate` from `GameClass::run` on the game thread.
- OpenSL's buffer callback is empty (AUDIO.md).
- The `pthread` mutex, condition, once, key and rwlock imports belong to the statically linked C++ runtime
  (static-init guards, exception allocation, emulated TLS, unwinder).

So **everything runs on the one thread that calls `render`**. `touch` is the only other entry point; Android
called it from the UI thread without locks, and the host should simply call it between renders. No locks are
shared with game code. A host audio thread is the only second thread needed, on the host side of OpenSL.

## Clocks

Imports: `clock_gettime`, `time`, `gmtime`, `usleep` (the last only in the dead thread code). No
`gettimeofday`.

| Read | Clock | Drives |
|---|---|---|
| `GetCurrentTimeMillis` (`0x3806c0`) | `clock_gettime(CLOCK_REALTIME)`, in ms | everything below |
| `GetRand` | same, first call only | random seed (RNG.md) |
| `GameClass::SetGameData` | `time` + `gmtime` | date stamp stored in a save, UTC (V for the calls, I for the use) |

Users of `GetCurrentTimeMillis`:

| Caller | Use |
|---|---|
| `MainScene::Initialize` / `Run` | logic pacing |
| `GameClass::run` | play time |
| `MtxSoundManager::UpdateSource`, `MtxSoundSource::Play` | at most one stream refill per 100 ms window |
| `SoundCtrlClass::Update` / `UpdateChannel` | per-channel timestamp (purpose not traced) |
| `MainScene::Paint` | result unused (I) |
| `MtxPurchaseManager` | unreachable (JNI.md) |

## Logic pacing (V)

`MainScene::Run` (`0x3f678c`), with `next` = a double in ms:

```
now = millis()
if now < next and next - now >= 8.333: return          # too early, draw only
next = max(next + 33.333, now)  (now wins if next + 33.333 <= now)
one logic step
```

- Exactly **one** logic step per accepted call; there is no catch-up. A slow host slows the game down.
- Any host refresh rate works: calls that arrive early only draw. The average stays 30 Hz.
- Because the clock is the wall clock, a backward jump (time sync) freezes logic until time passes `next`,
  and a forward jump costs one step. A host should answer `CLOCK_REALTIME` from a **monotonic** source with a
  realistic epoch added once; that removes the freeze (I, recommended).
- Fast-forward: calling `render` more often does nothing; scaling the clock the game sees does (I). Running
  headless with a virtual clock advancing 33.4 ms per call gives deterministic, as-fast-as-possible logic.

## What counts ticks rather than time (V unless marked)

Boot logo fades, title state timers, wipes and field effect counters are tick counters. Animation time
advances in the logic step. Battle timers (ATB, status) use no clock call, so they are tick-based too.

## Play time (V)

In `GameClass::run`, when the scene is not boot, title or error, the wall-clock difference since the previous
call (only if 1–999 ms) is added to `GameClass+0x1a130`, capped at 999 h 59 min. Saved with the game; field
scripts can read it.
