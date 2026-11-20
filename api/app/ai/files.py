"""Turn an uploaded file into plain text (or images for vision models)."""
import base64
import io

import docx
import pymupdf


def file_to_text(data: bytes, filename: str) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            return "\n".join(f"[page {i + 1}]\n{page.get_text()}" for i, page in enumerate(pdf))
    if name.endswith(".docx"):
        d = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in d.paragraphs)
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    raise ValueError("Unsupported file type: " + filename)


def file_to_images(data: bytes, filename: str) -> list[str]:
    """For vision models: returns base64 data URLs (max 3 pages)."""
    name = filename.lower()
    if name.endswith((".jpg", ".jpeg", ".png")):
        mime = "image/png" if name.endswith(".png") else "image/jpeg"
        return [f"data:{mime};base64," + base64.b64encode(data).decode()]
    if name.endswith(".pdf"):
        out = []
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            for page in list(pdf)[:3]:
                png = page.get_pixmap(dpi=150).tobytes("png")
                out.append("data:image/png;base64," + base64.b64encode(png).decode())
        return out
    raise ValueError("Unsupported image type: " + filename)