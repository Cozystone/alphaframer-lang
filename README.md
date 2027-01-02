# Alphaframer

The language ATANOR is made of. v0.8, 2027-01-02. All of it on one page: [LANGUAGE.md](LANGUAGE.md). Early: everything may still change except the promises below.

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
| Small steps of learning are rounded away | A `fine` row loses nothing: 64 bits while it learns, 32 while it reckons |
| Two machines give two answers | Whole numbers only: the same life gives the same bits |
| A program cannot see itself | `look` reads a piece, `make` joins a new one, `do` lives it |
| A program may do whatever its user may | A life reaches the world only through doors, and only whoever runs it opens them: files of one folder, the net, a screen, other lives |
| Skills are copied as text, and break elsewhere | A piece that works on what it is handed goes to another life as a row of numbers, and is the same piece there |
| A mended program breaks elsewhere, and nobody knows until later | A life remembers what it was told. `relive` lives that past again with the changed text, and shows the first thing that would have been different |
| Before acting one would have to try it | `imagine` does anything at all and leaves nothing but one number: the answer |
| Safe means slow | A life writes its own pieces down as machine code, for the processor it stands on, while it lives, with no compiler. It does the same to the last bit, trail and ticks too |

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
python tests/test_native.py                 python tests/spoil_native.py
python tests/test_arm.py                    python tests/test_net.py
python tests/test_fine.py                   python bench/beside.py
python af.py run examples/notes.af --allow READ,WRITE,SERVE,REPLY --port 8890     a notebook as a web page
python af.py run examples/catch.af --allow SCREEN,TOUCH --port 8891               a game
python af.py run examples/words.af --allow READ                                   counting words
python af.py run examples/senses.af --allow SCREEN,SOUND,EAR,EYE,TOUCH           shows, sounds, hears, sees
python af.py make examples/catch.af --allow SCREEN,TOUCH -o catch                one program, nothing beside it; then: catch --window (Windows)
python af.py make examples/words.af --phone -o words                             the same for Android; needs clang, not Android's kit
python af.py run examples/land.af                                                 landing by imagining
clang -O2 core/alphaframer.c tests/fuzz.c -o fuzz && ./fuzz 1 300
```

## Beside others (one PC, one thread, milliseconds; `bench/beside.py`)

| | the slow form | as it is | by clang | Python | C -O3 |
|---|---|---|---|---|---|
| sort 2,000 numbers by insertion | 57 | 1.9 | 1.6 | 53 | 0.24 |
| greatest common divisor, 160,000 pairs | 32 | 3.2 | 2.9 | 17 | 2.4 |
| primes below 200,000 | 21 | 1.2 | 1.1 | 13 | 0.42 |
| a small mind learns, 3,000 lessons | 4.6 | 0.39 | 0.30 | 36 | 0.12 |

"As it is" needs no compiler: the life has written the machine code itself (`core/native.c`; x86-64 and AArch64), some thousandths of a second once. `bench/beside.py` measures again.

How far a link still is from the truth after learning in very small steps (`tests/test_fine.py`; links go from -2000 to 2900): with steps of 1/2^23, rounded 665, by chance 2, fine 0.

## Many hands, and the graphics card

Nothing to write for it, and nothing of it is seen: same cells, same trail, same ticks, same undoing, whether one hand did it or sixteen or the card. It can be so because all numbers are whole: in whatever order they are added, the sum is the same (with fractions it is not).

- **Loops over rows** (`each i below n: y[i] = max(x[i], 0)`, one such loop inside another, sums): when the loop begins, and with the numbers that stand in the cells at that moment, the life checks that no round touches what another writes. If so, the rounds are lived in blocks of 256 and by many hands; if not, one after another as before.
- **Many lessons at once**: in `flow` and `grow` the rows of y and x may hold B lessons one after another. It comes to the same as B flows or grows one after another, to the last bit.
- **The card** is lent big flows and grows through OpenCL, which comes with its driver. The truth stays in the cells; the first work is done on both, and a card that differs by one bit is not asked again. Which is quicker is measured as the life goes on.

256 lessons at once (guess, blame, learn), milliseconds, all with the same bits; carrying to the card and back is in it:

| links | one hand | 4 hands | 16 hands | with the card |
|---|---|---|---|---|
| 256 x 257 | 2.6 | 0.8 | 0.3 | 0.3 (left to the hands) |
| 1024 x 1024 | 38 | 9.8 | 3.6 | 2.0 |
| 4096 x 4096 | 800 | 216 | 77 | 39 |

`AF_HANDS=1` and `AF_CARD=0` in the surroundings turn them off. Checked by `tests/test_hands.py` (loops by lot, the blocks also lived from last to first), `tests/test_card.py`, and `tests/spoil_hands.py` (the code spoilt in 23 places: all noticed). Known elsewhere as dependence tests at run time, vectorising and batching; new is at most that undoing and ticks go with it.

## Not there yet

- **Never yet run on a real phone.** The phone program is built, asks nothing of Android that Android has not, and its machine code was read by LLVM's disassembler and lived instruction by instruction beside the slow form (`tests/test_arm.py`: 1.5 million instructions, none wrong). How fast it is there nobody has measured.
- The many hands and the card were tried on one PC (Ryzen 9 9950X3D, RTX 5080; the hands also on Linux), never on a phone or another maker's card. Pieces that call others, try, imagine or make go through the core; only reckoning, choices, loops and learning become machine code.
- Reading a text needs Python; living does not. The window of its own is there on Windows only; elsewhere the page in the browser is the window. The camera always goes through the page. The window, the keys and the mouse were tried by a program; loudspeaker, microphone and camera with made signals on the page only, and through Windows itself not at all.
- On Linux and Android FETCH borrows libcurl if it is there; else it says so and stays shut.
- No records, no fractions but by hand (`num`), no `and then`. A piece has at most 256 cells of its own.
- Lives talk through a shared folder, not yet from machine to machine.
- A full shelf lets go of every made piece that nothing holds any more; what went before that moment can then no longer be undone. Which piece is worth keeping the language does not know: what a cell holds stays. Pieces written by hand never melt. (Known elsewhere as mark and sweep.)
- For files, texts and web pages Python is shorter and, on texts, faster. A first user with nothing but LANGUAGE.md wrote five programs (v0.3): all right in the end, two to six times as long as in Python. Since then `give`, `leave`, answers within reckonings, and texts put together in one line came in. Four programs written again by the language's own maker (`bench/short`): csv 1673 letters before, 754 now, Python 429; expr 1079 letters before, 805 now, Python 737; life 996 letters before, 476 now, Python 380; path 924 letters before, 542 now, Python 351. A second first user, again with nothing but the page (v0.6), wrote five more: all right after at most two failed tries. Letters beside Python: word count 950/351, bank 1629/1200, tic-tac-toe 1351/1265, a reader of JSON 1892/2086 (both by hand), a web page 673/1022. What stood in the way was mended in v0.7.
- The seam is only as good as the world behind it: the same bits on two machines do not make a made world the real one, and no limit in a language keeps a robot from falling.
- Cells, names and the number of links are settled at birth.
- Undoing computation (Janus), learning undone in fixed point (Maclaurin 2015), pieces known by content (Unison), a run recorded and played again (rr, Elm), acting on what was imagined (model-predictive control), lives kept whole (Smalltalk) and fuel (WebAssembly runtimes) were there before us. What is ours is having them as one, with learning and seeing itself inside.
