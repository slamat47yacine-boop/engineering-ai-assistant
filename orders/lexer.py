import re

NAME_RE = re.compile(r"[A-Z][A-Za-z]*")
SUFFIX_RE = re.compile(r"[A-Za-z0-9.%]+")
FLAG_KEY_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")

def _read_group(s: str, i: int):
    assert s[i] == "{"
    i += 1
    out = []
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "{":
            if i + 1 < n and s[i + 1] == "{":
                out.append("{")
                i += 2
            else:
                raise ValueError(f"E-LEX: unescaped '{{' at col {i + 1}")
        elif ch == "}":
            if i + 1 < n and s[i + 1] == "}":
                out.append("}")
                i += 2
            else:
                return "".join(out), i + 1
        else:
            out.append(ch)
            i += 1
    raise ValueError("E-LEX: unclosed '{' group")

def parse_line(line: str):
    s = line.strip()
    if not s or s.startswith("#"):
        return None

    m = NAME_RE.match(s)
    if not m:
        raise ValueError(f"E-LEX: expected order name at start of: {s!r}")
    name = m.group(0)
    i = m.end()
    n = len(s)

    args = []
    while i < n and s[i] == "{":
        chain = []
        g, i = _read_group(s, i)
        chain.append(g)
        while i + 2 < n and s[i:i + 3] == "//{":
            g, i = _read_group(s, i + 2)
            chain.append(g)
        args.append(chain)

    suffix = ""
    if i < n and s[i] != " ":
        ms = SUFFIX_RE.match(s, i)
        if not ms:
            raise ValueError(f"E-LEX: unexpected char {s[i]!r} at col {i + 1}")
        suffix = ms.group(0)
        i = ms.end()

    flags = {}
    while i < n:
        if s[i] != " ":
            raise ValueError(f"E-LEX: expected space before flag at col {i + 1}")
        while i < n and s[i] == " ":
            i += 1
        if i >= n:
            break
        if s[i] != "-":
            raise ValueError(f"E-LEX: unexpected token at col {i + 1}: {s[i:]!r}")
        i += 1
        mk = FLAG_KEY_RE.match(s, i)
        if not mk:
            raise ValueError(f"E-LEX: invalid flag name at col {i + 1}")
        key = mk.group(0)
        i = mk.end()
        if i < n and s[i] == "=":
            i += 1
            if i < n and s[i] == "{":
                val, i = _read_group(s, i)
            else:
                start = i
                while i < n and s[i] != " ":
                    i += 1
                val = s[start:i]
            flags[key] = val
        else:
            flags[key] = True

    return {"name": name, "args": args, "suffix": suffix, "flags": flags}
