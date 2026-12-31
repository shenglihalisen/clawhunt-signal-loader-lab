# 验收自查 / Acceptance checklist · 脉冲信号加载动画集

场景：SVG 与动画 · 加载动画 · 专家（#02638） · 参考成品入口：`solution/index.html`

## 五条验收标准逐条对照

| 验收标准 | 对应物 | 自检方式 |
|---|---|---|
| 1. 四部分齐全，放一个目录/仓库 | `task/brief.md` · `inputs/` · `solution/` · `rubric.md` | 见 README 结构说明 |
| 2. 参考成品干净环境可运行、与需求逐条对应 | `solution/index.html`（零依赖、无外链、无外部字体/图片） | 双击打开 |
| 3. rubric 视觉/功能/定量各有可判定条件 | `rubric.md` 的 V1–V5 / F1–F6 / Q1–Q6 + 反向检查 | 每条对应 verify.py 断言名 |
| 4. 素材来源与授权（覆盖训练、允许改写） | `PROVENANCE.md` · `LICENSE`（MIT） | 全部原创手写 SVG |
| 5. 属指定场景与题型，不与其他单重复 | `task/brief.md` 首段写明场景与编号 | 网络/同步六组几何与公式独立 |

## 一键复验

```bash
python tools/verify.py    # 末行 ALL CHECKS PASSED (77/77)
```

## 内容深度（可核对的事实）

- 6 组加载器 × 2400 ms 统一周期，40 采样 × 6 = 240 条量化向量 JS/Python 双实现逐项一致
- FNV-1a 32 位聚合哈希 JS == Python（JS 用 `Math.imul`）
- 复制单枚 SVG、导出 6-symbol Sprite、暗/亮主题、减少动态、播放/速度/时间轴/键盘全检
- a11y、三档视口、确定性截图与稳定性扫描

## 已知边界

- 参考图只拍默认缩放下 1440×900 整页（signal-wave @ t=600）。
- 浏览器验证基于 Chromium 内核；未在 Safari / Firefox 上逐像素比对。
- 所有几何与文案为虚构示例，不含真实监控数据。
