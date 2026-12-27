"""Build the alternate edition from this release's verified standard package."""
import base64, hashlib, io, json, os, re, shutil, struct, subprocess, sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
def check(ok, message):
    if not ok:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def patch_code(data, name):
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    for before, after in json.loads((HERE / (name + ".json")).read_text("utf-8")):
        check(text.count(before) == 1, "Review artwork layout changes in " + name)
        text = text.replace(before, after, 1)
    if name != "launcher" or "AIRPORT_PNG" in text:
        compile(text, name, "exec")
    return text.encode()

def repack(source, changes):
    check(set(changes) <= set(source.namelist()), "Missing program file")
    buf = io.BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED, compresslevel=5) as z:
        for n in source.namelist():
            z.writestr(n, changes[n] if n in changes else source.read(n))
    with ZipFile(buf) as z:
        check(z.namelist() == source.namelist() and not z.testzip(), "Invalid payload")
        for n in z.namelist():
            check(z.read(n) == (changes[n] if n in changes else source.read(n)), n)
    return buf.getvalue()

def build(exe, repo, tag):
    def edit(z):
        name, = [n for n in z.namelist() if n.endswith("/Starta-Vampire-Night-snabbare.pyw")]
        setup, = [n for n in z.namelist() if n.endswith("setup.pyw")]
        image, = [n for n in z.namelist() if n.endswith("outputs/castle.png")]
        return {name:patch_code(z.read(name),"Starta-Vampire-Night-snabbare"),
                setup:patch_code(z.read(setup),"setup"), image:bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c49444154789c63109250030000900051047c7e930000000049454e44ae426082")}
    data = exe.read_bytes()
    signature, start, digest = struct.unpack("<8sQ16s",data[-32:])
    check(signature==b"VPN3ZIP1" and sha(data[start:-32])[:16].encode()==digest,"Bad installer trailer")
    with ZipFile(exe) as z, ZipFile(io.BytesIO(z.read("Source.zip"))) as src:
        changes = edit(z)
        changes["Source.zip"] = repack(src,edit(src))
        payload = repack(z,changes)
    out = exe.with_name("No-Artwork-"+exe.name)
    out.write_bytes(data[:start]+payload+struct.pack("<8sQ16s",signature,start,sha(payload)[:16].encode()))
    with ZipFile(out) as z:
        check(not z.testzip() and b'NO_ARTWORK_EDITION = True' in z.read("setup.pyw"),"Edition check")

if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3])
    print("Verified No-Artwork package")

