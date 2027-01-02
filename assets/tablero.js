/* Tablero de MGP. Usa window.MGP, que escribe scripts/build_search_data.py.

   - PAES: números de las preguntas por eje, con la habilidad destacada.
   - Capítulos: un concepto a la vez, con resumen si está en conceptos.js,
     y las preguntas que usan el capítulo. Los que llevan
     "body-classes: mgp-por-tema" muestran una sección completa a la vez.
   - Preguntas: franja del color del eje y "¿Necesitas recordar algo?". */
(() => {
  "use strict";
  const datos = window.MGP;
  const main = document.querySelector("main.content") || document.querySelector("main");
  if (!datos || !main) return;

  const meta = document.querySelector('meta[name="quarto:offset"]');
  const base = meta ? meta.content : "./";
  const PAES = "contenidos/paes/index.html";
  const EJES = ["Números", "Álgebra y funciones", "Geometría", "Probabilidad y estadística"];
  const HABILIDADES = ["Resolver problemas", "Representar", "Argumentar", "Modelar"];
  const PRUEBAS = [...new Set(datos.preguntas.map((q) => q.p))];

  // --- Utilidades ---------------------------------------------------------

  const el = (tag, attrs = {}, ...children) => {
    const node = document.createElement(tag);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    node.append(...children);
    return node;
  };
  const link = (text, url, attrs = {}) => el("a", { ...attrs, href: base + url }, String(text));
  const paes = (params) => PAES + "?" + new URLSearchParams(params);
  const axisClass = (name) => "mgp-eje-" + EJES.indexOf(name);
  const ofTest = (name) => datos.preguntas.filter((q) => q.p === name);
  const plural = (n) => n + (n === 1 ? " pregunta" : " preguntas");

  let path = decodeURI(window.location.pathname);
  if (path.endsWith("/")) path += "index.html";
  const isHere = (url) => path.endsWith("/" + url);

  const tile = (q, className) => {
    const label = `${q.p}, pregunta ${q.n}, ${q.e}, ${q.h}`;
    return link(q.n, q.u, { class: className, "aria-label": label, title: label });
  };

  // --- Página PAES ---------------------------------------------------------

  function startBoard(root) {
    const params = new URLSearchParams(window.location.search);
    const valid = (key, options) => (options.includes(params.get(key)) ? params.get(key) : "");
    const state = {
      prueba: valid("prueba", PRUEBAS) || PRUEBAS[0],
      habilidad: valid("habilidad", HABILIDADES),
      palabra: params.get("palabra") || "",
    };
    const hit = (q) => (!state.habilidad || q.h === state.habilidad)
      && (!state.palabra || q.k.includes(state.palabra));

    const choose = (key, value) => (event) => {
      state[key] = value;
      draw();
      // Al redibujar se pierde el foco: vuelve al mismo botón.
      const id = event.currentTarget.id;
      const same = id && document.getElementById(id);
      if (same) same.focus();
    };
    const button = (id, key, value, ...content) => {
      const node = el("button", {
        type: "button", id, "aria-pressed": String(state[key] === value),
      }, ...content);
      node.addEventListener("click", choose(key, value));
      return node;
    };

    function draw() {
      const filtered = Boolean(state.habilidad || state.palabra);
      const count = (questions) => {
        const hits = questions.filter(hit).length;
        return filtered ? `${hits} de ${plural(questions.length)}` : plural(questions.length);
      };

      const tests = el("div", { class: "mgp-pruebas", role: "group", "aria-label": "Elegir prueba" },
        ...PRUEBAS.map((name, i) => button(`mgp-prueba-${i}`, "prueba", name,
          el("strong", {}, name), el("span", {}, count(ofTest(name))))));

      const skills = el("div", { class: "mgp-habilidades", role: "group", "aria-label": "Destacar una habilidad" },
        el("span", {}, "Destacar habilidad"),
        ...["", ...HABILIDADES].map((name, i) => button(`mgp-habilidad-${i}`, "habilidad", name, name || "Todas")));

      const parts = [tests, skills];
      if (state.palabra) {
        const clear = el("button", { type: "button" }, "Quitar");
        clear.addEventListener("click", choose("palabra", ""));
        parts.push(el("p", { class: "mgp-palabra" }, "Palabra clave: ", el("strong", {}, state.palabra), " ", clear));
      }

      const questions = ofTest(state.prueba);
      EJES.forEach((axis) => {
        const own = questions.filter((q) => q.e === axis);
        parts.push(el("section", { class: `mgp-fila-eje ${axisClass(axis)}` },
          el("div", {}, el("h2", {}, axis), el("p", {}, count(own))),
          el("div", { class: "mgp-numeros" },
            ...own.map((q) => tile(q, hit(q) ? "mgp-numero" : "mgp-numero mgp-apagado")))));
      });

      const missing = questions.some((q, i) => q.n !== i + 1)
        ? " Faltan números porque el DEMRE publicó solo una selección."
        : "";
      const message = filtered
        ? `${questions.filter(hit).length} de ${plural(questions.length)} de ${state.prueba} con lo que elegiste.`
        : `Se muestran las ${plural(questions.length)} de ${state.prueba}.`;
      parts.push(el("p", { class: "mgp-nota", "aria-live": "polite" }, message + missing));
      root.replaceChildren(...parts);

      // La dirección guarda la elección, para volver a ella o compartirla.
      const query = new URLSearchParams();
      Object.entries(state).forEach(([key, value]) => { if (value) query.set(key, value); });
      try {
        window.history.replaceState(null, "", window.location.pathname + "?" + query);
      } catch (_) { /* Algunos navegadores lo impiden al abrir el archivo sin servidor. */ }
    }
    draw();
  }

  // --- Franja de título ----------------------------------------------------

  /** Pinta la página con el color del eje y devuelve el lugar del título. */
  function paintBanner(axis) {
    document.body.classList.add(axisClass(axis));
    return document.querySelector("#title-block-header .quarto-title")
      || document.querySelector("#title-block-header");
  }

  // --- Capítulos -----------------------------------------------------------

  /** Resumen de un concepto: idea, fórmula, ejemplo con barras y cuidado.
      "level" es el encabezado que corresponde al lugar donde se muestra. */
  function summaryCard(data, level = "h3") {
    const bars = data.b.map(([text, value, width]) => {
      const fill = el("span");
      fill.style.width = width + "%";
      return el("div", { class: "mgp-barra" },
        el("p", {}, el("span", {}, text), el("strong", {}, value)),
        el("div", { "aria-hidden": "true" }, fill));
    });
    return el("div", { class: "mgp-resumen" },
      el("p", {}, data.d),
      el("p", { class: "mgp-formula" }, data.f),
      el(level, {}, "Ejemplo"), ...bars,
      el(level, {}, "Cuidado"), el("p", {}, data.c),
      el(level, { class: "mgp-detalle" }, "En detalle"));
  }

  /** Muestra un concepto a la vez, con el índice a la izquierda.
      El texto del capítulo no se modifica: solo se oculta lo que no se eligió. */
  function startConcepts(onSelect) {
    const objects = [...main.querySelectorAll('.knowledge-object[id^="tag-"]')]
      .filter((object) => !object.parentElement.closest(".knowledge-object"));
    if (!objects.length) return;
    const summaries = window.MGP_CONCEPTOS || {};
    const titles = new Map(datos.conceptos.map((c) => [c.u.split("#")[1], c.t]));
    const concepts = objects.map((object) => {
      const summary = summaries[object.id.slice(4)];
      return { object, summary, title: (summary && summary.t) || titles.get(object.id) || object.title };
    }).filter((concept) => concept.title);
    if (!concepts.length) return;

    document.body.classList.add("mgp-capitulo");
    const outside = (node) => node.nodeType === 1
      && node.matches("#title-block-header, .mgp-relacionadas, .page-feedback, .mobile-page-toc, .identifier-control");
    const column = el("article", { class: "mgp-columna" });
    column.append(...[...main.childNodes].filter((node) => !outside(node)));
    const heading = el("div", { class: "mgp-concepto" });
    column.prepend(heading);

    const panel = el("nav", { class: "mgp-conceptos", "aria-label": "Conceptos del capítulo" });
    const buttons = [...concepts, null].map((concept) => {
      const button = el("button", { type: "button" }, concept ? concept.title : "Capítulo completo");
      button.addEventListener("click", () => {
        show(concept);
        try {
          window.history.replaceState(null, "", concept ? "#" + concept.object.id : "#capitulo");
        } catch (_) { /* Algunos navegadores lo impiden al abrir el archivo sin servidor. */ }
        if (column.getBoundingClientRect().top < 0) column.scrollIntoView();
      });
      panel.append(button);
      return [concept, button];
    });

    function show(concept) {
      column.querySelectorAll(".mgp-camino, .mgp-elegido")
        .forEach((node) => node.classList.remove("mgp-camino", "mgp-elegido"));
      column.classList.toggle("mgp-camino", Boolean(concept));
      if (concept) {
        concept.object.classList.add("mgp-elegido");
        for (let node = concept.object.parentElement; node !== column; node = node.parentElement) {
          node.classList.add("mgp-camino");
        }
      }
      heading.replaceChildren(...(concept ? [el("h2", {}, concept.title)] : []),
        ...(concept && concept.summary ? [summaryCard(concept.summary)] : []));
      buttons.forEach(([item, button]) => button.setAttribute("aria-pressed", String(item === concept)));
      onSelect(concept && concept.summary ? concept.summary.q : []);
    }

    /** Abre el concepto al que apunta la dirección; si es otra parte, el capítulo completo. */
    function openHash(first) {
      const target = window.location.hash && document.getElementById(decodeURIComponent(window.location.hash.slice(1)));
      const concept = target && concepts.find((c) => c.object.contains(target));
      if (concept) show(concept);
      else if (window.location.hash === "#capitulo" || (target && column.contains(target))) show(null);
      else if (first) show(concepts[0]);
      // Un enlace al concepto parte desde su título, no desde el texto en detalle.
      if (target) (concept && target === concept.object ? column : target).scrollIntoView();
    }

    const layout = el("div", { class: "mgp-dos-columnas" }, panel, column);
    const next = [...main.children].find((node) => node.matches(".mgp-relacionadas, .page-feedback"));
    if (next) next.before(layout);
    else main.append(layout);
    openHash(true);
    window.addEventListener("hashchange", () => openHash(false));
  }

  /** Muestra una sección a la vez, con todas sus subsecciones, en los capítulos
      con la clase mgp-por-tema. Son secciones los h2 que contienen conceptos, y
      subsecciones, sus h3 directos. El resto se lee en el capítulo completo.
      La lista usa enlaces: el historial del navegador funciona sin ayuda. */
  function startSections(onSelect) {
    const summaries = window.MGP_CONCEPTOS || {};

    /** Numera el encabezado dentro del capítulo y devuelve su rótulo para la lista. */
    const label = (node, number) => {
      const heading = node.querySelector(":scope > h2, :scope > h3");
      const text = heading.cloneNode(true);
      text.querySelectorAll(".header-section-number, .anchorjs-link").forEach((extra) => extra.remove());
      let mark = heading.querySelector(".header-section-number");
      if (!mark) {
        mark = el("span", { class: "header-section-number" });
        heading.prepend(mark, " ");
      }
      mark.textContent = number;
      mark.classList.add("mgp-numero-seccion");
      return `${number} ${text.textContent.trim()}`;
    };
    const anchor = (node, text) => el("a", { href: "#" + encodeURIComponent(node.id) }, text);

    const sections = [...main.querySelectorAll(":scope > section.level2")]
      .filter((node) => node.querySelector(".knowledge-object"))
      .map((node, i) => {
        const item = anchor(node, label(node, `${i + 1}.`));
        // Plegable: en el celular la lista va antes del texto y no debe taparlo.
        const parts = el("details", {}, el("summary", {}, "Subsecciones"),
          el("ol", {}, ...[...node.querySelectorAll(":scope > section.level3")]
            .map((part, j) => el("li", {}, anchor(part, label(part, `${i + 1}.${j + 1}`))))));
        const questions = [];
        node.querySelectorAll('.knowledge-object[id^="tag-"]').forEach((object) => {
          const summary = summaries[object.id.slice(4)];
          if (!summary) return;
          questions.push(...summary.q);
          object.before(summaryCard(summary, "h4"));
          object.parentElement.classList.add("mgp-con-resumen");
        });
        return { node, item, parts, questions };
      });
    if (!sections.length) return;

    document.body.classList.add("mgp-capitulo");
    const outside = (node) => node.nodeType === 1
      && node.matches("#title-block-header, .mgp-relacionadas, .page-feedback, .mobile-page-toc, .identifier-control");
    const column = el("article", { class: "mgp-columna" });
    column.append(...[...main.childNodes].filter((node) => !outside(node)));

    const complete = el("a", { class: "mgp-completo", href: "#capitulo" }, "Leer el capítulo completo");
    const panel = el("nav", { class: "mgp-conceptos mgp-secciones", "aria-label": "Secciones del capítulo" },
      el("ol", {}, ...sections.map(({ item, parts }) => el("li", {}, item, parts))), complete);

    const mark = (node, current) => {
      if (current) node.setAttribute("aria-current", "true");
      else node.removeAttribute("aria-current");
    };

    /** Abre una sección; sin sección, el capítulo completo. */
    function show(section) {
      column.classList.toggle("mgp-una-seccion", Boolean(section));
      sections.forEach((other) => {
        const open = other === section;
        other.node.classList.toggle("mgp-abierta", open);
        other.parts.hidden = !open;
        mark(other.item, open);
      });
      mark(complete, !section);
      onSelect(section ? section.questions : []);
    }

    const hashTarget = () => window.location.hash
      && document.getElementById(decodeURIComponent(window.location.hash.slice(1)));

    function scrollToTarget() {
      const target = hashTarget();
      if (!target || !column.contains(target)) return;
      // Un enlace al primer concepto de una subsección parte desde su título.
      const part = target.closest("section.level3");
      const first = part && part.querySelector(".knowledge-object") === target;
      (first ? part : target).scrollIntoView();
    }

    /** Abre la sección que contiene el destino de la dirección. */
    function openHash(first) {
      const target = hashTarget();
      const inside = Boolean(target) && column.contains(target);
      const section = inside && sections.find(({ node }) => node.contains(target));
      if (section) show(section);
      else if (inside || window.location.hash === "#capitulo") show(null);
      else if (first || !window.location.hash) show(sections[0]);
      else return;
      if (inside) scrollToTarget();
      else if (!first && column.getBoundingClientRect().top < 0) column.scrollIntoView();
    }

    const layout = el("div", { class: "mgp-dos-columnas" }, panel, column);
    const next = [...main.children].find((node) => node.matches(".mgp-relacionadas, .page-feedback"));
    if (next) next.before(layout);
    else main.append(layout);
    // Las subsecciones parten abiertas solo si la lista cabe al lado del texto.
    const beside = column.offsetLeft > panel.offsetLeft;
    sections.forEach(({ parts }) => { parts.open = beside; });
    openHash(true);
    window.addEventListener("hashchange", () => openHash(false));

    // Las fórmulas cambian de alto al dibujarse: se vuelve al destino, salvo que
    // la persona ya se haya movido.
    let moved = false;
    ["wheel", "touchstart", "pointerdown", "keydown"].forEach((name) => {
      window.addEventListener(name, () => { moved = true; }, { once: true, passive: true });
    });
    const settle = () => {
      const startup = window.MathJax && window.MathJax.startup;
      Promise.resolve(startup && startup.promise).then(() => { if (!moved) scrollToTarget(); });
    };
    if (document.readyState === "complete") settle();
    else window.addEventListener("load", settle, { once: true });
  }

  function startChapter(chapter) {
    const title = paintBanner(chapter.e);
    if (title) {
      const name = title.querySelector(".title");
      if (name) name.textContent = chapter.t;
      document.body.classList.add("mgp-franja-capitulo");
      title.prepend(el("p", { class: "mgp-franja-eje" }, chapter.e));
      const siblings = datos.capitulos.filter((c) => c.e === chapter.e && c !== chapter);
      title.append(el("nav", { class: "mgp-franja-enlaces", "aria-label": `Otros capítulos de ${chapter.e}` },
        ...siblings.map((c) => link(c.t, c.u))));
    }

    const tiles = relatedQuestions(chapter);
    const start = document.body.classList.contains("mgp-por-tema") ? startSections : startConcepts;
    start((numbers) => {
      tiles.forEach(([q, node]) => {
        node.classList.toggle("mgp-lleno", q.p === "M1 Invierno" && numbers.includes(q.n));
      });
    });
  }

  /** Agrega las preguntas que usan el capítulo y devuelve cada una con su enlace. */
  function relatedQuestions(chapter) {
    const tiles = [];
    const summaries = window.MGP_CONCEPTOS || {};
    const listed = [...main.querySelectorAll('.knowledge-object[id^="tag-"]')]
      .flatMap((object) => (summaries[object.id.slice(4)] || { q: [] }).q);
    const related = datos.preguntas.filter((q) => q.t.some(([, url]) => url.split("#")[0] === chapter.u)
      || (q.p === "M1 Invierno" && listed.includes(q.n)));
    if (!related.length) return tiles;
    const section = el("section", { class: "mgp-relacionadas", "aria-labelledby": "mgp-relacionadas" },
      el("h2", { id: "mgp-relacionadas" }, "Preguntas que usan este capítulo"));
    PRUEBAS.forEach((name) => {
      const own = related.filter((q) => q.p === name);
      if (!own.length) return;
      const nodes = own.map((q) => tile(q, "mgp-numero mgp-borde"));
      own.forEach((q, i) => tiles.push([q, nodes[i]]));
      section.append(el("div", { class: "mgp-fila-prueba" }, el("h3", {}, name), ...nodes));
    });
    const feedback = main.querySelector(".page-feedback");
    if (feedback) feedback.before(section);
    else main.append(section);
    return tiles;
  }

  // --- Preguntas -----------------------------------------------------------

  function startQuestion(question) {
    const title = paintBanner(question.e);
    document.body.classList.add("mgp-pregunta");

    // Franja: volver a la prueba y preguntas vecinas del mismo eje.
    if (title) {
      const axis = ofTest(question.p).filter((q) => q.e === question.e);
      const start = Math.max(0, Math.min(axis.indexOf(question) - 2, axis.length - 5));
      const near = axis.slice(start, start + 5).map((q) => {
        const node = tile(q, "");
        if (q === question) node.setAttribute("aria-current", "page");
        return node;
      });
      title.append(el("div", { class: "mgp-franja-pregunta" },
        link(`Volver a ${question.p} 2027`, paes({ prueba: question.p })),
        el("nav", { "aria-label": `Otras preguntas de ${question.e}` }, ...near)));
    }

    const heading = main.querySelector("h2");
    if (heading) heading.after(el("p", { class: "mgp-nota" }, `${question.e} · ${question.h}`));

    const group = (name, items) => (items.length
      ? [el("h3", {}, name), el("ul", {}, ...items.map((item) => el("li", {}, item)))]
      : []);
    const aside = el("aside", { class: "mgp-recordar", "aria-labelledby": "mgp-recordar" },
      el("h2", { id: "mgp-recordar" }, "¿Necesitas recordar algo?"),
      ...group("Palabras clave", question.k.map((k) => link(k, paes({ prueba: question.p, palabra: k })))),
      ...group("Contenidos", question.t.map(([text, url]) => link(text, url))),
      ...group("Objetivo de aprendizaje", [question.o ? link(question.o.t, question.o.u) : "Por asignar"]),
      ...group("Habilidad", [link(question.h,
        "contenidos/curriculum/habilidades.html#" + question.h.toLowerCase().replace(/ /g, "-"))]));

    const column = el("div", { class: "mgp-columna" });
    column.append(...[...main.childNodes].filter((node) => node.id !== "title-block-header"));
    main.append(el("div", { class: "mgp-dos-columnas" }, column, aside));
  }

  // --- Inicio --------------------------------------------------------------

  const board = document.getElementById("mgp-tablero");
  if (board) startBoard(board);
  const chapter = datos.capitulos.find((c) => isHere(c.u));
  if (chapter) startChapter(chapter);
  const question = datos.preguntas.find((q) => isHere(q.u));
  if (question) startQuestion(question);
})();
