from flask import Flask, request, jsonify, render_template
import openai

app = Flask(__name__)

# Configuration OpenAI (adaptée de votre notebook)
openai.api_base = "http://192.168.1.34:1234/v1" # Assurez-vous que LM Studio est accessible à cette adresse
openai.api_key = "no_needed" # LM Studio n'a pas besoin de clé par défaut

def chat_completion(prompt_text):
    try:
        response = openai.ChatCompletion.create(
            model="local_model", # Assurez-vous que ce modèle est chargé dans LM Studio
            temperature=0.7,
            messages=[
                {"role": "user", "content": prompt_text}
            ]
        )
        # Extrait le contenu du message de la réponse
        if response.choices and len(response.choices) > 0:
            return response.choices[0].message.content.strip()
        return "Désolé, je n'ai pas pu obtenir de réponse."
    except Exception as e:
        print(f"Erreur lors de l'appel à OpenAI: {e}")
        return f"Erreur de communication avec le modèle: {e}"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    user_input = request.json.get('message')
    if not user_input:
        return jsonify({"error": "Aucun message fourni"}), 400
    
    response_text = chat_completion(user_input)
    return jsonify({"response": response_text})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)