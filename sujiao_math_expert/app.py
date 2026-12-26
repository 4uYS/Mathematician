# -*- coding: utf-8 -*-
"""苏教版(2024)小学数学应用题解题专家系统 · 本地网页界面

运行：python app.py  然后浏览器打开 http://127.0.0.1:8765
仅使用 Python 标准库，无需安装 flask 等依赖。
"""

import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from math_expert import solve, SYSTEM

PORT = 8765

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>小学数学应用题解题专家系统 · 苏教版2024</title>
<style>
  :root{--ink:#1f2d3d;--sub:#6b7c93;--line:#e3eaf2;--brand:#0f7b6c;--bg:#f5f8fb;--card:#fff}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
       font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
       -webkit-text-size-adjust:100%}
  .wrap{max-width:760px;margin:0 auto;padding:18px 14px 48px}
  header{padding:10px 2px 16px}
  h1{font-size:20px;margin:0 0 6px;letter-spacing:.3px}
  .sub{font-size:12.5px;color:var(--sub);line-height:1.6}
  .badge{display:inline-block;background:#e6f4f1;color:var(--brand);border-radius:6px;
         padding:2px 8px;font-size:11.5px;margin-right:6px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:14px;
        padding:16px;margin-bottom:14px;box-shadow:0 2px 10px rgba(31,45,61,.04)}
  label{font-size:13px;font-weight:600;display:block;margin-bottom:8px}
  textarea{width:100%;min-height:96px;resize:vertical;border:1px solid var(--line);
           border-radius:10px;padding:12px;font-size:15px;line-height:1.7;color:var(--ink);
           background:#fbfdff;outline:none;font-family:inherit}
  textarea:focus{border-color:var(--brand);background:#fff}
  .opts{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0}
  select,.chk{font-size:13px;border:1px solid var(--line);border-radius:8px;padding:7px 10px;
              background:#fff;color:var(--ink)}
  .chk{display:flex;align-items:center;gap:6px;cursor:pointer;user-select:none}
  .chk input{accent-color:var(--brand)}
  button.primary{width:100%;border:0;border-radius:10px;background:var(--brand);color:#fff;
                 font-size:15px;font-weight:600;padding:12px;cursor:pointer}
  button.primary:active{opacity:.85}
  .examples{display:flex;flex-wrap:wrap;gap:7px;margin-top:12px}
  .examples button{font-size:12px;border:1px solid var(--line);background:#fff;color:var(--sub);
                   border-radius:20px;padding:6px 11px;cursor:pointer}
  .examples button:active{border-color:var(--brand);color:var(--brand)}
  .out{white-space:pre-wrap;word-break:break-word;font-size:14.5px;line-height:1.95;
       font-family:"PingFang SC","Microsoft YaHei",monospace;margin:0}
  .meta{font-size:12px;color:var(--sub);margin-top:12px;padding-top:12px;border-top:1px dashed var(--line)}
  .empty{color:var(--sub);font-size:13.5px;line-height:1.8}
  .tips{font-size:12px;color:var(--sub);line-height:1.8;padding:2px 4px}
  .tag{color:var(--brand);font-weight:600}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>小学数学应用题解题专家系统</h1>
    <div class="sub">
      <span class="badge">苏教版 2024 新课标新版教材</span>
      <span class="badge">数量关系建模</span>
      <span class="badge">圆题保留 π</span><br>
      按教材作业规范书写：数量关系式 → 解（脱式 / 分步 / 列方程）→ 验算 → 答
    </div>
  </header>

  <div class="card">
    <label for="q">输入一道应用题</label>
    <textarea id="q" placeholder="例如：一个圆的半径是3厘米，它的周长是多少厘米？"></textarea>
    <div class="opts">
      <select id="mode">
        <option value="auto">自动选择书写方式</option>
        <option value="comprehensive">综合列式（脱式计算）</option>
        <option value="step">分步列式</option>
        <option value="equation">列方程解</option>
      </select>
      <label class="chk"><input type="checkbox" id="answerOnly">只看答句</label>
      <label class="chk"><input type="checkbox" id="verify" checked>写验算</label>
    </div>
    <button class="primary" id="go">解题</button>
    <div class="examples" id="examples"></div>
  </div>

  <div class="card" id="resultCard">
    <div class="empty" id="empty">解答会显示在这里。<br>圆相关题目默认保留 π；只有题目写明「π取3.14」「保留两位小数」等要求时才计算近似值。</div>
    <pre class="out" id="out" style="display:none"></pre>
    <div class="meta" id="meta" style="display:none"></div>
  </div>

  <div class="tips">
    说明：知识库目前收录 <span class="tag" id="ruleCount"></span> 条数量关系规则。
    遇到未覆盖的题目，系统会给出按新课标思路分析数量关系的提示，不会猜测条件作答。
  </div>
</div>

<script>
const EXAMPLES = [
  "一个圆的半径是3厘米，它的周长是多少厘米？",
  "一个圆形花坛的直径是8米，这个花坛的占地面积是多少平方米？",
  "一个圆的半径是3厘米，它的周长是多少厘米？π取3.14",
  "一个圆环，外圆半径5厘米，内圆半径3厘米，圆环的面积是多少平方厘米？",
  "一个圆柱的底面半径是2厘米，高是5厘米，它的体积是多少立方厘米？",
  "一箱牛奶56元，一箱矿泉水34元，各买4箱，一共需要多少元？",
  "甲乙两班共90人，甲班人数是乙班的2倍，两班各有多少人？",
  "把60本书按2:3分配给两个班，两个班各分得多少本？"
];
const ex = document.getElementById('examples');
EXAMPLES.forEach(t => {
  const b = document.createElement('button');
  b.textContent = t.length > 20 ? t.slice(0, 19) + '…' : t;
  b.title = t;
  b.onclick = () => { document.getElementById('q').value = t; };
  ex.appendChild(b);
});
fetch('/api/meta').then(r => r.json()).then(d => {
  document.getElementById('ruleCount').textContent = d.rule_count;
});

async function run() {
  const q = document.getElementById('q').value.trim();
  if (!q) return;
  const body = {
    question: q,
    mode: document.getElementById('mode').value,
    answer_only: document.getElementById('answerOnly').checked,
    verify: document.getElementById('verify').checked
  };
  const btn = document.getElementById('go');
  btn.textContent = '解题中…'; btn.disabled = true;
  try {
    const res = await fetch('/api/solve', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body)
    });
    const d = await res.json();
    document.getElementById('empty').style.display = 'none';
    const out = document.getElementById('out');
    out.style.display = 'block'; out.textContent = d.text;
    const meta = document.getElementById('meta');
    meta.style.display = d.ok ? 'block' : 'none';
    if (d.ok) {
      meta.innerHTML = '命中规则：<b>' + d.name + '</b>（' + d.rule + '）' +
        ' ｜ 数量关系式：' + d.model +
        (d.pi_keep === false ? ' ｜ <span class="tag">题目要求取近似值</span>' :
         (d.text.indexOf('结果保留 π') >= 0 ? ' ｜ <span class="tag">结果保留 π</span>' : ''));
    }
  } catch (e) {
    document.getElementById('out').textContent = '请求失败：' + e;
    document.getElementById('out').style.display = 'block';
  } finally {
    btn.textContent = '解题'; btn.disabled = false;
  }
}
document.getElementById('go').onclick = run;
document.getElementById('q').addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') run();
});
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, HTML, "text/html; charset=utf-8")
        elif path == "/api/meta":
            self._send(200, json.dumps({"rule_count": len(SYSTEM.kb)}, ensure_ascii=False))
        else:
            self._send(404, json.dumps({"error": "not found"}, ensure_ascii=False))

    def do_POST(self):
        if urlparse(self.path).path != "/api/solve":
            self._send(404, json.dumps({"error": "not found"}, ensure_ascii=False))
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            self._send(400, json.dumps({"text": "请求格式有误。"}, ensure_ascii=False))
            return
        res = solve(body.get("question", ""),
                    mode=body.get("mode", "auto"),
                    answer_only=bool(body.get("answer_only", False)),
                    verify=bool(body.get("verify", True)))
        self._send(200, json.dumps(res, ensure_ascii=False))

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORT}"
    print(f"苏教版(2024)小学数学应用题解题专家系统已启动：{url}")
    print(f"知识库规则数：{len(SYSTEM.kb)}   |   Ctrl+C 停止")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
