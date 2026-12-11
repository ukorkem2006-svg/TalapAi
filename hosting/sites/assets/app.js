/* Іздеу жолының подсказкалары: /api/suggest арқылы. Тек textContent қолданылады (XSS жоқ). */
(function () {
  "use strict";
  // Мобильді мәзір JavaScript бар кезде ғана жиналады.
  // JavaScript сөндірілгенде барлық навигация сілтемелері қолжетімді қалады.
  var navToggle = document.querySelector(".nav-toggle");
  var navLinks = document.getElementById("site-nav");
  var navMore = document.querySelector(".nav-more");
  if (navToggle && navLinks) {
    document.documentElement.classList.add("js-nav");
    function closeNav() {
      navLinks.classList.remove("is-open");
      navToggle.setAttribute("aria-expanded", "false");
      navMore.open = false;
    }
    navToggle.addEventListener("click", function () {
      var opening = navToggle.getAttribute("aria-expanded") !== "true";
      navLinks.classList.toggle("is-open", opening);
      navToggle.setAttribute("aria-expanded", String(opening));
    });
    navLinks.addEventListener("click", function (event) {
      if (event.target.closest("a") && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
        closeNav();
      }
    });
    document.addEventListener("click", function (event) {
      if (!event.target.closest(".nav")) { closeNav(); }
      else if (!navMore.contains(event.target)) { navMore.open = false; }
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        if (navMore.open) {
          navMore.open = false;
          navMore.querySelector("summary").focus();
        } else if (navToggle.getAttribute("aria-expanded") === "true") {
          closeNav();
          navToggle.focus();
        }
      }
    });
    window.matchMedia("(max-width: 1150px)").addEventListener("change", closeNav);
  }

  if ("IntersectionObserver" in window && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    var reveal = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          reveal.unobserve(entry.target);
        }
      });
    }, {threshold: .08});
    document.querySelectorAll(".reveal:not(.is-visible)").forEach(function (element) {
      reveal.observe(element);
    });
  }

  // Official campus photos are loaded online. Strict CSP disallows inline onerror;
  // hide broken images and retain the decorative CSS background when offline.
  document.querySelectorAll('img[src^="https://korkyt.edu.kz/"]').forEach(function (img) {
    function hideBroken() { img.hidden = true; img.style.display = 'none'; }
    img.addEventListener('error', hideBroken);
    if (img.complete && !img.naturalWidth) hideBroken();
  });

  // Жаңа жауаптың көрінуі: ұзын чаттарда соңғы хабарға айналдыру.
  var chatWindow = document.querySelector(".chat-window");
  if (chatWindow) { chatWindow.scrollTop = chatWindow.scrollHeight; }

  var form = document.querySelector(".search-box");
  if (!form) { return; }
  var input = form.querySelector("input[name=q]");
  var list = form.querySelector(".suggest");
  var url = form.getAttribute("data-suggest-url");
  var items = [];
  var active = -1;
  var timer = null;
  var controller = null;

  function close() {
    list.hidden = true;
    list.textContent = "";
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    items = [];
    active = -1;
  }

  function setActive(index) {
    var nodes = list.children;
    if (active >= 0 && nodes[active]) {
      nodes[active].classList.remove("active");
      nodes[active].setAttribute("aria-selected", "false");
    }
    active = index;
    if (active >= 0 && nodes[active]) {
      nodes[active].classList.add("active");
      nodes[active].setAttribute("aria-selected", "true");
      input.setAttribute("aria-activedescendant", nodes[active].id);
      nodes[active].scrollIntoView({ block: "nearest" });
    } else {
      input.removeAttribute("aria-activedescendant");
    }
  }

  function highlight(el, text, query) {
    var at = query ? text.toLowerCase().indexOf(query.toLowerCase()) : -1;
    if (at < 0) { el.textContent = text; return; }
    el.appendChild(document.createTextNode(text.slice(0, at)));
    var mark = document.createElement("mark");
    mark.textContent = text.slice(at, at + query.length);
    el.appendChild(mark);
    el.appendChild(document.createTextNode(text.slice(at + query.length)));
  }

  function choose(index) {
    if (!items[index]) { return; }
    input.value = items[index].question;
    close();
    form.submit();
  }

  function render(query) {
    list.textContent = "";
    if (!items.length) { close(); return; }
    items.forEach(function (_item, i) {
      var li = document.createElement("li");
      li.id = "suggest-" + i;
      li.className = "suggest-item";
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", "false");
      var icon = document.createElement("span");
      icon.className = "suggest-icon";
      icon.textContent = items[i].icon || "";
      var text = document.createElement("span");
      text.className = "suggest-text";
      highlight(text, items[i].question, query);
      var cat = document.createElement("span");
      cat.className = "suggest-cat";
      cat.textContent = items[i].category;
      li.appendChild(icon);
      li.appendChild(text);
      li.appendChild(cat);
      // Pointer events mouse, touch және stylus үшін бірдей жұмыс істейді.
      li.addEventListener("pointerdown", function (event) {
        event.preventDefault();
        choose(i);
      });
      list.appendChild(li);
    });
    list.hidden = false;
    input.setAttribute("aria-expanded", "true");
    active = -1;
  }

  function load() {
    var query = input.value.trim();
    if (controller) { controller.abort(); }
    controller = typeof AbortController === "function" ? new AbortController() : null;
    var options = { headers: { Accept: "application/json" } };
    if (controller) { options.signal = controller.signal; }
    fetch(url + "?q=" + encodeURIComponent(query), options)
      .then(function (response) { return response.ok ? response.json() : { suggestions: [] }; })
      .then(function (data) {
        if (input.value.trim() !== query) { return; }
        items = data.suggestions || [];
        render(query);
      })
      .catch(function () { /* желі қатесі: подсказкасыз жұмыс істей береді */ });
  }

  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(load, 150);
  });
  input.addEventListener("focus", load);
  input.addEventListener("keydown", function (event) {
    if (list.hidden || !items.length) { return; }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActive((active + 1) % items.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive(active <= 0 ? items.length - 1 : active - 1);
    } else if (event.key === "Enter" && active >= 0) {
      event.preventDefault();
      choose(active);
    } else if (event.key === "Escape") {
      close();
    }
  });
  document.addEventListener("click", function (event) {
    if (!form.contains(event.target)) { close(); }
  });
})();

// Logos are optional external assets. Keep a clear local monogram if offline.
document.querySelectorAll('img[data-uni-logo]').forEach((img) => {
  img.addEventListener('load', () => { img.dataset.logoStatus = 'loaded'; });
  img.addEventListener('error', () => { img.dataset.logoStatus = 'failed'; });
  if (img.complete) img.dataset.logoStatus = img.naturalWidth ? 'loaded' : 'failed';
});
