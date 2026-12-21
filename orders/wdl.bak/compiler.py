import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from orders.wdl.colors import resolve_color

SPACING_SCALE = {1: 4, 2: 8, 3: 16, 4: 24, 5: 32, 6: 48}
TEXT_SCALE = {1: "12px", 2: "14px", 3: "16px", 4: "32px", 5: "160px", 6: "clamp(16px, 8vw, 120px)"}
RADIUS_SCALE = {1: "4px", 2: "8px", 3: "12px", 4: "16px", 5: "24px", 6: "50%"}
WEIGHT_MAP = {"n": "400", "m": "500", "b": "700"}

COMPONENT_TAGS = {
    "BT": "button", "TX": "p", "SH": "div", "CD": "div",
    "IN": "input", "IM": "img", "LN": "hr", "AV": "img",
    "BG": "span", "MD": "div", "BX": "div", "RW": "div",
    "CO": "div", "GD": "div", "SC": "section", "NV": "nav",
}

def _level_or_px(val: str, scale: dict) -> str:
    val = val.strip()
    if val.endswith(("px", "%", "vh", "vw", "rem", "em")):
        return val
    if val.isdigit():
        n = int(val)
        if 1 <= n <= 6 and n in scale:
            v = scale[n]
            return f"{v}px" if isinstance(v, int) else v
        return f"{n}px"
    return val

@dataclass
class Element:
    code: str
    variant: str = "1"
    name: Optional[str] = None
    content: Optional[str] = None
    slots_raw: str = ""
    link: Optional[str] = None
    event: Optional[str] = None
    loop_count: int = 1
    loop_layout: Optional[str] = None
    children: List["Element"] = field(default_factory=list)
    styles: Dict[str, str] = field(default_factory=dict)
    hover_styles: Dict[str, str] = field(default_factory=dict)

def _apply_defaults(el: Element):
    if el.code == "BT":
        el.styles.update({
            "height": "40px", "padding": "0 16px", "background": "#1f2937",
            "color": "#ffffff", "border-radius": "8px", "border": "none",
            "cursor": "pointer", "display": "inline-flex", "align-items": "center",
            "justify-content": "center", "text-decoration": "none", "transition": "background 150ms",
        })
        el.hover_styles["background"] = "#111827"
    elif el.code == "IN":
        el.styles.update({
            "height": "40px", "padding": "0 12px", "background": "#ffffff",
            "color": "#0f172a", "border": "1px solid #cbd5e1", "border-radius": "8px",
            "font-size": "14px", "width": "100%", "outline": "none",
        })
    elif el.code == "MD":
        el.styles.update({
            "background": "#ffffff", "border": "1px solid #e2e8f0", "border-radius": "12px",
            "padding": "24px", "display": "flex", "flex-direction": "column", "gap": "12px",
            "min-width": "320px", "max-width": "90vw", "box-shadow": "0 20px 25px -5px rgba(0,0,0,0.2)",
        })
    elif el.code in ("RW", "NV"):
        el.styles.update({"display": "flex", "flex-direction": "row", "gap": "16px", "align-items": "center", "justify-content": "space-between"})
    elif el.code == "CO":
        el.styles.update({"display": "flex", "flex-direction": "column", "gap": "16px"})
    elif el.code == "GD":
        el.styles.update({"display": "grid", "gap": "16px"})
    elif el.code == "CD":
        el.styles.update({"background": "#ffffff", "border": "1px solid #e2e8f0", "border-radius": "12px", "padding": "16px", "display": "flex", "flex-direction": "column", "gap": "12px"})
    elif el.code == "SH":
        el.styles.update({"width": "72px", "height": "72px", "background": "#1f2937", "display": "flex", "align-items": "center", "justify-content": "center"})
        if el.variant == "3":
            el.styles["border-radius"] = "50%"
        elif el.variant == "11":
            el.styles["border-radius"] = "9999px"

def _parse_position(pos: str, styles: Dict[str, str]):
    if not pos.strip():
        return
    m = re.fullmatch(r"([lcr])?([umd])?(\d+)?", pos)
    if not m:
        return
    h, v, off = m.groups()
    styles["position"] = "absolute"
    if pos in ("c", "cm"):
        styles.update({"left": "50%", "top": "50%", "transform": "translate(-50%, -50%)"})
        return
    if h == "c":
        styles["left"] = "50%"
        styles["transform"] = "translateX(-50%)"
    elif h == "l":
        styles["left"] = f"{off}%" if off else "0"
    elif h == "r":
        styles["right"] = f"{off}%" if off else "0"
    if v == "u":
        styles["top"] = f"{off}%" if off else "0"
    elif v == "d":
        styles["bottom"] = f"{off}%" if off else "0"
    elif v == "m" and "top" not in styles:
        styles["top"] = "50%"

def _parse_slots(el: Element):
    if not el.slots_raw.strip():
        return
    parts = [p.strip() for p in el.slots_raw.split(",")]
    positional = parts[:3]
    extras_tokens = []
    for p in parts[3:]:
        extras_tokens.extend(p.split())

    if len(positional) >= 1 and positional[0] and "=" not in positional[0]:
        css, target, blur = resolve_color(positional[0])
        if css:
            if target == "B": el.styles["border-color"] = css
            elif target == "T": el.styles["color"] = css
            elif target == "H": el.hover_styles["background"] = css
            elif el.code == "TX": el.styles["color"] = css
            else: el.styles["background"] = css
        if blur:
            el.styles["backdrop-filter"] = f"blur({blur}px)"

    if len(positional) >= 2 and positional[1].isdigit():
        sz = int(positional[1])
        if el.code in ("BT", "IN"):
            el.styles["height"] = {1: "32px", 2: "40px", 3: "48px", 4: "56px"}.get(sz, "40px")
        elif el.code == "SH":
            px = {1: "48px", 2: "72px", 3: "96px", 4: "144px"}.get(sz, "72px")
            el.styles["width"] = px
            el.styles["height"] = px

    if len(positional) >= 3 and positional[2] and "=" not in positional[2]:
        _parse_position(positional[2], el.styles)

    for tok in extras_tokens:
        if "=" in tok:
            k, v = tok.split("=", 1)
            if k == "tc":
                css, _, _ = resolve_color(v)
                el.styles["color"] = css or v
            elif k == "ts": el.styles["font-size"] = _level_or_px(v, TEXT_SCALE)
            elif k == "tw": el.styles["font-weight"] = WEIGHT_MAP.get(v, v)
            elif k == "w": el.styles["width"] = _level_or_px(v, {})
            elif k == "h": el.styles["height"] = _level_or_px(v, {})
            elif k == "g": el.styles["gap"] = _level_or_px(v, SPACING_SCALE)
            elif k == "pad": el.styles["padding"] = _level_or_px(v, SPACING_SCALE)
            elif k == "bw":
                el.styles["border-width"] = _level_or_px(v, {})
                el.styles.setdefault("border-style", "solid")
            elif k in ("e", "rd"):
                r_val = v.split(":", 1)[1] if ":" in v else v
                el.styles["border-radius"] = _level_or_px(r_val, RADIUS_SCALE)
        else:
            css, target, _ = resolve_color(tok)
            if css:
                if target == "T": el.styles["color"] = css
                elif target == "B":
                    el.styles["border-color"] = css
                    el.styles.setdefault("border-style", "solid")
                    el.styles.setdefault("border-width", "1px")
                elif target == "H": el.hover_styles["background"] = css

def _event_to_js(event: Optional[str]) -> str:
    if not event:
        return ""
    action, _, arg = event.partition(":")
    action = action.strip()
    arg = arg.strip().replace("'", "\\'")
    if action == "open":
        return f" onclick=\"document.getElementById('{arg}').style.display='flex'\""
    if action == "close":
        return f" onclick=\"document.getElementById('{arg}').style.display='none'\""
    if action == "alert":
        return f" onclick=\"alert('{arg}')\""
    return ""

def parse_elements(source: str) -> List[Element]:
    elements: List[Element] = []
    stack: List[Element] = []

    for raw_line in source.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("//"):
            continue
        if line == "]":
            if stack:
                stack.pop()
            continue

        opens_block = line.endswith("[")
        if opens_block:
            line = line[:-1].strip()

        m = re.match(
            r"^([A-Z]{2})(\d+)?"
            r"(?:#([a-zA-Z0-9_-]+))?"
            r"(?:\*(\d+)(h|v|g\d+)?)?"
            r'(?:="([^"]*)")?'
            r"(?:\s*\{([^}]*)\})?"
            r"(?:\s*!c\{([^}]*)\})?"
            r"(?:\s*->(\S+))?",
            line,
        )
        if not m:
            continue

        code, var, name, lcount, llayout, content, slots_raw, event, link = m.groups()
        el = Element(
            code=code, variant=var or "1", name=name, content=content,
            slots_raw=slots_raw or "", event=event, link=link,
            loop_count=int(lcount) if lcount else 1, loop_layout=llayout,
        )
        _apply_defaults(el)
        _parse_slots(el)

        if stack:
            stack[-1].children.append(el)
        else:
            elements.append(el)

        if opens_block:
            stack.append(el)

    return elements

def _render_element(el: Element, counter: List[int], css_parts: List[str]) -> str:
    counter[0] += 1
    cls = f"{el.code.lower()}{el.variant}"
    uid = el.name or f"{cls}_{counter[0]}"
    selector = f".{uid}"

    decls = "; ".join(f"{k}:{v}" for k, v in el.styles.items())
    css_parts.append(f"{selector}{{ {decls} }}")
    if el.hover_styles:
        hdecls = "; ".join(f"{k}:{v}" for k, v in el.hover_styles.items())
        css_parts.append(f"{selector}:hover{{ {hdecls} }}")
    css_parts.append(f"{selector}:focus-visible{{ outline:2px solid #2563eb; outline-offset:2px }}")

    onclick = _event_to_js(el.event)

    if el.code == "IN":
        placeholder = el.content or ""
        return f'<input class="{cls} {uid}" type="text" placeholder="{placeholder}" />'

    inner = el.content or ""
    if el.children:
        inner += "".join(_render_element(ch, counter, css_parts) for ch in el.children)

    if el.code == "MD":
        mid = el.name or uid
        return (
            f'<div id="{mid}" style="display:none;position:fixed;inset:0;background:rgba(15,23,42,0.55);'
            f'align-items:center;justify-content:center;z-index:50">'
            f'<div class="{cls} {uid}">{inner}</div></div>'
        )

    if el.link:
        href = el.link.replace("page.", "/")
        item_html = f'<a class="{cls} {uid}" href="{href}"{onclick}>{inner}</a>'
    else:
        tag = COMPONENT_TAGS.get(el.code, "div")
        item_html = f'<{tag} class="{cls} {uid}"{onclick}>{inner}</{tag}>'

    if el.loop_count > 1:
        repeated = item_html * el.loop_count
        if el.loop_layout == "h":
            return f'<div style="display:flex;gap:16px;flex-wrap:wrap;margin-top:16px">{repeated}</div>'
        elif el.loop_layout and el.loop_layout.startswith("g"):
            cols = el.loop_layout[1:]
            return f'<div style="display:grid;grid-template-columns:repeat({cols},1fr);gap:16px;margin-top:16px">{repeated}</div>'
        return f'<div style="display:flex;flex-direction:column;gap:16px;margin-top:16px">{repeated}</div>'
    return item_html

def compile_wdl(source: str) -> Tuple[str, str]:
    els = parse_elements(source)
    css_parts: List[str] = []
    counter = [0]
    html_parts = [_render_element(el, counter, css_parts) for el in els]
    return "\n".join(html_parts), "\n".join(css_parts)
