"""Small cached fetch helper used while researching the seed data (not needed at runtime)."""
import hashlib, os, re, time
import requests

CACHE = os.path.join(os.path.dirname(__file__), "..", "_raw", "cache")
os.makedirs(CACHE, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (Masar Barra hackathon data research)"}


def fetch(url, tries=3, timeout=25):
    key = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest())
    if os.path.exists(key):
        return open(key, "rb").read()
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, headers=H, timeout=timeout)
            if r.status_code == 200:
                open(key, "wb").write(r.content)
                return r.content
            last = f"HTTP {r.status_code}"
        except Exception as e:  # network hiccup
            last = str(e)[:120]
        time.sleep(2 + 2 * i)
    raise RuntimeError(f"{url}: {last}")


def text(url):
    b = fetch(url)
    if b[:4] == b"%PDF":
        import pymupdf
        d = pymupdf.open(stream=b, filetype="pdf")
        return " ".join(p.get_text() for p in d)
    from bs4 import BeautifulSoup
    s = BeautifulSoup(b, "html.parser")
    for t in s(["script", "style", "nav", "header", "footer"]):
        t.decompose()
    return re.sub(r"\s+", " ", s.get_text(" ", strip=True))


def grep(url, keys, width=180, n=2):
    try:
        t = text(url)
    except Exception as e:
        print("!! FAIL", e)
        return
    print(f"\n== {url} ({len(t)} chars)")
    for k in keys:
        for m in list(re.finditer(k, t))[:n]:
            print(f"  > {k}: …{t[max(0, m.start()-width):m.start()+width]}…")
