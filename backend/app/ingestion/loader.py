import hashlib
from pathlib import Path
from typing import List, Dict
from pypdf import PdfReader

SUPPORTED_TEXT_EXTS = {
    ".ms", ".txt", ".py", ".cs", ".java", ".cpp", ".h",
    ".ts", ".tsx", ".js", ".json", ".yaml", ".yml", ".sql"
}

IGNORED_DIRS = {
    ".git", ".venv", "venv", "node-modules", "__pycache__",
    "bin", "obj", ".vs", ".rag_index", "chroma_db"
}

def compute_file_hash(file_path: Path) -> str:
    """Calcula el hash SHA-256 de un archivo para detectar cambios."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()

def extract_text(file_path: Path) -> str:
    """Extrae texto plano de los archivos de código, markdown, o PDF."""
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        reader = PdfReader(str(file_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if ext in SUPPORTED_TEXT_EXTS:
        return file_path.read_text(encoding="utf-8", errors="ignore")
    return ""

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 150) -> List[str]:
    """Divide el texto en bloques con solapamiento para preservar el contexto."""
    chunks = []
    start = 0
    text_length = len(text)
    while(start) < text_length:
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks

def load_directory(root_dir: str, existing_hashes: set = None) -> List[Dict]:
    """Recorre recursivamente un directorio y devuelve los chunks con sus metadatos."""
    root_path = Path(root_dir).resolve()
    existing_hashes = existing_hashes or set()
    documents = []

    for path in root_path.rglob("*"):
        if any(part in IGNORED_DIRS for part in path.parts) or not path.is_file():
            continue

        ext = path.suffix.lower()
        if ext not in SUPPORTED_TEXT_EXTS and ext != ".pdf":
            continue

        file_hash = compute_file_hash(path)
        if file_hash in existing_hashes:
            continue

        raw_text = extract_text(path).strip()
        if not raw_text:
            continue

        rel_path = str(path.relative_to(root_path))
        
        for idx, chunk in enumerate(chunk_text(raw_text)):
            documents.append({
                "id": f"{file_hash[:12]}_{idx}",
                "text": chunk,
                "metadata": {
                    "source": rel_path,
                    "chunk_index": idx,
                    "file_hash": file_hash
                }
            })

    return documents