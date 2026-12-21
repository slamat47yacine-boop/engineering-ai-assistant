from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from orders.wdl.skill_tool import wdl_to_page

app = FastAPI(title="WDL v1.0 Studio")

class CompileReq(BaseModel):
    code: str

@app.post("/compile")
def compile_wdl(req: CompileReq):
    return {"html": wdl_to_page(req.code, title="WDL Preview")}

@app.get("/", response_class=HTMLResponse)
def studio():
    return """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>WDL v1.0 Studio</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, sans-serif; }
    body { height: 100vh; display: flex; flex-direction: column; background: #0f172a; color: #f8fafc; }
    header { display: flex; justify-content: space-between; padding: 12px 16px; background: #1e293b; border-bottom: 1px solid #334155; align-items: center; }
    header h1 { font-size: 16px; font-weight: 700; color: #38bdf8; }
    #btnRun { padding: 8px 16px; border: none; border-radius: 6px; font-weight: 600; cursor: pointer; font-size: 13px; background: #0ea5e9; color: white; }
    main { flex: 1; display: grid; grid-template-columns: 1fr 1.2fr; min-height: 0; }
    textarea { width: 100%; height: 100%; background: #020617; color: #e2e8f0; border: none; border-right: 1px solid #334155; padding: 14px; font-family: ui-monospace, monospace; font-size: 13px; resize: none; outline: none; }
    iframe { width: 100%; height: 100%; border: none; background: #fff; }
  </style>
</head>
<body>
  <header>
    <h1>WDL v1.0 Studio</h1>
    <button id="btnRun" onclick="run()">Compile ▶</button>
  </header>
  <main>
    <textarea id="code">RW#bar {gy10, , , pad=16 g=16} [
  TX2="WDL Studio" {gy90, , , tw=b ts=3}
  BT1="Sign In" {bl, 2, , wT bl80H} !c{open:login}
]
MD1#login {w, , , pad=24} [
  TX2="Welcome" {gy90, , , tw=b ts=3}
  IN1="Email" {w, 2}
  BT1="Close" {gy20, 2, , gy90T} !c{close:login}
]</textarea>
    <iframe id="preview"></iframe>
  </main>
  <script>
    async function run() {
      const code = document.getElementById('code').value;
      const res = await fetch('/compile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code })
      });
      const data = await res.json();
      document.getElementById('preview').srcdoc = data.html;
    }
    run();
  </script>
</body>
</html>"""
