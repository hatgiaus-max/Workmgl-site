p='netlify/lib/core.mjs'; s=open(p).read()
a='''  if (size(next) > MAX_DOC) return json(413, { error: "too_large" });
  if (prevOrder && prevOrder.stockTaken !== undefined && !Array.isArray(next.list)) {'''
b='''  if (size(next) > MAX_DOC) return json(413, { error: "too_large" });
  // A brand-new order placed from a browser where the owner is signed in: treat it exactly like a customer order.
  if (p.col === "orders" && op === "set" && prevOrder == null && !Array.isArray(next.list) && Array.isArray(next.items) && typeof next.at === "string") {
    next = { ...next, stockTaken: next.status !== "cancel" };
    if (next.stockTaken) await adjustStock(store, next.items, -1);
    await store.setJSON(p.key, next);
    if (after) after(next);
    return json(200, { ok: true });
  }
  if (prevOrder && prevOrder.stockTaken !== undefined && !Array.isArray(next.list)) {'''
assert s.count(a)==1; s=s.replace(a,b); open(p,'w').write(s); print("ok")
