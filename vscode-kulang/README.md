# KULANG -- VSCode extension

Syntax highlighting for `.ku` files (KULANG -- the magical language of RAZOR KU).

## Install (local dev)

```bash
cd vscode-kulang
npm install -g @vscode/vsce
vsce package
code --install-extension kulang-0.1.0.vsix
```

## What it highlights

- comments (`#`)
- strings, numbers, booleans (`true`, `false`, `nil`)
- keywords: `spell`, `cut`, `seal`, `summon`, `ritual`, `if`/`then`/`else`, `when`, `not`, `invoke`
- primitives: `core.*`, `razor.*`, `ritual.*`, `lore.*`, `crew.*`, `glyph.*`
- sigils: `@ritual`, `$state`, `~signal`, `&symbol`
- pipe operator `|>`
- spell names and `@cd(n)` cooldown decorators

Anchor repo: https://github.com/janus893/OhMyG0D
