import json
from pathlib import Path

from app.rag.text_cleaner import clean_text


BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_DIR = BASE_DIR / "data" / "processed" / "extracted"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "cleaned"

REPORT_PATH = BASE_DIR / "data" / "processed" / "cleaning_report.json"


def process_documents():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(INPUT_DIR.glob("*.json"))

    report = {
        "total_documents": len(files),
        "successful_documents": 0,
        "failed_documents": 0,
        "total_pages": 0,
        "total_original_characters": 0,
        "total_cleaned_characters": 0,
        "errors": [],
        "documents": [],
    }

    for file_path in files:
        try:
            with file_path.open("r", encoding="utf-8") as file:
                document = json.load(file)

            original_chars = 0
            cleaned_chars = 0

            for page in document.get("pages", []):
                original = page.get("extracted_text", "")
                cleaned = clean_text(original)

                page["cleaned_text"] = cleaned

                original_chars += len(original)
                cleaned_chars += len(cleaned)

            output_path = OUTPUT_DIR / file_path.name

            with output_path.open("w", encoding="utf-8") as file:
                json.dump(document, file, ensure_ascii=False, indent=2)

            page_count = len(document.get("pages", []))

            report["successful_documents"] += 1
            report["total_pages"] += page_count
            report["total_original_characters"] += original_chars
            report["total_cleaned_characters"] += cleaned_chars

            report["documents"].append({
                "filename": file_path.name,
                "pages": page_count,
                "original_characters": original_chars,
                "cleaned_characters": cleaned_chars,
                "status": "SUCCESS",
            })

            print(f"SUCCESS: {file_path.name} | Pages: {page_count}")

        except Exception as error:
            report["failed_documents"] += 1

            report["errors"].append({
                "filename": file_path.name,
                "error": str(error),
            })

            print(f"FAILED: {file_path.name} | {error}")

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)

    print("\n========== CLEANING SUMMARY ==========")
    print(f"Documents found: {report['total_documents']}")
    print(f"Successful: {report['successful_documents']}")
    print(f"Failed: {report['failed_documents']}")
    print(f"Total pages: {report['total_pages']}")
    print(f"Original characters: {report['total_original_characters']}")
    print(f"Cleaned characters: {report['total_cleaned_characters']}")
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    process_documents()