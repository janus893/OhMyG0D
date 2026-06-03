"""KULANG -- the magical language of RAZOR KU.

Public API:
    run_source(src)        -> str   Execute KULANG source and return captured stdout.
    run_source_safe(src)   -> str   Same, but error messages are returned instead of raised.
    main()                          CLI entry point: `kulang [file.ku]` or REPL.

Internals:
    Tokenizer, Parser, Evaluator, Env -- exposed for embedders / linters.
"""

from ._core import (
    Tokenizer,
    Parser,
    Evaluator,
    Env,
    TokenizeError,
    ParseError,
    KulangError,
    SealViolation,
    CutSignal,
    run_source,
    run_source_safe,
    repl,
    main,
)

__version__ = "0.1.0"

__all__ = [
    "Tokenizer",
    "Parser",
    "Evaluator",
    "Env",
    "TokenizeError",
    "ParseError",
    "KulangError",
    "SealViolation",
    "CutSignal",
    "run_source",
    "run_source_safe",
    "repl",
    "main",
    "__version__",
]
