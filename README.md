# Alphaframer

The language ATANOR is made of. v0.6, 2027-01-02. All of it on one page: [LANGUAGE.md](LANGUAGE.md). Early: everything may still change except the promises below.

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
| A program may do whatever its user may | A life reaches the world only through doors, and only whoever runs it opens them: files of one folder, the net, a screen, other lives |
| Skills are copied as text, and break elsewhere | A piece that works on what it is handed goes to another life as a row of numbers, and is the same piece there |
| A mended program breaks elsewhere, and nobody knows until later | A life remembers what it was told. `relive` lives that past again with the changed text, and shows the first thing that would have been different |
| Before acting one would have to try it | `imagine` does anything at all and leaves nothing but one number: the answer |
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

```
python af.py run examples/learn.af          keeps the life in examples/learn.af.life
python af.py back examples/learn.af         undoes the last run
python af.py show examples/self.af
python tests/test_language.py               python tests/test_hard.py
python tests/test_doors.py                  python af.py test tests/lib.af
python tests/test_run.py                    python tests/spoil.py
                                          python bench/beside.py
python af.py run examples/notes.af --allow READ,WRITE,SERVE,REPLY --port 8890     a notebook as a web page
python af.py run examples/catch.af --allow SCREEN,TOUCH --port 8891               a game
python af.py run examples/words.af --allow READ                                   counting words
python af.py run examples/senses.af --allow SCREEN,SOUND,EAR,EYE,TOUCH           shows, sounds, hears, sees
python af.py make examples/catch.af --allow SCREEN,TOUCH -o catch                one program, nothing beside it
python af.py run examples/land.af                                                 landing by imagining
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
- Reading a text and hardening need Python; living does not: `core/run.c` lives any kept life, and `make` turns a text into one program (170 KB). That runner has no FETCH, POST, MAIL or BODY yet. Screen, sound, microphone and camera go through a web page; there is no window of its own. Ear and eye were tried with made signals only.
- No records, no fractions but by hand (`num`), no `and then`. A piece has at most 256 cells of its own.
- Lives talk through a shared folder, not yet from machine to machine.
- A full shelf lets go of every made piece that nothing holds any more; what went before that moment can then no longer be undone. Which piece is worth keeping the language does not know: what a cell holds stays. Pieces written by hand never melt. (Known elsewhere as mark and sweep.)
- For files, texts and web pages Python is shorter and, on texts, faster. A first user with nothing but LANGUAGE.md wrote five programs (v0.3): all right in the end, two to six times as long as in Python. Since then `give`, `leave`, answers within reckonings, and texts put together in one line came in. Four programs written again by the language's own maker (`bench/short`): csv 1673 letters before, 754 now, Python 429; expr 1079 letters before, 805 now, Python 737; life 996 letters before, 476 now, Python 380; path 924 letters before, 542 now, Python 351. A new user has not tried it yet.
- The seam is only as good as the world behind it: the same bits on two machines do not make a made world the real one, and no limit in a language keeps a robot from falling.
- Cells, names and the number of links are settled at birth.
- Undoing computation (Janus), learning undone in fixed point (Maclaurin 2015), pieces known by content (Unison), a run recorded and played again (rr, Elm), acting on what was imagined (model-predictive control), lives kept whole (Smalltalk) and fuel (WebAssembly runtimes) were there before us. What is ours is having them as one, with learning and seeing itself inside.
