"""Convert a .glb into a self-contained glTF JSON (binary chunk embedded as a base64 data URI)."""
import base64, json, struct, sys

def convert(src, dst):
    data = open(src, "rb").read()
    magic, version, length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67, "not a GLB file"
    off = 12; doc = None; binchunk = None
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        chunk = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A: doc = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942: binchunk = chunk
        off += 8 + clen
    for b in doc.get("buffers", []):
        if "uri" not in b and not b.get("extensions", {}).get("EXT_meshopt_compression", {}).get("fallback"):
            b["uri"] = "data:application/octet-stream;base64," + base64.b64encode(binchunk).decode("ascii")
            break
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))

if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
