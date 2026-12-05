"""Write the seed templates in scripts/seeds/part*.py to data/templates/<name>/{index.html, styles.css}.

    .venv/bin/python scripts/seed_templates.py
Existing hand-written templates are left alone unless --overwrite is given.
"""

import argparse
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

HEAD = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<link rel="stylesheet" href="styles.css">\n</head>\n<body>\n')
TOGGLE_JS = """<script>
document.querySelectorAll('[data-pf-toggle]').forEach(function (b) {
  b.addEventListener('click', function () {
    var t = document.querySelector('[data-pf-id="' + b.getAttribute('data-pf-toggle') + '"]');
    t.hidden = !t.hidden;
  });
});
</script>
"""
BASE_CSS = "* { box-sizing: border-box; }\nbody { margin: 0; font-family: system-ui, sans-serif; color: #111827; }\n"


def all_templates() -> dict:
    out = {}
    for part in ("part1", "part2", "part3", "part4"):
        mod = importlib.import_module(f"seeds.{part}")
        dup = set(out) & set(mod.TEMPLATES)
        assert not dup, f"duplicate template names: {dup}"
        out.update(mod.TEMPLATES)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "templates"))
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    written = 0
    for name, (body, css) in all_templates().items():
        d = Path(a.out) / name
        if d.exists() and not a.overwrite:
            continue
        d.mkdir(parents=True, exist_ok=True)
        html = HEAD + body.strip() + "\n" + (TOGGLE_JS if "data-pf-toggle" in body else "") + "</body>\n</html>\n"
        (d / "index.html").write_text(html)
        (d / "styles.css").write_text(BASE_CSS + css.lstrip())
        written += 1
    print(f"wrote {written} templates to {a.out}")


if __name__ == "__main__":
    main()
