# 验收 Rubric · 脉冲信号加载动画集（11649）

> 每项均为可判定「是 / 否」的达标条件；一键复验 `python tools/verify.py`。

## 视觉 V1–V5

| ID | 判定条件 | 验证位置 |
|---|---|---|
| V1 | 6 个加载器标签页、预览舞台、规格卡、时间轴与速度控件齐全 | verify.py DOM checks |
| V2 | 六组几何各自可辨识：5 信号柱 / 方形链路 3 包 / 双半圆弧 / 缓冲环 3 脉冲 / 椭圆 4 节点 / 4×4 校验格 | verify.py DOM checks |
| V3 | 1440×900 整页截图与 `inputs/design/reference.png` 相似度 ≥ 0.99 | verify.py reference similarity |
| V4 | 390 / 768 / 1440 三档视口无横向溢出 | verify.py viewport checks |
| V5 | 青绿主色 + 琥珀强调、暗/亮主题与 spec 一致 | spec.md、evidence/shot_1440.png 目检 |

## 功能 F1–F6

| ID | 判定条件 | 验证位置 |
|---|---|---|
| F1 | 默认 `signal-wave` 且自动播放；时间推进 | verify.py default / playback |
| F2 | 切换标签同步更新 `state().loader`、caption、tag 与 SVG `data-loader` | verify.py tab checks |
| F3 | 时间轴 1200 定格并暂停；播放/暂停/重置/速度/键盘空格与方向键可用 | verify.py interaction checks |
| F4 | 复制当前 SVG 与导出 6-symbol Sprite 均有断言；`?loader=&t=&diag=1` 定格与诊断可用 | verify.py export / URL checks |
| F5 | 控制台错误 0；资源全部来自 `127.0.0.1` | verify.py console / resource checks |
| F6 | `<html lang>` + viewport meta、无内联 onclick、控件 tabIndex ≥ 0、CSS `:focus-visible` 与 `prefers-reduced-motion` | verify.py a11y / markup checks |

## 定量 Q1–Q6

| ID | 判定条件 | 验证位置 |
|---|---|---|
| Q1 | `paramsAt(id, 877)` 六个加载器与 Python 独立复算逐项一致 | verify.py params parity |
| Q2 | 40 采样 × 6 加载器 = 240 条量化向量的 FNV-1a 聚合哈希 JS == Python | verify.py aggregate hash |
| Q3 | 6 个加载器 × 12 时刻参数全有限；`?t=99999` 按 2400 取模 | verify.py stability / edge |
| Q4 | 未知 `?loader` 回落默认加载器 | verify.py edge |
| Q5 | 确定性：同一 URL 两次加载 1440×900 截图 SHA-256 相同 | verify.py determinism |
| Q6 | `python tools/verify.py` 末行 `ALL CHECKS PASSED (n/n)` | verification-evidence.json |

## 反向检查

- 若 JS 与 Python 公式不一致，或聚合哈希不相等，判否。
- 若任一动画依赖 CSS 动画、SMIL 或独立定时器而非由 `t` 决定，判否。
- 若页面依赖外链字体、CDN、图片或第三方动画库，判否。
