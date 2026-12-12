# FFDimensions-Decomp

Notes on the code and data of **Final Fantasy Dimensions** (the Android release, versions 1.2.0 and 1.1.3), written while making
[FFDimensions-Recomp](https://github.com/ogdanimal/FFDimensions-Recomp), a native port for Windows, Linux, macOS and Android.

This is not a matching decompilation and holds **no game code or data**: it is a set of findings about how the game works: classes and
functions by address, battle formulas and statuses, the event script, saves, data file formats, rendering, input, audio and the
differences between 1.2.0 and 1.1.3. To use the tools you need your own copy of the game from Google Play.

This is an unofficial fan project. It is not affiliated with or endorsed by Square Enix or Matrix Software. Final Fantasy Dimensions and
its code, art, text and music belong to Square Enix.

## Contents

- `*.md`: the notes. Start with `FLOW.md` (how a frame runs), `STATE.md` (the main objects), `DATAFILES.md` (the data files),
  `SAVES.md`, `EVENTS.md` and `BATTLE-*.md`. Addresses are image offsets of the 1.2.0 `libjniproxy.so` unless a note says
  otherwise; the `V113-*` notes cover 1.1.3. Each note marks what was verified in code or at run time and what is inferred.
- `GAMEBUGS.md`: a check of suspected game bugs (most turned out to be the game's design).
- `tools/obb-extract.py`: unpacks the game's `main.obb` archive.
- `tools/datafiles/`: readers for the data files (`ffddump.py`) and the image formats (`ffdimg.py`, `pngmini.py`), used by `DATAFILES.md`.
- `evdump.py`, `v113-hookmap.tsv`: an event-script dumper and the 1.1.3 hook address map.

Some notes name files of the port's repository (`src/...`, `tools/recomp/...`, `docs/...`): those are in FFDimensions-Recomp.

## Licence

CC0 1.0 (public domain dedication), see [LICENSE](LICENSE). It covers these notes and tools only, not the game.
