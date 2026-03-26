"""
Per-user conversation history — Cloud Firestore backend.

Falls back to in-memory if Firestore is unavailable,
so local development works without GCP credentials.

Firestore structure:
  Collection : "whatsapp_conversations"
  Document ID: phone number  e.g. "14155552671"
  Fields     : history (list), updated_at (timestamp)
"""

import logging

log = logging.getLogger(__name__)

_memory: dict = {}
_db = None
COLLECTION = "whatsapp_conversations"


def _init():
    global _db
    try:
        from google.cloud import firestore
        _db = firestore.Client()
        log.info("✅ Firestore connected — conversation history will persist across restarts.")
    except Exception as e:
        log.warning(f"⚠️  Firestore unavailable — using in-memory store. ({e})")
        _db = None


_init()


def get_history(phone: str) -> list:
    if _db:
        try:
            doc = _db.collection(COLLECTION).document(phone).get()
            if doc.exists:
                return doc.to_dict().get("history", [])
            return []
        except Exception as e:
            log.warning(f"Firestore read failed for {phone}: {e}")
    return _memory.get(phone, [])


def save_history(phone: str, history: list) -> None:
    trimmed = history[-40:]   # keep last 20 exchanges (40 = 20 user + 20 assistant)
    if _db:
        try:
            from google.cloud import firestore
            _db.collection(COLLECTION).document(phone).set({
                "history":    trimmed,
                "updated_at": firestore.SERVER_TIMESTAMP
            })
            return
        except Exception as e:
            log.warning(f"Firestore write failed for {phone}: {e}")
    _memory[phone] = trimmed


def clear_history(phone: str) -> None:
    if _db:
        try:
            _db.collection(COLLECTION).document(phone).delete()
        except Exception as e:
            log.warning(f"Firestore delete failed for {phone}: {e}")
    _memory.pop(phone, None)
