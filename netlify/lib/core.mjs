// WORKMGL backend core: document store + admin auth + file uploads.
// Storage is injected (Netlify Blobs in production, in-memory map in tests).
import { createHmac, timingSafeEqual, randomBytes } from "node:crypto";
import { telegramSend, orderMessage, paidMessage, statusMessage, qpayOn, qpayInvoice, qpayPaidAmount, callbackSig } from "./integrations.mjs";

export const CHUNK = 3 * 1024 * 1024; // upload/serve chunk size (stays under proxy body limits)
const MAX_FILE = 60 * 1024 * 1024;
const MAX_DOC = 900 * 1024;
const MAX_ORDER = 40 * 1024;
const TOKEN_DAYS = 30;

const COLS = ["products", "orders", "coupons", "config"];
const ID_RE = /^[A-Za-z0-9_-]{1,80}$/;
const BLOB_RE = /^[A-Za-z0-9_-]{8,80}$/;

const json = (status, body, extra = {}) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra },
  });

export const parsePath = (p) => {
  if (typeof p !== "string") return null;
  const parts = p.split("/");
  if (parts.length !== 2) return null;
  const [col, id] = parts;
  if (!COLS.includes(col) || !ID_RE.test(id)) return null;
  return { col, id, key: `doc/${col}/${id}` };
};

const isPlain = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
const size = (v) => Buffer.byteLength(JSON.stringify(v), "utf8");

/* ---------- auth ---------- */
const b64u = (buf) => Buffer.from(buf).toString("base64url");
const authKey = (env) => `${env.ADMIN_EMAIL || ""}\n${env.ADMIN_PASSWORD || ""}\nworkmgl-v1`;
const sign = (env, payload) => createHmac("sha256", authKey(env)).update(payload).digest("base64url");

export const authConfigured = (env) => !!(env.ADMIN_EMAIL && env.ADMIN_PASSWORD && env.ADMIN_PASSWORD.length >= 8);

const safeEq = (a, b) => {
  const x = Buffer.from(String(a)), y = Buffer.from(String(b));
  return x.length === y.length && timingSafeEqual(x, y);
};

export const makeToken = (env, email, now = Date.now()) => {
  const payload = b64u(JSON.stringify({ e: email, exp: now + TOKEN_DAYS * 864e5, n: b64u(randomBytes(6)) }));
  return `${payload}.${sign(env, payload)}`;
};

export const readToken = (env, req, now = Date.now()) => {
  if (!authConfigured(env)) return null;
  const h = req.headers.get("authorization") || "";
  const m = /^Bearer ([A-Za-z0-9_-]+)\.([A-Za-z0-9_-]+)$/.exec(h);
  if (!m) return null;
  if (!safeEq(sign(env, m[1]), m[2])) return null;
  try {
    const p = JSON.parse(Buffer.from(m[1], "base64url").toString("utf8"));
    if (!p || p.exp < now) return null;
    if (String(p.e).toLowerCase() !== String(env.ADMIN_EMAIL).toLowerCase()) return null;
    return { email: p.e };
  } catch {
    return null;
  }
};

/* ---------- access rules ---------- */
// Public: read products/config, read a single coupon (to apply a code), create a NEW order.
// Admin: everything.
const canRead = (admin, kind, col) => admin || col === "products" || col === "config" || (col === "coupons" && kind === "doc");

const validOrder = (id, d) =>
  isPlain(d) && d.id === id && typeof d.at === "string" && d.at.length < 40 &&
  typeof d.name === "string" && d.name.trim().length > 0 && d.name.length <= 60 &&
  typeof d.phone === "string" && d.phone.replace(/\D/g, "").length >= 8 && d.phone.length <= 30 &&
  Array.isArray(d.items) && d.items.length > 0 && d.items.length <= 50 &&
  d.status === "new" && d.paid === false && size(d) <= MAX_ORDER;

/* ---------- stock ---------- */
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

/* ---------- order numbers: 1, 2, 3 ... (safe when two orders arrive at once) ---------- */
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
}
async function nextOrderNo(store) {
  if (typeof store.getWithMetadata !== "function") {
    const c = (await store.get("sys/order_counter", { type: "json" })) || { n: 0 };
    await store.setJSON("sys/order_counter", { n: c.n + 1 });
    return c.n + 1;
  }
  for (let i = 0; i < 12; i++) {
    let cur = await store.getWithMetadata("sys/order_counter", { type: "json" });
    if (!cur) { await initOrderNumbers(store); cur = await store.getWithMetadata("sys/order_counter", { type: "json" }); }
    const n = cur && cur.data ? (Number(cur.data.n) || 0) + 1 : 1;
    const res = cur
      ? await store.setJSON("sys/order_counter", { n }, { onlyIfMatch: cur.etag })
      : await store.setJSON("sys/order_counter", { n }, { onlyIfNew: true });
    if (!res || res.modified !== false) return n;
    await new Promise((r) => setTimeout(r, 20 + Math.random() * 60));
  }
  throw new Error("order_counter_busy");
}

/* ---------- order pricing: the server decides prices, discount, shipping and total ---------- */
const numv = (v) => { const n = Number(v); return Number.isFinite(n) ? n : 0; };
export async function priceOrder(store, d, now = Date.now()) {
  const items = [];
  for (const it of d.items) {
    if (!isPlain(it) || !ID_RE.test(String(it.id || ""))) return null;
    const q = Math.floor(Number(it.q));
    if (!(q >= 1 && q <= 99)) return null;
    const p = await store.get(`doc/products/${it.id}`, { type: "json" });
    if (!p || p.active === false) return null;
    const cl = Array.isArray(p.cols) && p.cols.some((c) => c && c.n === it.cl) ? String(it.cl).slice(0, 24) : "";
    const line = { ...it, q, p: Math.max(0, Math.round(numv(p.p))), n: String(p.n || it.n || "").slice(0, 90), s: String(it.s ?? "").slice(0, 12) };
    if (cl) line.cl = cl; else delete line.cl;
    if (p.sku) line.sku = String(p.sku).slice(0, 30); else delete line.sku;
    items.push(line);
  }
  const sub = items.reduce((a, i) => a + i.p * i.q, 0);
  let disc = 0, coupon = "";
  const code = String(d.coupon || "");
  if (/^[A-Z0-9]{3,16}$/.test(code)) {
    const c = await store.get(`doc/coupons/${code}`, { type: "json" });
    const live = c && c.active && (!c.until || new Date(c.until + "T23:59:59+08:00").getTime() >= now);
    if (live && sub >= numv(c.min)) { disc = Math.min(sub, c.type === "amt" ? numv(c.val) : Math.round((sub * numv(c.val)) / 100)); coupon = code; }
  }
  const shop = (await store.get("doc/config/shop", { type: "json" })) || {};
  const pick = d.method === "pick" && shop.pickup !== false;
  const after = sub - disc;
  const free = numv(shop.free ?? 300000);
  const ship = !sub || pick || (free > 0 && after >= free) ? 0 : numv(shop.ship ?? 5000);
  return { ...d, items, sub, disc, coupon, ship, total: after + ship, method: pick ? "pick" : d.method };
}

/* ---------- abuse limits for public order creation ---------- */
const LIMITS = [
  [(d) => "phone10m/" + String(d.phone).replace(/\D/g, "").slice(-12), 3, 10 * 60e3],
  [(d) => "phone1d/" + String(d.phone).replace(/\D/g, "").slice(-12), 8, 24 * 3600e3],
  [() => "all10m", 40, 10 * 60e3],
];
async function rateCheck(store, d, now = Date.now()) {
  const hits = [];
  for (const [kf, max, win] of LIMITS) {
    const key = "rl/" + kf(d);
    const list = ((await store.get(key, { type: "json" })) || []).filter((t) => now - t < win);
    if (list.length >= max) return false;
    hits.push([key, list]);
  }
  for (const [key, list] of hits) await store.setJSON(key, [...list, now]);
  return true;
}

/* ---------- customer order lookup (phone + order number) ---------- */
async function track(store, url) {
  const digits = (url.searchParams.get("phone") || "").replace(/\D/g, "");
  const no = Number(String(url.searchParams.get("no") || "").replace(/\D/g, ""));
  if (digits.length < 8 || !(no > 0)) return json(400, { error: "bad_query" });
  const { blobs } = await store.list({ prefix: "doc/orders/" });
  for (const b of blobs) {
    const o = await store.get(b.key, { type: "json" });
    if (!o || Array.isArray(o.list) || Number(o.no) !== no) continue;
    if (String(o.phone || "").replace(/\D/g, "").slice(-8) !== digits.slice(-8)) break;
    return json(200, { found: true, order: { no: o.no, at: o.at, status: o.status, paid: !!o.paid, pay: o.pay || "", method: o.method || "", total: o.total, items: (o.items || []).map((i) => ({ n: i.n, s: i.s, cl: i.cl || "", q: i.q })) } });
  }
  return json(200, { found: false });
}

/* ---------- handlers ---------- */
async function readDoc(store, path) {
  const p = parsePath(path);
  const data = await store.get(p.key, { type: "json" });
  return data == null ? { id: p.id, exists: false, data: null } : { id: p.id, exists: true, data };
}

async function readCol(store, col) {
  const { blobs } = await store.list({ prefix: `doc/${col}/` });
  const docs = await Promise.all(
    blobs.map(async (b) => {
      const id = b.key.slice(`doc/${col}/`.length);
      if (!ID_RE.test(id)) return null;
      const data = await store.get(b.key, { type: "json" });
      return data == null ? null : { id, data };
    })
  );
  return { docs: docs.filter(Boolean) };
}

async function batchRead(store, admin, reads) {
  if (!Array.isArray(reads) || reads.length > 20) return json(400, { error: "bad_request" });
  const out = [];
  for (const r of reads) {
    if (!r || (r.type !== "doc" && r.type !== "col")) { out.push({ error: "bad_request" }); continue; }
    if (r.type === "doc") {
      const p = parsePath(r.path);
      if (!p) { out.push({ error: "bad_path" }); continue; }
      if (!canRead(admin, "doc", p.col)) { out.push({ error: "forbidden" }); continue; }
      out.push(await readDoc(store, r.path));
    } else {
      if (!COLS.includes(r.path)) { out.push({ error: "bad_path" }); continue; }
      if (!canRead(admin, "col", r.path)) { out.push({ error: "forbidden" }); continue; }
      out.push(await readCol(store, r.path));
    }
  }
  return json(200, { results: out });
}

async function writeDoc(store, admin, body, after, notify, opts = {}) {
  const p = parsePath(body && body.path);
  if (!p) return json(400, { error: "bad_path" });
  const op = body.op;
  if (!["set", "update", "delete"].includes(op)) return json(400, { error: "bad_op" });

  if (!admin) {
    // The only public write: placing a brand-new order.
    if (!(p.col === "orders" && op === "set" && validOrder(p.id, body.data))) return json(403, { error: "forbidden" });
    const exists = await store.get(p.key, { type: "json" });
    if (exists != null) return json(403, { error: "forbidden" });
    const priced = await priceOrder(store, body.data);
    if (!priced) return json(400, { error: "bad_items" });
    if (opts.limits !== false && !(await rateCheck(store, priced))) return json(429, { error: "rate_limited" });
    const order = { ...priced, no: await nextOrderNo(store), stockTaken: true };
    await adjustStock(store, order.items, -1);
    await store.setJSON(p.key, order);
    if (after) after(order);
    return json(200, { ok: true, no: order.no, total: order.total, sub: order.sub, disc: order.disc, ship: order.ship });
  }

  const prevOrder = p.col === "orders" ? await store.get(p.key, { type: "json" }) : null;
  if (op === "delete") {
    if (holdsStock(prevOrder) && prevOrder.status !== "done") await adjustStock(store, prevOrder.items, +1);
    await store.delete(p.key);
    return json(200, { ok: true });
  }
  if (!isPlain(body.data)) return json(400, { error: "bad_data" });
  let next = body.data;
  if (op === "update") {
    const cur = await store.get(p.key, { type: "json" });
    if (cur == null) return json(404, { error: "not_found" });
    next = { ...cur, ...body.data };
  }
  if (size(next) > MAX_DOC) return json(413, { error: "too_large" });
  // A brand-new order placed from a browser where the owner is signed in: treat it exactly like a customer order.
  if (p.col === "orders" && op === "set" && prevOrder == null && !Array.isArray(next.list) && Array.isArray(next.items) && typeof next.at === "string") {
    next = { ...next, no: await nextOrderNo(store), stockTaken: next.status !== "cancel" };
    if (next.stockTaken) await adjustStock(store, next.items, -1);
    await store.setJSON(p.key, next);
    if (after) after(next);
    return json(200, { ok: true, no: next.no });
  }
  if (prevOrder && prevOrder.stockTaken !== undefined && !Array.isArray(next.list)) {
    const was = holdsStock(prevOrder);
    const now = next.status !== "cancel";
    if (was && !now) { await adjustStock(store, prevOrder.items, +1); }
    else if (!was && now) { await adjustStock(store, next.items, -1); }
    next = { ...next, stockTaken: now };
  }
  await store.setJSON(p.key, next);
  if (notify && prevOrder && !Array.isArray(prevOrder.list) && !Array.isArray(next.list)) {
    const paidNow = !prevOrder.paid && !!next.paid;
    const moved = prevOrder.status !== next.status;
    if (paidNow || moved) notify(next, { paidNow, moved });
  }
  return json(200, { ok: true });
}

async function login(env, body) {
  if (!authConfigured(env)) return json(503, { error: "auth_not_configured" });
  const email = String((body && body.email) || "").trim().toLowerCase();
  const pass = String((body && body.password) || "");
  const ok = safeEq(email, String(env.ADMIN_EMAIL).trim().toLowerCase()) & safeEq(pass, env.ADMIN_PASSWORD);
  if (!ok) {
    await new Promise((r) => setTimeout(r, 700));
    return json(401, { error: "bad_credentials" });
  }
  return json(200, { token: makeToken(env, String(env.ADMIN_EMAIL).trim()), email: String(env.ADMIN_EMAIL).trim() });
}

/* uploads: start -> chunk(s) -> finish; files are served from /api/blob/<id> */
async function uploadStart(store, body) {
  const type = String((body && body.type) || "application/octet-stream").slice(0, 100);
  const total = Number(body && body.size);
  if (!(total > 0 && total <= MAX_FILE)) return json(413, { error: "too_large" });
  if (!/^(image|video)\//.test(type)) return json(415, { error: "bad_type" });
  const id = Date.now().toString(36) + b64u(randomBytes(9));
  await store.setJSON(`upmeta/${id}`, { type, size: total, chunks: Math.ceil(total / CHUNK), done: false, at: Date.now() });
  return json(200, { id, chunk: CHUNK });
}

async function uploadChunk(store, req, url) {
  const id = url.searchParams.get("id") || "";
  const i = Number(url.searchParams.get("i"));
  if (!BLOB_RE.test(id) || !Number.isInteger(i) || i < 0) return json(400, { error: "bad_request" });
  const meta = await store.get(`upmeta/${id}`, { type: "json" });
  if (!meta || meta.done || i >= meta.chunks) return json(400, { error: "bad_request" });
  const buf = await req.arrayBuffer();
  const expected = i === meta.chunks - 1 ? meta.size - CHUNK * i : CHUNK;
  if (buf.byteLength !== expected) return json(400, { error: "bad_chunk_size" });
  await store.set(`up/${id}/${i}`, buf);
  return json(200, { ok: true });
}

async function uploadFinish(store, body) {
  const id = String((body && body.id) || "");
  if (!BLOB_RE.test(id)) return json(400, { error: "bad_request" });
  const meta = await store.get(`upmeta/${id}`, { type: "json" });
  if (!meta) return json(404, { error: "not_found" });
  const { blobs } = await store.list({ prefix: `up/${id}/` });
  if (blobs.length !== meta.chunks) return json(400, { error: "incomplete" });
  await store.setJSON(`upmeta/${id}`, { ...meta, done: true });
  return json(200, { id });
}

async function serveBlob(store, req, id) {
  if (!BLOB_RE.test(id)) return new Response("Not found", { status: 404 });
  const meta = await store.get(`upmeta/${id}`, { type: "json" });
  if (!meta || !meta.done) return new Response("Not found", { status: 404 });
  const base = {
    "content-type": meta.type,
    "accept-ranges": "bytes",
    "cache-control": "public, max-age=31536000, immutable",
  };
  const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.get("range") || "");
  if (range && (range[1] !== "" || range[2] !== "")) {
    let start, end;
    if (range[1] === "") { start = Math.max(0, meta.size - Number(range[2])); end = meta.size - 1; }
    else { start = Number(range[1]); end = range[2] === "" ? meta.size - 1 : Math.min(Number(range[2]), meta.size - 1); }
    if (start >= meta.size || start > end) {
      return new Response(null, { status: 416, headers: { ...base, "content-range": `bytes */${meta.size}` } });
    }
    // Serve at most the rest of one chunk; media players request the next part themselves.
    const ci = Math.floor(start / CHUNK);
    end = Math.min(end, (ci + 1) * CHUNK - 1);
    const part = new Uint8Array(await store.get(`up/${id}/${ci}`, { type: "arrayBuffer" }));
    const slice = part.subarray(start - ci * CHUNK, end - ci * CHUNK + 1);
    return new Response(slice, {
      status: 206,
      headers: { ...base, "content-range": `bytes ${start}-${end}/${meta.size}`, "content-length": String(slice.byteLength) },
    });
  }
  if (meta.chunks === 1) {
    const buf = await store.get(`up/${id}/0`, { type: "arrayBuffer" });
    return new Response(buf, { status: 200, headers: { ...base, "content-length": String(meta.size) } });
  }
  const stream = new ReadableStream({
    async start(ctrl) {
      for (let i = 0; i < meta.chunks; i++) ctrl.enqueue(new Uint8Array(await store.get(`up/${id}/${i}`, { type: "arrayBuffer" })));
      ctrl.close();
    },
  });
  return new Response(stream, { status: 200, headers: { ...base, "content-length": String(meta.size) } });
}

/* ---------- payments ---------- */
const ORDER_ID = /^[A-Za-z0-9_-]{4,80}$/;

async function markPaid(ctx, key, order, amount, paymentId) {
  const fresh = (await ctx.store.get(key, { type: "json" })) || order;
  if (fresh.paid) return fresh;
  const next = { ...fresh, paid: true, status: fresh.status === "new" ? "ok" : fresh.status, paidAt: new Date().toISOString(), payment: { provider: "qpay", amount, id: paymentId || "" } };
  await ctx.store.setJSON(key, next);
  ctx.later(telegramSend(ctx.env, ctx.store, ctx.fetch, paidMessage(next, amount)));
  return next;
}

async function loadOrder(store, id) {
  if (!ORDER_ID.test(id || "")) return null;
  const key = `doc/orders/${id}`;
  const o = await store.get(key, { type: "json" });
  return o ? { key, o } : null;
}

async function syncPayment(ctx, id) {
  const got = await loadOrder(ctx.store, id);
  if (!got) return { status: 404 };
  if (got.o.paid) return { paid: true };
  const inv = await ctx.store.get(`qpay/${id}`, { type: "json" });
  if (!inv || !inv.invoice_id) return { paid: false };
  const { amount, paymentId } = await qpayPaidAmount(ctx.env, ctx.store, ctx.fetch, inv.invoice_id);
  if (amount > 0 && amount + 0.5 >= Math.round(Number(got.o.total) || 0)) {
    await markPaid(ctx, got.key, got.o, amount, paymentId);
    return { paid: true };
  }
  return { paid: false };
}

async function payRoute(ctx, req, url, route, body) {
  const env = ctx.env;
  if (route === "pay/config") return json(200, { qpay: qpayOn(env) });
  if (!qpayOn(env)) return json(503, { error: "qpay_not_configured" });
  if (req.method === "POST" && route === "qpay/invoice") {
    const { id } = await body();
    const got = await loadOrder(ctx.store, id);
    if (!got) return json(404, { error: "not_found" });
    if (got.o.paid) return json(200, { paid: true });
    if (!(Number(got.o.total) > 0)) return json(400, { error: "bad_amount" });
    const inv = await qpayInvoice(env, ctx.store, ctx.fetch, got.o, ctx.apiBase);
    return json(200, { paid: false, qr_image: inv.qr_image, short_url: inv.short_url, urls: inv.urls, amount: inv.amount });
  }
  if (req.method === "GET" && route === "qpay/check") {
    const r = await syncPayment(ctx, url.searchParams.get("id"));
    return r.status === 404 ? json(404, { error: "not_found" }) : json(200, { paid: !!r.paid });
  }
  if (route === "qpay/callback") {
    const id = url.searchParams.get("id") || "";
    if (!safeEq(url.searchParams.get("s") || "", callbackSig(env, id))) return new Response("FORBIDDEN", { status: 403 });
    await syncPayment(ctx, id);
    return new Response("SUCCESS", { status: 200, headers: { "content-type": "text/plain" } });
  }
  return json(404, { error: "not_found" });
}

/* ---------- router ---------- */
export async function handle(req, { store, env, fetch = globalThis.fetch, waitUntil, apiBase }) {
  const url = new URL(req.url);
  const pending = [];
  const later = (p) => { const q = Promise.resolve(p).catch(() => {}); if (waitUntil) waitUntil(q); else pending.push(q); };
  const ctx = { store, env, fetch, later, apiBase: (apiBase || env.PUBLIC_API_URL || "https://workmgl-api.netlify.app").replace(/\/+$/, "") };
  const res = await route_(req, url, ctx);
  if (pending.length) await Promise.all(pending);
  return res;
}

async function route_(req, url, ctx) {
  const { store, env } = ctx;
  const route = url.pathname.replace(/^\/api\/?/, "").replace(/\/+$/, "");
  const method = req.method;

  if (method === "GET" && route.startsWith("blob/")) return serveBlob(store, req, route.slice(5));

  const who = readToken(env, req);
  const admin = !!who;
  const body = async () => {
    const t = await req.text();
    if (t.length > 1024 * 1024) throw new Error("too_large");
    return t ? JSON.parse(t) : {};
  };

  try {
    if (method === "GET" && route === "health") return json(200, { ok: true, auth: authConfigured(env) });
    if (method === "GET" && route === "me") return json(200, { signedIn: admin, admin, email: who ? who.email : "" });
    if (method === "POST" && route === "login") return login(env, await body());
    if (method === "POST" && route === "read") return batchRead(store, admin, (await body()).reads);
    if (method === "POST" && route === "write") return writeDoc(store, admin, await body(), (o) => ctx.later(telegramSend(env, store, ctx.fetch, orderMessage(o))), (o, ch) => ctx.later(telegramSend(env, store, ctx.fetch, statusMessage(o, ch))), { limits: env.ORDER_LIMITS !== "off" });
    if (method === "GET" && route === "track") return track(store, url);
    if (route === "pay/config" || route.startsWith("qpay/")) return payRoute(ctx, req, url, route, body);

    if (route.startsWith("upload/")) {
      if (!admin) return json(403, { error: "forbidden" });
      if (method === "POST" && route === "upload/start") return uploadStart(store, await body());
      if (method === "PUT" && route === "upload/chunk") return uploadChunk(store, req, url);
      if (method === "POST" && route === "upload/finish") return uploadFinish(store, await body());
    }
    return json(404, { error: "not_found" });
  } catch (e) {
    if (e instanceof SyntaxError) return json(400, { error: "bad_json" });
    if (e && e.message === "too_large") return json(413, { error: "too_large" });
    console.error(e);
    return json(500, { error: "server_error" });
  }
}
