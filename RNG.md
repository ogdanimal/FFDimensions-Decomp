# Random numbers (B9)

Written 2026-12-07 by worker B. Addresses are image offsets. **V** = verified in code, **I** = inferred.

## One generator, one funnel (V)

- The only imports are `rand` and `srand`. In the binary they are called **only from `GetRand()`
  (`0x380768`) and `GetRand(int)` (`0x380830`)** (branch scan of `.text`). No `lrand48`, `random`,
  `arc4random` or Java random source, and no common LCG / Mersenne constants in the decompile.
- `GetRand(int)` has no callers. `GetRand()` is called only by `GameClass::Rand(n)` (`0x3ec754`), which
  returns `(rand() & 0x7fffffff) % n`, or 0 when `n` is 0 (without consuming a number).
- **Everything random in the game goes through `GameClass::Rand`.**

## Seed (V)

Lazy, on the first call: `srand(milliseconds of clock_gettime(CLOCK_REALTIME))`, truncated to 32 bits (0 if
the clock call fails). A flag (`g_IsRandInit`, `0x464ebd`) stops it from seeding again. The seed is not saved.

## Users

| System | Functions |
|---|---|
| Battle | hit, critical, damage spread, status effects, counters, protect, targets, enemy and auto actions, battle script values, start ATB, drops, fusion, screen shake |
| Field | script random values (`GetReferenceRandom`: `lo + Rand((hi-lo)*10)/10`, so `lo..hi-1`), NPC wandering and direction, character appearance, script commands |
| Encounters | battles start from map script commands (STATE.md), so the roll is in script data using the field random value (I) |

## Does bionic's sequence matter?

**No.** The seed is the wall clock, so no player or save can rely on a particular sequence. What matters is
the **range**: `rand()` must give 31 random bits. The current runtime passes through to the host `rand()`,
which is fine on Linux (glibc `RAND_MAX` = 0x7fffffff). **A Windows build must not use MSVCRT `rand()`**
(range 0..32767): large `Rand(n)` values would never occur. Use a 31-bit generator of the runtime's own.

## For testing

The host owns `srand`, so repeatable runs only need the runtime to ignore the guest's seed and use a fixed
one (an option, not the default). Identical results also need identical input timing, since NPC movement and
effects draw from the same stream.
