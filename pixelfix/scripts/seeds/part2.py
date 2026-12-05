"""Seed templates, part 2: interactive components (toggles), lists, content blocks."""

TEMPLATES = {
"tabs_panel": ("""
<section class="tabs" data-pf-id="tabs">
  <div class="tablist" data-pf-id="tablist">
    <button data-pf-id="t_overview" data-pf-noovl="t" data-pf-toggle="p_details" data-pf-long="Show the detailed technical specification">Details</button>
    <button data-pf-id="t_reviews" data-pf-noovl="t" data-pf-toggle="p_reviews" data-pf-long="Read customer reviews and ratings">Reviews</button>
  </div>
  <div class="panel" data-pf-id="p_details" hidden data-pf-long="Machined from a single block of recycled aluminium, weighs 410 grams, supports up to eight kilograms, and ships with a two-year warranty covering manufacturing defects.">Aluminium, 410 g, two-year warranty.</div>
  <div class="panel" data-pf-id="p_reviews" hidden data-pf-long="Rated 4.8 out of 5 by 1,204 customers. Most mention the sturdy build, the quiet hinge and how easily it folds into a laptop sleeve.">4.8 out of 5 from 1,204 reviews.</div>
</section>
""", """
.tabs { max-width: 680px; margin: 24px auto; padding: 0 16px; }
.tablist { display: flex; flex-wrap: wrap; gap: 8px; border-bottom: 1px solid #e5e7eb; padding-bottom: 8px; }
.tablist button { min-width: 0; padding: 8px 14px; border: 1px solid #d1d5db; border-radius: 999px; background: #fff; font: inherit; overflow-wrap: anywhere; }
.panel { padding: 16px 0; line-height: 1.5; overflow-wrap: anywhere; }
"""),

"modal_dialog": ("""
<main class="page">
  <button class="open" data-pf-id="open" data-pf-toggle="dialog" data-pf-long="Open the account deletion confirmation">Delete account</button>
  <div class="dialog" data-pf-id="dialog" hidden>
    <h2 data-pf-id="d_title" data-pf-noovl="d" data-pf-long="Permanently delete your account and all associated data?">Delete account?</h2>
    <p data-pf-id="d_text" data-pf-noovl="d" data-pf-long="This removes every project, invoice and API key in this workspace. Team members lose access immediately and this cannot be undone.">This cannot be undone.</p>
    <div class="d_actions" data-pf-id="d_actions" data-pf-noovl="d">
      <button data-pf-id="cancel" data-pf-noovl="a">Cancel</button>
      <button class="danger" data-pf-id="confirm" data-pf-noovl="a" data-pf-long="Yes, permanently delete everything">Delete</button>
    </div>
  </div>
</main>
""", """
.page { padding: 24px 16px; }
.open { padding: 10px 16px; border: 1px solid #fca5a5; border-radius: 8px; background: #fff; color: #b91c1c; font: inherit; overflow-wrap: anywhere; max-width: 100%; }
.dialog { margin: 24px auto 0; max-width: 440px; padding: 20px; border-radius: 12px; background: #fff; box-shadow: 0 10px 30px rgba(0,0,0,.2); }
.dialog h2 { margin: 0 0 8px; font-size: 1.25rem; overflow-wrap: anywhere; }
.dialog p { margin: 0 0 16px; color: #4b5563; overflow-wrap: anywhere; }
.d_actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; }
.d_actions button { min-width: 0; padding: 8px 14px; border: 1px solid #d1d5db; border-radius: 8px; background: #fff; font: inherit; overflow-wrap: anywhere; }
.d_actions .danger { background: #dc2626; border-color: #dc2626; color: #fff; }
"""),

"dropdown_menu": ("""
<header class="hdr" data-pf-id="hdr">
  <span class="logo" data-pf-id="logo" data-pf-noovl="h" data-pf-long="Fieldstone Incident Management">Fieldstone</span>
  <div class="menu" data-pf-id="menu" data-pf-noovl="h">
    <button data-pf-id="avatar_btn" data-pf-toggle="menu_list" data-pf-long="Account menu for Priya Raman">Account</button>
    <ul class="list" data-pf-id="menu_list" hidden>
      <li data-pf-id="m_profile" data-pf-long="Your profile and notification preferences">Profile</li>
      <li data-pf-id="m_billing" data-pf-long="Billing, invoices and payment methods">Billing</li>
      <li data-pf-id="m_logout">Log out</li>
    </ul>
  </div>
</header>
""", """
.hdr { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px; padding: 12px 16px; background: #fafafa; border-bottom: 1px solid #e5e7eb; }
.logo { font-weight: 700; overflow-wrap: anywhere; min-width: 0; }
.menu { min-width: 0; max-width: 100%; }
.menu button { padding: 6px 12px; border: 1px solid #d1d5db; border-radius: 8px; background: #fff; font: inherit; overflow-wrap: anywhere; max-width: 100%; }
.list { list-style: none; margin: 8px 0 0; padding: 8px; border: 1px solid #e5e7eb; border-radius: 8px; background: #fff; max-width: 280px; }
.list li { padding: 6px 8px; overflow-wrap: anywhere; }
"""),

"alert_banner": ("""
<div class="alert" data-pf-id="alert">
  <p class="msg" data-pf-id="msg" data-pf-noovl="a" data-pf-long="Scheduled maintenance on Saturday from 02:00 to 04:00 UTC. Dashboards stay readable, but new alerts may be delayed by up to ten minutes.">Maintenance on Saturday, 02:00 UTC.</p>
  <button class="x" data-pf-id="details_btn" data-pf-noovl="a" data-pf-toggle="details" data-pf-long="Show the full maintenance schedule">Details</button>
</div>
<p class="details" data-pf-id="details" hidden data-pf-long="Affected regions: eu-west, eu-central and us-east. Status updates will be posted every thirty minutes on the status page and in the incident channel.">Affected: eu-west, us-east.</p>
""", """
.alert { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; padding: 12px 16px; background: #fef3c7; border-bottom: 1px solid #fcd34d; }
.msg { flex: 1 1 240px; min-width: 0; margin: 0; overflow-wrap: anywhere; }
.x { flex: 0 1 auto; min-width: 0; padding: 6px 12px; border: 1px solid #d97706; border-radius: 6px; background: transparent; font: inherit; overflow-wrap: anywhere; }
.details { margin: 0; padding: 12px 16px; background: #fffbeb; overflow-wrap: anywhere; }
"""),

"chat_thread": ("""
<section class="chat" data-pf-id="chat">
  <div class="bubble them" data-pf-id="m1" data-pf-noovl="c" data-pf-long="Hey! Did the database migration finish on the staging cluster before the freeze started this morning?">Did the migration finish?</div>
  <div class="bubble me" data-pf-id="m2" data-pf-noovl="c" data-pf-long="Yes, it completed at 09:12 and all integrity checks passed. I also backfilled the audit table so reporting should be consistent now.">Yes, all checks passed.</div>
  <div class="bubble them" data-pf-id="m3" data-pf-noovl="c">Great, thanks!</div>
  <form class="composer" data-pf-id="composer" data-pf-noovl="c" onsubmit="return false"><input data-pf-id="msg_input" data-pf-noovl="k" placeholder="Message"><button data-pf-id="send" data-pf-noovl="k" data-pf-long="Send message">Send</button></form>
</section>
""", """
.chat { display: flex; flex-direction: column; gap: 8px; max-width: 560px; margin: 0 auto; padding: 16px; }
.bubble { max-width: 80%; padding: 10px 14px; border-radius: 16px; line-height: 1.4; overflow-wrap: anywhere; }
.them { align-self: flex-start; background: #f3f4f6; }
.me { align-self: flex-end; background: #2563eb; color: #fff; }
.composer { display: flex; gap: 8px; margin-top: 8px; }
.composer input { flex: 1 1 auto; min-width: 0; padding: 10px; border: 1px solid #d1d5db; border-radius: 999px; font: inherit; }
.composer button { flex: 0 1 auto; min-width: 0; padding: 10px 16px; border: 0; border-radius: 999px; background: #2563eb; color: #fff; font: inherit; overflow-wrap: anywhere; }
"""),

"comment_item": ("""
<article class="comment" data-pf-id="comment">
  <div class="av" data-pf-id="av" data-pf-noovl="c"></div>
  <div class="main" data-pf-id="main" data-pf-noovl="c">
    <div class="meta" data-pf-id="meta"><strong data-pf-id="who" data-pf-noovl="m" data-pf-long="Alexandra Kowalczyk-Brennan">Alex K.</strong><time data-pf-id="when" data-pf-noovl="m" data-pf-long="3 hours ago, edited">3h</time></div>
    <p data-pf-id="ctext" data-pf-long="I think we should split the retry logic out of the HTTP client entirely. Right now every caller has slightly different backoff behaviour and it makes incidents much harder to reason about.">Let's split out the retry logic.</p>
    <div class="acts" data-pf-id="acts"><button data-pf-id="reply" data-pf-noovl="b">Reply</button><button data-pf-id="like" data-pf-noovl="b" data-pf-long="Like this comment (12)">Like</button></div>
  </div>
</article>
""", """
.comment { display: flex; gap: 12px; max-width: 640px; margin: 24px auto; padding: 0 16px; }
.av { flex: 0 0 40px; height: 40px; border-radius: 50%; background: #fdba74; }
.main { flex: 1 1 auto; min-width: 0; }
.meta { display: flex; flex-wrap: wrap; gap: 4px 8px; font-size: .875rem; }
.meta strong, .meta time { overflow-wrap: anywhere; min-width: 0; }
.meta time { color: #6b7280; }
.main p { margin: 6px 0; overflow-wrap: anywhere; }
.acts { display: flex; flex-wrap: wrap; gap: 8px; }
.acts button { min-width: 0; padding: 4px 10px; border: 1px solid #e5e7eb; border-radius: 6px; background: #fff; font: inherit; font-size: .875rem; overflow-wrap: anywhere; }
"""),

"timeline": ("""
<ol class="tl" data-pf-id="tl">
  <li class="ev" data-pf-id="e1" data-pf-noovl="e"><span class="date" data-pf-id="e1d">09:02</span><span class="what" data-pf-id="e1w" data-pf-long="Alert fired: p99 latency above 2 seconds on the checkout service in eu-west">Alert fired</span></li>
  <li class="ev" data-pf-id="e2" data-pf-noovl="e"><span class="date" data-pf-id="e2d">09:05</span><span class="what" data-pf-id="e2w" data-pf-long="Incident declared and on-call engineer paged; status page updated">Incident declared</span></li>
  <li class="ev" data-pf-id="e3" data-pf-noovl="e"><span class="date" data-pf-id="e3d">09:41</span><span class="what" data-pf-id="e3w" data-pf-long="Bad deploy rolled back; latency recovered to normal within four minutes">Rolled back</span></li>
</ol>
""", """
.tl { list-style: none; max-width: 640px; margin: 24px auto; padding: 0 16px; border-left: 2px solid #c7d2fe; }
.ev { display: flex; flex-wrap: wrap; gap: 4px 12px; padding: 8px 0 8px 12px; }
.date { flex: 0 0 auto; font-family: ui-monospace, monospace; color: #4338ca; }
.what { flex: 1 1 200px; min-width: 0; overflow-wrap: anywhere; }
"""),

"stepper": ("""
<nav class="steps" data-pf-id="steps">
  <div class="step done" data-pf-id="st1" data-pf-noovl="s"><span class="n">1</span><span data-pf-id="st1l" data-pf-long="Shipping address and delivery preferences">Shipping</span></div>
  <div class="step current" data-pf-id="st2" data-pf-noovl="s"><span class="n">2</span><span data-pf-id="st2l" data-pf-long="Payment method and billing details">Payment</span></div>
  <div class="step" data-pf-id="st3" data-pf-noovl="s"><span class="n">3</span><span data-pf-id="st3l" data-pf-long="Review your order and confirm">Review</span></div>
</nav>
""", """
.steps { display: flex; flex-direction: column; gap: 8px; padding: 16px; max-width: 900px; margin: 0 auto; }
@media (min-width: 600px) { .steps { flex-direction: row; } }
.step { flex: 1 1 0; min-width: 0; display: flex; align-items: center; gap: 8px; padding: 10px; border-radius: 8px; background: #f3f4f6; }
.step span:last-child { min-width: 0; overflow-wrap: anywhere; }
.n { flex: 0 0 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; background: #d1d5db; }
.done .n { background: #10b981; color: #fff; }
.current { background: #dbeafe; }
"""),

"cookie_banner": ("""
<main class="content"><p data-pf-id="body_text" data-pf-long="Welcome to the documentation. Start with the quickstart guide, then read about authentication, rate limits and webhooks before going to production.">Welcome to the docs.</p></main>
<div class="cookies" data-pf-id="cookies">
  <p data-pf-id="ck_text" data-pf-noovl="k" data-pf-long="We use strictly necessary cookies to keep you signed in, and optional analytics cookies to understand which pages are useful. You can change this at any time.">We use cookies to keep you signed in.</p>
  <div class="ck_btns" data-pf-id="ck_btns" data-pf-noovl="k">
    <button data-pf-id="ck_reject" data-pf-noovl="b" data-pf-long="Reject optional cookies">Reject</button>
    <button data-pf-id="ck_accept" data-pf-noovl="b" data-pf-long="Accept all cookies">Accept</button>
  </div>
</div>
""", """
.content { padding: 24px 16px; overflow-wrap: anywhere; }
.cookies { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin: 16px; padding: 16px; border-radius: 12px; background: #1f2937; color: #f9fafb; }
.cookies p { flex: 1 1 260px; min-width: 0; margin: 0; overflow-wrap: anywhere; }
.ck_btns { display: flex; flex-wrap: wrap; gap: 8px; min-width: 0; }
.ck_btns button { min-width: 0; padding: 8px 14px; border: 1px solid #6b7280; border-radius: 8px; background: transparent; color: #f9fafb; font: inherit; overflow-wrap: anywhere; }
"""),

"profile_header": ("""
<header class="profile" data-pf-id="profile">
  <div class="pic" data-pf-id="pic" data-pf-noovl="p"></div>
  <div class="who" data-pf-id="who" data-pf-noovl="p">
    <h1 data-pf-id="pname" data-pf-long="Dr. Oluwaseun Adebayo-Fitzgerald">Seun Adebayo</h1>
    <p data-pf-id="role" data-pf-long="Principal Engineer, Distributed Storage and Replication">Principal Engineer</p>
  </div>
  <div class="pbtns" data-pf-id="pbtns" data-pf-noovl="p">
    <button data-pf-id="follow" data-pf-noovl="b">Follow</button>
    <button data-pf-id="message" data-pf-noovl="b" data-pf-long="Send a direct message">Message</button>
  </div>
</header>
""", """
.profile { display: flex; flex-wrap: wrap; align-items: center; gap: 16px; padding: 24px 16px; max-width: 960px; margin: 0 auto; }
.pic { flex: 0 0 72px; height: 72px; border-radius: 50%; background: #86efac; }
.who { flex: 1 1 220px; min-width: 0; }
.who h1 { margin: 0; font-size: 1.5rem; overflow-wrap: anywhere; }
.who p { margin: 4px 0 0; color: #6b7280; overflow-wrap: anywhere; }
.pbtns { display: flex; flex-wrap: wrap; gap: 8px; min-width: 0; }
.pbtns button { min-width: 0; padding: 8px 16px; border: 1px solid #d1d5db; border-radius: 999px; background: #fff; font: inherit; overflow-wrap: anywhere; }
"""),

"settings_form": ("""
<form class="settings" data-pf-id="settings" onsubmit="return false">
  <div class="setting" data-pf-id="row1" data-pf-noovl="r"><span data-pf-id="row1l" data-pf-noovl="r1" data-pf-long="Email me a weekly summary of incidents and response times">Weekly summary</span><input type="checkbox" data-pf-id="row1c" data-pf-noovl="r1" checked></div>
  <div class="setting" data-pf-id="row2" data-pf-noovl="r"><span data-pf-id="row2l" data-pf-noovl="r2" data-pf-long="Send push notifications for high-severity alerts outside working hours">Night alerts</span><input type="checkbox" data-pf-id="row2c" data-pf-noovl="r2"></div>
  <div class="setting" data-pf-id="row3" data-pf-noovl="r"><span data-pf-id="row3l" data-pf-noovl="r3" data-pf-long="Show experimental features before they are generally available">Beta features</span><input type="checkbox" data-pf-id="row3c" data-pf-noovl="r3"></div>
  <button data-pf-id="save" data-pf-noovl="r" data-pf-long="Save notification preferences">Save</button>
</form>
""", """
.settings { display: flex; flex-direction: column; gap: 4px; max-width: 560px; margin: 24px auto; padding: 0 16px; }
.setting { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 12px 0; border-bottom: 1px solid #e5e7eb; }
.setting span { min-width: 0; overflow-wrap: anywhere; }
.setting input { flex: 0 0 auto; width: 20px; height: 20px; }
.settings button { align-self: flex-start; max-width: 100%; margin-top: 12px; padding: 10px 18px; border: 0; border-radius: 8px; background: #111827; color: #fff; font: inherit; overflow-wrap: anywhere; }
"""),

"cart_summary": ("""
<aside class="cart" data-pf-id="cart">
  <h2 data-pf-id="ch" data-pf-long="Order summary for delivery to Rotterdam">Order summary</h2>
  <div class="line" data-pf-id="l1" data-pf-noovl="l"><span data-pf-id="l1n" data-pf-noovl="l1" data-pf-long="Ergonomic aluminium laptop stand (space grey)">Laptop stand</span><span data-pf-id="l1p" data-pf-noovl="l1">$49.00</span></div>
  <div class="line" data-pf-id="l2" data-pf-noovl="l"><span data-pf-id="l2n" data-pf-noovl="l2" data-pf-long="Braided USB-C to USB-C cable, two metres">USB-C cable</span><span data-pf-id="l2p" data-pf-noovl="l2">$12.00</span></div>
  <div class="line total" data-pf-id="tot" data-pf-noovl="l"><span data-pf-id="totn" data-pf-noovl="t" data-pf-long="Total including VAT and shipping">Total</span><span data-pf-id="totp" data-pf-noovl="t">$61.00</span></div>
  <button data-pf-id="checkout" data-pf-noovl="l" data-pf-long="Continue to secure checkout">Checkout</button>
</aside>
""", """
.cart { max-width: 380px; margin: 24px auto; padding: 20px; border: 1px solid #e5e7eb; border-radius: 12px; }
.cart h2 { margin: 0 0 12px; font-size: 1.125rem; overflow-wrap: anywhere; }
.line { display: flex; justify-content: space-between; gap: 12px; padding: 6px 0; }
.line span:first-child { min-width: 0; overflow-wrap: anywhere; }
.line span:last-child { flex: 0 0 auto; }
.total { border-top: 1px solid #e5e7eb; margin-top: 6px; padding-top: 10px; font-weight: 700; }
.cart button { width: 100%; margin-top: 12px; padding: 12px; border: 0; border-radius: 8px; background: #16a34a; color: #fff; font: inherit; overflow-wrap: anywhere; }
"""),
}
