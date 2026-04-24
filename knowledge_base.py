"""
Base de conocimiento: carga PDFs/TXTs y permite búsqueda semántica simple.
Para producción se puede reemplazar por ChromaDB, Pinecone, etc.
"""

import os
import re
from pathlib import Path
import sys
sys.stdout.reconfigure(encoding='utf-8')

# Intentar importar PyPDF2 para PDFs
try:
    import PyPDF2
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("[KB] PyPDF2 no instalado. Solo se leerán archivos .txt y .md")


class KnowledgeBase:
    def __init__(self):
        self.documents: list[dict] = []  # [{filename, content, chunks}]
        self.chunks: list[str] = []       # Todos los fragmentos indexados

    def load_documents(self, folder: str):
        """Carga todos los PDFs y archivos de texto de una carpeta."""
        path = Path(folder)
        if not path.exists():
            print(f"[KB] Carpeta '{folder}' no encontrada. Creándola...")
            path.mkdir(parents=True)
            return

        files_loaded = 0
        for file in path.iterdir():
            if file.suffix.lower() == ".pdf" and PDF_SUPPORT:
                text = self._read_pdf(file)
                self._add_document(file.name, text)
                files_loaded += 1
            elif file.suffix.lower() in [".txt", ".md"]:
                text = file.read_text(encoding="utf-8", errors="ignore")
                self._add_document(file.name, text)
                files_loaded += 1

        print(f"[KB] {files_loaded} documentos cargados | {len(self.chunks)} fragmentos indexados")

    def _read_pdf(self, filepath: Path) -> str:
        """Extrae texto de un PDF."""
        text = ""
        try:
            with open(filepath, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text += page.extract_text() or ""
        except Exception as e:
            print(f"[KB] Error leyendo {filepath.name}: {e}")
        return text

    def _add_document(self, filename: str, content: str):
        """Divide el contenido en chunks y los indexa."""
        chunks = self._chunk_text(content)
        self.documents.append({
            "filename": filename,
            "content": content,
            "chunks": chunks
        })
        self.chunks.extend(chunks)
        print(f"[KB] '{filename}' -> {len(chunks)} fragmentos")

    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        """Divide texto en fragmentos con overlap para mejor contexto."""
        # Limpiar espacios múltiples
        text = re.sub(r'\s+', ' ', text).strip()
        if not text:
            return []

        words = text.split()
        chunks = []
        i = 0
        while i < len(words):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
            i += chunk_size - overlap

        return chunks

    def search(self, query: str, top_k: int = 3) -> str:
        """
        Búsqueda por relevancia de palabras clave.
        Para producción, reemplazar por embeddings + similitud coseno.
        """
        if not self.chunks:
            return ""

        query_words = set(query.lower().split())
        scored = []

        for chunk in self.chunks:
            chunk_words = set(chunk.lower().split())
            # Score simple: palabras en común
            score = len(query_words.intersection(chunk_words))
            if score > 0:
                scored.append((score, chunk))

        # Ordenar por relevancia y tomar los mejores
        scored.sort(key=lambda x: x[0], reverse=True)
        top_chunks = [chunk for _, chunk in scored[:top_k]]

        if not top_chunks:
            return ""

        return "\n---\n".join(top_chunks)

    def add_text(self, name: str, content: str):
        """Agrega texto dinámicamente (ej: desde una API o CMS)."""
        self._add_document(name, content)

    def get_stats(self) -> dict:
        return {
            "documents": len(self.documents),
            "chunks": len(self.chunks),
            "files": [d["filename"] for d in self.documents]
        }
