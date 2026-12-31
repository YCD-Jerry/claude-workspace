# 引擎速查：造角色、排镜头、合成

建角色和写 `cuts.py` 之前读。函数的参数写在各文件的注释里，这里只讲怎么选、怎么不出错。

- **你来写**：`briefs.py` 画稿，`cast.py` 角色，`cuts.py` 镜头，`score.py` 音乐，`sound.py` 音效。现有内容是蜗牛样片，读懂再换掉。
- **另外两个样例**，要跑就把里面的文件盖到 `studio/` 上：`assets/fox-robin/` 一镜 6 秒，动物，没有配声音；`assets/lantern-whale/` 四镜 18 秒，夜景、会发光的角色、跟拍、道具换手。
- **引擎，一般不动**：geo 造型，rig 关节，animals / birds 动物，stage 布景和物理，passes 取数据，cel 描线上色，comp 合成，light 夜景和灯，fx 特效，plants 植物，motion 节奏，film / run 画和拍（fingerprint 记着什么变了），check 检查，midi / foley 声音，build 打包。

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
from comp import W, H, over, view, bloom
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
        a = view(bg("valley"), W / 2 + f, H * .48, 1.12); return bloom(over(a, *cel("a1", "fish", f // 2)), .86, .2)
```

`./py film.py sheet fish` 看设计 → `./py film.py still a1 24` 看一帧 → `./py run.py` 画全片。只改了 `shoot` 就用 `film.py look`，不重画角色。

`run.py` 只做变了的：改了 `cels()` 或角色就重画那一镜，改了 `shoot()` 或换了画就只重拍。所以放心边跑边改，改完再跑一遍就补齐；`check.py count` 会点名过期的镜头。

## 方向和单位

- Z 向上；角色建模时脸朝 **-Y**，它的左手是 +X；相机从 -Y 往 +Y 看。单位默认 1 = 1 米，巨物用 1 = 2 米并设 `Stage(unit=2)`。
- `turn=(0, 0, 90)` 向画面右走，这时镜头看到的是它的**右侧**（-X）。门、花纹、把手要做在朝镜头那一侧。
- 光的预设 `cel.LIGHT`：dawn、ray、gold、noon、cloudy、dusk、night，样子见 `animals.jpg` 末尾。用 `dict(LIGHT["gold"], key=…)` 微调，全片一份。
- 转角色，不转相机：`LIGHT` 的太阳是按这台相机放在左上方的，转相机影子就和画对不上。
- 飞的、游的东西头要朝着去的方向。画反了自己很难发现，专门看一次。
- 离开的镜头给 3/4 背面：正后方看，什么角色都只剩一个圆盘。

## 用什么造

| 东西 | 工具 |
| --- | --- |
| 壶、灯、轮、塔、果子 | `lathe` 一条轮廓线转一圈 |
| 管、绳、枝、螺旋 | `tube` 沿点走，粗细可变 |
| 门、翅、齿轮、招牌 | `plate` 按轮廓切板 |
| 箱、砖 | `rbox` 圆角方块 |
| 会弯会挤的身体 | `soft(ball, limb …)`，每张画重新熔成一体，关节像肉，不用蒙皮。放进 `live={名: f(W, pose) -> M}`：`W[关节]` 是世界矩阵，返回的网格、`skin` 和 `brush` 收到的点都是**世界坐标** |
| 布、旗、鳍、薄翼 | 点阵 + `Hang` + `sheet` |
| 一片会演戏的叶子、花瓣 | `plants.leaf("leaf", "maple")`，还有 plane oak beech willow petal ginkgo；落下来用 `st.pose(a, flutter(t, 从, 到, 秒数))`，两头悬停、中间滑落，准时落在“到” |
| 尾巴、须、触角 | 一串点 + `Hang` + `tube`；点阵写成姿势的函数，尾巴就能绕着身子睡 |
| 大片花纹 | `m.skin` 按位置分色 |
| 眼、嘴、字 | `m.brush` + `dab` / `pen`，按像素画，放多大都不锯齿 |

- **`pid` 换号就多一条墨线**。接缝、面板、花瓣靠它；`smooth=True` 的材质折起来也不出线（皮肤、布）。
- 描线用深一档的同色，不用黑：`ink=`。
- `kind`：`flat` 平涂，`enamel` 旧漆，`iron` 锈铁，`metal` 一道硬高光，`leaf` 三四种绿，`inside` 永远在暗里（嘴、管内），`glow` 自己发光。
- `glow` 就是一块不受光的纯色，只有它会很呆。灯笼、灯泡要做亮、中、暗三种 `glow` 材质，在 `m.skin` 里按离火远近分三档：`np.select([b > .5, b > .02], [HOT, MID], EDGE)`。
- 旧痕迹由引擎沿接缝和朝天的面生成。自己撒随机斑点会变成迷彩。

## 角色怎么才好看

先看剪影：涂黑了还认得出才往下做。三个大形就够，一个地方复杂，其余干净。颜色三四种，主色要和背景大面积的颜色对着来（绿野配橙壳）。眼睛要有一大一小两个高光。大小靠零件说话：门、梯级、铆钉越小，它越大。设计在 `sheet` 里改，改一次几秒；进了镜头再改，一次几分钟。在片子的光里看：`film.py sheet 名 gold`；给角色写 `p.poses = [dict(..), ..]`，动起来的样子也会画出来：静止时好好的鲸尾，游起来可能像鱼尾。

## 动物（`animals.py`、`birds.py`，样子见 `animals.jpg`）

fox wolf cat dog bear rabbit deer fawn sheep，bluetail robin sparrow tit blackbird，现成可用；`./py film.py sheet deer gold -40` 画出它的每个姿势，最后的数是从哪个角度看。在 `cast.py` 里 `from animals import *`、`from birds import *`，再写 `def fox(): return beast("fox", **FOX)`、`def robin(): return bird("robin", **ROBIN)`，就能上镜头。要别的，拿最像的一种改数字，这就是耳廓狐：`beast("fennec", **dict(FOX, size=.3, coat=(236, 208, 164), socks=None, ears=("point", .15, .42, 30)))`。

```python
a, b = fox(), robin(); st = Stage(a, b); st.aim((900, 905), 620)        # 写在 cels() 里：站在画的这个像素上，那里 1 米 = 620 像素；下面 t 是秒，f 是帧
p = gait(t, "trot", .42, heading=90, stop=1, to=(0, 0, 0))              # walk trot run：跑进来，第 1 秒起收步，前脚踩实，正好停在 to。.42 是体型
if t > 2.4: p = change(p, POSES["sit"], (t - 2.4) / .7)                 # stand sit lie sleep curl tuck graze stalk leap，howl 嚎 snarl 凶 cower 怕 bow 邀玩：脚一只一只迈过去，不会滑
p = add(p, head=(0, 0, -40 * ease((t - 4) / .3)), ears=.3)              # 在姿势上另外加戏
st.pose(a, p); L = st.at(*a.crown, a)                                   # 头顶此刻在哪；叼东西 a.mouth，驮东西 a.back，挂在鹿角上 a.crook
st.pose(b, dict(at=tuple(L), turn=(0, 0, -82), **perk(f)))              # 停着的鸟；飞用 wings(f)，蹦用 hop(f, 起跳帧, 从, 到)
```

- 姿势是字典，能加戏的有：`neck` `head` `mid` `chest` `hips` `tail`＝（低头，歪，转向自己左边；`tail` 相反，正数往右），单位度；`z` 身子高低；`ears` 0 竖 1 贴；`eyes` 0 闭 1 睁；`jaw` 张嘴，.3 吠，1 打哈欠；`bend` 身子弯；`wrap` 尾巴绕身，1 绕左 -1 绕右；`wag` 摆尾。左右反了用 `mirror`。
- 睡着：`sleep` 下巴搁在爪上，都能用；`curl` 团成一圈，给狗、猫、狐狸、熊；`tuck` 头搁在肋上，给鹿和羊。呼吸：`add(p, z=.012 * breath(t))`，别的都不动。
- 步子的快慢由体型算好了，嫌慢就换 `trot`、`run`，别给 `walk` 加速。兔子用 `hop`，不会像狗那样走。
- 跳：站着起跳用 `jump(t, 从, 到, 体型)`，跳远、扑、上墙都行，下蹲、腾空、落地缓冲都带着；`jump(None, 从, 到, 体型)` 给出蹬地、离地、着地的秒数，配音对着它放。跑着跃过去用 `gait(t, "run", .., leap=(第几秒, 多高))`。
- 戏的顺序：耳朵 → 头 → 身子，各差 2–4 帧。吃惊是先定住 6 帧，不是先跳。
- 小鸟飞一拍一，扇一阵、收翅滑一阵。落地：身子立起来，尾巴张开，脚先到，被踩的东西沉一下。

## 会摆的东西（`Hang`，试出来的数）

| | stiff | air | fall | 说明 |
| --- | --- | --- | --- | --- |
| 晾的布、旗 | .10 | 4.5 | 1 | 风要横穿绳子的方向，顺着吹只会叠成一条 |
| 触角、天线 | .55 | 1.4 | .12 | 自己会抖 |
| 鱼尾、纱 | .35 | 3 | .05 | |

`h = st.hanging("sheet")` 之后：`h.cut = True` 飞走，同时给它自己的风 `h.wind`；`h.short = .3` 缩进去；改 `h.X` 改静止形状。

## 一帧怎么叠

背景 `view(bg(..))` → 远处的烟 → `stand(画, *cel(..), xs, ys)` 把角色种进草地 → 近景虚化的草 → 光晕 `screen` → `bloom`。

- `stand` 一次做三件事：影子沿着坡压暗地面，放角色，再把画里的草（连同影子）盖回脚前。`xs, ys` 是画里地面的上沿，用 `film.py grid` 量；站在草地中间就给 `foot=`；加 `t=f / 24`，脚前的草就随风弯。不是草地就自己来：先乘 `1 - .4 * shadow(..)`，再 `over` 角色。
- 让相机迁就画：`st.aim((900, 905), 620)`，世界原点就落在画的第 900 列、905 行，那里 1 米长 620 像素；想站到第 x 列，位置就是 `(x - 900) / 620`。`stand` 的 `foot=` 填同一个 905。
- 近景特写：背景放大裁一块，`GaussianBlur` 3 左右。
- 横摇、跟拍：画要宽（见 painter.md），取用时 `bg(名, 2592, H)`，默认尺寸会把两边裁掉。跟拍：在天上靠 `recipes.flight` 的碎雾掠过镜头，在地上跑用 `recipes.alongside`；别用虚焦的树枝。角色横穿一张宽画用 `lay(画, *cel(..), dx, dy)`。
- 推拉摇放在 `shoot` 里做，角色和背景用同一个 `view`；想要纵深就让背景走得慢一点。镜头在动时，画角色用更大的画布 `Stage(res=(2400, 1350))`。
- `cels()` 里算出的位置（烟囱口、手、脚）用 `h.keep(名, 列表)` 存，`shoot` 里 `kept(镜, 名)` 取。
- 颗粒不要烤进画面，播放器里实时加：省一成码率。

## 动得像活的

- 角色一拍二，远的慢的一拍三，飞快的一拍一；相机永远一拍一。物理每帧都算。
- 两个姿势之间必须有快慢：`ease`，大重量用 `"heave"`，弹一下用 `"over"`。到位以后停住，至少 6 帧。
- 晚到：头比身子晚，尾比头晚（正弦里减相位，或 `motion.at(..., lag=)`）。
- 眨眼、张嘴、看向哪里：`path([(帧, 值), ..], f)` 平滑走过关键帧，不会冲过头；`snap` 直接跳过去。
- 循环的动作（游、飞、走）先挑最后一帧的姿势，再倒推相位：定格的那张要最好看。
- 道具换手：道具自己是一个 `Puppet`，交接的四五帧里让它的位置从一个挂点滑到另一个，交完给绳子一阵短风，自然有余摆（`assets/lantern-whale/cuts.py` 的 `C03`）。
- 全身同时停就死了。停的时候留一样东西在动：布、须、草、烟。
- 抖动分开写：角度用度，位置用米。两段骨头的手臂会把 2 厘米放大成 20 度的甩动。

## 出错对照

| 现象 | 原因 |
| --- | --- |
| 角色浮着 | 没有接触影，或地面线是目测的 |
| 草尖发蓝，或脚前一排草像梳子 | 直接用原画盖草，改用 `stand()` |
| 看着还是 3D | 高光或影子是渐变，或者一拍一了；影子边界太碎就加大 `scene["soft"]` |
| 线太密太黑 | `scene["weight"]=.8`；面板太多就合并 `pid` |
| 东西穿进喇叭口、壶嘴 | 里面那层换 `inside` 材质，背板往里挪 |
| 太阳方向不对 | 你转了相机 |
| 远景里的叶子像雪花 | `leafrnd` 调低，`leafrim=False` |
| 画面突然跳 | 模拟里用了没有固定种子的随机数，或两个进程算出不同的动作 |

## 真的要画人

先让用户知道效果不会好，再动手。小、远、背影、戴帽或斗篷，一两秒一镜，最藏得住毛病；`rig.biped` 能解手脚位置，`geo.lock` 做头发，`motion.walk` 走路，但脸和手要自己做，做好返工的准备。
