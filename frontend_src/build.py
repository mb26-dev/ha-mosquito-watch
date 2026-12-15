"""Build custom_components/dengue_watch/frontend/mosquito-watch-card.js from frontend_src.

The logo comes from icon.txt, the small card icons from icons/*.svg (made by build_icons.py)
and are inlined as data URIs, so the card stays one file.
"""
import base64
import json
import pathlib

root = pathlib.Path(__file__).resolve().parent
src = (root / "card.src.js").read_text(encoding="utf-8")
assert src.count("/*__ICON__*/") == 1 and src.count("/*__ICONS__*/{}") == 1
icons = {p.stem: "data:image/svg+xml;base64," + base64.b64encode(p.read_bytes()).decode()
         for p in sorted((root / "icons").glob("*.svg"))}
out = src.replace("/*__ICON__*/", (root / "icon.txt").read_text().strip())
out = out.replace("/*__ICONS__*/{}", json.dumps(icons, separators=(",", ":")))
dst = root.parent / "custom_components" / "dengue_watch" / "frontend" / "mosquito-watch-card.js"
dst.write_text(out, encoding="utf-8")
print(dst.name, len(out), "bytes,", len(icons), "icons")
