import time
import os
import json
import io
import hashlib
import chromadb
from chromadb.utils import embedding_functions
from pypdf import PdfReader
from docx import Document

NEXTCLOUD_USER = os.getenv("NEXTCLOUD_USER", "admin")
NEXTCLOUD_FILES_PATH = f"/nextcloud/data/{NEXTCLOUD_USER}/files"
CHROMADB_HOST = os.getenv("CHROMADB_HOST", "chromadb")
PROCESSED_FILE = "/data/processed.json"

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".docx", ".doc", ".md"}

ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)


def get_collection():
    chroma = chromadb.HttpClient(host=CHROMADB_HOST, port=8000)
    return chroma.get_or_create_collection("documents")


def load_processed():
    if os.path.exists(PROCESSED_FILE):
        with open(PROCESSED_FILE) as f:
            return set(json.load(f))
    return set()


def save_processed(processed):
    os.makedirs(os.path.dirname(PROCESSED_FILE), exist_ok=True)
    with open(PROCESSED_FILE, "w") as f:
        json.dump(list(processed), f)


def file_hash(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def list_files():
    files = []
    if not os.path.exists(NEXTCLOUD_FILES_PATH):
        print(f"Dossier introuvable : {NEXTCLOUD_FILES_PATH}")
        return files
    for root, _, filenames in os.walk(NEXTCLOUD_FILES_PATH):
        for fname in filenames:
            ext = os.path.splitext(fname)[1].lower()
            if ext in SUPPORTED_EXTENSIONS:
                files.append(os.path.join(root, fname))
    return files


def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".pdf":
            reader = PdfReader(path)
            return "\n".join(
                page.extract_text() for page in reader.pages if page.extract_text()
            )
        elif ext in (".docx", ".doc"):
            doc = Document(path)
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        elif ext in (".txt", ".md"):
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
    except Exception as e:
        print(f"Erreur extraction {path} : {e}")
    return None


def chunk_text(text, chunk_size=500, overlap=50):
    words = text.split()
    step = chunk_size - overlap
    chunks = []
    for i in range(0, len(words), step):
        chunk = " ".join(words[i : i + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
    return chunks


def ingest(collection, processed):
    files = list_files()
    print(f"{len(files)} fichiers trouvés dans Nextcloud")

    for path in files:
        file_key = f"{path}_{file_hash(path)}"
        if file_key in processed:
            continue
        try:
            text = extract_text(path)
            if not text or len(text.strip()) < 20:
                continue
            chunks = chunk_text(text)
            ids = [f"{path}_{i}" for i in range(len(chunks))]
            embeddings = ef(chunks)
            collection.upsert(
                documents=chunks,
                embeddings=embeddings,
                ids=ids,
                metadatas=[{"source": path}] * len(chunks),
            )
            processed.add(file_key)
            print(f"Indexé : {os.path.basename(path)} ({len(chunks)} chunks)")
        except Exception as e:
            print(f"Erreur {path} : {e}")

    return processed


if __name__ == "__main__":
    print("=== Service d'ingestion démarré ===")
    print(f"Dossier Nextcloud : {NEXTCLOUD_FILES_PATH}")
    print(f"ChromaDB          : {CHROMADB_HOST}:8000")

    collection = None
    while collection is None:
        try:
            print("Connexion à ChromaDB...")
            collection = get_collection()
            print("ChromaDB connecté.")
        except Exception as e:
            print(f"ChromaDB pas encore prêt : {e} — retry dans 5s")
            time.sleep(5)

    processed = load_processed()

    while True:
        try:
            processed = ingest(collection, processed)
            save_processed(processed)
        except Exception as e:
            print(f"Erreur cycle : {e}")
        print("Prochain cycle dans 60s...")
        time.sleep(60)
