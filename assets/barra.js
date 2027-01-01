/* Menús de la barra superior.

   Bootstrap los abre con clic, toque y teclado. Aquí se agrega:
   - la apertura al pasar el mouse, solo con la barra desplegada;
   - la marca de la sección actual. */
(() => {
  "use strict";
  const menus = [...document.querySelectorAll("#quarto-header .navbar-nav > .dropdown")];
  if (!menus.length) return;

  // --- Sección actual: gana la opción con la dirección más específica --------

  // Quarto quita "index.html" de los enlaces al cargar: se comparan las rutas completas.
  const fullPath = (place) => place.pathname.replace(/\/$/, "/index.html");
  const path = fullPath(window.location);
  let best = { length: 0 };
  menus.forEach((menu) => {
    menu.querySelectorAll("a.dropdown-item").forEach((item) => {
      if (item.hash) return;
      const target = fullPath(item);
      const exact = target === path;
      const folder = target.endsWith("/index.html") ? target.slice(0, -"index.html".length) : "";
      if (!exact && !(folder && path.startsWith(folder))) return;
      const length = exact ? target.length : folder.length;
      if (length > best.length) best = { length, menu, item, exact };
    });
  });
  if (best.menu) {
    const toggle = best.menu.querySelector(".dropdown-toggle");
    toggle.classList.add("active");
    toggle.setAttribute("aria-current", "true");
    if (best.exact) {
      best.item.classList.add("active");
      best.item.setAttribute("aria-current", "page");
    }
  }

  // --- Apertura al pasar el mouse --------------------------------------------

  const wide = window.matchMedia("(hover: hover) and (min-width: 992px)");
  const OPEN = "mgp-abierto";

  const sync = (menu) => {
    const list = menu.querySelector(".dropdown-menu");
    const open = menu.classList.contains(OPEN) || list.classList.contains("show");
    menu.querySelector(".dropdown-toggle").setAttribute("aria-expanded", String(open));
  };
  const close = (menu) => {
    menu.classList.remove(OPEN);
    const dropdown = window.bootstrap
      && window.bootstrap.Dropdown.getInstance(menu.querySelector(".dropdown-toggle"));
    if (dropdown) dropdown.hide();
    sync(menu);
  };

  menus.forEach((menu) => {
    menu.addEventListener("pointerenter", (event) => {
      if (event.pointerType !== "mouse" || !wide.matches) return;
      menus.filter((other) => other !== menu).forEach(close);
      menu.classList.add(OPEN);
      sync(menu);
    });
    menu.addEventListener("pointerleave", (event) => {
      if (event.pointerType === "mouse" && wide.matches) close(menu);
    });
    // Bootstrap cambia aria-expanded al abrir y cerrar: se ajusta a lo que se ve.
    menu.addEventListener("shown.bs.dropdown", () => sync(menu));
    menu.addEventListener("hidden.bs.dropdown", () => sync(menu));

    // Una opción puede llevar a otra parte de la misma página: hay que despejarla.
    menu.querySelector(".dropdown-menu").addEventListener("click", (event) => {
      if (!event.target.closest("a.dropdown-item")) return;
      menu.classList.remove(OPEN);
      sync(menu);
      const toggler = document.querySelector("#quarto-header .navbar-toggler");
      if (toggler && document.querySelector("#navbarCollapse.show")) toggler.click();
    });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") menus.filter((menu) => menu.classList.contains(OPEN)).forEach(close);
  });
  wide.addEventListener("change", () => menus.forEach(close));
})();
