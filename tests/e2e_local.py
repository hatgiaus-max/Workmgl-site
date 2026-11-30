"""End-to-end check of the storefront + admin against tests/local-server.mjs (in-memory backend)."""
import re, sys, struct, zlib
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8787"
EMAIL, PASS = "owner@workmgl.mn", "local-test-pass"
errors = []

def png_bytes():
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    raw = b"".join(b"\x00" + b"\xff\x6a\x13" * 4 for _ in range(4))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")

def watch(page, tag):
    page.on("pageerror", lambda e: errors.append(f"[{tag}] pageerror: {e}"))
    page.on("console", lambda m: m.type == "error" and "401" not in m.text and errors.append(f"[{tag}] console: {m.text}"))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])

    # 1) admin logs in and seeds products + settings
    admin = b.new_context(viewport={"width": 1280, "height": 900}).new_page(); watch(admin, "admin")
    admin.goto(BASE + "/#admin")
    admin.wait_for_selector("#loginForm:not([hidden])", timeout=10000)
    admin.fill("#lemail", EMAIL); admin.fill("#lpass", "wrong-pass"); admin.click("#loginForm button[type=submit]")
    admin.wait_for_function("document.querySelector('#lmsg').textContent.includes('буруу')", timeout=10000)
    print("bad password message:", admin.inner_text("#lmsg"))
    admin.fill("#lpass", PASS); admin.click("#loginForm button[type=submit]")
    admin.wait_for_selector("#admbody:not([hidden])", timeout=15000)
    print("admin logged in")
    admin.evaluate("location.hash='#admin'")
    admin.click("button.sbtn[data-pg=products]")
    admin.wait_for_selector("[data-seed]", timeout=10000)
    admin.click("[data-seed]")
    admin.wait_for_function("document.querySelectorAll('[data-ed]').length>=12", timeout=20000)
    print("products seeded:", admin.eval_on_selector_all("[data-ed]", "e=>e.length"))

    # image upload through the product editor
    admin.click("[data-ed]")
    admin.wait_for_selector("#prodForm", state="visible")
    inp = admin.query_selector("#prodForm input[type=file]:not(#f-timg)") or admin.query_selector("#f-img")
    inp.set_input_files({"name": "jacket.png", "mimeType": "image/png", "buffer": png_bytes()})
    admin.wait_for_function("document.querySelector('#pmsg').textContent.includes('орлоо')", timeout=15000)
    src = admin.get_attribute("#f-prev img", "src")
    print("uploaded image src:", src)
    r = admin.request.get(BASE + src)
    assert r.status == 200 and r.headers["content-type"] == "image/png", r.status
    admin.click("button[type=submit][form=prodForm]")
    admin.wait_for_timeout(800)

    # 2) a customer (separate browser profile) orders
    cust = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True).new_page(); watch(cust, "customer")
    cust.goto(BASE + "/")
    cust.wait_for_selector("#grid .card", timeout=15000)
    print("customer sees products:", cust.eval_on_selector_all("#grid .card", "e=>e.length"))
    assert "/_blob/" in cust.content(), "uploaded product photo not shown to customers"
    cust.click("#grid [data-open]")
    cust.wait_for_selector("[data-pms]")
    cust.click("[data-pms]")
    cust.click("[data-pmbuy]")
    cust.wait_for_selector("#order", state="visible")
    cust.fill("#ph", "99112233"); cust.fill("#nm", "Тест Хэрэглэгч"); cust.fill("#ad", "БЗД, 1-р хороо, 15-р байр")
    cust.click("#sendBtn")
    cust.wait_for_function("document.querySelector('#st3').innerText.includes('Баярлалаа')", timeout=15000)
    order_no = re.search(r"#\d+\b", cust.inner_text("#st3")).group(0)
    print("customer order accepted:", order_no)

    # customers cannot read orders
    leak = cust.evaluate("fetch('/api/read',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({reads:[{type:'col',path:'orders'}]})}).then(r=>r.json())")
    assert leak["results"][0].get("error") == "forbidden", leak
    print("orders hidden from public: ok")

    # 3) admin sees the new order (polling) and moves it forward
    admin.click("button.sbtn[data-pg=orders]")
    admin.wait_for_function(f"document.querySelector('#otable').innerText.includes('{order_no}')", timeout=20000)
    print("admin received order", order_no)
    admin.click(f"#otable [data-ok]")
    admin.wait_for_selector("#shOrd [data-ost]")
    admin.click("#shOrd .ostat > button[data-ost]")
    admin.wait_for_timeout(1500)
    st = admin.evaluate("fetch('/api/read',{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+localStorage.getItem('wm-admin-token')},body:JSON.stringify({reads:[{type:'col',path:'orders'}]})}).then(r=>r.json())")
    print("order status in database:", st["results"][0]["docs"][0]["data"]["status"])
    assert st["results"][0]["docs"][0]["data"]["status"] == "ok"

    # 4) settings save
    admin.keyboard.press("Escape"); admin.click("#shShade") if admin.is_visible("#shShade") else None; admin.wait_for_timeout(400)
    admin.click("button.sbtn[data-pg=settings]")
    admin.wait_for_selector("#setForm", state="visible")
    admin.click("button[type=submit][form=setForm]")
    admin.wait_for_function("document.querySelector('#smsg').textContent.includes('Хадгалагдлаа')", timeout=10000)
    print("settings saved")

    # 5) logout
    admin.click("#logoutBtn")
    admin.wait_for_load_state("load"); admin.wait_for_timeout(1500)
    assert admin.evaluate("localStorage.getItem('wm-admin-token')") is None
    admin.goto(BASE + "/#admin"); admin.reload()
    admin.wait_for_selector("#loginForm:not([hidden])", timeout=10000)
    assert admin.is_hidden("#admbody")
    print("logout ok")
    b.close()

print("ERRORS:", errors if errors else "none")
sys.exit(1 if errors else 0)
