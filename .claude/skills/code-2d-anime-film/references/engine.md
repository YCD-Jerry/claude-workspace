# 引擎速查：造角色、排镜头、合成

建角色和写 `cuts.py` 之前读。函数的参数写在各文件的注释里，这里只讲怎么选、怎么不出错。

- **你来写**：`briefs.py` 画稿，`cast.py` 角色，`cuts.py` 镜头，`score.py` 音乐，`sound.py` 音效。现有内容是蜗牛样片，读懂再换掉。
- **引擎，一般不动**：geo 造型，rig 关节，stage 布景和物理，passes 取数据，cel 描线上色，comp 合成，fx 特效，plants 植物，motion 节奏，film / run 画和拍，check 检查，midi / foley 声音，build 打包。

## 最小的一镜

```python
# cast.py
from geo import *
from rig import Puppet, rot
SKIN = mat("skin", (226, 124, 92), ink=(112, 46, 42), smooth=True); BELLY = mat("belly", (250, 222, 170), on=SKIN, ink=(120, 72, 54), smooth=True)
FIN = mat("fin", (250, 206, 128), ink=(134, 80, 44), smooth=True); EYE = mat("eye", (44, 34, 40), rim=False)

def fish():
    body = M().join(lathe([(.001, .80), (.26, .62), (.42, .15), (.34, -.35), (.10, -.80)], 64, SKIN), T(rx=90))      # 绕 Z 旋成（半径，高度），再放倒，头朝 -Y
    body.skin = lambda P, cls, pid: (np.where(P[:, 2] < -.12 + .03 * np.sin(P[:, 1] * 9), BELLY, cls), pid)          # 按身上的位置分色，多大都是干净的边
    for x in (1, -1): body.join(sphere(.075, EYE, 1), T(x * .27, -.52, .12))
    back = M().join(plate([(-.30, 0), (.28, 0), (.10, .30), (-.22, .22)], .03, FIN), T(0, 0, .37, rz=90))
    p = Puppet("fish", {"root": (None, (0, 0, 0)), "tail": ("root", (0, .78, 0))}, [("body", "root", body), ("back", "root", back)], {},
               lambda q, pup: {"root": T(*q["at"], *q["turn"]), "tail": rot(0, 0, q.get("tail", 0))})
    u, v = np.meshgrid(np.linspace(0, .75, 8), np.linspace(-1, 1, 7), indexing="ij")                                  # 行沿着尾巴，列横着
    p.hangs = [dict(name="veil", joint="tail", P=np.stack([0 * u, u, v * (.06 + .45 * u)], -1), pin=1, stiff=.35, fall=.05, air=3, skin=lambda X: sheet(X, FIN, 0, FIN, th=.006))]
    p.rest = dict(at=(0, 0, 0), turn=(0, 0, 0)); return p
```

```python
# cuts.py
import math
from film import cut, cel, bg
from stage import Stage
from cast import fish
from cel import LIGHT
from comp import over, view, bloom
TITLE, LANG, POSTER = "Fish", "en", ("a1", 24)

@cut("a1", 48)
class A1:
    """它游过山谷"""
    def cels(s, h):                                                            # 画角色：后台多进程，每个进程走完整段动作，只画自己那几张
        st = Stage(fish()); st.camera((0, -8, 0), (0, 0, 0), 40)
        for f in range(-30, s.n):                                              # 提前 30 帧开始，布和须子开场就在动
            t = f / 24; w = math.sin(t * 5); st.pose(dict(at=(-1.6 + 1.5 * t, 0, .1 * w), turn=(0, 3 * w, 90 + 6 * w), tail=22 * math.sin(t * 5 - 1))); st.step(1 / 24, (-1.2, .4 * w, 0))
            if f >= 0 and f % 2 == 0: h.draw(st, "fish", f // 2, LIGHT["noon"])

    def shoot(s, f):                                                           # 拍一帧：0..1 的 RGB
        a = view(bg("valley"), 960 + 2 * f, 520, 1.12); return bloom(over(a, *cel("a1", "fish", f // 2)), .86, .2)
```

`./py film.py sheet fish` → `./py film.py cel a1` → `./py film.py look a1 24`，不到半分钟看到第一张。全片用 `./py run.py`。

## 方向和单位

- Z 向上；角色建模时脸朝 **-Y**，它的左手是 +X；相机从 -Y 往 +Y 看。单位默认 1 = 1 米，巨物用 1 = 2 米并设 `Stage(unit=2)`。
- `turn=(0, 0, 90)` 向画面右走，这时镜头看到的是它的**右侧**（-X）。门、花纹、把手要做在朝镜头那一侧。
- 转角色，不转相机：`LIGHT` 的太阳是按这台相机放在左上方的，转相机影子就和画对不上。
- 飞的、游的东西头要朝着去的方向。画反了自己很难发现，专门看一次。

## 用什么造

| 东西 | 工具 |
| --- | --- |
| 壶、灯、轮、塔、果子 | `lathe` 一条轮廓线转一圈 |
| 管、绳、枝、螺旋 | `tube` 沿点走，粗细可变 |
| 门、翅、齿轮、招牌 | `plate` 按轮廓切板 |
| 箱、砖 | `rbox` 圆角方块 |
| 会弯会挤的身体 | `soft(ball, limb …)`，每张画重新熔成一体，关节像肉，不用蒙皮。放进 `live` |
| 布、旗、鳍、薄翼 | 点阵 + `Hang` + `sheet` |
| 尾巴、须、触角 | 一串点 + `Hang` + `tube` |
| 大片花纹 | `m.skin` 按位置分色 |
| 眼、嘴、字 | `m.brush` + `dab` / `pen`，按像素画，放多大都不锯齿 |

- **`pid` 换号就多一条墨线**。接缝、面板、花瓣靠它；`smooth=True` 的材质折起来也不出线（皮肤、布）。
- 描线用深一档的同色，不用黑：`ink=`。
- `kind`：`flat` 平涂，`enamel` 旧漆，`iron` 锈铁，`metal` 一道硬高光，`leaf` 三四种绿，`inside` 永远在暗里（嘴、管内），`glow` 自己发光。
- 旧痕迹由引擎沿接缝和朝天的面生成。自己撒随机斑点会变成迷彩。

## 角色怎么才好看

先看剪影：涂黑了还认得出才往下做。三个大形就够，一个地方复杂，其余干净。颜色三四种，主色要和背景大面积的颜色对着来（绿野配橙壳）。眼睛要有一大一小两个高光。大小靠零件说话：门、梯级、铆钉越小，它越大。设计在 `sheet` 里改，改一次几秒；进了镜头再改，一次几分钟。

## 会摆的东西（`Hang`，试出来的数）

| | stiff | air | fall | 说明 |
| --- | --- | --- | --- | --- |
| 晾的布、旗 | .10 | 4.5 | 1 | 风要横穿绳子的方向，顺着吹只会叠成一条 |
| 触角、天线 | .55 | 1.4 | .12 | 自己会抖 |
| 鱼尾、纱 | .35 | 3 | .05 | |

`h = st.hanging("sheet")` 之后：`h.cut = True` 飞走，同时给它自己的风 `h.wind`；`h.short = .3` 缩进去；改 `h.X` 改静止形状。

## 一帧怎么叠

背景 `view(bg(..))` → 远处的烟 → `shadow()` 压暗地面 → 角色 → `below()` + `grassline()` 把画里的草盖回脚前 → 近景虚化的草 → 光晕 `screen` → `bloom`。

- 地面线先用 `film.py grid` 量，再让相机迁就它：调相机高度，使世界原点落在那条线上。
- 近景特写：背景放大裁一块，`GaussianBlur` 3 左右。
- 推拉摇放在 `shoot` 里做，角色和背景用同一个 `view`；想要纵深就让背景走得慢一点。镜头在动时，画角色用更大的画布 `Stage(res=(2400, 1350))`。
- `cels()` 里算出的位置（烟囱口、手、脚）用 `h.keep(名, 列表)` 存，`shoot` 里 `kept(镜, 名)` 取。
- 颗粒不要烤进画面，播放器里实时加：省一成码率。

## 动得像活的

- 角色一拍二，远的慢的一拍三，飞快的一拍一；相机永远一拍一。物理每帧都算。
- 两个姿势之间必须有快慢：`ease`，大重量用 `"heave"`，弹一下用 `"over"`。到位以后停住，至少 6 帧。
- 晚到：头比身子晚，尾比头晚（正弦里减相位，或 `motion.at(..., lag=)`）。
- 全身同时停就死了。停的时候留一样东西在动：布、须、草、烟。
- 抖动分开写：角度用度，位置用米。两段骨头的手臂会把 2 厘米放大成 20 度的甩动。

## 出错对照

| 现象 | 原因 |
| --- | --- |
| 角色浮着 | 没有接触影，或地面线是目测的 |
| 草尖发蓝 | 直接用原画盖草，改用 `below()` |
| 看着还是 3D | 高光或影子是渐变，或者一拍一了；影子边界太碎就加大 `scene["soft"]` |
| 线太密太黑 | `scene["weight"]=.8`；面板太多就合并 `pid` |
| 东西穿进喇叭口、壶嘴 | 里面那层换 `inside` 材质，背板往里挪 |
| 太阳方向不对 | 你转了相机 |
| 远景里的叶子像雪花 | `leafrnd` 调低，`leafrim=False` |
| 画面突然跳 | 模拟里用了没有固定种子的随机数，或两个进程算出不同的动作 |

## 真的要画人

先问自己能不能换成动物、器物、机器人。非人物也能演，观众不会拿它和真人比。故事离不开人时：小、远、背影、戴帽或斗篷，一两秒一镜；`rig.biped` 能解手脚位置，`geo.lock` 做头发，`motion.walk` 走路，但脸和手要自己做，做好返工的准备。
