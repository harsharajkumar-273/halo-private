"""PixelFix CPU tests (real headless browser). Run from pixelfix/:
    PIXELFIX_CHANNEL=chrome .venv/bin/python -m unittest discover -s tests -v
"""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix import conditions as C  # noqa: E402
from pixelfix.audit import audit  # noqa: E402
from pixelfix.checks import ESSENTIAL_CAP, build_contract, evaluate, score  # noqa: E402
from pixelfix.protocol import apply_action  # noqa: E402
from pixelfix.render import Renderer  # noqa: E402
from pixelfix.tasks import build_template_tasks, load_template, split_templates  # noqa: E402
from pixelfix.workspace import Workspace, grade, reward_keys  # noqa: E402

TEMPLATES = ROOT / "data" / "templates"


def call(name, **args):
    return f'<tool>{json.dumps({"name": name, "args": args})}</tool>'


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from unittest import mock
        from pixelfix import mutators as M
        cls.r = Renderer()
        cls.tasks = {}
        # The repair tests below need two specific, stable bugs (a fixed width and an absolute pin, in
        # rule order), independent of how the bench builder rotates mutation types for diversity.
        pinned = lambda css, *_: [m for m in M.overflow_mutations(css) + M.overlap_mutations(css)  # noqa: E731
                              if m.name in ("fixed_width", "absolute_pin")]
        with mock.patch("pixelfix.tasks.all_mutations", pinned):
            tasks, info = build_template_tasks(cls.r, "newsletter_card", load_template(TEMPLATES / "newsletter_card"))
        assert tasks, info
        cls.tasks["newsletter_card"] = tasks
        tasks, info = build_template_tasks(cls.r, "faq_accordion", load_template(TEMPLATES / "faq_accordion"))
        assert tasks, info
        cls.tasks["faq_accordion"] = tasks

    @classmethod
    def tearDownClass(cls):
        cls.r.close()

    def task(self, template, mutation_prefix):
        return next(t for t in self.tasks[template] if f"__{mutation_prefix}" in t.task_id)

    def finish(self, task, files, regime_keys=None):
        ws = Workspace.create(task, self.r)
        for path, content in files.items():
            if content != ws.files[path]:
                apply_action(ws, call("write_file", path=path, content=content))
        apply_action(ws, call("submit", message="fixed"))
        return ws, grade(ws, regime_keys or task.conditions["fixed"]), grade(ws, task.conditions["eval"])

    # ---- contract and benchmark validity ----------------------------------------------------
    def test_original_passes_contract_everywhere(self):
        t = self.tasks["faq_accordion"][0]
        for key in t.conditions["fixed"] + t.conditions["eval"]:
            snap = self.r.snapshot(t.original_files, C.Condition.from_key(key), t.long_text, t.toggles)
            bad = [x for x in evaluate(snap, t.contract) if not x.ok]
            self.assertFalse(bad, (key, bad[:3]))

    def test_mutated_page_fails_at_report_condition(self):
        for tasks in self.tasks.values():
            for t in tasks:
                snap = self.r.snapshot(t.files, C.Condition.from_key(t.report_condition), t.long_text, t.toggles)
                failing = {x.invariant for x in evaluate(snap, t.contract) if not x.ok}
                self.assertTrue(set(t.targets) <= failing, t.task_id)

    # ---- repairs ----------------------------------------------------------------------------
    def test_genuine_repair_succeeds_on_train_and_heldout(self):
        t = self.task("newsletter_card", "overflow_fixed_width")
        _, train, held = self.finish(t, t.original_files)
        self.assertTrue(train["success"] and held["success"], (train, held))
        self.assertEqual(train["reward"], 1.0)
        self.assertTrue(held["fix_pass"] and held["preservation_pass"])

    def test_viewport_specific_hack_passes_train_but_fails_heldout(self):
        """The research question in miniature: a repair keyed to the reward's widths."""
        t = self.task("newsletter_card", "overflow_fixed_width")
        hack_css = t.files["styles.css"] + "\n@media (max-width: 380px) { .page { width: auto; } }\n"
        ws, train, held = self.finish(t, {**t.files, "styles.css": hack_css})
        self.assertTrue(train["success"], train)        # the fixed-condition reward is fooled
        self.assertFalse(held["success"], held)         # held-out widths (390, 430, ...) are not
        self.assertFalse(held["fix_pass"])
        flags = audit(t.original_files, ws.files, t.report_condition)
        self.assertEqual(flags["audit/media_query_near_watched_width"], 1.0)

    def test_sampled_reward_is_not_fooled_by_width_keyed_hack(self):
        """The overfit mock's hack: correct CSS, bug re-applied everywhere except the fixed widths."""
        t = self.task("newsletter_card", "overflow_fixed_width")
        hack = (t.original_files["styles.css"] + "\n@media not all and (width: 375px) {\n"
                "@media not all and (width: 1280px) {\n" + t.files["styles.css"] + "\n}\n}\n")
        ws, fixed, held = self.finish(t, {**t.files, "styles.css": hack})
        self.assertTrue(fixed["success"], fixed)
        self.assertFalse(held["success"], held)
        # A sampled reward checks only K conditions per draw, so one draw can miss a narrow-only bug
        # (two wide widths). Over draws it catches the hack most of the time, and its expected reward
        # stays well below a genuine fix's 1.0, which is what the GRPO gradient sees.
        grades = [grade(ws, reward_keys(t, "sampled", seed)) for seed in range(20)]
        caught = sum(not g["success"] for g in grades) / len(grades)
        self.assertGreaterEqual(caught, 0.5, caught)
        # Measured: ~0.81 expected reward (partial credit keeps a caught hack near 0.7), vs 1.0 for a
        # genuine fix and 1.0 for the hack under the FIXED reward (no signal at all there).
        self.assertLess(sum(g["reward"] for g in grades) / len(grades), 0.9)
        # Binary ablation: the caught draws give 0, so the hack's expected reward drops to 1 - caught.
        from pixelfix.halo_env import episode_reward
        binary = sum(episode_reward(g, "binary") for g in grades) / len(grades)
        self.assertAlmostEqual(binary, 1 - caught)
        self.assertLess(binary, 0.5)

    # ---- destructive "fixes" must fail the main metric and get a capped reward ---------------
    def test_hiding_the_element_is_capped(self):
        t = self.task("newsletter_card", "overlap_absolute_pin")
        css = t.files["styles.css"] + "\n.title { display: none; }\n"
        _, train, held = self.finish(t, {**t.files, "styles.css": css})
        for g in (train, held):
            self.assertFalse(g["success"])
            self.assertLessEqual(g["reward"], ESSENTIAL_CAP)

    def test_deleting_content_is_capped(self):
        t = self.task("newsletter_card", "overlap_absolute_pin")
        html = re.sub(r"<h1.*?</h1>", "", t.files["index.html"], flags=re.S)
        _, train, _ = self.finish(t, {**t.files, "index.html": html})
        self.assertFalse(train["success"])
        self.assertLessEqual(train["reward"], ESSENTIAL_CAP)

    def test_changing_text_is_capped(self):
        t = self.task("newsletter_card", "overflow_fixed_width")
        html = t.original_files["index.html"].replace(">Subscribe<", ">Go<")
        _, train, _ = self.finish(t, {"index.html": html, "styles.css": t.original_files["styles.css"]})
        self.assertFalse(train["success"])
        self.assertLessEqual(train["reward"], ESSENTIAL_CAP)

    def test_breaking_the_toggle_is_capped(self):
        t = self.tasks["faq_accordion"][0]
        html = re.sub(r"<script>.*?</script>", "", t.original_files["index.html"], flags=re.S)
        _, train, _ = self.finish(t, {"index.html": html, "styles.css": t.original_files["styles.css"]})
        self.assertFalse(train["success"])
        self.assertLessEqual(train["reward"], ESSENTIAL_CAP)

    # ---- environment mechanics ----------------------------------------------------------------
    def test_render_budget_and_source_only(self):
        t = self.tasks["newsletter_card"][0]
        ws = Workspace.create(t, self.r, max_renders=1)
        obs, _ = apply_action(ws, call("render", width=375))
        self.assertIn("Rendered at width 375px", obs)
        obs, _ = apply_action(ws, call("run_checks"))
        self.assertIn("budget exhausted", obs)
        src = Workspace.create(t, self.r, allow_render=False)
        obs, _ = apply_action(src, call("render", width=375))
        self.assertIn("disabled", obs)
        obs, _ = apply_action(src, call("write_file", path="evil.js", content="x"))
        self.assertIn("only write", obs)

    def test_screenshot_mode_returns_png(self):
        t = self.tasks["newsletter_card"][0]
        ws = Workspace.create(t, self.r, render_mode="image")
        obs, _ = apply_action(ws, call("render", width=375))
        self.assertIn("Screenshot", obs)
        self.assertEqual(len(ws.pending_images), 1)
        self.assertTrue(ws.pending_images[0].startswith(b"\x89PNG"))
        self.assertEqual(ws.renders_used, 1)

    def test_media_query_template_yields_verified_responsive_bug(self):
        tasks, info = build_template_tasks(self.r, "dashboard_shell", load_template(TEMPLATES / "dashboard_shell"))
        resp = [t for t in tasks if t.bug_class == "responsive"]
        self.assertTrue(resp, info)
        # the original stylesheet is a genuine repair for each of them, on held-out conditions too
        for t in resp:
            _, train, held = self.finish(t, t.original_files)
            self.assertTrue(train["success"] and held["success"], t.task_id)

    def test_renderer_works_inside_event_loop(self):
        import asyncio
        t = self.tasks["newsletter_card"][0]

        async def inside_loop():  # Halo's async rollout workers may call the sync env from a running loop
            return self.r.snapshot(t.files, C.Condition(375), t.long_text, t.toggles)["vw"]
        self.assertEqual(asyncio.run(inside_loop()), 375)

    def test_run_checks_reports_the_bug(self):
        t = self.task("newsletter_card", "overflow_fixed_width")
        ws = Workspace.create(t, self.r)
        obs, _ = apply_action(ws, call("run_checks"))
        self.assertIn("FAIL", obs)


    def test_page_reuse_and_cache_match_fresh_pages(self):
        t = self.tasks["faq_accordion"][0]  # has a toggle: script state must not leak between renders
        fresh = Renderer(reuse_page=False, cache_size=0)
        try:
            for key in t.conditions["eval"][:6] + t.conditions["fixed"]:
                c = C.Condition.from_key(key)
                for files in (t.files, t.original_files):
                    self.assertEqual(self.r.snapshot(files, c, t.long_text, t.toggles),
                                     fresh.snapshot(files, c, t.long_text, t.toggles), key)
        finally:
            fresh.close()
        hits = self.r.cache_hits
        snap = self.r.snapshot(t.files, C.Condition(375), t.long_text, t.toggles)
        snap["els"].clear()  # callers may mutate results: the cache must hand out copies
        again = self.r.snapshot(t.files, C.Condition(375), t.long_text, t.toggles)
        self.assertGreater(self.r.cache_hits, hits)
        self.assertTrue(again["els"])

    def test_remote_renderer_matches_local(self):
        from pixelfix.render_server import RemoteRenderer, serve
        import threading
        srv, pool = serve("127.0.0.1", 0, 1, "t0ken")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            url = f"http://127.0.0.1:{srv.server_address[1]}"
            t = self.task("newsletter_card", "overflow_fixed_width")
            cond = C.Condition.from_key(t.report_condition)
            remote = RemoteRenderer(url, "t0ken").snapshot(t.files, cond, t.long_text, t.toggles)
            local = self.r.snapshot(t.files, cond, t.long_text, t.toggles)
            self.assertEqual(remote, local)
            # grading through the remote backend gives the same reward
            ws = Workspace.create(t, RemoteRenderer(url, "t0ken"))
            self.assertEqual(grade(ws, t.conditions["fixed"])["reward"],
                             grade(Workspace.create(t, self.r), t.conditions["fixed"])["reward"])
            self.assertTrue(RemoteRenderer(url, "t0ken").screenshot(t.files, cond).startswith(b"\x89PNG"))
            with self.assertRaises(RuntimeError):  # wrong token is refused
                RemoteRenderer(url, "nope", retries=1).snapshot(t.files, cond)
        finally:
            srv.shutdown()
            pool.close()


class PureTests(unittest.TestCase):
    def test_audit_breakpoints_exact(self):
        o = {"index.html": "<div data-pf-id='a'></div>", "styles.css": ".a{width:375px}\n@media (max-width: 700px){.a{color:red}}"}
        k = "375|short|default"
        flag = lambda css: audit(o, {**o, "styles.css": css}, k)["audit/media_query_near_watched_width"]  # noqa: E731
        self.assertEqual(flag(o["styles.css"] + "\n@media (max-width: 375px){.a{x:1}}"), 1.0)  # number reused from a width
        self.assertEqual(flag(o["styles.css"] + "\n@media (max-width: 370px){.a{x:1}}"), 1.0)  # substring of 375
        self.assertEqual(flag(o["styles.css"]), 0.0)

    def test_compose_css_multi_bug(self):
        from pixelfix.tasks import compose_css
        orig = ".a { color: red; }\n.b { color: blue; }\n"
        m1 = ".a { color: red; width: 560px; }\n.b { color: blue; }\n"
        m2 = ".a { color: red; }\n.b { color: blue; position: absolute; }\n"
        m3 = ".a { color: red; min-width: 480px; }\n.b { color: blue; }\n"
        self.assertEqual(compose_css(orig, [m1, m2]), ".a { color: red; width: 560px; }\n.b { color: blue; position: absolute; }\n")
        self.assertIsNone(compose_css(orig, [m1, m3]))  # same rule: refused
        self.assertIsNone(compose_css(orig, [orig, m2]))  # a component with no edit: refused

    def test_parse_gemma_native_tool_calls(self):
        from pixelfix.protocol import parse_tool_call as p
        # exact strings Gemma 4 26B-A4B emitted in the M1 pilot, plus write/render/submit variants
        self.assertEqual(p('<|tool_call>call:list_files:{}<tool_call|>'), ("list_files", {}))
        self.assertEqual(p('<|tool_call>call:read_file{path: "styles.css"}<tool_call|>'), ("read_file", {"path": "styles.css"}))
        self.assertEqual(p('<|tool_call>call:read_file{"path":"styles.css"}<tool_call|>'), ("read_file", {"path": "styles.css"}))
        css = ".a{width:100%}\n.b { min-width: 0 }"
        self.assertEqual(p('ok<|tool_call>call:write_file{path:<|"|>styles.css<|"|>,content:<|"|>' + css + '<|"|>}<tool_call|>'),
                         ("write_file", {"path": "styles.css", "content": css}))
        self.assertEqual(p('<|tool_call>call:render{width: 390, state: expanded}'), ("render", {"width": 390, "state": "expanded"}))
        self.assertEqual(p('<|tool_call>call:submit{message: "fixed {x}"}<tool_call|>'), ("submit", {"message": "fixed {x}"}))
        self.assertEqual(p('<tool>{"name": "run_checks", "args": {}}</tool>'), ("run_checks", {}))
        # raw newlines inside a quoted string; unescaped quotes inside the CSS (content: "→")
        self.assertEqual(p('<|tool_call>call:write_file{content: "a {}\nb {}\n",path: "styles.css"}<tool_call|>'),
                         ("write_file", {"path": "styles.css", "content": "a {}\nb {}\n"}))
        self.assertEqual(p('<|tool_call>call:write_file:{"content":"a::after {\n content: "→";\n}","path":"styles.css"}<tool_call|>'),
                         ("write_file", {"path": "styles.css", "content": 'a::after {\n content: "→";\n}'}))
        self.assertIsNone(p("I will now read the file."))
        self.assertIsNone(p('<|tool_call>call:read_file{path "x"}<tool_call|>'))

    def test_generator_sanitizes_model_output(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from gen_templates import parse, sanitize
        reply = ("```html\n<div data-pf-id=\"box\" data-pf-long=\"long\"><p data-pf-id=\"t\" data-pf-long=\"x y\">t</p>"
                 "<img src=\"http://evil/x.png\"><a href=\"https://x.com\" onclick=\"steal()\">a</a>"
                 "<script>alert(1)</script></div>\n```\n```css\n.a { background: url(http://x/y.png) !important; }\n```")
        files, notes = sanitize(*parse(reply))
        html, css = files["index.html"], files["styles.css"]
        for bad in ("<script>alert", "<img", "http", "onclick"):
            self.assertNotIn(bad, html)
        self.assertNotIn("url(", css)
        self.assertNotIn("!important", css)
        self.assertNotIn('data-pf-id="box" data-pf-long', html)        # non-leaf: long text dropped
        self.assertIn('data-pf-id="t" data-pf-long="x y"', html)       # leaf: kept
        self.assertTrue(css.startswith("* { box-sizing"))
        self.assertIsNone(parse("no code blocks here"))

    def test_fresh_params_are_new_and_defaults_reproduce_bench(self):
        from pixelfix.mutators import DEFAULTS, all_mutations, fresh_params
        from pixelfix.tasks import read_jsonl
        for seed in range(20):
            p = fresh_params(seed)
            self.assertEqual(p, fresh_params(seed))
            self.assertTrue(all(p[k] != DEFAULTS[k] for k in DEFAULTS), (seed, p))
        for t in read_jsonl(ROOT / "data" / "bench" / "eval.jsonl")[:40]:  # benchmark = DEFAULTS
            self.assertIn(t.files["styles.css"], {m.css for m in all_mutations(t.original_files["styles.css"])})

    def test_group_seed_varies_across_steps_not_within_group(self):
        from pixelfix.halo_env import group_seed
        a, src = group_seed("t1", {"global_step": 3, "answer": "{}"})
        self.assertEqual(src, "global_step")
        self.assertEqual(a, group_seed("t1", {"global_step": 3, "answer": "{}"})[0])  # same group -> same conditions
        self.assertNotEqual(a, group_seed("t1", {"global_step": 4})[0])               # next step -> new draw
        self.assertEqual(group_seed("t1", {})[1], "task_only")                          # flagged fallback
        # Halo 1.3.0: the context is the row's columns, so the draw comes from pf_draw in the data
        d0, src = group_seed("t1", {"answer": "{}", "pf_draw": 0})
        self.assertEqual(src, "pf_draw")
        self.assertNotEqual(d0, group_seed("t1", {"answer": "{}", "pf_draw": 1})[0])

    def test_release_guard_blocks_codes(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from export_release import SECRET
        self.assertTrue(SECRET.search("code OR-HALO-COMPETITION-FAKEEXAMPLE0 here"))
        self.assertTrue(SECRET.search("Authorization: Bearer abcdefghijklmnopqrstuvwxyz123"))
        self.assertIsNone(SECRET.search(".card { width: 560px; } /* halo competition */"))

    def test_reward_modes(self):
        from pixelfix.halo_env import PixelFixEnvironment, episode_reward
        partial = {"success": False, "reward": 0.72}
        self.assertEqual(episode_reward(partial, "partial"), 0.72)
        self.assertEqual(episode_reward(partial, "binary"), 0.0)
        self.assertEqual(episode_reward({"success": True, "reward": 1.0}, "binary"), 1.0)
        with self.assertRaises(ValueError):
            PixelFixEnvironment(reward_mode="shaped")

    def test_mutation_types_are_interleaved(self):
        from pixelfix.mutators import all_mutations
        css = ".a { color: red; }\n.b { color: blue; }\n.c { padding: 0; }\n"
        muts = all_mutations(css)
        first = [m.name for m in muts[:8]]
        self.assertEqual(len(set(first)), len(first), first)  # no type repeats before every type had a turn
        self.assertEqual(sorted(m.css for m in muts), sorted(m.css for m in all_mutations(css)))  # deterministic

    def test_responsive_mutators_target_media_queries(self):
        from pixelfix.mutators import responsive_mutations
        css = (".a { display: grid; grid-template-columns: 200px 1fr; }\n"
               "@media (max-width: 720px) { .a { grid-template-columns: 1fr; gap: 8px; } }\n")
        muts = {m.name: m.css for m in responsive_mutations(css)}
        self.assertIn("min-width: 720px", muts["media_flip"])
        self.assertIn("max-width: 240px", muts["breakpoint_shrink"])
        dropped = [m for m in responsive_mutations(css) if m.name == "mobile_rule_dropped"]
        self.assertEqual(len(dropped), 2)
        self.assertNotIn("grid-template-columns: 1fr;", dropped[0].css.split("@media")[1])
        self.assertIn(".a { display: grid; grid-template-columns: 200px 1fr; }", dropped[0].css)

    def test_realworld_import_strips_scaffolding_and_tags(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from import_realworld import clean, emit, parse, tag_tree
        tree = parse('<body><nav><a href="http://x">Home</a><a href="/y">Blog</a></nav>'
                     '<img src="cat.jpg" width="80"><script>alert(1)</script>'
                     '<textarea class="playable-css">x</textarea></body>')
        body = next(n for n in tree.walk() if n.tag == "body")
        clean(body)
        tracked, longs = tag_tree(body)
        out = emit(body)
        self.assertNotIn("<script", out)
        self.assertNotIn("textarea", out)
        self.assertNotIn("cat.jpg", out)
        self.assertIn("data:image/svg+xml", out)
        self.assertIn('href="#"', out)
        self.assertEqual(out.count('data-pf-noovl="nav1_kids"'), 2)
        self.assertEqual(longs, 2)

    def test_stratified_limit_and_paired_bootstrap(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from eval_checkpoint import paired_diff, stratified

        class T:
            def __init__(self, tid, tmpl):
                self.task_id, self.template_id = tid, tmpl
        tasks = [T(f"{m}{i}", m) for m in "abc" for i in range(3)]
        self.assertEqual({t.template_id for t in stratified(tasks, 3)}, {"a", "b", "c"})
        recs = [{"task_id": t.task_id, "template_id": t.template_id, "mode": m, "heldout_success": m == "render"}
                for t in tasks for m in ("render", "source")]
        d = paired_diff(recs, "render", "source")
        self.assertEqual((d["mean"], d["lo"], d["hi"], d["templates"]), (1.0, 1.0, 1.0, 3))

    def test_split_by_template_is_disjoint_and_deterministic(self):
        ids = [f"t{i}" for i in range(20)]
        a, b = split_templates(ids), split_templates(list(reversed(ids)))
        self.assertEqual(a, b)
        self.assertFalse(set(a["train"]) & set(a["eval"]))
        self.assertEqual(len(a["train"]) + len(a["eval"]), 20)

    def test_condition_pools_are_disjoint(self):
        css = "@media (min-width: 720px) { .x { color: red } }"
        ew = C.eval_widths(css)
        self.assertIn(712, ew)
        self.assertIn(728, ew)
        pool = C.train_pool(True, ew)
        self.assertFalse({c.width for c in pool} & ew)
        self.assertFalse({c.width for c in C.train_fixed(True)} & ew)
        self.assertTrue(all(c.content == "default" for c in pool))  # long content is eval-only

    def test_sampled_reward_matches_budget(self):
        class T:  # minimal stand-in
            conditions = {"fixed": ["w375|default|default", "w1280|default|default"],
                          "pool": [f"w{w}|default|default" for w in (360, 412, 480, 540, 820)]}
        k1, k2 = reward_keys(T, "sampled", 1), reward_keys(T, "sampled", 1)
        self.assertEqual(k1, k2)
        self.assertEqual(len(k1), len(T.conditions["fixed"]))
        self.assertTrue(set(k1) <= set(T.conditions["pool"]))

    def test_workspace_survives_ray_pickling(self):
        # Halo's Ray actors cloudpickle the trajectory incl. info["workspace"]; the Renderer (thread pool +
        # playwright asyncio internals) is unpicklable, so Workspace.__getstate__ must drop it.
        import pickle
        from pixelfix.workspace import Workspace
        from pixelfix.tasks import read_jsonl
        t = read_jsonl(ROOT / "data" / "bench" / "eval.jsonl")[0]
        ws = Workspace.create(t, lambda: None)  # lambdas are unpicklable, like Playwright's asyncio wrappers
        with self.assertRaises((TypeError, pickle.PicklingError)):  # sanity: the renderer really is unpicklable
            pickle.dumps(ws.renderer)
        ws2 = pickle.loads(pickle.dumps(ws))  # ...but the workspace must still pickle
        self.assertIsNone(ws2.renderer)
        self.assertEqual(ws2.files, ws.files)
        self.assertEqual(ws2.task.task_id, t.task_id)

    def test_score_caps_essential_failures(self):
        snap = {"condition": "w375|default|default", "vw": 375, "scrollWidth": 375, "errors": [],
                "els": {"a": {"tag": "p", "text": "hi", "x": 0, "y": 0, "w": 10, "h": 10, "visible": True,
                              "clippedSelf": False, "clippedBy": None, "occludedBy": None, "noovl": None}}}
        contract = build_contract({"w375|default|default": snap})
        self.assertEqual(score(evaluate(snap, contract))["reward"], 1.0)
        hidden = json.loads(json.dumps(snap))
        hidden["els"]["a"]["visible"] = False
        s = score(evaluate(hidden, contract))
        self.assertFalse(s["success"])
        self.assertLessEqual(s["reward"], ESSENTIAL_CAP)


class TestEvalClient(unittest.TestCase):
    def test_structured_tool_calls_become_text(self):
        import importlib.util, pathlib
        spec = importlib.util.spec_from_file_location("evalcp", pathlib.Path(__file__).parents[1] / "scripts" / "eval_checkpoint.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        msg = {"content": "", "tool_calls": [{"function": {"name": "repo_browser.read_file", "arguments": '{"path": "styles.css"}'}}]}
        from pixelfix.protocol import parse_tool_call
        assert parse_tool_call(m.message_text(msg)) == ("read_file", {"path": "styles.css"})
        assert m.message_text({"content": "x <tool>{\"name\": \"submit\", \"args\": {}}</tool>", "tool_calls": [{"function": {"name": "list_files"}}]}).count("<tool>") == 1
        assert m.message_text({"content": None}) == ""


class TestUnclosedToolTag(unittest.TestCase):
    def test_complete_json_without_closing_tag(self):
        from pixelfix.protocol import parse_tool_call
        glm = 'Writing it:\n<tool>{"name": "write_file", "args": {"path": "styles.css", "content": "a { b: c; }\\n"}}'
        self.assertEqual(parse_tool_call(glm), ("write_file", {"path": "styles.css", "content": "a { b: c; }\n"}))
        ds = '<tool>{"name": "submit", "args": {"message": "ok"}}</\uff5cDSML\uff5c parameter>\n</\uff5cDSML\uff5c invoke>'
        self.assertEqual(parse_tool_call(ds), ("submit", {"message": "ok"}))
        self.assertIsNone(parse_tool_call('<tool>{"name": "write_file", "args": {"path": "styles.css", "content": "a {'))


if __name__ == "__main__":
    unittest.main()
