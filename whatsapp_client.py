"""
Meta WhatsApp Cloud API — send messages and reactions.
"""

import os
import logging
import requests

log = logging.getLogger(__name__)

TOKEN    = os.getenv("WHATSAPP_TOKEN", "")
PHONE_ID = os.getenv("WHATSAPP_PHONE_ID", "")
API_URL  = f"https://graph.facebook.com/v19.0/{PHONE_ID}/messages"
HEADERS  = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}


def send_message(to: str, text: str) -> bool:
    """Send a plain text WhatsApp message. Auto-splits if over 4000 chars."""
    if not text:
        return False
    for chunk in _split(text):
        payload = {
            "messaging_product": "whatsapp",
            "to":   to,
            "type": "text",
            "text": {"body": chunk, "preview_url": True}
        }
        try:
            r = requests.post(API_URL, json=payload, headers=HEADERS, timeout=10)
            r.raise_for_status()
        except requests.RequestException as e:
            log.error(f"Failed to send message to {to}: {e}")
            return False
    return True


def send_reaction(to: str, message_id: str, emoji: str) -> bool:
    """React to a message with an emoji (e.g. ⏳ while processing)."""
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type":    "individual",
        "to":                to,
        "type":              "reaction",
        "reaction":          {"message_id": message_id, "emoji": emoji}
    }
    try:
        r = requests.post(API_URL, json=payload, headers=HEADERS, timeout=10)
        r.raise_for_status()
        return True
    except requests.RequestException as e:
        log.warning(f"Could not send reaction: {e}")
        return False


def _split(text: str, max_len: int = 4000) -> list:
    """Split long messages on newlines, keeping each chunk under max_len."""
    if len(text) <= max_len:
        return [text]
    chunks, current = [], ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > max_len:
            if current:
                chunks.append(current.strip())
            current = line
        else:
            current = (current + "\n" + line) if current else line
    if current:
        chunks.append(current.strip())
    return chunks or [text[:max_len]]
