/* nvtwork: theme toggle, tool filter, copy-to-clipboard. Nothing else. */
(function () {
  "use strict";
  var root = document.documentElement;
  var KEY = "nvt-theme";

  // Dark mode toggle. Follows the system until the visitor picks a theme.
  var toggle = document.querySelector(".theme-toggle");
  function isDark() {
    if (root.dataset.theme) return root.dataset.theme === "dark";
    return !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  }
  function paintToggle() {
    if (toggle) toggle.setAttribute("aria-pressed", String(isDark()));
  }
  if (toggle) {
    toggle.hidden = false;
    paintToggle();
    toggle.addEventListener("click", function () {
      var next = isDark() ? "light" : "dark";
      root.dataset.theme = next;
      try { localStorage.setItem(KEY, next); } catch (e) { /* storage blocked: still works for this page */ }
      paintToggle();
    });
  }

  // Tool filter on /tools/
  var grid = document.getElementById("tool-grid");
  var filters = document.querySelector(".filters");
  var count = document.getElementById("count");
  if (grid && filters) {
    filters.hidden = false;
    var chips = filters.querySelectorAll("[data-filter]");
    var cards = grid.querySelectorAll("[data-cat]");
    var apply = function (cat) {
      var shown = 0;
      cards.forEach(function (card) {
        var match = cat === "all" || card.dataset.cat === cat;
        card.hidden = !match;
        if (match) shown += 1;
      });
      chips.forEach(function (chip) {
        chip.setAttribute("aria-pressed", String(chip.dataset.filter === cat));
      });
      if (count) {
        count.textContent = "Showing " + shown + " of " + cards.length + " tools";
      }
    };
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () { apply(chip.dataset.filter); });
    });
    apply("all");
  }

  // Copy buttons on code blocks
  document.addEventListener("click", function (event) {
    var button = event.target.closest && event.target.closest(".copy");
    if (!button) return;
    var figure = button.closest("figure");
    var code = figure && figure.querySelector("code");
    if (!code || !navigator.clipboard) return;
    var reset = function (label) {
      button.textContent = label;
      setTimeout(function () {
        button.textContent = "Copy";
        delete button.dataset.state;
      }, 1600);
    };
    navigator.clipboard.writeText(code.textContent).then(function () {
      button.dataset.state = "done";
      reset("Copied");
    }, function () {
      reset("Copy failed");
    });
  });

  // Hero art: characters near the pointer step aside. Skipped for reduced motion.
  var art = document.querySelector(".art");
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (art && !reduceMotion) {
    var glyphs = Array.prototype.slice.call(art.querySelectorAll("span"));
    var RADIUS = 84;   // px around the pointer that is affected
    var PUSH = 24;     // maximum px a character moves
    var homes = [];
    var displaced = [];
    var pointer = { x: 0, y: 0 };
    var inside = false;
    var frame = null;

    var measure = function () {
      homes = glyphs.map(function (el) {
        return { x: el.offsetLeft + el.offsetWidth / 2, y: el.offsetTop + el.offsetHeight / 2 };
      });
    };

    var paint = function () {
      frame = null;
      var next = [];
      for (var i = 0; i < glyphs.length; i++) {
        var dx = homes[i].x - pointer.x;
        var dy = homes[i].y - pointer.y;
        var d = Math.sqrt(dx * dx + dy * dy);
        if (inside && d < RADIUS) {
          var f = 1 - d / RADIUS;
          var k = (f * f * PUSH) / (d || 1);
          glyphs[i].style.transform = "translate(" + (dx * k).toFixed(1) + "px," + (dy * k).toFixed(1) + "px)";
          next.push(i);
        }
      }
      displaced.forEach(function (i) {
        if (next.indexOf(i) === -1) glyphs[i].style.transform = "";
      });
      displaced = next;
    };

    var schedule = function () {
      if (!frame) frame = requestAnimationFrame(paint);
    };

    art.addEventListener("pointermove", function (event) {
      var box = art.getBoundingClientRect();
      pointer.x = event.clientX - box.left;
      pointer.y = event.clientY - box.top;
      inside = true;
      schedule();
    });
    art.addEventListener("pointerleave", function () {
      inside = false;
      schedule();
    });
    window.addEventListener("resize", measure);
    window.addEventListener("load", measure);
    measure();
  }
})();
