"""Check that source URLs answer and print their page titles. Usage: python check_urls.py <file with one URL per line>"""
import sys, concurrent.futures as cf
import requests
from bs4 import BeautifulSoup

H = {"User-Agent": "Mozilla/5.0 (Masar Barra hackathon data check)"}


def check(u):
    try:
        r = requests.get(u, headers=H, timeout=30, allow_redirects=True)
        if r.content[:4] == b"%PDF":
            return u, r.status_code, "PDF"
        t = BeautifulSoup(r.content, "html.parser").title
        return u, r.status_code, (t.get_text(strip=True)[:70] if t else "?")
    except Exception as e:
        return u, "ERR", type(e).__name__


if __name__ == "__main__":
    urls = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip().startswith("http")]
    with cf.ThreadPoolExecutor(6) as ex:
        for u, s, t in ex.map(check, urls):
            print(f"{s}\t{t}\t{u}", flush=True)
