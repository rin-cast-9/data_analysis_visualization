/*
 * Layout helper (visual only): sizes the draggable grid rows so that the
 * default wide layout fills exactly the remaining viewport height.
 * The row height is still a fixed grid unit, so dragging / resizing keeps
 * snapping to the grid.
 */
(function () {
  var config = null;
  var lastHeight = null;
  var resizeTimer = null;

  function computeRowHeight() {
    var grid = document.querySelector(".dashboard-grid");
    if (!grid || !config) return null;

    var root = document.documentElement;
    var width = grid.clientWidth;
    var isWide = width >= config.wideMinWidth;
    root.classList.toggle("grid-wide", isWide);

    var rowHeight = config.fallbackRowHeight;
    if (isWide) {
      var page = document.querySelector(".dashboard-page");
      var bottomPad = page ? parseFloat(getComputedStyle(page).paddingBottom) || 0 : 0;
      var top = grid.getBoundingClientRect().top + window.scrollY;
      var available = window.innerHeight - top - bottomPad;
      var rows = config.rows;
      rowHeight = Math.floor((available - (rows - 1) * config.margin) / rows);
      rowHeight = Math.max(config.minRowHeight, rowHeight);
    }

    root.style.setProperty("--grid-row-step", rowHeight + config.margin + "px");
    root.style.setProperty("--grid-gap", config.margin + "px");
    return rowHeight;
  }

  function apply() {
    var h = computeRowHeight();
    if (h === null || h === lastHeight) return;
    lastHeight = h;
    window.dash_clientside.set_props("dashboard-grid", { height: h });
  }

  window.dash_clientside = Object.assign({}, window.dash_clientside, {
    layout: {
      fitGridToViewport: function (cfg) {
        config = cfg;
        if (!window.__gridFitInstalled) {
          window.__gridFitInstalled = true;
          window.addEventListener("resize", function () {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(apply, 120);
          });
        }
        // Re-measure once fonts/KPIs have rendered (they shift the grid's top)
        requestAnimationFrame(function () {
          setTimeout(apply, 50);
        });
        if (document.fonts && document.fonts.ready) {
          document.fonts.ready.then(apply);
        }

        var h = computeRowHeight();
        if (h === null) return window.dash_clientside.no_update;
        lastHeight = h;
        return h;
      },
    },
  });
})();
