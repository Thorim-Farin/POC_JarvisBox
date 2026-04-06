# JarvisBox

Stack IA locale souveraine pour professions libérales et PME.  
Un seul `docker compose up` pour tout lancer.

## Accès aux services

Une fois la stack lancée, ouvrir ces adresses dans un navigateur :

| Service | Adresse locale | Adresse réseau local (WiFi) | Rôle |
|---|---|---|---|
| Open WebUI | http://localhost:3000 | http://192.168.1.34:3000 | Interface de chat IA |
| Nextcloud | http://localhost:8080 | http://192.168.1.34:8080 | Stockage de fichiers |
| Flask API | http://localhost:5000 | http://192.168.1.34:5000 | API de chat custom |
| Ollama | interne uniquement | — | Moteur LLM (Mistral) |
| WireGuard | — | port 51820/udp | VPN accès distant |

> L'adresse réseau local (192.168.1.34) permet d'accéder aux services depuis un téléphone ou un autre PC sur le même WiFi. Remplacer par l'IP de votre machine si différente.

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
# Lancer la stack (arrière-plan)
docker compose up -d

# Lancer et voir les logs en direct
docker compose up

# Vérifier que tous les conteneurs tournent
docker ps

# Voir les logs d'un service
docker compose logs -f flask-api
docker compose logs -f ollama

# Arrêter
docker compose down

# Mettre à jour les images
docker compose pull && docker compose up -d
```

> Après un redémarrage du PC, relancer `docker compose up -d` dans le dossier du projet.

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
