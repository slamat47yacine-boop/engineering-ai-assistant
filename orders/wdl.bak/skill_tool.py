from orders.wdl.compiler import compile_wdl

def wdl_to_page(wdl_code: str, title: str = "WDL App") -> str:
    """AI Skill Tool: Compiles WDL v1.0 code into a standalone HTML page."""
    html, css = compile_wdl(wdl_code)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: Inter, system-ui, sans-serif; background: #f8fafc; color: #0f172a; min-height: 100vh; position: relative; padding: 24px; }}
    {css}
  </style>
</head>
<body>
{html}
</body>
</html>"""

if __name__ == "__main__":
    sample = '''
    BT1#buy="Buy" {bl, 2, , wT bl80H} ->page.checkout
    SH3="50%" {bl, 2, cu30, tc=w ts=3 tw=b}
    '''
    out = wdl_to_page(sample, "WDL v1.0 Demo")
    open("projects/wdl_demo.html", "w", encoding="utf-8").write(out)
    print("Generated projects/wdl_demo.html!")
