from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import psycopg2
from psycopg2 import Error
import bcrypt
import os

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

# Configuración de la base de datos
DB_CONFIG = {
    "host": "localhost",
    "database": "inventario_db",
    "user": "postgres",
    "password": "123456"
}

def get_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"Error al conectar a la base de datos: {e}")
        return None

def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(plain_password, hashed_password):
    return bcrypt.checkpw(plain_password.encode(), hashed_password.encode())

# Crear tablas si no existen
def crear_tablas():
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            # Tabla de usuarios
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    id SERIAL PRIMARY KEY,
                    nombre VARCHAR(100) NOT NULL,
                    apellido VARCHAR(100) NOT NULL,
                    cedula VARCHAR(20) UNIQUE NOT NULL,
                    correo VARCHAR(100) UNIQUE NOT NULL,
                    usuario VARCHAR(50) UNIQUE NOT NULL,
                    telefono VARCHAR(20),
                    clave VARCHAR(255) NOT NULL,
                    nivel VARCHAR(20) DEFAULT 'lector',
                    gerencia_id INTEGER
                )
            """)
            
            # Tabla de equipos
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS equipos (
                    id SERIAL PRIMARY KEY,
                    persona_asignada VARCHAR(100) NOT NULL,
                    equipo VARCHAR(100) NOT NULL,
                    marca VARCHAR(50) NOT NULL,
                    modelo VARCHAR(50) NOT NULL,
                    sistema_operativo VARCHAR(50) NOT NULL,
                    ano INTEGER NOT NULL,
                    serial VARCHAR(100) UNIQUE NOT NULL,
                    numero_bien VARCHAR(100) UNIQUE NOT NULL,
                    tipo_ram VARCHAR(50) NOT NULL,
                    ram INTEGER NOT NULL,
                    tipo_disco VARCHAR(50) NOT NULL,
                    almacenamiento INTEGER NOT NULL,
                    procesador VARCHAR(100) NOT NULL,
                    observaciones TEXT,
                    gerencia VARCHAR(100) NOT NULL
                )
            """)
            
            conn.commit()
            print("Tablas creadas/existen correctamente")
            
        except Error as e:
            print(f"Error creando tablas: {e}")
        finally:
            conn.close()

@app.route('/')
def serve_frontend():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def serve_static_files(path):
    return send_from_directory('.', path)

@app.route('/styles.css')
def serve_css():
    return send_from_directory('.', 'styles.css')

@app.route('/script.js')
def serve_js():
    return send_from_directory('.', 'script.js')

# API endpoints para usuarios
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    nombre = data.get('nombre')
    apellido = data.get('apellido')
    cedula = data.get('cedula')
    correo = data.get('correo')
    usuario = data.get('usuario')
    telefono = data.get('telefono')
    clave = data.get('clave')
    
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO usuarios (nombre, apellido, cedula, correo, usuario, telefono, clave) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (nombre, apellido, cedula, correo, usuario, telefono, hash_password(clave))
            )
            conn.commit()
            return jsonify({'success': True, 'message': 'Usuario registrado exitosamente!'})
        except Error as e:
            return jsonify({'success': False, 'message': f'Error en registro: {e}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'Error de conexión a la base de datos'})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    usuario = data.get('usuario')
    clave = data.get('clave')
    
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT usuario, clave FROM usuarios WHERE usuario = %s", (usuario,))
            resultado = cursor.fetchone()
            
            if resultado and verify_password(clave, resultado[1]):
                return jsonify({'success': True, 'message': 'Login exitoso!', 'usuario': resultado[0]})
            else:
                return jsonify({'success': False, 'message': 'Credenciales inválidas'})
        except Error as e:
            return jsonify({'success': False, 'message': f'Error en login: {e}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'Error de conexión a la base de datos'})

# API endpoints para equipos
@app.route('/api/equipos', methods=['GET'])
def get_equipos():
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM equipos")
            equipos = cursor.fetchall()
            
            columns = ['id', 'persona_asignada', 'equipo', 'marca', 'modelo', 
                    'sistema_operativo', 'ano', 'serial', 'numero_bien', 'tipo_ram', 'ram', 
                    'tipo_disco', 'almacenamiento', 'procesador', 'observaciones', 'gerencia']
            equipos_list = [dict(zip(columns, equipo)) for equipo in equipos]
            
            return jsonify({'success': True, 'equipos': equipos_list})
        except Error as e:
            return jsonify({'success': False, 'message': f'Error obteniendo equipos: {e}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'Error de conexión a la base de datos'})

@app.route('/api/equipos', methods=['POST'])
def add_equipo():
    data = request.get_json()
    
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO equipos 
                (persona_asignada, equipo, marca, modelo, sistema_operativo, ano, serial, numero_bien, tipo_ram, ram, tipo_disco, almacenamiento, procesador, observaciones, gerencia)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                data.get('persona_asignada'), data.get('equipo'), 
                data.get('marca'), data.get('modelo'), data.get('sistema_operativo'), 
                data.get('ano'), data.get('serial'), data.get('numero_bien'), 
                data.get('tipo_ram'), data.get('ram'), data.get('tipo_disco'), 
                data.get('almacenamiento'), data.get('procesador'), data.get('observaciones'),
                data.get('gerencia')
            ))
            conn.commit()
            return jsonify({'success': True, 'message': 'Equipo agregado exitosamente!'})
        except Error as e:
            return jsonify({'success': False, 'message': f'Error agregando equipo: {e}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'Error de conexión a la base de datos'})

@app.route('/api/equipos/<int:id>', methods=['PUT'])
def update_equipo(id):
    data = request.get_json()
    
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE equipos SET 
                persona_asignada=%s, equipo=%s, marca=%s, modelo=%s, sistema_operativo=%s, 
                ano=%s, serial=%s, numero_bien=%s, tipo_ram=%s, ram=%s, 
                tipo_disco=%s, almacenamiento=%s, procesador=%s, observaciones=%s, gerencia=%s
                WHERE id=%s
            """, (
                data.get('persona_asignada'), data.get('equipo'), 
                data.get('marca'), data.get('modelo'), data.get('sistema_operativo'), 
                data.get('ano'), data.get('serial'), data.get('numero_bien'), 
                data.get('tipo_ram'), data.get('ram'), data.get('tipo_disco'), 
                data.get('almacenamiento'), data.get('procesador'), data.get('observaciones'),
                data.get('gerencia'), id
            ))
            conn.commit()
            return jsonify({'success': True, 'message': 'Equipo actualizado exitosamente!'})
        except Error as e:
            return jsonify({'success': False, 'message': f'Error actualizando equipo: {e}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'Error de conexión a la base de datos'})

@app.route('/api/equipos/<int:id>', methods=['DELETE'])
def delete_equipo(id):
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM equipos WHERE id = %s", (id,))
            conn.commit()
            return jsonify({'success': True, 'message': 'Equipo eliminado exitosamente!'})
        except Error as e:
            return jsonify({'success': False, 'message': f'Error eliminando equipo: {e}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'Error de conexión a la base de datos'})

@app.route('/api/usuarios', methods=['GET'])
def get_usuarios():
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, nombre, apellido, cedula, correo, usuario, telefono FROM usuarios")
            usuarios = cursor.fetchall()
            
            columns = ['id', 'nombre', 'apellido', 'cedula', 'correo', 'usuario', 'telefono']
            usuarios_list = [dict(zip(columns, usuario)) for usuario in usuarios]
            
            return jsonify({'success': True, 'usuarios': usuarios_list})
        except Error as e:
            return jsonify({'success': False, 'message': f'Error obteniendo usuarios: {e}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'Error de conexión a la base de datos'})

if __name__ == '__main__':
    crear_tablas()
    app.run(debug=True, port=5000)