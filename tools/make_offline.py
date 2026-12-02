"""Build a fully offline single-file viewer.

Embeds: the model (glTF JSON), the people data, and the three.js r160 modules (as data: URLs in
the import map), so the page needs no network and no web server — double-click to open.

Usage: python -I make_offline.py <web folder> <vendor three folder> <output html>
"""
import base64, json, os, posixpath, re, sys

def vendor_importmap(vendor):
    """Map 'three' and 'three/addons/*' specifiers to data: URLs; rewrite relative imports."""
    imports = {}
    def add(spec, path, rel_dir):
        src = open(path, encoding="utf-8").read()
        def fix(m):
            target = posixpath.normpath(posixpath.join(rel_dir, m.group(2)))
            return f"{m.group(1)}'three/addons/{target}'"
        src = re.sub(r"(from\s+)'(\.{1,2}/[^']+)'", fix, src)
        imports[spec] = "data:text/javascript;base64," + base64.b64encode(src.encode("utf-8")).decode("ascii")
    add("three", os.path.join(vendor, "build", "three.module.js"), "")
    jsm = os.path.join(vendor, "examples", "jsm")
    for root, _, files in os.walk(jsm):
        for f in files:
            if not f.endswith(".js"): continue
            rel = os.path.relpath(os.path.join(root, f), jsm).replace(os.sep, "/")
            add("three/addons/" + rel, os.path.join(root, f), posixpath.dirname(rel))
    return imports

def build(web, vendor, out):
    html = open(os.path.join(web, "index.html"), encoding="utf-8").read()
    gltf = open(os.path.join(web, "tower.gltf.json"), encoding="utf-8").read().replace("</", "<\\/")
    people = open(os.path.join(web, "people.json"), encoding="utf-8").read().replace("</", "<\\/")
    emb = ('<script type="application/json" id="emb-people">' + people + '</script>\n'
           '<script type="application/json" id="emb-gltf">' + gltf + '</script>\n')
    m = re.search(r'<script type="importmap">.*?</script>', html, re.S)
    assert m, "importmap not found"
    imap = '<script type="importmap">' + json.dumps({"imports": vendor_importmap(vendor)}) + '</script>'
    html = html[:m.start()] + emb + imap + html[m.end():]
    if not html.lstrip().lower().startswith("<!doctype"):
        html = "<!doctype html>\n" + html
    open(out, "w", encoding="utf-8").write(html)
    print(out, round(os.path.getsize(out) / 1e6, 2), "MB")

if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3])
