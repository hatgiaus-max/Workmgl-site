import { test } from "node:test";
import assert from "node:assert/strict";
import { handle } from "../netlify/lib/core.mjs";

const memStore = () => { const m = new Map(); return { m,
  async get(k, o = {}) { if (!m.has(k)) return null; const v = m.get(k); return o.type === "json" ? JSON.parse(v) : v; },
  async set(k, b) { m.set(k, b); }, async setJSON(k, d) { m.set(k, JSON.stringify(d)); }, async delete(k) { m.delete(k); },
  async list({ prefix }) { return { blobs: [...m.keys()].filter((k) => k.startsWith(prefix)).map((key) => ({ key })) }; } }; };
const env = { ADMIN_EMAIL: "94349272", ADMIN_PASSWORD: "longpassword1" };
const req = (ctx, path, body) => handle(new Request("https://x/api/" + path, { method: body ? "POST" : "GET", headers: { "content-type": "application/json" }, body: body ? JSON.stringify(body) : undefined }), ctx);
const order = (id, extra = {}) => ({ id, at: new Date().toISOString(), name: "Бат", phone: "99112233", addr: "БЗД", method: "del", pay: "Дансаар", coupon: "", disc: 0, items: [{ id: "p1", n: "x", s: "L", q: 2, p: 1 }], sub: 2, ship: 0, total: 2, status: "new", paid: false, ...extra });
const seed = async (s) => {
  await s.setJSON("doc/products/p1", { n: "Хүрэм", p: 100000, active: true });
  await s.setJSON("doc/products/off", { n: "Нуусан", p: 5000, active: false });
  await s.setJSON("doc/config/shop", { ship: 5000, free: 300000, pickup: true });
  await s.setJSON("doc/coupons/WIN10", { code: "WIN10", type: "pct", val: 10, min: 100000, active: true });
};

test("server sets prices, discount, shipping and total; tampered prices are ignored", async () => {
  const ctx = { store: memStore(), env }; await seed(ctx.store);
  const r = await (await req(ctx, "write", { path: "orders/o1", op: "set", data: order("o1") })).json();
  assert.equal(r.total, 205000);
  const o = JSON.parse(ctx.store.m.get("doc/orders/o1"));
  assert.equal(o.items[0].p, 100000); assert.equal(o.items[0].n, "Хүрэм"); assert.equal(o.sub, 200000); assert.equal(o.ship, 5000);
  const r2 = await (await req(ctx, "write", { path: "orders/o2", op: "set", data: order("o2", { coupon: "WIN10", disc: 999999, phone: "88112233" }) })).json();
  assert.equal(r2.disc, 20000); assert.equal(r2.total, 185000);
  const r3 = await (await req(ctx, "write", { path: "orders/o3", op: "set", data: order("o3", { coupon: "FAKE1", method: "pick", phone: "77112233" }) })).json();
  assert.equal(r3.disc, 0); assert.equal(r3.ship, 0); assert.equal(r3.total, 200000);
  assert.equal((await req(ctx, "write", { path: "orders/o4", op: "set", data: order("o4", { items: [{ id: "off", n: "x", s: "M", q: 1, p: 1 }] }) })).status, 400);
  assert.equal((await req(ctx, "write", { path: "orders/o5", op: "set", data: order("o5", { items: [{ id: "nope", n: "x", s: "M", q: 1, p: 1 }] }) })).status, 400);
  assert.equal((await req(ctx, "write", { path: "orders/o6", op: "set", data: order("o6", { items: [{ id: "p1", n: "x", s: "M", q: 0, p: 1 }] }) })).status, 400);
});

test("one phone can place at most 3 orders in 10 minutes", async () => {
  const ctx = { store: memStore(), env }; await seed(ctx.store);
  for (const id of ["r1", "r2", "r3"]) assert.equal((await req(ctx, "write", { path: "orders/" + id, op: "set", data: order(id) })).status, 200);
  const r = await req(ctx, "write", { path: "orders/r4", op: "set", data: order("r4") });
  assert.equal(r.status, 429); assert.equal((await r.json()).error, "rate_limited");
  assert.equal(ctx.store.m.has("doc/orders/r4"), false);
  assert.equal((await req(ctx, "write", { path: "orders/r5", op: "set", data: order("r5", { phone: "95556677" }) })).status, 200);
});

test("customers can look up their order by phone + number, nobody else can", async () => {
  const ctx = { store: memStore(), env }; await seed(ctx.store);
  const { no } = await (await req(ctx, "write", { path: "orders/t1", op: "set", data: order("t1", { phone: "9911-2233" }) })).json();
  const ok = await (await req(ctx, `track?phone=99112233&no=${no}`)).json();
  assert.equal(ok.found, true); assert.equal(ok.order.status, "new"); assert.equal(ok.order.total, 205000);
  assert.equal(ok.order.addr, undefined); assert.equal(ok.order.name, undefined); assert.equal(ok.order.phone, undefined);
  assert.equal((await (await req(ctx, `track?phone=88888888&no=${no}`)).json()).found, false);
  assert.equal((await (await req(ctx, `track?phone=99112233&no=999`)).json()).found, false);
  assert.equal((await req(ctx, `track?phone=12&no=1`)).status, 400);
});

test("a chosen colour is kept only when the product offers it, and shows in tracking", async () => {
  const ctx = { store: memStore(), env }; await seed(ctx.store);
  await ctx.store.setJSON("doc/products/p1", { n: "Хүрэм", p: 100000, active: true, cols: [{ n: "Хар", h: "#000000" }, { n: "Улаан", h: "#ff0000" }] });
  const items = [{ id: "p1", n: "x", s: "L", q: 1, p: 1, cl: "Хар" }, { id: "p1", n: "x", s: "M", q: 1, p: 1, cl: "<b>Ногоон</b>" }];
  const { no } = await (await req(ctx, "write", { path: "orders/c1", op: "set", data: order("c1", { items }) })).json();
  const o = JSON.parse(ctx.store.m.get("doc/orders/c1"));
  assert.equal(o.items[0].cl, "Хар"); assert.equal(o.items[1].cl, undefined);
  const t = await (await req(ctx, `track?phone=99112233&no=${no}`)).json();
  assert.equal(t.order.items[0].cl, "Хар");
});

test("order lines carry the product code", async () => {
  const ctx = { store: memStore(), env }; await seed(ctx.store);
  await ctx.store.setJSON("doc/products/p1", { n: "Хүрэм", p: 100000, active: true, sku: "WM-0007" });
  await req(ctx, "write", { path: "orders/k1", op: "set", data: order("k1", { items: [{ id: "p1", n: "x", s: "L", q: 1, p: 1, sku: "FAKE" }] }) });
  assert.equal(JSON.parse(ctx.store.m.get("doc/orders/k1")).items[0].sku, "WM-0007");
});

test("free-shipping threshold 0 means delivery is always charged", async () => {
  const ctx = { store: memStore(), env }; await seed(ctx.store);
  await ctx.store.setJSON("doc/config/shop", { ship: 8000, free: 0, pickup: true });
  const r = await (await req(ctx, "write", { path: "orders/f1", op: "set", data: order("f1", { items: [{ id: "p1", n: "x", s: "L", q: 5, p: 1 }] }) })).json();
  assert.equal(r.ship, 8000); assert.equal(r.total, 508000);
});
