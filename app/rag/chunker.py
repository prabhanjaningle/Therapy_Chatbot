import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_DIR = BASE_DIR / "data" / "processed" / "cleaned"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "chunks"
REPORT_PATH = BASE_DIR / "data" / "processed" / "chunking_report.json"

TARGET_CHUNK_SIZE = 1500
MAX_CHUNK_SIZE = 2000
CHUNK_OVERLAP = 200

HEADINGS = {
    "summary",
    "background",
    "methods",
    "findings",
    "interpretation",
    "funding",
    "copyright",
    "introduction",
    "discussion",
    "conclusion",
    "objectives",
    "results",
    "references",
    "acknowledgements",
    "acknowledgments",
    "randomisation",
    "outcomes",
    "statistical analysis",
}


def is_heading(line: str) -> tuple[bool, str]:
    """Identify a recognized heading and separate its content."""

    normalized = line.strip().rstrip(":")

    for heading in sorted(HEADINGS, key=len, reverse=True):
        if normalized.lower() == heading:
            return True, ""

        if normalized.lower().startswith(heading + " "):
            remainder = normalized[len(heading):].strip()
            return True, remainder

    return False, ""


def prepare_sections(text: str) -> list[str]:
    """Convert PDF lines into correctly ordered sections."""

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    sections = []
    current_lines = []
    pending_heading = ""

    for line in lines:
        heading_found, remainder = is_heading(line)

        if heading_found:

            if current_lines:
                sections.append(" ".join(current_lines))
                current_lines = []

            # Preserve the heading before its content.
            if pending_heading:
                current_lines.append(pending_heading)

            if remainder:
                current_lines.append(line)
                pending_heading = ""
            else:
                pending_heading = line

        else:
            if pending_heading:
                current_lines.append(pending_heading)
                pending_heading = ""

            current_lines.append(line)

    if pending_heading:
        current_lines.append(pending_heading)

    if current_lines:
        sections.append(" ".join(current_lines))

    return sections


def split_sentences(text: str) -> list[str]:
    """Split text at likely sentence boundaries."""

    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", text)
        if sentence.strip()
    ]


def split_oversized_sentence(sentence: str) -> list[str]:
    """Hard-split a sentence only when it exceeds the target size."""

    parts = []
    remaining = sentence.strip()

    while len(remaining) > TARGET_CHUNK_SIZE:

        split_at = remaining.rfind(" ", 0, TARGET_CHUNK_SIZE + 1)

        if split_at <= 0:
            split_at = TARGET_CHUNK_SIZE

        parts.append(remaining[:split_at].strip())
        remaining = remaining[split_at:].strip()

    if remaining:
        parts.append(remaining)

    return parts


def split_section(text: str) -> list[str]:
    """Split a section into chunks with controlled overlap."""

    sentences = split_sentences(text)

    chunks = []
    current = ""

    for sentence in sentences:

        if len(sentence) > TARGET_CHUNK_SIZE:

            if current:
                chunks.append(current)
                current = ""

            chunks.extend(split_oversized_sentence(sentence))
            continue

        candidate = f"{current} {sentence}".strip()

        if len(candidate) <= TARGET_CHUNK_SIZE:
            current = candidate

        else:
            if current:
                chunks.append(current)

            current = sentence

    if current:
        chunks.append(current)

    return chunks


def apply_overlap(chunks: list[str]) -> list[str]:
    """Add overlap from the previous original chunk."""

    if not chunks or CHUNK_OVERLAP <= 0:
        return chunks

    result = [chunks[0]]

    for i in range(1, len(chunks)):
        previous = chunks[i - 1]

        overlap = previous[-CHUNK_OVERLAP:]

        if len(previous) > CHUNK_OVERLAP:
            first_space = overlap.find(" ")
            if first_space != -1:
                overlap = overlap[first_space + 1:]

        combined = f"{overlap} {chunks[i]}".strip()

        if len(combined) > MAX_CHUNK_SIZE:
            raise ValueError(
                f"Chunk exceeds maximum size: {len(combined)}"
            )

        result.append(combined)

    return result

def create_chunks(text: str) -> list[str]:
    """Create page-aware and section-aware chunks with overlap."""

    if not text or not text.strip():
        return []

    sections = prepare_sections(text)

    final_chunks = []

    for section in sections:
        section_chunks = split_section(section)
        overlapped_chunks = apply_overlap(section_chunks)

        final_chunks.extend(overlapped_chunks)

    return final_chunks


def process_documents():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(INPUT_DIR.glob("*.json"))

    report = {
        "total_documents": len(files),
        "successful_documents": 0,
        "failed_documents": 0,
        "total_pages": 0,
        "empty_pages_skipped": 0,
        "total_chunks": 0,
        "oversized_chunks": 0,
        "errors": [],
        "documents": [],
    }

    for file_path in files:

        try:
            with file_path.open("r", encoding="utf-8") as file:
                document = json.load(file)

            document_chunks = []
            document_chunk_count = 0

            for page in document.get("pages", []):

                report["total_pages"] += 1

                page_text = page.get("cleaned_text", "")

                if not page_text.strip():
                    report["empty_pages_skipped"] += 1
                    continue

                page_chunks = create_chunks(page_text)

                for index, chunk_text in enumerate(page_chunks, 1):

                    chunk_id = (
                        f"{document['document_id']}"
                        f"-P{page['page_number']:04d}"
                        f"-C{index:04d}"
                    )

                    chunk = {
                        "chunk_id": chunk_id,
                        "page_reference_id": page.get("chunk_source_id"),
                        "document_id": document.get("document_id"),
                        "document_filename": document.get("document_filename"),
                        "document_title": document.get("document_title"),
                        "page_number": page.get("page_number"),
                        "chunk_index": index,
                        "chunk_text": chunk_text,
                        "chunk_char_count": len(chunk_text),
                        "source_url": document.get("source_url"),
                        "category": document.get("category"),
                        "authors": document.get("authors"),
                        "year": document.get("year"),
                        "audience": document.get("audience"),
                        "ba_relevance": document.get("ba_relevance"),
                        "license": document.get("license"),
                        "reuse_status": document.get("reuse_status"),
                        "indexing_decision": document.get("indexing_decision"),
                    }

                    document_chunks.append(chunk)

                    if len(chunk_text) > MAX_CHUNK_SIZE:
                        report["oversized_chunks"] += 1

                document_chunk_count += len(page_chunks)

            output_path = OUTPUT_DIR / file_path.name

            with output_path.open("w", encoding="utf-8") as file:
                json.dump(
                    document_chunks,
                    file,
                    ensure_ascii=False,
                    indent=2,
                )

            report["successful_documents"] += 1
            report["total_chunks"] += document_chunk_count

            report["documents"].append({
                "document_id": document.get("document_id"),
                "filename": file_path.name,
                "chunks": document_chunk_count,
                "status": "SUCCESS",
            })

            print(
                f"SUCCESS: {file_path.name} | "
                f"Chunks: {document_chunk_count}"
            )

        except Exception as error:

            report["failed_documents"] += 1

            report["errors"].append({
                "filename": file_path.name,
                "error": str(error),
            })

            print(f"FAILED: {file_path.name} | {error}")

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)

    print("\n========== CHUNKING SUMMARY ==========")
    print(f"Documents: {report['total_documents']}")
    print(f"Successful: {report['successful_documents']}")
    print(f"Failed: {report['failed_documents']}")
    print(f"Pages processed: {report['total_pages']}")
    print(f"Empty pages skipped: {report['empty_pages_skipped']}")
    print(f"Total chunks: {report['total_chunks']}")
    print(f"Oversized chunks: {report['oversized_chunks']}")
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    process_documents()