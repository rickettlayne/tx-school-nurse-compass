// School calendar planner: turns a school's key dates into a dated plan of
// legal deadlines and suggested tasks. Runs entirely in the browser.
(function () {
  "use strict";
  var KEY = "nurse-compass-planner";
  var FIELDS = ["first_day", "fall_semester_end", "spring_semester_start", "last_day"];
  var closures = []; // [{start: Date, end: Date, name}] days with no students
  var plan = [];

  // ---- Dates ---------------------------------------------------------------
  function parseDate(text) {
    text = (text || "").trim();
    var m = text.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
    if (m) { return new Date(+m[1], +m[2] - 1, +m[3]); }
    m = text.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2,4})$/); // Excel style M/D/YYYY
    if (m) { return new Date(m[3].length === 2 ? 2000 + +m[3] : +m[3], +m[1] - 1, +m[2]); }
    return null;
  }
  function iso(d) {
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function addDays(d, n) { var x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }
  function isClosed(d) {
    var day = d.getDay();
    if (day === 0 || day === 6) { return true; }
    return closures.some(function (c) { return d >= c.start && d <= c.end; });
  }
  function nextSchoolDay(d) { var x = d; while (isClosed(x)) { x = addDays(x, 1); } return x; }
  function prevSchoolDay(d) { var x = d; while (isClosed(x)) { x = addDays(x, -1); } return x; }
  function addSchoolDays(d, n) {
    var x = nextSchoolDay(d), count = 0;
    while (count < n) { x = addDays(x, 1); if (!isClosed(x)) { count++; } }
    return x;
  }
  function fmt(d) {
    return d.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", year: "numeric" });
  }

  // ---- CSV upload ----------------------------------------------------------
  function parseCSV(text) {
    var rows = [];
    text.replace(/\r/g, "").split("\n").forEach(function (line) {
      if (!line.trim()) { return; }
      var cells = [], cur = "", q = false;
      for (var i = 0; i < line.length; i++) {
        var ch = line[i];
        if (ch === '"') { if (q && line[i + 1] === '"') { cur += '"'; i++; } else { q = !q; } }
        else if (ch === "," && !q) { cells.push(cur); cur = ""; }
        else { cur += ch; }
      }
      cells.push(cur);
      rows.push(cells.map(function (c) { return c.trim(); }));
    });
    return rows;
  }
  function loadCSV(text) {
    var rows = parseCSV(text);
    if (rows.length && /type/i.test(rows[0][0])) { rows.shift(); }
    closures = [];
    var found = 0, skipped = 0;
    rows.forEach(function (r) {
      var type = (r[0] || "").toLowerCase().replace(/\s+/g, "_");
      var start = parseDate(r[1]);
      if (!start) { skipped++; return; }
      var end = parseDate(r[2]) || start;
      if (FIELDS.indexOf(type) !== -1) {
        document.getElementById("pl-" + type).value = iso(start);
        found++;
      } else if (type === "holiday" || type === "break" || type === "staff_day") {
        closures.push({ start: start, end: end, name: r[3] || type });
        found++;
      } else { skipped++; }
    });
    var msg = "Loaded " + found + " dates, including " + closures.length + " days or breaks with no students.";
    if (skipped) { msg += " Skipped " + skipped + " rows that didn't match the template."; }
    document.getElementById("pl-file-msg").textContent = msg;
    showBreaks();
    saveState();
  }
  function showBreaks() {
    document.getElementById("pl-breaks").textContent = closures.length
      ? "No-student days from your calendar: " + closures.map(function (c) { return c.name; }).join(", ") + "."
      : "";
  }

  // ---- Plan ------------------------------------------------------------------
  function item(date, kind, title, topic) {
    return { date: date, kind: kind, title: title, url: topic ? "topics/" + topic : null };
  }
  function makePlan() {
    var d = {};
    FIELDS.forEach(function (f) { d[f] = parseDate(document.getElementById("pl-" + f).value); });
    if (!d.first_day || !d.last_day) {
      document.getElementById("pl-file-msg").textContent = "Please enter at least the first and last day of school.";
      return;
    }
    var y1 = d.first_day.getFullYear(), y2 = d.last_day.getFullYear();
    var fallEnd = d.fall_semester_end || new Date(y1, 11, 15);
    var spring = d.spring_semester_start || nextSchoolDay(new Date(y2, 0, 6));
    var an = document.getElementById("pl-an").checked;
    var stock = document.getElementById("pl-stock").checked;
    var plans = document.getElementById("pl-diabetes").checked;
    var start = d.first_day;
    var p = [];

    // Before school
    var prep = prevSchoolDayStaff(addDays(start, -14));
    p.push(item(prep, "suggested", "Confirm SB 12 consent forms and the campus health-services notice are ready to send home", "consent-and-notice.html#sb12-notice"));
    p.push(item(prep, "suggested", "Review immunization records for new students and 7th graders", "immunizations.html#imm-requirements"));
    p.push(item(prep, "suggested", "Check AEDs, Stop the Bleed kits and the anti-choking device; confirm CPR/AED certifications", "emergencies.html#aed-cardiac-plan"));
    if (stock) { p.push(item(prep, "suggested", "Check stock epinephrine, asthma inhalers and naloxone: supply, expiration dates and standing orders", "emergencies.html#epinephrine")); }
    if (plans) {
      p.push(item(prevSchoolDayStaff(addDays(start, -10)), "suggested", "Collect diabetes plans, seizure plans and allergy action plans; update health plans", "chronic-conditions.html#diabetes-plans"));
      p.push(item(prevSchoolDayStaff(addDays(start, -7)), "suggested", "Train diabetes care assistants and staff authorized to give emergency medicines", "chronic-conditions.html#diabetes-udca"));
    }
    p.push(item(prevSchoolDayStaff(addDays(start, -3)), "suggested", "Send staff the health briefing (use the Campus walkthrough)", null));
    p.push(item(start, "legal", "First day: vaccine records or valid exemptions required; 30-day provisional enrollment starts for transfer students", "immunizations.html#imm-provisional"));

    // Fall
    p.push(item(addSchoolDays(start, 10), "suggested", "Follow up on missing vaccine records and incomplete forms", "immunizations.html#imm-provisional"));
    p.push(item(nextSchoolDay(addDays(start, 30)), "suggested", "Check provisional enrollments that started on day one (30 days have passed)", "immunizations.html#imm-provisional"));
    p.push(item(addSchoolDays(start, 15), "suggested", "Start vision and hearing screening (pre-K age 4, K, grades 1, 3, 5, 7 and new students)", "screenings.html#vision-hearing"));
    var vhDeadline = addDays(start, 120);
    p.push(item(prevSchoolDay(addDays(start, 100)), "suggested", "Aim to finish vision and hearing screening (leaves a buffer before the 120-day limit)", "screenings.html#vision-hearing"));
    p.push(item(vhDeadline, "legal", "120-day limit to screen vision and hearing for required students who started on day one", "screenings.html#vision-hearing"));
    p.push(item(addSchoolDays(start, 25), "suggested", "Start spinal screening (girls in grades 5 and 7, boys in grade 8)", "screenings.html#spinal"));
    p.push(item(prevSchoolDay(addDays(fallEnd, -14)), "suggested", "Finish spinal screening before the fall semester ends", "screenings.html#spinal"));
    p.push(item(nextSchoolDay(new Date(y1, 9, 1)), "suggested", "Watch for the DSHS annual immunization report and its due date this year", "immunizations.html#imm-annual-report"));

    // Spring
    p.push(item(new Date(y2, 0, 15), "legal", "VHSSARS screening report opens (window: January 15 to June 30)", "screenings.html#vhss-report"));
    p.push(item(addSchoolDays(spring, 3), "suggested", "After the break: re-check emergency medicine expiration dates and staff training records", "emergencies.html#epinephrine"));
    if (an) {
      p.push(item(addSchoolDays(spring, 10), "suggested", "Start acanthosis nigricans screening (grades 1, 3, 5 and 7)", "screenings.html#acanthosis"));
    }
    p.push(item(prevSchoolDay(new Date(y2, 4, 1)), "suggested", "Enter vision, hearing and spinal results in VHSSARS", "screenings.html#vhss-report"));
    p.push(item(prevSchoolDay(addDays(d.last_day, -14)), "suggested", "Remind families to pick up medicines and send next year's forms", "medication.html#med-written-request"));
    p.push(item(d.last_day, "suggested", "Last day: send home or dispose of unclaimed medicines per district policy", "medication.html#med-written-request"));
    p.push(item(new Date(y2, 5, 30), "legal", "VHSSARS screening report due (June 30)", "screenings.html#vhss-report"));

    // Monthly stock checks
    if (stock) {
      for (var m = new Date(start.getFullYear(), start.getMonth() + 1, 1); m <= d.last_day; m = new Date(m.getFullYear(), m.getMonth() + 1, 1)) {
        p.push(item(nextSchoolDay(m), "suggested", "Monthly check: AED status and expiration dates of stock emergency medicines", "emergencies.html#aed-cardiac-plan"));
      }
    }
    // Statewide one-time deadline (SB 865)
    var cardiacText = "Cardiac emergency response plan must be in place by the first instructional day of 2027-28";
    if (y2 === 2027) { p.push(item(d.last_day, "legal", cardiacText + " (finish before summer)", "emergencies.html#aed-cardiac-plan")); }
    if (y1 === 2027) { p.push(item(start, "legal", cardiacText, "emergencies.html#aed-cardiac-plan")); }

    plan = p.filter(function (x) { return x.date; }).sort(function (a, b) { return a.date - b.date || (a.kind === "legal" ? -1 : 1); });
    render(d);
    saveState();
  }
  function prevSchoolDayStaff(d) {
    // Before school, weekdays count even though students aren't there.
    var x = d; while (x.getDay() === 0 || x.getDay() === 6) { x = addDays(x, -1); } return x;
  }

  function render(d) {
    var list = document.getElementById("pl-list");
    list.textContent = "";
    document.getElementById("pl-title").textContent =
      "Your " + d.first_day.getFullYear() + "-" + String(d.last_day.getFullYear()).slice(2) + " school-year plan";
    var month = "", ul = null;
    plan.forEach(function (x) {
      var name = x.date.toLocaleDateString("en-US", { month: "long", year: "numeric" });
      if (name !== month) {
        month = name;
        var h = document.createElement("h3"); h.textContent = name; list.appendChild(h);
        ul = document.createElement("ul"); ul.className = "plan"; list.appendChild(ul);
      }
      var li = document.createElement("li");
      li.className = x.kind;
      var when = document.createElement("time"); when.dateTime = iso(x.date); when.textContent = fmt(x.date);
      var badge = document.createElement("span");
      badge.className = x.kind === "legal" ? "badge badge-law" : "badge";
      badge.textContent = x.kind === "legal" ? "Legal deadline" : "Suggested";
      var text = document.createElement(x.url ? "a" : "span");
      text.textContent = x.title;
      if (x.url) { text.href = x.url; }
      li.appendChild(when); li.appendChild(badge); li.appendChild(text);
      ul.appendChild(li);
    });
    var out = document.getElementById("pl-out");
    out.hidden = false;
    out.scrollIntoView({ block: "start" });
  }

  // ---- Calendar file (.ics) -------------------------------------------------
  function icsEscape(s) { return s.replace(/[\\;,]/g, function (c) { return "\\" + c; }); }
  function makeICS() {
    var stamp = iso(new Date()).replace(/-/g, "") + "T000000Z";
    var lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Texas School Nurse Compass//Planner//EN", "CALSCALE:GREGORIAN"];
    plan.forEach(function (x, i) {
      var day = iso(x.date).replace(/-/g, "");
      var next = iso(addDays(x.date, 1)).replace(/-/g, "");
      lines.push("BEGIN:VEVENT", "UID:nurse-compass-" + day + "-" + i, "DTSTAMP:" + stamp,
        "DTSTART;VALUE=DATE:" + day, "DTEND;VALUE=DATE:" + next,
        "SUMMARY:" + icsEscape((x.kind === "legal" ? "[Deadline] " : "") + x.title), "TRANSP:TRANSPARENT", "END:VEVENT");
    });
    lines.push("END:VCALENDAR");
    return lines.join("\r\n");
  }

  // ---- Saved state -----------------------------------------------------------
  function saveState() {
    var s = { closures: closures.map(function (c) { return [iso(c.start), iso(c.end), c.name]; }) };
    FIELDS.forEach(function (f) { s[f] = document.getElementById("pl-" + f).value; });
    ["an", "stock", "diabetes"].forEach(function (k) { s[k] = document.getElementById("pl-" + k).checked; });
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* storage unavailable */ }
  }
  function loadState() {
    var s;
    try { s = JSON.parse(localStorage.getItem(KEY)); } catch (e) { s = null; }
    if (!s) { return; }
    FIELDS.forEach(function (f) { if (s[f]) { document.getElementById("pl-" + f).value = s[f]; } });
    ["an", "stock", "diabetes"].forEach(function (k) { if (k in s) { document.getElementById("pl-" + k).checked = s[k]; } });
    closures = (s.closures || []).map(function (c) { return { start: parseDate(c[0]), end: parseDate(c[1]), name: c[2] }; });
    showBreaks();
  }

  // ---- Wire up ---------------------------------------------------------------
  document.getElementById("pl-file").addEventListener("change", function (ev) {
    var f = ev.target.files && ev.target.files[0];
    if (!f) { return; }
    var r = new FileReader();
    r.onload = function () { loadCSV(String(r.result)); };
    r.readAsText(f);
  });
  FIELDS.forEach(function (f) { document.getElementById("pl-" + f).addEventListener("change", saveState); });
  document.getElementById("pl-make").addEventListener("click", makePlan);
  document.getElementById("pl-ics").addEventListener("click", function () {
    var blob = new Blob([makeICS()], { type: "text/calendar" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "school-nurse-plan.ics";
    document.body.appendChild(a); a.click(); a.remove();
    document.getElementById("pl-ics-msg").textContent =
      "Downloaded school-nurse-plan.ics. Import it in Google Calendar (Settings > Import) or open it with Outlook.";
  });
  loadState();
})();
