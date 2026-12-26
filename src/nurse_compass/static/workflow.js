// Guided campus walkthrough: profile -> stages of rules -> staff briefing -> family handout.
// All content is set with textContent; state is kept in this browser only.
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("wf-data").textContent);
  var KEY = "nurse-compass-workflow";
  var state = load();
  var stepsEl = document.getElementById("wf-steps");
  var panelsEl = document.getElementById("wf-panels");

  function load() {
    var s;
    try { s = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { s = {}; }
    s.answers = s.answers || {};
    s.done = s.done || {};
    s.stage = s.stage || 0;
    s.lang = s.lang || "en";
    return s;
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* storage unavailable */ }
  }
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) { n.className = cls; }
    if (text !== undefined && text !== null) { n.textContent = text; }
    return n;
  }

  // ---- Which rules apply -------------------------------------------------
  function activeTags() {
    var tags = {};
    DATA.profile.forEach(function (q) {
      if (q.multi) {
        var picked = state.answers[q.id];
        q.options.forEach(function (o) {
          tags[o.tag] = !picked || picked.indexOf(o.tag) !== -1; // unanswered = show all
        });
      } else {
        tags[q.tag] = state.answers[q.id] !== "no"; // "yes" and "not sure" both show the rule
      }
    });
    return tags;
  }
  function applies(rule, tags) {
    if (!rule.when || !rule.when.length) { return true; }
    return rule.when.some(function (t) { return tags[t]; });
  }
  function stageRules(stage) {
    var tags = activeTags();
    return stage.rules.filter(function (r) { return applies(r, tags); });
  }
  function allRules() {
    var out = [];
    DATA.stages.forEach(function (s) { out = out.concat(stageRules(s)); });
    return out;
  }

  // Stage list: 0 = profile, 1..n = rule stages, n+1 = staff, n+2 = families
  var STAFF = DATA.stages.length + 1;
  var FAMILY = DATA.stages.length + 2;
  function stageName(i) {
    if (i === 0) { return "Your campus"; }
    if (i === STAFF) { return "Brief your staff"; }
    if (i === FAMILY) { return "Tell families"; }
    return DATA.stages[i - 1].name;
  }

  // ---- Progress and stepper ----------------------------------------------
  function renderProgress() {
    var rules = allRules();
    var done = rules.filter(function (r) { return state.done[r.id]; }).length;
    var pct = rules.length ? Math.round((done / rules.length) * 100) : 0;
    document.getElementById("wf-bar").style.width = pct + "%";
    document.getElementById("wf-count").textContent =
      "Stage " + (state.stage + 1) + " of " + (FAMILY + 1) + ": " + stageName(state.stage) +
      " \u00b7 " + done + " of " + rules.length + " rules in place (" + pct + "%)";

    stepsEl.textContent = "";
    for (var i = 0; i <= FAMILY; i++) {
      var li = el("li");
      var btn = el("button", "step");
      btn.type = "button";
      btn.setAttribute("data-go", String(i));
      var status = "";
      if (i >= 1 && i <= DATA.stages.length) {
        var sr = stageRules(DATA.stages[i - 1]);
        var sd = sr.filter(function (r) { return state.done[r.id]; }).length;
        status = sd + "/" + sr.length;
        if (sr.length && sd === sr.length) { btn.classList.add("complete"); }
      } else if (i === 0 && state.profiled) {
        btn.classList.add("complete");
      }
      if (i === state.stage) { btn.classList.add("current"); btn.setAttribute("aria-current", "step"); }
      btn.appendChild(el("span", "num", String(i + 1)));
      btn.appendChild(el("span", "label", stageName(i)));
      if (status) { btn.appendChild(el("span", "status", status)); }
      li.appendChild(btn);
      stepsEl.appendChild(li);
    }
    var cur = stepsEl.querySelector(".current");
    if (cur) { stepsEl.scrollLeft = cur.parentNode.offsetLeft - stepsEl.offsetLeft - 8; }
  }

  // ---- Panels --------------------------------------------------------------
  function navButtons(panel) {
    var row = el("div", "wf-nav no-print");
    if (state.stage > 0) {
      var back = el("button", "btn btn-quiet", "\u2190 Back");
      back.type = "button";
      back.setAttribute("data-go", String(state.stage - 1));
      row.appendChild(back);
    }
    if (state.stage < FAMILY) {
      var next = el("button", "btn", "Next: " + stageName(state.stage + 1) + " \u2192");
      next.type = "button";
      next.setAttribute("data-go", String(state.stage + 1));
      row.appendChild(next);
    }
    panel.appendChild(row);
  }

  function renderProfile(panel) {
    panel.appendChild(el("h2", null, "Stage 1: Your campus"));
    panel.appendChild(el("p", "hint", "These answers hide rules that don't apply to you. Choose \u201cNot sure\u201d to keep a rule showing."));
    var form = el("div", "profile");
    DATA.profile.forEach(function (q) {
      var fs = el("fieldset");
      fs.appendChild(el("legend", null, q.question));
      if (q.multi) {
        var picked = state.answers[q.id] || q.options.map(function (o) { return o.tag; });
        q.options.forEach(function (o) {
          var lab = el("label", "opt");
          var cb = el("input");
          cb.type = "checkbox";
          cb.checked = picked.indexOf(o.tag) !== -1;
          cb.addEventListener("change", function () {
            var cur = state.answers[q.id] || q.options.map(function (x) { return x.tag; });
            cur = cur.filter(function (t) { return t !== o.tag; });
            if (cb.checked) { cur.push(o.tag); }
            state.answers[q.id] = cur;
            save(); renderProgress();
          });
          lab.appendChild(cb);
          lab.appendChild(el("span", null, o.label));
          fs.appendChild(lab);
        });
      } else {
        [["yes", "Yes"], ["no", "No"], ["unsure", "Not sure"]].forEach(function (pair) {
          var lab = el("label", "opt");
          var rb = el("input");
          rb.type = "radio";
          rb.name = "q-" + q.id;
          rb.checked = (state.answers[q.id] || "unsure") === pair[0];
          rb.addEventListener("change", function () {
            state.answers[q.id] = pair[0];
            save(); renderProgress();
          });
          lab.appendChild(rb);
          lab.appendChild(el("span", null, pair[1]));
          fs.appendChild(lab);
        });
      }
      form.appendChild(fs);
    });
    panel.appendChild(form);
  }

  function renderRuleStage(panel, stage, index) {
    panel.appendChild(el("h2", null, "Stage " + (index + 1) + ": " + stage.name));
    if (stage.when) { panel.appendChild(el("p", "hint", "Use this when: " + stage.when)); }
    var rules = stageRules(stage);
    if (!rules.length) {
      panel.appendChild(el("p", "callout", "Nothing in this stage applies to your campus, based on your answers."));
    }
    rules.forEach(function (r) {
      var d = el("details", "req wf-rule");
      var sum = el("summary");
      var cb = el("input");
      cb.type = "checkbox";
      cb.className = "wf-check";
      cb.checked = !!state.done[r.id];
      cb.setAttribute("aria-label", "Mark in place: " + r.title);
      cb.addEventListener("click", function (ev) { ev.stopPropagation(); });
      cb.addEventListener("change", function () {
        state.done[r.id] = cb.checked;
        d.classList.toggle("is-done", cb.checked);
        save(); renderProgress();
      });
      d.classList.toggle("is-done", cb.checked);
      var text = el("span", "wf-text");
      text.appendChild(el("span", "req-title", r.title));
      text.appendChild(el("span", "req-short", r.short));
      var meta = el("span", "req-meta", r.deadline);
      if (r.review) { meta.appendChild(el("span", "badge badge-review", "Needs review")); }
      text.appendChild(meta);
      sum.appendChild(cb);
      sum.appendChild(text);
      d.appendChild(sum);

      var body = el("div", "req-body");
      var chain = el("div", "chain");
      var you = el("div", "chain-step");
      you.appendChild(el("h4", null, "1. What you do"));
      var ul = el("ul");
      r.actions.forEach(function (a) { ul.appendChild(el("li", null, a)); });
      you.appendChild(ul);
      chain.appendChild(you);
      var staff = el("div", "chain-step");
      staff.appendChild(el("h4", null, "2. Tell staff"));
      staff.appendChild(el("p", null, r.staff || "Nothing staff need to do for this one."));
      chain.appendChild(staff);
      var fam = el("div", "chain-step");
      fam.appendChild(el("h4", null, "3. Tell families"));
      if (r.family) {
        var en = DATA.family[0].sections[r.family];
        fam.appendChild(el("p", null, "Covered in the family handout: \u201c" + en.title + "\u201d (8 languages)."));
      } else {
        fam.appendChild(el("p", null, "No family message needed."));
      }
      chain.appendChild(fam);
      body.appendChild(chain);
      var law = el("p", "small");
      law.appendChild(document.createTextNode("The law: "));
      r.law.forEach(function (c, i) {
        if (i) { law.appendChild(document.createTextNode(" \u00b7 ")); }
        var a = el("a", null, c.label);
        a.href = c.url; a.target = "_blank"; a.rel = "noopener";
        law.appendChild(a);
      });
      law.appendChild(document.createTextNode(" \u00b7 "));
      var more = el("a", null, "Full details");
      more.href = r.url;
      law.appendChild(more);
      body.appendChild(law);
      d.appendChild(body);
      panel.appendChild(d);
    });
  }

  function toolbar(panel, copyText) {
    var row = el("div", "btn-row no-print");
    var p = el("button", "btn", "Print");
    p.type = "button";
    p.addEventListener("click", function () { window.print(); });
    row.appendChild(p);
    if (copyText) {
      var c = el("button", "btn btn-quiet", "Copy text");
      c.type = "button";
      c.addEventListener("click", function () {
        var done = function () { c.textContent = "Copied"; };
        try { navigator.clipboard.writeText(copyText()).then(done, function () { c.textContent = "Copy not allowed here"; }); }
        catch (e) { c.textContent = "Copy not allowed here"; }
      });
      row.appendChild(c);
    }
    panel.appendChild(row);
  }

  function renderStaff(panel) {
    panel.appendChild(el("h2", null, "Stage " + (STAFF + 1) + ": Brief your staff"));
    panel.appendChild(el("p", "hint", "A plain-language briefing for administrators and teachers, built from the rules that apply to your campus. Print it or paste it into an email."));
    var lines = [];
    var sheet = el("div", "briefing");
    sheet.appendChild(el("h3", "print-only", "Health and safety briefing for staff"));
    DATA.stages.forEach(function (s) {
      var items = stageRules(s).filter(function (r) { return r.staff; });
      if (!items.length) { return; }
      sheet.appendChild(el("h3", null, s.name));
      lines.push(s.name.toUpperCase());
      var ul = el("ul");
      items.forEach(function (r) {
        ul.appendChild(el("li", null, r.staff));
        lines.push("- " + r.staff);
      });
      sheet.appendChild(ul);
      lines.push("");
    });
    sheet.appendChild(el("p", "small", "Questions? Ask your campus nurse."));
    toolbar(panel, function () { return "Health and safety briefing for staff\n\n" + lines.join("\n") + "\nQuestions? Ask your campus nurse."; });
    panel.appendChild(sheet);
  }

  function renderFamily(panel) {
    panel.appendChild(el("h2", null, "Stage " + (FAMILY + 1) + ": Tell families"));
    panel.appendChild(el("p", "hint", "A family handout with only the topics that apply to your campus. Pick a language, then print or copy it."));
    var langs = el("div", "lang-switch no-print");
    DATA.family.forEach(function (f) {
      var b = el("button", null, f.name);
      b.type = "button";
      b.lang = f.code;
      if (f.code === state.lang) { b.setAttribute("aria-current", "page"); }
      b.addEventListener("click", function () { state.lang = f.code; save(); render(); });
      langs.appendChild(b);
    });
    panel.appendChild(langs);

    var fam = DATA.family.filter(function (f) { return f.code === state.lang; })[0] || DATA.family[0];
    var wanted = {};
    allRules().forEach(function (r) { if (r.family) { wanted[r.family] = true; } });
    var order = Object.keys(DATA.family[0].sections).filter(function (id) { return wanted[id]; });

    var sheet = el("article", "family");
    sheet.dir = fam.dir;
    sheet.lang = fam.code;
    sheet.appendChild(el("h3", null, fam.title));
    if (!fam.reviewed && fam.note) { sheet.appendChild(el("p", "callout", fam.note)); }
    var grid = el("div", "family-grid");
    var lines = [fam.title, ""];
    order.forEach(function (id) {
      var sec = fam.sections[id];
      var box = el("section", "family-section");
      box.appendChild(el("h2", null, sec.title));
      var ul = el("ul");
      lines.push(sec.title);
      sec.items.forEach(function (it) { ul.appendChild(el("li", null, it)); lines.push("- " + it); });
      lines.push("");
      box.appendChild(ul);
      grid.appendChild(box);
    });
    sheet.appendChild(grid);
    sheet.appendChild(el("p", "ask", fam.ask));
    lines.push(fam.ask);
    toolbar(panel, function () { return lines.join("\n"); });
    panel.appendChild(sheet);
  }

  function render() {
    panelsEl.textContent = "";
    var panel = el("section", "wf-panel");
    if (state.stage === 0) { renderProfile(panel); }
    else if (state.stage === STAFF) { renderStaff(panel); }
    else if (state.stage === FAMILY) { renderFamily(panel); }
    else { renderRuleStage(panel, DATA.stages[state.stage - 1], state.stage); }
    navButtons(panel);
    panelsEl.appendChild(panel);
    renderProgress();
  }

  document.addEventListener("click", function (ev) {
    var t = ev.target.closest ? ev.target.closest("[data-go]") : null;
    if (!t) { return; }
    if (state.stage === 0) { state.profiled = true; }
    state.stage = parseInt(t.getAttribute("data-go"), 10);
    save();
    render();
    document.querySelector(".wf-progress").scrollIntoView({ block: "start" });
  });

  render();
})();
