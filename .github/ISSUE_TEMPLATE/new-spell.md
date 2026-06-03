---
name: New spell
about: Propose a new spell, primitive, or builtin
title: "[spell] "
labels: enhancement, spell
---

## // intent (1 phrase)
What is this spell for?

## // signature
```ku
spell my_spell(arg1, arg2) {
  # ...
  cut result
}
```

## // exemple d'usage
```ku
my_spell("foo", 42) |> core.observe
```

## // charter
- [ ] respecte rule #3 (`razor.cut` avec reason si utilise)
- [ ] respecte rule #4 (explicable a posteriori en 1 phrase)
- [ ] ne casse aucun test existant
