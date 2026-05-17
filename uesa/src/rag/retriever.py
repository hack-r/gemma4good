"""
uESA RAG Retriever — FAISS-backed dual-index design.

Indexes:
  "shared"               — first aid, psychological support, general emergency guides.
                           Available to all populations and sub-agents.
  "{population}_specific" — country/population-specific documents (phone numbers,
                           local emergency procedures, local authority contacts).
                           Only queried when population matches.

RAG document layout on disk:
  data/rag_docs/
    shared/                          -> indexed into shared FAISS index
    population_specific/
      israel/                        -> indexed into israel_specific FAISS index
      iran/                          -> indexed into iran_specific FAISS index

Requires: faiss-cpu, sentence-transformers
"""

from pathlib import Path
from typing import Optional

RAG_DOCS_ROOT = Path("data/rag_docs")
SHARED_DIR = RAG_DOCS_ROOT / "shared"
POP_SPECIFIC_DIR = RAG_DOCS_ROOT / "population_specific"

CHUNK_SIZE = 800        # characters
CHUNK_OVERLAP = 120
EMBED_MODEL = "all-MiniLM-L6-v2"  # fast, 384-dim, multilingual-capable


class UESARetriever:
    """
    Retrieves relevant passages from the offline knowledge base using FAISS.

    Query strategy:
    - Always queries the 'shared' index.
    - Also queries the '{population}_specific' index when it exists.
    - Results are merged, deduplicated, and ranked by cosine similarity.
    - The model is informed that most content is in English; some may be in Hebrew or Farsi.
    """

    def __init__(self, population: str, top_k: int = 5):
        self.population = population
        self.top_k = top_k
        self._model = None
        self._shared_index = None
        self._shared_docs: list[str] = []
        self._pop_index = None
        self._pop_docs: list[str] = []

    # ── Lazy-loaded embedding model ───────────────────────────────────────────

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            print(f"  Loading embedding model '{EMBED_MODEL}'...")
            self._model = SentenceTransformer(EMBED_MODEL)
        return self._model

    # ── Build ─────────────────────────────────────────────────────────────────

    def build_if_needed(self):
        """Build FAISS indexes from documents in data/rag_docs/."""
        import numpy as np
        import faiss

        model = self._get_model()

        # Shared index
        shared_chunks = []
        if SHARED_DIR.exists():
            shared_chunks = self._load_directory(SHARED_DIR)

        if shared_chunks:
            print(f"Building shared RAG index ({len(shared_chunks)} chunks)...")
            vecs = model.encode(
                shared_chunks, show_progress_bar=False, normalize_embeddings=True
            )
            vecs = np.array(vecs, dtype="float32")
            dim = vecs.shape[1]
            self._shared_index = faiss.IndexFlatIP(dim)
            self._shared_index.add(vecs)
            self._shared_docs = shared_chunks
            print(f"  Indexed {len(shared_chunks)} chunks into 'shared'.")
        else:
            print("Shared collection: 0 chunks (no readable documents found).")

        # Population-specific index
        pop_dir = POP_SPECIFIC_DIR / self.population
        pop_chunks = []
        if pop_dir.exists():
            pop_chunks = self._load_directory(pop_dir)

        col_name = f"{self.population}_specific"
        if pop_chunks:
            print(f"Building '{col_name}' RAG index ({len(pop_chunks)} chunks)...")
            vecs = model.encode(
                pop_chunks, show_progress_bar=False, normalize_embeddings=True
            )
            vecs = np.array(vecs, dtype="float32")
            dim = vecs.shape[1]
            self._pop_index = faiss.IndexFlatIP(dim)
            self._pop_index.add(vecs)
            self._pop_docs = pop_chunks
            print(f"  Indexed {len(pop_chunks)} chunks into '{col_name}'.")
        else:
            print(f"Population collection '{col_name}': 0 chunks.")

    # ── Query ─────────────────────────────────────────────────────────────────

    def query(self, query_text: str) -> str:
        """Return the top-k most relevant passages for the query."""
        if self._model is None:
            return "RAG index not built — run build_if_needed() first."

        import numpy as np

        model = self._get_model()
        q_vec = model.encode([query_text], normalize_embeddings=True)
        q_vec = np.array(q_vec, dtype="float32")

        results: list[tuple[float, str]] = []

        if self._shared_index is not None and self._shared_index.ntotal > 0:
            k = min(self.top_k, self._shared_index.ntotal)
            scores, idxs = self._shared_index.search(q_vec, k)
            for score, idx in zip(scores[0], idxs[0]):
                if idx >= 0:
                    results.append((float(score), self._shared_docs[int(idx)]))

        if self._pop_index is not None and self._pop_index.ntotal > 0:
            k = min(self.top_k, self._pop_index.ntotal)
            scores, idxs = self._pop_index.search(q_vec, k)
            for score, idx in zip(scores[0], idxs[0]):
                if idx >= 0:
                    results.append((float(score), self._pop_docs[int(idx)]))

        if not results:
            return "No relevant information found in the knowledge base."

        # Rank by score, deduplicate, return top_k
        results.sort(key=lambda x: -x[0])
        seen: set[str] = set()
        deduped: list[str] = []
        for _, text in results:
            if text not in seen:
                seen.add(text)
                deduped.append(text)
            if len(deduped) >= self.top_k:
                break

        return "\n\n---\n\n".join(deduped)

    # ── Document loading ──────────────────────────────────────────────────────

    def _load_directory(self, directory: Path) -> list[str]:
        chunks: list[str] = []
        for path in sorted(directory.rglob("*")):
            if path.suffix.lower() == ".pdf":
                text = self._extract_pdf(path)
            elif path.suffix.lower() in (".txt", ".md"):
                text = path.read_text(errors="replace")
            elif path.suffix.lower() in (".html", ".htm"):
                text = self._extract_html(path)
            else:
                continue
            new_chunks = self._chunk(text)
            if new_chunks:
                chunks.extend(new_chunks)
                print(f"    {path.name}: {len(new_chunks)} chunks")
        return chunks

    @staticmethod
    def _extract_pdf(path: Path) -> str:
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            return "\n".join(p.extract_text() or "" for p in reader.pages)
        except Exception as e:
            print(f"  Warning: could not read {path.name}: {e}")
            return ""

    @staticmethod
    def _extract_html(path: Path) -> str:
        try:
            from html.parser import HTMLParser

            class _Stripper(HTMLParser):
                def __init__(self):
                    super().__init__()
                    self.parts: list[str] = []

                def handle_data(self, data: str) -> None:
                    self.parts.append(data)

            s = _Stripper()
            s.feed(path.read_text(errors="replace"))
            return " ".join(s.parts)
        except Exception as e:
            print(f"  Warning: could not read {path.name}: {e}")
            return ""

    @staticmethod
    def _chunk(text: str) -> list[str]:
        """Sentence-aware chunking with overlap."""
        import re

        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            return []

        # Split on sentence boundaries
        sentences = re.split(
            r"(?<=[.!?])\s+(?=[A-Z\u05D0-\u05EA\u0600-\u06FF])", text
        )
        chunks: list[str] = []
        buf: list[str] = []
        buf_len = 0

        for sent in sentences:
            slen = len(sent)
            if buf_len + slen > CHUNK_SIZE and buf:
                chunks.append(" ".join(buf))
                # Keep overlap from end of buffer
                overlap: list[str] = []
                ol = 0
                for s in reversed(buf):
                    if ol + len(s) > CHUNK_OVERLAP:
                        break
                    overlap.insert(0, s)
                    ol += len(s)
                buf, buf_len = overlap, ol
            buf.append(sent)
            buf_len += slen

        if buf:
            chunks.append(" ".join(buf))

        # Filter out tiny chunks (likely noise)
        return [c for c in chunks if len(c) > 50]
