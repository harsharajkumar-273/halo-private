"""Seed templates, part 3: grids, media, utility pages."""

TEMPLATES = {
"feature_grid": ("""
<section class="features" data-pf-id="features">
  <div class="f" data-pf-id="f1" data-pf-noovl="f"><div class="icon"></div><h3 data-pf-id="f1h" data-pf-long="Automatic retries with exponential backoff">Retries</h3><p data-pf-id="f1p" data-pf-long="Failed deliveries are retried for up to seventy-two hours with jitter, so brief outages never lose events.">Never lose an event.</p></div>
  <div class="f" data-pf-id="f2" data-pf-noovl="f"><div class="icon"></div><h3 data-pf-id="f2h" data-pf-long="Signed payloads and replay protection">Security</h3><p data-pf-id="f2p" data-pf-long="Every request carries an HMAC signature and timestamp so receivers can reject tampered or replayed messages.">Signed requests.</p></div>
  <div class="f" data-pf-id="f3" data-pf-noovl="f"><div class="icon"></div><h3 data-pf-id="f3h" data-pf-long="Searchable delivery logs for ninety days">Logs</h3><p data-pf-id="f3p" data-pf-long="Inspect the exact request and response for every attempt, filter by status code, and replay any delivery.">Inspect every attempt.</p></div>
</section>
""", """
.features { display: grid; grid-template-columns: 1fr; gap: 24px; max-width: 1080px; margin: 0 auto; padding: 32px 16px; }
@media (min-width: 760px) { .features { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
.f { min-width: 0; }
.icon { width: 40px; height: 40px; border-radius: 10px; background: #c4b5fd; margin-bottom: 12px; }
.f h3 { margin: 0 0 6px; overflow-wrap: anywhere; }
.f p { margin: 0; color: #4b5563; overflow-wrap: anywhere; }
"""),

"team_grid": ("""
<section class="team" data-pf-id="team">
  <div class="m" data-pf-id="p1" data-pf-noovl="t"><div class="face"></div><strong data-pf-id="p1n" data-pf-long="Margarethe Vandenberghe-Okafor">Greta V.</strong><span data-pf-id="p1r" data-pf-long="Head of Developer Experience">DevEx</span></div>
  <div class="m" data-pf-id="p2" data-pf-noovl="t"><div class="face"></div><strong data-pf-id="p2n" data-pf-long="Rajasekharan Subramaniam">Raj S.</strong><span data-pf-id="p2r" data-pf-long="Staff Engineer, Query Planner">Engineering</span></div>
  <div class="m" data-pf-id="p3" data-pf-noovl="t"><div class="face"></div><strong data-pf-id="p3n">Lee Chen</strong><span data-pf-id="p3r" data-pf-long="Product Design Lead, Onboarding">Design</span></div>
  <div class="m" data-pf-id="p4" data-pf-noovl="t"><div class="face"></div><strong data-pf-id="p4n">Ana Ruiz</strong><span data-pf-id="p4r" data-pf-long="Customer Success, Enterprise Accounts">Success</span></div>
</section>
""", """
.team { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: 16px; max-width: 1000px; margin: 0 auto; padding: 24px 16px; }
.m { display: flex; flex-direction: column; align-items: center; gap: 4px; text-align: center; min-width: 0; }
.face { width: 80px; height: 80px; border-radius: 50%; background: #fbcfe8; }
.m strong, .m span { max-width: 100%; overflow-wrap: anywhere; }
.m span { color: #6b7280; font-size: .875rem; }
"""),

"pagination": ("""
<nav class="pager" data-pf-id="pager">
  <a data-pf-id="prev" data-pf-noovl="p" data-pf-long="Previous page of results">Previous</a>
  <div class="pages" data-pf-id="pages" data-pf-noovl="p">
    <a data-pf-id="pg1" data-pf-noovl="n">1</a><a data-pf-id="pg2" data-pf-noovl="n" class="on">2</a><a data-pf-id="pg3" data-pf-noovl="n">3</a><a data-pf-id="pg4" data-pf-noovl="n">4</a>
  </div>
  <a data-pf-id="next" data-pf-noovl="p" data-pf-long="Next page of results">Next</a>
</nav>
""", """
.pager { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; max-width: 640px; margin: 24px auto; padding: 0 16px; }
.pager > a { min-width: 0; padding: 6px 12px; border: 1px solid #d1d5db; border-radius: 6px; overflow-wrap: anywhere; }
.pages { display: flex; flex-wrap: wrap; gap: 4px; }
.pages a { display: inline-block; width: 36px; padding: 6px 0; text-align: center; border-radius: 6px; }
.pages .on { background: #1d4ed8; color: #fff; }
"""),

"notification_list": ("""
<section class="notes" data-pf-id="notes">
  <h2 data-pf-id="nh" data-pf-long="Notifications from the last seven days">Notifications</h2>
  <div class="n" data-pf-id="n1" data-pf-noovl="n"><span class="dot"></span><p data-pf-id="n1t" data-pf-long="Your export of 48,000 rows from the billing workspace is ready to download.">Your export is ready.</p><time data-pf-id="n1w">2m</time></div>
  <div class="n" data-pf-id="n2" data-pf-noovl="n"><span class="dot"></span><p data-pf-id="n2t" data-pf-long="Alexandra mentioned you in a comment on the retry-logic design document.">Alex mentioned you.</p><time data-pf-id="n2w">1h</time></div>
  <div class="n" data-pf-id="n3" data-pf-noovl="n"><span class="dot"></span><p data-pf-id="n3t">Invoice paid.</p><time data-pf-id="n3w">3d</time></div>
</section>
""", """
.notes { max-width: 520px; margin: 24px auto; padding: 0 16px; }
.notes h2 { font-size: 1.125rem; overflow-wrap: anywhere; }
.n { display: flex; align-items: flex-start; gap: 10px; padding: 10px 0; border-bottom: 1px solid #f3f4f6; }
.dot { flex: 0 0 8px; height: 8px; margin-top: 7px; border-radius: 50%; background: #3b82f6; }
.n p { flex: 1 1 auto; min-width: 0; margin: 0; overflow-wrap: anywhere; }
.n time { flex: 0 0 auto; color: #9ca3af; font-size: .8rem; }
"""),

"kanban_column": ("""
<section class="board" data-pf-id="board">
  <div class="col" data-pf-id="todo" data-pf-noovl="c"><h3 data-pf-id="todo_h">To do</h3><div class="card" data-pf-id="k1" data-pf-long="Migrate the session store from Redis 6 to Redis 7 with zero downtime">Migrate session store</div></div>
  <div class="col" data-pf-id="doing" data-pf-noovl="c"><h3 data-pf-id="doing_h" data-pf-long="In progress this sprint">Doing</h3><div class="card" data-pf-id="k2" data-pf-long="Add per-tenant rate limits to the public ingestion API">Tenant rate limits</div></div>
  <div class="col" data-pf-id="done" data-pf-noovl="c"><h3 data-pf-id="done_h">Done</h3><div class="card" data-pf-id="k3">Fix flaky e2e test</div></div>
</section>
""", """
.board { display: flex; flex-direction: column; gap: 12px; padding: 16px; }
@media (min-width: 720px) { .board { flex-direction: row; align-items: flex-start; } }
.col { flex: 1 1 0; min-width: 0; padding: 12px; border-radius: 10px; background: #f1f5f9; }
.col h3 { margin: 0 0 8px; font-size: .9rem; overflow-wrap: anywhere; }
.card { padding: 10px; border-radius: 8px; background: #fff; box-shadow: 0 1px 2px rgba(0,0,0,.1); overflow-wrap: anywhere; }
"""),

"player_bar": ("""
<footer class="player" data-pf-id="player">
  <div class="track" data-pf-id="track" data-pf-noovl="p">
    <div class="art"></div>
    <div class="meta"><strong data-pf-id="song" data-pf-long="Variations on a Theme by Paganini, Op. 43 (Live at Concertgebouw)">Variations</strong><span data-pf-id="artist" data-pf-long="Royal Philharmonic Orchestra and Chorus">RPO</span></div>
  </div>
  <div class="controls" data-pf-id="controls" data-pf-noovl="p">
    <button data-pf-id="back" data-pf-noovl="b">Prev</button><button data-pf-id="play" data-pf-noovl="b">Play</button><button data-pf-id="fwd" data-pf-noovl="b">Next</button>
  </div>
</footer>
""", """
.player { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 16px; background: #18181b; color: #fafafa; }
.track { display: flex; align-items: center; gap: 10px; flex: 1 1 240px; min-width: 0; }
.art { flex: 0 0 44px; height: 44px; border-radius: 6px; background: #f472b6; }
.meta { display: flex; flex-direction: column; min-width: 0; }
.meta strong, .meta span { overflow-wrap: anywhere; }
.meta span { color: #a1a1aa; font-size: .8rem; }
.controls { display: flex; gap: 8px; }
.controls button { padding: 6px 12px; border: 1px solid #52525b; border-radius: 999px; background: transparent; color: #fafafa; font: inherit; }
"""),

"weather_card": ("""
<article class="weather" data-pf-id="weather">
  <div class="now" data-pf-id="now" data-pf-noovl="w"><span class="temp" data-pf-id="temp">14°</span><span data-pf-id="city" data-pf-long="Rotterdam, South Holland, Netherlands">Rotterdam</span></div>
  <ul class="days" data-pf-id="days" data-pf-noovl="w">
    <li data-pf-id="d1" data-pf-noovl="d"><span data-pf-id="d1n" data-pf-long="Tomorrow">Tue</span> 12°</li>
    <li data-pf-id="d2" data-pf-noovl="d"><span data-pf-id="d2n" data-pf-long="Wednesday">Wed</span> 9°</li>
    <li data-pf-id="d3" data-pf-noovl="d"><span data-pf-id="d3n" data-pf-long="Thursday">Thu</span> 11°</li>
  </ul>
</article>
""", """
.weather { max-width: 420px; margin: 24px auto; padding: 20px; border-radius: 16px; background: linear-gradient(160deg, #60a5fa, #1e3a8a); color: #fff; }
.now { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px 12px; }
.now span:last-child { min-width: 0; overflow-wrap: anywhere; }
.temp { font-size: 3rem; font-weight: 700; }
.days { display: flex; flex-wrap: wrap; gap: 8px; list-style: none; margin: 16px 0 0; padding: 0; }
.days li { flex: 1 1 80px; min-width: 0; padding: 8px; border-radius: 8px; background: rgba(255,255,255,.15); text-align: center; overflow-wrap: anywhere; }
"""),

"invoice_summary": ("""
<section class="invoice" data-pf-id="invoice">
  <div class="ihead" data-pf-id="ihead">
    <h1 data-pf-id="inum" data-pf-noovl="h" data-pf-long="Invoice INV-2026-000481 (December)">INV-481</h1>
    <span class="badge" data-pf-id="status" data-pf-noovl="h" data-pf-long="Paid in full on 2 December">Paid</span>
  </div>
  <dl class="facts" data-pf-id="facts">
    <dt data-pf-id="bt">Billed to</dt><dd data-pf-id="bv" data-pf-long="Fieldstone Logistics B.V., Wilhelminakade 91, 3072 AP Rotterdam">Fieldstone B.V.</dd>
    <dt data-pf-id="at">Amount</dt><dd data-pf-id="av">€1,240.00</dd>
  </dl>
</section>
""", """
.invoice { max-width: 640px; margin: 24px auto; padding: 0 16px; }
.ihead { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; }
.ihead h1 { margin: 0; font-size: 1.5rem; min-width: 0; overflow-wrap: anywhere; }
.badge { padding: 4px 10px; border-radius: 999px; background: #dcfce7; color: #166534; font-size: .8rem; max-width: 100%; overflow-wrap: anywhere; }
.facts { display: grid; grid-template-columns: 1fr; gap: 4px 16px; margin-top: 16px; }
@media (min-width: 520px) { .facts { grid-template-columns: 120px minmax(0, 1fr); } }
.facts dt { color: #6b7280; }
.facts dd { margin: 0; overflow-wrap: anywhere; }
"""),

"video_card": ("""
<article class="vid" data-pf-id="vid">
  <div class="frame" data-pf-id="frame"><span class="dur" data-pf-id="dur">12:48</span></div>
  <h3 data-pf-id="vt" data-pf-long="Designing idempotent APIs: retries, keys and the exactly-once myth explained">Designing idempotent APIs</h3>
  <p data-pf-id="vc" data-pf-long="Northwind Engineering Talks · 48,210 views · 3 weeks ago">Northwind · 48k views</p>
</article>
""", """
.vid { max-width: 420px; margin: 24px auto; padding: 0 16px; }
.frame { position: relative; aspect-ratio: 16 / 9; border-radius: 12px; background: #334155; }
.dur { position: absolute; right: 8px; bottom: 8px; padding: 2px 6px; border-radius: 4px; background: rgba(0,0,0,.75); color: #fff; font-size: .75rem; }
.vid h3 { margin: 10px 0 4px; font-size: 1rem; overflow-wrap: anywhere; }
.vid p { margin: 0; color: #6b7280; font-size: .875rem; overflow-wrap: anywhere; }
"""),

"pricing_toggle": ("""
<section class="pt" data-pf-id="pt">
  <div class="switch" data-pf-id="switch">
    <button data-pf-id="yearly_btn" data-pf-toggle="yearly_note" data-pf-long="Show the discount for yearly billing">Yearly billing</button>
  </div>
  <p class="note" data-pf-id="yearly_note" hidden data-pf-long="Pay yearly and get two months free on every plan, billed once per year with a full refund available within the first thirty days.">Save 2 months with yearly billing.</p>
  <div class="tiers" data-pf-id="tiers">
    <div class="tier" data-pf-id="tier_a" data-pf-noovl="t"><h3 data-pf-id="ta" data-pf-long="Starter for side projects">Starter</h3><p data-pf-id="tap">$0</p></div>
    <div class="tier" data-pf-id="tier_b" data-pf-noovl="t"><h3 data-pf-id="tb" data-pf-long="Business for growing companies">Business</h3><p data-pf-id="tbp">$49</p></div>
  </div>
</section>
""", """
.pt { max-width: 760px; margin: 24px auto; padding: 0 16px; }
.switch button { padding: 8px 14px; border: 1px solid #a78bfa; border-radius: 999px; background: #f5f3ff; font: inherit; overflow-wrap: anywhere; max-width: 100%; }
.note { padding: 8px 12px; border-radius: 8px; background: #ede9fe; overflow-wrap: anywhere; }
.tiers { display: grid; grid-template-columns: 1fr; gap: 12px; margin-top: 16px; }
@media (min-width: 560px) { .tiers { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.tier { min-width: 0; padding: 16px; border: 1px solid #e5e7eb; border-radius: 12px; }
.tier h3 { margin: 0 0 6px; overflow-wrap: anywhere; }
.tier p { margin: 0; font-size: 1.5rem; font-weight: 700; }
"""),

"error_404": ("""
<main class="err" data-pf-id="err">
  <p class="code" data-pf-id="code" data-pf-noovl="e">404</p>
  <h1 data-pf-id="eh" data-pf-noovl="e" data-pf-long="We couldn't find the page you were looking for in this workspace">Page not found</h1>
  <div class="eb" data-pf-id="eb" data-pf-noovl="e">
    <a data-pf-id="home" data-pf-noovl="b" data-pf-long="Go back to the dashboard home page">Go home</a>
    <a data-pf-id="support" data-pf-noovl="b" data-pf-long="Contact our support team">Contact support</a>
  </div>
</main>
""", """
.err { display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 64px 16px; text-align: center; }
.code { margin: 0; font-size: 4rem; font-weight: 800; color: #e11d48; }
.err h1 { margin: 0; max-width: 560px; overflow-wrap: anywhere; }
.eb { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; margin-top: 12px; }
.eb a { max-width: 100%; padding: 10px 16px; border-radius: 8px; border: 1px solid #fda4af; overflow-wrap: anywhere; }
"""),

"file_upload": ("""
<section class="up" data-pf-id="up">
  <div class="drop" data-pf-id="drop">
    <p data-pf-id="drop_text" data-pf-long="Drag CSV, JSON or Parquet files here, up to two gigabytes each, or choose them from your computer">Drag files here</p>
    <button data-pf-id="browse" data-pf-long="Choose files from your computer">Browse</button>
  </div>
  <div class="file" data-pf-id="file1" data-pf-noovl="f"><span data-pf-id="f1name" data-pf-noovl="fx" data-pf-long="customer_transactions_2026_q3_cleaned_final_v2.parquet">data.csv</span><span data-pf-id="f1size" data-pf-noovl="fx">1.2 MB</span></div>
</section>
""", """
.up { max-width: 560px; margin: 24px auto; padding: 0 16px; }
.drop { display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 32px 16px; border: 2px dashed #93c5fd; border-radius: 12px; text-align: center; }
.drop p { margin: 0; overflow-wrap: anywhere; }
.drop button { max-width: 100%; padding: 8px 16px; border: 0; border-radius: 8px; background: #2563eb; color: #fff; font: inherit; overflow-wrap: anywhere; }
.file { display: flex; justify-content: space-between; gap: 12px; margin-top: 12px; padding: 10px 12px; border-radius: 8px; background: #f1f5f9; }
.file span:first-child { min-width: 0; overflow-wrap: anywhere; }
.file span:last-child { flex: 0 0 auto; color: #64748b; }
"""),
}
