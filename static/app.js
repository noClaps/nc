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

  if (themeBtn) {
    syncThemeButton();
    themeBtn.addEventListener("click", function () {
      var next = effectiveTheme() === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try {
        localStorage.setItem("nc-theme", next);
      } catch (_) {}
      syncThemeButton();
    });
    if (darkQuery.addEventListener) {
      darkQuery.addEventListener("change", syncThemeButton);
    }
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
