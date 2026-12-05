"""Import third-party, permissively licensed layout examples as PixelFix templates (real-world eval set).

    git clone --depth 1 https://github.com/mdn/css-examples.git   data/realworld/src/mdn_css-examples
    git clone --depth 1 https://github.com/mdn/learning-area.git  data/realworld/src/mdn_learning-area
    .venv/bin/python scripts/import_realworld.py
    PIXELFIX_CHANNEL=chrome .venv/bin/python scripts/build_bench.py --templates data/realworld/templates \
        --out data/realworld/bench --all-eval

These pages were written by other people (MDN, CC0-1.0), so they test whether a repair policy
trained on our generated templates transfers to CSS it has never seen the style of. They are
EVAL-ONLY: never put them in a training set.

Conversion: keep the page's own CSS (for MDN "playable" demos, the CSS in the playable textarea),
keep the demo markup, drop scripts / editor scaffolding / external links, replace images with
same-size inline SVG placeholders (pages must be self-contained; the renderer blocks the network),
and tag elements with data-pf-id / data-pf-noovl / data-pf-long automatically. The contract keeps only
invariants the original satisfies everywhere, so generous tagging is safe.
Source files are only parsed as text; nothing from the cloned repos is executed.
"""

import json
import re
import subprocess
import sys
from html import escape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from seed_templates import HEAD  # noqa: E402

SRC = ROOT / "data" / "realworld" / "src"
OUT = ROOT / "data" / "realworld" / "templates"

REPOS = {
    "mdn_css-examples": {"url": "https://github.com/mdn/css-examples", "license": "CC0-1.0"},
    "mdn_learning-area": {"url": "https://github.com/mdn/learning-area", "license": "CC0-1.0"},
}

# name -> (repo, path, kind). kind: "doc" = whole <body>; "playable" = <section> demo + textarea CSS
MANIFEST = {
    "mdn_breadcrumb": ("mdn_css-examples", "css-cookbook/breadcrumb-navigation--download.html", "doc"),
    "mdn_card": ("mdn_css-examples", "css-cookbook/card--download.html", "doc"),
    "mdn_columns_flex": ("mdn_css-examples", "css-cookbook/columns-flexbox--download.html", "doc"),
    "mdn_columns_flex_wrap": ("mdn_css-examples", "css-cookbook/columns-flexbox-wrapping--download.html", "doc"),
    "mdn_columns_grid": ("mdn_css-examples", "css-cookbook/columns-grid--download.html", "doc"),
    "mdn_grid_wrapper": ("mdn_css-examples", "css-cookbook/grid-wrapper--download.html", "doc"),
    "mdn_list_badges": ("mdn_css-examples", "css-cookbook/list-group-badges--download.html", "doc"),
    "mdn_media_objects": ("mdn_css-examples", "css-cookbook/media-objects--download.html", "doc"),
    "mdn_pagination": ("mdn_css-examples", "css-cookbook/pagination--download.html", "doc"),
    "mdn_split_nav": ("mdn_css-examples", "css-cookbook/split-navigation--download.html", "doc"),
    "mdn_sticky_footer_flex": ("mdn_css-examples", "css-cookbook/sticky-footer-flexbox--download.html", "doc"),
    "mdn_fx_cards": ("mdn_css-examples", "flexbox/use-cases/cards.html", "playable"),
    "mdn_fx_input_button": ("mdn_css-examples", "flexbox/use-cases/input-button.html", "playable"),
    "mdn_fx_label_input_button": ("mdn_css-examples", "flexbox/use-cases/label-input-button.html", "playable"),
    "mdn_fx_media": ("mdn_css-examples", "flexbox/use-cases/media.html", "playable"),
    "mdn_fx_navigation": ("mdn_css-examples", "flexbox/use-cases/navigation.html", "playable"),
    "mdn_fx_navigation_flex": ("mdn_css-examples", "flexbox/use-cases/navigation-flex.html", "playable"),
    "mdn_rwd_flex": ("mdn_css-examples", "learn/rwd/flex-based-rwd.html", "doc"),
    "mdn_rwd_grid": ("mdn_css-examples", "learn/rwd/grid-based-rwd.html", "doc"),
    "mdn_rwd_float": ("mdn_css-examples", "learn/rwd/float-based-rwd.html", "doc"),
    "mdn_mq_grid": ("mdn_css-examples", "learn/media-queries/grid.html", "doc"),
    "mdn_mq_step3": ("mdn_css-examples", "learn/media-queries/step3.html", "doc"),
    "mdn_mq_max_width": ("mdn_css-examples", "learn/media-queries/max-width.html", "doc"),
    "mdn_mq_step2": ("mdn_css-examples", "learn/media-queries/step2.html", "doc"),
    "mdn_mq_and": ("mdn_css-examples", "learn/media-queries/and.html", "doc"),
    "mdn_mq_or": ("mdn_css-examples", "learn/media-queries/or.html", "doc"),
    "mdn_rwd_type": ("mdn_css-examples", "learn/rwd/type-rwd.html", "doc"),
    "mdn_media_objects_fallback": ("mdn_css-examples", "css-cookbook/media-objects-fallback--download.html", "doc"),
    "mdn_vf_sample_page": ("mdn_css-examples", "variable-fonts/sample-page.html", "doc"),
    "mdn_layers_media_order": ("mdn_css-examples", "learn/layers/media-order.html", "doc"),
    "mdn_tabbed_info_box": ("mdn_learning-area", "css/css-layout/practical-positioning-examples/tabbed-info-box.html", "doc"),
    "mdn_fixed_info_box": ("mdn_learning-area", "css/css-layout/practical-positioning-examples/fixed-info-box.html", "doc"),
}

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
DROP = {"script", "textarea", "link", "meta", "title", "noscript", "iframe", "video", "audio", "object"}
UNTRACKED = {"br", "hr", "wbr", "b", "i", "em", "strong", "small", "code", "abbr", "sup", "sub", "svg", "path",
             "option", "source", "col", "colgroup", "tbody", "thead", "tfoot"}
LONG_TAIL = " with considerably longer wording that a translator or a real user might reasonably enter"
MAX_TRACKED = 60


class Node:
    def __init__(self, tag, attrs, parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []

    def elements(self):
        return [c for c in self.children if isinstance(c, Node)]

    def text(self):
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)

    def walk(self):
        yield self
        for c in self.elements():
            yield from c.walk()


class TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.root = Node("#root", {})
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)

    def handle_entityref(self, name):
        self.cur.children.append(f"&{name};")

    def handle_charref(self, name):
        self.cur.children.append(f"&#{name};")


def parse(html: str) -> Node:
    tb = TreeBuilder()
    tb.feed(html)
    return tb.root


def find(node: Node, tag: str, pred=lambda n: True):
    return next((n for n in node.walk() if n.tag == tag and pred(n)), None)


def placeholder(attrs: dict) -> str:
    def px(v, d):
        m = re.match(r"\s*(\d+)", str(v or ""))
        return int(m.group(1)) if m else d
    w, h = px(attrs.get("width"), 300), px(attrs.get("height"), 200)
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}'>"
           f"<rect width='100%' height='100%' fill='#cbd5e1'/></svg>")
    return "data:image/svg+xml," + svg.replace("<", "%3C").replace(">", "%3E").replace("#", "%23").replace("'", "%27")


def clean(node: Node) -> None:
    keep = []
    for c in node.children:
        if isinstance(c, Node):
            cls = c.attrs.get("class") or ""
            if c.tag in DROP or "playable" in cls:
                continue
            if c.tag == "img":
                c.attrs["src"] = placeholder(c.attrs)
                c.attrs.pop("srcset", None)
            if c.tag == "a" and "href" in c.attrs:
                c.attrs["href"] = "#"
            clean(c)
        keep.append(c)
    node.children = keep


def tag_tree(body: Node) -> tuple[int, int]:
    """Add data-pf-id to elements, data-pf-noovl to tracked siblings, data-pf-long to short text leaves."""
    cands = [n for n in body.walk() if n is not body and n.tag not in UNTRACKED and not n.tag.startswith("#")]
    if len(cands) > MAX_TRACKED:  # keep structure (classed elements) and visible leaves
        pri = [n for n in cands if n.attrs.get("class") or not n.elements()]
        cands = (pri or cands)[:MAX_TRACKED]
    counts, tracked = {}, set()
    for n in cands:
        counts[n.tag] = counts.get(n.tag, 0) + 1
        n.attrs["data-pf-id"] = f"{n.tag}{counts[n.tag]}"
        tracked.add(id(n))
    longs = 0
    for n in cands:
        sibs = [c for c in (n.parent.elements() if n.parent else []) if id(c) in tracked]
        if len(sibs) >= 2 and n.parent is not None and n.parent is not body.parent:
            n.attrs["data-pf-noovl"] = n.parent.attrs.get("data-pf-id", "root") + "_kids"
        txt = re.sub(r"\s+", " ", n.text()).strip()
        if not n.elements() and 0 < len(txt) <= 60 and "&" not in txt and n.tag not in ("button", "input", "select"):
            n.attrs["data-pf-long"] = txt + LONG_TAIL
            longs += 1
    return len(cands), longs


def emit(node: Node) -> str:
    out = []
    for c in node.children:
        if isinstance(c, str):
            out.append(c)
            continue
        attrs = "".join(f' {k}="{escape(v, quote=True)}"' if v is not None else f" {k}" for k, v in c.attrs.items())
        out.append(f"<{c.tag}{attrs}>")
        if c.tag not in VOID:
            out.append(emit(c) + f"</{c.tag}>")
    return "".join(out)


def strip_scaffold_css(css: str) -> str:
    """Remove rules that style MDN's editor scaffolding (textareas, playable buttons)."""
    def keep(m):
        sel = m.group(1)
        return "" if re.search(r"textarea|playable|\.editable", sel) else m.group(0)
    return re.sub(r"([^{}@]+)\{[^{}]*\}", keep, css)


def convert(repo: str, rel: str, kind: str) -> tuple[str, str, dict]:
    raw = (SRC / repo / rel).read_text()
    tree = parse(raw)
    styles = [n for n in tree.walk() if n.tag == "style"]
    css = "\n".join(s.text() for s in styles if "editable" not in (s.attrs.get("class") or ""))
    body = find(tree, "body") or tree
    if kind == "playable":
        ta = find(tree, "textarea", lambda n: "playable-css" in (n.attrs.get("class") or ""))
        css += "\n" + (ta.text() if ta else "")
        demo = find(body, "section") or body
    else:
        demo = body
    for s in styles:
        if s.parent:
            s.parent.children = [c for c in s.parent.children if c is not s]
    clean(demo)
    wrapper = Node("#root", {})
    wrapper.children = demo.children if demo is not body or kind == "doc" else demo.children
    n_tracked, n_long = tag_tree(wrapper)
    css = strip_scaffold_css(css)
    css = re.sub(r"url\([^)]*\)", "none", css)  # no external assets
    css = re.sub(r"\n\s*\n+", "\n", css).strip() + "\n"
    return emit(wrapper).strip(), css, {"tracked": n_tracked, "long_variants": n_long}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    commits = {}
    for repo in REPOS:
        try:
            commits[repo] = subprocess.run(["git", "-C", str(SRC / repo), "rev-parse", "HEAD"], capture_output=True,
                                           text=True, check=True).stdout.strip()
        except Exception:
            commits[repo] = None
    manifest = {}
    for name, (repo, rel, kind) in MANIFEST.items():
        if not (SRC / repo / rel).exists():
            print(f"skip {name}: {repo}/{rel} not found")
            continue
        body, css, stats = convert(repo, rel, kind)
        src_note = f"Source: {REPOS[repo]['url']}/blob/{commits[repo] or 'main'}/{rel} ({REPOS[repo]['license']})"
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(HEAD + f"<!-- {src_note}; converted for PixelFix -->\n" + body + "\n</body>\n</html>\n")
        (d / "styles.css").write_text(f"/* {src_note}; converted for PixelFix */\n" + css)
        manifest[name] = {"repo": REPOS[repo]["url"], "commit": commits[repo], "path": rel,
                          "license": REPOS[repo]["license"], "kind": kind, **stats}
        print(f"{name}: {stats}")
    (OUT.parent / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {len(manifest)} templates to {OUT}")


if __name__ == "__main__":
    main()
