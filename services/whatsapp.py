"""Conexión con WhatsApp Business Platform (Meta Cloud API).

- Los mensajes entrantes llegan al webhook `/webhook/whatsapp`.
- Las respuestas se envían con la API oficial de WhatsApp:
  POST https://graph.facebook.com/<version>/<PHONE_NUMBER_ID>/messages

Si todavía no configuras WHATSAPP_TOKEN y WHATSAPP_PHONE_NUMBER_ID en el
archivo .env, la aplicación funciona en "modo simulación": guarda los mensajes
en la base de datos y muestra en la consola lo que se habría enviado.
"""

import requests

from config import config


def configurado():
    return bool(config.WHATSAPP_TOKEN and config.WHATSAPP_PHONE_NUMBER_ID)


def enviar_texto(telefono, texto):
    """Envía un mensaje de texto por WhatsApp Cloud API.

    Devuelve un diccionario: {"enviado": bool, "simulado": bool}.
    """
    telefono = "".join(c for c in str(telefono) if c.isdigit())
    if not telefono or not texto:
        return {"enviado": False, "simulado": False}

    if not configurado():
        print(f"[WhatsApp simulado] Para +{telefono}: {texto}")
        return {"enviado": True, "simulado": True}

    url = (
        f"https://graph.facebook.com/{config.WHATSAPP_API_VERSION}/"
        f"{config.WHATSAPP_PHONE_NUMBER_ID}/messages"
    )
    cuerpo = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": telefono,
        "type": "text",
        "text": {"preview_url": False, "body": texto[:4096]},
    }
    try:
        respuesta = requests.post(
            url,
            json=cuerpo,
            headers={
                "Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
                "Content-Type": "application/json",
            },
            timeout=30,
        )
        if respuesta.status_code >= 400:
            print(f"[WhatsApp] Error {respuesta.status_code}: {respuesta.text[:300]}")
            return {"enviado": False, "simulado": False}
        return {"enviado": True, "simulado": False}
    except Exception as error:  # pragma: no cover - depende de la red
        print(f"[WhatsApp] No se pudo enviar el mensaje: {error}")
        return {"enviado": False, "simulado": False}


def extraer_mensajes(payload):
    """Saca los mensajes utiles del JSON que manda Meta al webhook."""
    resultado = []
    if not isinstance(payload, dict) or payload.get("object") != "whatsapp_business_account":
        return resultado

    for entrada in payload.get("entry", []) or []:
        for cambio in entrada.get("changes", []) or []:
            valor = cambio.get("value", {}) or {}
            contactos = {
                c.get("wa_id"): (c.get("profile", {}) or {}).get("name", "")
                for c in valor.get("contacts", []) or []
            }
            for mensaje in valor.get("messages", []) or []:
                telefono = str(mensaje.get("from", "")).strip()
                tipo = mensaje.get("type", "")
                texto = ""
                if tipo == "text":
                    texto = ((mensaje.get("text") or {}).get("body") or "").strip()
                elif tipo == "button":
                    texto = ((mensaje.get("button") or {}).get("text") or "").strip()
                elif tipo == "interactive":
                    interactivo = mensaje.get("interactive") or {}
                    respuesta = interactivo.get("button_reply") or interactivo.get("list_reply") or {}
                    texto = (respuesta.get("title") or "").strip()
                if not telefono:
                    continue
                resultado.append(
                    {
                        "wa_id": mensaje.get("id", ""),
                        "telefono": telefono,
                        "nombre": contactos.get(telefono, ""),
                        "tipo": tipo,
                        "texto": texto,
                    }
                )
    return resultado
