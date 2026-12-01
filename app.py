import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template, redirect, url_for
from flask_mysqldb import MySQL
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt
from werkzeug.security import check_password_hash

from functools import wraps #PROTECCION DE ROLES

load_dotenv(override=True)

app = Flask(__name__)

# Conexion a la BD
app.config['MYSQL_HOST'] = os.environ['DB_HOST']
app.config['MYSQL_USER'] = os.environ['DB_USER']
app.config['MYSQL_PASSWORD'] = os.environ['DB_PASSWORD']
app.config['MYSQL_DB'] = os.environ['DB_NAME']
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

# Configuracion JWT
app.config['JWT_SECRET_KEY'] = os.environ['JWT_SECRET']

mysql = MySQL(app)
jwt = JWTManager(app)

def administrador_requerido(funcion):
    @wraps(funcion)
    @jwt_required()
    def decorador(*args, **kwargs):
        datos = get_jwt()

        if datos['rol'] != 'Administrador':
            return jsonify({"error": "No tienes permisos"}), 403

        return funcion(*args, **kwargs)

    return decorador


@app.route('/probar-admin')
@administrador_requerido
def probar_admin():
    return jsonify({"mensaje": "Bienvenido administrador"})



@app.route('/')
def inicio():
    return render_template({"login.html"})

@app.route('/login')
def pantalla_login():
    return render_template('login.html')

@app.route('/inicio')
def pantalla_inicio():
    return render_template('inicio.html')



#PARA SAABER SI FUNCIONA
@app.route('/probar-bd')
def probar_bd():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT 1")
    resultado = cursor.fetchone()
    cursor.close()

    return jsonify({"mensaje": "Conexion a MySQL correcta"})

@app.route('/login', methods=['POST'])
def login():
    datos = request.get_json()

    username = datos['username']
    password = datos['password']

    cursor = mysql.connection.cursor()
    cursor.execute(
        "SELECT * FROM usuario WHERE username = %s",
        (username,)
    )
    usuario = cursor.fetchone()
    cursor.close()

    if usuario and check_password_hash(usuario['password_hash'], password):
        token = create_access_token(
            identity=usuario['username'],
            additional_claims={'rol': usuario['rol']}
        )

        return jsonify({
            "mensaje": "Inicio de sesion correcto",
            "token": token,
            "rol": usuario['rol']
        })

    return jsonify({"error": "Credenciales incorrectas"}), 401

@app.route('/verificar-token')
@jwt_required()
def verificar_token():
    datos = get_jwt()

    return jsonify({
        "mensaje": "Token valido",
        "rol": datos['rol']
    })


if __name__ == '__main__':
    app.run(debug=True)