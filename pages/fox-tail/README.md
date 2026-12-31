# 狐狸尾巴

4 分半的手绘风动画短片，没有台词。双击 `index.html` 就能看，断网也行；同目录的 `index.*.js` 是片子本身，要放在一起。

一只饿坏了的小狐狸，披上最后一张羊皮，混进了羊群。

- 剧本：[`script.md`](script.md)（有剧透，建议先看片）
- 工程：[`studio/`](studio)，用 `code-2d-anime-film` 做成，全程在云端 CPU 上跑，没有用付费接口。背景是本地模型画的水粉，角色是简单的 3D 模型逐张描成赛璐璐，配乐和音效都是代码写的。
- 重做：`cd studio && ./py run.py && ./py score.py && ./py sound.py && ./py build.py film && ./py build.py html`
