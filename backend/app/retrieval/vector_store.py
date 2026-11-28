from typing import List, Dict
import chromadb
from sentence_transformers import SentenceTransformer

class LocalVectorStore:
    def __init__(self, persist_dir: str = ".rag_index", model_name: str = "intfloat/multilingual-e5-base"):
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(name="documind_docs")
        self.embedder = SentenceTransformer(model_name)

    def index_documents(self, documents: List[Dict]) -> int:
        if not documents:
            return 0

        ids = [doc["id"] for doc in documents]
        texts = [f"passage: {doc['text']}" for doc in documents]
        metadatas = [doc["metadata"] for doc in documents]
        embeddings = self.embedder.encode(texts, normalize_embeddings=True).tolist()

        self.collection.upsert(
            ids = ids,
            documents = [doc["text"] for doc in documents],
            embeddings = embeddings,
            metadatas = metadatas
        )
        return len(documents)

    def search(self, query: str, top_k: int = 4) -> List[Dict]:
        query_embedding = self.embedder.encode(
            [f"query: {query}"], normalize_embeddings = True
        ).tolist()

        results = self.collection.query(
            query_embeddings = query_embedding,
            n_results = top_k
        )

        matches = []
        if results["documents"] and results["documents"][0]:
            for text, meta in zip(results["documents"][0], results["metadatas"][0]):
                matches.append({"text": text, "source": meta["source"], "chunk": meta["chunk_index"]})
        return matches

    def get_indexed_hashes(self) -> set:
        """Devuelve los hashes SHA-256de los archivos ya almacenados en ChromaDB."""
        existing = self.collection.get(include = ["metadatas"])
        if not existing or not existing["metadatas"]:
            return set()
        return {meta.get("file_hash") for meta in existing["metadatas"] if meta.get("file_hash")}