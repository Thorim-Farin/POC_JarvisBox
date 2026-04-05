# JarvisBox

Stack IA locale souveraine pour professions libérales et PME.  
Un seul `docker compose up` pour tout lancer.

## Ce que ça inclut

| Service | URL | Rôle |
|---|---|---|
| Open WebUI | http://localhost:3000 | Interface de chat IA |
| Nextcloud | http://localhost:8080 | Stockage de fichiers souverain |
| Flask API | http://localhost:5000 | API de chat custom |
| Ollama | interne | Moteur LLM local (Mistral) |
| WireGuard | port 51820/udp | VPN accès distant |

---

## Prérequis

- Docker + Docker Compose ([installer Docker](https://docs.docker.com/engine/install/))
- 8 Go RAM minimum (16 Go recommandé)
- 10 Go d'espace disque libre (modèle Mistral ~4 Go)

---

## Installation

### 1. Cloner le dépôt

```bash
git clone https://github.com/Thorim-Farin/Jarvis.git
cd Jarvis
```

### 2. Configurer l'environnement

```bash
cp .env.example .env
```

Ouvrir `.env` et adapter si besoin (les valeurs par défaut fonctionnent pour un test local) :

```env
OLLAMA_MODEL=mistral
NEXTCLOUD_ADMIN_USER=admin
NEXTCLOUD_ADMIN_PASSWORD=changeme
```

### 3. Lancer la stack

```bash
docker compose up --build
```

Le premier lancement télécharge les images Docker et le modèle Mistral (~4 Go).  
Compter 5 à 15 minutes selon la connexion.

### 4. Accéder aux services

| Service | URL | Identifiants |
|---|---|---|
| Open WebUI | http://localhost:3000 | Créer un compte au premier lancement |
| Nextcloud | http://localhost:8080 | admin / changeme (à changer) |
| Flask API | http://localhost:5000 | — |

---

## Données

Toutes les données sont stockées dans le dossier `data/` créé automatiquement :

```
data/
├── ollama/       ← modèles LLM
├── webui/        ← historique des conversations
├── nextcloud/    ← fichiers utilisateurs
└── wireguard/    ← configuration VPN
```

Pour sauvegarder : copier le dossier `data/` sur un disque externe.

---

## Commandes utiles

```bash
# Lancer en arrière-plan
docker compose up -d

# Voir les logs
docker compose logs -f

# Arrêter
docker compose down

# Mettre à jour les images
docker compose pull && docker compose up -d
```

---

## Stack technique

- **LLM** : Mistral 7B via Ollama
- **Interface** : Open WebUI
- **Stockage** : Nextcloud
- **VPN** : WireGuard
- **API** : Flask + Python
- **Orchestration** : Docker Compose

---

## Roadmap

- [x] Stack Docker complète (Ollama + Open WebUI + Nextcloud + WireGuard + Flask)
- [ ] Interface de chat personnalisée
- [ ] Mémoire contextuelle (RAG avec LangChain + ChromaDB)
- [ ] Gestion multi-utilisateurs avec sessions séparées
