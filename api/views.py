import logging
import shutil
from pathlib import Path

import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated

from .utils import ok, err
from .services.pdf_extract import extract_text_from_pdf
from .services.chunking import chunk_text
from .services.vector_store import build_and_save_index


logger = logging.getLogger(__name__)

class PdfUploadView(APIView):
    """
    POST /api/v1/pdf/upload/
    Form-data: file=<pdf>
    Auth: Bearer <access>
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded = request.FILES.get("file")
        if not uploaded:
            return err("MISSING_FILE", "PDF file is required", status=400)

        filename = (uploaded.name or "").lower()
        if not filename.endswith(".pdf"):
            return err("INVALID_FILE", "Only PDF files are allowed", status=400)

        try:
            text = extract_text_from_pdf(uploaded)
        except Exception as e:
            logger.exception("PDF parse failed")
            return err("PDF_PARSE_FAILED", "Failed to read PDF", status=400, reason=str(e))

        if not text or len(text.strip()) < 20:
            return err("EMPTY_PDF", "PDF has no extractable text", status=400)

        chunks = chunk_text(text)
        if not chunks:
            return err("EMPTY_TEXT", "No text chunks produced", status=400)

        # Save per-user index (MVP): overwrite previous
        user_dir: Path = settings.RAG_DATA_DIR / f"user_{request.user.id}"
        if user_dir.exists():
            shutil.rmtree(user_dir, ignore_errors=True)

        try:
            info = build_and_save_index(user_dir, chunks)
        except requests.exceptions.RequestException as e:
            logger.exception("Ollama unavailable / embed request failed")
            return err(
                "OLLAMA_UNAVAILABLE",
                "Ollama embeddings service not reachable",
                status=503,
                reason=str(e),
            )
        except Exception as e:
            logger.exception("Index build failed")
            return err("INDEXING_FAILED", "Failed to build vector index", status=500, reason=str(e))

        logger.info("Indexed PDF for user_id=%s chunks=%s", request.user.id, info["count"])
        return ok({"ok": True, "chunks_indexed": info["count"]}, status=200)
