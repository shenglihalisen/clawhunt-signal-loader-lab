# 打磨记录 / Improvement log

## 首发（2026-12-31，对应 11649 首轮交付）

- 自带 a11y（`:focus-visible`、`prefers-reduced-motion`、tab 序）、README 截图与已知边界、`ACCEPTANCE.md`、边界与稳定性断言。
- 视觉复核：6 组加载器在 1440/390 两档视口下均可辨识，无裁切或重叠。

## Round 2 · 构造与尺寸

- 增加构造网格开关（仅 `<line>`，不污染元素计数）、100/200/300 尺寸切换与实时参数向量显示；导出 Sprite 保持纯净。
- verify 追加 5 条断言（72 → 77）；重拍参考图并复验通过。

## Round 3 · URL 深链参数

- 新增 `?size=100|200|300`、`?guides=1`、`?theme=light`、`?speed=0.25|0.5|1|2` 深链参数，与已有 `?loader=&t=&reduce=` 一并走白名单校验，非法值静默回落默认；首屏即同步尺寸按钮、网格复选框、主题与速度高亮。
- `__app.state()` 补齐 `size` 与 `guides`；面板底部提示语列出全部 URL 参数；重拍 `inputs/design/reference.png`（SHA `28017958bc54708f…`）。
- verify 追加 3 条断言（77 → 80），覆盖深链还原、首屏样式生效与非法参数回落，复验全过。

