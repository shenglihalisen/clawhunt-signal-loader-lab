# 打磨记录 / Improvement log

## 首发（2026-12-31，对应 11649 首轮交付）

- 自带 a11y（`:focus-visible`、`prefers-reduced-motion`、tab 序）、README 截图与已知边界、`ACCEPTANCE.md`、边界与稳定性断言。
- 视觉复核：6 组加载器在 1440/390 两档视口下均可辨识，无裁切或重叠。

## Round 2 · 构造与尺寸

- 增加构造网格开关（仅 `<line>`，不污染元素计数）、100/200/300 尺寸切换与实时参数向量显示；导出 Sprite 保持纯净。
- verify 追加 5 条断言（72 → 77）；重拍参考图并复验通过。
