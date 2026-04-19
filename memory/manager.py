import os
import json
import requests

MEMORY_DIR = os.getenv("MEMORY_DIR", "/app/memory/users")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")


def load_user_memory(username):
    user_dir = os.path.join(MEMORY_DIR, username)
    if not os.path.exists(user_dir):
        return {}
    memory = {}
    for fname in os.listdir(user_dir):
        if fname.endswith(".txt"):
            subject = fname[:-4]
            with open(os.path.join(user_dir, fname), "r", encoding="utf-8") as f:
                memory[subject] = f.read()
    return memory


def save_memory_file(username, subject, content):
    user_dir = os.path.join(MEMORY_DIR, username)
    os.makedirs(user_dir, exist_ok=True)
    path = os.path.join(user_dir, f"{subject}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def format_memory_for_prompt(memory):
    if not memory:
        return ""
    lines = ["Mémoire des conversations précédentes avec cet utilisateur :"]
    for subject, content in memory.items():
        lines.append(f"\n[{subject.upper()}]\n{content}")
    return "\n".join(lines)


def extract_and_update_memory(username, user_message, assistant_response, existing_memory):
    existing_str = json.dumps(existing_memory, ensure_ascii=False) if existing_memory else "{}"

    prompt = f"""Tu es un système de mémoire personnelle. Analyse ce que L'UTILISATEUR dit sur LUI-MÊME uniquement.

Message de l'utilisateur : {user_message}

Mémoire existante (JSON) :
{existing_str}

Règles STRICTES :
- Retiens UNIQUEMENT ce que l'utilisateur dit sur lui-même (son prénom, métier, famille, projets, préférences personnelles...)
- IGNORE complètement les informations sur des tiers (Jean Dupont, etc.) ou les documents
- IGNORE les questions sans info personnelle
- Si une info contredit la mémoire existante, préfixe avec [CONTRADICTION]
- Si rien d'important sur l'utilisateur, retourne {{}}

Exemples valides :
- "Je m'appelle Duren" → {{"identite": "Prénom : Duren"}}
- "Je suis data scientist" → {{"travail": "Métier : data scientist"}}
- "Combien a gagné Jean Dupont ?" → {{}}

Réponds UNIQUEMENT avec un JSON valide :
{{"sujet": "info..."}}"""

    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
            },
            timeout=60,
        )
        response.raise_for_status()
        raw = response.json()["message"]["content"].strip()

        # Extraire le JSON de la réponse
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start == -1 or end == 0:
            return

        extracted = json.loads(raw[start:end])
        if not extracted:
            return

        for subject, new_info in extracted.items():
            subject_clean = subject.lower().replace(" ", "_")
            existing = existing_memory.get(subject_clean, "")

            if "[CONTRADICTION]" in new_info:
                # On garde les deux versions pour l'instant, le LLM signalera à l'utilisateur
                updated = f"{existing}\n\n[À VÉRIFIER] {new_info}".strip()
            elif existing:
                updated = f"{existing}\n- {new_info}".strip()
            else:
                updated = new_info

            save_memory_file(username, subject_clean, updated)

    except Exception as e:
        print(f"Erreur extraction mémoire : {e}")
