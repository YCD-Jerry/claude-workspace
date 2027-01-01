# claude-workspace

存放不属于任何项目的零散成果。

| 目录 | 内容 |
| --- | --- |
| `.claude/skills/` | 自己写的 skills，每个一个文件夹，内含 `SKILL.md`。其中 `code-3d-short-film`：用代码做任何题材和画风的 3D 短片（故事、广告、科普、片头等）；`code-2d-anime-film` 是从《灯守》提炼的：用代码做手绘质感的 2D 动画短片，拿手的是风景、车船、器物和动物，人演不好；含引擎和五个样例 |
| `scripts/` | 脚本和小工具：`shanghai-bund-lujiazui`（外滩和陆家嘴的体块模型） |
| `docs/` | 文档和笔记，其中 [`about-me.md`](docs/about-me.md) 是我的情况和长期要求 |
| `pages/` | 网页作品：`ai-dots-2026`（全球 AI 使用点阵图，中英两版）、`dot-morph-demo`（粒子变形演示，内含引擎源码）、`fox-red-leaf`（13 秒手绘风动画《红叶》）和 `lantern-whale`（18 秒《灯鲸》，两部都是别的 agent 只靠 `code-2d-anime-film` 独立做成）、`fox-tail`（4 分半手绘风动画短片《狐狸尾巴》，没有台词，同一个 skill 做成，[试用报告](docs/skill-test-2d-anime-film.md)）、`moss-keeper`（82 秒代码实时绘制的动画短片）、`moss-keeper-opus`（99 秒赛璐璐风格动画短片《灯守》，单文件含成片）、`one-lantern`（44 秒羊年贺岁短片《一盏灯》，代码渲染，含成片）、`snail-washing`（10.5 秒手绘风动画 The Washing，`code-2d-anime-film` 的样片）、`umbrella`（24 秒手绘风动画《一把伞》，同一个 skill 做成，两个人、雨、跟着曲子走）、`year-of-the-sheep`（2027 羊年可互动 3D 拖车羊） |

有独立项目的内容放各自的仓库。不要提交密钥或密码。

## 来自别处的 skill

- `.claude/skills/ai-wide-area-modeling`：[Kotohibi/ai-wide-area-modeling](https://github.com/Kotohibi/ai-wide-area-modeling) 的副本（MIT，版本见其中的 `UPSTREAM_COMMIT`）。从 360° 相机的点群和照片在 Blender 里建大范围实景模型。
