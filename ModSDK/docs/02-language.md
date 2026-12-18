# 2. The mod language

Mods are written in a **small JavaScript-like language** (`mods/*.as`) and compiled by `tools/modc.py`
(a mini ActionScript 2 compiler written for this project) into one block of AS2 bytecode inside a tiny SWF.
At run time it is ordinary Flash 8 ActionScript 2: you have the whole Flash runtime
(`Math`, `Date`, `XML`, `LoadVars`, `SharedObject`, `TextFormat`, `Color`, `flash.filters.*`,
`flash.display.BitmapData`, `MovieClip` drawing API, …) and every game class.

There is **no editor support** and the compiler is strict about what it knows, so keep to this page.

## What works (all checked by compiling and running in the test bench)

| | |
|---|---|
| Variables | `var a = 1, b = "x";` (function-scoped, like JS `var`) |
| Functions | `function f(a, b) { return a + b; }` and `var f = function (a) { … };` — **closures work** (an inner function sees the outer function's variables) |
| Control | `if / else if / else`, `while (c) {…}`, `for (init; test; step) {…}` (one expression each), `for (var k in obj) {…}` |
| Operators | `+ - * / %`, `== != === !==`, `< > <= >=`, `&& \|\| !`, `? :`, unary `-`, `typeof x` |
| Assign | `= += -= *= /=` **as statements**; `i++` / `i--` **as statements** |
| Values | numbers (`12`, `1.5`, `0xFF`), strings (`"a"` / `'a'`, escapes `\n \t \" \\`), `true false null undefined`, `this` |
| Objects | `{a: 1, b: 2}`, `[1, 2, 3]`, `o.x`, `o["x"]`, calls `a.b.c(1)`, `new Date()`, `new XML()` |
| Comments | `//` and `/* … */` |
| Text | the file is UTF-8; accents in strings are fine |

## What does NOT work

The compiler **refuses** these with an error message (line number included):

| Don't write | Use instead |
|---|---|
| `break`, `continue` | a flag in the loop condition: `var go = true; while (go && i < n) { … if (x) { go = false; } i++; }` |
| `switch` | `if / else if` chain |
| `a = b = 1` (chained assignment) | two statements |
| `x = i++`, `a[i++]` (`++`/`--` inside an expression) | `x = i; i++;` |
| `%=`, bit operators `& \| ^ ~ << >> >>>` | `a = a % 2;`, `Math.floor(a / 2)` … |
| `a, b` (comma operator) in a `for` | two variables updated in the body |
| regular-expression literals `/x/`, unary `+x` | `Number(x)`, string methods (`indexOf`, `split`) |
| calling the result of a call: `f()(1)` | `var g = f(); g(1);` |

These are **silently compiled into something different** — the worst kind. The parser does not know the keyword, so it
sees an identifier and carries on: **never use** them.

| Don't write | What happens | Use instead |
|---|---|---|
| `do { … } while (c);` | the body runs **once**, then `while (c)` is compiled with an **empty body**: it **hangs the game** if `c` is true | `while (true) {…}` with a flag |
| `try { … } catch (e) { … }` | both blocks run, in order, as plain code | check values before using them (`if (x != undefined)`) |
| `delete o.x` | nothing is deleted | `o.x = undefined;` |
| `a instanceof B`, `"k" in obj` (outside `for … in`) | the left operand is kept, the rest is dropped | `typeof`, `obj[k] != undefined` |
| `getTimer()` | returns `undefined` (it is a special Flash action, not a function) | `new Date().getTime()` (milliseconds) or count frames (30/s) |

Not part of the language at all: `class`, `interface`, `import`, `static`, `private`, type annotations
(`var a:Number`), `const`/`let`, arrow functions, template strings.
Everything is dynamic: `Number(x)`, `String(x)`, `parseInt(x)`, `isNaN(x)`, `Math.*` are there.

## Scope: how mods share things

Each mod is a separate SWF loaded into its own clip (`ModAPI.top.mod_1`, `mod_2`…). Top-level `var`s and
`function`s belong to **that clip** — other mods cannot see them. To share anything, put it on `_global`:

```js
_global.Diary = {};              // visible from every mod as  Diary.x  or  _global.Diary.x
Diary.count = 0;
Diary.add = function (n) { Diary.count += n; };
```

Everything the SDK and the bundled mods expose is global (`ModAPI`, `UI`, `I18n`, `CheatMenu`, `Weather`, …).
Inside a function that is called later (events, buttons), **write `Diary.x`, not `this.x`**: `this` is whatever called you
(in a `UI.button` callback it is the button).

## Limits to know

* **Functions and branches are small**: jump offsets are signed 16-bit and function sizes 16-bit. An `if`/`while` body whose
  bytecode exceeds ~32 KB, or a function over 64 KB, will fail to compile. In practice: split big functions (the largest bundled mod, `cheatmenu.as`, has 1 000 lines and is fine).
* **Numbers are floats**: `Math.floor(x / 2)` for integer division; `7 % 4 == 3` works.
* **Strings**: `"a" + 1 == "a1"`; compare strings with `==`. `"b" > "a"` works.
* **Performance**: this is the AS2 VM (slow). A handler on `frame` that loops over hundreds of clips 30 times a second
  costs real FPS — throttle (`n % 3`), cache, and stop when nothing is on screen (see how `DayNight.tick` and `Seasons.tick` only
  touch zone screens, and only when a value changed).
* The text field font is `_sans` by default; the menu uses `UI.FONT` (`"Segoe UI"`, falls back to the system sans).
* **Flash quirks that bite everyone**: `loadMovie` onto a clip wipes its variables and drawing, but keeps its `_x/_y/_xscale`;
  a freshly loaded image reports `getBytesTotal() == -1`/`0` until it is ready (poll `getBytesLoaded() == getBytesTotal() && getBytesTotal() > 4`);
  text fields need an explicit `selectable = false` or they steal the cursor; depths are global per parent — use `ModAPI.newClip`.

## Build-time substitutions

Before compiling, `build.py` replaces `@IDS@`, `@FUNKEYS@`, `@FKG@`, `@ZACC@`, `@MARTS@`, `@I18N@` with big data strings
(see [03 – Placeholders](03-api-reference.md#build-placeholders)). Put them inside a string: `var raw = "@IDS@";`.

## Reading the compiler

`tools/modc.py` is ~370 lines: a lexer (`TOK`), a recursive-descent parser (`Parser`, AST of tuples), a code generator
(`gen_expr`, `gen_stmt`) that emits AS2 actions (`Push`, `DefineFunction`, `If`/`Jump`, `GetMember`…), and `make_swf` /
`patch_main`, which build the mod SWF and insert the bootstrap into `Main.swf`. If you need a feature (say `break`), the place to add it is
`Parser.stmt` + `gen_stmt` there; test with `tools/avm.py` (a tiny AS2 interpreter used to unit-test the output) and then in the bench.

---

Back: [01 – Getting started](01-getting-started.md) · Next: [03 – API reference](03-api-reference.md)
