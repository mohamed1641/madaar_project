import json, re, logging, os, asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async

from .services.retriever import retrieve_context
from .services.ollama_chat import chat_complete

logger = logging.getLogger(__name__)
AR_RE = re.compile(r"[\u0600-\u06FF]")

def detect_lang(text: str) -> str:
    return "ar" if AR_RE.search(text or "") else "en"

def _norm_ws(s: str) -> str:
    return " ".join((s or "").split())

def _strip_wrapping_quotes(s: str) -> str:
    s = (s or "").strip()
    if len(s) >= 2 and ((s[0] == s[-1] == '"') or (s[0] == s[-1] == "'")):
        s = s[1:-1].strip()
    return s

def _cleanup_piece(s: str) -> str:
    """
    Make matching tolerant to:
    - trailing punctuation
    - leading bullet symbols
    - extra whitespace
    """
    s = _strip_wrapping_quotes(s)
    s = _norm_ws(s)
    s = re.sub(r"^[\-\–\—\•\○\u2022]+\s*", "", s)     # strip common bullets at start
    s = s.strip(" \t\r\n.,:;،؛")
    return s

def _context_variants(context: str) -> tuple[str, str]:
    ctx = _norm_ws(context)
    # also make a variant with bullets removed
    ctx2 = re.sub(r"[○\u2022•]", " ", ctx)
    ctx2 = _norm_ws(ctx2)
    return ctx, ctx2

def _answer_supported(answer: str, context: str) -> bool:
    """
    Extractive-only validation:
    - Accept single-line answer if it appears in context (after cleanup)
    - Accept multi-line/list answers if EVERY non-empty line appears in context
    """
    if not answer:
        return False

    ans = (answer or "").strip()

    # If model repeats the label
    ans = re.sub(r"(?im)^\s*(ANSWER|الإجابة)\s*:\s*", "", ans).strip()

    # If model returns IDK explicitly, accept it
    if ans in ("مش عارف.", "I don't know."):
        return True

    ctx_raw, ctx_clean = _context_variants(context)

    # Split into lines (support lists)
    lines = [l for l in ans.splitlines() if l.strip()]
    if not lines:
        return False

    # Single chunk match
    if len(lines) == 1:
        piece = _cleanup_piece(lines[0])
        if not piece:
            return False
        return (piece in ctx_raw) or (piece in ctx_clean)

    # Multi-line: every line must be found
    for l in lines:
        piece = _cleanup_piece(l)
        if not piece:
            continue
        if not ((piece in ctx_raw) or (piece in ctx_clean)):
            return False
    return True

# ---- General “no-hallucination” guards for metadata-type questions ----
def _is_author_q(q: str) -> bool:
    ql = (q or "").lower()
    return ("author" in ql) or ("written by" in ql) or ("prepared by" in ql) or ("created by" in ql) or \
           ("الكاتب" in q) or ("تأليف" in q) or ("إعداد" in q)

def _is_date_q(q: str) -> bool:
    ql = (q or "").lower()
    return ("date" in ql) or ("issued" in ql) or ("published" in ql) or ("version" in ql) or \
           ("تاريخ" in q) or ("إصدار" in q) or ("اصدار" in q)

def _ctx_has_cue(context: str, cues: list[str]) -> bool:
    c = (context or "").lower()
    return any(cue.lower() in c for cue in cues)

def sys_prompt(lang: str, idk: str) -> str:
    # IMPORTANT: easiest for small model (no JSON)
    if lang == "ar":
        return (
            "أنت مساعد ذكي.\n"
            "ممنوع تمامًا التخمين أو الاختراع أو الافتراض.\n"
            "الإجابة لازم تكون مقتبسة حرفيًا (copy-paste) من الـContext.\n"
            "ممنوع إعادة صياغة أو ترجمة أو إضافة علامات ترقيم جديدة.\n"
            f"لو الإجابة غير موجودة حرفيًا داخل الـContext اكتب بالضبط: \"{idk}\".\n"
            "اخرج بالإجابة فقط بدون أي شرح إضافي.\n"
        )
    return (
        "You are a helpful assistant.\n"
        "You must NOT guess, invent, or assume.\n"
        "Your answer MUST be copied verbatim from the Context (exact quote).\n"
        "Do NOT paraphrase, translate, or add new punctuation.\n"
        f"If the answer is not present verbatim in the Context, reply exactly: \"{idk}\".\n"
        "Output the answer only, nothing else.\n"
    )

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope.get("user")
        if not user or user.is_anonymous:
            await self.close(code=4401)
            return
        await self.accept()

    async def receive(self, text_data=None, bytes_data=None):
        user = self.scope["user"]

        try:
            data = json.loads(text_data or "{}")
        except Exception:
            data = {}

        query = (data.get("query") or "").strip()
        if not query:
            await self.send(text_data=json.dumps({
                "type": "error",
                "error": {"code": "missing_query", "message": "Missing query"}
            }))
            return

        lang = detect_lang(query)
        IDK = "مش عارف." if lang == "ar" else "I don't know."

        # Retrieval (cosine similarity)
        context, best_sim, second_sim = await sync_to_async(retrieve_context)(user.id, query)

        MIN_SIM = float(os.getenv("RAG_MIN_SIM", "0.10"))
        if (not context) or (best_sim is None) or (best_sim < MIN_SIM):
            await self.send(text_data=json.dumps({"type": "start"}))
            await self.send(text_data=json.dumps({"type": "token", "token": IDK, "value": IDK}))
            await self.send(text_data=json.dumps({"type": "done"}))
            return

        # Guards: if asking author/date but context has no cues => IDK immediately (prevents "Madaar Solutions" author)
        if _is_author_q(query) and not _ctx_has_cue(context, ["author", "written by", "prepared by", "created by", "الكاتب", "تأليف", "إعداد"]):
            await self.send(text_data=json.dumps({"type": "start"}))
            await self.send(text_data=json.dumps({"type": "token", "token": IDK, "value": IDK}))
            await self.send(text_data=json.dumps({"type": "done"}))
            return

        if _is_date_q(query) and not _ctx_has_cue(context, ["date", "issued", "published", "version", "تاريخ", "إصدار", "اصدار"]):
            await self.send(text_data=json.dumps({"type": "start"}))
            await self.send(text_data=json.dumps({"type": "token", "token": IDK, "value": IDK}))
            await self.send(text_data=json.dumps({"type": "done"}))
            return

        prompt = (
            f"{sys_prompt(lang, IDK)}\n"
            f"Context:\n{context}\n\n"
            f"Question:\n{query}\n"
        )

        # Non-stream from model, then server streams safely after validation
        final = IDK
        try:
            raw = await sync_to_async(chat_complete)(prompt)
            raw = (raw or "").strip()

            # model sometimes returns IDK with extra punctuation like "I don't know."
            if raw in ("مش عارف.", "I don't know."):
                final = raw
            else:
                final = raw if _answer_supported(raw, context) else IDK

        except Exception:
            logger.exception("chat_complete_failed")
            final = IDK

        await self.send(text_data=json.dumps({"type": "start"}))

        chunk_size = int(os.getenv("WS_STREAM_CHUNK", "24"))
        for i in range(0, len(final), chunk_size):
            part = final[i:i + chunk_size]
            await self.send(text_data=json.dumps({"type": "token", "token": part, "value": part}))
            await asyncio.sleep(0)

        await self.send(text_data=json.dumps({"type": "done"}))
