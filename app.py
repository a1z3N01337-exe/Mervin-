from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import sqlite3
import hashlib
import secrets
from datetime import datetime
import requests

app = Flask(__name__)
CORS(app)

# Hugging Face API Configuration
HUGGINGFACE_API_KEY = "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"  # Replace with your API key
HUGGINGFACE_API_URL = "https://api-inference.huggingface.co/models/gpt2"

# Database setup
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def generate_token():
    return secrets.token_hex(32)

@app.route('/')
def index():
    return send_file('index.html')

@app.route('/signup', methods=['POST'])
def signup():
    try:
        data = request.get_json()
        name = data.get('name')
        email = data.get('email')
        password = data.get('password')

        if not name or not email or not password:
            return jsonify({'error': 'All fields are required'}), 400

        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400

        conn = sqlite3.connect('users.db')
        c = conn.cursor()

        # Check if user already exists
        c.execute('SELECT * FROM users WHERE email = ?', (email,))
        if c.fetchone():
            conn.close()
            return jsonify({'error': 'Email already registered'}), 409

        # Insert new user
        hashed_pw = hash_password(password)
        c.execute('INSERT INTO users (name, email, password) VALUES (?, ?, ?)',
                  (name, email, hashed_pw))
        conn.commit()
        conn.close()

        return jsonify({
            'message': 'Account created successfully!',
            'user': {'name': name, 'email': email}
        }), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            return jsonify({'error': 'Email and password required'}), 400

        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        
        c.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = c.fetchone()
        conn.close()

        if not user:
            return jsonify({'error': 'Invalid email or password'}), 401

        hashed_pw = hash_password(password)
        if user[3] != hashed_pw:
            return jsonify({'error': 'Invalid email or password'}), 401

        token = generate_token()
        
        return jsonify({
            'message': 'Login successful!',
            'token': token,
            'user': {'name': user[1], 'email': user[2]}
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Handle password reset request"""
    try:
        data = request.get_json()
        email = data.get('email')

        if not email:
            return jsonify({'error': 'Email is required'}), 400

        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        
        c.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = c.fetchone()
        conn.close()

        # Always return success to prevent email enumeration
        if user:
            # In production, send actual email here
            print(f"Password reset link would be sent to: {email}")
            return jsonify({
                'message': 'If an account exists with this email, a password reset link has been sent.'
            }), 200
        else:
            # Return same message for security
            return jsonify({
                'message': 'If an account exists with this email, a password reset link has been sent.'
            }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/ai/generate', methods=['POST'])
def generate_text():
    """Example endpoint using Hugging Face API"""
    try:
        # Check for authorization token
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'No authorization token provided'}), 401

        data = request.get_json()
        prompt = data.get('prompt', '')

        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400

        # Call Hugging Face API
        headers = {"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"}
        payload = {"inputs": prompt}
        
        response = requests.post(HUGGINGFACE_API_URL, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            return jsonify({
                'success': True,
                'generated_text': result[0]['generated_text'] if result else ''
            }), 200
        else:
            return jsonify({
                'error': 'Hugging Face API error',
                'details': response.text
            }), response.status_code

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'Server is running', 'timestamp': datetime.now().isoformat()}), 200

if __name__ == '__main__':
    init_db()
    print("🚀 Server starting on http://localhost:5000")
    print("📊 Database initialized")
    print("🔐 CORS enabled for local development")
    app.run(debug=True, port=5000)