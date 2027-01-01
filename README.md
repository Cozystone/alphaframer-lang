# Alphaframer

The language ATANOR is made of. v0.1, 2027-01-02. Early: everything may still change except the promises below.

Languages so far are written by people, for people, for a program that is started and ends. Alphaframer is for something that goes on living.

| Trouble with the languages there are | Here |
|---|---|
| One wrong letter and nothing runs | There are no letters underneath. A being joins pieces; every joining that is accepted runs. Text is only a way for people to look |
| A program dies, and what it was is gone | A life is cells, pieces and a run. It can be stopped at any tick, kept, and woken in another body |
| Changing one part breaks another | A piece never changes its meaning. A better one is a new piece |
| A loop without end hangs the device | A life is given ticks and always gives the device back |
| What is done is done | Everything can be undone to the last bit as far back as the trail remembers, learning too. Only what was said to the world cannot |
| Learning lives in another library | `flow` and `grow` are ordinary doings of the language |
| Two machines give two answers | Whole numbers only: the same life gives the same bits |
| A program cannot see itself | `look` reads a piece, `make` joins a new one, `do` lives it |

## A taste

```
cell x

to step_up:
    x += 3

to live:
    try:
        step_up
    keep if x < 15
```

Doings: `+= -= ^= = <->`, `while`, `if/else`, `try/keep if`, `hear .. from`, `say .. to`, `flow`, `grow`, `look`, `make`, `do`, `rest`.

```
python af.py run examples/learn.af
python af.py show examples/self.af
python tests/test_language.py
clang -O2 core/alphaframer.c tests/fuzz.c -o fuzz && ./fuzz 1 300
```

## Not there yet

- No GPU. `flow` runs on one processor thread.
- Built for ARM but not yet run on a phone.
- A full shelf makes no more pieces: nothing melts away yet.
- `undo` takes back cells, not pieces already made.
- No way yet for two lives to share pieces.
- Undoing computation (Janus), pieces known by content (Unison) and lives kept whole (Smalltalk) were each there before us. What is ours is having them as one, with learning and seeing itself inside.
