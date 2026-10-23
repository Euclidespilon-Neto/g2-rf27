from io import BytesIO
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile


WORD_NAMESPACE = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def extract_docx_text(content: bytes) -> str:
    try:
        with ZipFile(BytesIO(content)) as archive:
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                raise ValueError("O arquivo enviado não é um DOCX válido.")
            if archive.getinfo("word/document.xml").file_size > 20 * 1024 * 1024:
                raise ValueError("O conteúdo descompactado do DOCX excede o limite.")
            content_types = ElementTree.fromstring(
                archive.read("[Content_Types].xml")
            )
            document_type = next(
                (
                    item.attrib.get("ContentType")
                    for item in content_types
                    if item.attrib.get("PartName") == "/word/document.xml"
                ),
                None,
            )
            if document_type != (
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document.main+xml"
            ):
                raise ValueError("O arquivo enviado não é um DOCX válido.")
            document = ElementTree.fromstring(archive.read("word/document.xml"))
    except (BadZipFile, KeyError, ElementTree.ParseError) as error:
        raise ValueError("O arquivo enviado não é um DOCX válido.") from error

    paragraphs = []
    for paragraph in document.iter(f"{{{WORD_NAMESPACE}}}p"):
        parts = []
        for element in paragraph.iter():
            if element.tag == f"{{{WORD_NAMESPACE}}}t":
                parts.append(element.text or "")
            elif element.tag in {
                f"{{{WORD_NAMESPACE}}}tab",
                f"{{{WORD_NAMESPACE}}}br",
                f"{{{WORD_NAMESPACE}}}cr",
            }:
                parts.append(" ")
        text = "".join(parts).strip()
        if text:
            paragraphs.append(text)

    return "\n".join(paragraphs)


def chunk_text(text: str, max_chars: int = 1200, overlap: int = 150) -> list[str]:
    if max_chars < 1 or overlap < 0 or overlap >= max_chars:
        raise ValueError("Use max_chars > overlap >= 0.")

    text = " ".join(text.split())
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start:
                end = boundary

        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        if overlap:
            boundary = text.rfind(" ", start, end - overlap)
            if boundary > start:
                start = boundary + 1
            else:
                start = end
        else:
            start = end
        if start == end:
            while start < len(text) and text[start] != " ":
                start += 1
            start += 1

    return [chunk for chunk in chunks if chunk]
