#!/usr/bin/env python
"""Generate solution/app.js for signal-loader-lab from the validated loader-lab skeleton."""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIB = os.path.join(os.path.dirname(HERE), "loader-lab-svg")
src = open(os.path.join(SIB, "solution", "app.js"), encoding="utf-8").read()

LOADERS = r'''  var LOADERS = [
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

'''

PARAMS = r'''  // quantised state vector (integers, x1000) — identical ordering in tools/verify.py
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

'''

BODY = r'''  // inner SVG markup (no outer <svg>) for a loader at time t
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

'''

a = src.index('  var LOADERS = [')
b = src.index('  function loaderOf(id) {')
src = src[:a] + LOADERS + src[b:]
a = src.index('  // quantised state vector')
b = src.index('  // inner SVG markup')
src = src[:a] + PARAMS + src[b:]
a = src.index('  // inner SVG markup')
b = src.index('  function svgOf(id, t) {')
src = src[:a] + BODY + src[b:]
src = src.replace('loader: "orbit-dots"', 'loader: "signal-wave"')
open(os.path.join(HERE, "solution", "app.js"), "w", encoding="utf-8").write(src)
print("app.js generated", len(src))
