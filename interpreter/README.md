# KULANG -- The Programming Language of RAZOR KU

## Philosophy

KULANG is a small expression-oriented language built for the ninja-alchemist-hacker-tourist
who navigates the Danger Crew's sprawling codebase and ritual ledger. It enforces a single
governing idea: every action is either a clean cut or it leaves evidence of noise. There are
no ambiguous states -- a value is armed or it is not, a ritual is sealed or it is open, a
commit is standard or it is flagged. The language is deliberately terse at the call site and
deliberately explicit at the type level, because in the field, clarity is survival.

---

## Quickstart

```
python kulang.py examples/01_hello.ku
```

Run the interactive REPL (no arguments):

```
python kulang.py
```

Run all tests:

```
python test_kulang.py
```

---

## Grammar (BNF)

```bnf
program     ::= statement*

statement   ::= assignment
              | spell_def
              | cut_stmt
              | expression

assignment  ::= ['summon' | 'seal'] IDENT '=' expression
              | SIGIL_AT '=' expression
              | SIGIL_DOLLAR '=' expression
              | SIGIL_TILDE '=' expression

spell_def   ::= 'spell' IDENT '(' params? ')' ('@cd' '(' NUMBER ')')? block

params      ::= IDENT (',' IDENT)*

block       ::= '{' statement* '}'

cut_stmt    ::= 'cut' expression

expression  ::= pipe

pipe        ::= compare ('|>' compare)*

compare     ::= add (CMPOP add)*
CMPOP       ::= '<' | '>' | '<=' | '>=' | '==' | '!='

add         ::= mul (('+' | '-') mul)*

mul         ::= unary (('*' | '/' | '%') unary)*

unary       ::= ('-' | 'not') unary | call

call        ::= primary ('(' args? ')')*

args        ::= expression (',' expression)*

primary     ::= NUMBER
              | STRING
              | 'true' | 'false'
              | 'nil'
              | SIGIL_AMP            # &name  => string literal
              | SIGIL_AT             # @name  => variable reference
              | SIGIL_DOLLAR         # $name  => variable reference
              | SIGIL_TILDE          # ~name  => variable reference
              | IDENT
              | '(' expression ')'
              | list_lit
              | dict_lit
              | if_expr
              | when_expr
              | invoke_expr

list_lit    ::= '[' (expression (',' expression)* ','?)? ']'

dict_lit    ::= '{' (STRING ':' expression (',' STRING ':' expression)* ','?)? '}'

if_expr     ::= 'if' expression 'then' block ('else' block)?

when_expr   ::= 'when' expression block

invoke_expr ::= 'invoke' IDENT '(' args? ')'
```

### Lexical

- Identifiers: `[a-zA-Z_][a-zA-Z0-9_.]*` (dots for namespacing: `core.observe`)
- Numbers: integer or decimal float
- Strings: double or single quoted, with `\n \t \\ \" \'` escapes
- Comments: `#` to end of line
- Sigils (prefix on identifiers, for grouping/vibe):
  - `@name` = ritual/lifecycle binding
  - `$name` = state/mutable binding
  - `~name` = signal/async marker
  - `&name` = constant tag, evaluates to the string `"name"`

---

## Builtins Reference

| Name | Signature | Description |
|------|-----------|-------------|
| `core.observe(x)` | `(any) -> any` | Print x, return x |
| `core.discern(list, pred)` | `(list, fn) -> list` | Filter list where pred(item) is truthy |
| `core.fold(list, init, fn)` | `(list, any, fn) -> any` | Left fold |
| `core.map(list, fn)` | `(list, fn) -> list` | Map fn over list |
| `len(x)` | `(list|str|dict) -> int` | Length |
| `range(n)` | `(int) -> list` | List `[0 .. n-1]` |
| `range(start, end)` | `(int, int) -> list` | List `[start .. end-1]` |
| `str(x)` | `(any) -> str` | Coerce to string |
| `num(x)` | `(any) -> num` | Coerce to number |
| `bool(x)` | `(any) -> bool` | Truthiness |
| `razor.arm(target)` | `(any) -> dict` | Mark value as armed: `{armed: true, target: target}` |
| `razor.test(x)` | `(any) -> bool` | True if x is armed |
| `razor.cut(target, reason)` | `(any, str) -> dict` | Return cut record (pure, no side effect) |
| `ritual.boot(name)` | `(str) -> dict` | Open a ritual with ISO timestamp |
| `ritual.seal(r, proof)` | `(dict, str) -> dict` | Close ritual, add sealed/ended_at |
| `lore.fork(faction)` | `(str) -> dict` | Fork a lore branch |
| `crew.call(name)` | `(str) -> str` | "crew member NAME is on standby" |
| `crew.combo(members)` | `(list) -> str` | "A + B + C = COMBO" |
| `glyph.draw(shape, color)` | `(str, str) -> nil` | Emit JSON glyph line to stdout |

Valid glyph shapes: `baihu`, `circle`, `square`, `cross`, `tiger-eye`.

---

## Key Constructs

### Spell (function)

```kulang
spell double(x) {
    cut x * 2
}

core.observe(double(5))   # => 10
```

`cut` is the early-return keyword. The last evaluated expression is also the implicit return.

### Pipe operator

```kulang
# x |> f       =>  f(x)
# x |> f(y)    =>  f(x, y)   -- x prepended as first arg

result = 5 |> double |> str |> core.observe
```

### Seal (immutable binding)

```kulang
seal PI = 3.14159
PI = 99   # runtime error: razor.cut(seal: cannot rebind sealed name: 'PI')
```

### Summon (alias for assignment)

```kulang
summon agent = "ghost"
# equivalent to:
agent = "ghost"
```

### Sigils

```kulang
@boot = ritual.boot("deploy")   # @-prefixed name, lifecycle semantics
$state = 0                       # $-prefixed name, mutable state semantics
~signal = true                   # ~-prefixed name, signal/async marker
core.observe(&DANGER)            # &DANGER evaluates to the string "DANGER"
```

### Cooldown decorator

Attach `@cd(seconds)` after the parameter list of a spell. Within the window,
repeated calls return `nil` and print a warning line.

```kulang
spell blast(x) @cd(5) {
    cut x * 2
}

blast(10)   # => 20
blast(10)   # => nil   (prints "// cooldown: blast is cooling down")
```

### Conditional

```kulang
if score >= 100 then {
    core.observe("master")
} else {
    core.observe("initiate")
}

# when = if without else
when razor.test(payload) {
    core.observe("armed!")
}
```

---

## Error Handling: `// razor.cut()`

Runtime errors in KULANG are formatted as:

```
// razor.cut(<reason>)
```

This is intentional. Every failure is a cut. In REPL mode, the error is printed and
evaluation continues with the next line. In script mode, the script aborts at the first
unhandled error. The `run_source_safe()` Python API catches all errors and returns them
as razor.cut log lines, so the REPL canvas never crashes.

Seal violations, undefined variables, arity mismatches, and type errors all emit this
format. The philosophy: every error has a name, every cut has a reason. Silence is noise.

---

## Embedding in JS: Web REPL Strategy

The canonical implementation is the Python interpreter (`kulang.py`). For a browser REPL,
there are two embedding strategies:

### Strategy 1: Pyodide (recommended for full fidelity)

Run `kulang.py` inside [Pyodide](https://pyodide.org) (CPython compiled to WASM). This
gives 100% spec coverage with zero reimplementation cost.

```js
// In a web worker:
const pyodide = await loadPyodide();
await pyodide.loadPackage([]);
const kulangSrc = await fetch("kulang.py").then(r => r.text());
await pyodide.runPythonAsync(kulangSrc);

async function runKulang(src) {
    return pyodide.runPythonAsync(`run_source(${JSON.stringify(src)})`);
}
```

### Strategy 2: Minimal JS re-implementation

Implement the lexer/parser/evaluator in JavaScript for snappy startup, but treat
`kulang.py` as the source of truth. The JS subset must handle:

- Tokenizer: same character classes, same sigil rules.
- Parser: recursive descent matching the BNF above.
- Evaluator: `core.observe` writes to a string buffer; `glyph.draw` emits JSON to
  the canvas listener rather than stdout.

Key difference: `glyph.draw` in the web REPL should fire a custom DOM event
(`kulang:glyph`) with the shape/color payload, instead of printing JSON to stdout.
The Python implementation remains the canonical reference -- if the JS output ever
diverges, the Python output wins.

### Deterministic time in tests

Set the environment variable `KULANG_FREEZE_TIME=<ISO timestamp>` before running
the interpreter. `ritual.boot` and `ritual.seal` will use that value instead of
`datetime.now()`, making outputs fully reproducible.

```bash
KULANG_FREEZE_TIME="2099-01-01T00:00:00Z" python kulang.py examples/04_ritual.ku
```

---

## File Structure

```
interpreter/
  kulang.py                   # single-file interpreter (Tokenizer, Parser, Evaluator)
  test_kulang.py              # 53 tests -- run with: python test_kulang.py
  README.md                   # this file
  examples/
    01_hello.ku               # basic observe + arithmetic
    02_spells.ku              # spell definitions and pipe chains
    03_charter.ku             # XP bareme dict + rank scoring
    04_ritual.ku              # ritual lifecycle
    05_danger_crew.ku         # crew.combo + glyph.draw per member
    06_anti_farming.ku        # spike detector spell
    07_grimoire.ku            # boss example: full pipeline
    expected_output/
      01_hello.txt ... 07_grimoire.txt
```
