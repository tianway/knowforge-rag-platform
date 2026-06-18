# KnowForge Interview Explainer Design

## Style Prompt

深色技术面试讲解看板。整体像一张可操作的系统架构作战图：清晰、克制、信息密度高，但通过流线、聚焦状态和阶段切换帮助理解。适合在面试前快速复盘，也适合屏幕共享时边点边讲。

## Colors

- Background: `#09111f`
- Surface: `#111b2d`
- Surface elevated: `#17243a`
- Foreground: `#edf4ff`
- Muted foreground: `#9fb0c8`
- Accent blue: `#58a6ff`
- Accent green: `#47d18c`
- Accent amber: `#f5b84b`
- Risk red: `#ff6b7a`

## Typography

- Display: `Georgia`, serif
- Interface: `Segoe UI`, system sans-serif
- Code/Data: `Cascadia Mono`, `Consolas`, monospace

## Motion

- 入口动画使用轻微位移、透明度和缩放。
- 交互反馈使用 transform 和 opacity，不动画布局尺寸。
- 避免持续闪烁；环境动画必须慢且低对比。

## What NOT to Do

- 不使用营销落地页式大 hero。
- 不使用紫蓝大渐变或装饰性光球。
- 不把所有内容做成等权卡片网格。
- 不引入外部图片、外部字体或新依赖。
