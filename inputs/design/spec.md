# 设计规范 · 脉冲信号网络与同步加载动画集（11649）

## 1. 时间轴与量化

- 所有加载器共享 `PERIOD = 2400 ms` 周期，`u = (t mod 2400) / 2400`。
- 状态向量由 `paramsAt(id, t)` 生成，每个分量 `q3(x) = Math.round(x * 1000)`（整数）；`tools/verify.py` 用 Python 独立实现同一套公式，40 个采样时刻 × 6 个加载器 = 240 条向量逐项比对，并做 FNV-1a 32 位聚合哈希校验（JS 用 `Math.imul` 避免溢出）。

## 2. 六个加载器

| id | 名称 | 族 | 公式 | 元素数 |
|---|---|---|---|---|
| signal-wave | 信号波 | wave | `hᵢ = 12 + 40·(0.5+0.5·sin(2π(2u−0.12i)))`，i=0..4 | 5 |
| packet-hop | 数据包跳转 | packet | `sᵢ = 240·wrap(u+i/3)`，沿 `20,20 → 80,20 → 80,80 → 20,80` 的 60×60 方形路径映射 | 4（含 path + core） |
| handshake | 双向握手 | arc | `rot = ±360°·u`，双半圆弧 `dasharray = 94.25 94.25` / `69.12 69.12` | 4（含 track） |
| buffer-ring | 缓冲进度 | ring | `dashoffset = −C·u`（`C = 2π·34 ≈ 213.63`），内圈 `rₖ = 6 + 12·wrap(u+k/3)` | 4 |
| sync-orbit | 同步轨道 | orbit | `xᵢ = 50+34cos(θᵢ)`、`yᵢ = 50+22sin(θᵢ)`，`θᵢ = 2π(u+i/4)` | 5（含 guide + core） |
| check-grid | 校验格 | grid | `v = 0.5+0.5·sin(2π(u−0.08(row+col)))`，`o = 0.2+0.8v`、`s = 10+8v` | 16 |

SVG viewBox 固定 `0 0 100 100`；颜色由 CSS 变量控制，支持暗/亮两套主题与 `prefers-reduced-motion`。

## 3. 交互与自检

播放/暂停/重置、速度 0.25×/0.5×/1×/2×、时间轴滑杆、空格与方向键、亮/暗主题、减少动态、复制当前 SVG、导出 6-symbol Sprite；URL `?loader=&t=&diag=1`；`window.__app` 暴露 `paramsAt / bodyOf / svgOf / spriteSVG / aggHash / state / setLoader / setTime / play / pause / diag`。
