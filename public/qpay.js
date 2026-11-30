// QPay checkout panel: shows the QR / bank-app buttons after an order and confirms payment automatically.
(() => {
  const css = `.qpbox{margin:16px 0;padding:16px;border:1px solid var(--line,#dde2ee);border-radius:14px;text-align:center}
.qpbox h4{margin:0 0 6px;font-size:17px}.qpbox p{margin:6px 0;font-size:14px}
.qpbox img.qr{width:220px;max-width:70vw;aspect-ratio:1;image-rendering:pixelated;background:#fff;border-radius:8px;padding:6px}
.qpbanks{display:grid;grid-template-columns:repeat(auto-fill,minmax(64px,1fr));gap:8px;margin-top:10px}
.qpbanks a{display:grid;justify-items:center;gap:4px;font-size:11px;text-decoration:none;color:inherit;padding:6px 2px;border-radius:10px;border:1px solid var(--line,#dde2ee)}
.qpbanks img{width:40px;height:40px;border-radius:10px;object-fit:cover}
.qpstat{font-weight:700}.qpstat.ok{color:#1a8f4a}.qpbox.paid{border-color:#1a8f4a;background:#1a8f4a12}`;
  const addCss = () => { if (document.getElementById("qpcss")) return; const s = document.createElement("style"); s.id = "qpcss"; s.textContent = css; document.head.appendChild(s); };
  const el = (tag, props = {}, kids = []) => { const e = document.createElement(tag); Object.assign(e, props); kids.forEach((k) => e.appendChild(typeof k === "string" ? document.createTextNode(k) : k)); return e; };
  const post = (path, body) => fetch("/api/" + path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), cache: "no-store" });

  window.wmQpay = async (orderId, root) => {
    if (!root || !orderId) return;
    let inv;
    try {
      const r = await post("qpay/invoice", { id: orderId });
      if (!r.ok) return; // QPay not configured or unavailable: the normal "we'll call you" flow stays
      inv = await r.json();
    } catch (e) { return; }
    addCss();
    const box = el("div", { className: "qpbox" });
    const stat = el("p", { className: "qpstat", textContent: "Төлбөр хүлээж байна…" });
    const done = () => {
      box.classList.add("paid");
      box.replaceChildren(el("h4", { textContent: "✅ Төлбөр амжилттай орлоо" }), el("p", { textContent: "Таны захиалга баталгаажлаа. Бид удахгүй хүргэлтийн талаар холбогдоно." }));
    };
    if (inv.paid) { done(); const n = root.querySelector(".next"); if (n) n.before(box); else root.prepend(box); return; }
    box.append(el("h4", { textContent: "QPay-ээр одоо төлөх" }), el("p", { textContent: "Банкны аппаараа QR кодыг уншуулна уу. Төлбөр ормогц захиалга автоматаар баталгаажна." }));
    if (inv.qr_image) box.append(el("img", { className: "qr", alt: "QPay QR код", src: "data:image/png;base64," + String(inv.qr_image).replace(/[^A-Za-z0-9+/=]/g, "") }));
    if (Array.isArray(inv.urls) && inv.urls.length) {
      const g = el("div", { className: "qpbanks" });
      inv.urls.forEach((u) => {
        if (!/^[a-z][a-z0-9+.-]*:/i.test(u.link) || /^(javascript|data|vbscript|file):/i.test(u.link)) return;
        const a = el("a", { href: u.link, rel: "noopener" });
        if (/^https:\/\//.test(u.logo || "")) a.append(el("img", { src: u.logo, alt: "", loading: "lazy" }));
        a.append(el("span", { textContent: u.name || "Банк" }));
        g.append(a);
      });
      box.append(el("p", { textContent: "Утсаар бол банкаа сонгоно уу:" }), g);
    }
    box.append(stat);
    const manual = root.querySelector("#manpay"); if (manual) manual.remove();
    const next = root.querySelector(".next");
    if (next) next.before(box); else root.prepend(box);

    const until = Date.now() + 20 * 60 * 1000;
    let delay = 3000;
    const poll = async () => {
      if (!document.body.contains(box)) return;
      try {
        const r = await fetch("/api/qpay/check?id=" + encodeURIComponent(orderId), { cache: "no-store" });
        if (r.ok && (await r.json()).paid) { done(); return; }
      } catch (e) {}
      if (Date.now() < until) { delay = Math.min(8000, delay + 500); setTimeout(poll, delay); }
      else stat.textContent = "Төлбөр төлсөн бол бид шалгаад холбогдоно.";
    };
    setTimeout(poll, delay);
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") setTimeout(poll, 300); });
  };
})();
