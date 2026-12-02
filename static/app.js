/* Progressive enhancements for the NC documentation site:
 * 1. Light / dark theme toggle (persisted in localStorage)
 * 2. Instant local search modal powered by /search-index.json
 * 3. Code block copy buttons
 * 4. Right TOC scroll-spy active heading indicator
 *
 * Everything degrades cleanly when JavaScript is disabled.
 */
(function () {
  "use strict";

  var root = document.documentElement;

  /* ------------------------------------------------------------------
   * 1. Theme toggle
   * ------------------------------------------------------------------ */
  var themeBtn = document.getElementById("theme-toggle");
  var darkQuery = window.matchMedia("(prefers-color-scheme: dark)");

  function effectiveTheme() {
    if (root.dataset.theme === "light" || root.dataset.theme === "dark") {
      return root.dataset.theme;
    }
    return darkQuery.matches ? "dark" : "light";
  }

  function syncThemeButton() {
    if (!themeBtn) return;
    var current = effectiveTheme();
    var next = current === "dark" ? "light" : "dark";
    themeBtn.setAttribute("aria-label", "Switch to " + next + " theme");
    themeBtn.setAttribute("title", "Switch to " + next + " theme");
  }

  /* ------------------------------------------------------------------
   * 1b. Landing page atmospheric mist canvas (static, deterministic)
   * ------------------------------------------------------------------ */
  var landingCanvas = document.getElementById("landing-canvas");

  function drawLandingAtmosphere() {
    if (!landingCanvas || !landingCanvas.getContext) return;
    var ctx = landingCanvas.getContext("2d");
    if (!ctx) return;

    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var w = window.innerWidth;
    var h = window.innerHeight;
    landingCanvas.width = Math.round(w * dpr);
    landingCanvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    var isDark = effectiveTheme() === "dark";
    var seed = 4219;
    function rand() {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    }

    // Soft atmospheric cirrus bands sweeping gently upward left-to-right.
    var bands = [
      { x: 0.14, y: 0.44, len: 0.42, tilt: -0.14, spread: 34, count: 16, alpha: isDark ? 0.045 : 0.16 },
      { x: 0.36, y: 0.50, len: 0.72, tilt: -0.17, spread: 48, count: 28, alpha: isDark ? 0.06 : 0.22 },
      { x: 0.48, y: 0.59, len: 0.56, tilt: -0.13, spread: 38, count: 22, alpha: isDark ? 0.05 : 0.19 },
      { x: 0.22, y: 0.62, len: 0.48, tilt: -0.11, spread: 32, count: 14, alpha: isDark ? 0.035 : 0.13 },
    ];

    ctx.lineCap = "round";
    bands.forEach(function (band) {
      var bx = band.x * w;
      var by = band.y * h;
      var blen = band.len * w;

      for (var i = 0; i < band.count; i++) {
        var offset = (rand() - 0.5) * band.spread * 2;
        var shift = (rand() - 0.35) * blen * 0.45;
        var segLen = blen * (0.45 + rand() * 0.65);
        var x0 = bx + shift;
        var y0 = by + offset;
        var x1 = x0 + segLen;
        var y1 = y0 + segLen * band.tilt + (rand() - 0.5) * 18;
        var cx = (x0 + x1) * 0.5;
        var cy = (y0 + y1) * 0.5 + (rand() - 0.5) * 16;

        var peak = band.alpha * (0.35 + rand() * 0.85);
        var rgb = isDark ? "170, 232, 228" : "255, 255, 255";
        var grad = ctx.createLinearGradient(x0, y0, x1, y1);
        grad.addColorStop(0, "rgba(" + rgb + ", 0)");
        grad.addColorStop(0.28, "rgba(" + rgb + ", " + (peak * 0.7).toFixed(3) + ")");
        grad.addColorStop(0.55, "rgba(" + rgb + ", " + peak.toFixed(3) + ")");
        grad.addColorStop(0.82, "rgba(" + rgb + ", " + (peak * 0.5).toFixed(3) + ")");
        grad.addColorStop(1, "rgba(" + rgb + ", 0)");

        ctx.strokeStyle = grad;
        ctx.lineWidth = 2.5 + rand() * 14;
        ctx.beginPath();
        ctx.moveTo(x0, y0);
        ctx.quadraticCurveTo(cx, cy, x1, y1);
        ctx.stroke();
      }
    });

    // Soft horizon mist veil blending cleanly into page background at bottom.
    var mist = ctx.createLinearGradient(0, h * 0.52, 0, h * 0.84);
    var bgRgb = isDark ? "18, 19, 20" : "250, 249, 245";
    mist.addColorStop(0, "rgba(" + bgRgb + ", 0)");
    mist.addColorStop(0.65, "rgba(" + bgRgb + ", 0.55)");
    mist.addColorStop(1, "rgba(" + bgRgb + ", 1)");
    ctx.fillStyle = mist;
    ctx.fillRect(0, h * 0.52, w, h * 0.48);
  }

  if (landingCanvas) {
    drawLandingAtmosphere();
    var resizeRaf = 0;
    window.addEventListener("resize", function () {
      if (resizeRaf) return;
      resizeRaf = window.requestAnimationFrame(function () {
        resizeRaf = 0;
        drawLandingAtmosphere();
      });
    });
  }

  if (themeBtn) {
    syncThemeButton();
    var reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    var fadeTimer = null;

    function applyTheme(next) {
      root.dataset.theme = next;
      try {
        localStorage.setItem("nc-theme", next);
      } catch (_) {}
      syncThemeButton();
      drawLandingAtmosphere();
    }

    themeBtn.addEventListener("click", function () {
      var next = effectiveTheme() === "dark" ? "light" : "dark";
      if (reducedMotion.matches) {
        applyTheme(next);
        return;
      }
      if (typeof document.startViewTransition === "function") {
        root.classList.add("theme-transition");
        var vt = document.startViewTransition(function () {
          applyTheme(next);
        });
        vt.finished.finally(function () {
          root.classList.remove("theme-transition");
        });
        return;
      }
      root.classList.add("theme-fade");
      applyTheme(next);
      if (fadeTimer) window.clearTimeout(fadeTimer);
      fadeTimer = window.setTimeout(function () {
        root.classList.remove("theme-fade");
      }, 260);
    });
    if (darkQuery.addEventListener) {
      darkQuery.addEventListener("change", function () {
        syncThemeButton();
        drawLandingAtmosphere();
      });
    }
  }

  /* ------------------------------------------------------------------
   * 1c. Transparent-at-top header that subtly frosts on scroll
   * ------------------------------------------------------------------ */
  var siteHeader = document.querySelector(".site-header");
  if (siteHeader) {
    function syncHeaderScroll() {
      siteHeader.classList.toggle("is-scrolled", window.scrollY > 12);
    }
    syncHeaderScroll();
    window.addEventListener("scroll", syncHeaderScroll, { passive: true });
  }

  /* ------------------------------------------------------------------
   * 2. Code block copy buttons
   * ------------------------------------------------------------------ */
  var COPY_SVG =
    '<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<rect x="5.5" y="5.5" width="8" height="8" rx="1.5"></rect>' +
    '<path d="M3.5 10.5H3a1.5 1.5 0 0 1-1.5-1.5V3A1.5 1.5 0 0 1 3 1.5h6A1.5 1.5 0 0 1 10.5 3v.5"></path>' +
    "</svg>";
  var CHECK_SVG =
    '<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M3.25 8.5 6.5 11.75 12.75 4.5"></path>' +
    "</svg>";

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      try {
        var ta = document.createElement("textarea");
        ta.value = text;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
        resolve();
      } catch (err) {
        reject(err);
      }
    });
  }

  document.querySelectorAll(".code-block").forEach(function (block) {
    var codeEl = block.querySelector("code");
    if (!codeEl) return;

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "copy-btn";
    btn.setAttribute("aria-label", "Copy code");
    btn.innerHTML = COPY_SVG + '<span>Copy</span>';

    var timer = null;
    btn.addEventListener("click", function () {
      var raw = (codeEl.textContent || "").replace(/\n$/, "");
      copyText(raw).then(function () {
        btn.classList.add("is-copied");
        btn.innerHTML = CHECK_SVG + '<span>Copied</span>';
        if (timer) window.clearTimeout(timer);
        timer = window.setTimeout(function () {
          btn.classList.remove("is-copied");
          btn.innerHTML = COPY_SVG + '<span>Copy</span>';
        }, 1800);
      }).catch(function () {});
    });

    block.appendChild(btn);
  });

  /* ------------------------------------------------------------------
   * 3. TOC scroll-spy (rAF-throttled deterministic heading tracker)
   * ------------------------------------------------------------------ */
  var tocLinks = Array.prototype.slice.call(
    document.querySelectorAll(".toc-rail a[href^='#']")
  );
  if (tocLinks.length > 0) {
    var headingMap = [];
    tocLinks.forEach(function (link) {
      var id = link.getAttribute("href").slice(1);
      var target = document.getElementById(id);
      if (target) headingMap.push({ id: id, el: target, link: link });
    });

    var activeId = null;
    function setActive(id) {
      if (!id || id === activeId) return;
      activeId = id;
      headingMap.forEach(function (item) {
        var isCurrent = item.id === id;
        item.link.classList.toggle("is-active", isCurrent);
        if (isCurrent) {
          item.link.setAttribute("aria-current", "location");
        } else {
          item.link.removeAttribute("aria-current");
        }
      });
    }

    function updateActiveHeading() {
      if (!headingMap.length) return;
      var scrollBottom = window.scrollY + window.innerHeight;
      var docHeight = document.documentElement.scrollHeight;
      if (scrollBottom >= docHeight - 24) {
        setActive(headingMap[headingMap.length - 1].id);
        return;
      }

      var current = headingMap[0].id;
      for (var i = 0; i < headingMap.length; i++) {
        if (headingMap[i].el.getBoundingClientRect().top <= 120) {
          current = headingMap[i].id;
        } else {
          break;
        }
      }
      setActive(current);
    }

    if (headingMap.length > 0) {
      updateActiveHeading();
      var ticking = false;
      window.addEventListener(
        "scroll",
        function () {
          if (ticking) return;
          ticking = true;
          window.requestAnimationFrame(function () {
            ticking = false;
            updateActiveHeading();
          });
        },
        { passive: true }
      );
      window.addEventListener("hashchange", updateActiveHeading);
    }
  }

  /* ------------------------------------------------------------------
   * 4. Instant local search modal
   * ------------------------------------------------------------------ */
  var searchBtn = document.getElementById("search-trigger");
  var dialog = document.getElementById("search-dialog");
  var input = document.getElementById("search-input");
  var resultsEl = document.getElementById("search-results");
  var closeBtn = document.getElementById("search-close");

  if (!searchBtn || !dialog || !input || !resultsEl) return;

  var indexData = null;
  var indexPromise = null;
  var selectedIdx = 0;
  var currentMatches = [];

  function loadIndex() {
    if (indexData) return Promise.resolve(indexData);
    if (!indexPromise) {
      indexPromise = fetch("/search-index.json")
        .then(function (res) {
          if (!res.ok) throw new Error("Failed to load search index");
          return res.json();
        })
        .then(function (data) {
          indexData = data;
          return data;
        })
        .catch(function () {
          return [];
        });
    }
    return indexPromise;
  }

  function escapeRegExp(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function appendHighlighted(container, text, tokens) {
    if (!tokens.length) {
      container.textContent = text;
      return;
    }
    var pattern = new RegExp("(" + tokens.map(escapeRegExp).join("|") + ")", "gi");
    var parts = text.split(pattern);
    parts.forEach(function (part, idx) {
      if (!part) return;
      if (idx % 2 === 1) {
        var mark = document.createElement("mark");
        mark.textContent = part;
        container.appendChild(mark);
      } else {
        container.appendChild(document.createTextNode(part));
      }
    });
  }

  function buildSnippet(text, query) {
    if (!text) return "";
    var lower = text.toLowerCase();
    var pos = lower.indexOf(query);
    if (pos === -1) return text.slice(0, 120) + (text.length > 120 ? "…" : "");
    var start = Math.max(0, pos - 40);
    var end = Math.min(text.length, pos + query.length + 75);
    var prefix = start > 0 ? "…" : "";
    var suffix = end < text.length ? "…" : "";
    return prefix + text.slice(start, end).trim() + suffix;
  }

  function search(query) {
    if (!indexData) return [];
    var trimmed = query.trim().toLowerCase();
    if (!trimmed) {
      return indexData.slice(0, 8).map(function (page) {
        return {
          title: page.title,
          section: page.section,
          url: page.url,
          snippet: page.description || "",
          score: 1,
        };
      });
    }

    var tokens = trimmed.split(/\s+/).filter(Boolean);
    var hits = [];

    indexData.forEach(function (page) {
      var titleL = page.title.toLowerCase();
      var sectionL = page.section.toLowerCase();
      var descL = (page.description || "").toLowerCase();
      var textL = (page.text || "").toLowerCase();

      var score = 0;
      var matchedAll = true;
      for (var i = 0; i < tokens.length; i++) {
        var tok = tokens[i];
        var found = false;
        if (titleL === tok) {
          score += 120;
          found = true;
        } else if (titleL.indexOf(tok) === 0) {
          score += 80;
          found = true;
        } else if (titleL.indexOf(tok) !== -1) {
          score += 50;
          found = true;
        }
        if (sectionL.indexOf(tok) !== -1) {
          score += 15;
          found = true;
        }
        if (descL.indexOf(tok) !== -1) {
          score += 20;
          found = true;
        }
        if (textL.indexOf(tok) !== -1) {
          score += 8;
          found = true;
        }
        if (!found) matchedAll = false;
      }

      if (matchedAll && score > 0) {
        hits.push({
          title: page.title,
          section: page.section,
          url: page.url,
          snippet:
            descL.indexOf(tokens[0]) !== -1
              ? page.description
              : buildSnippet(page.text || page.description, tokens[0]),
          score: score,
        });
      }

      // Also match section headings for direct jump links.
      (page.headings || []).forEach(function (h) {
        var hid = h[0];
        var hLabel = h[1];
        var hLower = hLabel.toLowerCase();
        var hScore = 0;
        var allIn = true;
        for (var k = 0; k < tokens.length; k++) {
          var t = tokens[k];
          if (hLower.indexOf(t) !== -1) {
            hScore += hLower.indexOf(t) === 0 ? 70 : 42;
          } else if (titleL.indexOf(t) !== -1) {
            hScore += 18;
          } else {
            allIn = false;
          }
        }
        if (allIn && hScore > 0) {
          hits.push({
            title: hLabel,
            section: page.section + " / " + page.title,
            url: page.url + "#" + hid,
            snippet: page.description || "",
            score: hScore,
          });
        }
      });
    });

    hits.sort(function (a, b) {
      return b.score - a.score;
    });
    return hits.slice(0, 12);
  }

  function updateSelection(nextIdx) {
    var items = resultsEl.querySelectorAll(".search-item");
    if (!items.length) return;
    selectedIdx = (nextIdx + items.length) % items.length;
    items.forEach(function (el, idx) {
      var active = idx === selectedIdx;
      el.classList.toggle("is-selected", active);
      el.setAttribute("aria-selected", active ? "true" : "false");
      if (active) el.scrollIntoView({ block: "nearest" });
    });
  }

  function renderResults(query) {
    currentMatches = search(query);
    selectedIdx = 0;
    resultsEl.innerHTML = "";

    var tokens = query.trim().toLowerCase().split(/\s+/).filter(Boolean);

    if (!currentMatches.length) {
      var empty = document.createElement("div");
      empty.className = "search-empty";
      empty.textContent = 'No specification entries matching "' + query.trim() + '".';
      resultsEl.appendChild(empty);
      return;
    }

    if (!tokens.length) {
      var label = document.createElement("div");
      label.className = "search-group-label";
      label.textContent = "Quick navigation";
      resultsEl.appendChild(label);
    }

    currentMatches.forEach(function (item, idx) {
      var a = document.createElement("a");
      a.className = "search-item" + (idx === 0 ? " is-selected" : "");
      a.href = item.url;
      a.setAttribute("role", "option");
      a.setAttribute("aria-selected", idx === 0 ? "true" : "false");

      var top = document.createElement("div");
      top.className = "search-item-top";

      var title = document.createElement("span");
      title.className = "search-item-title";
      appendHighlighted(title, item.title, tokens);

      var badge = document.createElement("span");
      badge.className = "search-item-section";
      badge.textContent = item.section;

      top.appendChild(title);
      top.appendChild(badge);
      a.appendChild(top);

      if (item.snippet) {
        var snip = document.createElement("div");
        snip.className = "search-item-snippet";
        appendHighlighted(snip, item.snippet, tokens);
        a.appendChild(snip);
      }

      a.addEventListener("mouseenter", function () {
        updateSelection(idx);
      });
      a.addEventListener("click", function () {
        dialog.close();
      });

      resultsEl.appendChild(a);
    });
  }

  function openSearch() {
    if (dialog.open) return;
    dialog.showModal();
    input.value = "";
    input.focus();
    loadIndex().then(function () {
      renderResults("");
    });
  }

  searchBtn.addEventListener("click", openSearch);
  if (closeBtn) {
    closeBtn.addEventListener("click", function () {
      dialog.close();
    });
  }

  dialog.addEventListener("click", function (e) {
    if (e.target === dialog) dialog.close();
  });

  input.addEventListener("input", function () {
    renderResults(input.value);
  });

  input.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      e.preventDefault();
      dialog.close();
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      updateSelection(selectedIdx + 1);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      updateSelection(selectedIdx - 1);
    } else if (e.key === "Enter" && currentMatches[selectedIdx]) {
      e.preventDefault();
      var url = currentMatches[selectedIdx].url;
      dialog.close();
      window.location.href = url;
    }
  });

  document.addEventListener("keydown", function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (dialog.open) {
        dialog.close();
      } else {
        openSearch();
      }
      return;
    }
    if (
      e.key === "/" &&
      !dialog.open &&
      !e.metaKey &&
      !e.ctrlKey &&
      !e.altKey
    ) {
      var tag = (document.activeElement && document.activeElement.tagName) || "";
      if (tag !== "INPUT" && tag !== "TEXTAREA" && !document.activeElement.isContentEditable) {
        e.preventDefault();
        openSearch();
      }
    }
  });
})();
