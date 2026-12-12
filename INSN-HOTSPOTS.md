# Instruction forms to test first (B13)

Written 2026-12-07 by worker B. For the Unicorn differential test. Counts are static (Capstone over the
function ranges in `analysis/functions.tsv`), grouped by function name; **no execution profile was taken**,
so "hot" is judgement (I). Counts and forms are **V**.

## Suggested order

| # | Area (why) | Forms |
|---|---|---|
| 1 | Flags + conditionals (everywhere; a wrong flag is silent) | `cmp/cmn/tst` (w, x, with `sxtw`, `sxtb`, `asr` shifts), `subs/adds` (w, x), `ands`, `bics`, `ccmp`, then every condition code through `csel/csinc/csinv/csneg` and `b.cond` |
| 2 | Wide multiply and divide (damage, script data, RNG) | `smull`, `umull`, `smaddl`, `umaddl`, `smulh`, `umulh`, `sdiv`, `udiv` (include divide by 0 and `INT_MIN / -1`) |
| 3 | Float to int and back (positions, damage, audio) | `fcvtzs` (w/x from s/d, **with `#fbits`**, and vector `.2s`), `fcvtms`, `fcvtps`, `fcvtzu`, `scvtf`/`ucvtf` (scalar, vector `.2s`/`.2d`, from w/x), `fcvt d,s` / `s,d`, `fcvtl(2)`, `fcvtn(2)`, `frintx`, `frintp`. Edge values: NaN, ±inf, out of range, -0.0, ties |
| 4 | Fused and unfused float arithmetic (matrices, MDCT) | `fmadd` (812 sites), `fmsub`, `fnmadd`, `fnmsub`, `fnmul`, `fmla v.4s/.2s/.2d` (vector and by element), and separate `fmul` + `fadd` pairs that must stay unfused |
| 5 | FP compare/select | `fcmp` (incl. `#0.0`), `fccmp`, `fcsel` (gt, mi, ge, lt, eq, ne), `fmin`/`fmax` with NaN and ±0 |
| 6 | Bit fields and byte order (all game data is big-endian) | `rev`, `bfi`, `bfxil`, `ubfx`, `sbfx`, `sbfiz`, `ubfiz`, `rbit`, `clz` |
| 7 | NEON integer | see below |
| 8 | NEON structure loads/stores (image decode) | `ld4 {16b/8b}` post-index, `st3 {16b/8b}` post-index, `ld2 {2d}`, `ld1 {s}[i]`/`{d}[i]`, `ld1r` |

## By area

| Area (functions) | Distinctive forms |
|---|---|
| Save pack/unpack and checksum (`SetGameData`, `GetGameData`, ...) | `ushll(8h,4s)`, `uaddw .4s`, `xtn (4h, 8b)`, `addv`, `rev w`, `bfi`, `smulh` (division by constant). **A wrong lane here corrupts saves**: test early |
| RNG (`GetRand`, `GameClass::Rand`) | `sdiv`, `msub`, `smulh` |
| Battle formulas (`BattleClass::Calc*`, `Check*`, `Is*Hit`, stat setup) | `smull`, `sdiv`, `udiv`, `ubfx`, `bfi`; some auto-vectorised code: `smull/smull2 .2d`, `uzp2`, `sshr`, `usra`, `ushl`, `mul .4s` |
| Matrix / vector / colour maths | `fmla .4s/.2s v.s[i]`, `fmul`/`fdiv .2s/.4s`, `dup`, `rev64`, `ushl .2s`, `scvtf`/`fcvtzs .2s`, `fcsel`, `fccmp` |
| Script and data readers | `umaddl`, `umov .b`, `mov v.h[i]`, `umlal .2d`, `cmge .2d,#0`, `trn1`, `ext` |
| Image decode (`LoadICPDataBuffer` and friends) | `ld4`, `st3`, `dup .2s` |
| Audio decode: a **floating-point** libvorbis (most NEON in the game) | `ext`, `rev64`, `sshll`, `fcvtn(2)`, `fcvtl(2)`, `smax`, `cmeq`, `cmtst`, `addp`, `shl .2d`, `usubw`, `mvn`, `fneg`, `frintx`, `fmin/fmax` |

No saturating, narrowing-with-saturation or reciprocal-estimate instructions exist in the binary (V).

## Exclusives and barriers

`ldxr/stxr/ldar/stlr`-class instructions appear in 11 functions, all C++ runtime or emulated TLS except
`drawQuadTexture`. The game has no second thread (TIMING.md), so plain load/store semantics are enough; they
need only a smoke test.

## Notes from reading the translator (not tested)

(12-07: A has since added `-ffp-contract=off` to `CFLAGS`.)

- `fmadd/fmsub/fnmadd` translate to `fma()` with the right signs, and float-to-int uses saturating helpers
  with NaN to 0, which matches AArch64.
- `Makefile` does not set **`-ffp-contract=off`**. With GCC in `gnu11` mode (and any FMA-capable target) the
  compiler may fuse a guest `fmul` + `fadd` into one rounding. Worth adding for every compiler, so host and
  guest results stay bit-identical.
