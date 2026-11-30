import { test } from "node:test";
import assert from "node:assert/strict";
import { handle } from "../netlify/lib/core.mjs";
import { callbackSig, orderMessage } from "../netlify/lib/integrations.mjs";

const memStore = () => {
  const m = new Map([["doc/products/p1", JSON.stringify({ n: "Хүрэм", p: 100000, active: true })], ["doc/config/shop", JSON.stringify({ free: 0 })]]);
  return {
    m,
    async get(k, o = {}) { if (!m.has(k)) return null; const v = m.get(k); return o.type === "json" ? JSON.parse(v) : v; },
    async set(k, b) { m.set(k, b); },
    async setJSON(k, d) { m.set(k, JSON.stringify(d)); },
    async delete(k) { m.delete(k); },
    async list({ prefix }) { return { blobs: [...m.keys()].filter((k) => k.startsWith(prefix)).map((key) => ({ key })) }; },
  };
};
const ok = (body) => new Response(JSON.stringify(body), { status: 200, headers: { "content-type": "application/json" } });

// Fake Telegram + QPay servers
const fakeNet = () => {
  const calls = [];
  let paid = 0;
  const f = async (url, init = {}) => {
    const u = String(url);
    const body = init.body ? JSON.parse(init.body) : null;
    calls.push({ u, body, headers: init.headers || {} });
    if (u.includes("/getUpdates")) return ok({ ok: true, result: [{ update_id: 1, message: { chat: { id: 777, first_name: "Owner" }, text: "/start" } }] });
    if (u.includes("/sendMessage")) return ok({ ok: true });
    if (u.endsWith("/v2/auth/token")) return ok({ access_token: "tok1", expires_in: 3600 });
    if (u.endsWith("/v2/invoice")) return ok({ invoice_id: "inv-1", qr_image: "QRBASE64", qPay_shortUrl: "https://s.qpay.mn/x", urls: [{ name: "Khan bank", logo: "https://l/k.png", link: "khanbank://q?qPay_QRcode=abc" }, { name: "bad", link: "javascript:alert(1)" }] });
    if (u.endsWith("/v2/payment/check")) return ok(paid ? { count: 1, paid_amount: paid, rows: [{ payment_id: "pay-9", payment_status: "PAID", payment_amount: String(paid) }] } : { count: 0, paid_amount: 0, rows: [] });
    return new Response("nf", { status: 404 });
  };
  f.calls = calls;
  f.pay = (n) => { paid = n; };
  return f;
};

const env = { ADMIN_EMAIL: "94349272", ADMIN_PASSWORD: "longpassword1", TELEGRAM_BOT_TOKEN: "123:abc", QPAY_USERNAME: "u", QPAY_PASSWORD: "p", QPAY_INVOICE_CODE: "INV_CODE", ORDER_LIMITS: "off" };
const order = (id, extra = {}) => ({ id, at: new Date().toISOString(), name: "Бат <b>", phone: "99112233", addr: "БЗД", note: "", method: "del", pay: "QPay", coupon: "", disc: 0, items: [{ id: "p1", n: "Хүрэм", s: "L", q: 2, p: 100000 }], sub: 200000, ship: 0, total: 200000, status: "new", paid: false, ...extra });
const call = (ctx, path, { method = "GET", body } = {}) =>
  handle(new Request("https://x/api/" + path, { method, headers: body ? { "content-type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined }), ctx);

test("new order sends a Telegram message to the owner's chat", async () => {
  const net = fakeNet();
  const ctx = { store: memStore(), env, fetch: net };
  const r = await call(ctx, "write", { method: "POST", body: { path: "orders/ord1", op: "set", data: order("ord1") } });
  assert.equal(r.status, 200);
  const sent = net.calls.find((c) => c.u.includes("/sendMessage"));
  assert.ok(sent, "telegram message sent");
  assert.equal(sent.body.chat_id, 777);
  assert.match(sent.body.text, /Шинэ захиалга #1</);
  assert.match(sent.body.text, /Бат &lt;b&gt;/);
  assert.match(sent.body.text, /200,000₮/);
  // chat id is remembered
  assert.equal(JSON.parse(ctx.store.m.get("sys/telegram_chat")).id, 777);
});

test("without Telegram token, orders still save and nothing is sent", async () => {
  const net = fakeNet();
  const ctx = { store: memStore(), env: { ...env, TELEGRAM_BOT_TOKEN: "" }, fetch: net };
  assert.equal((await call(ctx, "write", { method: "POST", body: { path: "orders/ord2", op: "set", data: order("ord2") } })).status, 200);
  assert.equal(net.calls.length, 0);
});

test("Telegram failure never blocks an order", async () => {
  const ctx = { store: memStore(), env, fetch: async () => { throw new Error("network down"); } };
  assert.equal((await call(ctx, "write", { method: "POST", body: { path: "orders/ord3", op: "set", data: order("ord3") } })).status, 200);
  assert.ok(ctx.store.m.has("doc/orders/ord3"));
});

test("QPay: invoice uses the stored total, payment auto-confirms order, stock drops, owner notified", async () => {
  const net = fakeNet();
  const store = memStore();
  const ctx = { store, env, fetch: net };
  await store.setJSON("doc/products/p1", { n: "Хүрэм", p: 100000, stock: 5 });
  await call(ctx, "write", { method: "POST", body: { path: "orders/ord4", op: "set", data: order("ord4") } });

  assert.deepEqual((await (await call(ctx, "pay/config")).json()), { qpay: true });
  const inv = await (await call(ctx, "qpay/invoice", { method: "POST", body: { id: "ord4" } })).json();
  assert.equal(inv.qr_image, "QRBASE64");
  assert.equal(inv.amount, 200000);
  assert.deepEqual(inv.urls.map((u) => u.name), ["Khan bank"]);
  const invCall = net.calls.find((c) => c.u.endsWith("/v2/invoice"));
  assert.equal(invCall.body.amount, 200000);
  assert.equal(invCall.body.invoice_code, "INV_CODE");
  assert.ok(invCall.body.callback_url.startsWith("https://workmgl-api.netlify.app/api/qpay/callback?id=ord4&s="));
  // second request reuses the invoice
  await call(ctx, "qpay/invoice", { method: "POST", body: { id: "ord4" } });
  assert.equal(net.calls.filter((c) => c.u.endsWith("/v2/invoice")).length, 1);

  // not paid yet
  assert.deepEqual(await (await call(ctx, "qpay/check?id=ord4")).json(), { paid: false });
  // partial payment is not enough
  net.pay(1000);
  assert.deepEqual(await (await call(ctx, "qpay/check?id=ord4")).json(), { paid: false });

  // bad signature on callback is refused
  assert.equal((await call(ctx, "qpay/callback?id=ord4&s=wrong")).status, 403);
  // full payment arrives; QPay calls back
  net.pay(200000);
  const cb = await call(ctx, `qpay/callback?id=ord4&s=${callbackSig(env, "ord4")}`);
  assert.equal(cb.status, 200);
  assert.equal(await cb.text(), "SUCCESS");
  const o = JSON.parse(store.m.get("doc/orders/ord4"));
  assert.equal(o.paid, true);
  assert.equal(o.status, "ok");
  assert.equal(o.payment.amount, 200000);
  assert.equal(JSON.parse(store.m.get("doc/products/p1")).stock, 3);
  assert.ok(net.calls.some((c) => c.u.includes("/sendMessage") && /Төлбөр орлоо/.test(c.body.text)));
  // customer page sees it paid; repeated callbacks don't double-count stock
  assert.deepEqual(await (await call(ctx, "qpay/check?id=ord4")).json(), { paid: true });
  await call(ctx, `qpay/callback?id=ord4&s=${callbackSig(env, "ord4")}`);
  assert.equal(JSON.parse(store.m.get("doc/products/p1")).stock, 3);
});

test("QPay off: endpoints say not configured; unknown orders 404", async () => {
  const ctx = { store: memStore(), env: { ...env, QPAY_USERNAME: "" }, fetch: fakeNet() };
  assert.deepEqual(await (await call(ctx, "pay/config")).json(), { qpay: false });
  assert.equal((await call(ctx, "qpay/invoice", { method: "POST", body: { id: "x" } })).status, 503);
  const ctx2 = { store: memStore(), env, fetch: fakeNet() };
  assert.equal((await call(ctx2, "qpay/invoice", { method: "POST", body: { id: "nope1" } })).status, 404);
  assert.equal((await call(ctx2, "qpay/check?id=nope1")).status, 404);
});

test("order message is readable", () => {
  const t = orderMessage(order("abcdef", { method: "pick", note: "Оройн 6-аас хойш" }));
  assert.match(t, /Дэлгүүрээс очиж авна/);
  assert.match(t, /Оройн 6-аас хойш/);
  assert.doesNotMatch(t, /\n\n\n/);
});

test("Telegram prefers a group the bot was added to over a private chat", async () => {
  const store = memStore();
  const sent = [];
  const fetch = async (u, i = {}) => {
    const url = String(u);
    if (url.includes("/getUpdates")) return ok({ ok: true, result: [
      { update_id: 1, message: { chat: { id: 111, type: "private", first_name: "Owner" }, text: "/start" } },
      { update_id: 2, my_chat_member: { chat: { id: -100555, type: "supergroup", title: "WORKMGL захиалга" } } },
      { update_id: 3, message: { chat: { id: 111, type: "private", first_name: "Owner" }, text: "hi" } },
    ] });
    if (url.includes("/sendMessage")) { sent.push(JSON.parse(i.body).chat_id); return ok({ ok: true }); }
    return ok({});
  };
  const ctx = { store, env, fetch };
  await call(ctx, "write", { method: "POST", body: { path: "orders/g1", op: "set", data: order("g1") } });
  assert.deepEqual(sent, [-100555]);
  assert.equal(JSON.parse(store.m.get("sys/telegram_chat")).type, "supergroup");
});
