import json
import os
from flask import Flask, render_template, request, jsonify
import requests
from rapidfuzz import process
from dotenv import load_dotenv
load_dotenv()


app = Flask(__name__)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
print("API KEY:", OPENROUTER_API_KEY)


# Завантажуємо базу FAQ з JSON
with open("faq.json", "r", encoding="utf-8") as f:
    faq = json.load(f)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/ask", methods=["POST"])
def ask():
    user_input = request.form["user_input"]


    # Точне співпадіння
    if user_input in faq:
        return jsonify({"answer": faq[user_input]})

    # Приблизний пошук з заданим порогом
    best_match, score, _ = process.extractOne(user_input, faq.keys())
    if score >= 90:  # поріг схожості
        return jsonify({"answer": faq[best_match]})

    # Якщо не знайдено, то звертаємось до AI з контекстом FAQ
    context = "Ви адміністратор служби доставки. Ось приклади типових запитань і відповідей:\n"
    for q, a in faq.items():
        context += f"- {q} -> {a}\n"
    context += f"Користувач запитав: {user_input}\nНадайте ввічливу і доречну відповідь."

    answer = get_openrouter_response(context)
    return jsonify({"answer": answer})




def get_openrouter_response(prompt):
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "deepseek/deepseek-r1",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.6,
        "max_tokens": 1500
    }

    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        return f"Сталася помилка при зверненні до API: {e}"

if __name__ == "__main__":
    app.run(debug=True)
