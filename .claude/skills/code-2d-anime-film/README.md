# 用代码画一部手绘风动画

![样片静帧](https://raw.githubusercontent.com/YCD-Jerry/claude-workspace/main/pages/snail-washing/stills.jpg)

一个给 Claude 用的 skill：说出你想要的故事，得到一部水粉背景、描线平涂、有配乐音效的动画短片，一个 mp4，加一个能离线播放的网页。横屏竖屏都行，也能用你自己的歌和旁白。默认是日系赛璐璐，换成水彩绘本、水墨、平涂海报也只改两处，同一段戏四种画风：

![赛璐璐、水彩绘本、水墨、平涂海报](references/styles.jpg)

4 核 16 GB 的云端机器就够，不用显卡，不用付费接口。

**安装**：把这个文件夹放进 `~/.claude/skills/`，或项目的 `.claude/skills/`。

**使用**：直接说，例如

> 做一个十几秒的手绘动画：一头纸灯笼做的鲸鱼，夜里游过雪山小镇，把一盏小灯留在一户人家窗外。

这一句的结果就是[《灯鲸》](https://github.com/YCD-Jerry/claude-workspace/tree/main/pages/lantern-whale)：一个没见过这套东西的 agent 只读这个 skill，87 分钟独立做完。另一个 agent 用同样的办法，78 分钟做完了下面这部[《红叶》](https://github.com/YCD-Jerry/claude-workspace/tree/main/pages/fox-red-leaf)：

![《红叶》的四张静帧](https://raw.githubusercontent.com/YCD-Jerry/claude-workspace/main/pages/fox-red-leaf/stills.jpg)

给它一首曲子和一句故事，画面就踩着拍子走，这是[《一把伞》](https://github.com/YCD-Jerry/claude-workspace/tree/main/pages/umbrella)：

![《一把伞》的四张静帧](https://raw.githubusercontent.com/YCD-Jerry/claude-workspace/main/pages/umbrella/stills.jpg)

人和动物是现成的，会走、跑、坐、睡、哭、笑、害怕、撒欢、飞、落：

![现成的人](references/people.jpg)

![现成的动物](references/animals.jpg)

特效抄来就用，任何一张画都能变出湖：

![现成的特效](references/effects.jpg)

| 看什么 | 在哪 |
| --- | --- |
| 流程和踩坑表 | [`SKILL.md`](SKILL.md) |
| 背景怎么画、角色怎么造、特效、声音 | [`references/`](references) |
| 引擎和五个样例的源码 | [`assets/`](assets) |

它来自 99 秒短片[《灯守》](https://github.com/YCD-Jerry/claude-workspace/tree/main/pages/moss-keeper-opus)的制作过程：引擎、画稿写法、验收过的特效、踩过的坑，都整理成了能直接用的样子。

*In English: a skill for Claude that makes hand-drawn-looking anime shorts with code, on a plain 4-core machine without a GPU. Notes are in Chinese, code comments in English.*
