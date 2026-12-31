# 参考成品实现对照 / Reference Implementation Map

| 原始需求 | 实现位置 |
|---|---|
| R1 统一 2400 ms 周期与 viewBox | `app.js` `PERIOD`、`svgOf()` |
| R2 量化状态向量 | `app.js` `paramsAt()`；`tools/verify.py` `params_at()` 独立复算 |
| R3 FNV-1a 聚合哈希 | `app.js` `digestString()`、`fnv1a()`；`tools/verify.py` `digest_str()`、`fnv1a()` |
| R4 信号波 | `LOADERS[0]`、`paramsAt('signal-wave')`、`bodyOf('signal-wave')` |
| R5 数据包跳转 | `LOADERS[1]`、`paramsAt('packet-hop')`、`bodyOf('packet-hop')` |
| R6 双向握手 | `LOADERS[2]`、`paramsAt('handshake')`、`bodyOf('handshake')` |
| R7 缓冲进度 | `LOADERS[3]`、`paramsAt('buffer-ring')`、`bodyOf('buffer-ring')` |
| R8 同步轨道与校验格 | `LOADERS[4..5]`、`paramsAt()`、`bodyOf()` |
| R9 交互、复制、Sprite、URL 与诊断 | `#loaderTabs` `#scrub` `#speedRow` `#btn-copy` `#btn-sprite`、`keydown`、`URLSearchParams`、`window.__app` |
| R10 交付结构 / 授权 | 仓库根 `README.md`、`rubric.md`、`PROVENANCE.md`、`ACCEPTANCE.md`、`LICENSE`、`tools/`、`evidence/` |

## 运行

双击打开 `index.html`；`?loader=signal-wave&t=600` 定格，`?diag=1` 输出诊断 JSON。
