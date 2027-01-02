# Alphaframer on one page

Whole numbers of 32 bits, rows of them, and pieces. Indent with spaces. `#` begins a remark.

## At the edge
```
use "text"                     # a library (lib/) or a file beside this one
name WIDE = 320                # a number with a name
cell x = 5                     # one cell, kept as long as the life lasts
cell row[4] = 1 2 3 4          # a row; `cell row[WIDE]` is born 0; one number after = fills it all
cell title[40] = "Hello"       # a text: cell 0 holds how many letters, the letters follow. Room for 39 here
to add(a, b, &out):            # a number, a number, a place
to total(&r[], &out):          # &r[] a row of any length, &r[8] a row of eight
to live:                       # where a life begins
to test_add:                   # `af.py test` lives each of these in a fresh life
```
`cell W[N] fine` is a row for learning with small steps: see below.
A piece may use pieces further down, and itself. A piece's own names go before the common ones. Names cannot be Python's words, words of this language, or names of kinds and doors (capitals such as SET, READ).

## Inside a piece
```
let i, v = x + 1, buf[20]      # three: i is 0, v is x + 1, buf a row of 20 zeros. Cells of its own, born anew each time (at most 256 in all); also `let dx[4] = 1 -1 0 0`
x = 3      x += 1      x *= 2  # also -= ^= //= %= <<= >>= &= |=
a <-> b                        # change places
give x + 1                     # the piece ends here, and this is its answer; `give` alone only ends it
x = add(2, 3) * 2              # an answer may be used anywhere. Without `give`, the last & of a piece is its answer: add(2, 3, x) does the same as x = add(2, 3)
x = 1 if y else 2              # one of two
row = 0                        # one number fills a row; `row = other` copies a row as long
t = "n is ", x, ", ", u        # anything else makes a text out of texts and numbers (use "text"); `t += "!", x` adds to it. A number alone as a text: `t = "", x`
if x > 3 and y:                elif ...:               else:
while x < 9:                   each i below n:         # i is the piece's own: 0 to n-1; also `each i from 2 below n:`
leave                          # out of the nearest loop
rest                           # do nothing
expect x == 5                  # says so if not, with both sides
imagine 500 ticks:             # the limit may be left out
    ...
bring score into x             # everything in it is undone, whatever it touched; only this one number comes out (-2147483648 if it took too long)
try 500 ticks within row:      # both limits may be left out
    ...
keep if x > 0                  # if not, or if it took too long, wrote outside the row, or spoke: nothing of it remains
```
Values: `+ - * // % << >> & | ^`, `< <= > >= == !=` (also `0 < x < 3`), `and or not`, `min max abs`, `len(row)`, `at(place)` its address, `ticks`, `'a'` a letter's number, `0xff8800`. Numbers wrap round. Division rounds down; by 0 it gives 0. There is no `and then`: both sides are always reckoned. That is harmless: an index outside its row wraps round and never fails. So a wrong index is not noticed by itself; `test`, and `run --watch`, tell when a row is WRITTEN on outside itself.
A part of a row, where a row of any length is wanted: `row[FROM:HOW MANY]`. It is cut to what there is. A part said, or put into a text, has to be a text itself (its first cell the number of letters). Many texts stand in one long row: `cell names[100 * 24]`, and the k-th is `names[k * 24:24]`. A part cannot stand left of `=`: hand it to a piece, as `text_copy(names[k * 24:24], t)`.
What binds tighter comes first, as in Python: `* // %`, `+ -`, `<< >>`, `&`, `^`, `|`, comparisons, `not`, `and`, `or`. A number known beforehand may be reckoned: `cell a[WIDE * HIGH]`. One doing on a line; there is no `;`. In quotes: `\n` `\t` `\\` `\"`; a letter 13 is written 13.
So also with pieces used as values: in `a and f(x)`, `f` is lived whatever `a` is; in `1 if a else f(x)` too. Put an `if` around what must not happen, or what would call itself without end.

## The world
```
say "x is ", x                 # texts and numbers, then a new line
hear line                      # a line from the one at the keyboard, into a text; line[0] is -1 at the end, -3 if it was too long
ask READ with "a.txt" into t   # ask DOOR with ROW into ROW; either may be left out. t[0]: how many came, -1 it did not work, -2 the door is shut, -3 there was more than t can hold: it is full of the beginning
```
| Door | with | into |
|---|---|---|
| CLOCK | a cell: wait so many thousandths (may be left out) | seconds, thousandths, year, month, day, hour, minute, second |
| CHANCE | | as many chance numbers as fit |
| READ | `PATH`, or `PATH\nFROM` | the text of the file |
| WRITE | `PATH\nWHAT` (without the new line: -1) | 1 |
| LIST | `FOLDER` | names, one a line |
| FETCH | an address (http, https) | the page |
| SERVE | | the next request `GET /path\nWHAT WAS SENT`; -1 if none came within a fifth of a second |
| REPLY | `text/html\nPAGE`, or `go /PATH` to send on there | 1 |
| SCREEN | a picture (`use "draw"`) | |
| TOUCH | | kind, x, y: 1 pressed 2 let go 3 moved 4 key; -1 if nothing |
| SOUND | how many numbers follow; samples a second; the samples, -32768 to 32767. Plays on the page of SCREEN after what still plays | |
| EAR | | what was heard since last time, 16,000 samples a second; -1 if nothing |
| EYE | | the newest picture, once: 160, 120, then the colours 0xRRGGBB, row by row; -1 if nothing |
| POST, MAIL | `NAME\n` and a message; nothing | 1; `FROM\n` and the message |

Only CLOCK, CHANCE and the keyboard are open by themselves. The one who runs a life opens the rest: `--allow READ,WRITE`. After speaking or asking, what came before cannot be undone. EAR and EYE also need a press on the page, and the browser asks once more. An answer needs a row of two cells or more: the first thing that came is `t[1]`. Letters are numbered as in Unicode, one cell each.

## Libraries
`use "text"` is the library's; `use "./text"` is a file of yours beside this one. In a text `t[1]` is the first letter, but the pieces count places from 0: `text_part(t, "maze", 1, 2)` gives `az`, `text_find("maze", "z", 0)` gives 2, -1 if it is not there. What does not fit is cut, and an `expect` says so; only `text_part` cuts silently.
- text: `text_copy(t, more)` `text_add(t, more)` `text_letter(t, c)` `text_add_number(t, n)` `text_clear(t)` `text_part(t, source, start, many)` `yes = text_same(a, b)` `spot = text_find(t, what, start)` `n = text_number(t)` (0 if there is none: ask `yes = text_is_number(t)` first; it is 0 too if a cell cannot hold it) `text_line(t, which, out)` `text_field(t, which, ',', out)` (0 the first; out[0], and the answer, is -1 if there is none) `text_word(t, which, out)` the same for words between blanks, `yes = text_begins(t, what)` `text_add_safe(t, more)` for web pages
- web: `web_field(asked, "name", out, room)` what a form sent, as it was written; out[0] is -1 if it is not there. `web_plain(t, coded)`
- num: `v = root(n)` `v = times(a, b)` (fractions of 4096, `ONE`) `v = random(seed, below)` `sort(row)` `sort_by(order, key)` (order[0] is where the smallest key stands) `yes = same(a, b)` `ok = table_put(tab, key, value)` `v = table_get(tab, key, otherwise)`; a table is a row, three cells for each thing
- draw: `picture(p, wide, high, colour)` `box(p, x, y, w, h, colour)` `disc(p, x, y, r, colour)` `stroke(p, x1, y1, x2, y2, wide, colour)` `write(p, x, y, size, colour, text)`, then `ask SCREEN with p`
- names: something known by a text. `cell names[100 * 24]`, `cell count[100]`: `k = name_spot(names, 24, word)` its place, always the same, written down if new, -1 if full; `k = name_find(names, 24, word)` -1 if not known
- share: `n = share_write(piece, out)` a skill as numbers, `p = share_read(numbers)` joined again in another life

## Learning and seeing oneself
```
flow y += W * x >> 12          # y[j] += (sum of W[j,z] * x[z]) >> 12, rounded; W' * x the other way round
                               # y and x may hold B lessons one after another (y[B * n], x[B * c], W[n * c]): the same as B flows, or B grows, one after another, but much faster
grow W += e * x >> 16          # W[j,z] += e[j] * x[z] >> 16, rounded: less than a half is lost; with `by chance` after it, not lost in the long run
                               # if W was born `cell W[N] fine`, nothing is ever lost: behind every cell lies a finer half, 32 bits more, which only `grow` sees. `&W[N] fine` takes such a row
look k at p part 0             # a part of piece p: 0 its kind, 1 k, 3 4 5 its a b c
                               # an optimiser's step is the same: grow W += rate * M >> 20, where rate is a row of one cell
make p of five                 # the piece joined from five cells: kind k a b c; -1 if that cannot be. When the shelf is full, made pieces that no cell, no piece and nothing going on holds melt away; what went before that cannot be undone. Keep in a cell what is to stay
do p       do p with a, at(b)  # live it
```

## Tools
`af.py check F --json` `af.py test F --json` (wrong: file, line, what) `af.py run F` `back F` `new F` `show F` `cells F`. A life is kept in `F.life`, the one before it in `F.life.before`, and `run` goes on from there. After changing the text, `new F` first, or `run F --go-on` to let the old one go on.
`run F --remember` keeps all it was told and said. Change the text, and `relive F` lives that past again without touching the world, and shows where it would have gone another way.
`run` takes `--allow DOORS` `--in FOLDER` (files; else beside the text) `--port N` `--hosts A,B` `--mail FOLDER --name ME` `--ticks N` `--hard` (by a C compiler, a little faster than the machine code a life writes itself) `--every SECONDS` `--watch`. `af.py make F -o PROGRAM --allow DOORS`: one program that needs neither Python nor this folder; `--phone` for Android on 64-bit ARM, `--cc "COMPILER ITS WORDS"` for another machine. `afrun F.life` (core/run.c) lives a kept life without Python, with the same `--allow` and the rest. On Windows both take `--window`: SCREEN, TOUCH, SOUND and EAR through a true window instead of the page. On Linux and Android FETCH needs libcurl there. Both lack BODY. `run` ends with 0, 1 if an `expect` was not so, 3 if it had to stop: a call too deep (some 16,000 calls within calls) or to what is no piece.
