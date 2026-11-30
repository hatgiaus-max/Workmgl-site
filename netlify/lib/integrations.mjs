// QPay (automatic payment confirmation) and Telegram (order notifications).
// Both switch on only when their Netlify environment variables are set.
import { createHmac } from "node:crypto";

const T = 8000; // network timeout per call (ms)
const esc = (s) => String(s == null ? "" : s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
const mnt = (n) => Math.round(Number(n) || 0).toLocaleString("en-US") + "₮";
const ordNo = (o) => (o && o.no ? "#" + o.no : "#" + String((o && o.id) || "").slice(-6).toUpperCase());

/* ---------------- Telegram ---------------- */
export const telegramOn = (env) => !!env.TELEGRAM_BOT_TOKEN;

async function tgChat(env, store, fetch) {
  if (env.TELEGRAM_CHAT_ID) return env.TELEGRAM_CHAT_ID;
  const saved = await store.get("sys/telegram_chat", { type: "json" });
  if (saved && saved.id) return saved.id;
  // Not configured yet: use the chat of whoever last wrote to the bot (the owner sends /start once).
  const allowed = encodeURIComponent(JSON.stringify(["message", "edited_message", "channel_post", "my_chat_member", "chat_member"]));
  const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/getUpdates?allowed_updates=${allowed}`, { signal: AbortSignal.timeout(T) });
  const j = await r.json();
  if (!j || !j.ok) console.error("telegram getUpdates failed:", r.status, j && j.description);
  const ups = (j && j.result) || [];
  // Prefer a group the bot was added to (so several staff see orders), otherwise the latest private chat.
  const chats = [];
  for (let i = ups.length - 1; i >= 0; i--) {
    const u = ups[i];
    const m = u.message || u.edited_message || u.channel_post || u.my_chat_member || u.chat_member;
    if (m && m.chat && m.chat.id) chats.push(m.chat);
  }
  console.log("telegram chats seen:", chats.map((c) => c.type).join(",") || "none");
  const chat = chats.find((c) => c.type === "group" || c.type === "supergroup") || chats[0];
  if (chat) {
    await store.setJSON("sys/telegram_chat", { id: chat.id, title: chat.title || chat.username || chat.first_name || "", type: chat.type || "", at: Date.now() });
    return chat.id;
  }
  console.error("telegram: no chat found yet (send /start to the bot), updates:", ups.length);
  return null;
}

export async function telegramSend(env, store, fetch, html) {
  if (!telegramOn(env)) return false;
  try {
    const chat = await tgChat(env, store, fetch);
    if (!chat) return false;
    const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ chat_id: chat, text: html, parse_mode: "HTML", disable_web_page_preview: true }),
      signal: AbortSignal.timeout(T),
    });
    if (!r.ok) { let d = ""; try { d = (await r.json()).description; } catch (e) {} console.error("telegram sendMessage failed:", r.status, d); }
    else console.log("telegram sent");
    return r.ok;
  } catch (e) {
    console.error("telegram", e && e.message);
    return false;
  }
}

export const orderMessage = (o) => {
  const items = (Array.isArray(o.items) ? o.items : [])
    .map((i) => `• ${i.sku ? esc(i.sku) + " · " : ""}${esc(i.n)} (${esc(i.s)}${i.cl ? " · " + esc(i.cl) : ""}) × ${Number(i.q) || 0} = ${mnt((Number(i.p) || 0) * (Number(i.q) || 0))}`)
    .join("\n");
  return [
    `🛒 <b>Шинэ захиалга ${esc(ordNo(o))}</b>`,
    `👤 ${esc(o.name)}`,
    `📞 ${esc(o.phone)}`,
    o.method === "pick" ? "🏬 Дэлгүүрээс очиж авна" : `📍 ${esc(o.addr)}`,
    `💳 ${esc(o.pay || "—")}${o.coupon ? ` · купон ${esc(o.coupon)} (−${mnt(o.disc)})` : ""}${!o.paid && o.pay && o.pay !== "Бэлнээр" && o.pay !== "Картаар" ? `\n⏳ Төлбөр хүлээгдэж байна · гүйлгээний утга: ${esc(ordNo(o))}` : ""}`,
    o.note ? `📝 ${esc(o.note)}` : null,
    "",
    items,
    "",
    `<b>Нийт: ${mnt(o.total)}</b>`,
    "",
    "Админ: https://www.workmgl.mn/#admin",
  ].filter((l) => l !== null).join("\n").replace(/\n{3,}/g, "\n\n");
};

export const paidMessage = (o, amount) =>
  `✅ <b>Төлбөр орлоо ${esc(ordNo(o))}</b>\n👤 ${esc(o.name)} · 📞 ${esc(o.phone)}\n💰 ${mnt(amount)} (QPay)\nЗахиалга автоматаар баталгаажлаа.`;

const STATUS = { new: "Шинэ", ok: "Баталгаажсан", ship: "🚚 Хүргэлтэнд гарсан", done: "✅ Хүргэгдсэн", cancel: "❌ Цуцалсан" };
export const statusMessage = (o, { paidNow, moved } = {}) =>
  [
    paidNow ? `💰 <b>Төлбөр орсон ${esc(ordNo(o))}</b> · ${mnt(o.total)}` : `🔄 <b>${esc(ordNo(o))}</b> → ${esc(STATUS[o.status] || o.status)}`,
    paidNow && moved ? `Төлөв: ${esc(STATUS[o.status] || o.status)}` : null,
    `👤 ${esc(o.name)} · 📞 ${esc(o.phone)}`,
  ].filter(Boolean).join("\n");

/* ---------------- QPay ---------------- */
export const qpayOn = (env) => !!(env.QPAY_USERNAME && env.QPAY_PASSWORD && env.QPAY_INVOICE_CODE);
const qbase = (env) => (env.QPAY_BASE_URL || "https://merchant.qpay.mn").replace(/\/+$/, "");
export const callbackSig = (env, id) => createHmac("sha256", `${env.QPAY_PASSWORD}\nqpay-cb`).update(String(id)).digest("base64url").slice(0, 32);

async function qpayToken(env, store, fetch) {
  const c = await store.get("sys/qpay_token", { type: "json" });
  if (c && c.access_token && c.exp > Date.now() + 60000) return c.access_token;
  const r = await fetch(qbase(env) + "/v2/auth/token", {
    method: "POST",
    headers: { authorization: "Basic " + Buffer.from(`${env.QPAY_USERNAME}:${env.QPAY_PASSWORD}`).toString("base64"), "content-type": "application/json" },
    signal: AbortSignal.timeout(T),
  });
  if (!r.ok) throw new Error("qpay_auth_" + r.status);
  const j = await r.json();
  const ttl = Number(j.expires_in) > 1e9 ? Number(j.expires_in) * 1000 - Date.now() : (Number(j.expires_in) || 3600) * 1000;
  await store.setJSON("sys/qpay_token", { access_token: j.access_token, exp: Date.now() + Math.max(60000, ttl) });
  return j.access_token;
}

async function qpayCall(env, store, fetch, path, body) {
  const tok = await qpayToken(env, store, fetch);
  const r = await fetch(qbase(env) + path, {
    method: "POST",
    headers: { authorization: "Bearer " + tok, "content-type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(T),
  });
  if (r.status === 401) await store.delete("sys/qpay_token");
  if (!r.ok) throw new Error("qpay_" + path + "_" + r.status);
  return r.json();
}

export async function qpayInvoice(env, store, fetch, order, apiBase) {
  const cached = await store.get(`qpay/${order.id}`, { type: "json" });
  if (cached && cached.invoice_id && cached.amount === Math.round(order.total)) return cached;
  const amount = Math.round(Number(order.total) || 0);
  const j = await qpayCall(env, store, fetch, "/v2/invoice", {
    invoice_code: env.QPAY_INVOICE_CODE,
    sender_invoice_no: order.id,
    invoice_receiver_code: String(order.phone || "terminal").replace(/\D/g, "") || "terminal",
    invoice_description: `WORKMGL ${ordNo(order)}`,
    amount,
    callback_url: `${apiBase}/api/qpay/callback?id=${encodeURIComponent(order.id)}&s=${callbackSig(env, order.id)}`,
  });
  const inv = {
    invoice_id: j.invoice_id,
    amount,
    qr_image: j.qr_image || "",
    qr_text: j.qr_text || "",
    short_url: j.qPay_shortUrl || j.qpay_shortUrl || "",
    urls: (Array.isArray(j.urls) ? j.urls : []).map((u) => ({ name: u.name || u.description || "", logo: u.logo || "", link: u.link || "" })).filter((u) => /^[a-z][a-z0-9+.-]*:/i.test(u.link) && !/^(javascript|data|vbscript|file):/i.test(u.link)),
    at: Date.now(),
  };
  await store.setJSON(`qpay/${order.id}`, inv);
  return inv;
}

export async function qpayPaidAmount(env, store, fetch, invoiceId) {
  const j = await qpayCall(env, store, fetch, "/v2/payment/check", { object_type: "INVOICE", object_id: invoiceId, offset: { page_number: 1, page_limit: 100 } });
  const rows = Array.isArray(j.rows) ? j.rows : [];
  const paidRows = rows.filter((r) => String(r.payment_status || "").toUpperCase() === "PAID");
  const sum = paidRows.reduce((a, r) => a + (Number(r.payment_amount) || 0), 0);
  return { amount: Math.max(sum, paidRows.length ? Number(j.paid_amount) || 0 : 0), paymentId: paidRows[0] ? paidRows[0].payment_id : "" };
}
