import base64, hashlib, io, json, os, re, urllib.request
from PIL import Image

def get(url):
    headers = {"User-Agent": "payload-catalog"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return r.read()

def make_icon(url):
    # A project's own icons.json is already in the right format
    if url.endswith(".json"):
        uri = next(iter(json.loads(get(url))["icons"].values()))
        if len(uri) > 12288:
            raise ValueError("icon too large")
        return uri
    image = Image.open(io.BytesIO(get(url))).convert("RGBA")
    # Shrink until it fits Payload Manager's 12,288 character limit
    for size in (128, 96, 72, 56, 40):
        small = image.copy()
        small.thumbnail((size, size))
        out = io.BytesIO()
        small.quantize(colors=128, method=Image.Quantize.FASTOCTREE).save(out, "PNG", optimize=True)
        uri = "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()
        if len(uri) <= 12288:
            return uri
    raise ValueError("icon too large")

payloads, icons = [], {}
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

    item = {
        "name": s["name"],
        "filename": f"{base}_v{version}{ext}",
        "url": url,
        "version": f"v{version}",
        "checksum": checksum,
        "last_update": rel["published_at"][:10],
        "source": f"https://github.com/{s['repo']}",
        "author": s["repo"].split("/")[0],
        "description": json.loads(get(f"https://api.github.com/repos/{s['repo']}"))["description"] or s.get("description", ""),        "details_url": f"https://raw.githubusercontent.com/{s['repo']}/HEAD/README.md",
    }
    if s.get("icon"):
        try:
            icons[base] = make_icon(s["icon"])
            item["icon_key"] = base
        except Exception as e:
            print(f"::warning::No icon for {s['name']}: {e}")
    payloads.append(item)

with open("icons.json", "w") as f:
    json.dump({"icons": icons}, f, indent=2)
    f.write("\n")
with open("payloads.json", "w") as f:
    json.dump({"name": "ESSENTIALS", "icons_url": "icons.json", "payloads": payloads}, f, indent=2)
    f.write("\n")
