#!/usr/bin/env python3
"""SVG test, step 2: objective checks and PNG rendering. Run with the .venv-build python.

For every results/svg/<model>/<prompt>/drawing.svg (and results/svg_rerun) it writes render.png and check.json.
Failures are recorded, never fixed. The SVG is shown to Chromium as an <img> (so scripts and network are off).
Env: PLAYWRIGHT_BROWSERS_PATH must point at qwen-bench/.pw-browsers.
"""
import base64, glob, json, os, sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 960, 720
PAGE = ("<html><body style='margin:0;background:#fff'><img id='d' style='width:%dpx;height:%dpx;object-fit:contain;"
        "display:block;background:#fff' src='data:image/svg+xml;base64,%%s'></body></html>") % (W, H)


def xml_check(path):
    data = open(path, "rb").read()
    out = {"svg_bytes": len(data), "xml_valid": False, "xml_error": "", "root_is_svg": False, "has_viewbox": False,
           "viewbox": "", "element_count": 0, "has_script": b"<script" in data.lower(),
           "has_external_ref": (b"http://" in data.replace(b"http://www.w3.org", b"")) or (b"https://" in data),
           "has_text": False}
    if not data.strip():
        out["xml_error"] = "empty file"
        return out
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        out["xml_error"] = str(e)
        return out
    out["xml_valid"] = True
    tag = root.tag
    out["root_is_svg"] = tag == "svg" or tag == "{http://www.w3.org/2000/svg}svg"
    vb = root.attrib.get("viewBox", "")
    out["has_viewbox"] = bool(vb.strip())
    out["viewbox"] = vb
    els = list(root.iter())
    out["element_count"] = len(els)
    out["has_text"] = any(e.tag.endswith("}text") or e.tag == "text" for e in els)
    return out


def main():
    from playwright.sync_api import sync_playwright
    files = sorted(glob.glob(os.path.join(HERE, "results", "svg", "*", "*", "drawing.svg")) +
                   glob.glob(os.path.join(HERE, "results", "svg_rerun", "*", "*", "drawing.svg")))
    with sync_playwright() as p:
        br = p.chromium.launch()
        for f in files:
            d = os.path.dirname(f)
            chk = xml_check(f)
            chk["renders"] = False
            chk["render_error"] = ""
            if chk["svg_bytes"] > 0:
                try:
                    ctx = br.new_context(viewport={"width": W, "height": H}, offline=True)
                    pg = ctx.new_page()
                    b64 = base64.b64encode(open(f, "rb").read()).decode()
                    pg.set_content(PAGE % b64)
                    pg.wait_for_function("document.getElementById('d').complete", timeout=10000)
                    ok = pg.evaluate("document.getElementById('d').naturalWidth > 0")
                    if ok:
                        pg.screenshot(path=os.path.join(d, "render.png"))
                        chk["renders"] = True
                    else:
                        chk["render_error"] = "browser could not decode the SVG as an image"
                    ctx.close()
                except Exception as e:  # recorded, not fixed
                    chk["render_error"] = repr(e)[:200]
            else:
                chk["render_error"] = "no SVG extracted"
            json.dump(chk, open(os.path.join(d, "check.json"), "w"), indent=1)
            print(os.path.relpath(d, HERE), "xml", chk["xml_valid"], "viewBox", chk["has_viewbox"], "renders", chk["renders"], file=sys.stderr)
        br.close()


if __name__ == "__main__":
    main()
