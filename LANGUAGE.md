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
A piece may use pieces further down, and itself. A piece's own names go before the common ones. Names cannot be Python's words, words of this language, or names of kinds and doors (capitals such as SET, READ).

## Inside a piece
```
let i                          # a cell of its own, born 0 each time; also `let v = x + 1`, `let buf[20]` (at most 256 in all)
x = 3      x += 1      x *= 2  # also -= ^= //= %= <<= >>= &= |=
a <-> b                        # change places
x = add(2, 3)                  # the last & of a piece takes the answer; on a line of its own, not within a reckoning
add(2, 3, x)                   # the same
if x > 3 and y:                elif ...:               else:
while x < 9:                   each i below n:         # i is the piece's own: 0 to n-1
rest                           # do nothing
expect x == 5                  # says so if not
try 500 ticks within row:      # both limits may be left out
    ...
keep if x > 0                  # if not, or if it took too long, wrote outside the row, or spoke: nothing of it remains
```
Values: `+ - * // % << >> & | ^`, `< <= > >= == !=` (also `0 < x < 3`), `and or not`, `min max abs`, `len(row)`, `at(place)` its address, `ticks`, `'a'` a letter's number, `0xff8800`. Numbers wrap round. Division rounds down; by 0 it gives 0. There is no `and then`: both sides are always reckoned. That is harmless: an index outside its row wraps round and never fails.
A part of a row, where a row of any length is wanted: `row[FROM:HOW MANY]`. It is cut to what there is.
There is no `break` and no `return`: put the condition into the `while`.

## The world
```
say "x is ", x                 # texts and numbers, then a new line
hear line                      # a line from the one at the keyboard, into a text; line[0] is -1 at the end
ask READ with "a.txt" into t   # ask DOOR with ROW into ROW; either may be left out. t[0]: how many came, -1 it did not work, -2 the door is shut
```
| Door | with | into |
|---|---|---|
| CLOCK | a cell: wait so many thousandths (may be left out) | seconds, thousandths, year, month, day, hour, minute, second |
| CHANCE | | as many chance numbers as fit |
| READ | `PATH`, or `PATH\nFROM` | the text of the file |
| WRITE | `PATH\nWHAT` | 1 |
| LIST | `FOLDER` | names, one a line |
| FETCH | an address (http, https) | the page |
| SERVE | | the next request `GET /path\nWHAT WAS SENT`; -1 if none came within a fifth of a second |
| REPLY | `text/html\nPAGE` | 1 |
| SCREEN | a picture (`use "draw"`) | |
| TOUCH | | kind, x, y: 1 pressed 2 let go 3 moved 4 key; -1 if nothing |
| POST, MAIL | `NAME\n` and a message; nothing | 1; `FROM\n` and the message |

Only CLOCK, CHANCE and the keyboard are open by themselves. The one who runs a life opens the rest: `--allow READ,WRITE`. After speaking or asking, what came before cannot be undone. An answer is in a row: the first thing that came is `t[1]`.

## Libraries
- text: `text_copy(t, more)` `text_add(t, more)` `text_letter(t, c)` `text_add_number(t, n)` `text_clear(t)` `text_part(t, source, start, many)` `yes = text_same(a, b)` `spot = text_find(t, what, start)` `n = text_number(t)` `text_line(t, which, out)` `text_add_safe(t, more)` for web pages
- num: `v = root(n)` `v = times(a, b)` (fractions of 4096, `ONE`) `v = random(seed, below)` `sort(row)` `ok = table_put(tab, key, value)` `v = table_get(tab, key, otherwise)`; a table is a row, three cells for each thing
- draw: `picture(p, wide, high, colour)` `box(p, x, y, w, h, colour)` `disc(p, x, y, r, colour)` `stroke(p, x1, y1, x2, y2, wide, colour)` `write(p, x, y, size, colour, text)`, then `ask SCREEN with p`
- share: `n = share_write(piece, out)` a skill as numbers, `p = share_read(numbers)` joined again in another life

## Learning and seeing oneself
```
flow y += W * x >> 12          # y[j] += (sum of W[j,z] * x[z]) >> 12, rounded; W' * x the other way round
grow W += e * x >> 16          # W[j,z] += e[j] * x[z] >> 16
look k at p part 0             # a part of piece p: 0 its kind, 1 k, 3 4 5 its a b c
make p of five                 # the piece joined from five cells: kind k a b c; -1 if that cannot be
do p       do p with a, at(b)  # live it
```

## Tools
`af.py check F --json` `af.py test F --json` (wrong: file, line, what) `af.py run F` `back F` `new F` `show F` `cells F`. A life is kept in `F.life` and `run` goes on from there: after changing the text, `new F` first.
