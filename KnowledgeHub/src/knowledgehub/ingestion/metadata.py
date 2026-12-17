import json
from pathlib import Path


def normalize_metadata(documents):

    metadata_file = Path("data/metadata/document_metadata.json")

    with open(metadata_file, "r", encoding="utf-8") as file:
        metadata_records = json.load(file)

    for document in documents:

        metadata = document.metadata.copy()

        source = metadata.get("source", "unknown")
        filename = Path(source).name

        metadata["source"] = str(source)
        metadata["source_id"] = filename

        if "page" in metadata:
            metadata["page"] = int(metadata["page"])

        # Find metadata belonging to this document
        matched_record = None

        for record in metadata_records:

            pdf_name = Path(record.get("file_pdf", "")).name
            txt_name = Path(record.get("file_txt_mirror", "")).name
            filename = filename.replace(" (1)", "")
            if filename == pdf_name or filename == txt_name:
                matched_record = record
                break

        if matched_record is None:
            raise ValueError(f"Metadata not found for {filename}")

        # Validate access level
        access_level = matched_record.get("access_level")

        allowed_levels = [
            "shared",
            "claims_officer",
            "claims_reviewer"
        ]

        if access_level not in allowed_levels:
            raise ValueError(f"Invalid access level for {filename}")

        # Attach metadata from JSON
        for key, value in matched_record.items():

            if value is not None:
                metadata[key] = value

        document.metadata = metadata

    return documents
