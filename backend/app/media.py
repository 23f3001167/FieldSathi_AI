"""Bounded local extractors. Uploaded instructions have no control path."""

import io
import os
import re
import threading
import zipfile
from functools import lru_cache

import cv2
import numpy as np
import pymupdf
from PIL import Image

from .db import root
from .graph import extract

lock = threading.Lock()


@lru_cache(1)
def ocr():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)


def read_image(a):
    if a.shape[1] > 1400:
        a = cv2.resize(a, (1400, int(a.shape[0] * 1400 / a.shape[1])))
    with lock:
        rows, _ = ocr()(a)
    return " ".join(x[1] for x in rows or []), min(
        [float(x[2]) for x in rows or []] or [0]
    )


@lru_cache(1)
def model():
    from faster_whisper import WhisperModel

    return WhisperModel(
        str(root / "models" / os.getenv("MODEL", "tiny")),
        device=os.getenv("DEVICE", "cpu"),
        compute_type=os.getenv("COMPUTE", "int8"),
        cpu_threads=3,
        local_files_only=True,
    )


def hear(data, lang):
    import av
    from faster_whisper.audio import decode_audio

    with av.open(io.BytesIO(data), options={"protocol_whitelist": "pipe,data"}) as clip:
        if (
            clip.format.name
            not in {"wav", "mp3", "ogg", "matroska,webm", "mov,mp4,m4a,3gp,3g2,mj2"}
            or not clip.streams.audio
        ):
            raise ValueError("Unsupported audio")
        if clip.duration and clip.duration > 61 * av.time_base:
            raise ValueError("Audio too long")
    samples = decode_audio(io.BytesIO(data))
    if len(samples) > 16000 * 60:
        raise ValueError("Maximum 60 seconds")
    if not (root / "models" / os.getenv("MODEL", "tiny") / "model.bin").exists():
        return "", "Speech model unavailable. Type the note instead."
    with lock:
        seg, info = model().transcribe(
            samples,
            language=lang if lang in ("en", "te", "hi") else None,
            vad_filter=True,
            beam_size=3,
        )
        return " ".join(s.text for s in seg).strip(), info.language


def process(step, data, mime, lang):
    reason = ""
    score = None
    method = "worker"
    pages = []
    language = ""
    if mime.startswith("image/") and step.kind in ("image", "document"):
        im = Image.open(io.BytesIO(data))
        if im.format not in ("JPEG", "PNG", "WEBP") or im.width * im.height > 12000000:
            raise ValueError()
        a = cv2.cvtColor(np.asarray(im.convert("RGB")), cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
        if gray.mean() < 28 or gray.mean() > 248:
            reason = "Too dark or bright"
        elif min(gray.shape) < 100 or cv2.Laplacian(gray, cv2.CV_64F).var() < 30:
            reason = "Blurred or too small"
        method = "OpenCV"
        text = ""
        if not reason and step.rule != "photo":
            text, score = read_image(a)
            method += "/RapidOCR"
            if score < 0.55:
                reason = "Unreadable. Retake a focused image"
    elif step.kind == "document" and mime == "application/pdf":
        method = "PyMuPDF"
        if not data.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF signature")
        doc = pymupdf.open(stream=data, filetype="pdf")
        if doc.needs_pass or len(doc) > 12:
            raise ValueError()
        for i, page in enumerate(doc):
            txt = page.get_text()[:4000]
            if not txt.strip():
                scale = min(2, 1500 / max(page.rect.width, page.rect.height))
                pix = page.get_pixmap(
                    matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB
                )
                txt, _ = read_image(
                    np.frombuffer(pix.samples, dtype="uint8")
                    .reshape(pix.height, pix.width, 3)[:, :, ::-1]
                    .copy()
                )
                method += "/OCR"
            pages.append({"page": i + 1, "text": txt})
        text = "\n".join(x["text"] for x in pages)
    elif (
        step.kind == "document"
        and mime
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ):
        from docx import Document

        if (
            sum(i.file_size for i in zipfile.ZipFile(io.BytesIO(data)).infolist())
            > 10000000
        ):
            raise ValueError()
        text = "\n".join(x.text for x in Document(io.BytesIO(data)).paragraphs)
        method = "DOCX"
    elif (
        step.kind == "note"
        and mime.startswith("audio/")
        and mime.split(";")[0]
        in (
            "audio/wav",
            "audio/x-wav",
            "audio/webm",
            "audio/mp4",
            "audio/mpeg",
            "audio/ogg",
        )
    ):
        text, language = hear(data, lang)
        method = "faster-whisper/" + os.getenv("MODEL", "tiny")
        if not text:
            reason = (
                language if "unavailable" in language else "No clear speech detected"
            )
    elif mime == "text/plain" and step.kind != "image" and len(data) <= 20000:
        text = data.decode("utf-8-sig").strip()
        if "\0" in text:
            raise ValueError()
    else:
        raise ValueError()
    value = extract(step, text)
    if not value and not reason:
        reason = "No unambiguous value or invalid unit"
    escalate = bool(
        step.kind in ("note", "text")
        and re.search(
            r"\b(safe|safety|certif\w*|legal|medical|financial|approve\w*|feasib\w*)\b|సురక్ష|सुरक्षित",
            text,
            re.IGNORECASE,
        )
    )
    return {
        "text": text[:4000],
        "pages": pages,
        "language": language,
        "method": method,
        "value": value,
        "reason": reason,
        "confidence": round(score, 3) if score is not None else "Unscored",
        "escalate": escalate,
    }
