// Small, dependency-free enhancements: search, print buttons and the saved checklist.
(function () {
  "use strict";
  var root = document.body.getAttribute("data-root") || "";

  // Print buttons
  document.querySelectorAll("[data-print]").forEach(function (btn) {
    btn.addEventListener("click", function () { window.print(); });
  });

  // Search (home page)
  var input = document.getElementById("q");
  var list = document.getElementById("results");
  if (input && list && window.SEARCH_INDEX) {
    var index = window.SEARCH_INDEX.map(function (item) {
      return { item: item, hay: (item.title + " " + item.topic + " " + item.text).toLowerCase() };
    });
    var render = function () {
      var terms = input.value.toLowerCase().split(/\s+/).filter(Boolean);
      list.textContent = "";
      if (!terms.length) { list.hidden = true; return; }
      var hits = index.filter(function (e) {
        return terms.every(function (t) { return e.hay.indexOf(t) !== -1; });
      }).slice(0, 12);
      if (!hits.length) {
        var none = document.createElement("li");
        none.textContent = "No matching requirements.";
        none.style.padding = ".55rem .7rem";
        list.appendChild(none);
      }
      hits.forEach(function (e) {
        var li = document.createElement("li");
        var a = document.createElement("a");
        a.href = root + e.item.url;
        a.textContent = e.item.title;
        var small = document.createElement("small");
        small.textContent = e.item.topic;
        a.appendChild(small);
        li.appendChild(a);
        list.appendChild(li);
      });
      list.hidden = false;
    };
    input.addEventListener("input", render);
    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") { input.value = ""; render(); }
      if (ev.key === "Enter") {
        var first = list.querySelector("a");
        if (first) { window.location.href = first.href; }
      }
    });
  }

  // Checklist saved in this browser only
  var boxes = document.querySelectorAll("[data-check]");
  if (boxes.length) {
    var KEY = "nurse-compass-checklist";
    var load = function () {
      try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; }
    };
    var state = load();
    var count = document.getElementById("done-count");
    var update = function () {
      var done = 0;
      boxes.forEach(function (b) { if (b.checked) { done++; } });
      if (count) { count.textContent = String(done); }
    };
    boxes.forEach(function (b) {
      b.checked = !!state[b.getAttribute("data-check")];
      b.addEventListener("change", function () {
        state[b.getAttribute("data-check")] = b.checked;
        try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* storage unavailable */ }
        update();
      });
    });
    update();
    var reset = document.getElementById("reset-checklist");
    if (reset) {
      reset.addEventListener("click", function () {
        state = {};
        try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ }
        boxes.forEach(function (b) { b.checked = false; });
        update();
      });
    }
  }
})();
