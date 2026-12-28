# Rebellos Tattoos Ink · Página web + cotizador + asistente de WhatsApp

Esta aplicación reúne tres cosas en un solo lugar:

1. **Tu página principal** con el logo animado, el equipo, la sección para unirte al equipo, la galería, las preguntas frecuentes y el formulario para cotizar o agendar cita.
2. **Un panel privado** (`/admin`) donde ves todas las solicitudes, las fotos que te mandan los clientes y los mensajes de WhatsApp.
3. **Un asistente con IA** que contesta a tus clientes por WhatsApp usando tus datos (horarios, estilos, formas de pago, adelanto, etc.).

No necesitas saber programar para usarla: todo lo que se cambia del día a día está en archivos de texto sencillos dentro de la carpeta `data/`.

---

## 1. Cómo abrirla en tu computadora

La página ya está instalada en `~/Proyectos/asistente-whatsapp`. Para prenderla:

```bash
cd ~/Proyectos/asistente-whatsapp
.venv/bin/python app.py
```

Luego abre en tu navegador:

- **Página principal:** http://127.0.0.1:5000
- **Panel privado:** http://127.0.0.1:5000/admin

Para apagarla, regresa a la terminal y presiona `Ctrl + C`.

### Entrar al panel privado

El panel pide usuario y contraseña (el navegador te los pregunta en una ventanita):

- **Usuario:** `rebellos`
- **Contraseña:** `rebellos2026`

> Puedes cambiar la contraseña cuando quieras editando `ADMIN_CLAVE` en el archivo `.env` y reiniciando la aplicación.

---

## 2. El logo animado y la página

- Al abrir la página se reproduce la animación del logo (unos 3 segundos). Puedes saltarla con el botón **«Entrar»**, con la tecla `Esc` o haciendo clic.
- Si alguien entra directo a una sección (por ejemplo `/#cotizar`), la animación no se reproduce.
- En el celular el menú se convierte en un botón de tres líneas y todo se acomoda en una sola columna.
- Si la persona tiene activada la opción «reducir movimiento» en su dispositivo, las animaciones se desactivan automáticamente.

### Qué hace cada sección

| Sección | Para qué sirve |
|---|---|
| **Tatuadores** | Presenta a cada artista con su nombre, estilos y bio. |
| **Únete al equipo** | Invita a tatuadores a postularse con el botón «Quiero postularme» (abre un formulario). |
| **Sube tu idea** | El cliente sube hasta 5 fotos de referencia y escribe su idea; al darle clic pasa todo al formulario de cotización. |
| **Galería** | Fotos de trabajos y del estudio; al dar clic se abren en grande. |
| **Preguntas frecuentes** | Respuestas a dudas comunes (precios, adelanto, horarios, cuidados, etc.). |
| **Cotiza o agenda** | Formulario final. El cliente elige «Quiero una cotización» o «Quiero agendar mi cita». Para cita pide fecha, hora y aceptar el adelanto de $200 MXN. |

Las fotos de los clientes se guardan en privado (nadie más las puede ver desde internet) y solo tú las ves en `/admin`.

---

## 3. Cómo cambiar los textos, precios, artistas y fotos

Todo está en la carpeta `data/`. Abre el archivo con un editor de texto (por ejemplo el Bloc de notas o VS Code), cambia lo que quieras y **guarda respetando las comillas y las comas**. Después recarga la página con `Ctrl + F5`.

### `data/estudio.json` — tus datos generales

| Campo | Qué es |
|---|---|
| `nombre` | Nombre del estudio. |
| `whatsapp` | Tu número de WhatsApp (10 dígitos si estás en México). Cuando lo pongas, los botones de WhatsApp de la página se activan solos. **Falta llenarlo.** |
| `ciudad`, `direccion` | Dónde están. **Falta llenarlos.** |
| `instagram` | Usuario de Instagram (sin la @). |
| `horario_texto`, `horario_dias` | Horario que se muestra en la página. |
| `adelanto.monto` / `adelanto.moneda` | Monto del adelanto ($200 MXN). |
| `factores_precio` | Explica qué hace variar el precio (estilo, color, tamaño, zona). |
| `estilos`, `tamanos`, `zonas`, `colores` | Opciones que aparecen en los menús del formulario. |
| `horas_cita` | Horarios que se pueden pedir para una cita (deben estar entre las 10:00 y las 21:00). |
| `experiencia_opciones` | Opciones del menú «experiencia» en la postulación para unirte al equipo. |

### `data/tatuadores.json` — artistas

Cada artista es un bloque entre llaves `{ ... }`. Para agregar otro, copia un bloque existente, cámbialo y sepáralo del anterior con una coma. Ejemplo:

```json
{
  "nombre": "Nombre del artista",
  "iniciales": "XX",
  "rol": "Tatuador",
  "estilos": ["Realismo", "Blackwork"],
  "bio": "Una o dos frases sobre su trabajo.",
  "foto": "",
  "instagram": ""
}
```

Si `foto` está vacío se muestra un monograma elegante con sus iniciales. Si tienes su foto, guárdala en `web/static/img/artistas/` (cuadrada o vertical, formato `.webp`, `.jpg` o `.png`) y escribe la ruta así: `"foto": "/static/img/artistas/nombre.webp"`.

> No borres el bloque que tiene `"invitacion": true`: es el que hace aparecer la tarjeta de «Únete al equipo».

### `data/preguntas_frecuentes.json` — preguntas frecuentes

Lista de preguntas con su respuesta. Cada una es `{"pregunta": "...", "respuesta": "..."}`.

### `data/galeria.json` — fotos de la galería y del estudio

Cada foto indica su archivo (`/static/img/galeria/...` o `/static/img/estudio/...`), un texto alternativo, título, categoría (`"tatuajes"` o `"estudio"`) y forma (`"vertical"`, `"cuadrada"` u `"horizontal"`). Para agregar una foto nueva, guárdala en `web/static/img/galeria/` y agrega su bloque al final de la lista.

### ¿Y los precios?

La página **no muestra precios fijos** porque cada tatuaje cambia según estilo, color, tamaño y zona. El formulario recoge todos esos datos para que tú puedas cotizar bien. Si algún día quieres mostrar un precio de partida, agrégalo en `estudio.json` y en la página.

---

## 4. El asistente de WhatsApp

### Cómo funciona

1. Un cliente escribe a tu WhatsApp.
2. Meta (WhatsApp Business Platform) avisa a esta aplicación en la dirección `/webhook/whatsapp`.
3. La aplicación lee los datos de tu estudio (carpeta `data/`), pide una respuesta a la IA local (Free Claude Code) y se la envía al cliente.
4. Todos los mensajes quedan guardados y los puedes leer en **`/admin`**.

### Modo simulación (ahora mismo)

Mientras no tengas tus credenciales de Meta, la aplicación funciona en **modo simulación**: no manda mensajes reales a nadie, pero registra lo que habría respondido. Así puedes probar el asistente sin riesgo.

### Qué falta para conectar tu WhatsApp real (Meta Cloud API)

Necesitas:

1. Una cuenta de **Meta Business** y una **app** en https://developers.facebook.com con el producto *WhatsApp*.
2. Un **número de teléfono dedicado** para el negocio (no puede estar usando la app normal de WhatsApp).
3. Un **servidor con dirección pública HTTPS** (dominio + hosting). En tu computadora la página solo se ve en local; Meta necesita una dirección a la que pueda llamar por internet.
4. Copiar en el archivo `.env`:
   - `WHATSAPP_TOKEN`: el token de acceso de Meta.
   - `WHATSAPP_PHONE_NUMBER_ID`: el ID del número de teléfono.
   - `WHATSAPP_VERIFY_TOKEN`: una palabra secreta que tú inventas (ya hay una puesta en `.env`; puedes dejarla o cambiarla).
   - `WHATSAPP_NUMERO_PUBLICO`: tu número con lada de país (ej. `521234567890`).
5. En Meta, configurar el webhook con la dirección `https://tu-dominio.com/webhook/whatsapp`, el mismo *verify token* y los eventos de mensajes.
6. En `data/estudio.json` llena `whatsapp`, `ciudad` y `direccion`.
7. Poner `WEB_URL=https://tu-dominio.com` en `.env` y subir la aplicación a tu hosting (con `gunicorn -w 2 -b 0.0.0.0:5000 app:app`, por ejemplo).

> **Importante:** usa solo la plataforma oficial de WhatsApp Business (Meta Cloud API). Evita programas no oficiales que automatizan WhatsApp Web: pueden hacer que Meta bloquee tu número.

### La IA (Free Claude Code)

- El asistente usa el servidor local de **Free Claude Code** en `http://127.0.0.1:8082/v1`.
- Si el servidor está apagado o falla, el asistente responde con un mensaje amable de respaldo y guarda el mensaje para que lo veas en `/admin`.
- Para apagar o prender la IA cambia `IA_ACTIVA=1` o `IA_ACTIVA=0` en `.env`.
- La IA **no inventa precios**: si le preguntan un precio, pide los datos (estilo, tamaño, color, zona, fotos) y ofrece el formulario de la página.

---

## 5. Archivos del proyecto

| Archivo / carpeta | Qué hace |
|---|---|
| `app.py` | La aplicación: página, formulario, panel y WhatsApp. |
| `config.py` | Lee la configuración del archivo `.env`. |
| `.env` | Tus claves y contraseñas. **Nunca lo compartas.** |
| `.env.example` | Plantilla de ejemplo del `.env`. |
| `data/` | Tus textos editables: estudio, artistas, galería y preguntas frecuentes. |
| `services/datos.py` | Lee los archivos de `data/` y guarda las solicitudes en la base de datos. |
| `services/archivos.py` | Revisa y guarda las fotos que suben los clientes. |
| `services/asistente.py` | Lo que se le explica a la IA y cómo se le pregunta. |
| `services/whatsapp.py` | Envía mensajes por WhatsApp Cloud API y entiende los avisos de Meta. |
| `web/templates/index.html` | La página principal. |
| `web/templates/admin.html` | El panel privado. |
| `web/static/css/style.css` | Estilos y animaciones de la página. |
| `web/static/js/app.js` | Interacciones de la página (menú, subir fotos, formularios, galería). |
| `web/static/fonts/` | Tipografías propias (no dependen de internet). |
| `web/static/img/` | Logo, galería y fotos del estudio. |
| `recursos-originales/` | Tus imágenes originales del logo (respaldo; no se muestran en la página). |
| `instance/rebellos.db` | Base de datos con solicitudes y mensajes. |
| `instance/uploads/` | Fotos privadas que suben los clientes. |
| `tests/test_app.py` | Pruebas automáticas de la página, el panel y el webhook. |
| `requirements.txt` | Lista de programas de Python que necesita la aplicación. |

---

## 6. Respaldos

Todo lo importante para no perderlo está en dos lugares:

- `instance/` → base de datos y fotos de clientes.
- `data/` → tus textos, artistas, galería y preguntas frecuentes.

Copia esas dos carpetas (y tu archivo `.env`, guardado en un lugar seguro) de vez en cuando, por ejemplo a una memoria USB o a la nube.

---

## 7. Pruebas automáticas

Para comprobar que todo sigue funcionando (no toca tus datos reales, usa una carpeta temporal):

```bash
cd ~/Proyectos/asistente-whatsapp
.venv/bin/python -m unittest discover -s tests -v
```

---

## 8. Lo que falta por definir

- [ ] Nombres, estilos, fotos e Instagram de los demás tatuadores (si se suman).
- [ ] Domicilio y ciudad del estudio.
- [ ] Número público de WhatsApp.
- [ ] Confirmar que la moneda es MXN y el monto del adelanto ($200 MXN).
- [ ] Cuenta de Meta Business, número dedicado y servidor público para activar WhatsApp real.
