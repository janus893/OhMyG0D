#!/usr/bin/env python3
"""
kulang.py -- KULANG interpreter for RAZOR KU.

Architecture:
  Tokenizer  -> list of Token
  Parser     -> AST (dataclasses)
  Evaluator  -> value + captured stdout
  run_source -> str (captured stdout)
  repl()     -> CLI interactive loop

Python 3.11+ stdlib only. ASCII source throughout.
"""

from __future__ import annotations

import sys
import io
import os
import json
import math
import time
import datetime
import dataclasses
from dataclasses import dataclass, field
from typing import Any, Optional, List, Dict, Callable


# ---------------------------------------------------------------------------
# TOKENS
# ---------------------------------------------------------------------------

class TT:
    """Token type constants."""
    # Literals
    NUMBER   = "NUMBER"
    STRING   = "STRING"
    BOOL     = "BOOL"
    NIL      = "NIL"
    IDENT    = "IDENT"
    # Sigil-prefixed identifiers
    SIGIL_AT   = "SIGIL_AT"    # @name
    SIGIL_DOLLAR = "SIGIL_DOLLAR"  # $name
    SIGIL_TILDE  = "SIGIL_TILDE"   # ~name
    SIGIL_AMP    = "SIGIL_AMP"     # &name  (value = string of name)
    # Operators
    PLUS    = "+"
    MINUS   = "-"
    STAR    = "*"
    SLASH   = "/"
    PERCENT = "%"
    EQ      = "=="
    NEQ     = "!="
    LT      = "<"
    GT      = ">"
    LTE     = "<="
    GTE     = ">="
    ASSIGN  = "="
    PIPE    = "|>"
    # Delimiters
    LPAREN  = "("
    RPAREN  = ")"
    LBRACE  = "{"
    RBRACE  = "}"
    LBRACKET = "["
    RBRACKET = "]"
    COMMA   = ","
    COLON   = ":"
    # Keywords
    SPELL   = "spell"
    IF      = "if"
    THEN    = "then"
    ELSE    = "else"
    WHEN    = "when"
    INVOKE  = "invoke"
    SUMMON  = "summon"
    SEAL    = "seal"
    CUT     = "cut"
    NOT     = "not"
    AND     = "and"
    OR      = "or"
    # Decorator marker (parsed inline after param list)
    AT_CD   = "@cd"
    # Misc
    EOF     = "EOF"
    NEWLINE = "NEWLINE"


KEYWORDS = {
    "true", "false", "nil",
    "spell", "if", "then", "else", "when",
    "invoke", "summon", "seal", "cut",
    "not", "and", "or",
}


@dataclass
class Token:
    type: str
    value: Any
    line: int
    col: int

    def __repr__(self):
        return f"Token({self.type}, {self.value!r}, {self.line}:{self.col})"


# ---------------------------------------------------------------------------
# TOKENIZER
# ---------------------------------------------------------------------------

class TokenizeError(Exception):
    def __init__(self, msg, line, col):
        super().__init__(f"Tokenize error at {line}:{col}: {msg}")
        self.line = line
        self.col = col


class Tokenizer:
    """Converts KULANG source text into a flat list of Token objects."""

    def __init__(self, src: str):
        self.src = src
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens: List[Token] = []

    # -- helpers --

    def peek(self, offset=0) -> str:
        idx = self.pos + offset
        return self.src[idx] if idx < len(self.src) else ""

    def advance(self) -> str:
        ch = self.src[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def match(self, ch: str) -> bool:
        if self.pos < len(self.src) and self.src[self.pos] == ch:
            self.advance()
            return True
        return False

    def emit(self, ttype: str, value: Any, line: int, col: int):
        self.tokens.append(Token(ttype, value, line, col))

    # -- scanning --

    def tokenize(self) -> List[Token]:
        while self.pos < len(self.src):
            self._scan_token()
        self.emit(TT.EOF, None, self.line, self.col)
        return self.tokens

    def _scan_token(self):
        line, col = self.line, self.col
        ch = self.advance()

        # Whitespace (not newlines -- newlines are transparent in our grammar)
        if ch in (" ", "\t", "\r", "\n"):
            return

        # Comment
        if ch == "#":
            while self.pos < len(self.src) and self.src[self.pos] != "\n":
                self.advance()
            return

        # String literals
        if ch in ('"', "'"):
            self._scan_string(ch, line, col)
            return

        # Numbers
        if ch.isdigit() or (ch == "." and self.peek().isdigit()):
            self._scan_number(ch, line, col)
            return

        # Pipe operator |>
        if ch == "|":
            if self.match(">"):
                self.emit(TT.PIPE, "|>", line, col)
            else:
                raise TokenizeError("unexpected '|' (did you mean '|>'?)", line, col)
            return

        # Sigils: @, $, ~, &
        if ch == "@":
            name = self._scan_ident_chars()
            if name == "cd":
                self.emit(TT.AT_CD, "@cd", line, col)
            else:
                self.emit(TT.SIGIL_AT, "@" + name, line, col)
            return

        if ch == "$":
            name = self._scan_ident_chars()
            self.emit(TT.SIGIL_DOLLAR, "$" + name, line, col)
            return

        if ch == "~":
            name = self._scan_ident_chars()
            self.emit(TT.SIGIL_TILDE, "~" + name, line, col)
            return

        if ch == "&":
            name = self._scan_ident_chars()
            self.emit(TT.SIGIL_AMP, "&" + name, line, col)
            return

        # Two-char operators
        if ch == "=" and self.match("="):
            self.emit(TT.EQ, "==", line, col); return
        if ch == "!" and self.match("="):
            self.emit(TT.NEQ, "!=", line, col); return
        if ch == "<" and self.match("="):
            self.emit(TT.LTE, "<=", line, col); return
        if ch == ">" and self.match("="):
            self.emit(TT.GTE, ">=", line, col); return

        # Single-char operators & punctuation
        single = {
            "+": TT.PLUS, "-": TT.MINUS, "*": TT.STAR,
            "/": TT.SLASH, "%": TT.PERCENT,
            "<": TT.LT, ">": TT.GT, "=": TT.ASSIGN,
            "(": TT.LPAREN, ")": TT.RPAREN,
            "{": TT.LBRACE, "}": TT.RBRACE,
            "[": TT.LBRACKET, "]": TT.RBRACKET,
            ",": TT.COMMA, ":": TT.COLON,
        }
        if ch in single:
            self.emit(single[ch], ch, line, col)
            return

        # Identifiers and keywords
        if ch.isalpha() or ch == "_":
            raw = ch + self._scan_ident_chars()
            self._emit_ident_or_keyword(raw, line, col)
            return

        raise TokenizeError(f"unexpected character {ch!r}", line, col)

    def _scan_ident_chars(self) -> str:
        """Consume [a-zA-Z0-9_.] and return them."""
        buf = []
        while self.pos < len(self.src):
            c = self.src[self.pos]
            if c.isalnum() or c in ("_", "."):
                buf.append(c)
                self.advance()
            else:
                break
        return "".join(buf)

    def _emit_ident_or_keyword(self, raw: str, line: int, col: int):
        if raw == "true":
            self.emit(TT.BOOL, True, line, col)
        elif raw == "false":
            self.emit(TT.BOOL, False, line, col)
        elif raw == "nil":
            self.emit(TT.NIL, None, line, col)
        elif raw in KEYWORDS:
            self.emit(raw, raw, line, col)  # keyword token type IS the keyword string
        else:
            self.emit(TT.IDENT, raw, line, col)

    def _scan_string(self, quote: str, line: int, col: int):
        buf = []
        while self.pos < len(self.src):
            c = self.src[self.pos]
            if c == "\\":
                self.advance()
                esc = self.advance()
                mapping = {"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'"}
                buf.append(mapping.get(esc, esc))
            elif c == quote:
                self.advance()
                self.emit(TT.STRING, "".join(buf), line, col)
                return
            else:
                buf.append(self.advance())
        raise TokenizeError("unterminated string literal", line, col)

    def _scan_number(self, first: str, line: int, col: int):
        buf = [first]
        is_float = (first == ".")
        while self.pos < len(self.src):
            c = self.src[self.pos]
            if c.isdigit():
                buf.append(self.advance())
            elif c == "." and not is_float:
                is_float = True
                buf.append(self.advance())
            else:
                break
        raw = "".join(buf)
        self.emit(TT.NUMBER, float(raw) if is_float else int(raw), line, col)


# ---------------------------------------------------------------------------
# AST NODES
# ---------------------------------------------------------------------------

@dataclass
class Node:
    """Base class for all AST nodes."""
    line: int = field(default=0, compare=False)

@dataclass
class NumLit(Node):
    value: Any = field(default=None)

@dataclass
class StrLit(Node):
    value: str = field(default="")

@dataclass
class BoolLit(Node):
    value: bool = field(default=False)

@dataclass
class NilLit(Node):
    pass

@dataclass
class SigilNode(Node):
    """&name -> string value. @name / $name / ~name -> identifier-like."""
    kind: str = field(default="")
    name: str = field(default="")

@dataclass
class IdentNode(Node):
    name: str = field(default="")

@dataclass
class BinOp(Node):
    op: str = field(default="")
    left: Any = field(default=None)
    right: Any = field(default=None)

@dataclass
class UnaryOp(Node):
    op: str = field(default="")
    operand: Any = field(default=None)

@dataclass
class AssignNode(Node):
    name: str = field(default="")
    value: Any = field(default=None)
    sealed: bool = False

@dataclass
class SpellNode(Node):
    name: str = field(default="")
    params: Any = field(default_factory=list)
    body: Any = field(default_factory=list)
    cooldown: Optional[float] = None

@dataclass
class CallNode(Node):
    callee: Any = field(default=None)
    args: Any = field(default_factory=list)

@dataclass
class PipeNode(Node):
    left: Any = field(default=None)
    right: Any = field(default=None)

@dataclass
class ListLit(Node):
    elements: Any = field(default_factory=list)

@dataclass
class DictLit(Node):
    pairs: Any = field(default_factory=list)

@dataclass
class IfNode(Node):
    condition: Any = field(default=None)
    then_body: Any = field(default_factory=list)
    else_body: Optional[Any] = field(default=None)

@dataclass
class WhenNode(Node):
    condition: Any = field(default=None)
    body: Any = field(default_factory=list)

@dataclass
class InvokeNode(Node):
    name: str = field(default="")
    args: Any = field(default_factory=list)

@dataclass
class CutNode(Node):
    value: Any = field(default=None)


# ---------------------------------------------------------------------------
# PARSER
# ---------------------------------------------------------------------------

class ParseError(Exception):
    def __init__(self, msg, token: Token):
        super().__init__(f"Parse error at {token.line}:{token.col}: {msg} (got {token.type} {token.value!r})")
        self.token = token


class Parser:
    """Recursive-descent parser. Produces a list of AST Node objects."""

    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    # -- navigation --

    def peek(self, offset=0) -> Token:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]   # EOF
        return self.tokens[idx]

    def advance(self) -> Token:
        t = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return t

    def check(self, *types) -> bool:
        return self.peek().type in types

    def match(self, *types) -> Optional[Token]:
        if self.peek().type in types:
            return self.advance()
        return None

    def expect(self, ttype: str, msg: str = "") -> Token:
        t = self.peek()
        if t.type != ttype:
            raise ParseError(msg or f"expected {ttype}", t)
        return self.advance()

    # -- program --

    def parse(self) -> List[Node]:
        stmts = []
        while not self.check(TT.EOF):
            stmts.append(self.statement())
        return stmts

    # -- statements --

    def statement(self) -> Node:
        t = self.peek()

        # spell definition
        if t.type == TT.SPELL:
            return self.spell_stmt()

        # summon x = expr  (alias for assignment)
        if t.type == TT.SUMMON:
            self.advance()
            return self._parse_assignment(sealed=False)

        # seal x = expr
        if t.type == TT.SEAL:
            self.advance()
            return self._parse_assignment(sealed=True)

        # cut expr
        if t.type == TT.CUT:
            line = t.line
            self.advance()
            val = self.expression()
            return CutNode(value=val, line=line)

        # assignment: IDENT = expr  (only if next token is =)
        if t.type == TT.IDENT and self.peek(1).type == TT.ASSIGN:
            return self._parse_assignment(sealed=False)

        # sigil-based assignment: @boot = expr, $state = expr, ~signal = expr
        if t.type in (TT.SIGIL_AT, TT.SIGIL_DOLLAR, TT.SIGIL_TILDE) and self.peek(1).type == TT.ASSIGN:
            return self._parse_sigil_assignment()

        # expression statement
        return self.expression()

    def _parse_assignment(self, sealed: bool) -> AssignNode:
        t = self.expect(TT.IDENT, "expected identifier for assignment")
        self.expect(TT.ASSIGN, "expected '=' after identifier")
        val = self.expression()
        return AssignNode(name=t.value, value=val, sealed=sealed, line=t.line)

    def _parse_sigil_assignment(self) -> AssignNode:
        """@name = expr, $name = expr, ~name = expr stored as bare name."""
        t = self.advance()  # consume sigil token
        self.expect(TT.ASSIGN, "expected '='")
        val = self.expression()
        # Store using the full sigil-prefixed name as the variable name
        return AssignNode(name=t.value, value=val, sealed=False, line=t.line)

    def spell_stmt(self) -> SpellNode:
        t = self.expect(TT.SPELL, "expected 'spell'")
        name_tok = self.expect(TT.IDENT, "expected spell name")
        self.expect(TT.LPAREN, "expected '('")
        params = []
        if not self.check(TT.RPAREN):
            params.append(self.expect(TT.IDENT, "expected param name").value)
            while self.match(TT.COMMA):
                params.append(self.expect(TT.IDENT, "expected param name").value)
        self.expect(TT.RPAREN, "expected ')'")

        # Optional @cd(seconds) decorator after param list
        cooldown = None
        if self.check(TT.AT_CD):
            self.advance()   # consume @cd
            self.expect(TT.LPAREN, "expected '(' after @cd")
            num_tok = self.expect(TT.NUMBER, "expected number in @cd")
            self.expect(TT.RPAREN, "expected ')'")
            cooldown = float(num_tok.value)

        body = self.block()
        return SpellNode(name=name_tok.value, params=params, body=body,
                         cooldown=cooldown, line=t.line)

    def block(self) -> List[Node]:
        self.expect(TT.LBRACE, "expected '{'")
        stmts = []
        while not self.check(TT.RBRACE) and not self.check(TT.EOF):
            stmts.append(self.statement())
        self.expect(TT.RBRACE, "expected '}'")
        return stmts

    # -- expressions --

    def expression(self) -> Node:
        return self.pipe()

    def pipe(self) -> Node:
        left = self.compare()
        while self.check(TT.PIPE):
            self.advance()
            right = self.compare()
            left = PipeNode(left=left, right=right, line=left.line)
        return left

    def compare(self) -> Node:
        left = self.add()
        cmp_ops = {TT.LT, TT.GT, TT.LTE, TT.GTE, TT.EQ, TT.NEQ}
        while self.peek().type in cmp_ops:
            op = self.advance().type
            right = self.add()
            left = BinOp(op=op, left=left, right=right, line=left.line)
        return left

    def add(self) -> Node:
        left = self.mul()
        while self.check(TT.PLUS, TT.MINUS):
            op = self.advance().type
            right = self.mul()
            left = BinOp(op=op, left=left, right=right, line=left.line)
        return left

    def mul(self) -> Node:
        left = self.unary()
        while self.check(TT.STAR, TT.SLASH, TT.PERCENT):
            op = self.advance().type
            right = self.unary()
            left = BinOp(op=op, left=left, right=right, line=left.line)
        return left

    def unary(self) -> Node:
        if self.check(TT.MINUS):
            t = self.advance()
            return UnaryOp(op="-", operand=self.unary(), line=t.line)
        if self.check(TT.NOT):
            t = self.advance()
            return UnaryOp(op="not", operand=self.unary(), line=t.line)
        return self.call()

    def call(self) -> Node:
        node = self.primary()
        # Allow chained calls: f(a)(b)(c)
        while self.check(TT.LPAREN):
            t = self.advance()   # consume (
            args = []
            if not self.check(TT.RPAREN):
                args.append(self.expression())
                while self.match(TT.COMMA):
                    args.append(self.expression())
            self.expect(TT.RPAREN, "expected ')'")
            node = CallNode(callee=node, args=args, line=t.line)
        return node

    def primary(self) -> Node:
        t = self.peek()

        if t.type == TT.NUMBER:
            self.advance()
            return NumLit(value=t.value, line=t.line)

        if t.type == TT.STRING:
            self.advance()
            return StrLit(value=t.value, line=t.line)

        if t.type == TT.BOOL:
            self.advance()
            return BoolLit(value=t.value, line=t.line)

        if t.type == TT.NIL:
            self.advance()
            return NilLit(line=t.line)

        # Sigil tokens
        if t.type == TT.SIGIL_AT:
            self.advance()
            return SigilNode(kind="@", name=t.value[1:], line=t.line)

        if t.type == TT.SIGIL_DOLLAR:
            self.advance()
            return SigilNode(kind="$", name=t.value[1:], line=t.line)

        if t.type == TT.SIGIL_TILDE:
            self.advance()
            return SigilNode(kind="~", name=t.value[1:], line=t.line)

        if t.type == TT.SIGIL_AMP:
            # &name -> literal string of the name
            self.advance()
            return StrLit(value=t.value[1:], line=t.line)

        # Parenthesised expression
        if t.type == TT.LPAREN:
            self.advance()
            node = self.expression()
            self.expect(TT.RPAREN, "expected ')'")
            return node

        # List literal
        if t.type == TT.LBRACKET:
            return self.list_lit()

        # Dict literal -- tricky: { could also be a block.
        # We differentiate: dict starts with { STRING : or { }
        if t.type == TT.LBRACE:
            return self.dict_lit()

        # if expression
        if t.type == TT.IF:
            return self.if_expr()

        # when expression
        if t.type == TT.WHEN:
            return self.when_expr()

        # invoke expression
        if t.type == TT.INVOKE:
            return self.invoke_expr()

        # cut expression (can also appear as primary in pipe chains)
        if t.type == TT.CUT:
            self.advance()
            val = self.expression()
            return CutNode(value=val, line=t.line)

        # Identifier (including dotted: core.observe, razor.cut, etc.)
        if t.type == TT.IDENT:
            self.advance()
            return IdentNode(name=t.value, line=t.line)

        raise ParseError(f"unexpected token in expression", t)

    def list_lit(self) -> ListLit:
        t = self.expect(TT.LBRACKET)
        elements = []
        if not self.check(TT.RBRACKET):
            elements.append(self.expression())
            while self.match(TT.COMMA):
                if self.check(TT.RBRACKET):
                    break   # trailing comma
                elements.append(self.expression())
        self.expect(TT.RBRACKET, "expected ']'")
        return ListLit(elements=elements, line=t.line)

    def dict_lit(self) -> DictLit:
        t = self.expect(TT.LBRACE)
        pairs = []
        if not self.check(TT.RBRACE):
            key_tok = self.expect(TT.STRING, "expected string key in dict")
            self.expect(TT.COLON, "expected ':' in dict")
            val = self.expression()
            pairs.append((key_tok.value, val))
            while self.match(TT.COMMA):
                if self.check(TT.RBRACE):
                    break   # trailing comma
                key_tok = self.expect(TT.STRING, "expected string key in dict")
                self.expect(TT.COLON, "expected ':' in dict")
                val = self.expression()
                pairs.append((key_tok.value, val))
        self.expect(TT.RBRACE, "expected '}'")
        return DictLit(pairs=pairs, line=t.line)

    def if_expr(self) -> IfNode:
        t = self.expect(TT.IF)
        cond = self.expression()
        self.expect(TT.THEN, "expected 'then'")
        then_body = self.block()
        else_body = None
        if self.match(TT.ELSE):
            else_body = self.block()
        return IfNode(condition=cond, then_body=then_body, else_body=else_body, line=t.line)

    def when_expr(self) -> WhenNode:
        t = self.expect(TT.WHEN)
        cond = self.expression()
        body = self.block()
        return WhenNode(condition=cond, body=body, line=t.line)

    def invoke_expr(self) -> InvokeNode:
        t = self.expect(TT.INVOKE)
        name_tok = self.expect(TT.IDENT, "expected name after 'invoke'")
        self.expect(TT.LPAREN, "expected '('")
        args = []
        if not self.check(TT.RPAREN):
            args.append(self.expression())
            while self.match(TT.COMMA):
                args.append(self.expression())
        self.expect(TT.RPAREN, "expected ')'")
        return InvokeNode(name=name_tok.value, args=args, line=t.line)


# ---------------------------------------------------------------------------
# RUNTIME VALUES / EXCEPTIONS
# ---------------------------------------------------------------------------

class KulangError(Exception):
    """Runtime error in KULANG."""
    pass

class CutSignal(Exception):
    """Signal raised by 'cut' to unwind spell call stack."""
    def __init__(self, value):
        self.value = value

class SealViolation(KulangError):
    """Attempt to rebind a sealed name."""
    pass


# ---------------------------------------------------------------------------
# ENVIRONMENT
# ---------------------------------------------------------------------------

class Env:
    """Lexical scope chain. Spells close over their definition env."""

    def __init__(self, parent: Optional[Env] = None):
        self.vars: Dict[str, Any] = {}
        self.sealed: set = set()
        self.parent = parent

    def get(self, name: str) -> Any:
        if name in self.vars:
            return self.vars[name]
        if self.parent:
            return self.parent.get(name)
        raise KulangError(f"undefined variable: {name!r}")

    def set(self, name: str, value: Any, sealed: bool = False):
        # Check seal violation in the whole chain
        if self._is_sealed(name):
            raise SealViolation(f"cannot rebind sealed name: {name!r}")
        self.vars[name] = value
        if sealed:
            self.sealed.add(name)

    def _is_sealed(self, name: str) -> bool:
        if name in self.sealed:
            return True
        if self.parent:
            return self.parent._is_sealed(name)
        return False

    def assign_local(self, name: str, value: Any):
        """Assign in local scope (used for spell params)."""
        self.vars[name] = value


# ---------------------------------------------------------------------------
# SPELL (callable)
# ---------------------------------------------------------------------------

# Module-level cooldown tracker: spell_name -> last_called timestamp
_cooldown_tracker: Dict[str, float] = {}


@dataclass
class KulangSpell:
    name: str
    params: List[str]
    body: List[Node]
    closure: Env
    cooldown: Optional[float]   # seconds; None = no cooldown


# ---------------------------------------------------------------------------
# EVALUATOR
# ---------------------------------------------------------------------------

class Evaluator:
    """Tree-walking evaluator. Captures stdout internally."""

    def __init__(self, output: io.StringIO, global_env: Optional[Env] = None):
        self.output = output
        self.global_env = global_env or self._make_global_env()

    # -- output helper --

    def _print(self, *args, **kwargs):
        print(*args, file=self.output, **kwargs)

    # -- global builtins --

    def _make_global_env(self) -> Env:
        env = Env()

        # core namespace
        def core_observe(x):
            self._print(_kulang_str(x))
            return x

        def core_discern(lst, predicate):
            _check_list(lst, "core.discern")
            return [item for item in lst if _is_truthy(self._call_value(predicate, [item]))]

        def core_fold(lst, init, fn):
            _check_list(lst, "core.fold")
            acc = init
            for item in lst:
                acc = self._call_value(fn, [acc, item])
            return acc

        def core_map(lst, fn):
            _check_list(lst, "core.map")
            return [self._call_value(fn, [item]) for item in lst]

        # razor namespace
        def razor_arm(target):
            return {"armed": True, "target": target}

        def razor_cut_fn(target, reason=""):
            return {"cut": True, "target": target, "reason": reason}

        def razor_test(x):
            if isinstance(x, dict):
                return bool(x.get("armed", False))
            return False

        # ritual namespace
        def ritual_boot(name):
            freeze = os.environ.get("KULANG_FREEZE_TIME")
            if freeze:
                ts = freeze
            else:
                # Use timezone-aware UTC (Python 3.11+ compatible)
                ts = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
            return {"name": name, "started_at": ts}

        def ritual_seal(r, proof):
            freeze = os.environ.get("KULANG_FREEZE_TIME")
            if freeze:
                ts = freeze
            else:
                ts = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
            result = dict(r)
            result["sealed"] = True
            result["proof"] = proof
            result["ended_at"] = ts
            return result

        # lore namespace
        def lore_fork(faction):
            return {"faction": faction, "branch": faction + "/main"}

        # crew namespace
        def crew_call(name):
            return f"crew member {name} is on standby"

        def crew_combo(members):
            _check_list(members, "crew.combo")
            joined = " + ".join(str(m) for m in members)
            return joined + " = COMBO"

        # glyph namespace
        VALID_SHAPES = {"baihu", "circle", "square", "cross", "tiger-eye"}
        def glyph_draw(shape, color):
            payload = json.dumps({"glyph": shape, "color": color})
            self._print(payload)
            return None

        # stdlib builtins
        def builtin_len(x):
            if isinstance(x, (list, dict, str)):
                return len(x)
            raise KulangError(f"len() expects list/dict/str, got {type(x).__name__}")

        def builtin_range(*args):
            if len(args) == 1:
                return list(range(int(args[0])))
            elif len(args) == 2:
                return list(range(int(args[0]), int(args[1])))
            raise KulangError("range() takes 1 or 2 arguments")

        def builtin_str(x):
            return _kulang_str(x)

        def builtin_num(x):
            try:
                if isinstance(x, str):
                    return int(x) if "." not in x else float(x)
                return float(x)
            except (ValueError, TypeError):
                raise KulangError(f"num() cannot convert {x!r}")

        def builtin_bool(x):
            return _is_truthy(x)

        # Register everything into env
        ns = {
            "core.observe":  core_observe,
            "core.discern":  core_discern,
            "core.fold":     core_fold,
            "core.map":      core_map,
            "razor.arm":     razor_arm,
            "razor.cut":     razor_cut_fn,
            "razor.test":    razor_test,
            "ritual.boot":   ritual_boot,
            "ritual.seal":   ritual_seal,
            "lore.fork":     lore_fork,
            "crew.call":     crew_call,
            "crew.combo":    crew_combo,
            "glyph.draw":    glyph_draw,
            "len":           builtin_len,
            "range":         builtin_range,
            "str":           builtin_str,
            "num":           builtin_num,
            "bool":          builtin_bool,
        }
        for k, v in ns.items():
            env.vars[k] = v

        return env

    # -- eval dispatch --

    def eval(self, node: Node, env: Env) -> Any:
        t = type(node)

        if t is NumLit:
            return node.value

        if t is StrLit:
            return node.value

        if t is BoolLit:
            return node.value

        if t is NilLit:
            return None

        if t is SigilNode:
            return self._eval_sigil(node, env)

        if t is IdentNode:
            return env.get(node.name)

        if t is BinOp:
            return self._eval_binop(node, env)

        if t is UnaryOp:
            return self._eval_unary(node, env)

        if t is AssignNode:
            return self._eval_assign(node, env)

        if t is SpellNode:
            return self._eval_spell_def(node, env)

        if t is CallNode:
            return self._eval_call(node, env)

        if t is PipeNode:
            return self._eval_pipe(node, env)

        if t is ListLit:
            return [self.eval(e, env) for e in node.elements]

        if t is DictLit:
            return {k: self.eval(v, env) for k, v in node.pairs}

        if t is IfNode:
            return self._eval_if(node, env)

        if t is WhenNode:
            return self._eval_when(node, env)

        if t is InvokeNode:
            return self._eval_invoke(node, env)

        if t is CutNode:
            val = self.eval(node.value, env)
            raise CutSignal(val)

        raise KulangError(f"unknown AST node: {t}")

    # -- eval helpers --

    def _eval_sigil(self, node: SigilNode, env: Env) -> Any:
        """Sigil nodes.
        & -> literal string (already handled in Parser as StrLit)
        @, $, ~ -> look up the sigil-prefixed name in env,
                   or fall back to bare name lookup.
        """
        full = node.kind + node.name
        try:
            return env.get(full)
        except KulangError:
            # try bare name (common case: @boot used as variable bound with @boot =)
            return env.get(node.name)

    def _eval_binop(self, node: BinOp, env: Env) -> Any:
        left = self.eval(node.left, env)
        right = self.eval(node.right, env)
        op = node.op
        if op == TT.PLUS:
            if isinstance(left, str) or isinstance(right, str):
                return _kulang_str(left) + _kulang_str(right)
            return left + right
        if op == TT.MINUS:  return left - right
        if op == TT.STAR:   return left * right
        if op == TT.SLASH:
            if right == 0:
                raise KulangError("division by zero")
            return left / right
        if op == TT.PERCENT: return left % right
        if op == TT.EQ:  return left == right
        if op == TT.NEQ: return left != right
        if op == TT.LT:  return left < right
        if op == TT.GT:  return left > right
        if op == TT.LTE: return left <= right
        if op == TT.GTE: return left >= right
        raise KulangError(f"unknown operator: {op}")

    def _eval_unary(self, node: UnaryOp, env: Env) -> Any:
        val = self.eval(node.operand, env)
        if node.op == "-":
            return -val
        if node.op == "not":
            return not _is_truthy(val)
        raise KulangError(f"unknown unary op: {node.op}")

    def _eval_assign(self, node: AssignNode, env: Env) -> Any:
        val = self.eval(node.value, env)
        # Assign in the *global* env when at top level (no enclosing spell scope)
        env.set(node.name, val, sealed=node.sealed)
        return val

    def _eval_spell_def(self, node: SpellNode, env: Env) -> Any:
        spell = KulangSpell(
            name=node.name,
            params=node.params,
            body=node.body,
            closure=env,
            cooldown=node.cooldown,
        )
        env.set(node.name, spell)
        return spell

    def _eval_call(self, node: CallNode, env: Env) -> Any:
        callee = self.eval(node.callee, env)
        args = [self.eval(a, env) for a in node.args]
        return self._call_value(callee, args)

    def _call_value(self, callee: Any, args: List[Any]) -> Any:
        """Invoke a callable value (builtin fn or KulangSpell)."""
        if callable(callee):
            try:
                return callee(*args)
            except KulangError:
                raise
            except TypeError as e:
                raise KulangError(f"call error: {e}")

        if isinstance(callee, KulangSpell):
            return self._call_spell(callee, args)

        raise KulangError(f"not callable: {_kulang_str(callee)!r}")

    def _call_spell(self, spell: KulangSpell, args: List[Any]) -> Any:
        # Cooldown check
        if spell.cooldown is not None:
            now = time.time()
            last = _cooldown_tracker.get(spell.name, 0)
            if now - last < spell.cooldown:
                self._print(f"// cooldown: {spell.name} is cooling down")
                return None
            _cooldown_tracker[spell.name] = now

        # Arity check
        if len(args) != len(spell.params):
            raise KulangError(
                f"spell {spell.name!r} expects {len(spell.params)} args, got {len(args)}"
            )

        # Create child env from spell's closure
        local_env = Env(parent=spell.closure)
        for param, val in zip(spell.params, args):
            local_env.assign_local(param, val)

        # Execute body
        result = None
        try:
            for stmt in spell.body:
                result = self.eval(stmt, local_env)
        except CutSignal as cs:
            return cs.value

        return result

    def _eval_pipe(self, node: PipeNode, env: Env) -> Any:
        """
        x |> f         =>  f(x)
        x |> f(y, z)   =>  f(x, y, z)   -- x prepended as first arg
        """
        left_val = self.eval(node.left, env)

        right = node.right
        if isinstance(right, CallNode):
            # f(y, z) -- evaluate callee and extra args, then prepend left_val
            callee = self.eval(right.callee, env)
            extra_args = [self.eval(a, env) for a in right.args]
            return self._call_value(callee, [left_val] + extra_args)
        else:
            # bare identifier / expression -- call with left_val as sole arg
            callee = self.eval(right, env)
            return self._call_value(callee, [left_val])

    def _eval_if(self, node: IfNode, env: Env) -> Any:
        cond = self.eval(node.condition, env)
        if _is_truthy(cond):
            return self._exec_block(node.then_body, env)
        elif node.else_body is not None:
            return self._exec_block(node.else_body, env)
        return None

    def _eval_when(self, node: WhenNode, env: Env) -> Any:
        cond = self.eval(node.condition, env)
        if _is_truthy(cond):
            return self._exec_block(node.body, env)
        return None

    def _eval_invoke(self, node: InvokeNode, env: Env) -> Any:
        callee = env.get(node.name)
        args = [self.eval(a, env) for a in node.args]
        return self._call_value(callee, args)

    def _exec_block(self, stmts: List[Node], parent_env: Env) -> Any:
        """Execute a block of statements in a new child scope."""
        local = Env(parent=parent_env)
        result = None
        for stmt in stmts:
            result = self.eval(stmt, local)
        return result

    # -- top-level runner --

    def run(self, stmts: List[Node]) -> None:
        """Execute a list of top-level statements."""
        for stmt in stmts:
            self.eval(stmt, self.global_env)


# ---------------------------------------------------------------------------
# UTILITY FUNCTIONS
# ---------------------------------------------------------------------------

def _is_truthy(val: Any) -> bool:
    if val is None:
        return False
    if val is False:
        return False
    if isinstance(val, (int, float)) and val == 0:
        return False
    if isinstance(val, (list, dict, str)) and len(val) == 0:
        return False
    return True


def _kulang_str(val: Any) -> str:
    """Human-friendly string representation of a KULANG value."""
    if val is None:
        return "nil"
    if val is True:
        return "true"
    if val is False:
        return "false"
    if isinstance(val, dict):
        inner = ", ".join(f"{k}: {_kulang_str(v)}" for k, v in val.items())
        return "{" + inner + "}"
    if isinstance(val, list):
        return "[" + ", ".join(_kulang_str(i) for i in val) + "]"
    if isinstance(val, float) and val == int(val):
        return str(int(val))
    return str(val)


def _check_list(val: Any, ctx: str):
    if not isinstance(val, list):
        raise KulangError(f"{ctx}: expected list, got {type(val).__name__}")


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def run_source(src: str, global_env: Optional[Env] = None) -> str:
    """
    Lex, parse and evaluate KULANG source.
    Returns captured stdout as a string.
    Raises KulangError / ParseError / TokenizeError on failure.
    """
    buf = io.StringIO()
    tokens = Tokenizer(src).tokenize()
    ast = Parser(tokens).parse()
    ev = Evaluator(buf, global_env=global_env)
    ev.run(ast)
    return buf.getvalue()


def run_source_safe(src: str) -> str:
    """
    Like run_source but catches all errors and formats them as // razor.cut(...) lines.
    Used in REPL and for error-resilient script execution.
    """
    try:
        return run_source(src)
    except TokenizeError as e:
        return f"// razor.cut(tokenize: {e})\n"
    except ParseError as e:
        return f"// razor.cut(parse: {e})\n"
    except SealViolation as e:
        return f"// razor.cut(seal: {e})\n"
    except KulangError as e:
        return f"// razor.cut({e})\n"
    except CutSignal as cs:
        return f"// razor.cut(unhandled cut: {_kulang_str(cs.value)})\n"


# ---------------------------------------------------------------------------
# REPL
# ---------------------------------------------------------------------------

def repl():
    """Interactive REPL. Accumulates a persistent global env across lines."""
    print("KULANG REPL -- RAZOR KU // type 'quit' or Ctrl-C to exit")
    print("=" * 55)

    buf = io.StringIO()
    ev = Evaluator(buf)

    while True:
        try:
            line = input("ku> ")
        except (EOFError, KeyboardInterrupt):
            print("\n// razored out. farewell.")
            break

        if line.strip() in ("quit", "exit"):
            print("// razored out. farewell.")
            break

        if not line.strip():
            continue

        buf.truncate(0)
        buf.seek(0)

        try:
            tokens = Tokenizer(line).tokenize()
            ast = Parser(tokens).parse()
            for stmt in ast:
                val = ev.eval(stmt, ev.global_env)
            out = buf.getvalue()
            if out:
                print(out, end="")
            elif val is not None:
                print(_kulang_str(val))
        except TokenizeError as e:
            print(f"// razor.cut(tokenize: {e})")
        except ParseError as e:
            print(f"// razor.cut(parse: {e})")
        except SealViolation as e:
            print(f"// razor.cut(seal: {e})")
        except KulangError as e:
            print(f"// razor.cut({e})")
        except CutSignal as cs:
            print(f"=> {_kulang_str(cs.value)}")


# ---------------------------------------------------------------------------
# CLI ENTRYPOINT
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) == 1:
        repl()
        return

    filepath = sys.argv[1]
    try:
        with open(filepath, "r", encoding="ascii") as fh:
            src = fh.read()
    except FileNotFoundError:
        print(f"// razor.cut(file not found: {filepath!r})")
        sys.exit(1)
    except UnicodeDecodeError as e:
        print(f"// razor.cut(non-ASCII source: {e})")
        sys.exit(1)

    try:
        tokens = Tokenizer(src).tokenize()
        ast = Parser(tokens).parse()
        buf = io.StringIO()
        ev = Evaluator(buf)
        ev.run(ast)
        output = buf.getvalue()
        if output:
            print(output, end="")
    except TokenizeError as e:
        print(f"// razor.cut(tokenize: {e})")
        sys.exit(1)
    except ParseError as e:
        print(f"// razor.cut(parse: {e})")
        sys.exit(1)
    except SealViolation as e:
        print(f"// razor.cut(seal: {e})")
        sys.exit(1)
    except KulangError as e:
        print(f"// razor.cut({e})")
        sys.exit(1)
    except CutSignal as cs:
        # top-level cut: print the value
        print(_kulang_str(cs.value))


if __name__ == "__main__":
    main()
