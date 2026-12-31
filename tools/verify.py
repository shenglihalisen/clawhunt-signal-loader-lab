#!/usr/bin/env python
"""Reproducible acceptance harness for signal-loader-lab.

Pure Python stdlib recomputes every quantised animation state, the 240-sample
aggregate digest and the FNV-1a hash independently; Pillow + websocket-client +
Chromium (CDP) drive the real page for interaction, layout and determinism.

    python tools/verify.py
"""
import base64
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOL = os.path.join(ROOT, "solution")
DESIGN = os.path.join(ROOT, "inputs", "design")
EVID = os.path.join(ROOT, "evidence")
PORT = 8172
PERIOD = 2400
TAU = 2 * math.pi
C = TAU * 34
LOADER_IDS = ["signal-wave", "packet-hop", "handshake", "buffer-ring", "sync-orbit", "check-grid"]

results = []


def check(name, ok, detail=""):
    results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + ((" :: " + str(detail)[:200]) if detail and not ok else ""))
    return bool(ok)


def serve(directory, port):
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=directory, **kw)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    srv.handle_error = lambda *a: None
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


class Browser:
    def __init__(self, profile):
        self.edge = os.environ.get("VERIFY_BROWSER") or self._find_browser()
        self.port = 9410 + (os.getpid() % 150)
        self.profile = profile
        self.proc = subprocess.Popen(
            [self.edge, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
             "--remote-allow-origins=*", f"--remote-debugging-port={self.port}",
             f"--user-data-dir={profile}", "--window-size=1440,900", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        info = None
        for _ in range(150):
            try:
                info = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/version", timeout=1).read())
                break
            except Exception:
                time.sleep(0.2)
        if not info:
            raise RuntimeError("headless browser did not start: " + self.edge)
        import websocket
        self.ws = websocket.create_connection(info["webSocketDebuggerUrl"], timeout=60)
        self.n = 0
        t = self._send("Target.createTarget", {"url": "about:blank"})
        self.session = self._send("Target.attachToTarget", {"targetId": t["targetId"], "flatten": True})["sessionId"]
        self._send("Page.enable", session=self.session)
        self._send("Runtime.enable", session=self.session)
        self._send("Page.addScriptToEvaluateOnNewDocument",
                   {"source": "window.__consoleErrors=0;window.addEventListener('error',function(){window.__consoleErrors++;});"},
                   session=self.session)

    @staticmethod
    def _find_browser():
        cands = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
        for c in cands:
            if os.path.exists(c):
                return c
        for n in ("msedge", "chrome", "chromium", "chromium-browser", "google-chrome"):
            p = shutil.which(n)
            if p:
                return p
        raise RuntimeError("no Chromium-based browser found; set VERIFY_BROWSER")

    def _send(self, method, params=None, session=None):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.ws.send(json.dumps(msg))
        deadline = time.time() + 60
        while time.time() < deadline:
            resp = json.loads(self.ws.recv())
            if resp.get("id") == self.n:
                if "error" in resp:
                    raise RuntimeError(f"{method}: {resp['error']}")
                return resp.get("result", {})
        raise RuntimeError("CDP timeout: " + method)

    def viewport(self, w, h):
        self._send("Emulation.setDeviceMetricsOverride",
                   {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False}, session=self.session)
        time.sleep(0.12)

    def go(self, url, settle=0.35):
        self._send("Page.navigate", {"url": url}, session=self.session)
        time.sleep(settle)
        self.wait_for("document.readyState === 'complete' && !!window.__app", 8.0)

    def wait_for(self, expr, timeout=6.0):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.ev("(function(){try{return !!(" + expr + ");}catch(e){return false;}})()"):
                    return True
            except Exception:
                pass
            time.sleep(0.1)
        raise RuntimeError("wait_for timeout: " + expr)

    def ev(self, expr):
        r = self._send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True}, session=self.session)
        if "exceptionDetails" in r:
            raise RuntimeError("JS exception: " + json.dumps(r["exceptionDetails"], ensure_ascii=False)[:400])
        return r.get("result", {}).get("value")

    def shot(self, path, full=False):
        params = {"format": "png", "captureBeyondViewport": bool(full)}
        if full:
            params["clip"] = {"x": 0, "y": 0, "width": 1440, "height": 900, "scale": 1}
        data = self._send("Page.captureScreenshot", params, session=self.session)["data"]
        with open(path, "wb") as f:
            f.write(base64.b64decode(data))
        return hashlib.sha256(base64.b64decode(data)).hexdigest()

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


# --------------------------------------------------------------------------
# Independent re-implementation of the 6 loaders (identical formulas to app.js)
# --------------------------------------------------------------------------
def q3(x):
    return int(math.floor(x * 1000 + 0.5))


def wrap01(x):
    return x - math.floor(x)


def params_at(lid, t):
    u = wrap01(t / PERIOD)
    out = []
    if lid == "signal-wave":
        for i in range(5):
            out.append(q3(12 + 40 * (0.5 + 0.5 * math.sin(TAU * (2 * u - i * 0.12)))))
    elif lid == "packet-hop":
        for i in range(3):
            s = 240 * wrap01(u + i / 3)
            if s < 60: x, y = 20 + s, 20
            elif s < 120: x, y = 80, 20 + (s - 60)
            elif s < 180: x, y = 80 - (s - 120), 80
            else: x, y = 20, 80 - (s - 180)
            out += [q3(x), q3(y)]
    elif lid == "handshake":
        out += [q3(360 * u), q3(-360 * u)]
    elif lid == "buffer-ring":
        out.append(q3(-C * u))
        for i in range(3):
            out.append(q3(6 + 12 * wrap01(u + i / 3)))
    elif lid == "sync-orbit":
        for i in range(4):
            a = TAU * (u + i / 4)
            out += [q3(50 + 34 * math.cos(a)), q3(50 + 22 * math.sin(a))]
    elif lid == "check-grid":
        for i in range(16):
            row, col = i // 4, i % 4
            v = 0.5 + 0.5 * math.sin(TAU * (u - 0.08 * (row + col)))
            out += [q3(0.2 + 0.8 * v), q3(10 + 8 * v)]
    return out

def digest_str():
    parts = []
    for t in range(0, PERIOD, 60):
        for lid in LOADER_IDS:
            parts.append("%d:%s:%s" % (t, lid, ",".join(str(x) for x in params_at(lid, t))))
    return ";".join(parts)


def fnv1a(s):
    h = 0x811C9DC5
    for ch in s:
        h ^= ord(ch)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return "%08x" % h


def similarity(a, b):
    from PIL import Image
    ia = Image.open(a).convert("RGB")
    ib = Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return 0.0, "size %s vs %s" % (ia.size, ib.size)
    pa, pb = ia.load(), ib.load()
    w, h = ia.size
    total = 0
    big = 0
    n = 0
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            d = max(abs(pa[x, y][i] - pb[x, y][i]) for i in range(3))
            total += d
            if d > 12:
                big += 1
            n += 1
    return 1 - total / (255.0 * n), "px_diff>12=%.3f%%" % (100.0 * big / n)


REQUIRED = [
    "README.md", "LICENSE", "PROVENANCE.md", "rubric.md",
    "task/brief.md", "inputs/design/spec.md", "inputs/design/reference.png",
    "solution/README.md", "solution/index.html", "solution/styles.css", "solution/app.js",
    "tools/capture_reference.py", "tools/verify.py",
]


def main():
    print("== signal-loader-lab acceptance harness ==")
    for rel in REQUIRED:
        check("file exists: " + rel, os.path.isfile(os.path.join(ROOT, rel)))

    external = []
    for fn in ("index.html", "styles.css", "app.js"):
        txt = open(os.path.join(SOL, fn), encoding="utf-8").read()
        txt = txt.replace("http://www.w3.org/2000/svg", "")
        for m in re.finditer(r"https?://[^\s\"'<>)]+", txt):
            external.append(fn + ": " + m.group(0)[:60])
    check("solution has no external http(s) references (xmlns excluded)", not external, external[:3])
    check("no package.json / node_modules", not os.path.exists(os.path.join(ROOT, "package.json"))
          and not os.path.exists(os.path.join(ROOT, "node_modules")))
    rubric = open(os.path.join(ROOT, "rubric.md"), encoding="utf-8").read()
    check("rubric defines V1-V5 / F1-F6 / Q1-Q6 / negative checks",
          all(t in rubric for t in ["V1", "V5", "F1", "F6", "Q1", "Q6", "反向检查"]))
    brief = open(os.path.join(ROOT, "task/brief.md"), encoding="utf-8").read()
    check("brief covers R1-R10", all(("R%d" % i) in brief for i in range(1, 11)))
    check("README is bilingual", "English" in open(os.path.join(ROOT, "README.md"), encoding="utf-8").read())

    py_hash = fnv1a(digest_str())
    print("python aggregate digest hash:", py_hash)

    os.makedirs(EVID, exist_ok=True)
    srv = serve(ROOT, PORT)
    tmp = tempfile.mkdtemp(prefix="loader_verify_")
    base = f"http://127.0.0.1:{PORT}/solution/index.html"
    b = Browser(tmp)
    ref_sim = 0.0
    det_sha = ""
    js_hash = ""
    try:
        b.viewport(1440, 900)
        b.go(base)
        check("page loads with zero console errors", b.ev("window.__consoleErrors") == 0, b.ev("window.__consoleErrors"))
        check("title contains 脉冲信号", "脉冲信号" in (b.ev("document.title") or ""))
        check("exactly 6 loader tabs rendered", b.ev("document.querySelectorAll('#loaderTabs .tab').length") == 6)
        check("default loader is signal-wave",
              b.ev("window.__app.state().loader") == "signal-wave"
              and b.ev("!!document.querySelector('#stage svg[data-loader=\"signal-wave\"]')"))
        check("default state is playing", b.ev("window.__app.state().playing") is True)
        t0 = b.ev("window.__app.state().t")
        time.sleep(0.55)
        t1 = b.ev("window.__app.state().t")
        check("playback advances time", (t1 - t0) % PERIOD > 150, (t0, t1))

        # ---------- independent math ----------
        js_hash = b.ev("window.__app.aggHash()")
        check("aggregate FNV-1a hash: JS == Python (%s)" % py_hash, js_hash == py_hash, js_hash)
        okp = True
        bad = ""
        for lid in LOADER_IDS:
            js = b.ev("window.__app.paramsAt(%r, 877)" % lid)
            py = params_at(lid, 877)
            if js != py:
                okp = False
                bad = "%s: %s vs %s" % (lid, str(js)[:80], str(py)[:80])
                break
        check("paramsAt(id, 877) equals Python for all 6 loaders", okp, bad)
        check("paramsAt(signal-wave, 0) equals Python", b.ev("window.__app.paramsAt('signal-wave', 0)") == params_at("signal-wave", 0))

        # ---------- loader switching + DOM ----------
        b.ev("document.querySelector('#loaderTabs .tab[data-loader=\"packet-hop\"]').click()")
        time.sleep(0.15)
        check("tab click switches loader to packet-hop",
              b.ev("window.__app.state().loader") == "packet-hop"
              and b.ev("!!document.querySelector('#stage svg[data-loader=\"packet-hop\"]')")
              and b.ev("document.getElementById('caption').textContent") == "数据包跳转"
              and b.ev("document.getElementById('loaderTag').textContent") == "packet-hop")
        inner = b.ev("document.getElementById('stage').innerHTML")
        check("packet-hop renders track + core + 3 packet dots",
              inner.count("<circle") == 4 and inner.count("<rect") == 1, inner[:160])
        b.ev("document.querySelector('#loaderTabs .tab[data-loader=\"handshake\"]').click()")
        time.sleep(0.15)
        inner = b.ev("document.getElementById('stage').innerHTML")
        check("handshake renders track + 2 dashed arcs", inner.count("<circle") == 3 and 'stroke-dasharray="94.25 94.25"' in inner and "rotate(" in inner, inner[:160])
        b.ev("document.querySelector('#loaderTabs .tab[data-loader=\"buffer-ring\"]').click()")
        time.sleep(0.15)
        inner = b.ev("document.getElementById('stage').innerHTML")
        check("buffer-ring renders 1 dashed ring + 3 pulses", inner.count("<circle") == 5 and "stroke-dashoffset=" in inner and "opacity=" in inner, inner[:160])
        b.ev("document.querySelector('#loaderTabs .tab[data-loader=\"check-grid\"]').click()")
        time.sleep(0.15)
        inner = b.ev("document.getElementById('stage').innerHTML")
        check("check-grid renders exactly 16 cells with opacity", inner.count("<rect") == 16 and "opacity=" in inner, inner.count("<rect"))
        b.ev("document.querySelector('#loaderTabs .tab[data-loader=\"sync-orbit\"]').click()")
        time.sleep(0.15)
        inner = b.ev("document.getElementById('stage').innerHTML")
        check("sync-orbit renders 4 orbital cells + guide + core", inner.count("<rect") == 4 and inner.count("<ellipse") == 1 and inner.count("<circle") == 1, inner[:160])

        # ---------- scrub / play / speed / reset / keyboard ----------
        b.ev("(function(){var el=document.getElementById('scrub');el.value=1200;el.dispatchEvent(new Event('input',{bubbles:true}));return 1;})()")
        time.sleep(0.1)
        check("scrubber input freezes at t=1200 and pauses",
              abs(b.ev("window.__app.state().t") - 1200) < 1e-6 and b.ev("window.__app.state().playing") is False,
              b.ev("window.__app.state()"))
        check("timecode shows 1.200 s", b.ev("document.getElementById('timecode').textContent") == "t = 1.200 s",
              b.ev("document.getElementById('timecode').textContent"))
        t_before = b.ev("window.__app.state().t")
        b.ev("document.getElementById('btn-play').click()")
        time.sleep(0.45)
        t_after = b.ev("window.__app.state().t")
        check("play button resumes playback", (t_after - t_before) % PERIOD > 100, (t_before, t_after))
        b.ev("document.getElementById('btn-play').click()")
        time.sleep(0.08)
        check("pause button stops playback", b.ev("window.__app.state().playing") is False)
        b.ev("document.getElementById('btn-reset').click()")
        time.sleep(0.05)
        check("reset sets t=0", abs(b.ev("window.__app.state().t")) < 1e-9)
        b.ev("document.querySelector('#speedRow button[data-speed=\"2\"]').click()")
        check("speed button sets 2x", abs(b.ev("window.__app.state().speed") - 2) < 1e-9)
        b.ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowRight',key:'ArrowRight',bubbles:true}));")
        time.sleep(0.05)
        check("ArrowRight steps +30 ms and pauses", abs(b.ev("window.__app.state().t") - 30) < 1e-6 and b.ev("window.__app.state().playing") is False)
        b.ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'Space',key:' ',bubbles:true}));")
        time.sleep(0.05)
        check("Space toggles play on", b.ev("window.__app.state().playing") is True)
        b.ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'Space',key:' ',bubbles:true}));")
        time.sleep(0.05)
        check("Space toggles play off", b.ev("window.__app.state().playing") is False)

        # ---------- toggles / exports ----------
        b.ev("(function(){var el=document.getElementById('chk-theme');el.click();return 1;})()")
        check("theme toggle switches body to light", b.ev("document.body.getAttribute('data-theme')") == "light")
        b.ev("(function(){var el=document.getElementById('chk-theme');el.click();return 1;})()")
        check("theme toggle switches back to dark", b.ev("document.body.getAttribute('data-theme')") == "dark")
        b.ev("(function(){var el=document.getElementById('chk-reduce');el.click();return 1;})()")
        time.sleep(0.1)
        check("reduce-motion toggle freezes playback and shows frozen state",
              b.ev("window.__app.state().reduce") is True and b.ev("window.__app.state().playing") is False
              and "定格" in b.ev("document.getElementById('playState').textContent"))
        b.ev("(function(){var el=document.getElementById('chk-reduce');el.click();return 1;})()")
        time.sleep(0.1)
        check("reduce-motion toggle off restores playable state", b.ev("window.__app.state().reduce") is False)

        b.ev("document.getElementById('btn-copy').click()")
        time.sleep(0.1)
        last_copy = b.ev("window.__app.lastCopy") or ""
        check("copy button produces an SVG string with xmlns + viewBox",
              "<svg" in last_copy and 'viewBox="0 0 100 100"' in last_copy and "已复制" in (b.ev("document.getElementById('copyStatus').textContent") or ""),
              last_copy[:120])
        b.ev("document.getElementById('btn-sprite').click()")
        time.sleep(0.15)
        sprite = b.ev("window.__app.lastSprite") or ""
        check("sprite export contains 6 symbols with ld-* ids",
              sprite.count("<symbol") == 6 and all('id="ld-%s"' % lid in sprite for lid in LOADER_IDS) and "Sprite 已生成" in (b.ev("document.getElementById('copyStatus').textContent") or ""),
              sprite[:120])
        check("exported sprite equals independent expectation (ids)",
              all(("ld-" + lid) in sprite for lid in LOADER_IDS))
        check("no console errors after interactions", b.ev("window.__consoleErrors") == 0, b.ev("window.__consoleErrors"))

        # ---------- frozen URLs / diag ----------
        b.go(base + "?loader=handshake&t=600")
        st = b.ev("window.__app.state()")
        check("?loader=handshake&t=600 freezes at t=600 paused",
              st["loader"] == "handshake" and abs(st["t"] - 600) < 1e-9 and st["playing"] is False, st)
        inner = b.ev("document.getElementById('stage').innerHTML")
        check("frozen handshake markup exposes data-loader=handshake and 3 circles",
              'data-loader="handshake"' in inner and inner.count("<circle") == 3, inner[:120])
        b.go(base + "?loader=signal-wave&t=600&diag=1")
        dg = b.ev("document.getElementById('diagFlag').textContent")
        try:
            dd = json.loads(dg)
            okd = dd["loader"] == "signal-wave" and abs(dd["t"] - 600) < 1e-9 and dd["scrollWidth"] <= dd["innerWidth"]
        except Exception:
            okd = False
        check("?diag=1 emits parseable diagnostics", okd, dg[:120])

        hosts = b.ev("performance.getEntriesByType('resource').map(function(r){return r.name})")
        check("all loaded resources come from 127.0.0.1", all(h.startswith(f"http://127.0.0.1:{PORT}/") for h in hosts), hosts)

        # ---------- screenshots / determinism / reference ----------
        b.go(base + "?loader=signal-wave&t=600")
        b.viewport(1440, 900)
        time.sleep(0.3)
        det_sha = b.shot(os.path.join(EVID, "shot_1440.png"))
        b.go(base + "?loader=signal-wave&t=600")
        time.sleep(0.3)
        sha2 = b.shot(os.path.join(EVID, "shot_1440_b.png"))
        check("deterministic screenshot: two loads share SHA-256", det_sha == sha2, (det_sha[:16], sha2[:16]))
        os.remove(os.path.join(EVID, "shot_1440_b.png"))
        ref = os.path.join(DESIGN, "reference.png")
        if os.path.isfile(ref):
            ref_sim, det = similarity(ref, os.path.join(EVID, "shot_1440.png"))
            check("reference.png similarity >= 0.99", ref_sim >= 0.99, "%.4f %s" % (ref_sim, det))
        else:
            check("reference.png exists", False)

        for w, h, name in ((768, 1024, "shot_768.png"), (390, 844, "shot_390.png")):
            b.viewport(w, h)
            b.go(base + "?loader=signal-wave&t=600")
            time.sleep(0.25)
            sw = b.ev("document.documentElement.scrollWidth")
            iw = b.ev("window.innerWidth")
            check("%d px viewport has no horizontal overflow" % w, sw <= iw, (sw, iw))
            b.shot(os.path.join(EVID, name))
        for name in ("shot_390.png", "shot_768.png", "shot_1440.png"):
            check("evidence exists: " + name, os.path.isfile(os.path.join(EVID, name)))

        # ---- round-2 additions: accessibility, reduced motion, docs, edge ----
        css_txt = open(os.path.join(ROOT, "solution", "styles.css"), encoding="utf-8").read()
        rd_txt = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
        check("a11y: CSS defines :focus-visible styles", ":focus-visible" in css_txt)
        check("a11y: CSS honours prefers-reduced-motion", "prefers-reduced-motion" in css_txt)
        check("a11y: page exposes keyboard-focusable controls", b.ev("document.querySelectorAll('button, a[href], input, select, textarea, [tabindex]').length") > 0)
        check("docs: README embeds a screenshot", "![" in rd_txt and "evidence/" in rd_txt)
        check("docs: README has a known-limits section", "已知边界" in rd_txt)

        b.go(base + "?loader=nonsense&t=99999")
        check("edge: unknown ?loader falls back to signal-wave", b.ev("window.__app.state().loader") == "signal-wave")
        check("edge: ?t beyond period wraps modulo 2400", abs(b.ev("window.__app.state().t") - 1599) < 1e-6, b.ev("window.__app.state().t"))


        # ---- round-2 interaction & drafting-depth assertions ----
        check("guides toggle and size buttons exist",
              b.ev("!!document.getElementById('chk-guides')")
              and b.ev("document.querySelectorAll('#sizeRow button[data-size]').length") == 3)
        b.go(base + "?loader=signal-wave&t=600")
        b.ev("(function(){var c=document.getElementById('chk-guides');c.checked=true;c.dispatchEvent(new Event('change',{bubbles:true}));return 1;})()")
        check("guides overlay draws only lines (no rect/circle pollution)",
              b.ev("document.querySelectorAll('#stage svg g.guides line').length") >= 20
              and b.ev("document.querySelectorAll('#stage svg g.guides rect, #stage svg g.guides circle').length") == 0)
        b.ev("document.querySelectorAll('#sizeRow button')[1].click()")
        check("size button 200 updates stage size", "200px" in (b.ev("document.getElementById('stage').style.getPropertyValue('--stage-size')") or ""))
        vec = b.ev("document.getElementById('specVector').textContent")
        check("specVector matches paramsAt first 12 values", vec == ",".join(str(x) for x in params_at("signal-wave", 600)[:12]), vec)
        b.ev("document.getElementById('btn-sprite').click()")
        sprite = b.ev("window.__app.lastSprite") or ""
        check("exported sprite stays clean (no guides)", "g class=\"guides\"" not in sprite and sprite.count("<symbol") == 6)
        b.go(base + "?loader=signal-wave&t=600")

        # ---- round-3 additions: markup hygiene, tab order, numeric stability ----
        html_txt = open(os.path.join(ROOT, "solution", "index.html"), encoding="utf-8").read()
        check("markup: <html lang> and viewport meta present", ("lang=\"zh-CN\"" in html_txt) and ("name=\"viewport\"" in html_txt))
        check("markup: no inline onclick handlers", "onclick=" not in html_txt)
        check("a11y: every control stays in the tab order", b.ev("Array.prototype.every.call(document.querySelectorAll('button, a[href], input, select'), function (el) { return el.tabIndex >= 0; })"))

        check("stability: paramsAt finite across 6 loaders × 12 samples", b.ev("(function(){var ls=window.__app.loaders();for(var i=0;i<ls.length;i++){for(var t=0;t<2400;t+=200){var v=window.__app.paramsAt(ls[i],t);for(var j=0;j<v.length;j++){if(!isFinite(v[j]))return false;}}}return true;})()"))

        # ---- round-3 additions: URL deep links ----
        b.go(base + "?loader=check-grid&t=600&size=200&guides=1&theme=light&speed=2")
        st = b.ev("window.__app.state()")
        check("URL params restore loader/t/size/guides/theme/speed",
              st.get("loader") == "check-grid" and abs(st.get("t", -1) - 600) < 1e-6 and st.get("size") == 200
              and st.get("guides") is True and st.get("theme") == "light" and st.get("speed") == 2, st)
        check("URL deep link is reflected in chrome and first paint",
              "200px" in (b.ev("document.getElementById('stage').style.getPropertyValue('--stage-size')") or "")
              and b.ev("document.body.getAttribute('data-theme')") == "light"
              and b.ev("document.querySelectorAll('#stage svg g.guides line').length") >= 20
              and b.ev("document.getElementById('chk-guides').checked") is True
              and b.ev("document.querySelectorAll('#sizeRow button.active').length") == 1)
        b.go(base + "?size=999&speed=7&theme=purple&guides=yes&loader=nope")
        st2 = b.ev("window.__app.state()")
        check("invalid URL params fall back to defaults",
              st2.get("size") == 300 and st2.get("speed") == 1 and st2.get("theme") == "dark"
              and st2.get("guides") is False and st2.get("loader") == "signal-wave", st2)

    finally:
        b.close()
        srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(1 for r in results if r["ok"])
    total = len(results)
    out = {
        "task": "signal-loader-lab",
        "checks_total": total,
        "passed": passed,
        "all_passed": passed == total,
        "checks": results,
        "reference_similarity": round(ref_sim, 4),
        "determinism_sha256": det_sha,
        "agg_hash_js": js_hash,
        "agg_hash_python": py_hash,
    }
    with open(os.path.join(ROOT, "verification-evidence.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(("ALL CHECKS PASSED (%d/%d)" % (passed, total)) if passed == total else ("CHECKS FAILED (%d/%d)" % (passed, total)))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
