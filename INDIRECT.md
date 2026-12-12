# Indirect calls and jumps (B14)

Written 2026-12-07 by worker B. Addresses are image offsets. Checked with Capstone against the function starts
actually generated in `build/gen` (3,833) and `analysis/jumptables.txt`. **V** unless marked.

**Update 12-07 (from A):** the 7 switches are fixed in the recompiler (a `br` with no Ghidra table but an
`adr` base inside the function now becomes a switch over the instructions from the base to the function end).
A hit the `CheckEventAppear` crash on New Game before the fix. The analysis below describes the build before it.

## Result in short

- **Function pointers are fine:** no pointer can land outside a generated function start.
- **Jump tables are not:** **7 switches in game code are missing** from `jumptables.txt`. The generated C
  treats each as an indirect tail call to a label inside the function, so `call_indirect` stops the program
  with "not a function start" when one runs.

## The 7 missing switches

In `jumptables.txt` format (`br` offset, then targets; duplicates removed). Every target lies inside the
function that contains the `br`.

```
36b5d0 36b5d4 36b5e0 36b5f8 36b614 36b624
3aa1e4 3aa1e8 3aa1f8 3aa200 3aa208 3aa210 3aa218 3aa220
3c5b70 3c5b74 3c5be0 3c5c20 3c5c6c
3d08ac 3d08b0 3d0908 3d0978 3d09dc 3d09fc
3d08fc 3d0900 3d0a74 3d0a80 3d0a90 3d0aa4
3d096c 3d0970 3d0af8 3d0b10 3d0b28 3d0b40 3d0b58 3d0b70 3d0b88
3d0a38 3d0a3c 3d0ac0 3d0ac8 3d0ad4 3d0ae0 3d0aec
```

| Site | Function | Hit when |
|---|---|---|
| `0x36b5d0` | `MtxEfcData::CalcAnchorPosition` | effects with an anchor (I) |
| `0x3aa1e4` | `BattleClass::BSC_SetStatus` | battle script sets a status |
| `0x3c5b70` | `FieldClass::MoveShake` | screen shake |
| `0x3d08ac`, `0x3d08fc`, `0x3d096c`, `0x3d0a38` | `FieldClass::CheckEventAppear` | deciding whether a map event appears: **likely on the first field map** (I) |

All have the same shape: a byte table in read-only data, `adr` base = the instruction after the `br`,
target = base + 4 x entry. Ghidra did not resolve them, and the recompiler's report still says
"unresolved: 0" because a `br` without a table is taken to be a tail call.

**Suggested fix (A's files):** have the recompiler decode this pattern itself, or merge a small checked-in
supplement after the Ghidra export; and in both cases **fail generation** for any `br` whose register comes
from `adr` + `add` and has no table.

One more, in C++ runtime code: the table at `0x434808` lacks targets `0x4347b4` and `0x434898`. It is only
reached while an exception is being unwound, which the runtime does not support anyway.

## Function pointers

Pointers into `.text` held in relocated data, all on function starts:

| Section | Count |
|---|---|
| `.data.rel.ro` (vtables, constant tables) | 1,013 |
| `.got.plt` | 1,771 |
| `.data` | 42 |
| `.got` | 13 |
| `.init_array`, `.fini_array` | 3 |

- Addresses formed in code (`adr`, `adrp`+`add`): 268 distinct code targets. The only ones that are not
  function starts are jump-table labels and bases, plus three self-references in the runtime function at
  `0x43457c`. None is used as a call target.
- No evidence of pointers computed from offsets at run time apart from the jump tables (I: a pointer built
  arithmetically would not show in this scan). `call_indirect` stops loudly on one, so it cannot pass
  silently.
- The only tables of code offsets outside relocated data are the switch tables in read-only data.

## The 559 `blr` sites

Classified by how the register was loaded in the preceding instructions (a heuristic, so the split is
approximate):

| Kind | Sites | Where |
|---|---|---|
| Load through two pointers: C++ virtual calls, `JNIEnv` table calls, OpenSL interface calls | 500 | 226 functions; menus, JNI users, sound objects |
| Indexed load from a table | 21 | mostly libvorbis codec dispatch (`vorbis_*` mapping/floor/residue tables) |
| Pointer already in a register (callback arguments) | 33 | libvorbisfile I/O callbacks (`ov_*`), C++ runtime |
| Single load (a field or global function pointer) | 5 | |

All targets of these kinds come from the relocated data above, from host thunks (JNI, OpenSL, GL) or from
callbacks registered with `adrp`+`add`.

## `br` sites

334 in `.text` (PLT stubs not counted): 255 with a jump table and 79 without. Of those 79, the 7 above are
switches; the other 72 look like tail calls through pointers (they lack the switch shape).
