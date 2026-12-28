"""Pruebas automáticas de la página, el panel y el webhook de WhatsApp.

Se ejecutan sin tocar tus datos reales (usan una carpeta temporal):
    .venv/bin/python -m unittest discover -s tests -v
"""

import base64
import io
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image  # noqa: E402

import app as app_module  # noqa: E402
from config import config  # noqa: E402
from services import datos  # noqa: E402


def _imagen_png(color=(200, 40, 60)):
    salida = io.BytesIO()
    Image.new("RGB", (64, 64), color).save(salida, "PNG")
    return salida.getvalue()


class PruebasRebellos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        base = Path(cls._tmp.name)
        cls._original = {
            k: getattr(config, k)
            for k in ("INSTANCE_DIR", "DB_PATH", "UPLOADS_DIR", "ADMIN_USUARIO", "ADMIN_CLAVE", "IA_ACTIVA")
        }
        config.INSTANCE_DIR = base / "instance"
        config.DB_PATH = base / "instance" / "rebellos.db"
        config.UPLOADS_DIR = base / "instance" / "uploads"
        config.ADMIN_USUARIO = "rebellos"
        config.ADMIN_CLAVE = "clave-de-prueba"
        config.IA_ACTIVA = False

        cls._responder_original = app_module.responder
        app_module.responder = lambda texto, historial=None: f"Respuesta de prueba a: {texto}"

        app_module.app.config["TESTING"] = True
        cls.client = app_module.app.test_client()
        cls.estudio = datos.cargar_estudio()

    @classmethod
    def tearDownClass(cls):
        app_module.responder = cls._responder_original
        for k, v in cls._original.items():
            setattr(config, k, v)
        cls._tmp.cleanup()

    def _auth(self, usuario="rebellos", clave="clave-de-prueba"):
        token = base64.b64encode(f"{usuario}:{clave}".encode()).decode()
        return {"Authorization": f"Basic {token}"}

    def _cotizacion_valida(self, **cambios):
        datos_form = {
            "tipo": "cotizacion",
            "nombre": "Ana Pérez",
            "whatsapp": "5512345678",
            "instagram": "@anap",
            "estilo": self.estudio["estilos"][0],
            "color": self.estudio["colores"][0],
            "tamano": self.estudio["tamanos"][0],
            "zona": self.estudio["zonas"][0],
            "descripcion": "Quiero un búho en el antebrazo con detalles rojos.",
        }
        datos_form.update(cambios)
        return datos_form

    # ----------------------------- Asistente -----------------------------

    def test_limpieza_de_formato_para_whatsapp(self):
        from services.asistente import _limpiar_para_whatsapp

        self.assertEqual(
            _limpiar_para_whatsapp("Hola **estilo** y __color__\n## Título\n*Bien*"),
            "Hola *estilo* y *color*\nTítulo\n*Bien*",
        )

    # ----------------------------- Página -----------------------------

    def test_pagina_principal_carga(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        html = r.get_data(as_text=True)
        self.assertIn("Rebellos Tattoos Ink", html)
        self.assertIn('id="intro"', html)
        self.assertIn('id="formCotizar"', html)
        self.assertIn("10:00", html)

    def test_recursos_estaticos_existen(self):
        for ruta in (
            "/static/css/style.css",
            "/static/js/app.js",
            "/static/fonts/cinzel-decorative-900.woff2",
            "/static/fonts/cinzel.woff2",
            "/static/fonts/manrope-400_800.woff2",
            "/static/img/brand/logo-badge.webp",
            "/static/img/brand/logo-emblem.webp",
            "/static/img/equipo-bg.webp",
        ):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(ruta)
                self.assertEqual(respuesta.status_code, 200)
                respuesta.close()

    def test_salud(self):
        r = self.client.get("/salud")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["ok"])

    # ------------------------- Cotizaciones -------------------------

    def test_cotizacion_invalida_devuelve_errores(self):
        r = self.client.post("/api/cotizaciones", data={"tipo": "cotizacion", "nombre": "A"})
        self.assertEqual(r.status_code, 400)
        cuerpo = r.get_json()
        self.assertFalse(cuerpo["ok"])
        for campo in ("nombre", "whatsapp", "estilo", "descripcion"):
            self.assertIn(campo, cuerpo["errores"])

    def test_cotizacion_valida_con_foto(self):
        datos_form = self._cotizacion_valida()
        datos_form["archivos"] = (io.BytesIO(_imagen_png()), "referencia.png")
        r = self.client.post("/api/cotizaciones", data=datos_form, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 201, r.get_data(as_text=True))
        cuerpo = r.get_json()
        self.assertTrue(cuerpo["ok"])
        folio = cuerpo["folio"]
        self.assertTrue(folio.startswith("COT-"))

        guardada = next(c for c in datos.listar_cotizaciones() if c["folio"] == folio)
        self.assertEqual(guardada["tipo"], "cotizacion")
        self.assertEqual(guardada["whatsapp"], "5512345678")
        self.assertEqual(guardada["instagram"], "anap")
        self.assertEqual(len(guardada["archivos"]), 1)
        ruta = config.UPLOADS_DIR / guardada["archivos"][0]
        self.assertTrue(ruta.is_file())
        self.assertEqual(Image.open(ruta).format, "JPEG")

        # La foto solo se ve con usuario y contraseña del panel.
        self.assertEqual(self.client.get(f"/admin/archivo/{guardada['archivos'][0]}").status_code, 401)
        r_foto = self.client.get(f"/admin/archivo/{guardada['archivos'][0]}", headers=self._auth())
        self.assertEqual(r_foto.status_code, 200)
        self.assertEqual(r_foto.mimetype, "image/jpeg")

    def test_cotizacion_rechaza_archivo_que_no_es_imagen(self):
        datos_form = self._cotizacion_valida()
        datos_form["archivos"] = (io.BytesIO(b"esto no es una imagen"), "falsa.jpg")
        r = self.client.post("/api/cotizaciones", data=datos_form, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 400)
        self.assertIn("archivos", r.get_json()["errores"])

    def test_cita_valida(self):
        fecha = (date.today() + timedelta(days=3)).isoformat()
        datos_form = self._cotizacion_valida(
            tipo="cita",
            fecha=fecha,
            hora=self.estudio["horas_cita"][0],
            adelanto="1",
        )
        r = self.client.post("/api/cotizaciones", data=datos_form)
        self.assertEqual(r.status_code, 201, r.get_data(as_text=True))
        folio = r.get_json()["folio"]
        guardada = next(c for c in datos.listar_cotizaciones() if c["folio"] == folio)
        self.assertEqual(guardada["tipo"], "cita")
        self.assertEqual(guardada["fecha_preferida"], fecha)
        self.assertEqual(guardada["adelanto_aceptado"], 1)

    def test_cita_requiere_adelanto_y_fecha_futura(self):
        datos_form = self._cotizacion_valida(
            tipo="cita",
            fecha=date.today().isoformat(),
            hora="hora inventada",
            adelanto="0",
        )
        r = self.client.post("/api/cotizaciones", data=datos_form)
        self.assertEqual(r.status_code, 400)
        errores = r.get_json()["errores"]
        self.assertIn("fecha", errores)
        self.assertIn("hora", errores)
        self.assertIn("adelanto", errores)

    def test_campo_trampa_no_guarda(self):
        antes = len(datos.listar_cotizaciones())
        r = self.client.post("/api/cotizaciones", data=self._cotizacion_valida(empresa="spam"))
        self.assertEqual(r.status_code, 201)
        self.assertEqual(len(datos.listar_cotizaciones()), antes)

    # ------------------------- Postulaciones -------------------------

    def test_postulacion_valida_y_invalida(self):
        mala = self.client.post("/api/postulaciones", json={"nombre": "X"})
        self.assertEqual(mala.status_code, 400)

        buena = self.client.post(
            "/api/postulaciones",
            json={
                "nombre": "Luis Tatuador",
                "whatsapp": "5598765432",
                "instagram": "@luisink",
                "portafolio": "instagram.com/luisink",
                "estilos": "Realismo y blackwork",
                "experiencia": self.estudio["experiencia_opciones"][0],
                "mensaje": "Tengo 5 años de experiencia y quiero sumarme al equipo.",
            },
        )
        self.assertEqual(buena.status_code, 201, buena.get_data(as_text=True))
        self.assertTrue(buena.get_json()["folio"].startswith("EQ-"))
        guardada = next(p for p in datos.listar_postulaciones() if p["folio"] == buena.get_json()["folio"])
        self.assertEqual(guardada["portafolio"], "https://instagram.com/luisink")

    # --------------------------- WhatsApp ---------------------------

    def test_webhook_verificacion(self):
        r = self.client.get(
            "/webhook/whatsapp",
            query_string={
                "hub.mode": "subscribe",
                "hub.verify_token": config.WHATSAPP_VERIFY_TOKEN,
                "hub.challenge": "12345",
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_data(as_text=True), "12345")

        r_malo = self.client.get(
            "/webhook/whatsapp",
            query_string={"hub.mode": "subscribe", "hub.verify_token": "otro", "hub.challenge": "12345"},
        )
        self.assertEqual(r_malo.status_code, 403)

    def test_webhook_texto_responde_y_no_duplica(self):
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "field": "messages",
                            "value": {
                                "contacts": [{"profile": {"name": "Carla"}, "wa_id": "5215500000001"}],
                                "messages": [
                                    {
                                        "from": "5215500000001",
                                        "id": "wamid.prueba1",
                                        "timestamp": "1",
                                        "type": "text",
                                        "text": {"body": "Hola, ¿cuánto cuesta un tatuaje?"},
                                    }
                                ],
                            },
                        }
                    ]
                }
            ],
        }
        r = self.client.post("/webhook/whatsapp", json=payload)
        self.assertEqual(r.status_code, 200)
        # Reintento de Meta con el mismo id: no debe guardar nada nuevo.
        self.client.post("/webhook/whatsapp", json=payload)

        mensajes = [m for m in datos.listar_mensajes_whatsapp(200) if m["telefono"] == "5215500000001"]
        self.assertEqual(len(mensajes), 2)
        entrante = next(m for m in mensajes if m["direccion"] == "entrante")
        saliente = next(m for m in mensajes if m["direccion"] == "saliente")
        self.assertEqual(entrante["texto"], "Hola, ¿cuánto cuesta un tatuaje?")
        self.assertIn("Respuesta de prueba", saliente["texto"])
        self.assertEqual(saliente["simulado"], 1)

    def test_webhook_imagen_pide_subir_a_la_pagina(self):
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "contacts": [{"profile": {"name": "Diego"}, "wa_id": "5215500000002"}],
                                "messages": [
                                    {
                                        "from": "5215500000002",
                                        "id": "wamid.prueba2",
                                        "type": "image",
                                        "image": {"id": "media1"},
                                    }
                                ],
                            }
                        }
                    ]
                }
            ]
        }
        self.assertEqual(self.client.post("/webhook/whatsapp", json=payload).status_code, 200)
        mensajes = [m for m in datos.listar_mensajes_whatsapp(200) if m["telefono"] == "5215500000002"]
        saliente = next(m for m in mensajes if m["direccion"] == "saliente")
        self.assertIn("/#cotizar", saliente["texto"])

    # ----------------------------- Panel -----------------------------

    def test_panel_requiere_autenticacion(self):
        self.assertEqual(self.client.get("/admin").status_code, 401)
        self.assertEqual(self.client.get("/admin", headers=self._auth(clave="mala")).status_code, 401)

        r = self.client.get("/admin", headers=self._auth())
        self.assertEqual(r.status_code, 200)
        html = r.get_data(as_text=True)
        self.assertIn("Panel del estudio", html)
        self.assertIn("Ana Pérez", html)

    def test_panel_desactivado_sin_clave(self):
        original = config.ADMIN_CLAVE
        config.ADMIN_CLAVE = ""
        try:
            self.assertEqual(self.client.get("/admin").status_code, 503)
        finally:
            config.ADMIN_CLAVE = original

    def test_archivo_no_listado_da_404(self):
        self.assertEqual(self.client.get("/admin/archivo/../rebellos.db", headers=self._auth()).status_code, 404)
        self.assertEqual(self.client.get("/admin/archivo/COT-FALSO/ref-01.jpg", headers=self._auth()).status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
