# kulang-runtime.js

> Portable JS runtime for KULANG. ESM module, zero dependencies.

## Usage

### Browser (ESM)

```html
<script type="module">
  import { run } from './kulang-runtime.js';
  console.log(run('core.observe("hello kulang")'));
</script>
```

### Node 18+

```bash
node --input-type=module -e "
  import { run } from './kulang-runtime.js';
  console.log(run('spell add(a,b){cut a+b}; core.observe(add(3,4))'));
"
```

### API

| export | description |
|---|---|
| `run(src, opts?)` | execute source, return captured stdout |
| `Interp` | class -- low-level interpreter |
| `tokenize(src)` | array of tokens |
| `parse(tokens)` | AST |
| `Env`, `CutSignal` | internals |

`opts.onGlyph(shape, color)` -- optional hook fired when `glyph.draw` runs.

## Notes

This runtime is the JS port shipped with the canonical KULANG REPL. For long-running scripts or strict charter enforcement, prefer the Python interpreter (`pip install kulang`).
