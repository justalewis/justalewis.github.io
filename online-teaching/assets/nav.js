/* Online Teaching Portfolio: navigation behavior.
   Menus work without this file (they are <details> elements). This adds: one menu open at a time,
   Esc to close, a reading-progress bar, a "Find" dialog over the whole site, a jump bar of the
   page's sections that follows your place, and short routes that carry you through a few pages. */
(function () {
  "use strict";
  var script = document.currentScript;
  var ROOT = (script && script.getAttribute("data-root")) || "";
  document.documentElement.classList.add("js");
  var mast = document.querySelector(".masthead");
  if (!mast) return;

  function $(q, c) { return (c || document).querySelector(q); }
  function $$(q, c) { return Array.prototype.slice.call((c || document).querySelectorAll(q)); }
  function el(tag, attrs, html) {
    var n = document.createElement(tag);
    for (var k in (attrs || {})) n.setAttribute(k, attrs[k]);
    if (html != null) n.innerHTML = html;
    return n;
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  /* ---------- Menus ---------- */
  var groups = $$(".navgroup");
  function closeMenus(except) { groups.forEach(function (g) { if (g !== except && g.open) g.open = false; }); }
  groups.forEach(function (g) {
    g.addEventListener("toggle", function () { if (g.open) closeMenus(g); });
    g.addEventListener("focusout", function (e) {
      if (g.open && e.relatedTarget && !g.contains(e.relatedTarget)) g.open = false;
    });
  });
  document.addEventListener("click", function (e) { if (!e.target.closest(".navgroup")) closeMenus(); });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    var open = groups.filter(function (g) { return g.open; })[0];
    if (open) { open.open = false; $("summary", open).focus(); }
  });

  /* ---------- Masthead height and reading progress ---------- */
  var root = document.documentElement;
  function setMast() { root.style.setProperty("--mast-h", mast.offsetHeight + "px"); }
  setMast();
  window.addEventListener("resize", setMast);
  var bar = $(".progress span", mast), ticking = false;
  function progress() {
    ticking = false;
    var max = root.scrollHeight - root.clientHeight;
    var p = max > 0 ? Math.min(1, Math.max(0, root.scrollTop / max)) : 0;
    if (bar) bar.style.transform = "scaleX(" + p.toFixed(4) + ")";
  }
  window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(progress); } }, { passive: true });
  progress();

  /* ---------- Page labels from the menu (used by routes) ---------- */
  var labels = {};
  $$(".mi").forEach(function (a) {
    var m = a.getAttribute("href").match(/([a-z-]+)\.html$/);
    if (m) labels[m[1]] = $("strong", a).textContent;
  });
  var here = (location.pathname.split("/").pop() || "index.html").replace(/\.html$/, "") || "index";

  /* ---------- Routes ---------- */
  var ROUTES = {
    quick: { name: "Ten minutes", steps: ["philosophy", "course-tour"] },
    support: { name: "Interaction and access", steps: ["rsi", "design-accessibility"] },
    credentials: { name: "Credentials", steps: ["cv", "record"] }
  };
  var main = $("main");
  try {
    var q = (location.search.match(/[?&]route=([a-z]+)/) || [])[1];
    if (q && ROUTES[q]) {
      sessionStorage.setItem("ot-route", q);
      history.replaceState(null, "", location.pathname + location.hash);
    }
    var rid = sessionStorage.getItem("ot-route");
    var r = rid && ROUTES[rid];
    var at = r ? r.steps.indexOf(here) : -1;
    if (r && at > -1 && main && !$(".crumbs")) {
      var next = r.steps[at + 1];
      var bar2 = el("div", { class: "route", role: "region", "aria-label": "Your route" });
      bar2.innerHTML = '<span class="route-name">Route: ' + esc(r.name) + " (step " + (at + 1) + " of " + r.steps.length + ")</span>" +
        (next ? '<a class="route-next" href="' + ROOT + next + '.html">Next: ' + esc(labels[next] || next) + " &rarr;</a>"
              : '<a class="route-next" href="' + ROOT + 'index.html#map-h">End of route. See all the pages &rarr;</a>') +
        '<button type="button" class="route-end">Leave route</button>';
      main.insertBefore(bar2, main.firstChild);
      $(".route-end", bar2).addEventListener("click", function () { sessionStorage.removeItem("ot-route"); bar2.remove(); });
    }
  } catch (e) { /* storage blocked: routes simply do not show */ }

  /* ---------- Jump bar ---------- */
  (function () {
    if (!main || $(".crumbs") || here === "index") return;
    var heads = $$("h2", main).filter(function (h) { return !h.closest(".replica") && h.id; });
    if (heads.length < 4) return;
    var nav = el("nav", { class: "jump", "aria-label": "On this page" });
    var ul = el("ul");
    var map = {};
    heads.forEach(function (h) {
      var txt = h.closest(".video-block") ? "Video" : h.textContent.replace(/\s+/g, " ").trim();
      if (txt.length > 34) txt = txt.slice(0, 32).replace(/\s+\S*$/, "") + "…";
      var li = el("li"), a = el("a", { href: "#" + h.id }, esc(txt));
      li.appendChild(a); ul.appendChild(li); map[h.id] = a;
    });
    nav.appendChild(el("span", { class: "jump-label" }, "On this page"));
    nav.appendChild(ul);
    var head = $(".page-head", main);
    if (head && head.nextSibling) main.insertBefore(nav, head.nextSibling); else main.insertBefore(nav, main.firstChild);
    var cur = null;
    function mark(id) {
      if (cur === id) return;
      if (cur && map[cur]) map[cur].removeAttribute("aria-current");
      cur = id;
      if (!id) return;
      if (map[id]) {
        map[id].setAttribute("aria-current", "true");
        var a = map[id], box = ul;
        if (a.offsetLeft < box.scrollLeft || a.offsetLeft + a.offsetWidth > box.scrollLeft + box.clientWidth)
          box.scrollLeft = a.offsetLeft - 16;
      }
    }
    var spyTick = false;
    function spy() {
      spyTick = false;
      var line = mast.offsetHeight + 110, id = null;
      heads.forEach(function (h) { if (h.getBoundingClientRect().top <= line) id = h.id; });
      mark(id);
    }
    function mark2() { if (!spyTick) { spyTick = true; requestAnimationFrame(spy); } }
    window.addEventListener("scroll", mark2, { passive: true });
    window.addEventListener("resize", mark2);
    spy();
  })();

  /* ---------- Find ---------- */
  var dlg, input, list, status, results = [], sel = 0;
  var SUGGEST = ["consent plan", "extensions", "rubric", "Process Replay", "AI policy", "certifications"];

  function loadIndex(cb) {
    if (window.OT_INDEX) return cb();
    var s = document.createElement("script");
    s.src = ROOT + "assets/search-index.js";
    s.onload = cb;
    s.onerror = function () { status.textContent = "Find is not working right now. Reload the page to try again."; };
    document.head.appendChild(s);
  }
  function norm(s) { return String(s).toLowerCase().replace(/[^a-z0-9& ]/g, " "); }
  function hl(text, tokens) {
    var out = esc(text);
    tokens.forEach(function (t) {
      if (t.length < 2) return;
      out = out.replace(new RegExp("(" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "ig"), "<mark>$1</mark>");
    });
    return out;
  }
  function snippet(d, tokens) {
    var low = norm(d.x), pos = -1;
    for (var i = 0; i < tokens.length && pos < 0; i++) pos = low.indexOf(tokens[i]);
    if (pos < 0) return d.d || "";
    var a = Math.max(0, pos - 50), b = Math.min(d.x.length, pos + 110);
    return (a > 0 ? "…" : "") + d.x.slice(a, b).trim() + (b < d.x.length ? "…" : "");
  }
  function run(qs) {
    var tokens = norm(qs).split(/\s+/).filter(Boolean), out = [];
    if (!tokens.length) {
      (window.OT_INDEX || []).filter(function (d) { return d.k === "Page" && d.u !== "index.html"; }).slice(0, 6)
        .forEach(function (d) { out.push({ d: d, url: d.u, title: d.t, sub: d.d, tag: d.g }); });
      return { tokens: tokens, out: out };
    }
    (window.OT_INDEX || []).forEach(function (d) {
      var t = norm(d.t), de = norm(d.d), x = norm(d.x), score = 0, ok = true;
      tokens.forEach(function (tk) {
        var s = 0;
        if (t.indexOf(tk) > -1) s += 10;
        if (de.indexOf(tk) > -1) s += 4;
        if (x.indexOf(tk) > -1) s += 1;
        if (!s) ok = false;
        score += s;
      });
      d.h.forEach(function (h) {
        var hn = norm(h[0]);
        if (tokens.every(function (tk) { return hn.indexOf(tk) > -1; }))
          out.push({ d: d, url: d.u + "#" + h[1], title: h[0], sub: d.t, tag: d.g, score: 14 + (d.k === "Page" ? 1 : 0) });
      });
      if (ok) out.push({ d: d, url: d.u, title: d.t, sub: snippet(d, tokens), tag: d.k === "Page" ? d.g : d.k + (d.g ? " · " + d.g : ""), score: score + (d.k === "Page" ? 3 : 0) });
    });
    out.sort(function (a, b) { return b.score - a.score; });
    return { tokens: tokens, out: out.slice(0, 9) };
  }
  function render() {
    var r = run(input.value);
    results = r.out; sel = 0;
    list.innerHTML = "";
    if (!results.length) {
      status.textContent = "No matches.";
      list.innerHTML = '<li class="empty">Nothing matches “' + esc(input.value) + '”. Try a shorter word, such as “rubric” or “extension”.</li>';
      input.removeAttribute("aria-activedescendant");
      return;
    }
    status.textContent = results.length + (results.length === 1 ? " result" : " results");
    results.forEach(function (x, i) {
      var li = el("li", { role: "option", id: "find-" + i, "aria-selected": i === 0 ? "true" : "false" });
      li.innerHTML = '<a href="' + ROOT + x.url + '"><span class="r-top"><strong>' + hl(x.title, r.tokens) + '</strong><em>' + esc(x.tag || "") +
        '</em></span><span class="r-sub">' + hl(x.sub || "", r.tokens) + "</span></a>";
      li.addEventListener("mousemove", function () { choose(i, true); });
      list.appendChild(li);
    });
    input.setAttribute("aria-activedescendant", "find-0");
  }
  function choose(i, quiet) {
    if (!results.length) return;
    sel = (i + results.length) % results.length;
    $$("li", list).forEach(function (li, k) { li.setAttribute("aria-selected", k === sel ? "true" : "false"); });
    input.setAttribute("aria-activedescendant", "find-" + sel);
    if (!quiet) { var li = $("#find-" + sel, list); if (li && li.scrollIntoView) li.scrollIntoView({ block: "nearest" }); }
  }
  function build() {
    dlg = el("dialog", { class: "find", "aria-label": "Find in the portfolio" });
    dlg.innerHTML =
      '<form method="dialog" class="find-form" role="search">' +
      '<label class="find-label" for="find-input">Find in the portfolio</label>' +
      '<input id="find-input" type="search" autocomplete="off" spellcheck="false" placeholder="Search all pages and samples" role="combobox" aria-expanded="true" aria-controls="find-list" aria-autocomplete="list">' +
      '<ul id="find-list" role="listbox" aria-label="Results"></ul>' +
      '<p class="find-chips"></p>' +
      '<p class="find-foot"><span id="find-status" role="status" aria-live="polite"></span><span class="find-keys"><kbd>↑</kbd> <kbd>↓</kbd> to move, <kbd>Enter</kbd> to open, <kbd>Esc</kbd> to close</span></p>' +
      '<button class="find-close" value="cancel" aria-label="Close Find">Close</button></form>';
    document.body.appendChild(dlg);
    input = $("#find-input", dlg); list = $("#find-list", dlg); status = $("#find-status", dlg);
    var chips = $(".find-chips", dlg);
    chips.innerHTML = '<span>Try:</span> ' + SUGGEST.map(function (s) { return '<button type="button" class="chip">' + esc(s) + "</button>"; }).join(" ");
    $$(".chip", chips).forEach(function (b) { b.addEventListener("click", function () { input.value = b.textContent; render(); input.focus(); }); });
    input.addEventListener("input", render);
    input.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { e.preventDefault(); choose(sel + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); choose(sel - 1); }
      else if (e.key === "Home" && results.length) { e.preventDefault(); choose(0); }
      else if (e.key === "End" && results.length) { e.preventDefault(); choose(results.length - 1); }
      else if (e.key === "Enter") { e.preventDefault(); if (results[sel]) location.href = ROOT + results[sel].url; }
    });
    dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
  }
  function openFind() {
    closeMenus();
    if (!dlg) build();
    if (!dlg.open) dlg.showModal();
    input.value = "";
    status.textContent = "Loading…";
    loadIndex(function () { render(); });
    input.focus();
  }
  $$("[data-find]").forEach(function (b) { b.addEventListener("click", openFind); });
  document.addEventListener("keydown", function (e) {
    var t = e.target, typing = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable);
    if ((e.key === "k" || e.key === "K") && (e.ctrlKey || e.metaKey)) { e.preventDefault(); openFind(); }
    else if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); openFind(); }
  });
})();
