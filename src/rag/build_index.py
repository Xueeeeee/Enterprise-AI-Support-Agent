from __future__ import annotations

import os
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from src.rag.chunker import load_and_chunk_directory

load_dotenv()

KB_DOCS_PATH = Path(os.getenv('KB_DOCS_PATH', 'data/kb_docs'))

CHROMA_DB_PATH = Path(
    os.getenv('CHROMA_PERSIST_DIR', os.getenv('CHROMA_DB_PATH', 'data/chroma'))
)

COLLECTION_NAME = os.getenv(
    'CHROMA_COLLECTION',
    os.getenv('CHROMA_COLLECTION_NAME', 'enterprise_knowledge'),
)

EMBEDDING_MODEL_NAME = os.getenv('EMBEDDING_MODEL', 'all-MiniLM-L6-v2')


def build_index(reset: bool = True) -> None:
    '''Build the RAG index.'''

    chunks = load_and_chunk_directory(KB_DOCS_PATH)
    print(f"Loaded {len(chunks)} chunks from {KB_DOCS_PATH}")

    if not chunks:
        print('No chunks to index.')
        return

    documents = [chunk.text for chunk in chunks]

    print(f'Loading embedding model: {EMBEDDING_MODEL_NAME}')
    embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)

    embeddings = embedding_model.encode(
        documents, normalize_embeddings=True, show_progress_bar=True
    )

    CHROMA_DB_PATH.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DB_PATH))

    if reset:
        try:
            client.delete_collection(name=COLLECTION_NAME)
            print(f"Deleted existing collection: {COLLECTION_NAME}")
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "description": "Internal IT Knowledge Base Chunks",
            'hnsw:space': "cosine"
        }
    )

    collection.upsert(
        ids = [chunk.chunk_id for chunk in chunks],
        documents = documents,
        embeddings = embeddings.tolist(),
        metadatas = [
            {
                "doc_id": chunk.doc_id,
                "title": chunk.title,
                "heading": chunk.heading,
                "source": chunk.source,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ],
    )

    print(f'Indexed {collection.count()} chunks')
    print(f'Chroma database saved to: {CHROMA_DB_PATH}')

if __name__ == '__main__':
    build_index()