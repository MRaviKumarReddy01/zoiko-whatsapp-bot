"""
╔══════════════════════════════════════════════════════════════╗
║   ZOIKO MOBILE — WhatsApp Bot                                ║
║   Flask webhook · Meta Cloud API · Claude AI · GCP          ║
║                                                              ║
║   Deploy:                                                    ║
║     gcloud run deploy zoiko-whatsapp-bot                     ║
║       --source . --region europe-west1                       ║
║       --allow-unauthenticated --port 8080                    ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import logging
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from whatsapp_client import send_message, send_reaction
from claude_client import get_reply
from conversation_store import get_history, save_history, clear_history

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

app = Flask(__name__)

VERIFY_TOKEN = os.getenv("WEBHOOK_VERIFY_TOKEN", "zoiko_wa_secret_2024")

# Prevent duplicate message processing
_seen = set()


# ─── WEBHOOK VERIFICATION (GET) ────────────────────────────────────────────
@app.route("/webhook", methods=["GET"])
def verify():
    mode      = request.args.get("hub.mode")
    token     = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        log.info("✅ Webhook verified by Meta.")
        return challenge, 200
    log.warning("❌ Webhook verification failed.")
    return "Forbidden", 403


# ─── INCOMING MESSAGES (POST) ──────────────────────────────────────────────
@app.route("/webhook", methods=["POST"])
def receive():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"status": "ignored"}), 200

    from_num = ""
    msg_id   = ""

    try:
        entry    = data.get("entry", [{}])[0]
        changes  = entry.get("changes", [{}])[0]
        value    = changes.get("value", {})
        messages = value.get("messages", [])

        if not messages:
            return jsonify({"status": "no_message"}), 200

        msg      = messages[0]
        msg_id   = msg.get("id", "")
        from_num = msg.get("from", "")
        msg_type = msg.get("type", "")

        # ── de-duplicate ──────────────────────────────────────────────────
        if msg_id in _seen:
            return jsonify({"status": "duplicate"}), 200
        _seen.add(msg_id)

        # ── extract text ──────────────────────────────────────────────────
        if msg_type == "text":
            user_text = msg["text"]["body"].strip()
        elif msg_type == "button":
            user_text = msg["button"]["text"].strip()
        elif msg_type == "interactive":
            iv = msg.get("interactive", {})
            if iv.get("type") == "button_reply":
                user_text = iv["button_reply"]["title"].strip()
            elif iv.get("type") == "list_reply":
                user_text = iv["list_reply"]["title"].strip()
            else:
                return jsonify({"status": "unsupported"}), 200
        else:
            send_message(from_num,
                "Hi! 👋 I can only read text messages right now. "
                "Please type your question and I'll help you right away!")
            return jsonify({"status": "unsupported_type"}), 200

        log.info(f"📨 [{from_num}] {user_text[:80]}")

        # ── reset command ─────────────────────────────────────────────────
        if user_text.lower() in {"reset", "restart", "clear", "start over", "new chat"}:
            clear_history(from_num)
            send_message(from_num,
                "🔄 Chat cleared — fresh start!\n\n"
                "Hi! I'm *Zoikon*, your Zoiko Mobile AI assistant 😊\n\n"
                "Ask me about:\n"
                "• 📱 Plans & pricing\n"
                "• 🔌 SIM / eSIM activation\n"
                "• 🌍 International calling\n"
                "• 💳 Billing & account help\n"
                "• 🛡️ Device protection\n"
                "• 📞 Talk to a live agent")
            _seen.discard(msg_id)
            return jsonify({"status": "ok"}), 200

        # ── send ⏳ reaction so user knows we're working ──────────────────
        send_reaction(from_num, msg_id, "⏳")

        # ── call Claude ───────────────────────────────────────────────────
        history = get_history(from_num)
        reply, updated_history = get_reply(user_text, history)
        save_history(from_num, updated_history[-40:])

        send_message(from_num, reply)
        log.info(f"✅ Reply sent to {from_num} ({len(reply)} chars)")

    except Exception as e:
        log.exception(f"💥 Error: {e}")
        try:
            send_message(from_num,
                "Sorry, I ran into a hiccup! 😅 Please try again, "
                "or reach us at https://zoikomobile.com/contact-us")
        except Exception:
            pass
    finally:
        _seen.discard(msg_id)

    return jsonify({"status": "ok"}), 200


# ─── HEALTH CHECK ──────────────────────────────────────────────────────────
@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status":  "running",
        "service": "Zoiko Mobile WhatsApp Bot",
        "bot":     "Zoikon AI"
    }), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    log.info(f"🚀 Zoikon WhatsApp Bot starting on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)
