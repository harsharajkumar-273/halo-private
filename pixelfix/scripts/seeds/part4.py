"""Seed templates, part 4: layouts that depend on media queries.

Parts 1-3 are robust "squeeze" layouts, so few responsive bugs break them visibly. These templates
are written the way much production CSS is: a rigid layout (fixed px tracks, nowrap rows) that is
made safe by a media query. Desktop-first ones use max-width overrides for phones; mobile-first
ones switch to a rigid desktop grid at min-width. Breaking or moving that media query is a real
responsive bug that overflows at phone widths.
Every rigid layout fits at its breakpoint width, so the original passes at all widths.
"""

TEMPLATES = {
# ---------------- desktop-first: rigid base + max-width override ----------------
"dashboard_shell": ("""
<div class="shell" data-pf-id="shell">
  <aside class="side" data-pf-id="side" data-pf-noovl="s">
    <strong data-pf-id="brand">Acme</strong>
    <a data-pf-id="nav1" data-pf-long="Overview of every workspace">Overview</a>
    <a data-pf-id="nav2" data-pf-long="Billing and invoices">Billing</a>
    <a data-pf-id="nav3">Team</a>
  </aside>
  <main class="main" data-pf-id="main" data-pf-noovl="s">
    <h1 data-pf-id="title" data-pf-long="Workspace overview for the last thirty days">Overview</h1>
    <p data-pf-id="lede" data-pf-long="Requests, errors and spend across every project in this workspace, refreshed every five minutes.">Usage this month.</p>
  </main>
</div>
""", """
.shell { display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 24px; padding: 16px; }
.side { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
.side a { overflow-wrap: anywhere; }
.main { min-width: 0; }
.main h1 { margin: 0 0 8px; font-size: 1.5rem; overflow-wrap: anywhere; }
.main p { margin: 0; overflow-wrap: anywhere; }
@media (max-width: 720px) {
  .shell { grid-template-columns: 1fr; }
  .side { flex-direction: row; flex-wrap: wrap; }
}
"""),

"article_aside": ("""
<div class="layout" data-pf-id="layout">
  <article class="post" data-pf-id="post" data-pf-noovl="l">
    <h1 data-pf-id="ph" data-pf-long="Why we rewrote our ingestion pipeline in a single quarter">Rewriting ingestion</h1>
    <p data-pf-id="pp" data-pf-long="The old pipeline buffered every event in memory before flushing, which meant a single slow consumer could stall the whole fleet for minutes at a time.">The old pipeline buffered too much.</p>
  </article>
  <aside class="aside" data-pf-id="aside" data-pf-noovl="l">
    <h2 data-pf-id="ah">Related</h2>
    <a data-pf-id="al1" data-pf-long="Backpressure in streaming systems, explained">Backpressure</a>
    <a data-pf-id="al2">Batching</a>
  </aside>
</div>
""", """
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 260px; gap: 32px; max-width: 1100px; margin: 0 auto; padding: 24px 16px; }
.post { min-width: 0; }
.post h1 { margin: 0 0 12px; overflow-wrap: anywhere; }
.post p { margin: 0; line-height: 1.6; overflow-wrap: anywhere; }
.aside { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.aside h2 { margin: 0; font-size: 1rem; }
.aside a { overflow-wrap: anywhere; }
@media (max-width: 760px) { .layout { grid-template-columns: 1fr; } }
"""),

"pricing_three": ("""
<section class="tiers" data-pf-id="tiers">
  <div class="tier" data-pf-id="t1" data-pf-noovl="t"><h3 data-pf-id="t1h">Starter</h3><p data-pf-id="t1p" data-pf-long="Everything a solo developer needs to ship a first project">For individuals</p><b data-pf-id="t1c">$0</b></div>
  <div class="tier" data-pf-id="t2" data-pf-noovl="t"><h3 data-pf-id="t2h">Team</h3><p data-pf-id="t2p" data-pf-long="Shared projects, role-based access and priority email support">For small teams</p><b data-pf-id="t2c">$20</b></div>
  <div class="tier" data-pf-id="t3" data-pf-noovl="t"><h3 data-pf-id="t3h" data-pf-long="Enterprise and regulated industries">Enterprise</h3><p data-pf-id="t3p">Custom terms</p><b data-pf-id="t3c">Call us</b></div>
</section>
""", """
.tiers { display: grid; grid-template-columns: repeat(3, 200px); justify-content: center; gap: 16px; padding: 24px 16px; }
.tier { min-width: 0; padding: 16px; border: 1px solid #e5e7eb; border-radius: 12px; }
.tier h3 { margin: 0 0 6px; overflow-wrap: anywhere; }
.tier p { margin: 0 0 12px; color: #4b5563; overflow-wrap: anywhere; }
@media (max-width: 700px) { .tiers { grid-template-columns: minmax(0, 1fr); } }
"""),

"checkout_split": ("""
<div class="checkout" data-pf-id="checkout">
  <form class="form" data-pf-id="form" data-pf-noovl="c">
    <label data-pf-id="l1">Email<input data-pf-id="email" type="email"></label>
    <label data-pf-id="l2"><span data-pf-id="l2t" data-pf-long="Shipping address including apartment or suite number">Address</span><input data-pf-id="addr"></label>
    <button data-pf-id="pay" type="button">Pay now</button>
  </form>
  <aside class="summary" data-pf-id="summary" data-pf-noovl="c">
    <h2 data-pf-id="sh">Order</h2>
    <p data-pf-id="item" data-pf-long="Ergonomic split keyboard with hot-swappable switches (UK layout)">Keyboard</p>
    <b data-pf-id="total">$149</b>
  </aside>
</div>
""", """
.checkout { display: flex; gap: 24px; max-width: 960px; margin: 0 auto; padding: 24px 16px; }
.form { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; gap: 12px; }
.form label { display: flex; flex-direction: column; gap: 4px; overflow-wrap: anywhere; }
.form input { width: 100%; padding: 8px; border: 1px solid #d1d5db; border-radius: 6px; }
.form button { align-self: flex-start; padding: 8px 16px; }
.summary { flex: 0 0 280px; padding: 16px; border-radius: 12px; background: #f9fafb; }
.summary h2 { margin: 0 0 8px; font-size: 1rem; }
.summary p { margin: 0 0 8px; overflow-wrap: anywhere; }
@media (max-width: 680px) {
  .checkout { flex-direction: column; }
  .summary { flex-basis: auto; }
}
"""),

"mega_footer": ("""
<footer class="mf" data-pf-id="mf">
  <div class="c" data-pf-id="c1" data-pf-noovl="m"><h4 data-pf-id="c1h">Product</h4><a data-pf-id="c1a" data-pf-long="Changelog and release notes">Changelog</a></div>
  <div class="c" data-pf-id="c2" data-pf-noovl="m"><h4 data-pf-id="c2h">Company</h4><a data-pf-id="c2a">About</a></div>
  <div class="c" data-pf-id="c3" data-pf-noovl="m"><h4 data-pf-id="c3h" data-pf-long="Developer resources">Developers</h4><a data-pf-id="c3a" data-pf-long="API reference and SDK guides">Docs</a></div>
  <div class="c" data-pf-id="c4" data-pf-noovl="m"><h4 data-pf-id="c4h">Legal</h4><a data-pf-id="c4a">Privacy</a></div>
</footer>
""", """
.mf { display: grid; grid-template-columns: repeat(4, 150px); justify-content: space-between; gap: 16px; max-width: 900px; margin: 0 auto; padding: 32px 16px; }
.c { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.c h4 { margin: 0; overflow-wrap: anywhere; }
.c a { color: #4b5563; overflow-wrap: anywhere; }
@media (max-width: 720px) { .mf { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
"""),

"split_media": ("""
<section class="split" data-pf-id="split">
  <div class="pic" data-pf-id="pic" data-pf-noovl="s"></div>
  <div class="copy" data-pf-id="copy" data-pf-noovl="s">
    <h2 data-pf-id="sh" data-pf-long="Ship dashboards your whole company can read">Dashboards for everyone</h2>
    <p data-pf-id="sp" data-pf-long="Drag a metric onto the canvas, pick a chart, and share a link. Viewers never need an account.">Drag, drop, share.</p>
  </div>
</section>
""", """
.split { display: flex; align-items: center; gap: 32px; max-width: 1000px; margin: 0 auto; padding: 24px 16px; }
.pic { flex: 0 0 320px; height: 220px; border-radius: 16px; background: linear-gradient(135deg, #93c5fd, #c4b5fd); }
.copy { flex: 1 1 auto; min-width: 220px; }
.copy h2 { margin: 0 0 8px; overflow-wrap: anywhere; }
.copy p { margin: 0; overflow-wrap: anywhere; }
@media (max-width: 700px) {
  .split { flex-direction: column; align-items: stretch; }
  .pic { flex-basis: auto; }
}
"""),

"toolbar_actions": ("""
<div class="tb" data-pf-id="tb">
  <button data-pf-id="b1" data-pf-noovl="b">Bold</button>
  <button data-pf-id="b2" data-pf-noovl="b">Italic</button>
  <button data-pf-id="b3" data-pf-noovl="b">Link</button>
  <button data-pf-id="b4" data-pf-noovl="b">Image</button>
  <button data-pf-id="b5" data-pf-noovl="b">Publish</button>
</div>
""", """
.tb { display: flex; flex-wrap: nowrap; gap: 8px; max-width: 760px; margin: 24px auto; padding: 0 16px; }
.tb button { flex: 0 0 110px; padding: 8px 0; border: 1px solid #d1d5db; border-radius: 6px; background: #fff; }
@media (max-width: 620px) {
  .tb { flex-wrap: wrap; }
  .tb button { flex: 1 1 90px; }
}
"""),

"mail_client": ("""
<div class="mail" data-pf-id="mail">
  <nav class="folders" data-pf-id="folders" data-pf-noovl="m"><a data-pf-id="inbox">Inbox</a><a data-pf-id="sent">Sent</a></nav>
  <ul class="list" data-pf-id="list" data-pf-noovl="m">
    <li data-pf-id="m1" data-pf-long="Quarterly planning: please review the draft roadmap before Thursday">Quarterly planning</li>
    <li data-pf-id="m2">Lunch?</li>
  </ul>
  <article class="read" data-pf-id="read" data-pf-noovl="m">
    <h2 data-pf-id="rh" data-pf-long="Quarterly planning: please review the draft roadmap before Thursday">Quarterly planning</h2>
    <p data-pf-id="rp" data-pf-long="Hi all, the draft is in the shared folder. Comments inline are best; I will consolidate everything on Friday morning.">Draft is in the folder.</p>
  </article>
</div>
""", """
.mail { display: grid; grid-template-columns: 160px 260px minmax(0, 1fr); gap: 16px; padding: 16px; }
.folders { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.list { margin: 0; padding: 0; list-style: none; min-width: 0; }
.list li { padding: 8px 0; border-bottom: 1px solid #f3f4f6; overflow-wrap: anywhere; }
.read { min-width: 0; }
.read h2 { margin: 0 0 8px; font-size: 1.125rem; overflow-wrap: anywhere; }
.read p { margin: 0; overflow-wrap: anywhere; }
@media (max-width: 860px) {
  .mail { grid-template-columns: 1fr; }
  .folders { flex-direction: row; }
}
"""),

"compare_columns": ("""
<section class="cmp" data-pf-id="cmp">
  <div class="col" data-pf-id="a" data-pf-noovl="c"><h3 data-pf-id="ah">Basic</h3><p data-pf-id="ap" data-pf-long="Up to three projects with community support">3 projects</p></div>
  <div class="col" data-pf-id="b" data-pf-noovl="c"><h3 data-pf-id="bh">Plus</h3><p data-pf-id="bp" data-pf-long="Unlimited projects, audit log and single sign-on">Unlimited</p></div>
  <div class="col" data-pf-id="c" data-pf-noovl="c"><h3 data-pf-id="ch">Max</h3><p data-pf-id="cp">Dedicated</p></div>
</section>
""", """
.cmp { display: flex; flex-wrap: nowrap; gap: 16px; justify-content: center; padding: 24px 16px; }
.col { flex: 0 0 180px; min-width: 0; padding: 12px; border: 1px solid #e5e7eb; border-radius: 10px; }
.col h3 { margin: 0 0 6px; overflow-wrap: anywhere; }
.col p { margin: 0; overflow-wrap: anywhere; }
@media (max-width: 640px) {
  .cmp { flex-direction: column; }
  .col { flex-basis: auto; }
}
"""),

"blog_row": ("""
<article class="row" data-pf-id="row">
  <div class="thumb" data-pf-id="thumb" data-pf-noovl="r"></div>
  <div class="txt" data-pf-id="txt" data-pf-noovl="r">
    <h3 data-pf-id="rt" data-pf-long="A field guide to debugging flaky end-to-end tests in CI">Debugging flaky tests</h3>
    <p data-pf-id="rd" data-pf-long="Timeouts, shared state and clock skew cause most of them. Here is how we found and fixed forty in two weeks.">Most are timeouts.</p>
  </div>
</article>
""", """
.row { display: flex; gap: 16px; max-width: 720px; margin: 24px auto; padding: 0 16px; }
.thumb { flex: 0 0 280px; height: 160px; border-radius: 10px; background: #fde68a; }
.txt { flex: 1 1 auto; min-width: 200px; }
.txt h3 { margin: 0 0 6px; overflow-wrap: anywhere; }
.txt p { margin: 0; color: #4b5563; overflow-wrap: anywhere; }
@media (max-width: 560px) {
  .row { flex-direction: column; }
  .thumb { flex-basis: auto; }
}
"""),

"stats_strip": ("""
<section class="strip" data-pf-id="strip">
  <div class="st" data-pf-id="s1" data-pf-noovl="s"><b data-pf-id="s1v">99.99%</b><span data-pf-id="s1l" data-pf-long="Uptime over the trailing twelve months">Uptime</span></div>
  <div class="st" data-pf-id="s2" data-pf-noovl="s"><b data-pf-id="s2v">42ms</b><span data-pf-id="s2l">p50</span></div>
  <div class="st" data-pf-id="s3" data-pf-noovl="s"><b data-pf-id="s3v">1.2B</b><span data-pf-id="s3l" data-pf-long="Events processed every day">Events/day</span></div>
  <div class="st" data-pf-id="s4" data-pf-noovl="s"><b data-pf-id="s4v">180</b><span data-pf-id="s4l">Regions</span></div>
</section>
""", """
.strip { display: flex; flex-wrap: nowrap; justify-content: space-between; gap: 12px; max-width: 900px; margin: 0 auto; padding: 24px 16px; }
.st { flex: 0 0 130px; min-width: 0; display: flex; flex-direction: column; }
.st b { font-size: 1.5rem; }
.st span { color: #6b7280; overflow-wrap: anywhere; }
@media (max-width: 640px) {
  .strip { flex-wrap: wrap; }
  .st { flex: 1 1 40%; }
}
"""),

"inline_form": ("""
<form class="inl" data-pf-id="inl">
  <label data-pf-id="nl" data-pf-noovl="r1">Full name</label><input data-pf-id="ni" data-pf-noovl="r1">
  <label data-pf-id="el" data-pf-noovl="r2" data-pf-long="Work email address (we never share it)">Email</label><input data-pf-id="ei" data-pf-noovl="r2">
  <button data-pf-id="go" type="button">Save</button>
</form>
""", """
.inl { display: grid; grid-template-columns: 160px 320px; gap: 12px 16px; align-items: center; justify-content: center; padding: 24px 16px; }
.inl label { min-width: 0; overflow-wrap: anywhere; }
.inl input { width: 100%; padding: 8px; border: 1px solid #d1d5db; border-radius: 6px; }
.inl button { grid-column: 2; justify-self: start; padding: 8px 16px; }
@media (max-width: 560px) {
  .inl { grid-template-columns: minmax(0, 1fr); }
  .inl button { grid-column: 1; }
}
"""),

"photo_grid": ("""
<section class="pg" data-pf-id="pg">
  <figure data-pf-id="g1" data-pf-noovl="g"><div class="ph"></div><figcaption data-pf-id="g1c" data-pf-long="Sunrise over the harbour, taken from the old lighthouse">Harbour</figcaption></figure>
  <figure data-pf-id="g2" data-pf-noovl="g"><div class="ph"></div><figcaption data-pf-id="g2c">Market</figcaption></figure>
  <figure data-pf-id="g3" data-pf-noovl="g"><div class="ph"></div><figcaption data-pf-id="g3c" data-pf-long="The cathedral roof during restoration works">Cathedral</figcaption></figure>
  <figure data-pf-id="g4" data-pf-noovl="g"><div class="ph"></div><figcaption data-pf-id="g4c">Bridge</figcaption></figure>
</section>
""", """
.pg { display: grid; grid-template-columns: repeat(4, 160px); justify-content: center; gap: 12px; padding: 24px 16px; }
.pg figure { margin: 0; min-width: 0; }
.ph { height: 120px; border-radius: 8px; background: #bbf7d0; }
.pg figcaption { margin-top: 4px; font-size: .875rem; overflow-wrap: anywhere; }
@media (max-width: 760px) { .pg { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
"""),

"order_tracker": ("""
<ol class="track" data-pf-id="track">
  <li data-pf-id="o1" data-pf-noovl="o"><b data-pf-id="o1t">Ordered</b><span data-pf-id="o1d">Mon</span></li>
  <li data-pf-id="o2" data-pf-noovl="o"><b data-pf-id="o2t">Packed</b><span data-pf-id="o2d">Tue</span></li>
  <li data-pf-id="o3" data-pf-noovl="o"><b data-pf-id="o3t" data-pf-long="Handed to the courier at the regional depot">Shipped</b><span data-pf-id="o3d">Wed</span></li>
  <li data-pf-id="o4" data-pf-noovl="o"><b data-pf-id="o4t">Delivered</b><span data-pf-id="o4d">Fri</span></li>
</ol>
""", """
.track { display: flex; flex-wrap: nowrap; gap: 12px; max-width: 760px; margin: 24px auto; padding: 0 16px; list-style: none; }
.track li { flex: 0 0 140px; min-width: 0; padding: 10px; border-top: 4px solid #22c55e; display: flex; flex-direction: column; }
.track b { overflow-wrap: anywhere; }
.track span { color: #6b7280; }
@media (max-width: 660px) {
  .track { flex-direction: column; }
  .track li { flex-basis: auto; }
}
"""),

# ---------------- mobile-first: rigid desktop layout behind min-width ----------------
"app_header": ("""
<header class="ah" data-pf-id="ah">
  <strong class="logo" data-pf-id="logo" data-pf-noovl="h">Northwind</strong>
  <input class="search" data-pf-id="search" data-pf-noovl="h" placeholder="Search">
  <div class="acts" data-pf-id="acts" data-pf-noovl="h"><a data-pf-id="help">Help</a><a data-pf-id="acct" data-pf-long="Account settings and billing">Account</a></div>
</header>
""", """
.ah { display: flex; flex-direction: column; gap: 8px; padding: 12px 16px; border-bottom: 1px solid #e5e7eb; }
.search { width: 100%; padding: 8px; border: 1px solid #d1d5db; border-radius: 6px; }
.acts { display: flex; gap: 12px; min-width: 0; }
.acts a { overflow-wrap: anywhere; }
@media (min-width: 900px) {
  .ah { display: grid; grid-template-columns: 220px minmax(0, 1fr) 220px; align-items: center; gap: 24px; }
  .acts { justify-content: flex-end; }
}
"""),

"product_detail": ("""
<section class="pd" data-pf-id="pd">
  <div class="gallery" data-pf-id="gallery" data-pf-noovl="p"></div>
  <div class="info" data-pf-id="info" data-pf-noovl="p">
    <h1 data-pf-id="name" data-pf-long="Merino wool travel hoodie with hidden zip pockets">Travel hoodie</h1>
    <b data-pf-id="price">$129</b>
    <p data-pf-id="desc" data-pf-long="Naturally odour-resistant, packs down to the size of a water bottle, and machine washable on a cold cycle.">Packs small.</p>
    <button data-pf-id="add" type="button">Add to bag</button>
  </div>
</section>
""", """
.pd { display: flex; flex-direction: column; gap: 16px; max-width: 1100px; margin: 0 auto; padding: 16px; }
.gallery { height: 260px; border-radius: 12px; background: #e0e7ff; }
.info { min-width: 0; }
.info h1 { margin: 0 0 8px; font-size: 1.5rem; overflow-wrap: anywhere; }
.info p { overflow-wrap: anywhere; }
@media (min-width: 820px) {
  .pd { display: grid; grid-template-columns: 400px minmax(0, 1fr); gap: 32px; }
  .gallery { height: 400px; }
}
"""),

"docs_layout": ("""
<div class="docs" data-pf-id="docs">
  <nav class="toc" data-pf-id="toc" data-pf-noovl="d"><a data-pf-id="t1">Install</a><a data-pf-id="t2" data-pf-long="Configuration reference">Configure</a></nav>
  <main class="body" data-pf-id="body" data-pf-noovl="d">
    <h1 data-pf-id="dh" data-pf-long="Configuring retries, timeouts and circuit breakers">Configuration</h1>
    <p data-pf-id="dp" data-pf-long="Every client accepts a retry policy. Policies compose, so a per-call override only replaces the fields it sets.">Every client accepts a policy.</p>
  </main>
  <aside class="otp" data-pf-id="otp" data-pf-noovl="d"><b data-pf-id="oh">On this page</b><a data-pf-id="o1">Retries</a></aside>
</div>
""", """
.docs { display: flex; flex-direction: column; gap: 16px; padding: 16px; }
.toc, .otp { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.toc a, .otp a { overflow-wrap: anywhere; }
.body { min-width: 0; }
.body h1 { margin: 0 0 8px; overflow-wrap: anywhere; }
.body p { margin: 0; overflow-wrap: anywhere; }
@media (min-width: 1000px) {
  .docs { display: grid; grid-template-columns: 240px minmax(0, 1fr) 200px; gap: 32px; }
}
"""),

"settings_side": ("""
<div class="set" data-pf-id="set">
  <nav class="snav" data-pf-id="snav" data-pf-noovl="s"><a data-pf-id="n1">Profile</a><a data-pf-id="n2">Security</a><a data-pf-id="n3" data-pf-long="Notification preferences">Alerts</a></nav>
  <section class="panel" data-pf-id="panel" data-pf-noovl="s">
    <h2 data-pf-id="ph" data-pf-long="Two-factor authentication and recovery codes">Security</h2>
    <p data-pf-id="pp" data-pf-long="Store your recovery codes somewhere safe. Each code works once and lets you sign in if you lose your device.">Keep codes safe.</p>
    <button data-pf-id="more" data-pf-toggle="adv" type="button">Advanced</button>
    <div data-pf-id="adv" hidden><p data-pf-id="advp" data-pf-long="Revoke every active session on every device, including this one.">Sign out everywhere.</p></div>
  </section>
</div>
""", """
.set { display: flex; flex-direction: column; gap: 16px; padding: 16px; }
.snav { display: flex; gap: 12px; min-width: 0; }
.snav a { overflow-wrap: anywhere; }
.panel { min-width: 0; }
.panel h2 { margin: 0 0 8px; overflow-wrap: anywhere; }
.panel p { overflow-wrap: anywhere; }
@media (min-width: 768px) {
  .set { flex-direction: row; align-items: flex-start; }
  .snav { flex: 0 0 200px; flex-direction: column; }
  .panel { flex: 0 1 480px; }
}
"""),

"listing_filters": ("""
<div class="lst" data-pf-id="lst">
  <aside class="filters" data-pf-id="filters" data-pf-noovl="l">
    <button data-pf-id="ftoggle" data-pf-toggle="fbody" type="button">Filters</button>
    <div data-pf-id="fbody" hidden><label data-pf-id="f1">In stock</label><label data-pf-id="f2" data-pf-long="Ships within two business days">Fast shipping</label></div>
  </aside>
  <section class="results" data-pf-id="results" data-pf-noovl="l">
    <div class="card" data-pf-id="r1" data-pf-noovl="r"><b data-pf-id="r1t" data-pf-long="Cast-iron skillet, pre-seasoned, 26 cm">Skillet</b></div>
    <div class="card" data-pf-id="r2" data-pf-noovl="r"><b data-pf-id="r2t">Kettle</b></div>
    <div class="card" data-pf-id="r3" data-pf-noovl="r"><b data-pf-id="r3t" data-pf-long="Chef's knife, 20 cm, high-carbon steel">Knife</b></div>
  </section>
</div>
""", """
.lst { display: flex; flex-direction: column; gap: 16px; padding: 16px; }
.filters { min-width: 0; }
.filters label { display: block; overflow-wrap: anywhere; }
.results { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; min-width: 0; }
.card { min-width: 0; padding: 12px; border: 1px solid #e5e7eb; border-radius: 10px; }
.card b { overflow-wrap: anywhere; }
@media (min-width: 960px) {
  .lst { display: grid; grid-template-columns: 240px minmax(0, 1fr); gap: 24px; }
  .results { grid-template-columns: repeat(3, 180px); }
}
"""),

"profile_card_row": ("""
<section class="pcr" data-pf-id="pcr">
  <div class="av" data-pf-id="av" data-pf-noovl="p"></div>
  <div class="who" data-pf-id="who" data-pf-noovl="p">
    <h2 data-pf-id="nm" data-pf-long="Dr. Oluwaseun Adeyemi-Lindqvist">Seun Adeyemi</h2>
    <p data-pf-id="bio" data-pf-long="Works on compilers, garbage collectors and, on weekends, very slow bread.">Compilers and bread.</p>
  </div>
  <button class="fol" data-pf-id="fol" data-pf-noovl="p" type="button">Follow</button>
</section>
""", """
.pcr { display: flex; flex-direction: column; align-items: flex-start; gap: 12px; max-width: 900px; margin: 0 auto; padding: 16px; }
.av { width: 96px; height: 96px; border-radius: 50%; background: #fecaca; }
.who { min-width: 0; }
.who h2 { margin: 0 0 4px; overflow-wrap: anywhere; }
.who p { margin: 0; overflow-wrap: anywhere; }
@media (min-width: 640px) {
  .pcr { display: grid; grid-template-columns: 96px 360px 120px; align-items: center; gap: 16px; }
}
"""),

"metrics_board": ("""
<section class="mb" data-pf-id="mb">
  <div class="tile" data-pf-id="k1" data-pf-noovl="k"><span data-pf-id="k1l" data-pf-long="Monthly recurring revenue">MRR</span><b data-pf-id="k1v">$84k</b></div>
  <div class="tile" data-pf-id="k2" data-pf-noovl="k"><span data-pf-id="k2l">Churn</span><b data-pf-id="k2v">1.9%</b></div>
  <div class="tile" data-pf-id="k3" data-pf-noovl="k"><span data-pf-id="k3l" data-pf-long="Net promoter score this quarter">NPS</span><b data-pf-id="k3v">61</b></div>
  <div class="tile" data-pf-id="k4" data-pf-noovl="k"><span data-pf-id="k4l">Seats</span><b data-pf-id="k4v">2,310</b></div>
</section>
""", """
.mb { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; padding: 16px; }
.tile { min-width: 0; padding: 12px; border-radius: 10px; background: #f1f5f9; display: flex; flex-direction: column; }
.tile span { color: #64748b; overflow-wrap: anywhere; }
.tile b { font-size: 1.5rem; }
@media (min-width: 880px) { .mb { grid-template-columns: repeat(4, 190px); justify-content: center; } }
"""),

"chat_layout": ("""
<div class="cl" data-pf-id="cl">
  <ul class="rooms" data-pf-id="rooms" data-pf-noovl="c"><li data-pf-id="rm1">#general</li><li data-pf-id="rm2" data-pf-long="#incident-2291-payments-latency">#incidents</li></ul>
  <section class="conv" data-pf-id="conv" data-pf-noovl="c">
    <p data-pf-id="msg1" data-pf-long="Deploy 4812 is rolling back; error rate on checkout crossed two percent at 14:02.">Rolling back deploy.</p>
    <input data-pf-id="compose" placeholder="Message">
  </section>
</div>
""", """
.cl { display: flex; flex-direction: column; gap: 12px; padding: 16px; }
.rooms { display: flex; gap: 12px; margin: 0; padding: 0; list-style: none; min-width: 0; }
.rooms li { overflow-wrap: anywhere; min-width: 0; }
.conv { min-width: 0; }
.conv p { overflow-wrap: anywhere; }
.conv input { width: 100%; padding: 8px; border: 1px solid #d1d5db; border-radius: 6px; }
@media (min-width: 720px) {
  .cl { flex-direction: row; }
  .rooms { flex: 0 0 200px; flex-direction: column; }
  .conv { flex: 0 0 440px; }
}
"""),
}
