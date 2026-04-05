#!/bin/bash

echo "=== Démarrage JarvisBox ==="

# Ollama
if ! pgrep -x "ollama" > /dev/null; then
    echo "[1/2] Démarrage Ollama..."
    ollama serve &
    sleep 2
else
    echo "[1/2] Ollama déjà actif."
fi

# Flask
echo "[2/2] Démarrage Flask API..."
source venv/bin/activate
python app.py
