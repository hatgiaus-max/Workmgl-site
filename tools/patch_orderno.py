import re
# ---- backend core
p='netlify/lib/core.mjs'; s=open(p).read()
reps=[
('''const holdsStock = (o) => !!(o && o.stockTaken && o.status !== "cancel");''',
'''const holdsStock = (o) => !!(o && o.stockTaken && o.status !== "cancel");

/* ---------- order numbers: 1, 2, 3 ... (safe when two orders arrive at once) ---------- */
async function nextOrderNo(store) {
  if (typeof store.getWithMetadata !== "function") {
    const c = (await store.get("sys/order_counter", { type: "json" })) || { n: 0 };
    await store.setJSON("sys/order_counter", { n: c.n + 1 });
    return c.n + 1;
  }
  for (let i = 0; i < 12; i++) {
    const cur = await store.getWithMetadata("sys/order_counter", { type: "json" });
    const n = cur && cur.data ? (Number(cur.data.n) || 0) + 1 : 1;
    const res = cur
      ? await store.setJSON("sys/order_counter", { n }, { onlyIfMatch: cur.etag })
      : await store.setJSON("sys/order_counter", { n }, { onlyIfNew: true });
    if (!res || res.modified !== false) return n;
    await new Promise((r) => setTimeout(r, 20 + Math.random() * 60));
  }
  throw new Error("order_counter_busy");
}'''),
('''    const order = { ...body.data, stockTaken: true };
    await adjustStock(store, order.items, -1);
    await store.setJSON(p.key, order);
    if (after) after(order);
    return json(200, { ok: true });''','''    const order = { ...body.data, no: await nextOrderNo(store), stockTaken: true };
    await adjustStock(store, order.items, -1);
    await store.setJSON(p.key, order);
    if (after) after(order);
    return json(200, { ok: true, no: order.no });'''),
('''    next = { ...next, stockTaken: next.status !== "cancel" };
    if (next.stockTaken) await adjustStock(store, next.items, -1);
    await store.setJSON(p.key, next);
    if (after) after(next);
    return json(200, { ok: true });''','''    next = { ...next, no: await nextOrderNo(store), stockTaken: next.status !== "cancel" };
    if (next.stockTaken) await adjustStock(store, next.items, -1);
    await store.setJSON(p.key, next);
    if (after) after(next);
    return json(200, { ok: true, no: next.no });'''),
]
for a,b in reps:
    c=s.count(a); assert c==1,(c,a[:60]); s=s.replace(a,b)
open(p,'w').write(s)

# ---- telegram / qpay labels
p='netlify/lib/integrations.mjs'; s=open(p).read()
reps=[
('const ordNo = (id) => "#" + String(id || "").slice(-6).toUpperCase();',
 'const ordNo = (o) => (o && o.no ? "#" + o.no : "#" + String((o && o.id) || "").slice(-6).toUpperCase());'),
('`🛒 <b>Шинэ захиалга ${esc(ordNo(o.id))}</b>`','`🛒 <b>Шинэ захиалга ${esc(ordNo(o))}</b>`'),
('`✅ <b>Төлбөр орлоо ${esc(ordNo(o.id))}</b>','`✅ <b>Төлбөр орлоо ${esc(ordNo(o))}</b>'),
('invoice_description: `WORKMGL ${ordNo(order.id)}`,','invoice_description: `WORKMGL ${ordNo(order)}`,'),
]
for a,b in reps:
    c=s.count(a); assert c==1,(c,a[:60]); s=s.replace(a,b)
open(p,'w').write(s)

# ---- store.js: return the server's answer from writes
p='public/store.js'; s=open(p).read()
a='''  const write = async (path, op, data) => {
    await api("write", { method: "POST", body: { path, op, data } });
    refreshSoon();
  };'''
b='''  const write = async (path, op, data) => {
    const r = await api("write", { method: "POST", body: { path, op, data } });
    refreshSoon();
    return r;
  };'''
assert s.count(a)==1; s=s.replace(a,b); open(p,'w').write(s)

# ---- index.html: show the number
p='public/index.html'; h=open(p,encoding='utf-8').read()
reps=[
('if(FB&&db){try{await db.doc("orders/"+o.id).set(o);saved=true}catch(err){saved=false}}',
 'if(FB&&db){try{const r=await db.doc("orders/"+o.id).set(o);if(r&&r.no)o.no=r.no;saved=true}catch(err){saved=false}}'),
('const no="#"+o.id.slice(-6).toUpperCase(),tel=','const no=o.no?"#"+o.no:"#"+o.id.slice(-6).toUpperCase(),tel='),
('const ordNo=o=>"#"+String(o.id||"").slice(-6).toUpperCase();','const ordNo=o=>o.no?"#"+o.no:"#"+String(o.id||"").slice(-6).toUpperCase();'),
]
for a,b in reps:
    c=h.count(a); assert c==1,(c,a[:60]); h=h.replace(a,b)
open(p,'w',encoding='utf-8').write(h)
print("PATCHED")
