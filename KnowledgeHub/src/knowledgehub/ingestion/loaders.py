from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader


def load_document(file_path: Path):

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = file_path.suffix.lower()

    if extension == ".pdf":
        loader = PyPDFLoader(str(file_path))

    elif extension == ".txt":
        loader = TextLoader(str(file_path), encoding="utf-8")

    else:
        raise ValueError(f"Unsupported file format: {extension}")

    documents = loader.load()

    return documents