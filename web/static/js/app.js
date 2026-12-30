/* ==========================================================================
   Rebellos Tattoos Ink · Interacciones de la página
   Logo animado, menú, galería, formularios con fotos y modal de postulación.
   ========================================================================== */
(() => {
  "use strict";

  const $ = (selector, contexto = document) => contexto.querySelector(selector);
  const $$ = (selector, contexto = document) => Array.from(contexto.querySelectorAll(selector));

  const CONFIG = window.REBELLOS || { whatsappUrl: "", maxArchivos: 5 };
  const MAX_ARCHIVOS = CONFIG.maxArchivos || 5;
  const MAX_BYTES = 8 * 1024 * 1024; // 8 MB por foto
  const TIPOS_VALIDOS = ["image/jpeg", "image/png", "image/webp"];
  const prefiereMenosMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const scrollSuave = prefiereMenosMovimiento ? "auto" : "smooth";

  /* ------------------------------------------------------------------
     Aviso flotante (toast)
     ------------------------------------------------------------------ */
  const toastEl = $("#toast");
  let toastTemporizador = null;
  function toast(mensaje) {
    if (!toastEl) return;
    toastEl.textContent = mensaje;
    toastEl.classList.add("is-visible");
    window.clearTimeout(toastTemporizador);
    toastTemporizador = window.setTimeout(() => toastEl.classList.remove("is-visible"), 3600);
  }

  /* ------------------------------------------------------------------
     Intro: logo animado al abrir la página
     ------------------------------------------------------------------ */
  const intro = $("#intro");
  let introTerminada = false;
  let observerReveals = null;

  function activarReveals() {
    const elementos = $$(".reveal");
    if (!elementos.length) return;
    if (prefiereMenosMovimiento || !("IntersectionObserver" in window)) {
      elementos.forEach((el) => el.classList.add("is-visible"));
      return;
    }
    if (!observerReveals) {
      observerReveals = new IntersectionObserver(
        (entradas) => {
          entradas.forEach((entrada) => {
            if (entrada.isIntersecting) {
              entrada.target.classList.add("is-visible");
              observerReveals.unobserve(entrada.target);
            }
          });
        },
        { threshold: 0.1, rootMargin: "0px 0px -36px 0px" }
      );
    }
    elementos.forEach((el) => observerReveals.observe(el));
  }

  function cerrarIntro(inmediato = false) {
    if (introTerminada) return;
    introTerminada = true;
    window.removeEventListener("keydown", saltarIntroConTeclado);
    const duracion = inmediato || prefiereMenosMovimiento || !intro ? 0 : 680;
    if (intro) {
      intro.classList.add("is-leaving");
      intro.setAttribute("aria-hidden", "true");
      window.setTimeout(() => intro.classList.add("is-done"), duracion);
    }
    document.documentElement.classList.remove("intro-lock");
    // Si la página se abrió con un enlace a una sección (ej. /#cotizar), no animamos la entrada.
    if (location.hash && location.hash !== "#inicio" && !inmediato) {
      const destino = document.getElementById(location.hash.slice(1));
      if (destino) window.setTimeout(() => destino.scrollIntoView({ behavior: "auto", block: "start" }), 60);
    }
    activarReveals();
  }

  function saltarIntroConTeclado(evento) {
    if (introTerminada) return;
    if (evento.key === "Enter" || evento.key === " " || evento.key === "Escape") {
      evento.preventDefault();
      cerrarIntro();
    }
  }

  if (intro) {
    const abrioEnSeccion = location.hash && location.hash !== "#inicio";
    if (prefiereMenosMovimiento || abrioEnSeccion) {
      intro.classList.add("is-done");
      cerrarIntro(true);
    } else {
      let temporizadorIntro = window.setTimeout(() => cerrarIntro(), 3200);
      const omitir = () => {
        window.clearTimeout(temporizadorIntro);
        cerrarIntro();
      };
      const botonSaltar = $("#introSkip");
      if (botonSaltar) {
        botonSaltar.addEventListener("click", (evento) => {
          evento.stopPropagation();
          omitir();
        });
      }
      intro.addEventListener("click", omitir);
      window.addEventListener("keydown", saltarIntroConTeclado);
    }
  } else {
    activarReveals();
  }

  /* ------------------------------------------------------------------
     Videos en bucle (portada y sección "Sobre mí")
     Se cargan y reproducen solo cuando se ven en pantalla (ahorra datos);
     el atributo poster muestra la portada mientras tanto.
     ------------------------------------------------------------------ */
  const videosBucle = $$(".js-autoplay");
  if (videosBucle.length) {
    const reproducirVideo = (video) => {
      video.muted = true;
      const reproduccion = video.play();
      if (reproduccion && typeof reproduccion.catch === "function") reproduccion.catch(() => {});
    };
    if (prefiereMenosMovimiento) {
      videosBucle.forEach((video) => video.pause());
    } else if ("IntersectionObserver" in window) {
      const observadorVideos = new IntersectionObserver(
        (entradas) => {
          entradas.forEach((entrada) => {
            const video = entrada.target;
            if (entrada.isIntersecting) reproducirVideo(video);
            else if (!video.paused) video.pause();
          });
        },
        { threshold: 0.15 }
      );
      videosBucle.forEach((video) => {
        video.muted = true;
        observadorVideos.observe(video);
      });
    } else {
      videosBucle.forEach(reproducirVideo);
    }
  }

  /* ------------------------------------------------------------------
     Encabezado: fondo al hacer scroll y menú móvil
     ------------------------------------------------------------------ */
  const header = $("#siteHeader");
  const nav = $("#nav");
  const navToggle = $("#navToggle");
  const waFloat = $("#waFloat");
  const heroSeccion = $("#inicio");
  const seccionCotizar = $("#cotizar");

  function actualizarHeader() {
    if (header) header.classList.toggle("is-scrolled", window.scrollY > 24);
  }

  // El botón flotante aparece al salir de la portada y se esconde cuando la
  // persona ya está viendo el formulario, para no tapar nada.
  function actualizarFlotante() {
    if (!waFloat) return;
    const alto = window.innerHeight;
    let mostrar = true;
    if (heroSeccion) {
      const caja = heroSeccion.getBoundingClientRect();
      if (caja.bottom > alto * 0.45) mostrar = false;
    }
    if (seccionCotizar) {
      const caja = seccionCotizar.getBoundingClientRect();
      if (caja.top < alto * 0.72 && caja.bottom > alto * 0.35) mostrar = false;
    }
    waFloat.classList.toggle("is-visible", mostrar);
  }

  let cuadroPendiente = false;
  function alDesplazar() {
    if (cuadroPendiente) return;
    cuadroPendiente = true;
    window.requestAnimationFrame(() => {
      cuadroPendiente = false;
      actualizarHeader();
      actualizarFlotante();
    });
  }
  window.addEventListener("scroll", alDesplazar, { passive: true });
  window.addEventListener("resize", alDesplazar);
  actualizarHeader();
  actualizarFlotante();

  function cerrarNav() {
    if (!nav || !navToggle) return;
    nav.classList.remove("is-open");
    navToggle.setAttribute("aria-expanded", "false");
    navToggle.setAttribute("aria-label", "Abrir menú");
  }
  if (nav && navToggle) {
    navToggle.addEventListener("click", () => {
      const abierto = nav.classList.toggle("is-open");
      navToggle.setAttribute("aria-expanded", String(abierto));
      navToggle.setAttribute("aria-label", abierto ? "Cerrar menú" : "Abrir menú");
    });
    $$("a", nav).forEach((enlace) => enlace.addEventListener("click", cerrarNav));
    document.addEventListener("click", (evento) => {
      if (!nav.classList.contains("is-open")) return;
      if (!evento.target.closest("#nav") && !evento.target.closest("#navToggle")) cerrarNav();
    });
    document.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape") cerrarNav();
    });
  }

  /* ------------------------------------------------------------------
     Fotos de referencia (se comparten entre "Sube tu idea" y el cotizador)
     ------------------------------------------------------------------ */
  const archivos = []; // { id, file, url }
  let siguienteIdArchivo = 1;

  function mostrarErrorArchivos(mensaje) {
    $$('[data-error="archivos"]').forEach((el) => {
      el.textContent = mensaje || "";
      el.hidden = !mensaje;
    });
  }

  function renderPreviews() {
    $$("[data-previews]").forEach((contenedor) => {
      contenedor.innerHTML = "";
      if (!archivos.length) {
        contenedor.hidden = true;
        return;
      }
      contenedor.hidden = false;
      archivos.forEach((archivo) => {
        const tarjeta = document.createElement("div");
        tarjeta.className = "preview";

        const imagen = document.createElement("img");
        imagen.src = archivo.url;
        imagen.alt = `Vista previa de ${archivo.file.name}`;

        const nombre = document.createElement("span");
        nombre.className = "preview__name";
        nombre.textContent = archivo.file.name;

        const quitar = document.createElement("button");
        quitar.type = "button";
        quitar.className = "preview__remove";
        quitar.setAttribute("aria-label", `Quitar ${archivo.file.name}`);
        quitar.innerHTML = "&times;";
        quitar.addEventListener("click", () => quitarArchivo(archivo.id));

        tarjeta.append(imagen, nombre, quitar);
        contenedor.appendChild(tarjeta);
      });
    });

    $$("[data-dropzone]").forEach((zona) => {
      zona.classList.toggle("is-full", archivos.length >= MAX_ARCHIVOS);
    });
  }

  function agregarArchivos(lista) {
    mostrarErrorArchivos("");
    let mensaje = "";
    Array.from(lista || []).forEach((file) => {
      const tipoOk = TIPOS_VALIDOS.includes(file.type) || /\.(jpe?g|png|webp)$/i.test(file.name);
      if (!tipoOk) {
        mensaje = `“${file.name}” no es JPG, PNG ni WebP. Elige otro archivo.`;
        return;
      }
      if (file.size > MAX_BYTES) {
        mensaje = `“${file.name}” pesa más de 8 MB. Reduce su tamaño e inténtalo de nuevo.`;
        return;
      }
      if (archivos.length >= MAX_ARCHIVOS) {
        mensaje = `Puedes subir como máximo ${MAX_ARCHIVOS} fotos.`;
        return;
      }
      const repetido = archivos.some(
        (a) =>
          a.file.name === file.name &&
          a.file.size === file.size &&
          a.file.lastModified === file.lastModified
      );
      if (repetido) return;
      archivos.push({ id: siguienteIdArchivo++, file, url: URL.createObjectURL(file) });
    });
    if (mensaje) mostrarErrorArchivos(mensaje);
    renderPreviews();
  }

  function quitarArchivo(id) {
    const indice = archivos.findIndex((a) => a.id === id);
    if (indice === -1) return;
    URL.revokeObjectURL(archivos[indice].url);
    archivos.splice(indice, 1);
    mostrarErrorArchivos("");
    renderPreviews();
  }

  function liberarArchivos() {
    archivos.forEach((a) => URL.revokeObjectURL(a.url));
    archivos.length = 0;
    mostrarErrorArchivos("");
    renderPreviews();
  }

  $$("[data-dropzone]").forEach((zona) => {
    const input = $('input[type="file"]', zona);
    if (!input) return;
    zona.addEventListener("click", (evento) => {
      if (evento.target !== input) input.click();
    });
    zona.addEventListener("keydown", (evento) => {
      if (evento.key === "Enter" || evento.key === " ") {
        evento.preventDefault();
        input.click();
      }
    });
    input.addEventListener("click", (evento) => evento.stopPropagation());
    input.addEventListener("change", () => {
      agregarArchivos(input.files);
      input.value = "";
    });
    ["dragenter", "dragover"].forEach((nombre) => {
      zona.addEventListener(nombre, (evento) => {
        evento.preventDefault();
        evento.stopPropagation();
        zona.classList.add("is-dragover");
      });
    });
    ["dragleave", "dragend"].forEach((nombre) => {
      zona.addEventListener(nombre, (evento) => {
        evento.preventDefault();
        evento.stopPropagation();
        zona.classList.remove("is-dragover");
      });
    });
    zona.addEventListener("drop", (evento) => {
      evento.preventDefault();
      evento.stopPropagation();
      zona.classList.remove("is-dragover");
      if (evento.dataTransfer && evento.dataTransfer.files.length) {
        agregarArchivos(evento.dataTransfer.files);
      }
    });
  });

  // Evita que el navegador abra una foto si se suelta fuera de la zona de subida.
  ["dragover", "drop"].forEach((nombre) => {
    window.addEventListener(nombre, (evento) => {
      if (!evento.target.closest || !evento.target.closest("[data-dropzone]")) evento.preventDefault();
    });
  });

  /* ------------------------------------------------------------------
     "Sube tu idea": pasar fotos y texto al cotizador
     ------------------------------------------------------------------ */
  const ideaNota = $("#ideaNota");
  const botonIdea = $("#ideaContinuar");
  const formCotizar = $("#formCotizar");
  const panelCotizador = $("#cotizadorPanel");
  const descripcionInput = formCotizar ? formCotizar.elements["descripcion"] : null;
  const contador = $("[data-contador]");

  function actualizarContador() {
    if (contador && descripcionInput) contador.textContent = `${descripcionInput.value.length}/800`;
  }
  if (descripcionInput) {
    descripcionInput.addEventListener("input", actualizarContador);
    actualizarContador();
  }

  if (botonIdea) {
    botonIdea.addEventListener("click", () => {
      const nota = ideaNota ? ideaNota.value.trim() : "";
      let llevoNota = false;
      if (nota && descripcionInput && !descripcionInput.value.trim()) {
        descripcionInput.value = nota;
        actualizarContador();
        llevoNota = true;
      }
      if (descripcionInput && nota) limpiarErrorCampo(descripcionInput);
      const seccionCotizar = $("#cotizar");
      if (seccionCotizar) seccionCotizar.scrollIntoView({ behavior: scrollSuave, block: "start" });
      if (panelCotizador) {
        panelCotizador.classList.remove("is-highlight");
        void panelCotizador.offsetWidth;
        panelCotizador.classList.add("is-highlight");
      }
      const cuantas = archivos.length;
      if (cuantas || llevoNota) {
        const detalleFotos = cuantas ? ` con ${cuantas} foto${cuantas === 1 ? "" : "s"}` : "";
        toast(`Idea lista${detalleFotos}. Completa tus datos para enviarla.`);
      } else {
        toast("Completa el formulario para cotizar tu idea.");
      }
      window.setTimeout(
        () => {
          if (!descripcionInput) return;
          const foco = descripcionInput.value.trim() ? formCotizar.elements["nombre"] : descripcionInput;
          if (foco) foco.focus({ preventScroll: true });
        },
        prefiereMenosMovimiento ? 0 : 600
      );
    });
  }

  /* ------------------------------------------------------------------
     Validación y envío de formularios
     ------------------------------------------------------------------ */
  function contenedorCampo(input) {
    return input.closest(".field") || input.closest(".check");
  }

  function limpiarErrorCampo(input) {
    const contenedor = contenedorCampo(input);
    if (!contenedor) return;
    contenedor.classList.remove("is-invalid");
    input.removeAttribute("aria-invalid");
    $$(".field__error, .check__error", contenedor).forEach((el) => el.remove());
  }

  function marcarErrorCampo(input, mensaje) {
    const contenedor = contenedorCampo(input);
    if (!contenedor) return;
    contenedor.classList.add("is-invalid");
    input.setAttribute("aria-invalid", "true");
    let error = contenedor.querySelector(".field__error, .check__error");
    if (!error) {
      error = document.createElement("span");
      error.className = contenedor.classList.contains("check") ? "check__error" : "field__error";
      contenedor.appendChild(error);
    }
    error.textContent = mensaje;
  }

  function mensajeRequerido(input) {
    if (input.tagName === "SELECT") {
      const mensajes = {
        estilo: "Elige un estilo.",
        color: "Elige una opción de color.",
        tamano: "Elige un tamaño.",
        zona: "Elige la zona del cuerpo.",
        hora: "Elige un horario preferido.",
        experiencia: "Elige tu experiencia.",
      };
      return mensajes[input.name] || "Elige una opción de la lista.";
    }
    const mensajes = {
      nombre: "Escribe tu nombre completo.",
      whatsapp: "Escribe tu número de WhatsApp.",
      descripcion: "Cuéntanos qué te quieres tatuar.",
      fecha: "Elige la fecha que prefieres.",
      estilos: "Cuéntanos qué estilos dominas.",
      mensaje: "Cuéntanos un poco más de ti.",
    };
    return mensajes[input.name] || "Completa este campo.";
  }

  function validarCampo(input) {
    limpiarErrorCampo(input);
    const valor = (input.value || "").trim();

    if (input.type === "checkbox") {
      if (input.required && !input.checked) {
        marcarErrorCampo(input, "Debes aceptar el aviso del adelanto para agendar tu cita.");
        return false;
      }
      return true;
    }
    if (input.required && !valor) {
      marcarErrorCampo(input, mensajeRequerido(input));
      return false;
    }
    if (input.name === "whatsapp" && valor) {
      const digitos = valor.replace(/\D/g, "");
      if (digitos.length < 8 || digitos.length > 15) {
        marcarErrorCampo(input, "Escribe un número de WhatsApp válido (10 dígitos si estás en México).");
        return false;
      }
    }
    if (input.name === "descripcion" && valor && valor.length < 10) {
      marcarErrorCampo(input, "Cuéntanos un poco más de tu idea (mínimo 10 caracteres).");
      return false;
    }
    if (input.name === "mensaje" && valor && valor.length < 15) {
      marcarErrorCampo(input, "Cuéntanos un poco más de ti y de tu trabajo (mínimo 15 caracteres).");
      return false;
    }
    if (input.name === "fecha" && valor) {
      if (input.min && valor < input.min) {
        marcarErrorCampo(input, "Elige una fecha a partir de mañana.");
        return false;
      }
      if (input.max && valor > input.max) {
        marcarErrorCampo(input, "Elige una fecha dentro del próximo año.");
        return false;
      }
    }
    if (input.name === "portafolio" && valor) {
      const normalizado = /^https?:\/\//i.test(valor) ? valor : `https://${valor}`;
      try {
        const url = new URL(normalizado);
        if (!url.hostname.includes(".")) throw new Error("sin dominio");
      } catch (_) {
        marcarErrorCampo(input, "Escribe un link válido, por ejemplo https://instagram.com/tuuser");
        return false;
      }
    }
    return true;
  }

  function mostrarAlerta(form, mensaje) {
    const alerta = $("[data-form-alert]", form);
    if (!alerta) return;
    alerta.textContent = mensaje || "";
    alerta.hidden = !mensaje;
  }

  function validarFormulario(form, campos) {
    let primeroInvalido = null;
    campos.forEach((campo) => {
      if (!validarCampo(campo) && !primeroInvalido) primeroInvalido = campo;
    });
    if (primeroInvalido) {
      primeroInvalido.focus({ preventScroll: true });
      primeroInvalido.scrollIntoView({ behavior: scrollSuave, block: "center" });
      return false;
    }
    return true;
  }

  // Al corregir un campo, quitamos su aviso de error.
  document.addEventListener("input", (evento) => {
    const el = evento.target;
    if (el.matches && el.matches("input:not([type=file]):not(.hp), select, textarea")) limpiarErrorCampo(el);
  });
  document.addEventListener("change", (evento) => {
    const el = evento.target;
    if (el.matches && el.matches("select")) {
      el.classList.toggle("has-value", Boolean(el.value));
      limpiarErrorCampo(el);
    }
  });
  $$(".field select").forEach((select) => select.classList.toggle("has-value", Boolean(select.value)));

  /* ------------------------- Formulario de cotización ------------------------- */
  const citaFields = $("#citaFields");
  const radioTipo = formCotizar ? $$('[name="tipo"]', formCotizar) : [];
  const camposCita = formCotizar
    ? ["fecha", "hora", "adelanto"].map((nombre) => formCotizar.elements[nombre]).filter(Boolean)
    : [];
  const etiquetaEnviar = $("#btnEnviar .btn__label");

  function esTipoCita() {
    if (!formCotizar) return false;
    const marcado = $('[name="tipo"]:checked', formCotizar);
    return Boolean(marcado && marcado.value === "cita");
  }

  function aplicarTipoSolicitud() {
    if (!formCotizar || !citaFields) return;
    const cita = esTipoCita();
    citaFields.hidden = !cita;
    camposCita.forEach((campo) => {
      campo.required = cita;
      if (!cita) limpiarErrorCampo(campo);
    });
    if (etiquetaEnviar) etiquetaEnviar.textContent = cita ? "Solicitar mi cita" : "Enviar mi solicitud";
  }

  if (formCotizar) {
    radioTipo.forEach((radio) => radio.addEventListener("change", aplicarTipoSolicitud));
    aplicarTipoSolicitud();

    formCotizar.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      if (formCotizar.dataset.enviando === "1") return;
      mostrarAlerta(formCotizar, "");

      const campos = $$("input, select, textarea", formCotizar).filter(
        (el) => !el.classList.contains("hp") && el.type !== "file" && el.type !== "radio"
      );
      if (!validarFormulario(formCotizar, campos)) return;

      const cita = esTipoCita();
      const datos = new FormData();
      ["tipo", "nombre", "whatsapp", "instagram", "estilo", "color", "tamano", "zona", "descripcion", "empresa"].forEach(
        (nombre) => datos.append(nombre, formCotizar.elements[nombre] ? formCotizar.elements[nombre].value : "")
      );
      if (cita) {
        datos.append("fecha", formCotizar.elements["fecha"].value);
        datos.append("hora", formCotizar.elements["hora"].value);
        datos.append("adelanto", formCotizar.elements["adelanto"].checked ? "1" : "0");
      }
      archivos.forEach((archivo) => datos.append("archivos", archivo.file, archivo.file.name));

      const boton = $("#btnEnviar");
      const textoOriginal = etiquetaEnviar ? etiquetaEnviar.textContent : "Enviar mi solicitud";
      if (boton) boton.disabled = true;
      if (etiquetaEnviar) etiquetaEnviar.textContent = "Enviando…";
      formCotizar.dataset.enviando = "1";

      try {
        const respuesta = await fetch("/api/cotizaciones", {
          method: "POST",
          body: datos,
          headers: { Accept: "application/json" },
        });
        let resultado = null;
        try {
          resultado = await respuesta.json();
        } catch (_) {
          /* respuesta sin JSON */
        }
        if (!respuesta.ok || !resultado || !resultado.ok) {
          if (resultado && resultado.errores) {
            Object.entries(resultado.errores).forEach(([campo, mensaje]) => {
              if (campo === "archivos") {
                mostrarErrorArchivos(mensaje);
              } else {
                const elemento = formCotizar.elements[campo];
                if (elemento && elemento.tagName) marcarErrorCampo(elemento, mensaje);
              }
            });
          }
          mostrarAlerta(
            formCotizar,
            (resultado && resultado.error) || "No pudimos enviar tu solicitud. Revisa tu conexión e inténtalo de nuevo."
          );
          return;
        }
        mostrarExitoCotizacion(resultado.folio, cita, textoOriginal);
      } catch (_) {
        mostrarAlerta(formCotizar, "No pudimos conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.");
      } finally {
        if (boton) boton.disabled = false;
        if (etiquetaEnviar) etiquetaEnviar.textContent = cita ? "Solicitar mi cita" : textoOriginal;
        delete formCotizar.dataset.enviando;
      }
    });
  }

  function mostrarExitoCotizacion(folio, cita, _textoOriginal) {
    const panelExito = $("#cotizacionExito");
    if (!formCotizar || !panelExito) return;

    const nombreCompleto = (formCotizar.elements["nombre"].value || "").trim();
    const primerNombre = nombreCompleto.split(/\s+/)[0] || "";
    const estilo = formCotizar.elements["estilo"].value;
    const color = formCotizar.elements["color"].value;
    const tamano = formCotizar.elements["tamano"].value;
    const zona = formCotizar.elements["zona"].value;
    const fecha = cita ? formCotizar.elements["fecha"].value : "";
    const hora = cita ? formCotizar.elements["hora"].value : "";
    const cuantasFotos = archivos.length;

    $("#exitoNombre").textContent = primerNombre;
    $("#exitoMensaje").textContent = cita
      ? "Recibimos tu solicitud de cita. Te escribiremos por WhatsApp para confirmar disponibilidad y compartirte los datos del adelanto de $200 MXN."
      : "Recibimos tu idea. Te escribiremos por WhatsApp con tu cotización personalizada.";

    const resumen = $("#exitoResumen");
    resumen.innerHTML = "";
    const filas = [
      ["Solicitud", cita ? "Cita" : "Cotización"],
      ["Estilo", estilo],
      ["Color", color],
      ["Tamaño", tamano],
      ["Zona", zona],
    ];
    if (cita) {
      const partes = fecha.split("-");
      const fechaBonita = partes.length === 3 ? `${partes[2]}/${partes[1]}/${partes[0]}` : fecha;
      filas.push(["Fecha preferida", fechaBonita]);
      filas.push(["Horario", hora]);
      filas.push(["Adelanto", "Aceptado ($200 MXN, se descuenta del precio total)"]);
    }
    if (cuantasFotos) filas.push(["Referencias", `${cuantasFotos} foto${cuantasFotos === 1 ? "" : "s"}`]);
    filas.forEach(([clave, valor]) => {
      const dt = document.createElement("dt");
      dt.textContent = clave;
      const dd = document.createElement("dd");
      dd.textContent = valor;
      resumen.append(dt, dd);
    });

    $("#exitoFolio").textContent = folio;

    const botonWa = $("#exitoWa");
    if (botonWa) {
      if (CONFIG.whatsappUrl) {
        const texto = cita
          ? `Hola, soy ${primerNombre}. Envié mi solicitud de cita (${folio}) en la página: ${estilo}, ${color}, ${tamano}, zona ${zona}.`
          : `Hola, soy ${primerNombre}. Envié mi solicitud de cotización (${folio}) en la página: ${estilo}, ${color}, ${tamano}, zona ${zona}.`;
        botonWa.href = `${CONFIG.whatsappUrl}?text=${encodeURIComponent(texto)}`;
        botonWa.hidden = false;
      } else {
        botonWa.hidden = true;
      }
    }

    formCotizar.hidden = true;
    panelExito.hidden = false;
    liberarArchivos();
    panelExito.focus({ preventScroll: true });
    if (panelCotizador) panelCotizador.scrollIntoView({ behavior: scrollSuave, block: "center" });
  }

  const botonOtra = $("#btnOtraSolicitud");
  if (botonOtra && formCotizar) {
    botonOtra.addEventListener("click", () => {
      formCotizar.reset();
      mostrarAlerta(formCotizar, "");
      $$(".is-invalid", formCotizar).forEach((el) => el.classList.remove("is-invalid"));
      $$(".field__error, .check__error", formCotizar).forEach((el) => el.remove());
      $$("select", formCotizar).forEach((select) => select.classList.toggle("has-value", Boolean(select.value)));
      aplicarTipoSolicitud();
      actualizarContador();
      $("#cotizacionExito").hidden = true;
      formCotizar.hidden = false;
      if (etiquetaEnviar) etiquetaEnviar.textContent = "Enviar mi solicitud";
      formCotizar.scrollIntoView({ behavior: scrollSuave, block: "start" });
      const primero = formCotizar.elements["nombre"];
      if (primero) primero.focus({ preventScroll: true });
    });
  }

  /* ------------------------- Modal de postulación ------------------------- */
  const modalEquipo = $("#modalEquipo");
  const formEquipo = $("#formEquipo");

  function abrirModalEquipo() {
    if (!modalEquipo) return;
    if (typeof modalEquipo.showModal === "function") {
      modalEquipo.showModal();
      document.documentElement.classList.add("modal-open");
    } else {
      modalEquipo.setAttribute("open", "");
    }
  }
  function cerrarModalEquipo() {
    if (!modalEquipo) return;
    if (typeof modalEquipo.close === "function") modalEquipo.close();
    else modalEquipo.removeAttribute("open");
  }

  if (modalEquipo) {
    $$("[data-open-modal]").forEach((boton) => boton.addEventListener("click", abrirModalEquipo));
    $$("[data-close-modal]", modalEquipo).forEach((boton) => boton.addEventListener("click", cerrarModalEquipo));
    modalEquipo.addEventListener("click", (evento) => {
      if (evento.target === modalEquipo) cerrarModalEquipo();
    });
    modalEquipo.addEventListener("close", () => {
      document.documentElement.classList.remove("modal-open");
      // Si ya se envió la postulación, preparamos el formulario para la próxima vez.
      const exito = $("#equipoExito");
      const envoltura = $("#equipoFormWrap");
      if (exito && !exito.hidden && formEquipo && envoltura) {
        window.setTimeout(() => {
          formEquipo.reset();
          $$("select", formEquipo).forEach((select) => select.classList.toggle("has-value", Boolean(select.value)));
          $$(".is-invalid", formEquipo).forEach((el) => el.classList.remove("is-invalid"));
          mostrarAlerta(formEquipo, "");
          exito.hidden = true;
          envoltura.hidden = false;
        }, 250);
      }
    });
  }

  if (formEquipo) {
    formEquipo.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      if (formEquipo.dataset.enviando === "1") return;
      mostrarAlerta(formEquipo, "");
      const campos = $$("input, select, textarea", formEquipo).filter((el) => !el.classList.contains("hp"));
      if (!validarFormulario(formEquipo, campos)) return;

      const datos = {};
      ["nombre", "whatsapp", "instagram", "portafolio", "estilos", "experiencia", "mensaje", "empresa"].forEach(
        (nombre) => {
          datos[nombre] = formEquipo.elements[nombre] ? formEquipo.elements[nombre].value.trim() : "";
        }
      );

      const boton = $('button[type="submit"]', formEquipo);
      const etiqueta = boton ? $(".btn__label", boton) : null;
      const textoOriginal = etiqueta ? etiqueta.textContent : "";
      if (boton) boton.disabled = true;
      if (etiqueta) etiqueta.textContent = "Enviando…";
      formEquipo.dataset.enviando = "1";

      try {
        const respuesta = await fetch("/api/postulaciones", {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify(datos),
        });
        let resultado = null;
        try {
          resultado = await respuesta.json();
        } catch (_) {
          /* respuesta sin JSON */
        }
        if (!respuesta.ok || !resultado || !resultado.ok) {
          if (resultado && resultado.errores) {
            Object.entries(resultado.errores).forEach(([campo, mensaje]) => {
              const elemento = formEquipo.elements[campo];
              if (elemento && elemento.tagName) marcarErrorCampo(elemento, mensaje);
            });
          }
          mostrarAlerta(
            formEquipo,
            (resultado && resultado.error) || "No pudimos enviar tu postulación. Inténtalo de nuevo."
          );
          return;
        }
        const primerNombre = (datos.nombre || "").split(/\s+/)[0] || "";
        $("#equipoExitoNombre").textContent = primerNombre;
        $("#equipoExitoFolio").textContent = resultado.folio;
        $("#equipoFormWrap").hidden = true;
        const exito = $("#equipoExito");
        exito.hidden = false;
        exito.focus({ preventScroll: true });
        const caja = $(".modal__box", modalEquipo || document);
        if (caja) caja.scrollTop = 0;
      } catch (_) {
        mostrarAlerta(formEquipo, "No pudimos conectar con el servidor. Inténtalo de nuevo.");
      } finally {
        if (boton) boton.disabled = false;
        if (etiqueta) etiqueta.textContent = textoOriginal;
        delete formEquipo.dataset.enviando;
      }
    });
  }

  /* ------------------------------------------------------------------
     Galería: pestañas y visor de fotos (lightbox)
     ------------------------------------------------------------------ */
  const tabsGaleria = $$("[data-galeria-tab]");
  const panelesGaleria = $$("[data-galeria-panel]");

  function activarTabGaleria(indice) {
    tabsGaleria.forEach((tab, i) => {
      const activo = i === indice;
      tab.classList.toggle("is-active", activo);
      tab.setAttribute("aria-selected", String(activo));
      tab.tabIndex = activo ? 0 : -1;
    });
    panelesGaleria.forEach((panel, i) => {
      panel.hidden = i !== indice;
    });
  }

  tabsGaleria.forEach((tab, indice) => {
    tab.addEventListener("click", () => activarTabGaleria(indice));
    tab.addEventListener("keydown", (evento) => {
      if (evento.key !== "ArrowRight" && evento.key !== "ArrowLeft") return;
      evento.preventDefault();
      const paso = evento.key === "ArrowRight" ? 1 : -1;
      const siguiente = (indice + paso + tabsGaleria.length) % tabsGaleria.length;
      tabsGaleria[siguiente].focus();
      activarTabGaleria(siguiente);
    });
  });

  const lightbox = $("#lightbox");
  const lightboxImg = $("#lightboxImg");
  const lightboxCaption = $("#lightboxCaption");
  let elementosGaleria = [];
  let indiceGaleria = 0;

  function itemsDeGaleria(item) {
    const grupo = item.closest("[data-galeria-group]");
    if (grupo) return $$("[data-galeria-item]", grupo);
    const panelVisible = panelesGaleria.find((panel) => !panel.hidden);
    if (panelVisible) return $$("[data-galeria-item]", panelVisible);
    return $$("[data-galeria-item]");
  }

  function mostrarFotoGaleria() {
    const item = elementosGaleria[indiceGaleria];
    if (!item || !lightboxImg) return;
    lightboxImg.src = item.dataset.src || "";
    lightboxImg.alt = item.dataset.caption || "Foto del estudio";
    if (lightboxCaption) lightboxCaption.textContent = item.dataset.caption || "";
    const varias = elementosGaleria.length > 1;
    $$("[data-lightbox-prev], [data-lightbox-next]", lightbox || document).forEach((boton) => {
      boton.hidden = !varias;
    });
  }

  function moverGaleria(paso) {
    if (!elementosGaleria.length) return;
    indiceGaleria = (indiceGaleria + paso + elementosGaleria.length) % elementosGaleria.length;
    mostrarFotoGaleria();
  }

  function abrirGaleria(item) {
    if (!lightbox) return;
    elementosGaleria = itemsDeGaleria(item);
    indiceGaleria = Math.max(0, elementosGaleria.indexOf(item));
    mostrarFotoGaleria();
    if (typeof lightbox.showModal === "function") {
      lightbox.showModal();
      document.documentElement.classList.add("modal-open");
    }
  }

  $$("[data-galeria-item]").forEach((item) => {
    item.addEventListener("click", () => abrirGaleria(item));
  });

  if (lightbox) {
    const cerrarGaleria = () => {
      if (typeof lightbox.close === "function") lightbox.close();
    };
    const botonCerrar = $("[data-lightbox-close]", lightbox);
    const botonAnterior = $("[data-lightbox-prev]", lightbox);
    const botonSiguiente = $("[data-lightbox-next]", lightbox);
    if (botonCerrar) botonCerrar.addEventListener("click", cerrarGaleria);
    if (botonAnterior) botonAnterior.addEventListener("click", () => moverGaleria(-1));
    if (botonSiguiente) botonSiguiente.addEventListener("click", () => moverGaleria(1));
    lightbox.addEventListener("click", (evento) => {
      if (evento.target === lightbox || evento.target.classList.contains("lightbox__inner")) cerrarGaleria();
    });
    lightbox.addEventListener("keydown", (evento) => {
      if (evento.key === "ArrowLeft") {
        evento.preventDefault();
        moverGaleria(-1);
      } else if (evento.key === "ArrowRight") {
        evento.preventDefault();
        moverGaleria(1);
      }
    });
    lightbox.addEventListener("close", () => {
      document.documentElement.classList.remove("modal-open");
      if (lightboxImg) lightboxImg.removeAttribute("src");
    });
  }

  /* ------------------------------------------------------------------
     Botón "Cotizar mi tatuaje" de la tarjeta del artista: lleva al formulario
     ------------------------------------------------------------------ */
  $$("[data-artista]").forEach((enlace) => {
    enlace.addEventListener("click", () => {
      window.setTimeout(() => {
        if (descripcionInput && !descripcionInput.value.trim()) descripcionInput.focus({ preventScroll: true });
      }, 650);
    });
  });
})();
