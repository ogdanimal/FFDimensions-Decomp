# Audio (B4)

Written 2026-12-07 by worker B. Addresses are image offsets. **V** = verified (code, or the extracted
`main.obb`), **I** = inferred.

## What the host must do (short)

- The game decodes everything itself (a built-in floating-point libvorbis, `ov_*`) and feeds **16-bit PCM** to OpenSL
  buffer queues. The host only mixes PCM (V).
- **No callbacks and no audio thread are needed.** The registered `BufferQueueCallback` (`0x37890c`) is an
  empty function, and `MtxThread::Run` is never called. The queue is refilled by polling from the logic
  tick on the main thread (V). (The handoff's "callbacks must fire on an audio thread" does not apply.)
- **The one thing that must be real:** `BufferQueue::GetState().count` has to go down as buffers are
  consumed. The current stub only counts up, so streams stall and one-shot sounds never end.
- The `playSound`/`stopSound` Java route is dead: no native callers, and the Java methods are empty (V).

## OpenSL objects (V)

`MtxSoundManager::Initialize(3, 6)` (`0x3797a4`): `slCreateEngine`, realize, engine interface,
`CreateOutputMix`, realize. 3 sources (channels), 6 buffers. A separate `MtxSoundDataManager` caches up to
8 sound effects.

**A new audio player is created for every sound played** and the old one destroyed
(`MtxSoundSource::SetBufferList`, `0x379000`):

- Source locator: Android simple buffer queue, 6 buffers.
- Format: PCM, the file's channel count and rate (all files are stereo; 22,050, 44,100 or 48,000 Hz), 16
  bits, 16-bit container, channel mask front L+R, little-endian.
- Sink: the output mix. Interfaces: buffer queue, play, volume.
- Calls used: object `Realize`/`GetInterface`/`Destroy`; play `SetPlayState`/`GetPlayState` (1 stopped,
  2 paused, 3 playing); queue `Enqueue`/`GetState`/`RegisterCallback`; volume `SetVolumeLevel` then
  `SetMute(false)`.

The host can copy data at `Enqueue`; that is safe however the guest reuses or frees its memory.

## Streaming (V)

`MtxSoundManager::UpdateSource` (`0x37a270`), called for each channel from `SoundCtrlClass::Update`
(`0x41a190`), which `GameClass::run` drives through `SyncUpdate` every logic tick:

- Sounds of up to 3 seconds are decoded whole ("static", one `Enqueue`). Longer ones stream in **1-second
  chunks** from a ring of 6.
- Target queue depth is 3 to 6 buffers; at most one `Enqueue` per source per 100 ms window.
- The chunk is decoded in the logic tick that asks for it (`MtxOggFileReader::Read` 0x375e6c: `ov_pcm_seek` to the reader's
  position, then `ov_read` in a loop), which is a once-a-second hitch. The 1.2.0 host decodes it ahead in slices
  (src/runtime/oggahead.c; docs/V113-PROTO.md "1.2.0 parity bar").
- Looping: the position wraps from the loop end to the loop start inside the decoder, so queued PCM is
  already continuous. Looped static sounds are simply enqueued again.
- Not looping: once everything is queued and `count` reaches 0, the game sets the player to stopped.
- If `count` is below target and the player is not playing (and not suspended), the game starts it.

## Volume (V)

`MtxSoundSource::SetVolume(v)` (`0x3794e8`), `v` = setting/100 clamped to [0.01, 1]:
`millibels = -1000 * ln 2 / ln(1/(1-v))`, clamped to [-32767, 32766]. So 1.0 gives 0 mB and 0.5 gives
-1000 mB. Host gain = `10^(mB/2000)`. BGM fades are done by the game calling this every tick.

## Channels and files (V)

`SoundCtrlClass::Play(channel, category, id)` (`0x41a45c`). Channels 0–2. File `snd<category>_<id>.dat`:

| Category | | Loop |
|---|---|---|
| 0 | BGM | `bgm_loop.dat[id]` (non-zero = loop; default loop) |
| 1 | jingle | no |
| 2 | sound effect | `se_setting.dat[id]` (default no) |

- Both tables: 16-bit big-endian count, then one byte per id.
- Chiptune option (setting at `GameClass+0x1a144` = 1): categories 0 and 1 use `sndc<category>_<id>.dat`
  when it exists, else the normal file.
- Files are Ogg Vorbis, optionally behind a 16-byte header: `"mtxs"`, i32 total samples (ignored by the
  game), i32 loop start, i32 loop end (little-endian, in samples). With a header, playback ends or wraps at
  the loop end.
- The reader also accepts RIFF/WAV; no shipped sound uses it.

## Suspend (V)

`MtxSoundManager::Suspend` (`0x379b28`) pauses the playing sources (state 2) and flags them; resume sets
them playing again.
