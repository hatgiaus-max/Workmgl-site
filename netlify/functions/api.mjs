import { getStore } from "@netlify/blobs";
import { handle } from "../lib/core.mjs";

export default async (req, context) => {
  const store = getStore({ name: "workmgl", consistency: "strong" });
  const env = {
    ADMIN_EMAIL: Netlify.env.get("ADMIN_EMAIL"),
    ADMIN_PASSWORD: Netlify.env.get("ADMIN_PASSWORD"),
    TELEGRAM_BOT_TOKEN: Netlify.env.get("TELEGRAM_BOT_TOKEN"),
    TELEGRAM_CHAT_ID: Netlify.env.get("TELEGRAM_CHAT_ID"),
    QPAY_USERNAME: Netlify.env.get("QPAY_USERNAME"),
    QPAY_PASSWORD: Netlify.env.get("QPAY_PASSWORD"),
    QPAY_INVOICE_CODE: Netlify.env.get("QPAY_INVOICE_CODE"),
    QPAY_BASE_URL: Netlify.env.get("QPAY_BASE_URL"),
    PUBLIC_API_URL: Netlify.env.get("PUBLIC_API_URL"),
  };
  // Notifications are awaited before responding: background work may be frozen once the response is sent.
  return handle(req, { store, env });
};

export const config = { path: ["/api", "/api/*"] };
