(function () {
  "use strict";

  var PERIOD = 2400;
  var TAU = Math.PI * 2;
  var C = TAU * 34;

  var LOADERS = [
    { id: "signal-wave", name: "信号波", family: "wave", formula: "hᵢ = 12 + 40·(0.5+0.5·sin(2π(2u−0.12i)))", elems: 5,
      desc: "五根竖条构成行波，两倍频起伏，相邻相位差 0.12；用于表达链路吞吐。" },
    { id: "packet-hop", name: "数据包跳转", family: "packet", formula: "sᵢ = 240·wrap(u+i/3)，沿 60×60 方形路径映射", elems: 4,
      desc: "三个数据包沿方形链路匀速转发，相位各差 1/3；用于表达异步传输。" },
    { id: "handshake", name: "双向握手", family: "arc", formula: "rot = ±360°·u，dasharray = 94.25 94.25", elems: 4,
      desc: "两段半圆弧相向旋转，一周期后回到初始对齐；用于表达连接协商。" },
    { id: "buffer-ring", name: "缓冲进度", family: "ring", formula: "dashoffset = −C·u，rₖ = 6 + 12·wrap(u+k/3)", elems: 4,
      desc: "外环按周期填充进度，内圈三枚缓冲点依次扩散；用于表达流式加载。" },
    { id: "sync-orbit", name: "同步轨道", family: "orbit", formula: "xᵢ = 50+34cos(θᵢ)，yᵢ = 50+22sin(θᵢ)，θᵢ = 2π(u+i/4)", elems: 5,
      desc: "四个节点沿椭圆轨道等相位公转，表达多副本同步。" },
    { id: "check-grid", name: "校验格", family: "grid", formula: "v = 0.5+0.5sin(2π(u−0.08(row+col)))，o = 0.2+0.8v，s = 10+8v", elems: 16,
      desc: "4×4 小格按对角线波次点亮，表达分片校验。" }
  ];

  function loaderOf(id) {
    for (var i = 0; i < LOADERS.length; i++) if (LOADERS[i].id === id) return LOADERS[i];
    return LOADERS[0];
  }

  function q3(x) { return Math.round(x * 1000); }
  function wrap01(x) { return x - Math.floor(x); }
  function $(id) { return document.getElementById(id); }
  function fx(v, d) { return (v / 1000).toFixed(d); }

  // quantised state vector (integers, x1000) — identical ordering in tools/verify.py
  function paramsAt(id, t) {
    var u = wrap01(t / PERIOD);
    var out = [], i;
    if (id === "signal-wave") {
      for (i = 0; i < 5; i++) {
        var v = 0.5 + 0.5 * Math.sin(TAU * (2 * u - i * 0.12));
        out.push(q3(12 + 40 * v));
      }
    } else if (id === "packet-hop") {
      for (i = 0; i < 3; i++) {
        var s = 240 * wrap01(u + i / 3), x, y;
        if (s < 60) { x = 20 + s; y = 20; }
        else if (s < 120) { x = 80; y = 20 + (s - 60); }
        else if (s < 180) { x = 80 - (s - 120); y = 80; }
        else { x = 20; y = 80 - (s - 180); }
        out.push(q3(x), q3(y));
      }
    } else if (id === "handshake") {
      out.push(q3(360 * u), q3(-360 * u));
    } else if (id === "buffer-ring") {
      out.push(q3(-C * u));
      for (i = 0; i < 3; i++) out.push(q3(6 + 12 * wrap01(u + i / 3)));
    } else if (id === "sync-orbit") {
      for (i = 0; i < 4; i++) {
        var a = TAU * (u + i / 4);
        out.push(q3(50 + 34 * Math.cos(a)), q3(50 + 22 * Math.sin(a)));
      }
    } else if (id === "check-grid") {
      for (i = 0; i < 16; i++) {
        var row = Math.floor(i / 4), col = i % 4;
        var v2 = 0.5 + 0.5 * Math.sin(TAU * (u - 0.08 * (row + col)));
        out.push(q3(0.2 + 0.8 * v2), q3(10 + 8 * v2));
      }
    }
    return out;
  }

  // inner SVG markup (no outer <svg>) for a loader at time t
  function bodyOf(id, t) {
    var v = paramsAt(id, t);
    var s = "", i;
    if (id === "signal-wave") {
      s += '<line class="guide" x1="16" y1="84" x2="84" y2="84"/>';
      for (i = 0; i < 5; i++) {
        s += '<rect class="bar b' + i + '" x="' + (20 + i * 13) + '" y="' + (84 - v[i] / 1000).toFixed(2) +
          '" width="8" height="' + fx(v[i], 2) + '" rx="4"/>';
      }
    } else if (id === "packet-hop") {
      s += '<rect class="track" x="20" y="20" width="60" height="60" rx="8"/>';
      s += '<circle class="core" cx="50" cy="50" r="4"/>';
      for (i = 0; i < 3; i++) {
        s += '<circle class="dot d' + i + '" cx="' + fx(v[2 * i], 2) + '" cy="' + fx(v[2 * i + 1], 2) + '" r="5"/>';
      }
    } else if (id === "handshake") {
      s += '<circle class="track" cx="50" cy="50" r="30"/>';
      s += '<circle class="ring r1" cx="50" cy="50" r="30" stroke-dasharray="94.25 94.25" transform="rotate(' + fx(v[0], 1) + ' 50 50)"/>';
      s += '<circle class="ring r2" cx="50" cy="50" r="22" stroke-dasharray="69.12 69.12" transform="rotate(' + fx(v[1], 1) + ' 50 50)"/>';
    } else if (id === "buffer-ring") {
      s += '<circle class="track" cx="50" cy="50" r="34"/>';
      s += '<circle class="ring" cx="50" cy="50" r="34" stroke-dasharray="213.63 213.63" stroke-dashoffset="' + fx(v[0], 2) + '"/>';
      for (i = 0; i < 3; i++) {
        s += '<circle class="pulse p' + i + '" cx="50" cy="50" r="' + fx(v[1 + i], 2) + '" opacity="' + (1 - i / 3).toFixed(3) + '"/>';
      }
    } else if (id === "sync-orbit") {
      s += '<ellipse class="guide" cx="50" cy="50" rx="34" ry="22"/>';
      s += '<circle class="core" cx="50" cy="50" r="4"/>';
      for (i = 0; i < 4; i++) {
        s += '<rect class="cell d' + i + '" x="' + (v[2 * i] / 1000 - 4).toFixed(2) + '" y="' + (v[2 * i + 1] / 1000 - 4).toFixed(2) +
          '" width="8" height="8" rx="2"/>';
      }
    } else if (id === "check-grid") {
      for (i = 0; i < 16; i++) {
        var row = Math.floor(i / 4), col = i % 4;
        var size = v[2 * i + 1] / 1000, cx = 28 + col * 15, cy = 28 + row * 15;
        s += '<rect class="cell" x="' + (cx - size / 2).toFixed(2) + '" y="' + (cy - size / 2).toFixed(2) +
          '" width="' + size.toFixed(2) + '" height="' + size.toFixed(2) + '" rx="2.5" opacity="' + fx(v[2 * i], 3) + '"/>';
      }
    }
    return s;
  }

  function guidesMarkup() {
    var g = '<g class="guides" stroke="currentColor" stroke-width="0.4" opacity="0.28">';
    for (var k = 10; k < 100; k += 10) {
      g += '<line x1="' + k + '" y1="0" x2="' + k + '" y2="100"></line>';
      g += '<line x1="0" y1="' + k + '" x2="100" y2="' + k + '"></line>';
    }
    g += '<line x1="50" y1="0" x2="50" y2="100" stroke-dasharray="2 2"></line>';
    g += '<line x1="0" y1="50" x2="100" y2="50" stroke-dasharray="2 2"></line>';
    return g + '</g>';
  }
  function svgOf(id, t, withGuides) {
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" data-loader="' + id + '">'
      + (withGuides ? guidesMarkup() : '') + bodyOf(id, t) + "</svg>";
  }

  function spriteSVG() {
    var s = '<svg xmlns="http://www.w3.org/2000/svg" style="display:none">\n';
    for (var i = 0; i < LOADERS.length; i++) {
      var ld = LOADERS[i];
      s += '  <symbol id="ld-' + ld.id + '" viewBox="0 0 100 100">' + bodyOf(ld.id, 0) + "</symbol>\n";
    }
    return s + "</svg>\n";
  }

  function digestString() {
    var parts = [];
    for (var t = 0; t < PERIOD; t += 60) {
      for (var i = 0; i < LOADERS.length; i++) {
        parts.push(t + ":" + LOADERS[i].id + ":" + paramsAt(LOADERS[i].id, t).join(","));
      }
    }
    return parts.join(";");
  }

  function fnv1a(s) {
    var h = 0x811c9dc5;
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    return ("00000000" + h.toString(16)).slice(-8);
  }

  // ---------- state ----------
  var S = { t: 0, playing: true, speed: 1, loader: "signal-wave", theme: "dark", reduce: false, guides: false, size: 300 };

  var q = new URLSearchParams(location.search);
  if (q.get("loader") && loaderOf(q.get("loader")).id === q.get("loader")) S.loader = q.get("loader");
  var freezeT = q.has("t") ? parseFloat(q.get("t")) : null;
  if (freezeT !== null && isFinite(freezeT)) { S.t = ((freezeT % PERIOD) + PERIOD) % PERIOD; S.playing = false; }
  if (q.get("reduce") === "1") S.reduce = true;
  if (q.get("size") && ["100", "200", "300"].indexOf(q.get("size")) >= 0) S.size = parseInt(q.get("size"), 10);
  if (q.get("guides") === "1") S.guides = true;
  if (q.get("theme") === "light") S.theme = "light";
  if (q.get("speed") && ["0.25", "0.5", "1", "2"].indexOf(q.get("speed")) >= 0) S.speed = parseFloat(q.get("speed"));
  try {
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches && freezeT === null) S.reduce = true;
  } catch (e) {}

  function updateChrome() {
    var ld = loaderOf(S.loader);
    $("caption").textContent = ld.name;
    $("formula").textContent = ld.formula;
    $("loaderTag").textContent = ld.id;
    $("specFamily").textContent = ld.family;
    $("specCount").textContent = String(ld.elems);
    $("specDesc").textContent = ld.desc;
    $("specVector").textContent = paramsAt(S.loader, S.t).slice(0, 12).join(",");
    $("stage").style.setProperty("--stage-size", S.size + "px");
    $("timecode").textContent = "t = " + (S.t / 1000).toFixed(3) + " s";
    $("playState").textContent = S.reduce ? "减少动态：定格" : (S.playing ? "播放" : "暂停");
    $("btn-play").textContent = S.playing ? "⏸ 暂停" : "▶ 播放";
    $("scrub").value = String(Math.round(S.t));
    Array.prototype.forEach.call(document.querySelectorAll("#loaderTabs .tab"), function (b) {
      b.classList.toggle("active", b.getAttribute("data-loader") === S.loader);
    });
    Array.prototype.forEach.call(document.querySelectorAll("#speedRow button"), function (b) {
      b.classList.toggle("active", parseFloat(b.getAttribute("data-speed")) === S.speed);
    });
    Array.prototype.forEach.call(document.querySelectorAll("#sizeRow button"), function (b) {
      b.classList.toggle("active", parseInt(b.getAttribute("data-size"), 10) === S.size);
    });
  }

  function render() {
    $("stage").innerHTML = svgOf(S.loader, S.t, S.guides);
    updateChrome();
    syncDiag();
  }

  // ---------- loop ----------
  var lastTs = 0;
  function tick(ts) {
    if (S.playing && !S.reduce) {
      if (!lastTs) lastTs = ts;
      var dt = Math.min(80, ts - lastTs);
      lastTs = ts;
      S.t = (S.t + dt * S.speed) % PERIOD;
      $("stage").innerHTML = svgOf(S.loader, S.t, S.guides);
      $("timecode").textContent = "t = " + (S.t / 1000).toFixed(3) + " s";
      $("scrub").value = String(Math.round(S.t));
    } else {
      lastTs = 0;
    }
    window.requestAnimationFrame(tick);
  }

  function togglePlay() {
    if (S.reduce) S.reduce = false, ($("chk-reduce").checked = false);
    S.playing = !S.playing;
    lastTs = 0;
    render();
  }

  function setLoader(id) {
    S.loader = loaderOf(id).id;
    render();
  }

  // ---------- wiring ----------
  Array.prototype.forEach.call(document.querySelectorAll("#loaderTabs .tab"), function (b) {
    b.addEventListener("click", function () { setLoader(b.getAttribute("data-loader")); });
  });
  $("btn-play").addEventListener("click", togglePlay);
  $("btn-reset").addEventListener("click", function () { S.t = 0; lastTs = 0; render(); });
  $("scrub").addEventListener("input", function () {
    S.t = Math.max(0, Math.min(PERIOD - 1, parseFloat($("scrub").value) || 0));
    S.playing = false;
    lastTs = 0;
    render();
  });
  Array.prototype.forEach.call(document.querySelectorAll("#speedRow button"), function (b) {
    b.addEventListener("click", function () {
      S.speed = parseFloat(b.getAttribute("data-speed"));
      updateChrome();
      syncDiag();
    });
  });
  $("chk-theme").addEventListener("change", function () {
    S.theme = $("chk-theme").checked ? "light" : "dark";
    document.body.setAttribute("data-theme", S.theme);
    syncDiag();
  });
  $("chk-guides").addEventListener("change", function () {
    S.guides = $("chk-guides").checked;
    render();
  });
  Array.prototype.forEach.call(document.querySelectorAll("#sizeRow button"), function (b) {
    b.addEventListener("click", function () {
      S.size = parseInt(b.getAttribute("data-size"), 10);
      Array.prototype.forEach.call(document.querySelectorAll("#sizeRow button"), function (x) {
        x.classList.toggle("active", x === b);
      });
      updateChrome();
      syncDiag();
    });
  });
  $("chk-reduce").addEventListener("change", function () {
    S.reduce = $("chk-reduce").checked;
    lastTs = 0;
    render();
  });
  $("btn-copy").addEventListener("click", function () {
    var svg = svgOf(S.loader, S.t);
    window.__app.lastCopy = svg;
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        var pr = navigator.clipboard.writeText(svg);
        if (pr && pr.catch) pr.catch(function () {});
      }
    } catch (e) {}
    $("copyStatus").textContent = "已复制 " + svg.length + " 字符（" + S.loader + " @ " + Math.round(S.t) + " ms）";
  });
  $("btn-sprite").addEventListener("click", function () {
    var s = spriteSVG();
    window.__app.lastSprite = s;
    try {
      var blob = new Blob([s], { type: "image/svg+xml" });
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = "loader-sprite.svg";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 800);
    } catch (e) {}
    $("copyStatus").textContent = "Sprite 已生成：" + LOADERS.length + " 个 symbol，" + s.length + " 字符";
  });

  window.addEventListener("keydown", function (e) {
    var tag = (e.target && e.target.tagName) || "";
    if (tag === "INPUT" && e.target.type !== "range" && e.target.type !== "checkbox") return;
    if (e.code === "Space") { e.preventDefault(); togglePlay(); }
    else if (e.code === "ArrowLeft" || e.code === "ArrowRight") {
      e.preventDefault();
      S.t = ((S.t + (e.code === "ArrowLeft" ? -30 : 30)) % PERIOD + PERIOD) % PERIOD;
      S.playing = false;
      lastTs = 0;
      render();
    }
  });

  function diag() {
    return {
      t: S.t, loader: S.loader, playing: S.playing, speed: S.speed, theme: S.theme, reduce: S.reduce,
      scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
      errors: window.__consoleErrors || 0
    };
  }

  function syncDiag() {
    if (q.get("diag") === "1") $("diagFlag").textContent = JSON.stringify(diag());
  }

  window.__app = {
    ready: true,
    PERIOD: PERIOD,
    loaders: function () { return LOADERS.map(function (l) { return l.id; }); },
    paramsAt: paramsAt,
    aggHash: function () { return fnv1a(digestString()); },
    svgOf: svgOf,
    spriteSVG: spriteSVG,
    state: function () { return { t: S.t, loader: S.loader, playing: S.playing, speed: S.speed, theme: S.theme, reduce: S.reduce, guides: S.guides, size: S.size }; },
    setLoader: setLoader,
    setTime: function (t) { S.t = ((t % PERIOD) + PERIOD) % PERIOD; S.playing = false; lastTs = 0; render(); },
    setSpeed: function (s) { S.speed = s; updateChrome(); },
    play: function () { if (!S.playing) togglePlay(); },
    pause: function () { if (S.playing) togglePlay(); },
    diag: diag,
    lastCopy: null,
    lastSprite: null
  };

  // boot
  $("chk-reduce").checked = S.reduce;
  $("chk-guides").checked = S.guides;
  $("chk-theme").checked = S.theme === "light";
  document.body.setAttribute("data-theme", S.theme);
  $("stage").style.setProperty("--stage-size", S.size + "px");
  render();
  window.requestAnimationFrame(tick);
})();
