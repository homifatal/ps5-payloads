import hashlib, json, os, re, urllib.request

def get(url):
    headers = {"User-Agent": "payload-catalog"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return r.read()

payloads = []
with open("sources.json") as f:
    sources = json.load(f)

for s in sources:
    rel = json.loads(get(f"https://api.github.com/repos/{s['repo']}/releases/latest"))
    matches = [a for a in rel["assets"] if re.search(s["asset"], a["name"])]
    if len(matches) != 1:
        names = [a["name"] for a in rel["assets"]]
        raise SystemExit(f"{s['repo']}: 'asset' must match exactly one file, found {names}")
    asset = matches[0]
    url = asset["browser_download_url"]
    digest = asset.get("digest") or ""
    checksum = digest[7:] if digest.startswith("sha256:") else hashlib.sha256(get(url)).hexdigest()

    tag = rel["tag_name"]
    number = re.search(r"\d.*", tag)
    version = number.group() if number else rel["published_at"][:10].replace("-", ".")
    base = re.sub(r"[^a-z0-9]+", "-", s["name"].lower()).strip("-")
    ext = os.path.splitext(asset["name"])[1]

    payloads.append({
        "name": s["name"],
        "filename": f"{base}_v{version}{ext}",
        "url": url,
        "version": f"v{version}",
        "checksum": checksum,
        "last_update": rel["published_at"][:10],
        "source": f"https://github.com/{s['repo']}",
    })

with open("payloads.json", "w") as f:
    json.dump({"name": "My Payloads", "payloads": payloads}, f, indent=2)
    f.write("\n")
