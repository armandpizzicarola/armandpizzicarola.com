#!/usr/bin/env python3
"""Tell IndexNow search engines (Bing, Yandex, Naver, Seznam...) which pages changed.

Usage:  python3 indexnow.py            # pages changed in the last commit (HEAD~1..HEAD)
        python3 indexnow.py A..B       # pages changed in a git range
        python3 indexnow.py --all      # every URL in docs/sitemap.xml

Run it only once the pages are live: engines fetch them, and the key file, right away.
The GitHub workflow .github/workflows/indexnow.yml runs it after each Pages deploy.
"""
import json, pathlib, re, subprocess, sys, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).parent
SITE = json.loads((ROOT / "site.json").read_text())
BASE = SITE["url"].rstrip("/")
KEY = SITE["indexnow_key"]


def changed_urls(rng):
    out = subprocess.run(
        ["git", "diff", "--name-only", rng, "--", "docs/"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.split()
    urls = []
    for f in out:
        m = re.fullmatch(r"docs/(.*?)index\.html", f)
        if m:
            urls.append(f"{BASE}/{m.group(1)}")
    return urls


def sitemap_urls():
    return re.findall(r"<loc>(.*?)</loc>", (ROOT / "docs/sitemap.xml").read_text())


arg = sys.argv[1] if len(sys.argv) > 1 else "HEAD~1..HEAD"
urls = sitemap_urls() if arg == "--all" else changed_urls(arg)
if not urls:
    print("No changed pages; nothing to submit.")
    sys.exit(0)

body = {
    "host": urllib.parse.urlparse(BASE).netloc,
    "key": KEY,
    "keyLocation": f"{BASE}/{KEY}.txt",
    "urlList": urls,
}
req = urllib.request.Request(
    "https://api.indexnow.org/indexnow",
    data=json.dumps(body).encode(),
    headers={"Content-Type": "application/json; charset=utf-8"},
)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print(f"IndexNow {r.status}: submitted {len(urls)} URL(s)")
except urllib.error.HTTPError as e:
    # 200/202 mean accepted; 403 = key file not reachable yet, 422 = URLs not on this host
    print(f"IndexNow {e.code}: {e.read().decode(errors='replace')[:300]}")
    sys.exit(1)
for u in urls:
    print(" ", u)
