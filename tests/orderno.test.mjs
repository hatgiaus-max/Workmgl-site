import { test } from "node:test";
import assert from "node:assert/strict";
import { handle } from "../netlify/lib/core.mjs";

// store with etags + conditional writes, like Netlify Blobs
const etagStore = () => {
  const m = new Map(); let v = 0;
  return { m,
    async get(k, o = {}) { const e = m.get(k); if (!e) return null; return o.type === "json" ? JSON.parse(e.d) : e.d; },
    async getWithMetadata(k, o = {}) { const e = m.get(k); if (!e) return null; await new Promise((r) => setTimeout(r, Math.random() * 5)); return { data: o.type === "json" ? JSON.parse(e.d) : e.d, etag: e.t, metadata: {} }; },
    async setJSON(k, d, opt = {}) {
      const e = m.get(k);
      if (opt.onlyIfNew && e) return { modified: false };
      if (opt.onlyIfMatch && (!e || e.t !== opt.onlyIfMatch)) return { modified: false };
      const t = "e" + ++v; m.set(k, { d: JSON.stringify(d), t }); return { modified: true, etag: t };
    },
    async set(k, b) { m.set(k, { d: b, t: "e" + ++v }); },
    async delete(k) { m.delete(k); },
    async list({ prefix }) { return { blobs: [...m.keys()].filter((k) => k.startsWith(prefix)).map((key) => ({ key })) }; },
  };
};
const env = { ADMIN_EMAIL: "94349272", ADMIN_PASSWORD: "longpassword1", ORDER_LIMITS: "off" };
const order = (id) => ({ id, at: new Date().toISOString(), name: "Бат", phone: "99112233", items: [{ id: "x", n: "Хүрэм", s: "M", q: 1, p: 1 }], total: 1, status: "new", paid: false });
const place = (ctx, id) => handle(new Request("https://x/api/write", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ path: "orders/" + id, op: "set", data: order(id) }) }), ctx).then((r) => r.json()).then((r) => ({ ok: r.ok, no: r.no }));

test("orders get 1, 2, 3 ... and the number comes back to the customer", async () => {
  const ctx = { store: etagStore(), env }; await ctx.store.setJSON("doc/products/x", { n: "Хүрэм", p: 1 });
  assert.deepEqual(await place(ctx, "a1"), { ok: true, no: 1 });
  assert.deepEqual(await place(ctx, "a2"), { ok: true, no: 2 });
  assert.equal(JSON.parse(ctx.store.m.get("doc/orders/a2").d).no, 2);
});

test("20 orders arriving at the same moment still get unique numbers", async () => {
  const ctx = { store: etagStore(), env }; await ctx.store.setJSON("doc/products/x", { n: "Хүрэм", p: 1 });
  const res = await Promise.all(Array.from({ length: 20 }, (_, i) => place(ctx, "c" + i)));
  const nos = res.map((r) => r.no).sort((a, b) => a - b);
  assert.deepEqual(nos, Array.from({ length: 20 }, (_, i) => i + 1));
});

test("existing orders are numbered by date on first use, new ones continue after them", async () => {
  const ctx = { store: etagStore(), env }; await ctx.store.setJSON("doc/products/x", { n: "Хүрэм", p: 1 });
  await ctx.store.setJSON("doc/orders/old2", { ...order("old2"), at: "2026-11-30T05:30:00Z" });
  await ctx.store.setJSON("doc/orders/old1", { ...order("old1"), at: "2026-11-30T04:40:00Z" });
  await ctx.store.setJSON("doc/orders/manual", { list: [order("m")] });
  assert.deepEqual(await place(ctx, "new1"), { ok: true, no: 3 });
  assert.equal(JSON.parse(ctx.store.m.get("doc/orders/old1").d).no, 1);
  assert.equal(JSON.parse(ctx.store.m.get("doc/orders/old2").d).no, 2);
  assert.ok(Array.isArray(JSON.parse(ctx.store.m.get("doc/orders/manual").d).list));
  assert.deepEqual(await place(ctx, "new2"), { ok: true, no: 4 });
});
