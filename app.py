import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template, redirect, url_for
from flask_mysqldb import MySQL
# Actualiza la línea 4 de app.py así:
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt, get_jwt_identity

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

# ==========================================================
# INTEGRANTE 5: RESOLUCIONES Y REPORTES (PROBLEMAS 4 Y 5)
# ==========================================================

@app.route('/detalle_solicitud/<int:id_solicitud>')
def vista_detalle_solicitud(id_solicitud):
    return render_template('detalle_solicitud.html', id_solicitud=id_solicitud)

@app.route('/reportes')
def vista_reportes():
    return render_template('reportes.html')

# Obtener detalle completo de una solicitud + su resolución si ya existe
@app.route('/api/solicitudes/<int:id_solicitud>', methods=['GET'])
@jwt_required()
def obtener_detalle_solicitud(id_solicitud):
    cursor = mysql.connection.cursor()
    sql = """
        SELECT s.id_solicitud, s.tipo, s.motivo, s.fecha_solicitud, s.id_estado,
               e.nombre AS estado,
               c.nombre AS cliente, c.ci, c.telefono,
               p.nombre AS producto, g.numero_serie, g.fecha_inicio, g.fecha_fin,
               r.solucion, r.observacion, r.fecha_resolucion
        FROM solicitudes s
        INNER JOIN estados_solicitud e ON s.id_estado = e.id_estado
        INNER JOIN garantias g ON s.id_garantia = g.id_garantia
        INNER JOIN detalle_venta dv ON g.id_detalle = dv.id_detalle
        INNER JOIN ventas v ON dv.id_venta = v.id_venta
        INNER JOIN clientes c ON v.id_cliente = c.id_cliente
        INNER JOIN productos p ON dv.id_producto = p.id_producto
        LEFT JOIN resoluciones r ON s.id_solicitud = r.id_solicitud
        WHERE s.id_solicitud = %s
    """
    cursor.execute(sql, (id_solicitud,))
    solicitud = cursor.fetchone()
    cursor.close()

    if not solicitud:
        return jsonify({"error": "Solicitud no encontrada"}), 404

    return jsonify(solicitud), 200

# Problema 4: Actualizar estado y registrar resolución (Solo Administrador)
@app.route('/api/solicitudes/<int:id_solicitud>/resolver', methods=['PUT'])
@administrador_requerido
def resolver_solicitud(id_solicitud):
    datos = request.get_json()
    id_estado = int(datos.get('id_estado')) # 2: En Revisión, 3: Aprobada, 4: Rechazada
    solucion = datos.get('solucion', '').strip()
    observacion = datos.get('observacion', '').strip()

    username = get_jwt_identity()
    cursor = mysql.connection.cursor()

    # Obtener el id_usuario del administrador logueado
    cursor.execute("SELECT id_usuario FROM usuario WHERE username = %s", (username,))
    user_row = cursor.fetchone()
    id_usuario = user_row['id_usuario'] if user_row else 1

    # 1. Actualizar estado en tabla solicitudes
    cursor.execute(
        "UPDATE solicitudes SET id_estado = %s WHERE id_solicitud = %s",
        (id_estado, id_solicitud)
    )

    # 2. Registrar trazabilidad en historial_estados
    cursor.execute(
        "INSERT INTO historial_estados (id_solicitud, id_estado, id_usuario, fecha_cambio) VALUES (%s, %s, %s, NOW())",
        (id_solicitud, id_estado, id_usuario)
    )

    # 3. Si el estado es Aprobada (3) o Rechazada (4), guardar/actualizar en resoluciones
    if id_estado in (3, 4):
        if id_estado == 4:
            # Por instrucción: el rechazo va en el estado; en solucion ponemos etiqueta corta <= 20 chars
            solucion_final = solucion if solucion else 'Rechazada'
        else:
            if not solucion:
                cursor.close()
                return jsonify({"error": "Debe seleccionar o escribir una solución para aprobar."}), 400
            solucion_final = solucion[:20] # Respeta VARCHAR(20) de la BD

        cursor.execute("SELECT id_resolucion FROM resoluciones WHERE id_solicitud = %s", (id_solicitud,))
        existe = cursor.fetchone()

        if existe:
            cursor.execute("""
                UPDATE resoluciones 
                SET id_usuario = %s, solucion = %s, observacion = %s, fecha_resolucion = CURDATE()
                WHERE id_solicitud = %s
            """, (id_usuario, solucion_final, observacion, id_solicitud))
        else:
            cursor.execute("""
                INSERT INTO resoluciones (id_solicitud, id_usuario, solucion, observacion, fecha_resolucion)
                VALUES (%s, %s, %s, %s, CURDATE())
            """, (id_solicitud, id_usuario, solucion_final, observacion))

    mysql.connection.commit()
    cursor.close()
    return jsonify({"mensaje": "Solicitud actualizada y resolución registrada correctamente."}), 200

# Problema 5A: Reporte de solicitudes filtradas por estado (Aprobadas, Rechazadas, etc.)
@app.route('/api/reportes/solicitudes', methods=['GET'])
@jwt_required()
def reporte_solicitudes():
    estado_filtro = request.args.get('estado', '') # Ej: 'Aprobada', 'Rechazada' o vacío para todas
    fecha_inicio = request.args.get('fecha_inicio', '')
    fecha_fin = request.args.get('fecha_fin', '')

    cursor = mysql.connection.cursor()

    # Resumen agrupado por estado
    cursor.execute("""
        SELECT e.nombre AS estado, COUNT(s.id_solicitud) AS total
        FROM estados_solicitud e
        LEFT JOIN solicitudes s ON e.id_estado = s.id_estado
        GROUP BY e.id_estado, e.nombre
    """)
    resumen = cursor.fetchall()

    # Listado detallado con filtros dinámicos
    sql_detalle = """
        SELECT s.id_solicitud, c.nombre AS cliente, p.nombre AS producto,
               s.tipo, s.fecha_solicitud, e.nombre AS estado,
               IFNULL(r.solucion, '-') AS solucion, IFNULL(r.observacion, '-') AS observacion
        FROM solicitudes s
        INNER JOIN estados_solicitud e ON s.id_estado = e.id_estado
        INNER JOIN garantias g ON s.id_garantia = g.id_garantia
        INNER JOIN detalle_venta dv ON g.id_detalle = dv.id_detalle
        INNER JOIN ventas v ON dv.id_venta = v.id_venta
        INNER JOIN clientes c ON v.id_cliente = c.id_cliente
        INNER JOIN productos p ON dv.id_producto = p.id_producto
        LEFT JOIN resoluciones r ON s.id_solicitud = r.id_solicitud
        WHERE 1=1
    """
    params = []
    if estado_filtro:
        sql_detalle += " AND e.nombre = %s"
        params.append(estado_filtro)
    if fecha_inicio:
        sql_detalle += " AND s.fecha_solicitud >= %s"
        params.append(fecha_inicio)
    if fecha_fin:
        sql_detalle += " AND s.fecha_solicitud <= %s"
        params.append(fecha_fin)

    sql_detalle += " ORDER BY s.fecha_solicitud DESC"
    cursor.execute(sql_detalle, tuple(params))
    lista = cursor.fetchall()
    cursor.close()

    return jsonify({"resumen": resumen, "solicitudes": lista}), 200

# Problema 5B: Reporte de productos con mayor cantidad de reclamos
@app.route('/api/reportes/productos-reclamos', methods=['GET'])
@jwt_required()
def reporte_productos_reclamos():
    tipo_filtro = request.args.get('tipo', '') # 'Garantía', 'Devolución' o vacío
    cursor = mysql.connection.cursor()

    sql = """
        SELECT p.id_producto, p.nombre AS producto, p.meses_garantia,
               COUNT(s.id_solicitud) AS total_reclamos,
               SUM(CASE WHEN e.nombre = 'Aprobada' THEN 1 ELSE 0 END) AS aprobadas,
               SUM(CASE WHEN e.nombre = 'Rechazada' THEN 1 ELSE 0 END) AS rechazadas
        FROM productos p
        INNER JOIN detalle_venta dv ON p.id_producto = dv.id_producto
        INNER JOIN garantias g ON dv.id_detalle = g.id_detalle
        INNER JOIN solicitudes s ON g.id_garantia = s.id_garantia
        INNER JOIN estados_solicitud e ON s.id_estado = e.id_estado
        WHERE 1=1
    """
    params = []
    if tipo_filtro:
        sql += " AND s.tipo = %s"
        params.append(tipo_filtro)

    sql += """
        GROUP BY p.id_producto, p.nombre, p.meses_garantia
        ORDER BY total_reclamos DESC
    """
    cursor.execute(sql, tuple(params))
    productos = cursor.fetchall()
    cursor.close()

    return jsonify(productos), 200

if __name__ == '__main__':
    app.run(debug=True)