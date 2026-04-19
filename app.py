from flask import Flask, request, jsonify, render_template, Response, stream_with_context
from dotenv import load_dotenv
import requests
import os
import json
import threading
import chromadb
from chromadb.utils import embedding_functions
from memory.manager import load_user_memory, format_memory_for_prompt, extract_and_update_memory

load_dotenv()

app = Flask(__name__)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")
CHROMADB_HOST = os.getenv("CHROMADB_HOST", "chromadb")
SEARXNG_URL = os.getenv("SEARXNG_URL", "http://searxng:8080")
DEFAULT_USER = os.getenv("DEFAULT_USER", "default")

ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)


def search_web(query, n_results=3):
    try:
        resp = requests.get(
            f"{SEARXNG_URL}/search",
            params={"q": query, "format": "json", "language": "fr"},
            timeout=10,
        )
        results = resp.json().get("results", [])[:n_results]
        return [f"{r['title']} : {r.get('content', '')}" for r in results]
    except Exception as e:
        print(f"Erreur SearXNG : {e}")
        return []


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


def build_system_prompt(user_message, username):
    memory = load_user_memory(username)
    docs, sources = search_documents(user_message)

    system_prompt = (
        "Tu es Jarvis, un assistant IA local et souverain. "
        "Tu réponds en français, de façon claire et concise."
    )

    memory_str = format_memory_for_prompt(memory)
    if memory_str:
        system_prompt += f"\n\n{memory_str}"

    if docs:
        context = "\n\n".join(docs)
        system_prompt += (
            f"\n\nContexte extrait des documents de l'utilisateur "
            f"(utilise ces informations en priorité) :\n{context}"
        )

    # Recherche web si peu de résultats dans les documents
    if len(docs) < 2:
        web_results = search_web(user_message)
        if web_results:
            web_context = "\n\n".join(web_results)
            system_prompt += f"\n\nRésultats de recherche web :\n{web_context}"

    contradictions = {k: v for k, v in memory.items() if "[À VÉRIFIER]" in v}
    if contradictions:
        subjects = ", ".join(contradictions.keys())
        system_prompt += (
            f"\n\nATTENTION : contradictions détectées sur : {subjects}. "
            f"Signale-le à l'utilisateur si pertinent."
        )

    return system_prompt, memory, sources


# ─── Proxy Ollama pour Open WebUI ────────────────────────────────────────────

@app.route("/api/chat", methods=["POST"])
def proxy_chat():
    data = request.json
    messages = data.get("messages", [])
    stream = data.get("stream", True)
    username = DEFAULT_USER

    # Extraire le dernier message utilisateur
    user_message = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            user_message = m.get("content", "")
            break

    system_prompt, memory, _ = build_system_prompt(user_message, username)

    # Injecter notre system prompt en tête des messages
    enriched_messages = [{"role": "system", "content": system_prompt}]
    for m in messages:
        if m.get("role") != "system":
            enriched_messages.append(m)

    payload = {**data, "messages": enriched_messages}

    if stream:
        def generate():
            full_response = ""
            with requests.post(
                f"{OLLAMA_URL}/api/chat",
                json=payload,
                stream=True,
                timeout=120,
            ) as r:
                for line in r.iter_lines():
                    if line:
                        yield line + b"\n"
                        try:
                            chunk = json.loads(line)
                            full_response += chunk.get("message", {}).get("content", "")
                        except Exception:
                            pass
            # Mise à jour mémoire en arrière-plan
            threading.Thread(
                target=extract_and_update_memory,
                args=(username, user_message, full_response, memory),
                daemon=True,
            ).start()

        return Response(stream_with_context(generate()), content_type="application/x-ndjson")
    else:
        resp = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=120)
        answer = resp.json().get("message", {}).get("content", "")
        threading.Thread(
            target=extract_and_update_memory,
            args=(username, user_message, answer, memory),
            daemon=True,
        ).start()
        return jsonify(resp.json())


@app.route("/api/tags", methods=["GET"])
def proxy_tags():
    resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
    return jsonify(resp.json())


@app.route("/api/version", methods=["GET"])
def proxy_version():
    resp = requests.get(f"{OLLAMA_URL}/api/version", timeout=10)
    return jsonify(resp.json())


# ─── API Flask classique ──────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message")
    username = data.get("username", DEFAULT_USER)
    if not user_message:
        return jsonify({"error": "Aucun message fourni"}), 400

    system_prompt, memory, sources = build_system_prompt(user_message, username)
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "stream": False,
            },
            timeout=120,
        )
        answer = response.json()["message"]["content"].strip()
        threading.Thread(
            target=extract_and_update_memory,
            args=(username, user_message, answer, memory),
            daemon=True,
        ).start()
        return jsonify({"response": answer, "sources": sources})
    except Exception as e:
        return jsonify({"response": f"Erreur : {e}", "sources": []})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
