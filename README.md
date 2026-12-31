# 脉冲信号 · 网络与同步加载动画集

![首屏截图](evidence/shot_1440.png)

![768px](evidence/shot_768.png) · ![390px](evidence/shot_390.png)

> 逐条验收自查：[ACCEPTANCE.md](ACCEPTANCE.md)

给网络监控面板做的 6 组 SVG 加载动画：信号波、数据包跳转、双向握手、缓冲进度、同步轨道、校验格。全部共用 2400 ms 时间轴，任意时刻都能定格、复制单枚 SVG、导出 6-symbol Sprite；每个参数都用 ×1000 整数量化，JS 与 Python 各自独立复算并比对聚合哈希。

## 怎么跑

双击 `solution/index.html`（零依赖、无外链、无外部字体）。

- `?loader=signal-wave&t=600`：定格在 600 ms
- `?size=100|200|300&guides=1&theme=light&speed=0.5&reduce=1`：深链到尺寸 / 网格 / 主题 / 速度 / 减少动态
- `?diag=1`：页脚输出诊断 JSON

## 六组加载器

| id | 名称 | 表达的状态 | 公式要点 |
|---|---|---|---|
| signal-wave | 信号波 | 链路吞吐 | 5 柱行波，两倍频起伏 |
| packet-hop | 数据包跳转 | 异步转发 | 3 包沿 60×60 方形链路，相位差 1/3 |
| handshake | 双向握手 | 连接协商 | 双半圆弧相向旋转 ±360° |
| buffer-ring | 缓冲进度 | 流式加载 | 外环推进 + 内圈 3 点扩散 |
| sync-orbit | 同步轨道 | 多副本同步 | 4 节点沿椭圆等相位公转 |
| check-grid | 校验格 | 分片校验 | 4×4 小格按对角线波次点亮 |

## 实测

| 项 | 结果 |
|---|---|
| `python tools/verify.py` | `ALL CHECKS PASSED (80/80)` |
| `paramsAt` 独立复算 | 6 加载器 × 40 采样 = 240 条向量 JS == Python |
| FNV-1a 聚合哈希 | JS == Python（`Math.imul` 防溢出） |
| 确定性截图 | 同一 URL 两次加载 SHA-256 一致（见 `verification-evidence.json`） |
| 视口 | 390 / 768 / 1440 无横向滚动 |

## 几个取舍

- 所有状态向量用 ×1000 整数写死，而不是直接比浮点：浏览器与 Python 的三角函数末位差异不会造成误判，也让 240 条采样可逐字符对齐。
- 构造网格只用 `<line>` 叠加，不污染动画本身的 `<rect>` / `<circle>` 计数；导出的 Sprite 永远是干净的 6 个 symbol。
- 尺寸切换只改舞台显示大小，SVG viewBox 恒为 `0 0 100 100`，保证复制与 Sprite 在不同尺寸下等比缩放。
- 深链参数走严格白名单：`size` / `speed` / `theme` / `guides` 只接受枚举值，非法值静默回落默认，不会把坏参数带进状态。

## 说明

- 画面完全由 `t` 决定（不用 CSS 动画、SMIL、随机数或定时器）。
- 主题两套：链路监控暗 / 控制台亮；可切换「减少动态」。
- SVG 字符串 JS 与 Python 逐字符对齐，数字格式必须统一（整数输出而非 `12.0`）。

## 已知边界

- 参考图只拍默认缩放下 1440×900 整页（signal-wave @ t=600）。
- 浏览器验证基于 Chromium 内核；未在 Safari / Firefox 上逐像素比对。
- 所有几何与文案为虚构示例，不含真实监控数据。

## 授权

MIT。全部原创手写 SVG，详见 `PROVENANCE.md`。

---

**English.** A set of six SVG loaders for network/sync states (signal wave, packet hop, handshake, buffer ring, sync orbit, check grid) sharing one 2400 ms deterministic timeline. Quantised state vectors are recomputed independently in Python across 240 samples and checked against a JS/Python FNV-1a aggregate hash. Copy a single SVG or export a 6-symbol sprite; dark/light themes, reduced motion, scrubbing, speed and keyboard controls included. Zero dependencies, MIT.
