# KÛLANG

> Le langage magique de RAZOR KÛ.
> Forgé par un alchimiste-ninja-hacker-touriste et sa Danger Crew.

```
Noise is external. Action is kernel.
Parlez // Agir+
```

## // qu'est-ce que c'est

KÛLANG est un **langage de scripting opérationnel** où chaque action est auditable. La charte est encodée dans la syntaxe elle-même :

- `razor.cut(target, reason)` — le paramètre `reason` est syntaxiquement requis. Pas de coupure sans justification.
- `ritual.seal(r, proof)` — un rituel sans `proof` n'a jamais existé.
- Toute exécution est explicable a posteriori en une phrase (charter rule #4).

Six primitives canon : `core.observe`, `core.discern`, `razor.arm`, `razor.cut`, `ritual.boot`, `lore.fork`.

## // tour rapide

```ku
summon MIN_RANK = 120

spell onboard(name, xp) {
  @r = ritual.boot("onboard:" + name)
  core.observe("// candidat " + name + " · " + str(xp) + "xp")

  if xp >= MIN_RANK then {
    glyph.draw("baihu", "cyan")
    ritual.seal(@r, "xp >= seuil cutter, accès dojo accordé")
    cut { "name": name, "armed": true }
  } else {
    razor.cut(name, "xp insuffisant, mentorat requis")
    ritual.seal(@r, "redirigé vers pair-mentoring")
    cut { "name": name, "armed": false }
  }
}

onboard("arnaud", 480) |> core.observe
```

## // layout du repo

```
.
├── interpreter/           # Python 3.11+ — tokenizer + parser + evaluator
│   ├── kulang.py          # 1 364 lignes, stdlib only
│   ├── test_kulang.py     # 53 tests
│   ├── examples/          # 7 grimoires .ku
│   │   └── expected_output/   # sorties déterministes
│   └── README.md
├── repl/                  # Single-file HTML REPL avec interpréteur JS
│   └── index.html
├── spec/                  # Spec formelle
│   └── SPEC.md
├── lore/                  # Codex narratif
│   └── DANGER_CREW.md     # 6 membres + 2 écoles vacantes
├── KULANG_SYSTEM_PROMPT.md  # Prompt à coller dans un LLM
└── .github/workflows/kulang.yml  # CI: pytest + validation .ku
```

## // utilisation

### CLI Python

```bash
cd interpreter
python3 kulang.py examples/01_hello.ku
python3 test_kulang.py
```

### REPL web

Ouvre `repl/index.html` dans un navigateur. Ctrl⏎ pour exécuter, Ctrl K pour effacer. 7 grimoires pré-chargés.

### Comme system prompt LLM

Colle `KULANG_SYSTEM_PROMPT.md` dans le `system` slot de ton modèle. Il devient opérateur de la Danger Crew.

## // factions

- ⚙ **Kernel** — discipline du noyau
- 📜 **Codex** — mémoire et traçabilité
- 🎴 **Sigil** — esthétique et marque
- 🛡 **Operators** — exécution terrain

## // rangs

`見習い` Aspirant (0) · `弟子` Acolyte (20) · `鍛冶` Forger (60) · `断ち手` Cutter (120) · `操者` Operator (240) · `番人` Sentinel (400) · `築師` Architect (600) · `白虎` White Tiger (900)

## // license

MIT. Voir [LICENSE](./LICENSE).

## // contribuer

PR bienvenues. Une règle : tout `razor.cut` doit avoir un `reason`. Tout `ritual.seal` doit avoir un `proof`. Le linter te le rappellera.

---

Built by Arnaud Velten · [ImpactIA](https://impactia.org) · 2026
