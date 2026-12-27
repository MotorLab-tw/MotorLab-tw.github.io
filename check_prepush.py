# -*- coding: utf-8 -*-
"""推送前的固定檢查。

用法(在 repo 根目錄):
    PYTHONUTF8=1 python check_prepush.py            # 檢查「與 origin/main 相比改到的頁」的版面,其餘全站檢查
    PYTHONUTF8=1 python check_prepush.py --all      # 版面也檢查全站每一頁(較慢)

全部通過 → 離開碼 0;有任何一項沒過 → 離開碼 1。

檢查項目:
  [1] 三語字典      呼叫 check_i18n.py
  [2] 產物同步      重跑 build.py,產物不應該有任何變化(有變 = 改了來源沒重建,或手改了產物)
  [3] 每頁必備      lang、viewport、標題、說明、關鍵字、標準網址、三語對應 4 筆、社群預覽、
                    圖示、theme-color、結構化資料(能解析)、訪問統計、唯一的 h1、不引用外部資源
  [4] 網站地圖      格式、每筆都有對應的檔、可收錄的頁都有列、noindex 的頁沒有列、
                    每一頁都在 IndexNow 流程的觸發路徑裡
  [5] 保護欄位      既有頁的標題、h1、說明、標準網址與 origin/main 相比不可變;頁面不可被刪除
  [6] 版面          360 / 768 / 1280 三種寬度沒有橫向捲動(用本機的 Chrome 無頭模式)

選項:
  --base REF              比較基準,預設 origin/main
  --all                   版面檢查全站每一頁(預設只查改到的頁)
  --allow-protected PAT   這次是刻意改保護欄位的頁(可重複;用檔案路徑樣式,例如 'ja/about/*')
  --no-build              跳過 [2]
  --no-layout             跳過 [6]
"""
import argparse, datetime, fnmatch, glob, hashlib, http.server, io, json, os, re
import shutil, subprocess, sys, tempfile, threading
import xml.etree.ElementTree as ET

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

try:
    from bs4 import BeautifulSoup
except ImportError:
    print("錯誤:需要 beautifulsoup4。請執行: pip install beautifulsoup4 lxml")
    sys.exit(1)

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://motorlab-tw.github.io"
WIDTHS = (360, 768, 1280)
COUNTER_HOST = "gc.zgo.at"            # 訪問統計:唯一允許的外部程式
HREFLANGS = {"zh-TW", "en", "ja", "x-default"}

# 不是一般頁面,不套 [3] 的必備項目(index.src.html 是首頁的來源檔,不是上線的頁)
SPECIAL = {"404.html", "demo/app.html", "index.src.html"}

# 既有的版面橫向捲動(不是這次造成的)。(檔案, 寬度): 允許的最大像素
KNOWN_OVERFLOW = {
    # ("en/某頁/index.html", 768): 3,
}

CHROME_CANDIDATES = [
    os.environ.get("CHROME", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
]

failures = []          # (段落, 訊息)


def fail(section, msg):
    failures.append((section, msg))
    print(f"    ❌ {msg}")


def ok(msg):
    print(f"    ✅ {msg}")


def git(*args, binary=False):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    if binary:
        return r.returncode, r.stdout
    return r.returncode, r.stdout.decode("utf-8", "replace")


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def all_html():
    """工作目錄裡所有要上線的 html(已追蹤 + 還沒追蹤的新檔)。"""
    _, a = git("ls-files", "*.html")
    _, b = git("ls-files", "--others", "--exclude-standard", "*.html")
    files = sorted({f for f in (a + b).split("\n") if f and os.path.exists(os.path.join(ROOT, f))})
    return files


def is_verification_file(path, html):
    return "/" not in path and "google-site-verification" in html


def classify(path, soup, html):
    """回傳 'special' / 'redirect' / 'noindex' / 'page'。"""
    if path in SPECIAL or is_verification_file(path, html):
        return "special"
    if soup.find("meta", attrs={"http-equiv": re.compile("^refresh$", re.I)}):
        return "redirect"
    robots = soup.find("meta", attrs={"name": "robots"})
    if robots and "noindex" in (robots.get("content") or "").lower():
        return "noindex"
    return "page"


def url_of(path):
    if path == "index.html":
        return SITE + "/"
    if path.endswith("/index.html"):
        return SITE + "/" + path[: -len("index.html")]
    return SITE + "/" + path


def protected_fields(html):
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.get_text(strip=True) if soup.title else ""
    h1 = soup.find("h1")
    desc = soup.find("meta", attrs={"name": "description"})
    canon = soup.find("link", rel="canonical")
    return {
        "標題": title,
        "h1": h1.get_text(" ", strip=True) if h1 else "",
        "說明": (desc.get("content") or "") if desc else "",
        "標準網址": (canon.get("href") or "") if canon else "",
    }


# ---------------------------------------------------------------- [1]
def check_i18n():
    print("=== [1] 三語字典(check_i18n.py) ===")
    env = dict(os.environ, PYTHONUTF8="1")
    r = subprocess.run([sys.executable, "check_i18n.py"], cwd=ROOT, capture_output=True, env=env)
    out = r.stdout.decode("utf-8", "replace")
    if r.returncode == 0:
        ok("三語一致性檢查通過")
    else:
        for line in out.splitlines():
            if "❌" in line or line.strip().startswith("- "):
                print("    " + line.strip())
        fail("1", "check_i18n.py 沒有通過(詳見上面幾行,或單獨跑一次)")


# ---------------------------------------------------------------- [2]
def snapshot():
    files = all_html() + ["sitemap.xml"]
    h = {}
    for f in files:
        with open(os.path.join(ROOT, f), "rb") as fh:
            h[f] = hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()
    return h


def check_build():
    print("=== [2] 產物與來源同步(重跑 build.py) ===")
    before = snapshot()
    env = dict(os.environ, PYTHONUTF8="1")
    r = subprocess.run([sys.executable, "build.py"], cwd=ROOT, capture_output=True, env=env)
    if r.returncode != 0:
        tail = r.stdout.decode("utf-8", "replace").strip().splitlines()[-6:]
        for line in tail:
            print("    " + line)
        fail("2", "build.py 建置失敗")
        return
    after = snapshot()
    changed = sorted(f for f in set(before) | set(after) if before.get(f) != after.get(f))
    if changed:
        for f in changed[:15]:
            print(f"         - {f}")
        if len(changed) > 15:
            print(f"         … 共 {len(changed)} 個")
        fail("2", f"重建後有 {len(changed)} 個檔變了:來源改過但沒重建,或產物被手改。"
                  "工作目錄現在是重建後的內容,請看過差異再跑一次")
    else:
        ok("重建後產物沒有變化")


# ---------------------------------------------------------------- [3]
def check_pages(files):
    print("=== [3] 每頁必備項目 ===")
    info = {}
    bad = 0
    counts = {"page": 0, "noindex": 0, "redirect": 0, "special": 0}
    for f in files:
        html = read(f)
        soup = BeautifulSoup(html, "lxml")
        kind = classify(f, soup, html)
        counts[kind] += 1
        info[f] = {"kind": kind, "canonical": None}
        if kind in ("special", "redirect"):
            continue
        miss = []
        root = soup.find("html")
        if not root or root.get("lang") not in ("zh-TW", "en", "ja"):
            miss.append("html lang")
        if not soup.find("meta", attrs={"name": "viewport"}):
            miss.append("viewport")
        if not (soup.title and soup.title.get_text(strip=True)):
            miss.append("標題")
        for name, label in (("description", "說明"), ("keywords", "關鍵字"), ("theme-color", "theme-color")):
            m = soup.find("meta", attrs={"name": name})
            if not m or not (m.get("content") or "").strip():
                miss.append(label)
        canon = soup.find("link", rel="canonical")
        if not canon or not canon.get("href"):
            miss.append("標準網址")
        else:
            info[f]["canonical"] = canon["href"]
            if canon["href"] != url_of(f):
                miss.append(f"標準網址不是自己({canon['href']})")
        langs = [l.get("hreflang") for l in soup.find_all("link", rel="alternate") if l.get("hreflang")]
        if set(langs) != HREFLANGS or len(langs) != 4:
            miss.append(f"三語對應應為 4 筆(現在 {sorted(langs)})")
        for prop in ("og:title", "og:image"):
            if not soup.find("meta", attrs={"property": prop}):
                miss.append(prop)
        if not soup.find("meta", attrs={"name": "twitter:card"}):
            miss.append("twitter:card")
        if not soup.find("link", rel=re.compile("icon")):
            miss.append("網站圖示")
        lds = soup.find_all("script", type="application/ld+json")
        if not lds:
            miss.append("結構化資料")
        for i, s in enumerate(lds, 1):
            try:
                json.loads(s.string or s.get_text())
            except Exception as e:
                miss.append(f"結構化資料第 {i} 段無法解析({str(e)[:50]})")
        if "goatcounter" not in html:
            miss.append("訪問統計")
        n_h1 = len(soup.find_all("h1"))
        if n_h1 != 1:
            miss.append(f"h1 應為 1 個(現在 {n_h1})")
        ext = []
        for s in soup.find_all("script", src=True):
            if COUNTER_HOST not in s["src"] and re.match(r"(https?:)?//", s["src"]):
                ext.append(s["src"])
        for l in soup.find_all("link", rel="stylesheet"):
            if re.match(r"(https?:)?//", l.get("href", "")):
                ext.append(l["href"])
        if ext:
            miss.append("外部資源 " + ", ".join(ext[:3]))
        if miss:
            bad += 1
            fail("3", f"{f}: " + ";".join(miss))
    print(f"    一般頁面 {counts['page']}、noindex {counts['noindex']}、"
          f"轉址頁 {counts['redirect']}、不套用的特殊檔 {counts['special']}")
    if not bad:
        ok(f"{counts['page'] + counts['noindex']} 頁的必備項目都齊全")
    return info


# ---------------------------------------------------------------- [4]
def workflow_patterns():
    p = os.path.join(ROOT, ".github", "workflows", "indexnow.yml")
    if not os.path.exists(p):
        return None
    pats, in_paths = [], False
    for line in io.open(p, encoding="utf-8").read().splitlines():
        if re.match(r"\s*paths:\s*$", line):
            in_paths = True
            continue
        if in_paths:
            m = re.match(r"\s*-\s*'([^']+)'\s*$", line)
            if m:
                pats.append(m.group(1))
            elif line.strip() and not line.strip().startswith("#"):
                break
    return pats


def glob_to_re(pat):
    """GitHub Actions 的路徑樣式:** 可跨資料夾,* 不跨資料夾。"""
    out, i = "", 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pat.startswith("**", i):
            out += ".*"
            i += 2
        elif pat[i] == "*":
            out += "[^/]*"
            i += 1
        else:
            out += re.escape(pat[i])
            i += 1
    return re.compile("^" + out + "$")


def check_sitemap(info):
    print("=== [4] 網站地圖與 IndexNow 觸發路徑 ===")
    before = len(failures)
    try:
        tree = ET.parse(os.path.join(ROOT, "sitemap.xml"))
    except Exception as e:
        fail("4", f"sitemap.xml 無法解析:{e}")
        return
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    today = datetime.date.today().isoformat()
    locs = []
    for u in tree.getroot().findall("s:url", ns):
        loc = (u.findtext("s:loc", default="", namespaces=ns) or "").strip()
        lastmod = (u.findtext("s:lastmod", default="", namespaces=ns) or "").strip()
        locs.append(loc)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod):
            fail("4", f"lastmod 格式不對:{loc} → '{lastmod}'")
        elif lastmod > today:
            fail("4", f"lastmod 在未來:{loc} → {lastmod}")
    dup = sorted({l for l in locs if locs.count(l) > 1})
    for l in dup:
        fail("4", f"重複的網址:{l}")
    path_of = {}
    for loc in locs:
        if not loc.startswith(SITE + "/"):
            fail("4", f"不是本站的網址:{loc}")
            continue
        rel = loc[len(SITE) + 1:]
        f = (rel + "index.html") if (rel == "" or rel.endswith("/")) else rel
        path_of[loc] = f
        if f not in info:
            fail("4", f"sitemap 裡的網址沒有對應的檔:{loc}")
        elif info[f]["kind"] != "page":
            fail("4", f"sitemap 列了不該收錄的頁({info[f]['kind']}):{loc}")
    listed = set(path_of.values())
    for f, d in sorted(info.items()):
        if d["kind"] == "page" and f not in listed:
            fail("4", f"可收錄的頁沒有列進 sitemap:{f}")
    pats = workflow_patterns()
    if pats is None:
        fail("4", "找不到 .github/workflows/indexnow.yml")
    else:
        regs = [glob_to_re(p) for p in pats]
        for loc, f in sorted(path_of.items()):
            if not any(r.match(f) for r in regs):
                fail("4", f"IndexNow 觸發路徑沒有涵蓋:{f}(只改這一頁的推送不會通知搜尋引擎)")
    if len(failures) == before:
        ok(f"sitemap {len(locs)} 筆都正確,且都在 IndexNow 觸發路徑裡")


# ---------------------------------------------------------------- [5]
def changed_files(base):
    code, out = git("diff", "--name-status", base, "--", "*.html")
    if code != 0:
        return None
    res = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            res.append((parts[0][0], parts[-1]))
    _, new = git("ls-files", "--others", "--exclude-standard", "*.html")
    res += [("A", f) for f in new.split("\n") if f]
    return res


def check_protected(base, allow, info):
    print(f"=== [5] 保護欄位(與 {base} 相比) ===")
    ch = changed_files(base)
    if ch is None:
        fail("5", f"找不到比較基準 {base}(先 git fetch,或用 --base 指定)")
        return []
    before = len(failures)
    allowed_hits = 0
    n_mod = 0
    for status, f in ch:
        allowed = any(fnmatch.fnmatch(f, p) for p in allow)
        if status == "D":
            if allowed:
                allowed_hits += 1
                print(f"    ⚠ 已允許:刪除 {f}")
            else:
                fail("5", f"頁面被刪除(網址會失效):{f}")
            continue
        if status == "A" or f not in info or info[f]["kind"] in ("special", "redirect"):
            continue
        n_mod += 1
        code, old = git("show", f"{base}:{f}", binary=True)
        if code != 0:
            continue
        a = protected_fields(old.decode("utf-8", "replace"))
        b = protected_fields(read(f))
        for k in a:
            if a[k] != b[k]:
                if allowed:
                    allowed_hits += 1
                    print(f"    ⚠ 已允許:{f} 的{k}\n         舊:{a[k]}\n         新:{b[k]}")
                else:
                    fail("5", f"{f} 的{k}變了\n         舊:{a[k]}\n         新:{b[k]}")
    new_pages = [f for s, f in ch if s == "A"]
    print(f"    改到的既有頁 {n_mod}、新頁 {len(new_pages)}、已允許的變動 {allowed_hits}")
    if len(failures) == before:
        ok(f"除了已允許的 {allowed_hits} 項,既有頁的保護欄位都沒有變" if allowed_hits
           else "既有頁的標題、h1、說明、標準網址都沒有變")
    return [f for s, f in ch if s != "D"]


# ---------------------------------------------------------------- [6]
HARNESS = """<!doctype html><meta charset="utf-8"><title>prepush</title>
<body style="margin:0"><pre id="out">PENDING</pre><script>
const jobs = __JOBS__;
const res = [];
let done = 0;
function finish(){ document.getElementById('out').textContent = 'RESULT' + JSON.stringify(res) + 'END'; }
jobs.forEach(function(j){
  const f = document.createElement('iframe');
  f.style.cssText = 'border:0;display:block;width:' + j.w + 'px;height:900px';
  f.onload = function(){
    setTimeout(function(){
      let v = null, err = '';
      try {
        const d = f.contentDocument, e = d.documentElement;
        v = Math.max(e.scrollWidth, d.body ? d.body.scrollWidth : 0) - e.clientWidth;
      } catch (x) { err = String(x); }
      res.push({p: j.p, w: j.w, over: v, err: err});
      if (++done === jobs.length) finish();
    }, 1500);
  };
  f.src = '/' + j.p + '?prepush=' + j.w;
  document.body.appendChild(f);
});
</script>"""


def find_chrome():
    for c in CHROME_CANDIDATES:
        if c and os.path.exists(c):
            return c
    return None


def make_server(jobs_holder):
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=ROOT, **k)

        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path.startswith("/__prepush__"):
                body = HARNESS.replace("__JOBS__", json.dumps(jobs_holder["jobs"])).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                super().do_GET()

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def run_batch(chrome, port, budget):
    prof = tempfile.mkdtemp(prefix="prepush_chrome_")
    try:
        r = subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
             f"--user-data-dir={prof}", "--window-size=1400,1000",
             f"--virtual-time-budget={budget}", "--dump-dom",
             f"http://127.0.0.1:{port}/__prepush__"],
            capture_output=True, timeout=180)
        out = r.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        out = ""
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    m = re.search(r"RESULT(\[.*?\])END", out, re.S)
    if not m:
        return None
    return json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&"))


def check_layout(pages):
    print(f"=== [6] 版面:{' / '.join(map(str, WIDTHS))} 沒有橫向捲動 ===")
    if not pages:
        ok("沒有改到任何頁,不需要檢查(要查全站請加 --all)")
        return
    chrome = find_chrome()
    if not chrome:
        fail("6", "找不到 Chrome 或 Edge(可用環境變數 CHROME 指定路徑;要跳過請加 --no-layout)")
        return
    holder = {"jobs": []}
    srv = make_server(holder)
    port = srv.server_address[1]
    before = len(failures)
    measured = 0
    known_hits = 0
    try:
        BATCH = 8
        for i in range(0, len(pages), BATCH):
            chunk = pages[i:i + BATCH]
            holder["jobs"] = [{"p": p, "w": w} for p in chunk for w in WIDTHS]
            res = run_batch(chrome, port, 12000) or run_batch(chrome, port, 30000)
            if res is None:
                fail("6", f"量不到這一批(Chrome 沒有回結果):{chunk[0]} 等 {len(chunk)} 頁")
                continue
            for r in res:
                measured += 1
                if r["over"] is None:
                    fail("6", f"{r['p']} @{r['w']}:量不到({r['err'][:60]})")
                    continue
                limit = KNOWN_OVERFLOW.get((r["p"], r["w"]), 0)
                if r["over"] > limit:
                    fail("6", f"{r['p']} @{r['w']}:橫向超出 {r['over']}px")
                elif r["over"] > 0:
                    known_hits += 1
                    print(f"    ⚠ 既有的超出(已登記):{r['p']} @{r['w']} {r['over']}px")
            print(f"    … 已量 {min(i + BATCH, len(pages))}/{len(pages)} 頁", flush=True)
    finally:
        srv.shutdown()
    if len(failures) == before:
        ok(f"{len(pages)} 頁 × {len(WIDTHS)} 種寬度共 {measured} 次量測都沒有橫向捲動"
           + (f"(另有 {known_hits} 筆既有的已登記超出)" if known_hits else ""))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--allow-protected", action="append", default=[], metavar="PAT")
    ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--no-layout", action="store_true")
    a = ap.parse_args()

    skipped = []
    check_i18n()
    if a.no_build:
        skipped.append("[2] 產物同步")
    else:
        check_build()
    files = all_html()
    info = check_pages(files)
    check_sitemap(info)
    changed = check_protected(a.base, a.allow_protected, info)
    if a.no_layout:
        skipped.append("[6] 版面")
    else:
        layout_ok = lambda f: f in info and info[f]["kind"] in ("page", "noindex")
        pages = [f for f in (files if a.all else changed) if layout_ok(f)]
        check_layout(sorted(set(pages)))

    print()
    if skipped:
        print("⚠ 這次跳過:" + "、".join(skipped))
    if failures:
        by = {}
        for s, _ in failures:
            by[s] = by.get(s, 0) + 1
        print("❌ 推送前檢查未通過 —— " + "、".join(f"[{s}] {n} 項" for s, n in sorted(by.items())))
        sys.exit(1)
    print("✅ 推送前檢查通過。")


if __name__ == "__main__":
    main()
