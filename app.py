import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template, redirect, url_for
from flask_mysqldb import MySQL
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt
from werkzeug.security import check_password_hash

from functools import wraps

load_dotenv(override=True)

app = Flask(__name__)

app.config['MYSQL_HOST'] = os.environ['DB_HOST']
app.config['MYSQL_USER'] = os.environ['DB_USER']
app.config['MYSQL_PASSWORD'] = os.environ['DB_PASSWORD']
app.config['MYSQL_DB'] = os.environ['DB_NAME']
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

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
    return render_template('login.html')

@app.route('/login', methods=['GET'])
def pantalla_login():
    return render_template('login.html')

@app.route('/inicio', methods=['GET'])
def pantalla_inicio():
    return render_template('inicio.html')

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

@app.route('/registrar_solicitud')
def vista_registrar_solicitud():
    return render_template('registrar_solicitud.html')

@app.route('/solicitudes')
def vista_solicitudes():
    return render_template('lista_solicitudes.html')


@app.route('/api/solicitudes', methods=['POST'])
@jwt_required()
def registrar_solicitud():
    datos = request.get_json()
    id_garantia = datos['id_garantia']
    tipo = datos['tipo']
    motivo = datos['motivo']

    cursor = mysql.connection.cursor()

    sql_garantia = "SELECT fecha_fin FROM garantias WHERE id_garantia = %s"
    cursor.execute(sql_garantia, (id_garantia,))
    garantia = cursor.fetchone()

    if not garantia:
        cursor.close()
        return jsonify({"error": "Garantía no encontrada"}), 404

    cursor.execute("SELECT CURDATE() AS hoy")
    hoy = cursor.fetchone()['hoy']

    dentro_garantia = hoy <= garantia['fecha_fin']

    if not dentro_garantia:
        cursor.close()
        return jsonify({"error": "La garantía ha expirado."}), 400

    sql_solicitud = """
        INSERT INTO solicitudes (id_garantia, id_estado, tipo, motivo, fecha_solicitud)
        VALUES (%s, 1, %s, %s, CURDATE())
    """
    cursor.execute(sql_solicitud, (id_garantia, tipo, motivo))
    
    id_solicitud_nueva = cursor.lastrowid

    sql_historial = """
        INSERT INTO historial_estados (id_solicitud, id_estado, id_usuario, fecha_cambio)
        VALUES (%s, 1, 1, NOW())
    """
    cursor.execute(sql_historial, (id_solicitud_nueva,))

    mysql.connection.commit()
    cursor.close()

    return jsonify({"mensaje": "Solicitud registrada correctamente"}), 201


@app.route('/api/solicitudes', methods=['GET'])
@jwt_required()
def listar_solicitudes():
    cursor = mysql.connection.cursor()
    sql = """
        SELECT s.id_solicitud, s.tipo, s.motivo, s.fecha_solicitud, e.nombre AS estado,
               p.nombre AS producto
        FROM solicitudes s
        INNER JOIN estados_solicitud e ON s.id_estado = e.id_estado
        INNER JOIN garantias g ON s.id_garantia = g.id_garantia
        INNER JOIN detalle_venta dv ON g.id_detalle = dv.id_detalle
        INNER JOIN productos p ON dv.id_producto = p.id_producto
        ORDER BY s.id_solicitud DESC
    """
    cursor.execute(sql)
    solicitudes = cursor.fetchall()
    cursor.close()
    return jsonify(solicitudes), 200


@app.route('/api/unidades-cliente/<int:id_cliente>', methods=['GET'])
@jwt_required()
def obtener_unidades_cliente(id_cliente):
    cursor = mysql.connection.cursor()
    sql = """
        SELECT dv.id_detalle, p.nombre AS producto, g.id_garantia, g.fecha_fin, g.numero_serie
        FROM ventas v
        INNER JOIN detalle_venta dv ON v.id_venta = dv.id_venta
        INNER JOIN productos p ON dv.id_producto = p.id_producto
        INNER JOIN garantias g ON dv.id_detalle = g.id_detalle
        WHERE v.id_cliente = %s
    """
    cursor.execute(sql, (id_cliente,))
    unidades = cursor.fetchall()
    cursor.close()
    return jsonify(unidades), 200

@app.route('/api/clientes', methods=['GET'])
@jwt_required()
def obtener_clientes_para_solicitud():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id_cliente, nombre FROM clientes")
    clientes = cursor.fetchall()
    cursor.close()
    return jsonify(clientes), 200

if __name__ == '__main__':
    app.run(debug=True)