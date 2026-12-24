"""Exercise the production frontend and HTTP API on an isolated, restartable SQLite database."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]


def serve(port):
    import threading
    import uvicorn
    server=uvicorn.Server(uvicorn.Config("backend.main:app",host="127.0.0.1",port=int(port),
                                       log_level="info",access_log=False,timeout_graceful_shutdown=5))
    def stop_on_input():
        marker=Path(os.environ["SG_JOURNEY_STOP"])
        while not marker.exists():
            time.sleep(.1)
        server.should_exit=True
    threading.Thread(target=stop_on_input,daemon=True).start()
    server.run()


def stop(child):
    if child.poll() is None:
        child.stop_marker.touch()
    child.wait(timeout=25)


def check_entry(context, origin):
    """Check the two panels of the mountain login without using a real microphone."""
    page = context.new_page()
    errors, auth_calls = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda req: auth_calls.append(req.url) if "/api/auth/" in req.url else None)
    page.add_init_script("""(() => {
      window.SpeechRecognition = window.webkitSpeechRecognition = undefined
      if (!sessionStorage.getItem("mock-entry-speech")) return
      window.starts = 0
      window.SpeechRecognition = class {
        start() { window.starts++; window.entrySpeech = this; this.onstart?.() }
        abort() { window.entrySpeech = null }
        stop() { this.abort() }
      }
    })()""")
    entry = page.locator("#login-intro")
    voice = entry.locator(".eg-voice")
    video = page.locator(".sg-access .sg-cover video")
    card = page.locator(".eg-card")
    dots = page.locator(".eg-slides")
    password = page.locator('input[name="password"]')

    def check_scene(original):
        assert page.locator(".sg-access .login-orb").count() == 0
        page.locator(".sg-access canvas.login-stars").wait_for()
        card.wait_for()
        video.wait_for()
        assert video.evaluate("(current, original) => current === original", original)

    def check_card(title):
        dots.get_by_role("button", name=title, exact=True, pressed=True).wait_for()
        card.locator('.eg-face[data-depth="0"]').filter(has_text=title).wait_for()

    def check_intro(original):
        entry.get_by_role("heading", name="in focus").wait_for()
        assert not password.is_visible()
        check_scene(original)

    def check_form(original):
        page.get_by_role("heading", name="Welcome back", exact=True).wait_for()
        assert not entry.is_visible()
        assert page.get_by_label("Email address").is_editable()
        assert password.is_editable() and password.input_value() == ""
        check_scene(original)

    try:
        page.goto(origin)
        original = video.element_handle()
        check_intro(original)
        night = "parseFloat(getComputedStyle(document.querySelector('.sg-access')).getPropertyValue('--night'))"
        page.mouse.move(1, 120)
        page.wait_for_function(f"() => {night} < 0.1")
        page.mouse.move(page.viewport_size["width"] - 2, 120)
        page.wait_for_function(f"() => {night} > 0.9")

        check_card("Net sales")
        card.click()
        check_card("Open pipeline")
        dots.get_by_role("button", name="Gross profit", exact=True).click()
        check_card("Gross profit")
        card.press("ArrowLeft")
        check_card("Open pipeline")
        card.press("ArrowRight")
        check_card("Gross profit")

        assert voice.is_disabled()
        entry.locator(".eg-email").click()
        check_form(original)
        page.get_by_text("Sign in to your SalesGenie workspace.", exact=True).wait_for()
        page.locator(".entry-back").click()
        check_intro(original)
        entry.locator(".eg-roles button").first.click()
        check_form(original)
        page.locator(".entry-back").click()
        check_intro(original)

        page.evaluate("sessionStorage.setItem('mock-entry-speech','1')")
        page.reload()
        original = video.element_handle()
        check_intro(original)
        assert page.evaluate("window.starts") == 0
        voice.click()
        check_form(original)
        page.locator(".eg-hint").wait_for()
        page.evaluate("window.entrySpeech.onerror({error:'not-allowed'})")
        page.locator(".eg-hint").filter(has_text="Microphone access was blocked").wait_for()
        check_form(original)
        page.locator(".entry-back").click()
        check_intro(original)

        voice.click()
        check_form(original)
        page.locator(".entry-back").click()
        check_intro(original)
        assert page.evaluate("!window.entrySpeech")

        voice.click()
        check_form(original)
        page.evaluate("""() => {
          const result = Object.assign([{transcript:"Open manager workspace"}], {isFinal:true})
          window.entrySpeech.onresult({resultIndex:0,results:[result]})
        }""")
        page.get_by_text("Manager sign-in").wait_for()
        check_form(original)
        assert page.evaluate("window.starts === 3 && !window.entrySpeech")
        assert not page.evaluate("localStorage.getItem('sg-signed-in')")
        assert not auth_calls, auth_calls
        assert not errors, errors
        print("Verified mountain login, sky changes, sample cards, email fallback and voice entry.", flush=True)
    finally:
        page.close()


def check_profile(page, origin):
    page.get_by_role("link",name="My profile").click()
    page.get_by_role("heading",name="My profile").wait_for()
    name=page.get_by_label("Display name",exact=True)
    original=name.input_value()
    for value in ("Mira Test",original):
        name.fill(value)
        page.get_by_role("button",name="Save changes",exact=True).click()
        page.get_by_text("Your display name has been saved.").wait_for()
        page.reload()
        name.wait_for()
        assert name.input_value()==value
    page.goto(origin+"/command")
    page.locator(".sales-gallery").wait_for()


def check_workspace_upgrades(page, origin):
    """All writes run against the temporary, seeded database in main()."""
    def button(name):
        return page.get_by_role("button", name=name, exact=True).first

    page.locator(".top-avatar img").wait_for()
    page.locator(".sg-topics").get_by_text("Team", exact=True).click()
    page.locator(".sg-highlight .sg-person-image").first.wait_for()
    page.locator(".sg-topics").get_by_text("Products", exact=True).click()
    page.locator(".sg-highlight").filter(has_text="Atlas analytics").wait_for()
    button("Compare profit").click()
    page.locator(".sg-profit-bar").first.wait_for()
    button("Focus Sales by product").click()
    page.locator("dialog[open] .sg-profit-bar").first.wait_for()
    page.keyboard.press("Escape")
    page.locator("dialog[open]").wait_for(state="hidden")
    page.keyboard.press("Control+k")
    page.locator("[cmdk-input]").fill("ATLAS")
    page.locator("[cmdk-item]").filter(has_text="Atlas analytics").click()
    page.wait_for_url("**/records?sku=ATLAS")
    page.locator(".sg-filters summary").click()
    button("Reset filters").click()
    page.locator(".sg-deal-board [data-pipe-id='2']").wait_for()
    writes = []
    def capture(request):
        if request.method in ("PUT", "PATCH", "POST") and "/api/workspace/deals" in request.url:
            writes.append(request.url)
    page.on("request", capture)
    button("Simulator").click()
    page.get_by_label("Deal to simulate").select_option("1")
    page.locator(".sim-results").filter(has_text="Current weight 40%").wait_for()
    page.get_by_label("Deal to simulate").select_option("sample")
    page.get_by_label("Example amount (INR)").fill("80000")
    page.locator(".sim-presets button").nth(1).click()
    assert page.locator(".sim-results output").inner_text() == "₹48,000"
    assert not writes, writes
    button("Pipeline").click()
    first_deal = page.locator(".sg-deal-board [data-pipe-id='1']")
    first_deal.evaluate("card=>card.scrollIntoView({block:'center',behavior:'instant'})")
    first_deal.locator(".pipe-card-heading").drag_to(page.locator(".sg-deal-board [data-stage='Won'] header"))
    page.locator("[data-stage='Won'] [data-pipe-id='1']").wait_for()
    page.reload()
    page.locator("[data-stage='Won'] [data-pipe-id='1']").wait_for()
    first_deal.locator("select").select_option("Open")
    page.locator("[data-stage='Open'] [data-pipe-id='1']").wait_for()
    assert len(writes) == 2, writes
    page.remove_listener("request",capture)
    button("Table").click()
    page.locator(".sg-deal-board table").wait_for()
    page.goto(origin+"/leads")
    lead = page.locator(".sg-pipeline [data-pipe-id='1'] select")
    original = lead.input_value()
    next_stage = "Proposal" if original != "Proposal" else "Qualified"
    lead.select_option(next_stage)
    page.locator(f"[data-stage='{next_stage}'] [data-pipe-id='1']").wait_for()
    page.reload()
    page.locator(f"[data-stage='{next_stage}'] [data-pipe-id='1']").wait_for()
    lead.select_option(original)
    page.locator(f"[data-stage='{original}'] [data-pipe-id='1']").wait_for()
    button("Table").click()
    page.locator(".lead-table").wait_for()
    page.goto(origin+"/command")
    page.locator(".sales-gallery").wait_for()
    print("Briefing, chart focus, search, simulation and saved pipeline moves passed.",flush=True)


def check_access_and_crm(page, origin):
    """Simulate browser recognition and HubSpot, with no microphone or external traffic."""
    def button(name):
        return page.get_by_role("button", name=name, exact=True).first

    def say(text):
        page.evaluate("text=>window.fakeSpeech.onresult({results:[[{transcript:text}]]})", text)

    button("Text size").click()
    button("Decrease text size").click()
    assert page.locator("html").get_attribute("data-text-size") == "90"
    page.reload()
    page.locator("html[data-text-size='90'] .sg-voice-trigger").wait_for()
    page.evaluate("""() => {
      window.SpeechRecognition = class {
        start() { window.fakeSpeech = this; this.onstart(); }
        abort() { window.fakeSpeech = null; }
      }
    }""")
    button("Voice access").click()
    assert page.evaluate("!window.fakeSpeech")
    button("Start listening").click()
    button("Stop listening").wait_for()
    say("Larger text")
    page.locator("html[data-text-size='100']").wait_for()
    say("Open leads")
    page.wait_for_url("**/leads")
    page.locator(".leads-page").wait_for()
    say("Search for Atlas")
    search = page.locator("[cmdk-input]")
    search.wait_for()
    assert search.input_value() == "Atlas"
    assert page.evaluate("!window.fakeSpeech")
    button("Close search").click()
    page.evaluate("window.SpeechRecognition=window.webkitSpeechRecognition=undefined")
    button("Voice access").click()
    page.get_by_label("Type a command").fill("Open CRM integrations")
    button("Run command").click()
    page.wait_for_url("**/crm")
    print("Verified text size, simulated speech, voice search and keyboard fallback", flush=True)

    connected = False
    submitted = []
    sample = [{"external_id":str(i), "company_name":"Test "+str(i)} for i in range(1,4)]
    def crm(route):
        nonlocal connected
        req = route.request
        path = req.url.split("/integrations/crm/")[1]
        if path == "capabilities":
            route.fulfill(json={"hubspot_configured":False,"hubspot_personal_connected":connected})
        elif path == "hubspot/session" and req.method == "POST":
            assert req.post_data_json == {"access_token":"browser-fixture"}
            connected = True
            route.fulfill(json={"connected":True})
        elif path == "hubspot/session" and req.method == "DELETE":
            connected = False
            route.fulfill(status=204)
        elif path.startswith("hubspot/session/contacts"):
            assert connected
            last = path.endswith("after=2")
            route.fulfill(json={"records":sample[2:] if last else sample[:2],"skipped":0,"next":None if last else "2"})
        elif path == "hubspot/sync":
            submitted.extend(req.post_data_json["records"])
            route.fulfill(json={"records_created":1, "records_updated":0})
        elif path.startswith("hubspot/"):
            route.abort()
        else:
            route.continue_()

    pattern = "**/api/integrations/crm/**"
    page.route(pattern, crm)
    try:
        page.reload()
        button("Connect HubSpot").click()
        page.get_by_label("HubSpot access token").fill("browser-fixture")
        button("Verify connection").click()
        button("Preview contacts").click()
        page.locator(".sg-review-list input").first.uncheck()
        assert not submitted
        assert not page.evaluate("JSON.stringify([localStorage, sessionStorage]).includes('browser-fixture')")
        button("Sync 1 contact").click()
        page.get_by_text("Sync complete", exact=True).wait_for()
        assert submitted == [sample[1]]
        button("Preview next page").click()
        page.locator(".sg-review-list").get_by_text("Test 3", exact=True).wait_for()
        button("Cancel").click()
        button("Disconnect").click()
        button("Connect HubSpot").wait_for()
        assert not connected
    finally:
        page.unroute(pattern, crm)
    print("Verified mocked HubSpot connection, selected sync, pagination and disconnect", flush=True)
    page.goto(origin+"/command")
    page.locator(".sales-gallery").wait_for()
    switch = page.get_by_role("group", name="Group net sales by")
    for label in ("Product","Representative","Category"):
        switch.get_by_role("button",name=label,exact=True).click()
        page.get_by_role("heading",name="Sales mix by "+label.lower(),exact=True).wait_for()
    print("Verified all three sales mix dimensions", flush=True)
    page.goto(origin+"/command")
    page.get_by_role("heading",name="Net sales outlook").wait_for()


def check_charts(page, origin):
    gallery=page.locator(".sales-gallery")
    for name in ("Sales by product","Sales mix by category","Sales by representative",
                 "Sales vs. gross profit","Monthly sales by category"):
        gallery.get_by_role("heading",name=name,exact=True).wait_for()
    page.evaluate("document.fonts.ready")
    assert page.evaluate("""document.fonts.check('16px "DM Sans Variable"') &&
                          getComputedStyle(document.body).fontFamily.includes('DM Sans Variable')""")
    picker=gallery.get_by_label("Inspect invoice line")
    assert picker.locator("option").count()==182
    before=gallery.locator(".point-readout").inner_text()
    picker.select_option(index=0)
    assert gallery.locator(".point-readout").inner_text()!=before
    cell=gallery.locator(".heat-cell").first
    cell.click()
    assert cell.get_attribute("aria-pressed")=="true"
    assert "₹" in gallery.locator(".heat-footer [aria-live]").inner_text()
    if os.getenv("SG_SCREENSHOTS"):
        gallery.screenshot(path=str(Path(os.environ["SG_SCREENSHOTS"])/"sales-charts.png"),
                           style=".topbar {visibility:hidden}")
    for selector,key in ((".product-column","sku"),(".category-legend button","category"),(".rep-bars button","rep")):
        gallery.locator(selector).first.click()
        page.wait_for_url("**/records?"+key+"=*")
        page.get_by_role("heading",name="Transactions",exact=True).wait_for()
        assert page.locator(".sg-filters select").evaluate_all("els=>els.some(e=>e.value)")
        page.goto(origin+"/command")
        gallery.wait_for()


def check_motion(page, origin):
    page.add_init_script("""window.reveals=[];
        const animate=Element.prototype.animate;
        Element.prototype.animate=function(...args){
            if(this.matches('.sg-panel'))window.reveals.push(this);
            return animate.apply(this,args)
        };""")
    for motion in ("no-preference","reduce"):
        page.emulate_media(reduced_motion=motion)
        page.goto(origin+"/command")
        page.locator(".category-ring").wait_for()
        enabled=motion=="no-preference"
        assert page.locator(".sg-desk-head").evaluate("e=>getComputedStyle(e).animationName")==("sg-arrive" if enabled else "none")
        card=page.locator(".heatmap-card")
        card.scroll_into_view_if_needed()
        page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        if enabled:
            page.wait_for_function("window.reveals.includes(document.querySelector('.heatmap-card'))")
        else:
            assert not page.evaluate("window.reveals.length")
    page.goto(origin+"/command")


def main():
    with tempfile.TemporaryDirectory(prefix="salesgenie-journey-") as temp:
        target=Path(temp)
        env=dict(os.environ,DATABASE_URL="sqlite:///"+(target/"journey.db").as_posix(),MODEL_DIR=str(target/"models"),
                 JWT_SECRET="isolated-test-signing-key-which-is-never-used-outside-this-test",LLM_PROVIDER="none")
        for name in ("SMTP_HOST","GEMINI_API_KEY","OPENAI_API_KEY","HUBSPOT_ACCESS_TOKEN","GROQ_API_KEY"):
            env[name]=""
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        origin=f"http://127.0.0.1:{port}"
        subprocess.run([sys.executable,"-m","backend.seed"],env=env,cwd=ROOT,check=True)
        def start():
            marker=target/"stop-server"
            marker.unlink(missing_ok=True)
            env["SG_JOURNEY_STOP"]=str(marker)
            child=subprocess.Popen([sys.executable,"-m","backend.tests.browser_journey","--serve",str(port)],
                                   env=env,cwd=ROOT,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            child.stop_marker=marker
            for _ in range(240):
                try:
                    if httpx.get(origin+"/health",timeout=.5,trust_env=False).is_success:return child
                except httpx.HTTPError:pass
                if child.poll() is not None:break
                time.sleep(.2)
            stop(child);raise RuntimeError("Local server did not become ready.")
        child=start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.getenv("CHROME_PATH") or None,headless=True)
                context=browser.new_context(viewport={"width":1440,"height":950},reduced_motion="reduce")
                check_entry(context, origin)
                page=context.new_page()
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.set_default_timeout(30000)
                page.on("response",lambda r:errors.append(f"{r.status} {r.url}") if r.status>=400 and "/api/" in r.url else None)
                page.goto(origin)
                page.locator("#login-intro").wait_for()
                page.keyboard.press("Tab")
                assert page.evaluate("document.activeElement.tagName")=="BUTTON"
                page.locator("#login-intro .eg-email").click()
                page.get_by_label("Email address").fill("demo@salesgenie.example")
                page.locator('input[name="password"]').fill("SalesGenie-Demo-2026")
                page.get_by_role("button",name="Sign in",exact=True).click()
                page.get_by_role("heading",name="Net sales outlook").wait_for()
                page.get_by_text("182 transaction lines.",exact=False).first.wait_for()
                check_profile(page,origin)
                check_access_and_crm(page,origin)
                check_workspace_upgrades(page,origin)
                if "--upgrades-only" in sys.argv:
                    assert not errors,errors
                    browser.close()
                    return
                if os.getenv("SG_SCREENSHOTS"):
                    out=Path(os.environ["SG_SCREENSHOTS"]);out.mkdir(parents=True,exist_ok=True)
                    page.screenshot(path=str(out/"dashboard.png"))
                check_charts(page,origin)
                check_motion(page,origin)
                page.get_by_role("button",name="Sales records",exact=True).first.click()
                page.locator('input[type=file]').set_input_files(str(ROOT/"frontend/public/templates/sales.csv"))
                page.get_by_role("button",name="Preview import").click()
                page.get_by_role("button",name="Import validated rows").click()
                page.get_by_text("Imported 1 transaction in",exact=False).wait_for()
                page.locator("summary").filter(has_text="Report filters").click()
                page.locator('.sg-filters select[aria-label="Sales representative"]').first.select_option("Example rep")
                page.get_by_text("EXAMPLE-001",exact=True).wait_for()
                with page.expect_download() as download:
                    page.get_by_role("button",name="Export sales CSV").click()
                assert "2900" in Path(download.value.path()).read_text(encoding="utf-8-sig")
                page.get_by_role("button",name="Reset filters").click()
                page.get_by_role("button",name="Sales forecasting",exact=True).first.click()
                page.get_by_role("button",name="Generate forecast").click()
                page.get_by_text("Forecast generated",exact=False).wait_for()
                page.get_by_role("heading",name="Rolling validation").wait_for()
                page.goto(origin+"/leads/1")
                page.get_by_role("button",name="Analyze lead",exact=True).first.click()
                page.get_by_text("Qualification overview").wait_for()
                page.get_by_text("Analysis updated").wait_for()
                page.get_by_role("button",name="Open Outreach Studio",exact=True).first.click()
                page.go_back()
                assert "/leads/1" in page.url
                page.reload()
                page.get_by_text("Qualification overview").wait_for()
                # Complete remaining writes using the real API and an independent session.
                with httpx.Client(base_url=origin,headers={"X-SalesGenie-Request":"1"},trust_env=False) as api:
                    credentials={"email":"demo@salesgenie.example","password":"SalesGenie-Demo-2026"}
                    login=api.post("/api/auth/login",json=credentials);login.raise_for_status()
                    api.headers["Authorization"]="Bearer "+login.json()["access_token"]
                    lead=api.get("/api/leads/1").json()
                    api.put("/api/leads/1",json=dict(lead,lead_status="Proposal")).raise_for_status()
                    api.patch("/api/workspace/deals/1?stage=Won").raise_for_status()
                    meeting=api.post("/api/conversations/summarize",json={"lead_id":1,"title":"Pilot planning","transcript":"We need a pilot plan. I will send a follow-up with the scope tomorrow."})
                    meeting.raise_for_status()
                    mid=meeting.json()["conversation_id"]
                    draft=api.post(f"/api/conversations/{mid}/draft");draft.raise_for_status()
                    stop(child);child=start()
                    assert api.get("/api/leads/1").json()["lead_status"]=="Proposal"
                    assert api.get(f"/api/conversations/{mid}").json()["title"]=="Pilot planning"
                    assert api.get("/api/workspace/report").json()["summary"]["lines"]==183
                    assert api.get("/api/workspace/forecasts").json()
                    assert api.get("/api/outreach/"+str(draft.json()["campaign_id"])).json()["campaign_status"]=="Draft"
                    api.post("/api/auth/logout").raise_for_status()
                    assert api.get("/api/leads").status_code==401
                page.goto(origin+"/command")
                page.get_by_role("heading",name="Net sales outlook").wait_for()
                page.get_by_role("button",name="Phone view",exact=True).click()
                frame=page.frame_locator('iframe[title="SalesGenie mobile workspace"]')
                frame.get_by_role("heading",name="Net sales outlook").wait_for()
                assert frame.locator("iframe").count()==0
                page.get_by_role("button",name="Close phone view").click()
                for width in (360,390,768,1280,1440):
                    page.set_viewport_size({"width":width,"height":900})
                    for theme in ("dark","light","system"):
                        page.get_by_title(theme.title()+" theme",exact=True).first.click()
                        expected=theme if theme!="system" else ("dark" if page.evaluate("matchMedia('(prefers-color-scheme:dark)').matches") else "light")
                        page.wait_for_function("t=>document.documentElement.dataset.theme===t",arg=expected)
                        for route in ("command","profile","forecast","records","performance","leads","outreach","meetings","radar","analytics","crm","settings"):
                            page.goto(origin+"/"+route)
                            page.locator(".page-content").wait_for()
                            page.wait_for_load_state("networkidle")
                            overflow=page.evaluate("Array.from(document.querySelectorAll('main *')).filter(e=>e.getBoundingClientRect().right>innerWidth+1).slice(0,8).map(e=>e.className)")
                            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),(route,width,theme,overflow)
                    if os.getenv("SG_SCREENSHOTS") and width==390:
                        page.goto(origin+"/command")
                        page.get_by_role("heading",name="Net sales outlook").wait_for()
                        page.screenshot(path=str(out/"mobile.png"))
                        page.locator(".sales-gallery").evaluate("e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-67)")
                        page.screenshot(path=str(out/"mobile-charts.png"))
                    print(f"Verified routes at {width}px",flush=True)
                page.goto(origin+"/unknown-route")
                page.get_by_text("Page not found",exact=True).wait_for()
                page.get_by_role("button",name="Open user menu").click()
                page.get_by_role("button",name="Sign out",exact=True).click()
                page.locator("#login-intro .eg-email").wait_for()
                assert not errors,errors
                browser.close()
                print("Browser journey, restart, responsive routes and logout passed.",flush=True)
        finally:
            stop(child)


if __name__=="__main__":
    serve(sys.argv[2]) if len(sys.argv)>1 and sys.argv[1]=="--serve" else main()
