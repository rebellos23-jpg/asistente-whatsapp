"""Guardado seguro de las fotos de referencia que suben los clientes."""

import io
import shutil

from PIL import Image, ImageOps

from config import config

MAX_ARCHIVOS = 5
MAX_BYTES = 8 * 1024 * 1024  # 8 MB por imagen
FORMATOS_VALIDOS = {"JPEG", "PNG", "WEBP"}
LADO_MAXIMO = 2200  # px del lado más largo al guardar


class ArchivoInvalido(ValueError):
    """Error con un mensaje que se puede mostrar directamente al cliente."""


def _preparar_imagen(contenido, nombre_original):
    try:
        imagen = Image.open(io.BytesIO(contenido))
        formato = (imagen.format or "").upper()
        if formato not in FORMATOS_VALIDOS:
            raise ArchivoInvalido(
                f"“{nombre_original}” no es JPG, PNG ni WebP. Prueba con otro archivo."
            )
        imagen.load()
    except ArchivoInvalido:
        raise
    except Exception as error:  # imagen dañada o que no es una imagen
        raise ArchivoInvalido(f"“{nombre_original}” no parece una imagen válida.") from error

    imagen = ImageOps.exif_transpose(imagen)

    # Si viene con transparencia (PNG/WebP) la ponemos sobre fondo blanco.
    if imagen.mode in ("RGBA", "LA") or (imagen.mode == "P" and "transparency" in imagen.info):
        imagen = imagen.convert("RGBA")
        fondo = Image.new("RGB", imagen.size, (255, 255, 255))
        fondo.paste(imagen, mask=imagen.split()[-1])
        imagen = fondo
    else:
        imagen = imagen.convert("RGB")

    if max(imagen.size) > LADO_MAXIMO:
        imagen.thumbnail((LADO_MAXIMO, LADO_MAXIMO), Image.LANCZOS)

    salida = io.BytesIO()
    imagen.save(salida, "JPEG", quality=85, optimize=True, progressive=True)
    return salida.getvalue()


def guardar_referencias(archivos, folio):
    """Valida y guarda las fotos de referencia de una solicitud.

    Devuelve la lista de rutas relativas (dentro de instance/uploads).
    Si algo falla, borra lo que haya alcanzado a guardar y lanza ArchivoInvalido.
    """
    archivos = [a for a in archivos if a and a.filename]
    if len(archivos) > MAX_ARCHIVOS:
        raise ArchivoInvalido(f"Puedes subir como máximo {MAX_ARCHIVOS} fotos.")

    destino = config.UPLOADS_DIR / folio
    guardadas = []
    try:
        for indice, archivo in enumerate(archivos, start=1):
            nombre = (archivo.filename or "imagen").rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
            contenido = archivo.read(MAX_BYTES + 1)
            if len(contenido) > MAX_BYTES:
                raise ArchivoInvalido(
                    f"“{nombre}” pesa más de 8 MB. Reduce su tamaño e inténtalo de nuevo."
                )
            if not contenido:
                continue
            procesada = _preparar_imagen(contenido, nombre)
            destino.mkdir(parents=True, exist_ok=True)
            ruta = destino / f"ref-{indice:02d}.jpg"
            ruta.write_bytes(procesada)
            guardadas.append(f"{folio}/ref-{indice:02d}.jpg")
        return guardadas
    except Exception:
        shutil.rmtree(destino, ignore_errors=True)
        raise


def borrar_carpeta(folio):
    """Borra las fotos de una solicitud (se usa si la validación falla después)."""
    shutil.rmtree(config.UPLOADS_DIR / folio, ignore_errors=True)


def ruta_archivo(relativa):
    """Devuelve la ruta absoluta de un archivo dentro de uploads, o None si no es segura."""
    base = config.UPLOADS_DIR.resolve()
    try:
        ruta = (base / relativa).resolve()
        ruta.relative_to(base)
    except (ValueError, OSError):
        return None
    return ruta if ruta.is_file() else None
