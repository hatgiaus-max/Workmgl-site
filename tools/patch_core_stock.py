p='netlify/lib/core.mjs'; s=open(p).read()
reps=[
# stock helper
('''/* ---------- handlers ---------- */''','''/* ---------- stock ---------- */
// Takes (sign=-1) or returns (sign=+1) the items of an order from/to product stock, per size when the product tracks sizes.
async function adjustStock(store, items, sign) {
  for (const it of Array.isArray(items) ? items : []) {
    const pk = parsePath("products/" + it.id);
    const q = Math.max(0, Math.floor(Number(it.q) || 0));
    if (!pk || !q) continue;
    const prod = await store.get(pk.key, { type: "json" });
    if (!prod) continue;
    if (isPlain(prod.ss) && Object.prototype.hasOwnProperty.call(prod.ss, it.s)) {
      const ss = { ...prod.ss, [it.s]: Math.max(0, (Number(prod.ss[it.s]) || 0) + sign * q) };
      await store.setJSON(pk.key, { ...prod, ss, stock: Object.values(ss).reduce((a, b) => a + (Number(b) || 0), 0) });
    } else if (typeof prod.stock === "number") {
      await store.setJSON(pk.key, { ...prod, stock: Math.max(0, prod.stock + sign * q) });
    }
  }
}
const holdsStock = (o) => !!(o && o.stockTaken && o.status !== "cancel");

/* ---------- handlers ---------- */'''),
# public order: take stock
('''    await store.setJSON(p.key, body.data);
    if (after) after(body.data);''','''    const order = { ...body.data, stockTaken: true };
    await adjustStock(store, order.items, -1);
    await store.setJSON(p.key, order);
    if (after) after(order);'''),
# admin delete / set / update of single orders: keep stock in step with cancel / un-cancel / delete
('''  if (op === "delete") { await store.delete(p.key); return json(200, { ok: true }); }''','''  const prevOrder = p.col === "orders" ? await store.get(p.key, { type: "json" }) : null;
  if (op === "delete") {
    if (holdsStock(prevOrder) && prevOrder.status !== "done") await adjustStock(store, prevOrder.items, +1);
    await store.delete(p.key);
    return json(200, { ok: true });
  }'''),
('''  if (size(next) > MAX_DOC) return json(413, { error: "too_large" });
  await store.setJSON(p.key, next);
  return json(200, { ok: true });''','''  if (size(next) > MAX_DOC) return json(413, { error: "too_large" });
  if (prevOrder && prevOrder.stockTaken !== undefined && !Array.isArray(next.list)) {
    const was = holdsStock(prevOrder);
    const now = next.status !== "cancel";
    if (was && !now) { await adjustStock(store, prevOrder.items, +1); }
    else if (!was && now) { await adjustStock(store, next.items, -1); }
    next = { ...next, stockTaken: now };
  }
  await store.setJSON(p.key, next);
  return json(200, { ok: true });'''),
# paid: stock was already taken when the order was placed
('''  await ctx.store.setJSON(key, next);
  // take the sold items out of stock
  for (const it of Array.isArray(next.items) ? next.items : []) {
    const pk = parsePath("products/" + it.id);
    if (!pk) continue;
    const prod = await ctx.store.get(pk.key, { type: "json" });
    if (prod && typeof prod.stock === "number") await ctx.store.setJSON(pk.key, { ...prod, stock: Math.max(0, prod.stock - (Number(it.q) || 0)) });
  }
''','''  await ctx.store.setJSON(key, next);
'''),
]
for a,b in reps:
    c=s.count(a); assert c==1,(c,a[:60]); s=s.replace(a,b)
open(p,'w').write(s); print("ok")
