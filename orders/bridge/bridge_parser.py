from __future__ import annotations
from typing import List
from .bridge_lexer import Token, tokenize, LexError
from .bridge_ast import Script, Header, Page, Template, Block, Component, Interact

VALID_TRACKS = {"web", "app", "eng", "nn"}
VALID_MODES = {"dev", "prod", "test"}

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.script = Script()

    def peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def advance(self) -> Token:
        tok = self.peek()
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def skip_nl(self):
        while self.peek().kind == "NL":
            self.advance()

    def consume_line_text(self) -> str:
        parts = []
        while self.peek().kind not in ("NL", "EOF"):
            parts.append(self.advance().text)
        self.skip_nl()
        return " ".join(parts)

    def parse(self) -> Script:
        self.skip_nl()
        if self.peek().kind != "HEADER":
            t = self.peek()
            self.script.errors.append(f"E-TARGET  {t.line}:{t.col}  script must start with '/code <track> <mode>'")
            return self.script

        self.parse_header()
        while self.peek().kind != "EOF":
            self.skip_nl()
            tok = self.peek()
            if tok.kind == "EOF":
                break
            if tok.text == "project":
                self.advance()
                if self.peek().kind == "STRING":
                    self.script.project = self.advance().text
                else:
                    self.script.errors.append(f"E-SYNTAX  {tok.line}:{tok.col}  expected project name string")
                self.consume_line_text()
            elif tok.text == "out":
                self.advance()
                self.script.out = self.consume_line_text()
            elif tok.text == "stack":
                self.advance()
                items = [p.strip() for p in self.consume_line_text().replace(",", " ").split() if p.strip()]
                self.script.stack.extend(items)
            elif tok.text == "port":
                self.advance()
                p = self.advance()
                try:
                    self.script.port = int(p.text)
                except ValueError:
                    self.script.errors.append(f"E-TYPE  {p.line}:{p.col}  port must be an integer")
                self.consume_line_text()
            elif tok.text == "use":
                self.advance()
                if self.peek().text == "template":
                    self.advance()
                    tnum = self.advance()
                    if tnum.kind == "NUMBER":
                        self.script.default_tpl = int(tnum.text)
                self.consume_line_text()
            elif tok.text == "state":
                self.script.states.append(self.consume_line_text())
            elif tok.text == "template":
                self.script.templates.append(self.parse_template())
            elif tok.text == "define":
                self.parse_define()
            elif tok.text == "shared":
                self.script.shared.extend(self.parse_nested_block("shared"))
            elif tok.text == "page":
                self.script.pages.append(self.parse_page())
            elif tok.text == "interact":
                self.script.interacts.append(self.parse_interact())
            else:
                self.script.errors.append(f"E-SYNTAX  {tok.line}:{tok.col}  unexpected token '{tok.text}'")
                self.consume_line_text()

        return self.script

    def parse_header(self):
        htok = self.advance()
        tracks: List[str] = []
        mode = ""
        while self.peek().kind not in ("NL", "EOF"):
            t = self.advance()
            if t.text == "+":
                continue
            if t.text in VALID_MODES and not mode:
                mode = t.text
            elif t.text in VALID_TRACKS:
                tracks.append(t.text)
            else:
                self.script.errors.append(f"E-TARGET  {t.line}:{t.col}  unknown track or mode '{t.text}'")
        if not tracks or not mode:
            self.script.errors.append(f"E-TARGET  {htok.line}:{htok.col}  header must specify track and mode")
        self.script.header = Header(tracks=tracks, mode=mode, span=(htok.line, htok.col))
        self.skip_nl()

    def parse_template(self) -> Template:
        tok = self.advance()  # 'template'
        num_tok = self.advance()
        num = int(num_tok.text) if num_tok.kind == "NUMBER" else 0
        name = self.advance().text if self.peek().kind == "STRING" else ""
        extends = None
        if self.peek().text == "extends":
            self.advance()
            etok = self.advance()
            extends = int(etok.text) if etok.kind == "NUMBER" else None
        self.consume_line_text()
        lines = self.parse_block_lines("template")
        return Template(num=num, name=name, extends=extends, lines=lines, span=(tok.line, tok.col))

    def parse_define(self):
        tok = self.advance()  # 'define'
        kind = self.peek().text
        if kind == "DB":
            self.advance()
            self.consume_line_text()
            lines = self.parse_nested_block("DB")
            self.script.db = Block(kind="DB", lines=lines, span=(tok.line, tok.col))
        elif kind in ("eng", "nn"):
            self.advance()
            name = self.advance().text if self.peek().kind == "IDREF" else ""
            header_rest = self.consume_line_text()
            lines = self.parse_nested_block(kind)
            blk = Block(kind=kind, name=name, props={"header": header_rest}, lines=lines, span=(tok.line, tok.col))
            if kind == "eng":
                self.script.engs.append(blk)
            else:
                self.script.nns.append(blk)
        else:
            self.consume_line_text()

    def parse_page(self) -> Page:
        tok = self.advance()  # 'page'
        name = self.advance().text
        header_rest = self.consume_line_text()
        stmts = self.parse_nested_block("page")
        return Page(name=name, props={"header": header_rest}, statements=stmts, span=(tok.line, tok.col))

    def parse_interact(self) -> Interact:
        tok = self.advance()  # 'interact'
        target = self.advance().text
        event = None
        if self.peek().text == "on":
            self.advance()
            event = self.advance().text
        if self.peek().text == "with":
            self.advance()
        raw = self.consume_line_text()
        return Interact(target=target, event=event, raw_chain=raw, span=(tok.line, tok.col))

    def parse_block_lines(self, label: str) -> List[str]:
        self.skip_nl()
        lines: List[str] = []
        while self.peek().kind != "EOF":
            if self.peek().text == "end":
                self.advance()
                self.skip_nl()
                return lines
            lines.append(self.consume_line_text())
        self.script.errors.append(f"E-SYNTAX  EOF  missing 'end' for {label} block")
        return lines

    def parse_nested_block(self, label: str) -> List[str]:
        depth = 1
        lines: List[str] = []
        while self.peek().kind != "EOF":
            self.skip_nl()
            if self.peek().kind == "EOF":
                break
            line_toks: List[Token] = []
            while self.peek().kind not in ("NL", "EOF"):
                line_toks.append(self.advance())
            self.skip_nl()
            if not line_toks:
                continue
            first = line_toks[0].text
            last = line_toks[-1].text
            if first == "end":
                depth -= 1
                if depth == 0:
                    return lines
            elif first in ("table", "seed", "fn", "model", "residual") or (first == "define" and last == ":"):
                depth += 1
            lines.append(" ".join(t.text for t in line_toks))
        self.script.errors.append(f"E-SYNTAX  EOF  missing 'end' for {label} block")
        return lines

def parse_source(source: str) -> Script:
    try:
        tokens = tokenize(source)
    except LexError as e:
        s = Script()
        s.errors.append(str(e))
        return s
    return Parser(tokens).parse()
