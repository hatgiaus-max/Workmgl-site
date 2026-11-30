import { test } from "node:test";
import assert from "node:assert/strict";
import { handle } from "../netlify/lib/core.mjs";

const memStore = () => { const m = new Map(); return { m,
  async get(k, o = {}) { if (!m.has(k)) return null; const v = m.get(k); return o.type === "json" ? JSON.parse(v) : v; },
  async set(k, b) { m.set(k, b); }, async setJSON(k, d) { m.set(k, JSON.stringify(d)); }, async delete(k) { m.delete(k); },
  async list({ prefix }) { return { blobs: [...m.keys()].filter((k) => k.startsWith(prefix)).map((key) => ({ key })) }; } }; };
const env = { ADMIN_EMAIL: "94349272", ADMIN_PASSWORD: "longpassword1", ORDER_LIMITS: "off" };
const call = (ctx, path, body, token) => handle(new Request("https://x/api/" + path, { method: body ? "POST" : "GET", headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) }, body: body ? JSON.stringify(body) : undefined }), ctx);
const order = (id, items) => ({ id, at: new Date().toISOString(), name: "Бат", phone: "99112233", items, total: 1, status: "new", paid: false });
const prod = (ctx, id) => JSON.parse(ctx.store.m.get("doc/products/" + id));

test("per-size stock: order takes the size, cancel returns it, un-cancel takes again, delete returns", async () => {
  const ctx = { store: memStore(), env };
  const t = (await (await call(ctx, "login", { email: "94349272", password: "longpassword1" })).json()).token;
  await call(ctx, "write", { path: "products/j1", op: "set", data: { n: "Хүрэм", sizes: ["M", "L"], ss: { M: 3, L: 1 }, stock: 4 } }, t);
  await call(ctx, "write", { path: "products/h1", op: "set", data: { n: "Малгай", sizes: ["Нэг хэмжээ"], stock: 5 } }, t);

  assert.equal((await call(ctx, "write", { path: "orders/o1", op: "set", data: order("o1", [{ id: "j1", n: "Хүрэм", s: "M", q: 2, p: 1 }, { id: "h1", n: "Малгай", s: "Нэг хэмжээ", q: 1, p: 1 }]) })).status, 200);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 1, L: 1 });
  assert.equal(prod(ctx, "j1").stock, 2);
  assert.equal(prod(ctx, "h1").stock, 4);

  // admin cancels (patchOrder does a full set of the edited order)
  const cur = JSON.parse(ctx.store.m.get("doc/orders/o1"));
  await call(ctx, "write", { path: "orders/o1", op: "set", data: { ...cur, status: "cancel" } }, t);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 3, L: 1 });
  assert.equal(prod(ctx, "h1").stock, 5);
  // cancelling twice does not return twice
  const c2 = JSON.parse(ctx.store.m.get("doc/orders/o1"));
  await call(ctx, "write", { path: "orders/o1", op: "set", data: { ...c2, note: "x" } }, t);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 3, L: 1 });
  // un-cancel takes again
  const c3 = JSON.parse(ctx.store.m.get("doc/orders/o1"));
  await call(ctx, "write", { path: "orders/o1", op: "update", data: { status: "ok" } }, t);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 1, L: 1 });
  // delete returns stock
  await call(ctx, "write", { path: "orders/o1", op: "delete" }, t);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 3, L: 1 });
  assert.equal(prod(ctx, "j1").stock, 4);
  void c3;
});

test("stock never goes below zero; status changes like ok/ship don't touch stock; done orders keep stock when deleted", async () => {
  const ctx = { store: memStore(), env };
  const t = (await (await call(ctx, "login", { email: "94349272", password: "longpassword1" })).json()).token;
  await call(ctx, "write", { path: "products/j1", op: "set", data: { n: "Хүрэм", sizes: ["M"], ss: { M: 1 }, stock: 1 } }, t);
  await call(ctx, "write", { path: "orders/o2", op: "set", data: order("o2", [{ id: "j1", n: "Хүрэм", s: "M", q: 3, p: 1 }]) });
  assert.deepEqual(prod(ctx, "j1").ss, { M: 0 });
  for (const st of ["ok", "ship", "done"]) await call(ctx, "write", { path: "orders/o2", op: "update", data: { status: st } }, t);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 0 });
  await call(ctx, "write", { path: "orders/o2", op: "delete" }, t);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 0 });
});

test("old orders without stock tracking are left alone", async () => {
  const ctx = { store: memStore(), env };
  const t = (await (await call(ctx, "login", { email: "94349272", password: "longpassword1" })).json()).token;
  await call(ctx, "write", { path: "products/j1", op: "set", data: { n: "Хүрэм", sizes: ["M"], ss: { M: 2 }, stock: 2 } }, t);
  await ctx.store.setJSON("doc/orders/old", order("old", [{ id: "j1", n: "Хүрэм", s: "M", q: 1, p: 1 }]));
  await call(ctx, "write", { path: "orders/old", op: "update", data: { status: "cancel" } }, t);
  await call(ctx, "write", { path: "orders/old", op: "delete" }, t);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 2 });
});

test("an order placed while signed in as admin still notifies and takes stock", async () => {
  const sent = [];
  const fetch = async (u, i = {}) => { if (String(u).includes("sendMessage")) sent.push(JSON.parse(i.body).text); return new Response(JSON.stringify({ ok: true, result: [] }), { headers: { "content-type": "application/json" } }); };
  const ctx = { store: memStore(), env: { ...env, TELEGRAM_BOT_TOKEN: "1:x", TELEGRAM_CHAT_ID: "5" }, fetch };
  const t = (await (await call(ctx, "login", { email: "94349272", password: "longpassword1" })).json()).token;
  await call(ctx, "write", { path: "products/j1", op: "set", data: { n: "Хүрэм", sizes: ["M"], ss: { M: 2 }, stock: 2 } }, t);
  await call(ctx, "write", { path: "orders/a1", op: "set", data: order("a1", [{ id: "j1", n: "Хүрэм", s: "M", q: 1, p: 1 }]) }, t);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 1 });
  assert.equal(sent.length, 1);
  assert.match(sent[0], /Шинэ захиалга/);
  // editing it afterwards (admin) sends a short status notice but does not take stock again
  await call(ctx, "write", { path: "orders/a1", op: "update", data: { status: "ok" } }, t);
  assert.equal(sent.length, 2);
  assert.match(sent[1], /Баталгаажсан/);
  await call(ctx, "write", { path: "orders/a1", op: "update", data: { note: "x" } }, t);
  assert.equal(sent.length, 2);
  await call(ctx, "write", { path: "orders/a1", op: "update", data: { paid: true } }, t);
  assert.equal(sent.length, 3);
  assert.match(sent[2], /Төлбөр орсон/);
  assert.deepEqual(prod(ctx, "j1").ss, { M: 1 });
});
