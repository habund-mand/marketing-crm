# app.py - Marketing CRM System

from flask import Flask, render_template, jsonify, request
import sqlite3
import secrets
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

# ==================== DATABASE ====================

def init_db():
    conn = sqlite3.connect('database/marketing.db')
    cursor = conn.cursor()
    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT,
            last_name TEXT,
            email TEXT UNIQUE,
            phone TEXT,
            company TEXT,
            position TEXT,
            source TEXT,
            status TEXT DEFAULT 'lead',
            score INTEGER DEFAULT 0,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS content_library (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            content_type TEXT,
            category TEXT,
            status TEXT DEFAULT 'draft',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            word_count INTEGER DEFAULT 0,
            source TEXT,
            source_url TEXT
        );
        
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            message TEXT,
            response TEXT,
            intent TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    
    cursor.execute("SELECT * FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        cursor.execute('''
            INSERT INTO users (username, password, email, role)
            VALUES (?, ?, ?, ?)
        ''', ('admin', generate_password_hash('admin123'), 'admin@system.com', 'admin'))
    
    conn.commit()
    conn.close()
    print("✅ Database initialized!")

init_db()

# ==================== ROUTES ====================

@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/crm')
def crm():
    return render_template('crm.html')

@app.route('/email-list')
def email_list():
    return render_template('email_list.html')

@app.route('/content-finder')
def content_finder():
    return render_template('content_finder.html')

@app.route('/conversations')
def conversations():
    return render_template('conversations.html')

@app.route('/settings')
def settings():
    return render_template('settings.html')

@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

# ==================== API ====================

@app.route('/api/contacts', methods=['GET'])
def get_contacts():
    conn = sqlite3.connect('database/marketing.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM contacts ORDER BY created_at DESC')
    contacts = []
    for row in cursor.fetchall():
        contacts.append({
            'id': row[0],
            'first_name': row[1],
            'last_name': row[2],
            'email': row[3],
            'phone': row[4],
            'company': row[5],
            'position': row[6],
            'source': row[7],
            'status': row[8],
            'score': row[9],
            'notes': row[10],
            'created_at': row[11]
        })
    conn.close()
    return jsonify({'success': True, 'contacts': contacts})

@app.route('/api/contacts', methods=['POST'])
def add_contact():
    try:
        data = request.get_json()
        conn = sqlite3.connect('database/marketing.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO contacts (first_name, last_name, email, phone, company, position, source, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('first_name', ''),
            data.get('last_name', ''),
            data.get('email', ''),
            data.get('phone', ''),
            data.get('company', ''),
            data.get('position', ''),
            data.get('source', 'manual'),
            data.get('status', 'lead'),
            data.get('notes', '')
        ))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Contact added!'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/contacts/<int:contact_id>', methods=['DELETE'])
def delete_contact(contact_id):
    conn = sqlite3.connect('database/marketing.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Contact deleted!'})

@app.route('/api/content', methods=['GET'])
def get_content():
    conn = sqlite3.connect('database/marketing.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, title, content_type, status, created_at, word_count, source
        FROM content_library ORDER BY created_at DESC
    ''')
    content = []
    for row in cursor.fetchall():
        content.append({
            'id': row[0],
            'title': row[1],
            'type': row[2],
            'status': row[3],
            'created_at': row[4],
            'words': row[5],
            'source': row[6]
        })
    conn.close()
    return jsonify({'success': True, 'content': content})

@app.route('/api/content/find', methods=['POST'])
def find_content():
    try:
        data = request.get_json()
        topic = data.get('topic', 'technology')
        results = [
            {
                'title': f'Latest Trends in {topic}',
                'description': f'Discover the latest trends in {topic}',
                'content': f'This is content about {topic}',
                'source': 'Web Search',
                'type': 'article',
                'url': f'https://example.com/{topic}',
                'published': datetime.now().strftime('%Y-%m-%d')
            },
            {
                'title': f'How {topic} is Changing the World',
                'description': f'Learn how {topic} is revolutionizing everything',
                'content': f'Content about {topic} impact',
                'source': 'News',
                'type': 'article',
                'url': f'https://example.com/news/{topic}',
                'published': datetime.now().strftime('%Y-%m-%d')
            }
        ]
        return jsonify({'success': True, 'results': results})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/content/import', methods=['POST'])
def import_content():
    try:
        data = request.get_json()
        conn = sqlite3.connect('database/marketing.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO content_library (title, content, content_type, status, source, source_url)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            data.get('title', 'Imported Content'),
            data.get('content', ''),
            data.get('content_type', 'article'),
            'draft',
            data.get('source', 'imported'),
            data.get('source_url', '')
        ))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Content imported!'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/conversation', methods=['POST'])
def conversation():
    try:
        data = request.get_json()
        message = data.get('message', '')
        responses = {
            'hello': "Hello! How can I help you?",
            'help': "I'm here to help!",
            'default': "That's interesting! Tell me more."
        }
        response = responses.get('default')
        for key in responses:
            if key in message.lower():
                response = responses[key]
                break
        return jsonify({'success': True, 'response': response})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/conversations', methods=['GET'])
def get_conversations():
    conn = sqlite3.connect('database/marketing.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM conversations ORDER BY created_at DESC LIMIT 50')
    conv = []
    for row in cursor.fetchall():
        conv.append({
            'id': row[0],
            'user_id': row[1],
            'message': row[2],
            'response': row[3],
            'created_at': row[5]
        })
    conn.close()
    return jsonify({'success': True, 'conversations': conv})

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        conn = sqlite3.connect('database/marketing.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, password, role FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[3]
            return jsonify({'success': True, 'message': 'Login successful!'})
        
        return jsonify({'success': False, 'error': 'Invalid credentials'}), 401
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out!'})

@app.route('/api/health')
def health():
    return jsonify({
        'success': True,
        'status': 'healthy',
        'version': '2.0.0',
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)