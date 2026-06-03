---
name: Bug
about: Something in KULANG breaks (interpreter, REPL, system prompt, lore drift)
title: "[bug] "
labels: bug
---

## // reproduction (le sort qui casse)

```ku
# minimal .ku that fails
```

## // attendu
What the spell should do.

## // obtenu
What actually happens (paste the output).

## // contexte
- KULANG version: (e.g. v0.1.0)
- Python: `python3 --version`
- OS: 

## // charter
- [ ] le bug touche `kulang.py` / `test_kulang.py`
- [ ] le bug touche le REPL JS (`repl/index.html` ou `dist-js/kulang-runtime.js`)
- [ ] le bug touche le system prompt
- [ ] le bug touche la spec ou le lore

`razor.cut(target, reason)` -- merci de donner la reason.
