import csv
import json
import logging

from pathlib import Path
from datetime import datetime, timezone

import pymupdf


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

DOCUMENTS_DIR = BASE_DIR / "data" / "documents"
CATALOGUE_PATH = DOCUMENTS_DIR / "source_catalogue.csv"

OUTPUT_DIR = BASE_DIR / "data" / "processed" / "extracted"
REPORT_PATH = BASE_DIR / "data" / "processed" / "processing_report.json"

LOW_TEXT_THRESHOLD = 50


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# LOAD SOURCE CATALOGUE
# --------------------------------------------------

def load_catalogue():
    """Load document metadata from the CSV catalogue."""

    if not CATALOGUE_PATH.exists():
        raise FileNotFoundError(
            f"Catalogue not found: {CATALOGUE_PATH}"
        )

    catalogue = {}

    with open(
        CATALOGUE_PATH,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "doc_id",
            "filename",
            "title",
            "authors",
            "year",
            "category",
            "audience",
            "ba_relevance",
            "source_url",
            "license",
            "reuse_status",
            "indexing_decision",
            "notes"
        }

        available_columns = set(reader.fieldnames or [])

        missing_columns = required_columns - available_columns

        if missing_columns:
            raise ValueError(
                f"Missing catalogue columns: {missing_columns}"
            )

        for row in reader:

            filename = row["filename"].strip()

            if not filename:
                continue

            if filename in catalogue:
                raise ValueError(
                    f"Duplicate filename in catalogue: {filename}"
                )

            catalogue[filename] = row

    return catalogue


# --------------------------------------------------
# EXTRACT TEXT FROM ONE PDF
# --------------------------------------------------

def extract_pdf(pdf_path, metadata):
    """Extract text page by page from a PDF."""

    document_result = {
        "document_id": metadata["doc_id"],
        "document_filename": pdf_path.name,
        "document_title": metadata["title"],
        "source_url": metadata["source_url"],
        "authors": metadata["authors"],
        "year": metadata["year"],
        "category": metadata["category"],
        "audience": metadata["audience"],
        "ba_relevance": metadata["ba_relevance"],
        "license": metadata["license"],
        "reuse_status": metadata["reuse_status"],
        "indexing_decision": metadata["indexing_decision"],
        "notes": metadata["notes"],
        "total_pages": 0,
        "total_characters": 0,
        "pages": []
    }

    with pymupdf.open(pdf_path) as pdf:

        document_result["total_pages"] = len(pdf)

        for page_number, page in enumerate(pdf, start=1):

            try:
                extracted_text = page.get_text("text").strip()

                character_count = len(extracted_text)

                if character_count == 0:
                    page_status = "EMPTY"

                elif character_count < LOW_TEXT_THRESHOLD:
                    page_status = "LOW_TEXT"

                else:
                    page_status = "OK"

                page_result = {
                    "chunk_source_id": (
                        f"{metadata['doc_id']}-PAGE-{page_number:04d}"
                    ),
                    "page_number": page_number,
                    "extracted_text": extracted_text,
                    "character_count": character_count,
                    "status": page_status
                }

                document_result["pages"].append(page_result)

                document_result["total_characters"] += character_count

            except Exception as error:

                logger.error(
                    "Page extraction failed: %s, page %s: %s",
                    pdf_path.name,
                    page_number,
                    error
                )

                document_result["pages"].append({
                    "chunk_source_id": (
                        f"{metadata['doc_id']}-PAGE-{page_number:04d}"
                    ),
                    "page_number": page_number,
                    "extracted_text": "",
                    "character_count": 0,
                    "status": "EXTRACTION_ERROR",
                    "error": str(error)
                })

    return document_result


# --------------------------------------------------
# PROCESS ALL PDF DOCUMENTS
# --------------------------------------------------

def process_documents():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    catalogue = load_catalogue()

    pdf_files = sorted(DOCUMENTS_DIR.glob("*.pdf"))

    report = {
        "processing_started_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_pdfs_found": len(pdf_files),
        "successfully_processed": 0,
        "failed_documents": 0,
        "total_pages": 0,
        "total_characters": 0,
        "documents": []
    }

    for pdf_path in pdf_files:

        logger.info("Processing: %s", pdf_path.name)

        metadata = catalogue.get(pdf_path.name)

        if metadata is None:

            logger.error(
                "No catalogue entry found for: %s",
                pdf_path.name
            )

            report["failed_documents"] += 1

            report["documents"].append({
                "filename": pdf_path.name,
                "status": "CATALOGUE_ENTRY_MISSING"
            })

            continue

        try:

            result = extract_pdf(pdf_path, metadata)

            output_path = (
                OUTPUT_DIR / f"{metadata['doc_id']}.json"
            )

            with open(
                output_path,
                "w",
                encoding="utf-8"
            ) as output_file:

                json.dump(
                    result,
                    output_file,
                    indent=4,
                    ensure_ascii=False
                )

            report["successfully_processed"] += 1
            report["total_pages"] += result["total_pages"]
            report["total_characters"] += result["total_characters"]

            empty_pages = sum(
                1 for page in result["pages"]
                if page["status"] == "EMPTY"
            )

            low_text_pages = sum(
                1 for page in result["pages"]
                if page["status"] == "LOW_TEXT"
            )

            error_pages = sum(
                1 for page in result["pages"]
                if page["status"] == "EXTRACTION_ERROR"
            )

            report["documents"].append({
                "document_id": metadata["doc_id"],
                "filename": pdf_path.name,
                "status": "SUCCESS",
                "output_file": output_path.name,
                "total_pages": result["total_pages"],
                "total_characters": result["total_characters"],
                "empty_pages": empty_pages,
                "low_text_pages": low_text_pages,
                "error_pages": error_pages
            })

            logger.info(
                "Completed: %s | Pages: %s | Characters: %s",
                pdf_path.name,
                result["total_pages"],
                result["total_characters"]
            )

        except Exception as error:

            logger.exception(
                "Document processing failed: %s",
                pdf_path.name
            )

            report["failed_documents"] += 1

            report["documents"].append({
                "document_id": metadata["doc_id"],
                "filename": pdf_path.name,
                "status": "FAILED",
                "error": str(error)
            })

    report["processing_completed_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    with open(
        REPORT_PATH,
        "w",
        encoding="utf-8"
    ) as report_file:

        json.dump(
            report,
            report_file,
            indent=4,
            ensure_ascii=False
        )

    logger.info("PDF processing finished.")
    logger.info("Successfully processed: %s", report["successfully_processed"])
    logger.info("Failed documents: %s", report["failed_documents"])
    logger.info("Total pages: %s", report["total_pages"])
    logger.info("Total characters: %s", report["total_characters"])
    logger.info("Report saved: %s", REPORT_PATH)


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    process_documents()