p='netlify/lib/integrations.mjs'; s=open(p).read()
a='''  for (let i = ups.length - 1; i >= 0; i--) {
    const m = ups[i].message || ups[i].channel_post || ups[i].my_chat_member;
    const chat = m && m.chat;
    if (chat && chat.id) {
      await store.setJSON("sys/telegram_chat", { id: chat.id, title: chat.title || chat.username || chat.first_name || "", at: Date.now() });
      return chat.id;
    }
  }'''
b='''  // Prefer a group the bot was added to (so several staff see orders), otherwise the latest private chat.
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
  }'''
assert s.count(a)==1; s=s.replace(a,b)
a2='''  const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/getUpdates`, { signal: AbortSignal.timeout(T) });'''
b2='''  const allowed = encodeURIComponent(JSON.stringify(["message", "edited_message", "channel_post", "my_chat_member", "chat_member"]));
  const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/getUpdates?allowed_updates=${allowed}`, { signal: AbortSignal.timeout(T) });'''
assert s.count(a2)==1; s=s.replace(a2,b2)
open(p,'w').write(s); print("ok")
