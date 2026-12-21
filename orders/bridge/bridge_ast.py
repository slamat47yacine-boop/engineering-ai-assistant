from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

Span = Tuple[int, int]

@dataclass
class Header:
    tracks: List[str]
    mode: str
    span: Span = (1, 1)

@dataclass
class Component:
    kind: str
    id: str
    items: List[Any] = field(default_factory=list)
    body: List[Any] = field(default_factory=list)
    span: Span = (1, 1)

@dataclass
class Interact:
    target: str
    event: Optional[str]
    raw_chain: str
    span: Span = (1, 1)

@dataclass
class Page:
    name: str
    props: Dict[str, Any] = field(default_factory=dict)
    statements: List[Any] = field(default_factory=list)
    span: Span = (1, 1)

@dataclass
class Template:
    num: int
    name: str
    extends: Optional[int] = None
    lines: List[str] = field(default_factory=list)
    span: Span = (1, 1)

@dataclass
class Block:
    kind: str
    name: str = ""
    props: Dict[str, Any] = field(default_factory=dict)
    lines: List[str] = field(default_factory=list)
    span: Span = (1, 1)

@dataclass
class Script:
    header: Optional[Header] = None
    project: Optional[str] = None
    out: Optional[str] = None
    stack: List[str] = field(default_factory=list)
    port: int = 8000
    default_tpl: Optional[int] = None
    templates: List[Template] = field(default_factory=list)
    db: Optional[Block] = None
    engs: List[Block] = field(default_factory=list)
    nns: List[Block] = field(default_factory=list)
    shared: List[Any] = field(default_factory=list)
    pages: List[Page] = field(default_factory=list)
    states: List[str] = field(default_factory=list)
    interacts: List[Interact] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
