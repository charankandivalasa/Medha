from flask import Flask, jsonify, request
from flask_cors import CORS
from openai import OpenAI
import os
import json
import random
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

@app.route('/')
def index():
    return app.send_static_file('index.html')

# --- CONFIGURATION ---
API_KEY = os.getenv("GEMINI_API_KEY")
model = None

if API_KEY:
    genai.configure(api_key=API_KEY)
    model = genai.GenerativeModel('gemini-2.0-flash-001')
    print(f"Google Generative AI initialized. Key present: {bool(API_KEY)}")
else:
    print("WARNING: GEMINI_API_KEY not found in .env")

# Fallback DB
FALLBACK_DB = {
    "math": [
        {"question": "What is 5 + 5?", "options": ["10", "11", "9", "8"], "correct": 0},
        {"question": "Solve 2x = 8", "options": ["2", "3", "4", "5"], "correct": 2}
    ]
}

def generate_questions_with_ai(subject, count=10):
    if not model:
        print("Model not initialized.")
        return []

    try:
        print(f"Requesting {count} questions for {subject} from Gemini...")
        
        prompt = f"""
        Generate {count} multiple-choice questions about '{subject}' for a 7th-grade student.
        Return a JSON OBJECT with a single key "questions" containing the list of question objects.
        
        Structure:
        {{
            "questions": [
                {{
                    "question": "...",
                    "options": ["A", "B", "C", "D"],
                    "correct": 0 // index 0-3
                }}
            ]
        }}
        """

        response = model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
        content = response.text
        print("Raw AI Response:", content[:200] + "...")

        try:
            data = json.loads(content)
            return data.get("questions", [])
        except json.JSONDecodeError:
            print("JSON Decode Error. Content might not be valid JSON.")
            return []

    except Exception as e:
        print(f"Gemini Error: {e}")
        return []

@app.route('/api/questions', methods=['GET'])
def get_questions():
    subject = request.args.get('subject', 'math')
    count = int(request.args.get('count', 10))
    
    print(f"Received request: {count} questions for {subject}")
    
    # 1. Try AI Generation
    ai_questions = generate_questions_with_ai(subject, count)
    
    if ai_questions:
        print(f"Successfully generated {len(ai_questions)} questions via AI.")
        return jsonify({
            "subject": subject,
            "source": "gemini",
            "questions": ai_questions
        })
    
    # 2. Fallback
    print("AI generation failed. Using fallback.")
    pool = FALLBACK_DB.get(subject, FALLBACK_DB.get('math', []))
    selected = (pool * (count // len(pool) + 1))[:count]
    
    return jsonify({
        "subject": subject,
        "source": "fallback",
        "questions": selected
    })

@app.route('/api/chat', methods=['POST'])
def chat():
    print("Received chat request...")
    data = request.json
    user_message = data.get('message', '')
    history = data.get('history', [])

    if not user_message:
        return jsonify({"error": "Message is required"}), 400

    if not model:
        return jsonify({"response": "I'm currently offline (Check API Key)."}), 503

    try:
        # Construct a prompt with history context
        context_prompt = "You are a helpful and encouraging AI Tutor for students. Keep answers concise and educational. You can help with Math, Science, and Computer Science concepts.\n\n"
        
        # Add limited history (last 5 messages) to keep context but save tokens
        if isinstance(history, list):
             for msg in history[-5:]:
                 if isinstance(msg, dict) and 'role' in msg and 'content' in msg:
                     role = "User" if msg.get("role") == "user" else "AI"
                     context_prompt += f"{role}: {msg.get('content')}\n"
        
        context_prompt += f"User: {user_message}\nAI:"

        print(f"Sending chat to AI: {user_message}")
        
        response = model.generate_content(context_prompt)
        ai_reply = response.text
        print(f"AI Reply: {ai_reply[:50]}...")
        
        return jsonify({
            "response": ai_reply
        })

    except Exception as e:
        import traceback
        print(f"Chat Error: {e}")
        return jsonify({"response": "I encountered an error. Please try again later."})

@app.route('/api/status', methods=['GET'])
def status():
    return jsonify({"status": "Online", "ai_provider": "Google Gemini", "ai_enabled": bool(model)})

if __name__ == '__main__':
    print("Starting Medha AI Game Engine (Gemini Powered)...")
    app.run(port=5000, debug=True)
