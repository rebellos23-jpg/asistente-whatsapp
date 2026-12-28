"""Rebellos Tattoos Ink · Página web, cotizador y asistente de WhatsApp.

Ejecutar en local:
    .venv/bin/python app.py
y abrir http://127.0.0.1:5000
"""

import hmac
import re
from datetime import date, datetime, timedelta
from functools import wraps
from urllib.parse import urlparse

from flask import (
    Flask,
    Response,
    abort,
    jsonify,
    render_template,
    request,
    send_file,
)

from config import config
from services import archivos as servicio_archivos
from services import datos
from services.asistente import responder
from services.whatsapp import configurado as whatsapp_configurado
from services.whatsapp import enviar_texto, extraer_mensajes

app = Flask(__name__, template_folder="web/templates", static_folder="web/static")
app.config["MAX_CONTENT_LENGTH"] = 46 * 1024 * 1024  # 5 fotos de hasta 8 MB + formulario
app.json.ensure_ascii = False


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def _url_whatsapp(estudio):
    """Link wa.me del estudio (vacío si aún no hay número configurado)."""
    numero = config.WHATSAPP_NUMERO_PUBLICO or estudio.get("whatsapp", "")
    digitos = re.sub(r"\D", "", str(numero))
    if not digitos:
        return ""
    if len(digitos) == 10:  # número local de México
        digitos = "52" + digitos
    return f"https://wa.me/{digitos}"


def _solo_digitos(valor):
    return re.sub(r"\D", "", str(valor or ""))


def _fecha_bonita(valor):
    """'2026-12-27 14:05:00' -> '27/12/2026 14:05'."""
    try:
        return datetime.strptime(valor, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return valor or ""


app.add_template_filter(_fecha_bonita, "fecha_bonita")


@app.context_processor
def _contexto_global():
    return {"anio": date.today().year}


@app.after_request
def _cabeceras_seguridad(respuesta):
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    respuesta.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return respuesta


@app.errorhandler(413)
def _demasiado_grande(_error):
    if request.path.startswith("/api/"):
        return (
            jsonify(
                ok=False,
                error="Las fotos pesan demasiado en total. Sube como máximo 5 imágenes de hasta 8 MB cada una.",
            ),
            413,
        )
    return "El archivo es demasiado grande.", 413


# ---------------------------------------------------------------------------
# Página principal
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    estudio = datos.cargar_estudio()
    artistas = datos.cargar_artistas()
    galeria = datos.cargar_galeria()
    preguntas = datos.cargar_preguntas()

    manana = date.today() + timedelta(days=1)
    fecha_max = date.today() + timedelta(days=365)

    return render_template(
        "index.html",
        estudio=estudio,
        artistas=artistas,
        galeria_estudio=[g for g in galeria if g.get("categoria") == "estudio"],
        galeria_tatuajes=[g for g in galeria if g.get("categoria") == "tatuajes"],
        galeria_rotulacion=[g for g in galeria if g.get("categoria") == "rotulacion"],
        galeria_amigos=[g for g in galeria if g.get("categoria") == "amigos"],
        preguntas=preguntas,
        horas_cita=estudio.get("horas_cita", []),
        experiencia_opciones=estudio.get("experiencia_opciones", []),
        whatsapp_url=_url_whatsapp(estudio),
        fecha_min=manana.isoformat(),
        fecha_max=fecha_max.isoformat(),
        horas_texto=estudio.get("horario_texto", ""),
    )


@app.route("/salud")
def salud():
    return jsonify(
        ok=True,
        ia_activa=config.IA_ACTIVA,
        whatsapp_configurado=whatsapp_configurado(),
    )


# ---------------------------------------------------------------------------
# API: cotizaciones / citas
# ---------------------------------------------------------------------------

def _validar_cotizacion(estudio):
    """Lee y valida el formulario de cotización. Devuelve (datos, errores)."""
    formulario = request.form
    errores = {}
    datos_salida = {}

    tipo = (formulario.get("tipo") or "cotizacion").strip()
    if tipo not in ("cotizacion", "cita"):
        errores["tipo"] = "Elige si quieres cotizar o agendar una cita."
    datos_salida["tipo"] = tipo

    nombre = (formulario.get("nombre") or "").strip()
    if len(nombre) < 2:
        errores["nombre"] = "Escribe tu nombre completo."
    elif len(nombre) > 80:
        errores["nombre"] = "El nombre es demasiado largo (máximo 80 caracteres)."
    datos_salida["nombre"] = nombre

    whatsapp = _solo_digitos(formulario.get("whatsapp"))
    if not 8 <= len(whatsapp) <= 15:
        errores["whatsapp"] = "Escribe tu número de WhatsApp (10 dígitos si estás en México)."
    datos_salida["whatsapp"] = whatsapp

    instagram = (formulario.get("instagram") or "").strip().lstrip("@")
    if len(instagram) > 60:
        errores["instagram"] = "El usuario de Instagram es demasiado largo."
    datos_salida["instagram"] = instagram

    for campo, clave in (
        ("estilo", "estilos"),
        ("color", "colores"),
        ("tamano", "tamanos"),
        ("zona", "zonas"),
    ):
        valor = (formulario.get(campo) or "").strip()
        if valor not in estudio.get(clave, []):
            errores[campo] = "Elige una opción de la lista."
        datos_salida[campo] = valor

    descripcion = (formulario.get("descripcion") or "").strip()
    if len(descripcion) < 10:
        errores["descripcion"] = "Cuéntanos un poco más de tu idea (mínimo 10 caracteres)."
    elif len(descripcion) > 1200:
        errores["descripcion"] = "La descripción es demasiado larga (máximo 1200 caracteres)."
    datos_salida["descripcion"] = descripcion

    if tipo == "cita":
        fecha_texto = (formulario.get("fecha") or "").strip()
        try:
            fecha = date.fromisoformat(fecha_texto)
            if fecha < date.today() + timedelta(days=1):
                errores["fecha"] = "Elige una fecha a partir de mañana."
            elif fecha > date.today() + timedelta(days=365):
                errores["fecha"] = "Elige una fecha dentro del próximo año."
        except ValueError:
            errores["fecha"] = "Elige la fecha en la que te gustaría tu cita."
        datos_salida["fecha_preferida"] = fecha_texto

        hora = (formulario.get("hora") or "").strip()
        if hora not in estudio.get("horas_cita", []):
            errores["hora"] = "Elige un horario preferido."
        datos_salida["hora_preferida"] = hora

        adelanto = (formulario.get("adelanto") or "").lower() in ("1", "on", "true", "si", "sí")
        if not adelanto:
            errores["adelanto"] = (
                "Para agendar debes aceptar el aviso del adelanto de "
                f"{estudio.get('adelanto', {}).get('simbolo', '$')}"
                f"{estudio.get('adelanto', {}).get('monto', 200)}."
            )
        datos_salida["adelanto_aceptado"] = adelanto
    else:
        datos_salida["fecha_preferida"] = ""
        datos_salida["hora_preferida"] = ""
        datos_salida["adelanto_aceptado"] = False

    archivos = [a for a in request.files.getlist("archivos") if a and a.filename]
    if len(archivos) > servicio_archivos.MAX_ARCHIVOS:
        errores["archivos"] = f"Puedes subir como máximo {servicio_archivos.MAX_ARCHIVOS} fotos."

    return datos_salida, errores


@app.route("/api/cotizaciones", methods=["POST"])
def api_cotizaciones():
    # Campo trampa para robots de spam: si viene lleno, no guardamos nada.
    if (request.form.get("empresa") or "").strip():
        return jsonify(ok=True, folio=datos.nuevo_folio("COT")), 201

    estudio = datos.cargar_estudio()
    datos_salida, errores = _validar_cotizacion(estudio)
    if errores:
        primero = next(iter(errores.values()))
        return jsonify(ok=False, error=primero, errores=errores), 400

    folio = datos.nuevo_folio("COT")
    archivos = [a for a in request.files.getlist("archivos") if a and a.filename]
    try:
        guardadas = servicio_archivos.guardar_referencias(archivos, folio)
    except servicio_archivos.ArchivoInvalido as error:
        return jsonify(ok=False, error=str(error), errores={"archivos": str(error)}), 400

    try:
        datos.guardar_cotizacion(datos_salida, guardadas, folio=folio)
    except Exception as error:  # pragma: no cover
        servicio_archivos.borrar_carpeta(folio)
        print(f"[cotizaciones] No se pudo guardar: {error}")
        return (
            jsonify(ok=False, error="No pudimos guardar tu solicitud. Inténtalo de nuevo en un momento."),
            500,
        )

    return (
        jsonify(
            ok=True,
            folio=folio,
            mensaje="Recibimos tu solicitud. Te responderemos por WhatsApp.",
        ),
        201,
    )


# ---------------------------------------------------------------------------
# API: postulaciones para unirse al equipo
# ---------------------------------------------------------------------------

@app.route("/api/postulaciones", methods=["POST"])
def api_postulaciones():
    entrada = request.get_json(silent=True) or {}
    if (entrada.get("empresa") or "").strip():
        return jsonify(ok=True, folio=datos.nuevo_folio("EQ")), 201

    estudio = datos.cargar_estudio()
    errores = {}

    nombre = str(entrada.get("nombre") or "").strip()
    if len(nombre) < 2:
        errores["nombre"] = "Escribe tu nombre completo."
    elif len(nombre) > 80:
        errores["nombre"] = "El nombre es demasiado largo."

    whatsapp = _solo_digitos(entrada.get("whatsapp"))
    if not 8 <= len(whatsapp) <= 15:
        errores["whatsapp"] = "Escribe tu número de WhatsApp (10 dígitos si estás en México)."

    instagram = str(entrada.get("instagram") or "").strip().lstrip("@")
    if len(instagram) > 60:
        errores["instagram"] = "El usuario de Instagram es demasiado largo."

    portafolio = str(entrada.get("portafolio") or "").strip()
    if portafolio:
        if len(portafolio) > 250:
            errores["portafolio"] = "El link es demasiado largo."
        else:
            if not re.match(r"^https?://", portafolio, re.I):
                portafolio = "https://" + portafolio
            partes = urlparse(portafolio)
            if partes.scheme not in ("http", "https") or "." not in (partes.netloc or ""):
                errores["portafolio"] = "Escribe un link válido, por ejemplo https://instagram.com/tuuser"

    estilos = str(entrada.get("estilos") or "").strip()
    if not 2 <= len(estilos) <= 150:
        errores["estilos"] = "Cuéntanos qué estilos dominas."

    experiencia = str(entrada.get("experiencia") or "").strip()
    if experiencia not in estudio.get("experiencia_opciones", []):
        errores["experiencia"] = "Elige tu experiencia."

    mensaje = str(entrada.get("mensaje") or "").strip()
    if len(mensaje) < 15:
        errores["mensaje"] = "Cuéntanos un poco más de ti y de tu trabajo (mínimo 15 caracteres)."
    elif len(mensaje) > 1000:
        errores["mensaje"] = "El mensaje es demasiado largo (máximo 1000 caracteres)."

    if errores:
        return jsonify(ok=False, error=next(iter(errores.values())), errores=errores), 400

    try:
        folio = datos.guardar_postulacion(
            {
                "nombre": nombre,
                "whatsapp": whatsapp,
                "instagram": instagram,
                "portafolio": portafolio,
                "estilos": estilos,
                "experiencia": experiencia,
                "mensaje": mensaje,
            }
        )
    except Exception as error:  # pragma: no cover
        print(f"[postulaciones] No se pudo guardar: {error}")
        return jsonify(ok=False, error="No pudimos guardar tu postulación. Inténtalo de nuevo."), 500

    return jsonify(ok=True, folio=folio, mensaje="Recibimos tu postulación."), 201


# ---------------------------------------------------------------------------
# Webhook de WhatsApp Cloud API
# ---------------------------------------------------------------------------

@app.route("/webhook/whatsapp", methods=["GET", "POST"])
def webhook_whatsapp():
    if request.method == "GET":
        modo = request.args.get("hub.mode", "")
        token = request.args.get("hub.verify_token", "")
        reto = request.args.get("hub.challenge", "")
        if modo == "subscribe" and token and hmac.compare_digest(token, config.WHATSAPP_VERIFY_TOKEN):
            return Response(reto, status=200, mimetype="text/plain")
        return Response("Verificación fallida", status=403, mimetype="text/plain")

    payload = request.get_json(silent=True) or {}
    for mensaje in extraer_mensajes(payload):
        telefono = mensaje["telefono"]
        nombre = mensaje["nombre"]
        wa_id = mensaje.get("wa_id")

        if wa_id and datos.mensaje_ya_registrado(wa_id):
            continue  # Meta reintenta entregas: no respondemos dos veces

        if mensaje["tipo"] == "text" and mensaje["texto"]:
            historial = datos.historial_para_ia(telefono, limite=12)
            datos.guardar_mensaje(telefono, "entrante", mensaje["texto"], nombre, wa_id)
            respuesta = responder(mensaje["texto"], historial=historial)
        else:
            datos.guardar_mensaje(telefono, "entrante", f"[{mensaje['tipo']} recibido]", nombre, wa_id)
            respuesta = (
                "¡Gracias por compartir tu referencia! 📸 Para cotizarla y guardarla junto con tu "
                f"solicitud, súbela en el formulario de nuestra página: {config.WEB_URL}/#cotizar "
                "También puedes contarnos aquí qué te gustaría tatuarte, el estilo, tamaño y zona del cuerpo."
            )

        envio = enviar_texto(telefono, respuesta)
        if envio["enviado"]:
            datos.guardar_mensaje(telefono, "saliente", respuesta, nombre, None, simulado=envio["simulado"])

    return "ok", 200


# ---------------------------------------------------------------------------
# Panel privado del estudio (/admin)
# ---------------------------------------------------------------------------

def requiere_admin(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if not config.ADMIN_CLAVE:
            return Response(
                "El panel está desactivado. Define ADMIN_CLAVE en el archivo .env para activarlo.",
                status=503,
                mimetype="text/plain",
            )
        credenciales = request.authorization
        usuario_ok = bool(credenciales) and hmac.compare_digest(
            credenciales.username or "", config.ADMIN_USUARIO
        )
        clave_ok = bool(credenciales) and hmac.compare_digest(
            credenciales.password or "", config.ADMIN_CLAVE
        )
        if not (usuario_ok and clave_ok):
            return Response(
                "Acceso restringido. Escribe tu usuario y contraseña del estudio.",
                status=401,
                headers={"WWW-Authenticate": 'Basic realm="Panel Rebellos Tattoos", charset="UTF-8"'},
                mimetype="text/plain",
            )
        return vista(*args, **kwargs)

    return envoltura


@app.route("/admin")
@requiere_admin
def admin():
    return render_template(
        "admin.html",
        cotizaciones=datos.listar_cotizaciones(),
        postulaciones=datos.listar_postulaciones(),
        mensajes=datos.listar_mensajes_whatsapp(limite=80),
        resumen=datos.contar_resumen(),
        estudio=datos.cargar_estudio(),
    )


@app.route("/admin/archivo/<path:relativa>")
@requiere_admin
def admin_archivo(relativa):
    permitidos = set()
    for cotizacion in datos.listar_cotizaciones():
        permitidos.update(cotizacion.get("archivos", []))
    if relativa not in permitidos:
        abort(404)
    ruta = servicio_archivos.ruta_archivo(relativa)
    if not ruta:
        abort(404)
    return send_file(ruta, mimetype="image/jpeg", max_age=0)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=config.PUERTO, debug=config.FLASK_DEBUG)
