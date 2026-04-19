from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
import requests
import os
import chromadb
from chromadb.utils import embedding_functions

load_dotenv()

app = Flask(__name__)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")
CHROMADB_HOST = os.getenv("CHROMADB_HOST", "chromadb")

ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)

def get_collection():
    chroma = chromadb.HttpClient(host=CHROMADB_HOST, port=8000)
    return chroma.get_or_create_collection("documents")


def search_documents(query, n_results=3):
    try:
        collection = get_collection()
        query_embedding = ef([query])
        results = collection.query(query_embeddings=query_embedding, n_results=n_results)
        docs = results["documents"][0] if results["documents"] else []
        sources = [m["source"] for m in results["metadatas"][0]] if results["metadatas"] else []
        return docs, sources
    except Exception as e:
        print(f"Erreur ChromaDB : {e}")
        return [], []


def chat_completion(prompt_text):
    docs, sources = search_documents(prompt_text)

    system_prompt = (
        "Tu es Jarvis, un assistant IA local et souverain. "
        "Tu réponds en français, de façon claire et concise."
    )
    if docs:
        context = "\n\n".join(docs)
        system_prompt += (
            f"\n\nContexte extrait des documents de l'utilisateur "
            f"(utilise ces informations en priorité) :\n{context}"
        )

    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt_text},
                ],
                "stream": False,
            },
            timeout=120,
        )
        response.raise_for_status()
        answer = response.json()["message"]["content"].strip()
        return answer, sources
    except requests.exceptions.ConnectionError:
        return "Erreur : impossible de joindre Ollama.", []
    except Exception as e:
        return f"Erreur : {e}", []


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    user_input = request.json.get("message")
    if not user_input:
        return jsonify({"error": "Aucun message fourni"}), 400
    answer, sources = chat_completion(user_input)
    return jsonify({"response": answer, "sources": sources})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
