import os
from pathlib import Path
import torch
from typing import List, Dict
import chromadb
from sentence_transformers import SentenceTransformer


class LocalVectorStore:
    def __init__(self, persist_dir: str | None = None, model_name: str = "intfloat/multilingual-e5-base"):
        if persist_dir is None:
            base_data = Path(os.getenv("LOCALAPPDATA", Path.home())) / "DocuMind" / "rag_index"
            base_data.mkdir(parents = True, exist_ok = True)
            persist_dir = str(base_data)
        
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(name="documind_docs")

        device = "cuda" if torch.cuda.is_available() else "cpu"
        self.embedder = SentenceTransformer(model_name, device=device)
        if device == "cuda":
            self.embedder.half()

    def get_indexed_hashes(self) -> set:
        """Devuelve los hashes SHA-256 de los archivos ya almacenados en ChromaDB."""
        existing = self.collection.get(include=["metadatas"])
        if not existing or not existing["metadatas"]:
            return set()
        return {meta.get("file_hash") for meta in existing["metadatas"] if meta.get("file_hash")}

    def get_indexed_files(self) -> List[str]:
        """Devuelve al lista ordenada y sin duplicados de archivos indexados."""
        existing = self.collection.get(include = ["metadatas"])
        if not existing or not existing["metadatas"]:
            return []

        files = {meta.get("source") for meta in existing["metadatas"] if meta.get("source")}
        return sorted(files)

    def index_documents(self, documents: List[Dict]) -> int:
        if not documents:
            return 0

        ids = [doc["id"] for doc in documents]
        texts = [f"passage: {doc['text']}" for doc in documents]
        metadatas = [doc["metadata"] for doc in documents]

        embeddings = self.embedder.encode(
            texts,
            batch_size=64,
            normalize_embeddings=True,
            show_progress_bar=True
        ).tolist()

        batch_limit = 2000
        for i in range(0, len(documents), batch_limit):
            self.collection.upsert(
                ids=ids[i:i + batch_limit],
                documents=[doc["text"] for doc in documents[i:i + batch_limit]],
                embeddings=embeddings[i:i + batch_limit],
                metadatas=metadatas[i:i + batch_limit]
            )
        return len(documents)

    def search(self, query: str, top_k: int = 8) -> List[Dict]:
        query_embedding = self.embedder.encode(
            [f"query: {query}"], normalize_embeddings=True
        ).tolist()

        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k
        )

        matches = []
        if results["documents"] and results["documents"][0]:
            for text, meta in zip(results["documents"][0], results["metadatas"][0]):
                matches.append({
                    "text": text,
                    "source": meta["source"],
                    "chunk": meta["chunk_index"]
                })
        return matches