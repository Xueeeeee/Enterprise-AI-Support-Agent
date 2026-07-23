from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import chromadb
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

CHROMA_DB_PATH = os.getenv(
    'CHROMA_PERSIST_DIR',
    os.getenv('CHROMA_DB_PATH', 'data/chroma'),
)

COLLECTION_NAME = os.getenv(
    'CHROMA_COLLECTION',
    os.getenv('CHROMA_COLLECTION_NAME', 'enterprise_knowledge'),
)

EMBEDDING_MODEL_NAME = os.getenv('EMBEDDING_MODEL', 'all-MiniLM-L6-v2')

DEFAULT_TOP_K = int(os.getenv('TOP_K', 5))

KB_DOCS_PATH = Path(os.getenv('KB_DOCS_PATH', 'data/kb_docs'))


class KnowledgeBaseRetriever:
    '''Retrieve information from the knowledge base.'''

    def __init__(self) -> None:
        self.embedding_model: SentenceTransformer | None = None
        self.client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
        try:
            self.collection = self.client.get_collection(COLLECTION_NAME)
        except Exception as exc:
            raise RuntimeError(
                f"Collection '{COLLECTION_NAME}' not found at {CHROMA_DB_PATH}. "
                'Run: python -m src.rag.build_index'
            ) from exc

    def search_kb(
        self,
        query: str,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[dict[str, Any]]:
        '''Search the knowledge base for the most relevant chunks.'''

        if not query.strip():
            raise ValueError('Query cannot be empty')

        if self.embedding_model is None:
            self.embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)

        query_embedding = self.embedding_model.encode(
            query, normalize_embeddings=True
        )

        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=top_k,
            include=['documents', 'metadatas', 'distances'],
        )

        matches = []

        ids = results['ids'][0]
        documents = results['documents'][0]
        metadatas = results['metadatas'][0]
        distances = results['distances'][0]

        for chunk_id, document, metadata, distance in zip(
            ids, documents, metadatas, distances
        ):
            score = 1.0 - float(distance)
            matches.append(
                {
                    'doc_id': metadata['doc_id'],
                    'chunk_id': chunk_id,
                    'score': score,
                    'heading': metadata['heading'],
                    'text': document,
                    'title': metadata['title'],
                    'source': metadata['source'],
                }
            )

        return matches

    def get_kb_doc(self, doc_id: str) -> dict[str, str]:
        '''Return one complete knowledge-base document by its indexed doc ID.'''

        normalized_doc_id = doc_id.strip()
        if not normalized_doc_id:
            raise ValueError('Document ID cannot be empty')

        # Build the lookup from known KB files instead of turning user input into
        # a path. This keeps document retrieval inside the configured KB folder.
        documents = {
            file_path.stem.casefold(): file_path
            for file_path in KB_DOCS_PATH.glob('*.md')
            if file_path.is_file()
        }
        file_path = documents.get(normalized_doc_id.casefold())

        if file_path is None:
            raise KeyError(f"Knowledge base document not found: {doc_id}")

        content = file_path.read_text(encoding='utf-8')
        title = next(
            (
                line[2:].strip()
                for line in content.splitlines()
                if line.startswith('# ')
            ),
            file_path.stem,
        )

        return {
            'doc_id': file_path.stem,
            'title': title,
            'source': file_path.name,
            'content': content,
        }


if __name__ == '__main__':
    retriever = KnowledgeBaseRetriever()
    query = 'How can I fix VPN error 809?'
    search_results = retriever.search_kb(query, top_k=3)

    for rank, result in enumerate(search_results, start=1):
        print(f'\nMatch {rank}:')
        print(f"Chunk ID: {result['chunk_id']}")
        print(f"Document: {result['title']}")
        print(f"Section: {result['heading']}")
        print(f"Score: {result['score']:.4f}")
        print(f"Text: {result['text'][:500]}")
        print('-' * 50)
