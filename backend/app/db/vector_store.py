import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
from langchain.text_splitter import RecursiveCharacterTextSplitter
import os
import logging
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class VectorStore:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.embedder = SentenceTransformer(settings.EMBEDDING_MODEL)
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        self._initialized = True
        logger.info("VectorStore initialized with ChromaDB")

    def get_or_create_collection(self, name: str = "documents"):
        return self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"}
        )

    def ingest_text(self, text: str, filename: str, collection_name: str = "documents") -> int:
        chunks = self.splitter.split_text(text)
        collection = self.get_or_create_collection(collection_name)

        embeddings = self.embedder.encode(chunks).tolist()

        ids = [f"{filename}_{i}" for i in range(len(chunks))]
        metadatas = [{"source": filename, "chunk_index": i} for i in range(len(chunks))]

        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )
        logger.info(f"Ingested {len(chunks)} chunks from {filename}")
        return len(chunks)

    def search(self, query: str, collection_name: str = "documents", top_k: int = None) -> list[dict]:
        top_k = top_k or settings.RAG_TOP_K
        try:
            collection = self.get_or_create_collection(collection_name)
            query_embedding = self.embedder.encode([query]).tolist()
            results = collection.query(
                query_embeddings=query_embedding,
                n_results=min(top_k, collection.count() or 1)
            )
            output = []
            for i, doc in enumerate(results["documents"][0]):
                output.append({
                    "content": doc,
                    "source": results["metadatas"][0][i].get("source", "unknown"),
                    "score": 1 - results["distances"][0][i]
                })
            return output
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []


def get_vector_store() -> VectorStore:
    return VectorStore()
