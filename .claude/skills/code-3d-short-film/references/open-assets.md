# 开源素材：先找，再做

真录的一声狗叫、一段引擎声、一张天空照片，胜过任何合成的。搜一次只要一两分钟：每个声音、每件不是主角的东西，都先搜一遍。

## 哪些去找，哪些自己做

| | 先去找 | 自己写代码 |
| --- | --- | --- |
| 声音 | 动物、不带词的人声、门、脚步、天气、水、人群、引擎、工具、真乐器的单音 | 要卡着剪辑点的配乐、蓄势音、重击、和调性一致的铃声 |
| 画面 | 天空和室内的全景光照图（HDRI）、木头石头布料的表面、家具、食物、车辆、群众角色 | 主角（表情要能控制）、镜头要穿过去的东西、灯光、天气、粒子 |
| 文字 | 画面上每种语言各一款字体 | |

## 工具

```bash
python3 scripts/find_assets.py sound "rain on window"      # 还有 hdri、texture、model、cast（会动的低面数角色）、font
python3 scripts/find_assets.py get sound fsd:dev:266689 assets/
python3 scripts/find_assets.py get font "Noto Sans SC" assets/ --text "片子里用到的所有字"      # 10 MB 变成几十 KB
```

不需要密钥；默认不列非商用许可；下载时自动往 `assets/CREDITS.md` 记一行，“Changes” 自己补。用英文搜，同一个声音换三四个词：*engine、motor、car idle、rev*。

接着用 `kit/load.js` 的 `loadModel`、`loadLight`、`loadSurface`，`kit/core.js` 的 `useFont`，`sound/soundkit.py` 的 `sample`、`loop`。

## 来源

看你要拿的**那一个文件**的许可，网站的总体说法不算数。

| 来源 | 有什么 | 许可 | 怎么取 |
| --- | --- | --- | --- |
| Freesound（经 Hugging Face 上的 FSD50K 和另一份更大的副本） | 什么录音都有 | 逐个不同：CC0、CC-BY（要署名）、CC-BY-NC（别用） | `find_assets.py sound`；原站要登录或 API 密钥 |
| [Poly Haven](https://polyhaven.com) | 天空、表面、模型，电影级 | CC0 | `find_assets.py`，公开 API |
| [ambientCG](https://ambientcg.com) | 表面、天空 | CC0 | 公开 API |
| [NASA SVS](https://svs.gsfc.nasa.gov)、[NASA 图库](https://images.nasa.gov) | 地球、月球等星球贴图，太空照片 | 多为公有领域，标志除外 | 逐页看，可直接下载 |
| [KayKit](https://github.com/KayKit-Game-Assets) | 低面数角色（带几十个动作）、地牢、城市、家具、食物 | CC0 | `find_assets.py cast` |
| [Google Fonts](https://fonts.google.com) | 各种文字的字体 | 多为 OFL，可用于影片 | `find_assets.py font` |
| [Openverse](https://openverse.org)、[Wikimedia Commons](https://commons.wikimedia.org) | 图片、录音、老音乐 | 逐个不同 | 有 API，匿名调用限额很低 |
| [Internet Archive](https://archive.org)、[Musopen](https://musopen.org) | 老电影、古典录音 | 逐个不同；乐谱过期不等于录音过期 | 逐页看 |
| [Kenney](https://kenney.nl)、[Quaternius](https://quaternius.com) | 低面数素材包、会动的动物 | CC0 | 请用户下载 |
| [OpenGameArt](https://opengameart.org) | 音效、音乐、模型 | 逐个不同，也有 GPL、CC-BY-SA | 请用户下载 |
| [BigSoundBank](https://bigsoundbank.com)、[Pixabay](https://pixabay.com)、[Mixkit](https://mixkit.co) | 音效、音乐 | CC0 或网站自己的许可 | 请用户下载 |

“请用户下载”是指网站不让脚本或 AI 代理抓。别绕过去：把具体链接和要放的文件夹告诉用户。遇到 403、429 也这样，或换一个来源。

## 许可一分钟

- **CC0、公有领域**：随便用。顺手署名，只费一行。
- **CC-BY**：可用。在观众看得到的地方写作者、标题、链接、许可和改动。
- **CC-BY-SA、GPL**：成片可能要跟着用同样的许可，先问用户。
- **NC、ND、“仅供个人使用”、没写许可**：不用。
- 不从电影、游戏、视频里扒声音和角色；没有本人同意，不用能认出是谁的声音。
- 容易看错的：BBC 音效库和 ESC-50 不许商用；“royalty-free” 只是不按次收费，不等于可以随便拷；CC0 的片段也可能被平台误判侵权，所以留好 `CREDITS.md`。

## 让找来的声音贴合

1. 先看谱图再信它：黑底上清楚的横线是好录音，一片灰雾是风声或房间声。
2. 只剪那一声：开头淡入 5 毫秒，结尾淡出 40 毫秒，低于叫声的部分滤掉（100 到 200 Hz）。
3. 变速就是变大小：放快听起来更小，放慢听起来更大更重。四声不同的，胜过一声用四遍。
4. 和同一场景里别的声音走同一个混响；测一下音量，和它替换掉的声音对齐。

## 让找来的模型贴合

- 来源混杂，一眼就看得出。选定一种路子（全是低面数，或全是照片级），用同一批灯照。
- 用 `size` 定高度，看 `look.cjs` 报的三角形数：不是主角却超过 10 万，太重。
- 下载的包只是数据：解到单独的空文件夹里，不运行里面的任何东西。
