# 一盏灯 · One Lantern

[![](poster.jpg)](one-lantern.mp4)

44 秒羊年贺岁短片，1920×1080。**看片：[one-lantern.mp4](one-lantern.mp4)**

小羊提着灯笼跑回家，穿过巷子、厨房、院子和吃团圆饭的堂屋。全镇的灯忽然一排排熄灭，年兽来了。它用手里最后一点火，点着了鞭炮。

| 时间 | 镜头 |
| --- | --- |
| 0–22 秒 | 一镜到底：特写 → 巷子 → 厨房 → 院子 → 堂屋 → 倒退出门 → 广场，灯灭 |
| 22–32.1 秒 | 七个镜头：年兽跃过屋顶、特写、点引信、鞭炮、受惊、逃走、灯亮回来 |
| 32.1–44 秒 | 一镜：绕塔升起，灯逐层亮，拉远，小镇原来在一只大羊背上 |

模型、灯光、动画、配乐和大部分音效由代码生成。羊叫是真录音，见文末致谢。

## 重新生成

```bash
cd src
python3 build.py                                   # 得到 ../film.html
node render.cjs ../film.html frames 0 1320         # 逐帧渲染，可中断续跑；可开多个进程分段
python3 score.py                                   # 得到 mix.wav（需要 numpy、scipy）
ffmpeg -framerate 30 -i frames/%05d.jpg -i mix.wav -c:v libx264 -crf 19 -pix_fmt yuv420p -c:a aac -b:a 256k one-lantern.mp4
```

`film.html` 也能直接用桌面 Chrome 打开实时播放（无声，约一千万个三角形，需要好显卡；要联网加载 Three.js 0.180.0）。

| 文件 | 内容 |
| --- | --- |
| `F0_core.js` | 场景坐标、灯光分配、镜头（景深、运动模糊、接触阴影） |
| `F1_lamb.js` | 小羊和一家人的角色绑定与表情 |
| `F2_rooms.js` / `F3_street.js` | 厨房与堂屋 / 巷子、院子、广场 |
| `F9_film.js` | 导演：时间线、镜头路径、年兽、鞭炮、片名 |
| `01.html` `02.js` `03.js` `04head.js` | 小镇与大羊，来自[可互动版](../year-of-the-sheep/) |

灵感来自 [0zoyberg/zoyberg-works](https://github.com/0zoyberg/zoyberg-works) 的圣诞雪球，代码是重新写的。书法字形取自 [Ma Shan Zheng](https://github.com/googlefonts/mashanzheng)（SIL OFL 1.1）。

羊叫录音均为 CC0（Freesound，经 FSD50K 取得，剪短、变速，见 `src/voices/`）：EduFigg 的 [小羊羔叫妈妈 1](https://freesound.org/s/266689/)、[2](https://freesound.org/s/266688/)，Garuda1982 的 [sheep bleat sound](https://freesound.org/s/428103/)，zaem 的 [Sheep bleating](https://freesound.org/s/362283/)。
