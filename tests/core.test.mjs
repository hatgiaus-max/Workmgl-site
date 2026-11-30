import { test } from "node:test";
import assert from "node:assert/strict";
import { handle, CHUNK } from "../netlify/lib/core.mjs";

const memStore = () => {
  const m = new Map([["doc/products/p1", JSON.stringify({ n: "Хүрэм", p: 189000, active: true })], ["doc/config/shop", JSON.stringify({ free: 0 })]]);
  return {
    m,
    async get(k, o = {}) {
      if (!m.has(k)) return null;
      const v = m.get(k);
      if (o.type === "json") return JSON.parse(v);
      if (o.type === "arrayBuffer") return v.slice(0);
      return v;
    },
    async set(k, buf) { m.set(k, buf instanceof ArrayBuffer ? buf.slice(0) : buf); },
    async setJSON(k, d) { m.set(k, JSON.stringify(d)); },
    async delete(k) { m.delete(k); },
    async list({ prefix }) { return { blobs: [...m.keys()].filter((k) => k.startsWith(prefix)).map((key) => ({ key })) }; },
  };
};
const env = { ADMIN_EMAIL: "owner@workmgl.mn", ADMIN_PASSWORD: "S3cret-pass!", ORDER_LIMITS: "off" };
const B = "https://x.test/api/";
const call = (ctx, path, { method = "GET", body, token, raw, headers = {} } = {}) =>
  handle(new Request(B + path, {
    method,
    headers: { ...(body !== undefined ? { "content-type": "application/json" } : {}), ...(token ? { authorization: "Bearer " + token } : {}), ...headers },
    body: raw !== undefined ? raw : body !== undefined ? JSON.stringify(body) : undefined,
  }), ctx);
const j = async (r) => ({ status: r.status, body: await r.json() });
const order = (id, extra = {}) => ({ id, at: new Date().toISOString(), name: "Бат", phone: "99112233", addr: "БЗД 1-р хороо", note: "", method: "ship", pay: "QPay", coupon: "", disc: 0, items: [{ id: "p1", n: "Хүрэм", s: "L", q: 1, p: 189000 }], sub: 189000, ship: 0, total: 189000, status: "new", paid: false, ...extra });
const login = async (ctx) => (await j(await call(ctx, "login", { method: "POST", body: { email: "Owner@WorkMGL.mn ", password: env.ADMIN_PASSWORD } }))).body.token;

test("health and me", async () => {
  const ctx = { store: memStore(), env };
  assert.deepEqual((await j(await call(ctx, "health"))).body, { ok: true, auth: true });
  assert.equal((await j(await call(ctx, "me"))).body.admin, false);
});

test("login: wrong password rejected, right one gives admin token", async () => {
  const ctx = { store: memStore(), env };
  assert.equal((await call(ctx, "login", { method: "POST", body: { email: env.ADMIN_EMAIL, password: "nope" } })).status, 401);
  const t = await login(ctx);
  assert.ok(t);
  const me = (await j(await call(ctx, "me", { token: t }))).body;
  assert.equal(me.admin, true);
  assert.equal((await j(await call(ctx, "me", { token: t + "x" }))).body.admin, false);
  // changing the password invalidates old tokens
  const ctx2 = { store: ctx.store, env: { ...env, ADMIN_PASSWORD: "another-pass" } };
  assert.equal((await j(await call(ctx2, "me", { token: t }))).body.admin, false);
});

test("auth not configured blocks login", async () => {
  const ctx = { store: memStore(), env: {} };
  assert.equal((await call(ctx, "login", { method: "POST", body: { email: "a@b.c", password: "12345678" } })).status, 503);
});

test("public can place a new order but not overwrite, read, or list orders", async () => {
  const ctx = { store: memStore(), env };
  const o = order("abc123");
  assert.equal((await call(ctx, "write", { method: "POST", body: { path: "orders/abc123", op: "set", data: o } })).status, 200);
  assert.equal((await call(ctx, "write", { method: "POST", body: { path: "orders/abc123", op: "set", data: { ...o, total: 1 } } })).status, 403);
  assert.equal((await call(ctx, "write", { method: "POST", body: { path: "orders/abc123", op: "delete" } })).status, 403);
  assert.equal((await call(ctx, "write", { method: "POST", body: { path: "orders/zzz999", op: "set", data: order("zzz999", { status: "done" }) } })).status, 403);
  assert.equal((await call(ctx, "write", { method: "POST", body: { path: "orders/zzz999", op: "set", data: order("other") } })).status, 403);
  assert.equal((await call(ctx, "write", { method: "POST", body: { path: "products/x", op: "set", data: { n: "hack" } } })).status, 403);
  const r = (await j(await call(ctx, "read", { method: "POST", body: { reads: [{ type: "col", path: "orders" }, { type: "doc", path: "orders/abc123" }] } }))).body.results;
  assert.equal(r[0].error, "forbidden");
  assert.equal(r[1].error, "forbidden");
});

test("admin sees orders and can patch them; manual list docs work", async () => {
  const ctx = { store: memStore(), env };
  await call(ctx, "write", { method: "POST", body: { path: "orders/abc123", op: "set", data: order("abc123") } });
  const t = await login(ctx);
  await j(await call(ctx, "write", { method: "POST", token: t, body: { path: "orders/manual", op: "set", data: { list: [order("m1")] } } }));
  let res = (await j(await call(ctx, "read", { method: "POST", token: t, body: { reads: [{ type: "col", path: "orders" }] } }))).body.results[0];
  assert.deepEqual(res.docs.map((d) => d.id).sort(), ["abc123", "manual"]);
  assert.equal((await call(ctx, "write", { method: "POST", token: t, body: { path: "orders/abc123", op: "update", data: { status: "ok", paid: true } } })).status, 200);
  res = (await j(await call(ctx, "read", { method: "POST", token: t, body: { reads: [{ type: "doc", path: "orders/abc123" }] } }))).body.results[0];
  assert.equal(res.data.status, "ok");
  assert.equal(res.data.name, "Бат");
  assert.equal((await call(ctx, "write", { method: "POST", token: t, body: { path: "orders/abc123", op: "delete" } })).status, 200);
  res = (await j(await call(ctx, "read", { method: "POST", token: t, body: { reads: [{ type: "doc", path: "orders/abc123" }] } }))).body.results[0];
  assert.equal(res.exists, false);
});

test("products/config public read; coupons single read public, list admin-only", async () => {
  const ctx = { store: memStore(), env };
  const t = await login(ctx);
  await call(ctx, "write", { method: "POST", token: t, body: { path: "products/p1", op: "set", data: { n: "Хүрэм", p: 189000, active: true } } });
  await call(ctx, "write", { method: "POST", token: t, body: { path: "config/shop", op: "set", data: { name: "WORKMGL" } } });
  await call(ctx, "write", { method: "POST", token: t, body: { path: "coupons/WINTER10", op: "set", data: { code: "WINTER10", type: "pct", val: 10, active: true } } });
  const r = (await j(await call(ctx, "read", { method: "POST", body: { reads: [
    { type: "col", path: "products" }, { type: "doc", path: "config/shop" }, { type: "doc", path: "config/content" },
    { type: "doc", path: "coupons/WINTER10" }, { type: "col", path: "coupons" }, { type: "doc", path: "../etc" },
  ] } }))).body.results;
  assert.equal(r[0].docs[0].data.n, "Хүрэм");
  assert.equal(r[1].data.name, "WORKMGL");
  assert.equal(r[2].exists, false);
  assert.equal(r[3].data.val, 10);
  assert.equal(r[4].error, "forbidden");
  assert.equal(r[5].error, "bad_path");
});

test("uploads: admin-only, chunked, served whole and by range", async () => {
  const ctx = { store: memStore(), env };
  assert.equal((await call(ctx, "upload/start", { method: "POST", body: { type: "image/png", size: 10 } })).status, 403);
  const t = await login(ctx);
  const size = CHUNK * 2 + 1234;
  const data = new Uint8Array(size).map((_, i) => i % 251);
  const st = (await j(await call(ctx, "upload/start", { method: "POST", token: t, body: { type: "video/mp4", size } }))).body;
  assert.ok(/^[A-Za-z0-9_-]{8,80}$/.test(st.id));
  assert.equal((await call(ctx, "upload/finish", { method: "POST", token: t, body: { id: st.id } })).status, 400);
  for (let i = 0; i < 3; i++) {
    const part = data.slice(i * CHUNK, Math.min(size, (i + 1) * CHUNK));
    assert.equal((await call(ctx, `upload/chunk?id=${st.id}&i=${i}`, { method: "PUT", token: t, raw: part })).status, 200);
  }
  assert.equal((await call(ctx, "upload/finish", { method: "POST", token: t, body: { id: st.id } })).status, 200);
  const whole = await call(ctx, "blob/" + st.id);
  assert.equal(whole.status, 200);
  assert.equal(whole.headers.get("content-type"), "video/mp4");
  assert.deepEqual(new Uint8Array(await whole.arrayBuffer()), data);
  const rg = await call(ctx, "blob/" + st.id, { headers: { range: `bytes=${CHUNK - 10}-` } });
  assert.equal(rg.status, 206);
  assert.equal(rg.headers.get("content-range"), `bytes ${CHUNK - 10}-${CHUNK - 1}/${size}`);
  assert.deepEqual(new Uint8Array(await rg.arrayBuffer()), data.slice(CHUNK - 10, CHUNK));
  const tail = await call(ctx, "blob/" + st.id, { headers: { range: "bytes=-100" } });
  assert.deepEqual(new Uint8Array(await tail.arrayBuffer()), data.slice(size - 100));
  assert.equal((await call(ctx, "blob/nonexistent123")).status, 404);
  assert.equal((await call(ctx, "upload/start", { method: "POST", token: t, body: { type: "text/html", size: 10 } })).status, 415);
});

test("bad input is rejected cleanly", async () => {
  const ctx = { store: memStore(), env };
  assert.equal((await call(ctx, "write", { method: "POST", raw: "{oops", headers: { "content-type": "application/json" } })).status, 400);
  assert.equal((await call(ctx, "nothing")).status, 404);
  const t = await login(ctx);
  assert.equal((await call(ctx, "write", { method: "POST", token: t, body: { path: "users/x", op: "set", data: {} } })).status, 400);
  assert.equal((await call(ctx, "write", { method: "POST", token: t, body: { path: "products/x", op: "update", data: { a: 1 } } })).status, 404);
});
