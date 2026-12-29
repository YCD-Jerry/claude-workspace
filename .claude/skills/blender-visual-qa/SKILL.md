---
name: blender-visual-qa
description: 3D 建模的自动视觉验收：在云端无头运行 Blender，固定机位渲染，用 OpenCV 和深度图量化模型与参考图的偏差，每轮只产出一张诊断图和 PASS/FAIL 判定。凡是用 Blender/bpy 创建或修改 3D 模型、对照参考图调整造型、或用户说“模型不像、头发/脸型/比例不对、穿模、后脑勺塌了”时使用。
---

# Blender 视觉验收

先量，再改，改完再量。不要凭渲染图的观感判断“像了”。

## 环境：不需要用户的电脑

`bpy` 是官方 pip 包，在云端用 CPU 跑。包要求特定的 Python 版本（bpy 5.3 对应 3.13）：

```bash
uv venv --python 3.13 ~/bqa && uv pip install --python ~/bqa/bin/python bpy opencv-python-headless
```

- 默认用 Cycles，无需显卡。EEVEE 要先 `apt-get update && apt-get install -y libegl1 libgl1-mesa-dri`，软件渲染很慢，只在用户指定时用。
- 只有这些情况才需要用户开电脑：模型文件只在他电脑上、要实时操作他的 Blender 界面、高分辨率成片需要显卡。文件能上传或放进 GitHub，就不用开。

## 流程

`S` 是本 skill 的 `scripts/`，`P=~/bqa/bin/python`。

```bash
$P $S/render_views.py model.blend qa/r00 --rig qa/rig.json   # 首次运行生成机位并冻结
$P $S/diagnose.py qa/r00 --ref qa/ref                        # 基线
# 修改模型，然后
$P $S/render_views.py model.blend qa/r01 --rig qa/rig.json
$P $S/diagnose.py qa/r01 --prev qa/r00 --ref qa/ref
```

模型可以是 `.blend .glb .obj .stl .ply .fbx`，或搭建场景的 `.py`。角色正面须朝 -Y。只看造型时加 `--clay`。

参考放在 `qa/ref/`，按视角命名：`front q45 side back`，有几张放几张。
- **图片**：背景要纯色或透明。首次比对时自动缩放平移一次，之后冻结。
- **参考 3D 模型**：用同一个 `rig.json` 渲染到 `qa/ref`，会多出深度对比，优先用这种。

参考图带明显透视时，在第一轮之后、正式开始前，把 `rig.json` 的 `lens_mm` 从 `null` 改成估计焦距，角度也可在此调整，然后重跑基线。开始后不再动它。

## 每轮

1. 读命令行输出；只看一张 `sheet.png`。
2. 红 = 多出来，要削；蓝 = 缺，要补。`worst` 给出物体名和世界坐标，直接去改那里。
3. 一轮只改一个问题。
4. 按判定行动：
   - `PASS`：保留，进入下一轮。
   - `FAIL`：退回上一轮的模型，换个改法。
   - `REVIEW`：有视角没有参考图，但形状变了。必须在图上亲自看过这些视角再决定。
5. 最多 6 轮；连续 2 轮改善不到 0.005 IoU 就停，告诉用户卡在哪里。

只许改模型。改机位、焦距、`align.json`，或用东西遮挡，都是作弊。

## 最终验收

留出视角平时不渲染、不看，只在最后用一次：

```bash
$P $S/render_views.py 初版模型 qa/h0 --rig qa/rig.json --holdout
$P $S/render_views.py 终版模型 qa/h1 --rig qa/rig.json --holdout
$P $S/diagnose.py qa/h1 --prev qa/h0 --ref qa/ref_holdout
```

`ref_holdout` 是参考 3D 模型的留出渲染。只有图片参考时，留一张不参与迭代；没有多余的图，就直接看 `h1` 的渲染，并告诉用户这一步没有量化。

## 数字的边界

- **IoU 看不见轮廓以内。** 后脑勺塌掉，背面 IoU 仍可以是 1.000；五官、凹陷要靠深度图或眼睛。
- 不对参考图做彩色像素差：画风和光照不同，差异全是噪声。
- 图片的对齐拟合自初版模型，会带残差，所以完美模型也可能只有 0.98。看趋势，不追 1.0。手绘三视图本身常常互相矛盾，更是如此。
- 穿模查的是网格相交数（`intersections`），不是像素。头发插进头里是正常的，只有数量突增才报错。
- 指标通过不等于好看，最后给用户看渲染图。

把每轮的 `sheet.png`、`report.json` 和模型一起提交；`.npz` 不提交。
