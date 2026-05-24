from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_mysqldb import MySQL
from flask_cors import CORS
import bcrypt
import jwt
import datetime
from functools import wraps
import os
 
app = Flask(__name__)
CORS(app)
 
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'luna21'
app.config['MYSQL_DB'] = 'vethub'
app.config['SECRET_KEY'] = 'vethub_secret_2026_change_in_production'
 
mysql = MySQL(app)
 
# ── JWT HELPERS ──
def create_token(user_id, username, role, full_name):
    payload = {
        'user_id': user_id,
        'username': username,
        'role': role,
        'full_name': full_name,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=8)
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')
 
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'error': 'Token required'}), 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            request.current_user = data
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        return f(*args, **kwargs)
    return decorated
 
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'error': 'Token required'}), 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            request.current_user = data
            if data.get('role') != 'admin':
                return jsonify({'error': 'Admin access required'}), 403
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        return f(*args, **kwargs)
    return decorated
 
# ── AUTH ENDPOINTS ──
@app.route('/api/setup', methods=['POST'])
def setup_users():
    """First-time setup: create default admin and staff accounts."""
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    count = cur.fetchone()[0]
    if count > 0:
        return jsonify({'message': 'Users already exist'}), 400
 
    admin_hash = bcrypt.hashpw(b'admin123', bcrypt.gensalt()).decode('utf-8')
    staff_hash = bcrypt.hashpw(b'staff123', bcrypt.gensalt()).decode('utf-8')
 
    cur.execute("INSERT INTO users (username, password_hash, role, full_name) VALUES (%s,%s,'admin',%s)",
                ('admin', admin_hash, 'Clinic Admin'))
    cur.execute("INSERT INTO users (username, password_hash, role, full_name) VALUES (%s,%s,'staff',%s)",
                ('staff', staff_hash, 'Clinic Staff'))
    mysql.connection.commit()
    return jsonify({'message': 'Default accounts created', 'admin': 'admin/admin123', 'staff': 'staff/staff123'}), 201
 
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '').encode('utf-8')
 
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
 
    cur = mysql.connection.cursor()
    cur.execute("SELECT user_id, username, password_hash, role, full_name FROM users WHERE username=%s", (username,))
    user = cur.fetchone()
 
    if not user or not bcrypt.checkpw(password, user[2].encode('utf-8')):
        return jsonify({'error': 'Invalid username or password'}), 401
 
    token = create_token(user[0], user[1], user[3], user[4])
    return jsonify({
        'token': token,
        'user': {'user_id': user[0], 'username': user[1], 'role': user[3], 'full_name': user[4]}
    })
 
@app.route('/api/me', methods=['GET'])
@token_required
def get_me():
    return jsonify(request.current_user)
 
# ── OWNERS (admin only: add) ──
@app.route('/api/owners', methods=['GET'])
@token_required
def get_owners():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM owners")
    rows = cur.fetchall()
    return jsonify([{"owner_id": r[0], "name": r[1], "contact": r[2]} for r in rows])
 
@app.route('/api/owners', methods=['POST'])
@token_required
def add_owner():
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO owners (name, contact) VALUES (%s, %s)", (data['name'], data['contact']))
    mysql.connection.commit()
    return jsonify({"owner_id": cur.lastrowid}), 201
 
# ── PETS (admin only: delete) ──
@app.route('/api/pets', methods=['GET'])
@token_required
def get_pets():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT p.*, o.name AS owner_name, o.contact
                   FROM pets p JOIN owners o ON p.owner_id = o.owner_id""")
    rows = cur.fetchall()
    return jsonify([{"pet_id":r[0],"owner_id":r[1],"pet_name":r[2],"type":r[3],"breed":r[4],
                     "owner_name":r[5],"contact":r[6]} for r in rows])
 
@app.route('/api/pets', methods=['POST'])
@token_required
def add_pet():
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO pets (owner_id, pet_name, type, breed) VALUES (%s,%s,%s,%s)",
                (data['owner_id'], data['pet_name'], data['type'], data['breed']))
    mysql.connection.commit()
    return jsonify({"pet_id": cur.lastrowid}), 201
 
@app.route('/api/pets/<int:pet_id>', methods=['DELETE'])
@admin_required
def delete_pet(pet_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM appointments WHERE pet_id=%s", (pet_id,))
    cur.execute("DELETE FROM pets WHERE pet_id=%s", (pet_id,))
    mysql.connection.commit()
    return jsonify({"deleted": True})
 
# ── APPOINTMENTS ──
@app.route('/api/appointments', methods=['GET'])
@token_required
def get_appointments():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT a.*, p.pet_name, p.type, o.name AS owner_name, o.contact
                   FROM appointments a
                   JOIN pets p ON a.pet_id = p.pet_id
                   JOIN owners o ON p.owner_id = o.owner_id
                   ORDER BY a.date, a.time""")
    rows = cur.fetchall()
    return jsonify([{"appointment_id":r[0],"pet_id":r[1],"date":str(r[2]),"time":str(r[3]),
                     "reason":r[4],"status":r[5],"pet_name":r[6],"type":r[7],
                     "owner_name":r[8],"contact":r[9]} for r in rows])
 
@app.route('/api/appointments', methods=['POST'])
@token_required
def add_appointment():
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO appointments (pet_id,date,time,reason,status) VALUES (%s,%s,%s,%s,'Pending')",
                (data['pet_id'], data['date'], data['time'], data['reason']))
    mysql.connection.commit()
    return jsonify({"appointment_id": cur.lastrowid}), 201
 
@app.route('/api/appointments/<int:appt_id>', methods=['PATCH'])
@token_required
def update_status(appt_id):
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute("UPDATE appointments SET status=%s WHERE appointment_id=%s", (data['status'], appt_id))
    mysql.connection.commit()
    return jsonify({"updated": True})
 
@app.route('/api/appointments/<int:appt_id>', methods=['DELETE'])
@admin_required
def delete_appointment(appt_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM appointments WHERE appointment_id=%s", (appt_id,))
    mysql.connection.commit()
    return jsonify({"deleted": True})
 
# ── STAFF MANAGEMENT (admin only) ──
@app.route('/api/users', methods=['GET'])
@admin_required
def get_users():
    cur = mysql.connection.cursor()
    cur.execute("SELECT user_id, username, role, full_name FROM users ORDER BY role, full_name")
    rows = cur.fetchall()
    return jsonify([{'user_id': r[0], 'username': r[1], 'role': r[2], 'full_name': r[3]} for r in rows])
 
@app.route('/api/users', methods=['POST'])
@admin_required
def add_user():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '')
    full_name = data.get('full_name', '').strip()
    role = data.get('role', 'staff')
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    try:
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO users (username, password_hash, role, full_name) VALUES (%s,%s,%s,%s)",
                    (username, password_hash, role, full_name))
        mysql.connection.commit()
        return jsonify({'user_id': cur.lastrowid}), 201
    except Exception as e:
        return jsonify({'error': 'Username already exists'}), 400
 
@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    if user_id == request.current_user.get('user_id'):
        return jsonify({'error': 'Cannot delete your own account'}), 400
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM users WHERE user_id=%s", (user_id,))
    mysql.connection.commit()
    return jsonify({'deleted': True})
 
# ── PAGES ──
@app.route('/')
def landing():
    return render_template('landing.html')
 
@app.route('/dashboard')
def dashboard():
    return render_template('vethub_app.html')
 
if __name__ == '__main__':
    app.run(debug=True)