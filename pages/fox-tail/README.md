# 狐狸尾巴

4 分半的手绘风动画短片，没有台词。双击 [`index.html`](index.html) 就能看，断网也行；同目录的 `index.*.js` 是片子本身，要放在一起。

一只饿坏了的小狐狸，披上最后一张羊皮，混进了羊群。

![四张静帧](stills.jpg)

- 剧本：[`script.md`](script.md)（有剧透，先看片）
- 工程：[`studio/`](studio)，用 skill `code-2d-anime-film` 做成，全程在云端 CPU 上跑，没用付费接口。背景是本地模型画的水粉，角色是简单的 3D 模型逐张描成赛璐璐，配乐和音效都是代码写的。
- 声音只用仪器量过响度和遮盖，没有人听过。
- 这个 skill 好不好用：[测试报告](../../docs/skill-test-2d-anime-film.md)

重做：

```bash
cd studio
./py run.py                                  # 画和拍，约两小时（4 核）
./py score.py && ./py sound.py               # 配乐、音效
./py build.py film && ./py build.py html     # 成片、网页
```
