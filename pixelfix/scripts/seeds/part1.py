"""Seed templates, part 1: forms, cards, navigation. Format: name -> (body_html, css).

Conventions (see pixelfix/render.py, checks.py):
  data-pf-id     tracked element (unique)          data-pf-noovl  siblings in a group must not overlap
  data-pf-long   long-text variant (LEAF elements only)   data-pf-toggle  button toggling `hidden` on that pf-id
"""

TEMPLATES = {
"login_form": ("""
<main class="wrap"><form class="box" data-pf-id="box" onsubmit="return false">
  <h1 data-pf-id="title" data-pf-noovl="f" data-pf-long="Sign in to your Northwind workspace account">Sign in</h1>
  <label data-pf-id="email_label" data-pf-noovl="f" data-pf-long="Work email address used for your account">Email</label>
  <input data-pf-id="email" data-pf-noovl="f" type="email">
  <label data-pf-id="pw_label" data-pf-noovl="f" data-pf-long="Password (at least twelve characters long)">Password</label>
  <input data-pf-id="pw" data-pf-noovl="f" type="password">
  <div class="row" data-pf-id="row" data-pf-noovl="f">
    <button data-pf-id="submit" data-pf-noovl="btns" data-pf-long="Sign in securely with email">Sign in</button>
    <a data-pf-id="forgot" data-pf-noovl="btns" data-pf-long="Forgot your password? Reset it here">Forgot password?</a>
  </div>
</form></main>
""", """
.wrap { display: flex; justify-content: center; padding: 32px 16px; background: #f8fafc; }
.box { width: 100%; max-width: 400px; display: flex; flex-direction: column; gap: 8px; background: #fff; padding: 24px; border-radius: 12px; border: 1px solid #e2e8f0; }
.box h1 { margin: 0 0 8px; font-size: 1.5rem; overflow-wrap: anywhere; }
label { font-size: .875rem; color: #475569; overflow-wrap: anywhere; }
input { width: 100%; padding: 10px; border: 1px solid #cbd5e1; border-radius: 8px; font: inherit; }
.row { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-top: 8px; }
.row button { min-width: 0; padding: 10px 18px; border: 0; border-radius: 8px; background: #4f46e5; color: #fff; font: inherit; overflow-wrap: anywhere; }
.row a { color: #4f46e5; overflow-wrap: anywhere; min-width: 0; }
"""),

"signup_two_column": ("""
<main class="signup" data-pf-id="signup">
  <section class="pitch" data-pf-id="pitch" data-pf-noovl="cols">
    <h1 data-pf-id="headline" data-pf-long="Ship faster with automated release notes for every team">Ship faster</h1>
    <p data-pf-id="sub" data-pf-long="Connect your repository and we draft clear, accurate release notes from every merged pull request, ready to review and publish.">Release notes, written for you.</p>
  </section>
  <form class="form" data-pf-id="form" data-pf-noovl="cols" onsubmit="return false">
    <input data-pf-id="name" placeholder="Name">
    <input data-pf-id="mail" placeholder="Email">
    <button data-pf-id="cta" data-pf-long="Create your free account today">Create account</button>
  </form>
</main>
""", """
.signup { display: grid; grid-template-columns: 1fr; gap: 24px; max-width: 960px; margin: 0 auto; padding: 32px 16px; }
@media (min-width: 800px) { .signup { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); align-items: center; } }
.pitch h1 { margin: 0 0 8px; font-size: 2rem; overflow-wrap: anywhere; }
.pitch p { margin: 0; color: #4b5563; overflow-wrap: anywhere; }
.form { display: flex; flex-direction: column; gap: 10px; padding: 20px; border: 1px solid #e5e7eb; border-radius: 12px; min-width: 0; }
.form input { padding: 10px; border: 1px solid #d1d5db; border-radius: 8px; font: inherit; min-width: 0; }
.form button { padding: 12px; border: 0; border-radius: 8px; background: #059669; color: #fff; font: inherit; overflow-wrap: anywhere; }
"""),

"search_bar": ("""
<header class="top">
  <form class="search" data-pf-id="search" onsubmit="return false">
    <input class="q" data-pf-id="query" data-pf-noovl="s" placeholder="Search">
    <select data-pf-id="scope" data-pf-noovl="s"><option>All</option><option>Docs</option></select>
    <button data-pf-id="go" data-pf-noovl="s" data-pf-long="Search the documentation">Search</button>
  </form>
  <p class="hint" data-pf-id="hint" data-pf-long="Tip: use quotes for exact phrases, a minus sign to exclude words, and site: to limit results to one section.">Tip: use quotes for exact phrases.</p>
</header>
""", """
.top { padding: 16px; background: #eef2ff; }
.search { display: flex; flex-wrap: wrap; gap: 8px; max-width: 760px; margin: 0 auto; }
.q { flex: 1 1 220px; min-width: 0; padding: 10px 12px; border: 1px solid #c7d2fe; border-radius: 8px; font: inherit; }
.search select { flex: 0 0 auto; padding: 10px; border-radius: 8px; border: 1px solid #c7d2fe; font: inherit; }
.search button { flex: 0 1 auto; min-width: 0; padding: 10px 16px; border: 0; border-radius: 8px; background: #4338ca; color: #fff; font: inherit; overflow-wrap: anywhere; }
.hint { max-width: 760px; margin: 8px auto 0; font-size: .875rem; color: #4338ca; overflow-wrap: anywhere; }
"""),

"product_card": ("""
<main class="shop">
  <article class="product" data-pf-id="product">
    <div class="thumb" data-pf-id="thumb" data-pf-noovl="p"></div>
    <div class="info" data-pf-id="info" data-pf-noovl="p">
      <h2 data-pf-id="pname" data-pf-long="Ergonomic aluminium laptop stand with adjustable height">Laptop stand</h2>
      <p class="price" data-pf-id="price">$49.00</p>
      <p data-pf-id="blurb" data-pf-long="Raises your screen to eye level, folds flat for travel, and works with laptops from eleven to seventeen inches.">Raises your screen to eye level.</p>
      <button data-pf-id="add" data-pf-long="Add this item to your shopping cart">Add to cart</button>
    </div>
  </article>
</main>
""", """
.shop { padding: 24px 16px; }
.product { display: flex; flex-direction: column; gap: 16px; max-width: 720px; margin: 0 auto; border: 1px solid #e5e7eb; border-radius: 12px; padding: 16px; }
@media (min-width: 640px) { .product { flex-direction: row; } }
.thumb { flex: 0 0 160px; height: 160px; border-radius: 8px; background: linear-gradient(135deg, #fde68a, #f59e0b); }
.info { flex: 1 1 auto; min-width: 0; }
.info h2 { margin: 0 0 4px; font-size: 1.25rem; overflow-wrap: anywhere; }
.price { margin: 0 0 8px; font-weight: 700; }
.info p { overflow-wrap: anywhere; }
.info button { padding: 10px 16px; border: 0; border-radius: 8px; background: #111827; color: #fff; font: inherit; overflow-wrap: anywhere; max-width: 100%; }
"""),

"product_grid": ("""
<section class="grid" data-pf-id="grid">
  <div class="item" data-pf-id="i1" data-pf-noovl="g"><div class="ph"></div><h3 data-pf-id="i1_name" data-pf-long="Organic cotton crewneck sweater in oatmeal">Sweater</h3><p data-pf-id="i1_price">$68</p></div>
  <div class="item" data-pf-id="i2" data-pf-noovl="g"><div class="ph"></div><h3 data-pf-id="i2_name" data-pf-long="Waterproof hiking boots with recycled soles">Boots</h3><p data-pf-id="i2_price">$140</p></div>
  <div class="item" data-pf-id="i3" data-pf-noovl="g"><div class="ph"></div><h3 data-pf-id="i3_name" data-pf-long="Merino wool beanie, one size fits most">Beanie</h3><p data-pf-id="i3_price">$24</p></div>
  <div class="item" data-pf-id="i4" data-pf-noovl="g"><div class="ph"></div><h3 data-pf-id="i4_name" data-pf-long="Insulated stainless steel water bottle, one litre">Bottle</h3><p data-pf-id="i4_price">$32</p></div>
</section>
""", """
.grid { display: grid; grid-template-columns: 1fr; gap: 16px; padding: 16px; max-width: 1200px; margin: 0 auto; }
@media (min-width: 560px) { .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (min-width: 1000px) { .grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
.item { border: 1px solid #e5e7eb; border-radius: 10px; padding: 12px; min-width: 0; }
.ph { height: 120px; border-radius: 8px; background: #e0e7ff; margin-bottom: 8px; }
.item h3 { margin: 0 0 4px; font-size: 1rem; overflow-wrap: anywhere; }
.item p { margin: 0; color: #6b7280; }
"""),

"testimonial": ("""
<section class="quote" data-pf-id="quote">
  <div class="avatar" data-pf-id="avatar" data-pf-noovl="q"></div>
  <blockquote class="body" data-pf-id="body" data-pf-noovl="q">
    <p data-pf-id="text" data-pf-long="We moved our entire on-call rotation over in a single afternoon, and for the first time in years nobody dreads their pager week. The escalation rules just work.">It just works. Our on-call is calm again.</p>
    <footer data-pf-id="author" data-pf-long="Priya Raman, Staff Site Reliability Engineer at Fieldstone">Priya Raman, SRE</footer>
  </blockquote>
</section>
""", """
.quote { display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start; max-width: 680px; margin: 32px auto; padding: 0 16px; }
.avatar { flex: 0 0 64px; height: 64px; border-radius: 50%; background: #a5b4fc; }
.body { flex: 1 1 240px; min-width: 0; margin: 0; padding: 16px; background: #f5f3ff; border-radius: 12px; }
.body p { margin: 0 0 8px; font-size: 1.125rem; overflow-wrap: anywhere; }
.body footer { color: #6d28d9; font-size: .875rem; overflow-wrap: anywhere; }
"""),

"hero_banner": ("""
<section class="hero" data-pf-id="hero">
  <h1 data-pf-id="h" data-pf-noovl="h" data-pf-long="The observability platform engineers actually enjoy using every day">Observability you'll enjoy</h1>
  <p data-pf-id="p" data-pf-noovl="h" data-pf-long="Traces, logs and metrics in one place, with queries that answer real questions in seconds instead of dashboards nobody reads.">Traces, logs and metrics in one place.</p>
  <div class="ctas" data-pf-id="ctas" data-pf-noovl="h">
    <a class="btn" data-pf-id="start" data-pf-noovl="c" data-pf-long="Start a free thirty-day trial">Start free</a>
    <a class="btn ghost" data-pf-id="demo" data-pf-noovl="c" data-pf-long="Book a live demo with our team">Book a demo</a>
  </div>
</section>
""", """
.hero { padding: 48px 16px; text-align: center; background: #0f172a; color: #f8fafc; }
.hero h1 { margin: 0 auto 12px; max-width: 800px; font-size: 2.25rem; line-height: 1.15; overflow-wrap: anywhere; }
@media (max-width: 480px) { .hero h1 { font-size: 1.75rem; } }
.hero p { margin: 0 auto 24px; max-width: 640px; color: #cbd5e1; overflow-wrap: anywhere; }
.ctas { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; }
.btn { display: inline-block; max-width: 100%; padding: 12px 20px; border-radius: 999px; background: #38bdf8; color: #0f172a; text-decoration: none; overflow-wrap: anywhere; }
.btn.ghost { background: transparent; color: #f8fafc; border: 1px solid #64748b; }
"""),

"site_footer": ("""
<footer class="foot" data-pf-id="foot">
  <div class="col" data-pf-id="c1" data-pf-noovl="f"><h4 data-pf-id="c1h" data-pf-long="Product and platform">Product</h4><a data-pf-id="c1a" data-pf-long="Feature overview and roadmap">Features</a><a data-pf-id="c1b">Pricing</a></div>
  <div class="col" data-pf-id="c2" data-pf-noovl="f"><h4 data-pf-id="c2h" data-pf-long="Company and careers">Company</h4><a data-pf-id="c2a">About</a><a data-pf-id="c2b" data-pf-long="Open positions in engineering and design">Careers</a></div>
  <div class="col" data-pf-id="c3" data-pf-noovl="f"><h4 data-pf-id="c3h">Legal</h4><a data-pf-id="c3a" data-pf-long="Privacy policy and data processing addendum">Privacy</a><a data-pf-id="c3b">Terms</a></div>
  <p class="copy" data-pf-id="copy" data-pf-noovl="f" data-pf-long="Copyright 2026 Northwind Analytics Incorporated. All rights reserved worldwide.">© 2026 Northwind</p>
</footer>
""", """
.foot { display: grid; grid-template-columns: 1fr; gap: 20px; padding: 32px 16px; background: #111827; color: #9ca3af; }
@media (min-width: 700px) { .foot { grid-template-columns: repeat(3, minmax(0, 1fr)); } .copy { grid-column: 1 / -1; } }
.col { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.col h4 { margin: 0 0 4px; color: #f9fafb; overflow-wrap: anywhere; }
.col a { color: #9ca3af; text-decoration: none; overflow-wrap: anywhere; }
.copy { margin: 0; font-size: .8rem; overflow-wrap: anywhere; }
"""),

"sidebar_layout": ("""
<div class="app" data-pf-id="app">
  <aside class="side" data-pf-id="side" data-pf-noovl="a">
    <a data-pf-id="nav_home" data-pf-long="Home and recent activity">Home</a>
    <a data-pf-id="nav_projects" data-pf-long="All projects you belong to">Projects</a>
    <a data-pf-id="nav_settings">Settings</a>
  </aside>
  <main class="content" data-pf-id="content" data-pf-noovl="a">
    <h1 data-pf-id="page_title" data-pf-long="Quarterly planning workspace for the platform team">Projects</h1>
    <p data-pf-id="page_text" data-pf-long="Everything your team is working on this quarter, grouped by milestone, with owners and due dates visible at a glance.">Everything your team is working on.</p>
  </main>
</div>
""", """
.app { display: flex; flex-direction: column; min-height: 100vh; }
@media (min-width: 900px) { .app { flex-direction: row; } }
.side { display: flex; flex-wrap: wrap; gap: 8px 16px; padding: 16px; background: #1e293b; }
@media (min-width: 900px) { .side { flex: 0 0 220px; flex-direction: column; } }
.side a { color: #e2e8f0; text-decoration: none; overflow-wrap: anywhere; min-width: 0; }
.content { flex: 1 1 auto; min-width: 0; padding: 24px 16px; }
.content h1 { margin: 0 0 8px; overflow-wrap: anywhere; }
.content p { overflow-wrap: anywhere; }
"""),

"stat_cards": ("""
<section class="stats" data-pf-id="stats">
  <div class="stat" data-pf-id="s1" data-pf-noovl="s"><span class="label" data-pf-id="s1l" data-pf-long="Monthly recurring revenue">Revenue</span><span class="num" data-pf-id="s1n">$84.2k</span></div>
  <div class="stat" data-pf-id="s2" data-pf-noovl="s"><span class="label" data-pf-id="s2l" data-pf-long="Active customers this billing period">Customers</span><span class="num" data-pf-id="s2n">1,284</span></div>
  <div class="stat" data-pf-id="s3" data-pf-noovl="s"><span class="label" data-pf-id="s3l" data-pf-long="Net revenue churn over the last thirty days">Churn</span><span class="num" data-pf-id="s3n">1.8%</span></div>
</section>
""", """
.stats { display: flex; flex-wrap: wrap; gap: 12px; padding: 16px; }
.stat { flex: 1 1 180px; min-width: 0; display: flex; flex-direction: column; gap: 4px; padding: 16px; border-radius: 12px; background: #f0fdf4; border: 1px solid #bbf7d0; }
.label { font-size: .8rem; color: #166534; text-transform: uppercase; letter-spacing: .04em; overflow-wrap: anywhere; }
.num { font-size: 1.75rem; font-weight: 700; color: #14532d; }
"""),

"data_table": ("""
<section class="tablewrap" data-pf-id="wrap">
  <h2 data-pf-id="caption" data-pf-long="Recent deployments across all production environments">Recent deployments</h2>
  <div class="scroller" data-pf-id="scroller">
    <table>
      <thead><tr><th>Service</th><th>Version</th><th>Status</th></tr></thead>
      <tbody>
        <tr><td data-pf-id="r1s">api</td><td>2.14.0</td><td data-pf-id="r1t">ok</td></tr>
        <tr><td data-pf-id="r2s">web</td><td>5.2.1</td><td data-pf-id="r2t">ok</td></tr>
        <tr><td data-pf-id="r3s">billing</td><td>1.9.3</td><td data-pf-id="r3t">rolled back</td></tr>
      </tbody>
    </table>
  </div>
</section>
""", """
.tablewrap { max-width: 900px; margin: 0 auto; padding: 16px; }
.tablewrap h2 { margin: 0 0 12px; font-size: 1.25rem; overflow-wrap: anywhere; }
.scroller { max-width: 100%; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 8px; border-bottom: 1px solid #e5e7eb; overflow-wrap: anywhere; }
th { font-size: .8rem; color: #6b7280; }
"""),

"breadcrumb_header": ("""
<header class="ph" data-pf-id="ph">
  <nav class="crumbs" data-pf-id="crumbs" data-pf-noovl="p">
    <a data-pf-id="b1" data-pf-noovl="b">Home</a><span>/</span>
    <a data-pf-id="b2" data-pf-noovl="b" data-pf-long="Infrastructure and platform services">Services</a><span>/</span>
    <span data-pf-id="b3" data-pf-noovl="b" data-pf-long="payments-gateway-production-eu-west">payments</span>
  </nav>
  <div class="titlebar" data-pf-id="titlebar" data-pf-noovl="p">
    <h1 data-pf-id="svc" data-pf-noovl="t" data-pf-long="payments-gateway-production-eu-west">payments</h1>
    <button data-pf-id="deploy" data-pf-noovl="t" data-pf-long="Deploy the latest build to production">Deploy</button>
  </div>
</header>
""", """
.ph { padding: 16px; border-bottom: 1px solid #e5e7eb; }
.crumbs { display: flex; flex-wrap: wrap; gap: 6px; font-size: .875rem; color: #6b7280; }
.crumbs a, .crumbs span { overflow-wrap: anywhere; min-width: 0; }
.titlebar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-top: 8px; }
.titlebar h1 { margin: 0; font-size: 1.5rem; overflow-wrap: anywhere; min-width: 0; }
.titlebar button { padding: 8px 16px; border: 0; border-radius: 8px; background: #2563eb; color: #fff; font: inherit; overflow-wrap: anywhere; max-width: 100%; }
"""),
}
