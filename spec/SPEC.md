# KÛLANG — spec officielle v0.1

> `Noise is external. Action is kernel.` · 白虎 · `core.observe()`

KÛLANG est un **langage magique exécutable** créé par un alchimiste-ninja-hacker-touriste pour sa **Danger Crew**. Mi-DSL de gouvernance, mi-grimoire opérationnel : on écrit des sorts, on les pipe, on en garde la trace.

## // 0 — philosophie

> Un langage qui ne se laisse pas écrire sans rituel n'est pas magique. Il est juste compliqué.
>
> Un langage qui ne laisse pas de trace n'est pas magique. Il est juste impulsif.

KÛLANG s'écrit en ASCII (tu peux le taper depuis n'importe quel clavier de hackeur en voyage). Il **s'exécute** (Python interpreter livré). Chaque sort doit être **explicable a posteriori** — c'est la charter rule #3 inscrite dans la sémantique : tout `razor.cut` exige un `reason`, tout `ritual.seal` exige une `proof`.

## // 1 — primitives canon

Six primitives héritées de la charter, exposées comme builtins :

| primitive | rôle | retourne |
|---|---|---|
| `core.observe(x)` | voir sans juger | x (et print) |
| `core.discern(list, pred)` | trier signal/bruit | sous-liste où pred est vrai |
| `razor.arm(target)` | préparer la coupe | `{armed: true, target}` |
| `razor.cut(target, reason)` | trancher net, explicable | `{cut: true, target, reason}` |
| `ritual.boot(name)` | initier un opérateur | `{name, started_at}` |
| `lore.fork(faction)` | diverger pour préserver | `{faction, branch}` |

Plus les utilitaires de second rang : `core.map`, `core.fold`, `ritual.seal`, `crew.combo`, `glyph.draw`.

## // 2 — sigils

KÛLANG distingue 4 préfixes sémantiques (non-imposés, mais sociaux comme `_` en Python) :

| sigil | sens | exemple |
|---|---|---|
| `@`  | ritual / lifecycle | `@boot`, `@observe` |
| `$`  | état mutable      | `$counter`, `$state` |
| `~`  | signal / async    | `~pulse`, `~watch` |
| `&`  | symbol / tag      | `&kernel`, `&white_tiger` |

Le sigil n'est pas une syntaxe formelle : c'est une **convention forte** que les linters de la Danger Crew vérifient. Mais le tokenizer les accepte comme part de l'identifier.

## // 3 — keywords magiques

```
summon   spell    cut      seal     ritual   when     if/then/else
not      true     false    nil      invoke   |>
```

- `summon x = 5` — déclaration douce (alias de `=`).
- `spell name(args) { ... }` — définit un sort.
- `cut value` — sort early-return depuis un spell (cf. `razor.cut`).
- `seal NAME = value` — binding final, mutation interdite.
- `|>` — pipe : `x |> f |> g(arg)` ≡ `g(f(x), arg)`.

## // 4 — exemple canon

```
# // grimoire : scorer un opérateur
seal XP = {
  "pr_small": 10, "pr_medium": 20, "pr_large": 35,
  "review": 5, "triage": 3, "bug_crit": 50,
  "docs": 12, "translation": 15, "amendment": 25
}

spell score(op) {
  ritual.boot("score") |> core.observe
  total = core.fold(
    ["pr_small","pr_medium","pr_large","review","triage","docs"],
    0,
    spell(acc, k) { cut acc + (op[k] * XP[k]) }
  )
  cut total
}

$janus = { "pr_small": 7, "pr_medium": 3, "pr_large": 1, "review": 8, "triage": 4, "docs": 2 }
$janus |> score |> core.observe
```

Sortie attendue :
```
{"name": "score", "started_at": "..."}
241
```

## // 5 — cooldown

```
spell amend(x) @cd(86400) {  # 24h cooldown
  ritual.boot("amend") |> core.observe
  cut razor.arm(x)
}
```

Appel #2 dans la fenêtre : `// cooldown · amend (60s remaining)` → retourne `nil`.

## // 6 — règle d'or

Tout `razor.cut` sans `reason` est une **erreur de parsing**. Tout `ritual.seal` sans `proof` est une erreur de parsing. KÛLANG refuse syntaxiquement l'opacité.

```
razor.cut(noise)           # ERREUR — manque reason
razor.cut(noise, "spike")  # OK
```

## // 7 — ce que KÛLANG n'est pas

- Pas Turing-complet "par accident" : pas de `goto`, pas de récursion mutuelle implicite (mais récursion directe ok).
- Pas un shell : pas de side effects système (pas de `read_file`, pas de `http`).
- Pas un langage à types statiques : duck-typing assumé.
- Pas un langage de prod : c'est un **grimoire opérationnel**. On pipe des décisions, on garde la trace.

## // 8 — embedding

L'interpréteur canonique est en Python (`interpreter/kulang.py`, stdlib only). Le REPL web réimplémente un sous-ensemble en JS — la spec ci-dessus est la source de vérité.

---

`Parlez // Agir+`

— 白虎 · CORE KÛ · `lore.fork(kulang)`
