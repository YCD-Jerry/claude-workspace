# 羊年大吉 · Year of the Sheep 2027

![](poster.jpg)

一只羊形拖车玩具，背上驮着一座过年的小城。摇它，鞭炮纸飞成金火花，冷却后落成满地红。

直接用桌面 Chrome 打开 `index.html`（需要联网加载 Three.js 0.180.0）。

| 操作 | 效果 |
| --- | --- |
| 抓住羊摇晃 | 红纸飞起；越用力，火花越多 |
| 狠狠地摇 | 全城熄灯，年兽绕城一圈，烟花把它赶走，灯再一盏盏亮回来：这就是「过年」 |
| 点一下羊 | 蹦一下，「咩」一声 |
| 在羊以外拖动 / 滚轮 | 转动视角 / 缩放 |
| `M` | 静音 |

`index.html?demo=1` 是 20 秒无缝循环演示。`?demo=1&capture=1` 供录屏：每调用一次 `stepFrame()` 前进 1/60 秒。

## 和原作的关系

灵感和交互结构来自 [0zoyberg/zoyberg-works](https://github.com/0zoyberg/zoyberg-works/tree/main/snow-globe-opus) 的圣诞雪球。代码是重新写的，没有复制原作。

| 圣诞雪球 | 这里 |
| --- | --- |
| 玻璃球 | 江南兔子灯式的拖车羊 |
| 圣诞树 | 五层灯塔 |
| 小火车 | 舞龙灯，过石桥 |
| 雪花 | 鞭炮纸：火花和落红是同一批粒子 |
| 圣诞老人 | 年兽 |
| Jingle Bells | 《新年好》（曲调为传统民歌 Clementine） |

全部模型、材质、声音都由代码生成。书法字形取自 [Ma Shan Zheng](https://github.com/googlefonts/mashanzheng)（SIL OFL 1.1），只嵌入用到的几个字的轮廓。
