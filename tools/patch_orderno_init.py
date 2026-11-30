p='netlify/lib/core.mjs'; s=open(p).read()
a='''  for (let i = 0; i < 12; i++) {
    const cur = await store.getWithMetadata("sys/order_counter", { type: "json" });'''
b='''  for (let i = 0; i < 12; i++) {
    let cur = await store.getWithMetadata("sys/order_counter", { type: "json" });
    if (!cur) { await initOrderNumbers(store); cur = await store.getWithMetadata("sys/order_counter", { type: "json" }); }'''
assert s.count(a)==1; s=s.replace(a,b)
a2='''/* ---------- order numbers: 1, 2, 3 ... (safe when two orders arrive at once) ---------- */'''
b2='''/* ---------- order numbers: 1, 2, 3 ... (safe when two orders arrive at once) ---------- */
// First run only: number the orders that already exist (oldest first) so new ones continue after them.
async function initOrderNumbers(store) {
  const { blobs } = await store.list({ prefix: "doc/orders/" });
  const all = [];
  for (const b of blobs) {
    const o = await store.get(b.key, { type: "json" });
    if (o && !Array.isArray(o.list)) all.push({ key: b.key, o });
  }
  all.sort((x, y) => String(x.o.at || "").localeCompare(String(y.o.at || "")));
  let n = 0;
  for (const { key, o } of all) {
    n = Math.max(n + 1, Number(o.no) || 0);
    if (o.no !== n) await store.setJSON(key, { ...o, no: n });
  }
  await store.setJSON("sys/order_counter", { n }, { onlyIfNew: true });
}'''
assert s.count(a2)==1; s=s.replace(a2,b2)
open(p,'w').write(s); print("ok")
