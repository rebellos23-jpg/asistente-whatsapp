"""Lectura de los archivos de contenido (carpeta data/) y base de datos SQLite.

Para cambiar textos, precios, artistas, fotos o preguntas frecuentes NO hace
falta tocar este archivo: edita los JSON de la carpeta `data/`.
"""

import json
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

from config import BASE_DIR, config

DATA_DIR = BASE_DIR / "data"


# ---------------------------------------------------------------------------
# Contenido editable (JSON)
# ---------------------------------------------------------------------------

def cargar_json(nombre):
    """Devuelve el contenido de un archivo de la carpeta data/."""
    with open(DATA_DIR / nombre, encoding="utf-8") as archivo:
        return json.load(archivo)


def cargar_estudio():
    return cargar_json("estudio.json")


def cargar_artistas():
    """Tatuadores confirmados (las tarjetas de invitación no son artistas)."""
    return [t for t in cargar_json("tatuadores.json") if not t.get("invitacion")]


def cargar_galeria():
    return cargar_json("galeria.json")


def cargar_preguntas():
    return cargar_json("preguntas_frecuentes.json")


# ---------------------------------------------------------------------------
# Base de datos
# ---------------------------------------------------------------------------

ESQUEMA = """
CREATE TABLE IF NOT EXISTS cotizaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    folio TEXT UNIQUE NOT NULL,
    tipo TEXT NOT NULL,
    nombre TEXT NOT NULL,
    whatsapp TEXT NOT NULL,
    instagram TEXT NOT NULL DEFAULT '',
    estilo TEXT NOT NULL,
    color TEXT NOT NULL,
    tamano TEXT NOT NULL,
    zona TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    fecha_preferida TEXT NOT NULL DEFAULT '',
    hora_preferida TEXT NOT NULL DEFAULT '',
    adelanto_aceptado INTEGER NOT NULL DEFAULT 0,
    archivos TEXT NOT NULL DEFAULT '[]',
    creado_en TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS postulaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    folio TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    whatsapp TEXT NOT NULL,
    instagram TEXT NOT NULL DEFAULT '',
    portafolio TEXT NOT NULL DEFAULT '',
    estilos TEXT NOT NULL DEFAULT '',
    experiencia TEXT NOT NULL DEFAULT '',
    mensaje TEXT NOT NULL,
    creado_en TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS mensajes_whatsapp (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wa_message_id TEXT UNIQUE,
    telefono TEXT NOT NULL,
    nombre TEXT NOT NULL DEFAULT '',
    direccion TEXT NOT NULL,
    texto TEXT NOT NULL,
    simulado INTEGER NOT NULL DEFAULT 0,
    creado_en TEXT NOT NULL
);
"""


def conectar():
    """Abre la base de datos (la crea si todavía no existe)."""
    config.INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(config.DB_PATH, timeout=10)
    conexion.row_factory = sqlite3.Row
    return conexion


def inicializar_bd():
    with conectar() as conexion:
        conexion.executescript(ESQUEMA)


def _ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _folio(prefijo):
    fecha = datetime.now().strftime("%y%m%d")
    return f"{prefijo}-{fecha}-{secrets.token_hex(2).upper()}"


def nuevo_folio(prefijo):
    """Folio legible para el cliente, por ejemplo COT-261227-4F2A."""
    return _folio(prefijo)


def guardar_cotizacion(datos, archivos, folio=None):
    """Guarda una cotización o cita y devuelve su folio."""
    inicializar_bd()
    with conectar() as conexion:
        intentos = 1 if folio else 8
        for _ in range(intentos):
            folio_actual = folio or _folio("COT")
            try:
                conexion.execute(
                    """
                    INSERT INTO cotizaciones (
                        folio, tipo, nombre, whatsapp, instagram, estilo, color,
                        tamano, zona, descripcion, fecha_preferida, hora_preferida,
                        adelanto_aceptado, archivos, creado_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        folio_actual,
                        datos["tipo"],
                        datos["nombre"],
                        datos["whatsapp"],
                        datos.get("instagram", ""),
                        datos["estilo"],
                        datos["color"],
                        datos["tamano"],
                        datos["zona"],
                        datos["descripcion"],
                        datos.get("fecha_preferida", ""),
                        datos.get("hora_preferida", ""),
                        1 if datos.get("adelanto_aceptado") else 0,
                        json.dumps(archivos, ensure_ascii=False),
                        _ahora(),
                    ),
                )
                conexion.commit()
                return folio_actual
            except sqlite3.IntegrityError:
                if folio:
                    raise
                continue
    raise RuntimeError("No se pudo generar un folio único")


def guardar_postulacion(datos):
    """Guarda una postulación para unirse al equipo y devuelve su folio."""
    inicializar_bd()
    with conectar() as conexion:
        for _ in range(8):
            folio = _folio("EQ")
            try:
                conexion.execute(
                    """
                    INSERT INTO postulaciones (
                        folio, nombre, whatsapp, instagram, portafolio,
                        estilos, experiencia, mensaje, creado_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        folio,
                        datos["nombre"],
                        datos["whatsapp"],
                        datos.get("instagram", ""),
                        datos.get("portafolio", ""),
                        datos.get("estilos", ""),
                        datos.get("experiencia", ""),
                        datos["mensaje"],
                        _ahora(),
                    ),
                )
                conexion.commit()
                return folio
            except sqlite3.IntegrityError:
                continue
    raise RuntimeError("No se pudo generar un folio único")


def listar_cotizaciones():
    inicializar_bd()
    with conectar() as conexion:
        filas = conexion.execute(
            "SELECT * FROM cotizaciones ORDER BY id DESC"
        ).fetchall()
    resultado = []
    for fila in filas:
        elemento = dict(fila)
        try:
            elemento["archivos"] = json.loads(elemento.get("archivos") or "[]")
        except ValueError:
            elemento["archivos"] = []
        resultado.append(elemento)
    return resultado


def listar_postulaciones():
    inicializar_bd()
    with conectar() as conexion:
        filas = conexion.execute(
            "SELECT * FROM postulaciones ORDER BY id DESC"
        ).fetchall()
    return [dict(fila) for fila in filas]


def listar_mensajes_whatsapp(limite=80):
    inicializar_bd()
    with conectar() as conexion:
        filas = conexion.execute(
            "SELECT * FROM mensajes_whatsapp ORDER BY id DESC LIMIT ?", (limite,)
        ).fetchall()
    return [dict(fila) for fila in filas]


# ---------------------------------------------------------------------------
# Mensajes de WhatsApp
# ---------------------------------------------------------------------------

def mensaje_ya_registrado(wa_message_id):
    if not wa_message_id:
        return False
    inicializar_bd()
    with conectar() as conexion:
        fila = conexion.execute(
            "SELECT 1 FROM mensajes_whatsapp WHERE wa_message_id = ?", (wa_message_id,)
        ).fetchone()
    return fila is not None


def guardar_mensaje(telefono, direccion, texto, nombre="", wa_message_id=None, simulado=False):
    inicializar_bd()
    with conectar() as conexion:
        conexion.execute(
            """
            INSERT OR IGNORE INTO mensajes_whatsapp
                (wa_message_id, telefono, nombre, direccion, texto, simulado, creado_en)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (wa_message_id, telefono, nombre, direccion, texto, 1 if simulado else 0, _ahora()),
        )
        conexion.commit()


def historial_para_ia(telefono, limite=12):
    """Últimos mensajes del cliente en formato para el modelo de IA."""
    inicializar_bd()
    with conectar() as conexion:
        filas = conexion.execute(
            """
            SELECT direccion, texto FROM mensajes_whatsapp
            WHERE telefono = ? ORDER BY id DESC LIMIT ?
            """,
            (telefono, limite),
        ).fetchall()
    mensajes = []
    for fila in reversed(filas):
        rol = "user" if fila["direccion"] == "entrante" else "assistant"
        mensajes.append({"role": rol, "content": fila["texto"]})
    return mensajes


def contar_resumen():
    """Totales sencillos para la cabecera del panel."""
    inicializar_bd()
    with conectar() as conexion:
        cotizaciones = conexion.execute("SELECT COUNT(*) FROM cotizaciones").fetchone()[0]
        citas = conexion.execute("SELECT COUNT(*) FROM cotizaciones WHERE tipo = 'cita'").fetchone()[0]
        postulaciones = conexion.execute("SELECT COUNT(*) FROM postulaciones").fetchone()[0]
        mensajes = conexion.execute("SELECT COUNT(*) FROM mensajes_whatsapp").fetchone()[0]
    return {
        "cotizaciones": cotizaciones,
        "citas": citas,
        "postulaciones": postulaciones,
        "mensajes": mensajes,
    }
