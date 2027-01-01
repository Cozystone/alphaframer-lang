# Alphaframer

The language ATANOR is made of. v0.2, 2027-01-02. Early: everything may still change except the promises below.

Languages so far are written by people, for people, for a program that is started and ends. Alphaframer is for something that goes on living and learning.

| Trouble | Here |
|---|---|
| One wrong letter and nothing runs | Underneath there are no letters. A being joins pieces; every joining that is accepted runs. Text is a way for people and agents to look and write |
| A program dies, and what it was is gone | A life is cells, pieces and a run. It can be stopped at any tick, kept, and woken in another body |
| Changing one part breaks another | A piece never changes its meaning. A better one is a new piece |
| A loop without end hangs the device | A life is given ticks and always gives the device back |
| What is done is done | Runs are undone one after another to the last bit, learning too, as far back as the trail remembers and as nothing was said or heard since. When it cannot be done it says so and touches nothing |
| Trying something new is dangerous | `try` is a membrane. What is not worth keeping, takes too long, writes outside its row, speaks, listens or outruns the trail leaves nothing behind |
| Learning lives in another library | `flow` and `grow` are ordinary doings |
| Two machines give two answers | Whole numbers only: the same life gives the same bits |
| A program cannot see itself | `look` reads a piece, `make` joins a new one, `do` lives it |
| Safe means slow | Pieces can be hardened into machine code that does the same to the last bit, trail and ticks too |

## A taste

```
cell a[3] = 1 2 3
cell sum

to total(&row[3], &out):        # & hands over a place; the same skill works on any row of three
    let i
    out = 0
    while i < 3:
        out += row[i]
        i += 1

to live:
    try 500 ticks within a:     # an idea: at most 500 ticks, and only a may be touched
        a[0] = 40
    keep if a[0] < 10
    total(a, sum)
    say sum to 0
```

Doings: `+= -= ^= = <->` and `*= //= %= <<= >>= &= |=`, `while`, `if/else`, `try .. ticks within ..` / `keep if`, `let`, `hear .. from`, `say .. to`, `flow y += W * x >> 12`, `grow W += e * x >> 16`, `look`, `make`, `do`, `rest`.
Values: whole numbers of 32 bits that wrap round, `+ - * // % << >> & | ^`, comparing (also `0 < x < 3`), `and or not`, `min max abs`, `ticks`, `at(place)`. Dividing by 0 gives 0. An index reckoned at run time wraps round its row.

```
python af.py run examples/learn.af          keeps the life in examples/learn.af.life
python af.py back examples/learn.af         undoes the last run
python af.py show examples/self.af
python tests/test_language.py               python tests/test_hard.py
python tests/spoil.py                       python bench/beside.py
clang -O2 core/alphaframer.c tests/fuzz.c -o fuzz && ./fuzz 1 300
```

## Beside others (one PC, one thread, milliseconds; `bench/beside.py`)

| | as it is | hardened | Python | C -O3 |
|---|---|---|---|---|
| sort 2,000 numbers by insertion | 52 | 1.4 | 50 | 0.22 |
| greatest common divisor, 160,000 pairs | 29 | 2.6 | 16 | 2.1 |
| primes below 200,000 | 20 | 1.0 | 12 | 0.38 |
| a small mind learns, 3,000 lessons | 4.2 | 0.24 | 33 | 0.11 |

## Not there yet

- No GPU, one thread. Hardening needs a C compiler, which a phone has not: there only the slower form runs. Built for ARM, never run on one.
- No text, files, network, screen or fractions. Only numbers go in (`hear`) and out (`say`).
- A full shelf makes no more pieces: nothing melts away yet. Undoing does not take pieces off it.
- Learning by less than half a unit at a time is rounded away.
- Cells, names and the number of links are settled at birth.
- No way yet for two lives to share pieces, and no libraries.
- Undoing computation (Janus), learning undone in fixed point (Maclaurin 2015), pieces known by content (Unison), lives kept whole (Smalltalk) and fuel (WebAssembly runtimes) were there before us. What is ours is having them as one, with learning and seeing itself inside.
