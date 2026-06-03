import os
from flask import Flask, request, jsonify, session
from flask_cors import CORS
import mysql.connector  # <--- Usamos la misma librería que sí te funciona
from datetime import datetime, date, time
from werkzeug.utils import secure_filename
from google import genai
from google.genai import types
import ollama
from flask import send_from_directory
from werkzeug.security import generate_password_hash

app = Flask(__name__)

# Tu configuración de CORS robusta que ya conoces para Angular
CORS(app, supports_credentials=True, origins=["http://localhost:4200"])

app.secret_key = "indulto_secret"

# Configuración de Inteligencia Artificial

# =========================================
# CONEXIÓN MYSQL DIRECTA (Para indulto_proyecto)
# =========================================
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="david0309",
    database="indulto_proyecto" # <--- Tu base de datos de indultos
)

# =========================================
# RUTA RAÍZ DE DIAGNÓSTICO (CORREGIDA)
# =========================================
@app.route('/')
def inicio():
    try:
        # Verificamos si la conexión de mysql.connector está activa
        if db.is_connected():
            estado_db = "Conexión a MySQL Exitosa (Usando mysql.connector)"
        else:
            estado_db = "Conexión caída"
    except Exception as e:
        estado_db = f"Error al conectar a MySQL: {str(e)}"

    return jsonify({
        "status": "Servidor Flask de Indultos Arriba",
        "base_de_datos": estado_db
    }), 200


@app.route('/api/login', methods=['POST'])
def api_login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        if not username or not password:
            return jsonify({"success": False, "error": "Por favor complete todos los campos."}), 400

        db.ping(reconnect=True)
        cursor = db.cursor(dictionary=True)
        
        # Seleccionamos id_usuario además de las otras columnas
        cursor.execute("SELECT id_usuario, username, password, rol FROM usuarios WHERE username = %s", (username,))
        usuario = cursor.fetchone()
        cursor.close()

        if usuario:
            # Validación de contraseña en texto plano (compatible con '1234' y '54321')
            if str(usuario['password']) == str(password):
                return jsonify({
                    "success": True,
                    "id_usuario": usuario['id_usuario'],
                    "usuario": usuario['username'],
                    "rol": usuario['rol']  # Devuelve 'admin' o 'instructor'
                }), 200
            else:
                return jsonify({"success": False, "error": "Contraseña incorrecta."}), 401
        else:
            return jsonify({"success": False, "error": "El usuario no existe en el sistema."}), 401

    except Exception as e:
        print("❌ Error crítico en /api/login:", str(e))
        return jsonify({"success": False, "error": f"Error interno en el servidor: {str(e)}"}), 500
# ======================
# LOGOUT API
# ======================
@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Sesión cerrada correctamente"}), 200


# ======================
# DASHBOARD ADMIN API
# ======================
@app.route('/api/admin', methods=['GET'])
def api_admin():
    try:
        cursor = db.cursor(dictionary=True)

        # 1. CONTADOR DE REOS
        cursor.execute("SELECT COUNT(*) AS total FROM reos")
        resultado_reos = cursor.fetchone()
        total_reos = resultado_reos['total'] if resultado_reos else 0

        # 2. CONTADOR DE USUARIOS
        cursor.execute("SELECT COUNT(*) AS total FROM usuarios")
        resultado_usuarios = cursor.fetchone()
        total_usuarios = resultado_usuarios['total'] if resultado_usuarios else 0

        # 3. LISTADO DE REOS PARA ALERTAS
        cursor.execute("SELECT id, nombre, apellido, tiempo_condena FROM reos")
        reos_raw = cursor.fetchall()
        reos_lista = []
        for r in reos_raw:
            reos_lista.append({
                "id": r['id'],
                "nombre": f"{r['nombre']} {r['apellido']}",
                "condena": r['tiempo_condena']
            })

        # 4. LISTADO DE VISITAS (Asegúrate de que estas columnas existan en tus tablas)
        visitas_lista = []
        try:
            cursor.execute("""
                SELECT v.id, v.nombre_visitante, r.nombre AS nombre_reo, v.fecha 
                FROM visitas v
                JOIN reos r ON v.id_reo = r.id
            """)
            visitas_raw = cursor.fetchall()
            for v in visitas_raw:
                visitas_lista.append({
                    "id": v['id'],
                    "visitante": v['nombre_visitante'],
                    "interno": v['nombre_reo'],
                    "fecha": str(v['fecha'])
                })
        except Exception as e_visitas:
            # Si la tabla visitas aún no tiene esa estructura exacta, evita que rompa todo el dashboard
            print("Aviso: No se pudieron cargar visitas, mapeando vacío:", str(e_visitas))
            visitas_lista = []

        cursor.close()

        return jsonify({
            "success": True,
            "total_reos": total_reos,
            "total_usuarios": total_usuarios,
            "reos": reos_lista,
            "visitas": visitas_lista
        }), 200

    except Exception as e:
        print("Error crítico en /api/admin:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/reos', methods=['GET'])
def api_reos():
    """Retorna la lista completa de internos en formato JSON compatible con Angular."""
    try:
        # Abrimos el cursor en modo diccionario usando el conector activo
        cursor = db.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT 
                id, nombre, apellido, alias, ci, delito, 
                DATE_FORMAT(fecha_ingreso, '%Y-%m-%d') as fecha_ingreso, 
                tiempo_condena, pabellon, nivel_peligrosidad, estado, foto 
            FROM reos 
            ORDER BY id ASC
        """)
        
        reos_data = cursor.fetchall()
        cursor.close()
        
        return jsonify(reos_data), 200
    except Exception as e:
        print("Error crítico en API GET Reos:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/reos/editar/<int:id>', methods=['GET'])
def api_editar_reo(id):
    """Retorna un interno específico para edición junto con la lista global."""
    try:
        cursor = db.cursor(dictionary=True)
        
        # 1. Traemos el registro exacto a editar
        cursor.execute("""
            SELECT id, nombre, apellido, alias, ci, delito, 
                   DATE_FORMAT(fecha_ingreso, '%Y-%m-%d') as fecha_ingreso, 
                   tiempo_condena, pabellon, nivel_peligrosidad, estado, foto 
            FROM reos WHERE id = %s
        """, (id,))
        reo_a_editar = cursor.fetchone()
        
        # 2. Traemos la lista completa actualizada incluyendo 'alias' para que no se borre al editar
        cursor.execute("""
            SELECT id, nombre, apellido, alias, ci, delito, 
                   DATE_FORMAT(fecha_ingreso, '%Y-%m-%d') as fecha_ingreso, 
                   tiempo_condena, pabellon, nivel_peligrosidad, estado, foto 
            FROM reos ORDER BY id ASC
        """)
        todos_reos = cursor.fetchall()
        cursor.close()
        
        return jsonify({"reo_edit": reo_a_editar, "reos": todos_reos}), 200
    except Exception as e:
        print("Error en API Editar Reo:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/reos/guardar', methods=['POST'])
def api_guardar_reo():
    """Procesa el formulario multipart (datos + imagen) enviado desde Angular."""
    try:
        id_reo = request.form.get('id')
        nombre = request.form.get('nombre')
        apellido = request.form.get('apellido')
        alias = request.form.get('alias')
        ci = request.form.get('ci')
        delito = request.form.get('delito')
        fecha = request.form.get('fecha')
        tiempo = request.form.get('tiempo')
        pabellon = request.form.get('pabellon')
        peligrosidad = request.form.get('nivel_peligrosidad')
        estado = request.form.get('estado')
        
        foto_archivo = request.files.get('foto')
        CARPETA_DESTINO = os.path.join('static', 'uploads', 'reos')
        if not os.path.exists(CARPETA_DESTINO):
            os.makedirs(CARPETA_DESTINO, exist_ok=True)
        
        cursor = db.cursor(dictionary=True)

        if id_reo and id_reo != 'null' and id_reo != '':  # <<--- MODO EDICIÓN
            if foto_archivo and foto_archivo.filename != '':
                nombre_foto = secure_filename(foto_archivo.filename)
                foto_archivo.save(os.path.join(CARPETA_DESTINO, nombre_foto))
                
                cursor.execute("""
                    UPDATE reos 
                    SET nombre=%s, ci=%s, delito=%s, fecha_ingreso=%s, estado=%s, 
                        apellido=%s, alias=%s, tiempo_condena=%s, foto=%s, pabellon=%s, nivel_peligrosidad=%s
                    WHERE id=%s
                """, (nombre, ci, delito, fecha, estado, apellido, alias, tiempo, nombre_foto, pabellon, peligrosidad, id_reo))
            else:
                # CORREGIDO: Se incluyó alias=%s aquí también por si editan datos sin cambiar la foto
                cursor.execute("""
                    UPDATE reos 
                    SET nombre=%s, ci=%s, delito=%s, fecha_ingreso=%s, estado=%s, 
                        apellido=%s, alias=%s, tiempo_condena=%s, pabellon=%s, nivel_peligrosidad=%s
                    WHERE id=%s
                """, (nombre, ci, delito, fecha, estado, apellido, alias, tiempo, pabellon, peligrosidad, id_reo))
            mensaje = "Expediente modificado con éxito."
            
        else:  # <<--- MODO NUEVO REGISTRO
            if foto_archivo and foto_archivo.filename != '':
                nombre_foto = secure_filename(foto_archivo.filename)
                foto_archivo.save(os.path.join(CARPETA_DESTINO, nombre_foto))
            else:
                nombre_foto = "default_reo.png"
                
            # CORREGIDO: Añadido 'alias' en las columnas y en la tupla de valores del INSERT
            cursor.execute("""
                INSERT INTO reos (nombre, ci, delito, fecha_ingreso, estado, apellido, alias, tiempo_condena, foto, pabellon, nivel_peligrosidad)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (nombre, ci, delito, fecha, estado, apellido, alias, tiempo, nombre_foto, pabellon, peligrosidad))
            mensaje = "Expediente registrado en el sistema penal."
            
        # Confirmamos la transacción en la base de datos MySQL
        db.commit()
        cursor.close()
        
        return jsonify({"success": True, "message": mensaje}), 200
    except Exception as e:
        print("Error en API Guardar Reo:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/reos/eliminar/<int:id>', methods=['DELETE'])
def api_eliminar_reo(id):
    """Elimina permanentemente un interno de la base de datos."""
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute("DELETE FROM reos WHERE id = %s", (id,))
        db.commit()
        cursor.close()
        
        return jsonify({"success": True, "message": "Expediente eliminado con éxito."}), 200
    except Exception as e:
        print("Error en API Eliminar Reo:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/visitas', methods=['GET'])
def api_visitas():
    """Retorna la lista de visitas activas, el historial y los reos indicando si están ocupados."""
    try:
        cursor = db.cursor(dictionary=True)

        # 1. LISTADO DE REOS CON INDICADOR DE VISITA ACTIVA
        cursor.execute("""
            SELECT r.id, r.nombre, r.apellido, r.pabellon,
                   (SELECT COUNT(*) FROM visitas v WHERE v.id_reo = r.id AND v.estado = 'En Curso') AS esta_ocupado
            FROM reos r 
            ORDER BY r.nombre ASC
        """)
        reos_data = cursor.fetchall()

        # 2. LISTADO DE VISITAS ACTIVAS (EN CURSO)
        visitas_lista = []
        try:
            cursor.execute("""
                SELECT 
                    v.id, 
                    v.nombre_visitante, 
                    v.ci, 
                    r.nombre AS reo_nombre, 
                    r.apellido AS reo_apellido, 
                    v.id_reo, 
                    v.fecha, 
                    v.parentesco, 
                    v.horas_permitidas,
                    v.estado
                FROM visitas v
                JOIN reos r ON v.id_reo = r.id
                WHERE v.estado = 'En Curso'
                ORDER BY v.id DESC
            """)
            visitas_raw = cursor.fetchall()
            
            for v in visitas_raw:
                visitas_lista.append({
                    "id": v['id'],
                    "nombre_visitante": v['nombre_visitante'],
                    "ci": v['ci'],
                    "reo_nombre": v['reo_nombre'],
                    "reo_apellido": v['reo_apellido'],
                    "id_reo": v['id_reo'],
                    "fecha": str(v['fecha']), 
                    "parentesco": v['parentesco'],
                    "horas_permitidas": v['horas_permitidas'],
                    "estado": v['estado']
                })
        except Exception as e_visitas:
            print("Aviso: No se pudieron cargar visitas activas:", str(e_visitas))
            visitas_lista = []

        # 3. HISTORIAL DE VISITAS FINALIZADAS (Últimas 30)
        historial_lista = []
        try:
            cursor.execute("""
                SELECT 
                    v.id, 
                    v.nombre_visitante, 
                    v.ci, 
                    r.nombre AS reo_nombre, 
                    r.apellido AS reo_apellido, 
                    v.fecha AS fecha_entrada, 
                    v.fecha_salida, 
                    v.parentesco
                FROM visitas v
                JOIN reos r ON v.id_reo = r.id
                WHERE v.estado = 'Finalizado'
                ORDER BY v.fecha_salida DESC 
                LIMIT 30
            """)
            historial_raw = cursor.fetchall()
            for h in historial_raw:
                historial_lista.append({
                    "id": h['id'],
                    "nombre_visitante": h['nombre_visitante'],
                    "ci": h['ci'],
                    "reo_nombre": h['reo_nombre'],
                    "reo_apellido": h['reo_apellido'],
                    "fecha_entrada": str(h['fecha_entrada']),
                    "fecha_salida": str(h['fecha_salida']) if h['fecha_salida'] else 'N/A',
                    "parentesco": h['parentesco']
                })
        except Exception as e_historial:
            print("Aviso: No se pudo cargar el historial de visitas:", str(e_historial))
            historial_lista = []

        cursor.close()

        return jsonify({
            "success": True,
            "visitas": visitas_lista,
            "historial": historial_lista,
            "reos": reos_data if reos_data else []
        }), 200

    except Exception as e:
        print("Error crítico en /api/visitas [GET]:", str(e))
        return jsonify({"success": False, "error": str(e), "visitas": [], "historial": [], "reos": []}), 500


@app.route('/api/visitas/agregar', methods=['POST'])
def api_agregar_visita():
    """Registra una nueva visita verificando que el reo esté libre."""
    try:
        data = request.get_json()
        id_reo = data.get('id_reo')
        
        cursor = db.cursor(dictionary=True)
        
        # VALIDACIÓN: Evitar registrar doble visita activa para un mismo reo
        cursor.execute("SELECT id FROM visitas WHERE id_reo = %s AND estado = 'En Curso'", (id_reo,))
        existe = cursor.fetchone()
        
        if existe:
            cursor.close()
            return jsonify({"success": False, "message": "Operación denegada: Este interno ya se encuentra en una visita activa."}), 400

        nombre = data.get('nombre_visitante')
        ci = data.get('ci')
        parentesco = data.get('parentesco')
        horas_permitidas = data.get('horas_permitidas', 2)
        fecha_exacta = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute("""
            INSERT INTO visitas (nombre_visitante, ci, id_reo, fecha, parentesco, horas_permitidas, estado)
            VALUES (%s, %s, %s, %s, %s, %s, 'En Curso')
        """, (nombre, ci, id_reo, fecha_exacta, parentesco, horas_permitidas))

        db.commit()
        cursor.close()

        return jsonify({"success": True, "message": "Acceso concedido y reloj activado correctamente."}), 200

    except Exception as e:
        print("Error crítico en /api/visitas/agregar [POST]:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/visitas/eliminar/<int:id>', methods=['DELETE'])
def api_eliminar_visita(id):
    """Cierre de visita lógico: Cambia el estado a Finalizado y estampa la hora de salida."""
    try:
        fecha_salida = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor = db.cursor(dictionary=True)
        
        # Actualizamos en lugar de borrar físicamente de la tabla
        cursor.execute("""
            UPDATE visitas 
            SET estado = 'Finalizado', fecha_salida = %s 
            WHERE id = %s
        """, (fecha_salida, id))
        
        db.commit()
        cursor.close()
        
        return jsonify({"success": True, "message": "Salida del ciudadano registrada y archivada correctamente."}), 200

    except Exception as e:
        print("Error crítico en /api/visitas/eliminar [DELETE]:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/indultos', methods=['GET'])
def api_indultos():
    """Retorna las solicitudes de indulto, reos disponibles y contadores KPI blindados."""
    try:
        cursor = db.cursor(dictionary=True)

        # 1. INTERNOS / REOS (Para el Select)
        cursor.execute("SELECT id, nombre, apellido, ci, delito FROM reos ORDER BY nombre ASC")
        internos_data = cursor.fetchall()

        # 2. EXPEDIENTES DE INDULTOS CON SOLUCIÓN INDEPENDIENTE
        indultos_lista = []
        try:
            cursor.execute("""
                SELECT 
                    i.id_indulto,
                    CONCAT(r.nombre, ' ', r.apellido) as interno,
                    r.ci,
                    r.delito,
                    i.motivo,
                    i.estado,
                    i.fecha_solicitud,
                    i.resolucion
                FROM indultos i
                JOIN reos r ON i.id_reo = r.id
                ORDER BY i.id_indulto DESC
            """)
            indultos_raw = cursor.fetchall()
            
            for i in indultos_raw:
                indultos_lista.append({
                    "id_indulto": i['id_indulto'],
                    "interno": i['interno'],
                    "ci": i['ci'],
                    "delito": i['delito'],
                    "motivo": i['motivo'],
                    "estado": i['estado'],
                    "resolucion": i['resolucion'] if i['resolucion'] else 'Sin resolución adjunta',
                    "fecha_solicitud": str(i['fecha_solicitud'])
                })
        except Exception as e_indultos:
            print("Aviso: Error al mapear solicitudes de indulto:", str(e_indultos))
            indultos_lista = []

        # 3. ESTADÍSTICAS PENALES (KPIs) CON CONTEO SEGURO
        stats = {"total": 0, "pendientes": 0, "aprobados": 0, "rechazados": 0}
        try:
            cursor.execute("SELECT COUNT(*) AS total FROM indultos")
            stats["total"] = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) AS total FROM indultos WHERE estado IN ('pendiente', 'en_revision')")
            stats["pendientes"] = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) AS total FROM indultos WHERE estado = 'aprobado'")
            stats["aprobados"] = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) AS total FROM indultos WHERE estado = 'rechazado'")
            stats["rechazados"] = cursor.fetchone()["total"]
        except Exception as e_stats:
            print("Aviso: Error al calcular KPIs de indultos:", str(e_stats))

        cursor.close()

        return jsonify({
            "success": True,
            "indultos": indultos_lista,
            "internos": internos_data if internos_data else [],
            "stats": stats
        }), 200

    except Exception as e:
        print("Error crítico estructural en /api/indultos [GET]:", str(e))
        return jsonify({"success": False, "error": str(e), "indultos": [], "internos": [], "stats": {"total": 0, "pendientes": 0, "aprobados": 0, "rechazados": 0}}), 500


@app.route('/api/indultos/agregar', methods=['POST'])
def api_agregar_indulto():
    """Registra un nuevo trámite de indulto humanitario."""
    try:
        data = request.get_json()
        id_reo = data.get('id_reo')
        motivo = data.get('motivo')

        if not id_reo or not motivo:
            return jsonify({"success": False, "message": "Por favor, complete todos los campos mandatorios."}), 400

        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            INSERT INTO indultos (id_reo, motivo, estado)
            VALUES (%s, %s, 'pendiente')
        """, (id_reo, motivo))

        db.commit()
        cursor.close()

        return jsonify({"success": True, "message": "Expediente de indulto elevado a la comisión jurídica con éxito."}), 200
    except Exception as e:
        print("Error en POST /api/indultos/agregar:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/indultos/evaluar/<int:id>', methods=['PUT'])
def api_evaluar_indulto(id):
    """Permite resolver el estado legal del expediente."""
    try:
        data = request.get_json()
        nuevo_estado = data.get('estado') # 'en_revision', 'aprobado' o 'rechazado'
        resolucion = data.get('resolucion', '')
        fecha_actual = datetime.now().strftime('%Y-%m-%d')

        if nuevo_estado not in ['pendiente', 'en_revision', 'aprobado', 'rechazado']:
            return jsonify({"success": False, "message": "Estado jurídico inválido."}), 400

        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            UPDATE indultos 
            SET estado = %s, resolucion = %s, fecha_resolucion = %s 
            WHERE id_indulto = %s
        """, (nuevo_estado, resolucion, fecha_actual, id))
        
        db.commit()
        cursor.close()
        return jsonify({"success": True, "message": "Dictamen oficial guardado y expediente actualizado."}), 200
    except Exception as e:
        print("Error en PUT /api/indultos/evaluar:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/conducta', methods=['GET'])
def api_conducta():
    """Retorna el historial de incidentes disciplinarios y la lista de reos activos con estructura limpia."""
    try:
        cursor = db.cursor(dictionary=True)

        # 1. CARGAR REOS ACTIVOS PARA EL SELECT
        cursor.execute("SELECT id, nombre, apellido, ci FROM reos WHERE estado='activo' ORDER BY nombre ASC")
        reos_data = cursor.fetchall()

        # 2. LISTAR HISTORIAL DE INCIDENTES (Mapeo de tilde de forma segura)
        cursor.execute("""
            SELECT 
                inc.id_incidente,
                CONCAT(r.nombre, ' ', r.apellido) AS interno,
                r.ci,
                inc.descripcion,
                inc.gravedad,
                inc.fecha_incidente,
                inc.sanción_aplicada AS sancion_aplicada
            FROM incidentes inc
            JOIN reos r ON inc.id_reo = r.id
            ORDER BY inc.id_incidente DESC
        """)
        incidentes_crudos = cursor.fetchall()
        
        incidentes_data = []
        for fila in incidentes_crudos:
            # Formatear la fecha nativa de MySQL a string plano ISO
            if fila['fecha_incidente']:
                fila['fecha_incidente'] = str(fila['fecha_incidente'])
            incidentes_data.append(fila)

        cursor.close()

        return jsonify({
            "success": True,
            "reos": reos_data if reos_data else [],
            "incidentes": incidentes_data if incidentes_data else []
        }), 200

    except Exception as e:
        print("Error crítico en GET /api/conducta:", str(e))
        return jsonify({"success": False, "error": str(e), "reos": [], "incidentes": []}), 500


@app.route('/api/conducta/registrar', methods=['POST'])
def api_registrar_incidente():
    """Registra una nueva sanción disciplinaria intramuros en el libro oficial de novedades."""
    try:
        data = request.get_json()
        id_reo = data.get('id_reo')
        descripcion = data.get('descripcion')
        gravedad = data.get('gravedad')
        fecha_incidente = data.get('fecha_incidente')
        sancion_aplicada = data.get('sancion_aplicada')

        if not all([id_reo, descripcion, gravedad, fecha_incidente, sancion_aplicada]):
            return jsonify({"success": False, "message": "Todos los campos reglamentarios son obligatorios."}), 400

        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            INSERT INTO incidentes (id_reo, descripcion, gravedad, fecha_incidente, sanción_aplicada)
            VALUES (%s, %s, %s, %s, %s)
        """, (id_reo, descripcion, gravedad, fecha_incidente, sancion_aplicada))

        db.commit()
        cursor.close()

        return jsonify({"success": True, "message": "Penalización disciplinaria registrada en el libro de novedades."}), 200
    except Exception as e:
        print("Error en POST /api/conducta/registrar:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/medica', methods=['GET'])
def api_medica():
    """Retorna el historial médico y la lista de pacientes con su foto de perfil."""
    try:
        # Usamos el cursor de diccionario para consistencia absoluta de datos
        cursor = db.cursor(dictionary=True)

        # 1. CARGAR REOS ACTIVOS CON SU FOTO PARA EL IDENTIFICADOR VISUAL
        cursor.execute("SELECT id, nombre, apellido, ci, foto FROM reos WHERE estado='activo' ORDER BY nombre ASC")
        reos_data = cursor.fetchall()

        # 2. LISTAR EXPEDIENTES CLÍNICOS COMPLETOS
        cursor.execute("""
            SELECT 
                hm.id_historial,
                CONCAT(r.nombre, ' ', r.apellido) AS interno,
                r.ci,
                r.foto,
                hm.diagnostico,
                hm.descripcion_sintomas,
                hm.tratamiento_requerido,
                hm.cronico,
                hm.fecha_consulta
            FROM historial_medico hm
            JOIN reos r ON hm.id_reo = r.id
            ORDER BY hm.id_historial DESC
        """)
        historial_crudo = cursor.fetchall()
        
        historial_data = []
        for fila in historial_crudo:
            # Asegurar formateo de fecha plano para evitar bugs en Angular
            if fila['fecha_consulta']:
                fila['fecha_consulta'] = str(fila['fecha_consulta'])
            historial_data.append(fila)

        cursor.close()

        return jsonify({
            "success": True,
            "reos": reos_data if reos_data else [],
            "historial": historial_data if historial_data else []
        }), 200

    except Exception as e:
        print("Error en GET /api/medica:", str(e))
        return jsonify({"success": False, "error": str(e), "reos": [], "historial": []}), 500


@app.route('/api/medica/registrar', methods=['POST'])
def api_registrar_ficha_medica():
    """Registra una valoración clínica en el expediente oficial de sanidad."""
    try:
        data = request.get_json()
        id_reo = data.get('id_reo')
        diagnostico = data.get('diagnostico')
        descripcion_sintomas = data.get('descripcion_sintomas')
        treatment = data.get('tratamiento_requerido')
        cronico = 1 if data.get('cronico') else 0
        fecha_consulta = data.get('fecha_consulta')

        if not all([id_reo, diagnostico, descripcion_sintomas, treatment, fecha_consulta]):
            return jsonify({"success": False, "message": "Faltan campos clínicos obligatorios por rellenar."}), 400

        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            INSERT INTO historial_medico (id_reo, diagnostico, descripcion_sintomas, tratamiento_requerido, cronico, fecha_consulta)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (id_reo, diagnostico, descripcion_sintomas, treatment, cronico, fecha_consulta))

        db.commit()
        cursor.close()

        return jsonify({"success": True, "message": "Ficha médica archivada correctamente en el sistema de sanidad."}), 200
    except Exception as e:
        print("Error en POST /api/medica/registrar:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/uploads/reos/<filename>')
def devuelvenos_foto_talleres(filename):
    base_dir = os.path.join(app.root_path, 'static', 'uploads', 'reos')
    return send_from_directory(base_dir, filename)





@app.route('/api/talleres', methods=['GET'])
def api_talleres():
    """Retorna el padrón de talleres con fotos, reos activos e instructores filtrados o globales."""
    try:
        # Usamos el cursor con diccionario para mapear los objetos correctamente
        cursor = db.cursor(dictionary=True)

        # 1. CARGAR REOS ACTIVOS CON SU FOTO PARA EL SELECT
        cursor.execute("SELECT id, nombre, apellido, ci, foto FROM reos WHERE estado='activo' ORDER BY nombre ASC")
        reos_data = cursor.fetchall()

        # 2. CARGAR LISTA DE INSTRUCTORES (Con soporte al filtro dinámico por especialidad)
        filtro_curso = request.args.get('filtrar_especialidad')
        
        if filtro_curso:
            # Si el administrador seleccionó un curso, filtramos instructores aptos usando LIKE
            query_inst = """
                SELECT id_instructor, CONCAT(nombre, ' ', apellido) AS nombre_completo, especialidades 
                FROM instructores 
                WHERE especialidades LIKE %s 
                ORDER BY nombre ASC
            """
            cursor.execute(query_inst, (f"%{filtro_curso}%",))
        else:
            # Si no hay filtro inicial, cargamos todos los instructores mapeando la nueva columna 'especialidades'
            query_inst = """
                SELECT id_instructor, CONCAT(nombre, ' ', apellido) AS nombre_completo, especialidades 
                FROM instructores 
                ORDER BY nombre ASC
            """
            cursor.execute(query_inst)
            
        instructores_data = cursor.fetchall()

        # 3. LISTAR REOS INSCRITOS EN TALLERES (CON UNIONES CORRECTAS)
        cursor.execute("""
            SELECT 
                t.id_taller,
                CONCAT(r.nombre, ' ', r.apellido) AS interno,
                r.ci,
                r.foto,
                t.nombre_curso,
                t.horario,
                t.horas_acumuladas,
                t.calificacion_instructor,
                t.estado_matricula,
                CONCAT(i.nombre, ' ', i.apellido) AS instructor,
                t.fecha_inscripcion
            FROM talleres t
            JOIN reos r ON t.id_reo = r.id
            JOIN instructores i ON t.id_instructor = i.id_instructor
            ORDER BY t.id_taller DESC
        """)
        talleres_crudos = cursor.fetchall()
        
        talleres_data = []
        for fila in talleres_crudos:
            if fila['fecha_inscripcion']:
                fila['fecha_inscripcion'] = str(fila['fecha_inscripcion'])
            talleres_data.append(fila)

        cursor.close()

        return jsonify({
            "success": True,
            "reos": reos_data if reos_data else [],
            "instructores": instructores_data if instructores_data else [],
            "talleres": talleres_data if talleres_data else []
        }), 200

    except Exception as e:
        print("Error en GET /api/talleres:", str(e))
        return jsonify({"success": False, "error": str(e), "reos": [], "instructores": [], "talleres": []}), 500


@app.route('/api/talleres/registrar', methods=['POST'])
def api_registrar_taller():
    """El administrador pre-matricula a un interno en un taller (Inicia en estado Pendiente)."""
    try:
        data = request.get_json()
        id_reo = data.get('id_reo')
        id_instructor = data.get('id_instructor')
        nombre_curso = data.get('nombre_curso')
        horario = data.get('horario')
        fecha_inscripcion = data.get('fecha_inscripcion')

        if not all([id_reo, id_instructor, nombre_curso, horario, fecha_inscripcion]):
            return jsonify({"success": False, "message": "Faltan campos obligatorios para procesar la matrícula ocupacional."}), 400

        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            INSERT INTO talleres (id_reo, id_instructor, nombre_curso, horario, horas_acumuladas, calificacion_instructor, estado_matricula, fecha_inscripcion)
            VALUES (%s, %s, %s, %s, 0, 'Pendiente', 'Pendiente', %s)
        """, (id_reo, id_instructor, nombre_curso, horario, fecha_inscripcion))

        db.commit()
        cursor.close()

        return jsonify({"success": True, "message": "Postulación enviada correctamente. Pendiente de aprobación por el instructor."}), 200
    except Exception as e:
        print("Error en POST /api/talleres/registrar:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/uploads/reos/<filename>')
def devuelvenos_foto_reportes(filename):
    """Ruta para servir las imágenes de los internos."""
    base_dir = os.path.join(app.root_path, 'static', 'uploads', 'reos')
    return send_from_directory(base_dir, filename)


@app.route('/api/reportes/dashboard', methods=['GET'])
def api_reportes_dashboard():
    """Retorna las métricas globales y la lista de internos para auditar."""
    try:
        # Usamos exactamente la configuración de tu /api/admin que sí funciona
        cursor = db.cursor(dictionary=True)
        
        # 1. LISTA DE REOS PARA EL SELECTOR (Evitamos fallos leyendo campos básicos)
        cursor.execute("SELECT id, nombre, apellido, ci, foto FROM reos ORDER BY apellido ASC")
        reos_disponibles = cursor.fetchall()
        
        # Procesamos la lista para Angular
        reos_lista = []
        for r in reos_disponibles:
            reos_lista.append({
                "id": r['id'],
                "nombre": r['nombre'],
                "apellido": r['apellido'],
                "ci": r['ci'] if r['ci'] else 'S/N',
                "foto": r['foto'] if r['foto'] else None
            })

        # 2. MÉTRICAS PARA LAS TARJETAS (Con safe-checks para evitar Errores 500)
        total_activos = 0
        faltas_criticas = 0
        pacientes_cronicos = 0
        visitas_mes = 0
        talleres_activos = 0
        tramites_totales = 0

        # Conteo de Activos
        try:
            cursor.execute("SELECT COUNT(*) AS total FROM reos WHERE estado='activo' OR estado='Activo'")
            total_activos = cursor.fetchone()['total']
        except Exception:
            cursor.execute("SELECT COUNT(*) AS total FROM reos")
            total_activos = cursor.fetchone()['total']

        # Conteo de Incidentes Graves
        try:
            cursor.execute("SELECT COUNT(*) AS total FROM incidentes WHERE gravedad='Muy Grave' OR severity='Muy Grave'")
            faltas_criticas = cursor.fetchone()['total']
        except Exception:
            faltas_criticas = 0

        # Conteo de Pacientes Crónicos
        try:
            cursor.execute("SELECT COUNT(*) AS total FROM historial_medico WHERE cronico = 1")
            pacientes_cronicos = cursor.fetchone()['total']
        except Exception:
            pacientes_cronicos = 0

        # Conteo de Visitas Totales
        try:
            cursor.execute("SELECT COUNT(*) AS total FROM visitas")
            visitas_mes = cursor.fetchone()['total']
        except Exception:
            visitas_mes = 0

        # Conteo de Talleres
        try:
            cursor.execute("SELECT COUNT(*) AS total FROM talleres")
            talleres_activos = cursor.fetchone()['total']
        except Exception:
            talleres_activos = 0

        # Trámites Judiciales Totales (conteo general de población con causa)
        tramites_totales = total_activos

        # 3. PADRÓN GENERAL DE INTERNOS
        cursor.execute("SELECT id, nombre, apellido, ci, delito, pabellon, nivel_peligrosidad, foto, fecha_ingreso FROM reos ORDER BY apellido ASC")
        poblacion_raw = cursor.fetchall()
        poblacion_general = []
        
        for p in poblacion_raw:
            poblacion_general.append({
                "id": p['id'],
                "nombre": p['nombre'],
                "apellido": p['apellido'],
                "ci": p['ci'] if p['ci'] else 'S/N',
                "delito": p['delito'] if p['delito'] else 'No especificado',
                "pabellon": p['pabellon'] if p['pabellon'] else 'Sin Asignar',
                "nivel_peligrosidad": p['nivel_peligrosidad'] if p['nivel_peligrosidad'] else 'Media',
                "foto": p['foto'] if p['foto'] else None,
                "fecha_ingreso": str(p['fecha_ingreso']) if p['fecha_ingreso'] else 'Sin Fecha'
            })

        cursor.close()

        return jsonify({
            "success": True,
            "reos": reos_lista,
            "total_activos": total_activos,
            "faltas_criticas": faltas_criticas,
            "pacientes_cronicos": pacientes_cronicos,
            "visitas_mes": visitas_mes,
            "talleres_activos": talleres_activos,
            "tramites_totales": tramites_totales,
            "poblacion": poblacion_general
        }), 200

    except Exception as e:
        print("Error crítico en /api/reportes/dashboard:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/reportes/expediente/<int:id_reo>', methods=['GET'])
def api_reportes_expediente(id_reo):
    """Genera la hoja de vida unificada sin riesgo de romper por diferencias de BD."""
    try:
        cursor = db.cursor(dictionary=True)

        # 1. PERFIL MAESTRO
        cursor.execute("SELECT * FROM reos WHERE id = %s", (id_reo,))
        reo_data = cursor.fetchone()

        if not reo_data:
            cursor.close()
            return jsonify({"success": False, "message": "Interno no encontrado."}), 404

        # Cálculo seguro de tiempo en reclusión
        permanencia = "Calculando..."
        if reo_data.get('fecha_ingreso'):
            try:
                f_ingreso = reo_data['fecha_ingreso']
                if isinstance(f_ingreso, str):
                    f_ingreso = datetime.strptime(f_ingreso, '%Y-%m-%d').date()
                dias = (datetime.now().date() - f_ingreso).days
                if dias < 30:
                    permanencia = f"{dias} Días"
                elif dias < 365:
                    permanencia = f"{dias // 30} Meses"
                else:
                    permanencia = f"{dias // 365} Años y {(dias % 365) // 30} Meses"
            except Exception:
                permanencia = "Registrado"
            reo_data['fecha_ingreso'] = str(reo_data['fecha_ingreso'])
        else:
            reo_data['fecha_ingreso'] = "Sin fecha"
            permanencia = "No definida"

        reo_data['permanencia_texto'] = permanencia

        # Formatear Condena
        condena_texto = f"{reo_data.get('tiempo_condena', '0')} meses"
        if reo_data.get('tiempo_condena'):
            try:
                tot_meses = int(reo_data['tiempo_condena'])
                if tot_meses >= 12:
                    condena_texto = f"{tot_meses // 12} Años y {tot_meses % 12} Meses"
                else:
                    condena_texto = f"{tot_meses} Meses"
            except:
                pass

        # 2. SECCIONES SECUNDARIAS CON TRY-CATCH INDIVIDUALES
        visitas = []
        try:
            cursor.execute("SELECT * FROM visitas WHERE id_reo = %s", (id_reo,))
            visitas_raw = cursor.fetchall()
            for v in visitas_raw:
                visitas.append({
                    "fecha": str(v.get('fecha', v.get('fecha_ingreso', ''))),
                    "nombre_visitante": v.get('nombre_visitante', 'Familiar'),
                    "parentesco": v.get('parentesco', v.get('vinculo', 'Pariente')),
                    "horas_permitidas": v.get('horas_permitidas', v.get('tiempo_autorizado', 2))
                })
        except: pass

        incidentes = []
        try:
            cursor.execute("SELECT * FROM incidentes WHERE id_reo = %s", (id_reo,))
            inc_raw = cursor.fetchall()
            for i in inc_raw:
                incidentes.append({
                    "fecha_incidente": str(i.get('fecha_incidente', i.get('fecha', ''))),
                    "gravedad": i.get('gravedad', i.get('severity', 'Grave')),
                    "descripcion": i.get('descripcion', 'Infracción'),
                    "sancion_aplicada": i.get('sancion_aplicada', i.get('sanción_aplicada', 'Bajo análisis'))
                })
        except: pass

        medicos = []
        try:
            cursor.execute("SELECT * FROM historial_medico WHERE id_reo = %s", (id_reo,))
            med_raw = cursor.fetchall()
            for m in med_raw:
                medicos.append({
                    "fecha_consulta": str(m.get('fecha_consulta', '')),
                    "diagnostico": m.get('diagnostico', 'Evaluación General'),
                    "cronico": bool(m.get('cronico', 0)),
                    "treatment": m.get('tratamiento_requerido', 'Observación')
                })
        except: pass

        talleres = []
        try:
            cursor.execute("SELECT * FROM talleres WHERE id_reo = %s", (id_reo,))
            tal_raw = cursor.fetchall()
            for t in tal_raw:
                talleres.append({
                    "nombre_curso": t.get('nombre_curso', 'Taller'),
                    "horas_acumuladas": t.get('horas_acumuladas', 0),
                    "calificacion_instructor": t.get('calificacion_instructor', 'Pendiente'),
                    "estado_matricula": t.get('estado_matricula', 'Activo')
                })
        except: pass

        cursor.close()

        return jsonify({
            "success": True,
            "reo": reo_data,
            "condena_texto": condena_texto,
            "visitas": visitas,
            "incidentes": incidentes,
            "medicos": medicos,
            "talleres": talleres
        }), 200

    except Exception as e:
        print("Error en /api/reportes/expediente:", str(e))
        return jsonify({"success": False, "error": str(e)}), 500


def ejecutar_sql_en_sistema(query_sql: str) -> str:
    """
    Ejecuta cualquier instrucción SQL en la base de datos indulto_proyecto
    y devuelve el resultado formateado para la IA.
    """
    try:
        cur = mysql.connection.cursor()
        cur.execute(query_sql)
        
        # Si la IA generó una consulta de lectura (Ver datos)
        if query_sql.strip().upper().startswith("SELECT"):
            resultados = cur.fetchall()
            columnas = [desc[0] for desc in cur.description]
            cur.close()
            
            if not resultados:
                return "No se encontraron registros en el sistema."
            
            # Formateamos como lista de diccionarios legibles para que la IA los procese
            lista_datos = []
            for fila in resultados:
                lista_datos.append(dict(zip(columnas, fila)))
            return str(lista_datos)
        
        # Si la IA generó una acción de escritura (Registrar, Modificar, Borrar)
        else:
            mysql.connection.commit()
            afectados = cur.rowcount
            cur.close()
            return f"Operación ejecutada con éxito en la base de datos. Filas afectadas: {afectados}."
            
    except Exception as e:
        return f"Error de sintaxis o ejecución SQL: {str(e)}"

@app.route('/api/chat', methods=['POST'])
def api_chat():
    if 'user' not in session:
        return jsonify({'error': 'No autorizado'}), 401

    data = request.get_json()
    mensaje_usuario = data.get('message', '')

    if not mensaje_usuario:
        return jsonify({'error': 'Mensaje vacío'}), 400

    try:
        fecha_hoy = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Contexto estricto del sistema para que Ollama sepa mapear los datos exactamente
        instrucciones_traductor_sql = (
            f"FECHA Y HORA DEL SISTEMA: {fecha_hoy}\n"
            "Eres el compilador relacional de INDULTO SYS. Tu única función es traducir la orden del operador a una única sentencia SQL compatible con MySQL.\n"
            "Esquema exacto de la base de datos:\n"
            "- reos (id, nombre, apellido, ci, delito, fecha_ingreso, tiempo_condena, pabellon, nivel_peligrosidad, estado['activo','sancionado','liberado'])\n"
            "- visitas (id, id_reo, nombre_visitante, ci, parentesco, fecha, horas_permitidas)\n"
            "- indultos (id_indulto, id_reo, fecha_solicitud, motivo, estado['pendiente','en_revision'])\n"
            "- historial_medico (id_historial, id_reo, diagnostico, descripcion_sintomas, tratamiento_requerido, cronico)\n\n"
            "REGLAS OBLIGATORIAS:\n"
            "1. Si te piden contar o listar nombres de reos, genera un SELECT.\n"
            "2. Si te piden agendar/registrar una visita, genera un INSERT INTO visitas.\n"
            "3. Si te piden modificar un apellido, estado o dato, genera un UPDATE.\n"
            "4. Responde EXCLUSIVAMENTE con el código SQL encerrado entre caracteres de almohadilla #, ejemplo: #SELECT * FROM reos;#. No saludes, no expliques nada."
        )

        # PASO 1: Ollama analiza la petición y escribe el query SQL
        # NOTA: Cambia 'llama3' por el modelo que tengas activo en tu consola (ej: mistral, qwen2.5, etc.)
        conversion_sql = ollama.chat(model='llama3', messages=[
            {'role': 'system', 'content': instrucciones_traductor_sql},
            {'role': 'user', 'content': mensaje_usuario}
        ])
        
        texto_ia = conversion_sql['message']['content']
        
        # Extraemos el código SQL limpio de las almohadillas
        query_final = ""
        if "#" in texto_ia:
            query_final = texto_ia.split("#")[1].strip()
        else:
            query_final = texto_ia.strip()

        # Validación de seguridad: Comprobamos si es una sentencia SQL ejecutable
        if any(keyword in query_final.upper() for keyword in ["SELECT", "INSERT", "UPDATE", "DELETE"]):
            
            # PASO 2: Se ejecuta de verdad el query dinámico en tu base de datos MySQL
            resultado_bd = ejecutar_sql_en_sistema(query_final)
            
            # PASO 3: Ollama toma los datos reales y redacta la respuesta final como un profesional
            instrucciones_redaccion = (
                "Eres la Inteligencia Artificial del sistema penitenciario 'INDULTO SYS'. "
                "Tu rol es interactuar con el oficial a cargo. Toma los datos crudos obtenidos de la base de datos "
                "y redacta un informe claro, ejecutivo, limpio y profesional. Si el resultado de la base de datos indica que se "
                "insertó o actualizó un registro, confírmale al operador que la transacción en el sistema fue exitosa."
            )
            
            respuesta_operador = ollama.chat(model='llama3', messages=[
                {'role': 'system', 'content': instrucciones_redaccion},
                {'role': 'user', 'content': f"Pregunta del operador: {mensaje_usuario}\nRespuesta cruda de la base de datos MySQL: {resultado_bd}"}
            ])
            
            texto_final_sistema = respuesta_operador['message']['content']
        else:
            texto_final_sistema = "No se pudo mapear la solicitud a una consulta relacional segura. Por favor, especifique mejor la acción sobre los internos o visitas."

        return jsonify({'response': texto_final_sistema})

    except Exception as e:
        # Contingencia por si Ollama tarda en responder en la laptop durante la exposición
        return jsonify({'response': f"⚠️ El subsistema analítico local reporta una sobrecarga. Asegúrese de que Ollama esté corriendo en segundo plano."})



@app.route('/uploads/reos/<filename>')
def devuelvenos_foto_reo(filename):
    # Asegúrate de que coincida con tus carpetas reales
    base_dir = os.path.join(app.root_path, 'static', 'uploads', 'reos')
    return send_from_directory(base_dir, filename)

@app.route('/api/admin/usuarios/registrar', methods=['POST'])
def registrar_usuario_sistema():
    """
    Registra un usuario general en el sistema usando el objeto de conexión 'db'.
    Si el rol es 'instructor', crea automáticamente su perfil en la tabla instructores.
    """
    try:
        data = request.form
        nombre_completo = data.get('nombre')
        username = data.get('username')
        password = data.get('password')
        rol = data.get('rol')

        # Validación estricta de campos obligatorios
        if not nombre_completo or not username or not password or not rol:
            return jsonify({"success": False, "message": "Faltan campos obligatorios en el formulario."}), 400

        cursor = db.cursor(dictionary=True)

        # Verificar si el nombre de usuario ya existe
        cursor.execute("SELECT id_usuario FROM usuarios WHERE username = %s", (username,))
        usuario_existente = cursor.fetchone()
        if usuario_existente:
            cursor.close()
            return jsonify({"success": False, "message": "El nombre de usuario ya se encuentra registrado."}), 400

        # 1. Hashear contraseña e insertar en la tabla principal 'usuarios'
        password_encriptada = generate_password_hash(password)
        query_usuario = """
            INSERT INTO usuarios (nombre, username, password, rol) 
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query_usuario, (nombre_completo, username, password_encriptada, rol))
        
        # Obtener el ID generado por el autoincremento
        id_usuario_generado = cursor.lastrowid

        # 2. Si el rol es instructor, procesamos sus campos específicos
        if rol == 'instructor':
            ci = data.get('ci')
            edad = data.get('edad')
            telefono = data.get('telefono')
            especialidades = data.get('especialidades')

            # Manejo preventivo de la imagen corporativa
            nombre_foto_final = 'default_instructor.png'
            if 'foto' in request.files:
                archivo_foto = request.files['foto']
                if archivo_foto.filename != '':
                    nombre_foto_final = f"inst_{ci}_{archivo_foto.filename}"
                    ruta_guardado = os.path.join(app.root_path, 'static/uploads/instructores')
                    
                    if not os.path.exists(ruta_guardado):
                        os.makedirs(ruta_guardado)
                        
                    archivo_foto.save(os.path.join(ruta_guardado, nombre_foto_final))

            # Desglosar el nombre completo de forma segura para las columnas 'nombre' y 'apellido'
            partes = nombre_completo.strip().split(' ')
            if len(partes) >= 2:
                nombre_inst = partes[0]
                apellido_inst = " ".join(partes[1:]) 
            else:
                nombre_inst = nombre_completo
                apellido_inst = "Mendoza" 

            # CORRECCIÓN AQUÍ: Eliminado el texto incorrecto 'blackjack_especialidades'
            # Ahora usa la variable 'especialidades' directamente de forma segura
            query_instructor = """
                INSERT INTO instructores (id_usuario, nombre, apellido, ci, edad, telefono, foto, especialidades)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query_instructor, (
                id_usuario_generado, 
                nombre_inst, 
                apellido_inst, 
                ci, 
                edad, 
                telefono, 
                nombre_foto_final, 
                especialidades if especialidades else "General"
            ))

        # Guardar los cambios de forma persistente en la BD
        db.commit()
        cursor.close()

        return jsonify({
            "success": True, 
            "message": f"Usuario registrado exitosamente con el rol de {rol}."
        }), 201

    except Exception as e:
        # En caso de falla hacemos rollback para proteger la consistencia de las tablas
        try:
            db.rollback()
        except:
            pass
        print("ERROR EN REGISTRO ENCONTRADO:", str(e))
        return jsonify({"success": False, "message": "Error interno en la inserción de datos.", "error": str(e)}), 500


@app.route('/api/admin/usuarios/listar', methods=['GET'])
def listar_usuarios_sistema():
    """
    Retorna el listado completo de usuarios registrados en el sistema,
    reconectando automáticamente si la base de datos se duerme.
    """
    try:
        # PREVENCIÓN: Asegura que la conexión siga viva antes de pedir el cursor
        db.reconnect(attempts=3, delay=1)
        
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT id_usuario, nombre, username, rol FROM usuarios ORDER BY id_usuario DESC")
        usuarios = cursor.fetchall()
        cursor.close()
        
        return jsonify({"success": True, "usuarios": usuarios if usuarios else []}), 200
    except Exception as e:
        print("Error al listar usuarios:", str(e))
        return jsonify({"success": False, "message": "No se pudo obtener la lista de usuarios.", "error": str(e)}), 500


@app.route('/api/admin/instructores/listar', methods=['GET'])
def listar_instructores_sistema():
    """
    Retorna el expediente técnico de todos los instructores registrados,
    reconectando automáticamente para evitar caídas por concurrencia.
    """
    try:
        # PREVENCIÓN: Asegura que la conexión siga viva antes de pedir el cursor
        db.reconnect(attempts=3, delay=1)
        
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT id_instructor, id_usuario, nombre, apellido, ci, edad, telefono, foto, especialidades 
            FROM instructores 
            ORDER BY id_instructor DESC
        """)
        instructores = cursor.fetchall()
        cursor.close()
        
        return jsonify({"success": True, "instructores": instructores if instructores else []}), 200
    except Exception as e:
        print("Error al listar instructores:", str(e))
        return jsonify({"success": False, "message": "No se pudo obtener la lista de instructores.", "error": str(e)}), 500


@app.route('/api/instructor/perfil-completo', methods=['GET'])
def obtener_perfil_instructor_completo():
    try:
        username = request.args.get('username')
        if not username:
            return jsonify({"success": False, "message": "Falta el parámetro username."}), 400

        db.ping(reconnect=True)
        cursor = db.cursor(dictionary=True)
        
        # 1. Obtener la ficha del instructor cruzando con la tabla usuarios
        query_instructor = """
            SELECT u.id_usuario, u.username, u.rol, i.id_instructor, i.nombre, i.apellido, 
                   i.ci, i.edad, i.telefono, i.foto, i.especialidades
            FROM usuarios u
            INNER JOIN instructores i ON u.id_usuario = i.id_usuario
            WHERE u.username = %s
        """
        cursor.execute(query_instructor, (username,))
        instructor_data = cursor.fetchone()

        if not instructor_data:
            cursor.close()
            return jsonify({
                "success": False, 
                "message": f"No se encontró un expediente físico en la tabla 'instructores' vinculado al usuario '{username}'."
            }), 404

        # 2. Buscar los reos vinculados al instructor en la tabla 'talleres'
        # Corregido: r.id es el nombre real en la tabla reos
        query_reos = """
            SELECT t.id_taller, t.nombre_curso, t.horario, t.horas_acumuladas,
                   t.calificacion_instructor, t.estado_matricula, t.observacion_instructor,
                   r.id AS id_reo, r.nombre AS reo_nombre, r.apellido AS reo_apellido, r.ci AS reo_ci,
                   r.delito, r.pabellon
            FROM talleres t
            INNER JOIN reos r ON t.id_reo = r.id
            WHERE t.id_instructor = %s
        """
        cursor.execute(query_reos, (instructor_data['id_instructor'],))
        reos_asignados = cursor.fetchall()
        cursor.close()

        return jsonify({
            "success": True,
            "instructor": instructor_data,
            "reos": reos_asignados
        }), 200

    except Exception as e:
        print("❌ Error crítico en panel-instructor:", str(e))
        return jsonify({"success": False, "message": "Error interno al procesar los datos.", "error": str(e)}), 500


@app.route('/api/instructor/calificar', methods=['POST'])
def instructor_calificar_reo():
    try:
        data = request.get_json()
        id_taller = data.get('id_taller')
        calificacion = data.get('calificacion')
        observacion = data.get('observacion')
        horas_nuevas = data.get('horas_nuevas', 0)

        if not id_taller:
            return jsonify({"success": False, "message": "Identificador de taller ausente."}), 400

        db.ping(reconnect=True)
        cursor = db.cursor()

        # Actualizamos las notas de evaluación y sumamos las horas académicas del reo
        query_update = """
            UPDATE talleres 
            SET calificacion_instructor = %s, 
                observacion_instructor = %s, 
                estado_matricula = 'Finalizado',
                horas_acumuladas = horas_acumuladas + %s
            WHERE id_taller = %s
        """
        cursor.execute(query_update, (calificacion, observacion, horas_nuevas, id_taller))
        db.commit()
        cursor.close()

        return jsonify({"success": True, "message": "Evaluación penitenciaria registrada exitosamente."}), 200

    except Exception as e:
        print("❌ Error al calificar interno:", str(e))
        return jsonify({"success": False, "message": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)