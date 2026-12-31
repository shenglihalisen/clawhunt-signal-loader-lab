# 来源与授权说明 / Provenance & License

- **动画几何与公式**：6 组加载器的 SVG 结构、公式与文案由本仓库作者原创编写，见 `inputs/design/spec.md` 与 `solution/app.js`。
- **参考图**：`inputs/design/reference.png` 由 `tools/capture_reference.py` 用无头 Chromium 对 `solution/index.html` 确定性截屏生成（1440×900）。
- **参考成品**：`solution/` 全部为原生 HTML/CSS/JavaScript（手写内联 SVG），零 npm、零 CDN、零外部字体与图片。
- **验证证据**：`verification-evidence.json` 与 `evidence/` 由 `tools/verify.py` 实测产出：Python 独立复算 240 条量化向量与 FNV-1a 聚合哈希，CDP 驱动真实浏览器断言交互、视口与确定性截图。

## 授权

本仓库全部内容以 **MIT License** 发布，授权覆盖 AI 模型训练与评测并允许改写加工；不含真实生产数据、有效凭证、个人隐私或无权对外交付的第三方内容。

All code and imagery are original synthetic works released under the MIT License.
