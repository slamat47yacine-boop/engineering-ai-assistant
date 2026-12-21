from __future__ import annotations
from dataclasses import dataclass
from typing import List

KEYWORDS = {
    "project", "out", "stack", "port", "use", "template", "extends", "page",
    "shared", "define", "table", "col", "seed", "row", "gen", "end", "state",
    "global", "interact", "on", "with", "then", "else", "if", "do", "fn",
    "body", "impl", "builtin", "expose", "as", "API", "param", "example",
    "model", "layer", "data", "train", "export", "nav", "opt", "action", "in",
    "theme", "goto", "open", "close", "toast", "alert", "confirm", "refresh",
    "filter", "set", "reset", "show", "hide", "focus", "csv", "back", "lang",
    "unique", "index", "check", "mode", "color", "font", "radius", "space",
    "shadow", "border", "layout", "chart", "hover", "and", "or", "not",
    "contains", "true", "false", "all",
}

@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    line: int
    col: int

class LexError(Exception):
    def __init__(self, code: str, line: int, col: int, msg: str):
        super().__init__(f"{code}  {line}:{col}  {msg}")
        self.code = code
        self.line = line
        self.col = col
        self.msg = msg

def tokenize(source: str) -> List[Token]:
    tokens: List[Token] = []
    i, n = 0, len(source)
    line, col = 1, 1
    paren_depth = 0
    bracket_depth = 0

    def advance(count: int = 1):
        nonlocal i, line, col
        for _ in range(count):
            if i < n:
                if source[i] == "\n":
                    line += 1
                    col = 1
                else:
                    col += 1
                i += 1

    while i < n:
        ch = source[i]

        # Skip spaces and tabs
        if ch in (" ", "\t", "\r"):
            advance()
            continue

        # Comments
        if ch == "#":
            while i < n and source[i] != "\n":
                advance()
            continue

        # Newline (with continuation rules)
        if ch == "\n":
            prev_kind = tokens[-1].kind if tokens else None
            prev_text = tokens[-1].text if tokens else ""
            if paren_depth == 0 and bracket_depth == 0:
                if prev_text not in (",", "then") and prev_kind not in (None, "NL"):
                    tokens.append(Token("NL", "\\n", line, col))
            advance()
            continue

        # Header: /code
        if ch == "/" and source.startswith("/code", i):
            sline, scol = line, col
            advance(5)
            tokens.append(Token("HEADER", "/code", sline, scol))
            continue

        # Raw block: """..."""
        if source.startswith('"""', i):
            sline, scol = line, col
            advance(3)
            start = i
            end = source.find('"""', i)
            if end == -1:
                raise LexError("E-SYNTAX", sline, scol, "unterminated raw block '\"\"\"'")
            content = source[start:end]
            for _ in range(len(content)):
                advance()
            advance(3)
            tokens.append(Token("RAWBLOCK", content, sline, scol))
            continue

        # String literal
        if ch == '"':
            sline, scol = line, col
            advance()
            buf = []
            while i < n and source[i] != '"':
                if source[i] == "\\" and i + 1 < n:
                    nxt = source[i + 1]
                    buf.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, nxt))
                    advance(2)
                else:
                    buf.append(source[i])
                    advance()
            if i >= n:
                raise LexError("E-SYNTAX", sline, scol, "unterminated string literal")
            advance()
            tokens.append(Token("STRING", "".join(buf), sline, scol))
            continue

        # IDREF: {ident}
        if ch == "{":
            sline, scol = line, col
            advance()
            start = i
            while i < n and (source[i].isalnum() or source[i] in "_-"):
                advance()
            if i >= n or source[i] != "}":
                raise LexError("E-SYNTAX", sline, scol, "unclosed '{id}' reference")
            ident = source[start:i]
            advance()
            tokens.append(Token("IDREF", ident, sline, scol))
            continue

        # VAR: $ident
        if ch == "$":
            sline, scol = line, col
            advance()
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                advance()
            ident = source[start:i]
            if not ident:
                raise LexError("E-SYNTAX", sline, scol, "expected variable name after '$'")
            tokens.append(Token("VAR", ident, sline, scol))
            continue

        # HEX color: #abc / #aabbcc / #aabbccdd
        if ch == "#" and i + 1 < n and source[i + 1] in "0123456789abcdefABCDEF":
            sline, scol = line, col
            advance()
            start = i
            while i < n and source[i] in "0123456789abcdefABCDEF":
                advance()
            hx = source[start:i]
            if len(hx) in (3, 6, 8):
                tokens.append(Token("HEX", "#" + hx, sline, scol))
                continue
            raise LexError("E-SYNTAX", sline, scol, f"invalid hex color '#{hx}'")

        # Number or Duration
        if ch.isdigit() or (ch == "-" and i + 1 < n and source[i + 1].isdigit()):
            sline, scol = line, col
            start = i
            if ch == "-":
                advance()
            while i < n and source[i].isdigit():
                advance()
            if i < n and source[i] == "." and i + 1 < n and source[i + 1].isdigit():
                advance()
                while i < n and source[i].isdigit():
                    advance()
            num = source[start:i]
            # Check duration suffix
            if source.startswith("ms", i):
                advance(2)
                tokens.append(Token("DURATION", num + "ms", sline, scol))
            elif i < n and source[i] in ("s", "m", "h", "d") and (i + 1 >= n or not source[i + 1].isalnum()):
                unit = source[i]
                advance()
                tokens.append(Token("DURATION", num + unit, sline, scol))
            else:
                tokens.append(Token("NUMBER", num, sline, scol))
            continue

        # Two-char operators
        if source[i:i+2] in ("->", "==", "!=", "<=", ">="):
            sline, scol = line, col
            op = source[i:i+2]
            advance(2)
            tokens.append(Token("PUNCT", op, sline, scol))
            continue

        # Single-char punctuation
        if ch in "=,:.;+@()[]<>/~*":
            sline, scol = line, col
            if ch == "(":
                paren_depth += 1
            elif ch == ")":
                paren_depth = max(0, paren_depth - 1)
            elif ch == "[":
                bracket_depth += 1
            elif ch == "]":
                bracket_depth = max(0, bracket_depth - 1)
            advance()
            tokens.append(Token("PUNCT", ch, sline, scol))
            continue

        # Identifiers / Keywords
        if ch.isalpha() or ch == "_":
            sline, scol = line, col
            start = i
            while i < n and (source[i].isalnum() or source[i] in "_-"):
                advance()
            word = source[start:i]
            kind = "KEYWORD" if word in KEYWORDS else "IDENT"
            tokens.append(Token(kind, word, sline, scol))
            continue

        raise LexError("E-SYNTAX", line, col, f"unexpected character {ch!r}")

    if tokens and tokens[-1].kind != "NL":
        tokens.append(Token("NL", "\\n", line, col))
    tokens.append(Token("EOF", "", line, col))
    return tokens
