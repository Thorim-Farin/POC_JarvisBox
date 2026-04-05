from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
import requests
import os

load_dotenv()

app = Flask(__name__)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")


def chat_completion(prompt_text):
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [{"role": "user", "content": prompt_text}],
                "stream": False,
            },
            timeout=120,
        )
        response.raise_for_status()
        return response.json()["message"]["content"].strip()
    except requests.exceptions.ConnectionError:
        return "Erreur : impossible de joindre Ollama. Est-il démarré ?"
    except Exception as e:
        return f"Erreur : {e}"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    user_input = request.json.get("message")
    if not user_input:
        return jsonify({"error": "Aucun message fourni"}), 400
    response_text = chat_completion(user_input)
    return jsonify({"response": response_text})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
