# 工具速查（`kit/`）

与题材无关。写错选项名时，报错会列出有哪些可选。单位：让主体大约 1 个单位大，不管它是手表、人还是行星；y 向上，地面 y = 0。

目录：[时间和曲线](#时间和曲线) · [镜头](#镜头) · [画面风格](#画面风格) · [天光和灯](#天光和灯) · [造东西](#造东西) · [特效](#特效) · [载入开源素材](#载入开源素材)

## 时间和曲线

| | |
| --- | --- |
| `K([[t, 值...], ...])(t)` | 关键帧曲线，返回数或数组。默认不过冲：路程、焦段、透明度；`K(keys, false)` 过中间的关键点不减速：相机位置。首尾两个关键点总是从静止起、到静止止；要匀速就用 `mix` 或 `t * 速度` |
| `smooth(a, b, t)` | a 到 b 秒，从 0 平滑到 1 |
| `pulse(t, a, b, c, d)` | a 到 b 升起，c 到 d 落下 |
| `pop(t - 开始)` | 弹出：冲过 1 一点再落定，给缩放用 |
| `beat(t, 拍速)` | 每拍一到就是 1，随后落下：画面跟着音乐跳 |
| `mix(a, b, k)`、`clamp(x, 下限, 上限)` | |
| `hash(n)`、`mulberry(种子)`、`noise(x, y, z)` | 0 到 1 的可重复随机。不用 `Math.random()` |

## 镜头

```
o: { LEN, FPS, SHOTS: [{ a, b, show: [groups seen only here], bg: plain colour instead of the sky, f(t) -> { pos, look, fov 45, roll, up [0, 1, 0] (needed when looking straight down), focus (point or distance; default: look), aperture .45 (0 all sharp), dead (depth that stays sharp),
        near .06, far 400, care (the point that lamps and shadows serve; default: look), light 0..1, turn (see setSky), and anything out of `look` } }],
        animate(t), hero(t) -> [x, y, z] what the picture is about at t, for the probe (null: nothing in particular), heroSize: its radius (.45), fade(t) 0..1 }
```

- 特写时让 `hero(t)` 返回那个细节的位置，主体很大就给 `heroSize`，检查脚本才不会误报。
- 片子有几个场地：每个场地放进一个 `THREE.Group`，在镜头里写 `show: [组, ...]`，它就只在这些镜头里出现；`bg: 0xffc62e` 是纯色背景。
- 节奏驱动的片子先定拍速，剪辑点写成拍数，如 `n * 60 / 150`；声音里用 `steady(150)`。
- 画幅由渲染尺寸决定：`--size 1920x1080`、`1080x1920`、`1080x1080` 都行，`fov` 是竖直方向的。
- 场景很大时调大 `far` 和 `near`；拍很小的东西时，把模型放大到约 1 个单位，比把相机缩小好。
- 同时拍两个主体：`...both(相机位置, 甲, 乙)`，自动对准中间并选够宽的焦段。
- `BEFORE_CAMERA.push((t, camera, shot) => ...)` 在相机就位后调用，让东西跟着或正对镜头。`animate(t)` 里还拿不到相机。
- 等距、玩具感：`fov` 取 12 到 18，相机放远。

## 画面风格

`Object.assign(look, { ... })` 设一次管全片，某个镜头的 `f(t)` 返回同名值就只改那一镜。`aperture` 只能写在镜头里。

```
fog [r, g, b, density] | ao contact shadows 0..1, aoRadius in units | bloom glow 0..1 | shutter camera motion blur, 0 none .. .5 film
   exposure | contrast 1 | saturation 1 (0 black and white) | tint [r, g, b] | vignette .45 | grain .018 | tone 'film' soft highlights, 'flat' colours exactly as given (graphics, cartoons)
   ink 0..1 drawn outlines, inkColor [r, g, b], inkWidth in 1/1080 of the height
```

| 想要 | 从这里起步 |
| --- | --- |
| 写实、电影 | 默认值；HDRI 光加照片材质；`aperture` .3 到 .6 |
| 干净棚拍 | `setSky('studio')`，`vignette: .2, grain: 0` |
| 卡通描边 | `ink: 1, tone: 'flat', ao: 0, bloom: 0, vignette: 0, grain: 0`，颜色用纯色 |
| 扁平图形 | `tone: 'flat', ao: 0, bloom: 0, vignette: 0, grain: 0, shutter: 0, fog: [0, 0, 0, 0]`，材质用 `new THREE.MeshBasicMaterial`，相机 `aperture: 0`，背景用镜头的 `bg` |
| 扁平描边插画 | 上一行再加 `ink: 1`，`inkWidth` 3 到 5 |
| 图解、讲解 | `aperture: 0, ao: 0, grain: 0, shutter: .2`；标签用 `say`，透明的体用 `paint` 加 `transparent: true, depthWrite: false` |
| 黑白、旧片 | `saturation: 0, contrast: 1.2, grain: .06` |
| 剪影 | 主体用黑色材质，背后放亮的天空 |

描边按画面的深度和朝向画，所以：透明的卡片要用 `alphaTest`，不然后面的线会穿过来；地上的标线、贴花反过来用 `depthWrite: false` 加 `renderOrder: 1`，不然边上有虚线；两层前后离得太近（不到相机距离的百分之二三），中间没有线。扁平风格里，无脸的几何小人可以放心画。

## 天光和灯

`setSky(名字, 选项)`

```
   Presets night, dusk, day, overcast | studio (white), dark (black, bright edges): for products and objects | space; change any value: setSky('dusk', { sun: [.4, .2, -1] })
   sun: direction to it (a street in the shade wants it high: y .9) | hemi: [colour from above, from below, strength] = light in the shade | key: [colour, strength] of sun or moon
   fog: [r, g, b, density] | top, low, glow: colours of the sky | stars, clouds: 0..1 | env: strength of reflections
   reach: half the size of the ground that gets shadows from the sun, around the shot (13; a table top 2, a landscape 80) | ground: false = stars also below the horizon (space has it)
   cards: softboxes seen only in reflections, [[x, y, z, width, height, colour, brightness], ...]: they draw the bright edges on metal, glass, eyes. 15 to 25 units away; they face the middle
   In a shot's f(t): light: 0..1 dims all of this (not the lamps), turn: angle moves the reflections round the things: that is what makes metal and glass alive
```

`lamp(x, y, z, { color, i: 3, range: 4, group: 0 })` 加一盏灯，数量不限；`power[group]` 0 到 1 控制一组。也可以往 `world` 里加任何 Three.js 的灯。

## 造东西

```
     const B = new Builder();
     B.add(softBox(1, .1, .6), M4(0, .75, 0), { t: T.WOOD, c: 0x7a4a26 });       // geometry, matrix, surface
     B.mesh();                                                                      // one mesh in the world
   Choose the scale so that the main thing is about 1 unit high: a watch, a person, a planet. x, z on the ground, y up.
```

- 形状：`softBox(宽, 高, 深, 倒角)`、`cyl(上半径, 下半径, 高, 边数)`、`ball(半径)`、`tube(点, 半径)`、`lathe([[半径, 高], ...])` 车削（圆润）、`turned(同上, 倒角)` 车削（平面加抛光棱边，做瓶子、杯子、镜头、轮子）、`plane(宽, 高)`、`lick(点, 半径)` 尖尾的条、`grid(横, 竖, (u, v) => [x, y, z])` 任意曲面（没有 uv，贴图要自己补）、`new THREE.ExtrudeGeometry` 挤出带倒角的平面件，以及 Three.js 的所有几何体。
- `M4(x, y, z, rx, ry, rz, sx, sy, sz)`：位置、转角、缩放。
- `B.push(M4(...))` … `B.pop()` 在局部坐标里拼；`B.mesh({ list: [矩阵, ...] })` 一次放很多份。
- 会动的东西各用一个 `mesh(几何体, 材质)`，或 `B.mesh({ parent: 组 })` 后动那个 `THREE.Group`。
- 文字：先 `await useFont('字体.ttf')`，再 `text(B, '字', x, y, z, 大小, { c, vertical, ry })`，这是立在场景里受光的字，全片最多 64 个不同的字。
- 字幕、标题、标注：`say('字', 从, 到, { at, size, color })`，浮在画面上，不会糊也不会被挡。`at` 是画面百分比位置，或一个返回世界坐标的函数，标签就挂在那个点上。
- 会动的标题字：`letters('标题', { size, fill, line, lineWidth, gap, parent })`，一字一张卡片，各自能动，`list.forEach(l => l.mesh.scale.setScalar(pop(t - 2 - l.i * .1)))`。自己画 canvas 时，字体名是 `Film`。

**表面**（`Builder` 用）：`T.PLAIN`、`T.WOOD`、`T.PLASTER`、`T.STONE`、`T.TILE`、`T.SNOW`、`T.WINDOW`、`T.BARK`、`T.PETAL`、`T.ICE`、`T.LIGHT`、`T.GROUND`、`T.TEXT`、`T.LANTERN`、`T.WOOL`、`T.CLOTH`、`T.GRASS`。

```
   { t: type, c: colour, z: roughness 0..1, w: metal (PLAIN) or strength of the light (WINDOW, LIGHT, LANTERN), id: power group 0..15 }
   PLAIN is slightly uneven, like paint by hand. Perfectly clean (studio, graphics): B.mesh({ mat: std(0xffffff, .8, 0, { vertexColors: true }) }) or a mesh with std().
   Patterns are in the local units of the piece: a brick is .2 x .1, a cobble about .13.
```

**写实材质**：

```
any real material: std(colour, roughness, metal, more), more = options of THREE.MeshPhysicalMaterial
   steel std(0xc8ccd0, .25, 1) | gold std(0xffc36b, .2, 1) | car paint std(0xa01018, .4, .3, { clearcoat: 1 }) | rubber std(0x111111, .9) | screen std(0, 1, 0, { emissive: 0x3080ff, emissiveIntensity: 3 })
   thin glass std(0xffffff, .03, 0, { transparent: true, opacity: .14 }) | solid glass { transmission: 1, thickness: .4, ior: 1.5 } (slow, use it for one thing)
```

**手绘贴图**：`drawn(宽, 高, (g, w, h) => { ... }, 横向重复, 纵向重复)`，拉丝、条纹、皮纹、屏幕、标签；当颜色用时最后加 `{ color: true }`。

**自己画表面**：`paint(片段着色器, uniforms, 选项)`，适合星球、天空、图解、发光体：

```
   No light falls on it unless you write it. Given: vU uv, vP place and vN normal in the world, uT time, cameraPosition, uPow[16], and the noises h31(vec3), h33(vec3), n3(vec3), fb(vec3). Colours are linear; more than 1 glows.
```

**改标准材质**：`patch(材质, 选项)` 往标准材质里插代码，光照和影子照旧。

```
Add your own shading to a standard three.js material. o: { key, uniforms, vp, v (vertex), fp, f: { chunk: code put after it } }. vT, vTN: position and normal in the world.
```

## 特效

```
FX: snow, rain, petals, leaves, dust, steam, ribbons of scent, sparks, confetti, fire, fireworks. All are closed formulas of the film time, so any frame can be asked for in any order.
     import { fall, steam, burst, fireworks, flame } from './kit/fx.js';
     fall('snow', { dry: [{ min: [0, 0, -3], max: [6, 3, 3] }] });              // snow around the camera, none inside the house
     steam([[2, 1, 0]], { size: .4 });                                           // rises for ever
     burst([4, 1, 0], { t: 5.2, kind: 'confetti', n: 600 });                     // at 5.2 s
     fireworks([{ t: 8, at: [20, 14, -10], color: 0xffa040 }]);
   Every function returns { mesh, amount: { value: 1 } }; set amount.value in animate(t) to fade the effect. group: a power group that switches it.
```

```
things that fall all around the camera
o: kind 'snow' 'rain' 'petals' 'leaves' 'dust' 'embers' 'fireflies'; n, speed (minus = rises), size, drift, turn, colors, glow, blink, streak; box: [x, y, z] size of the cloud around the camera, dry: [{min, max}, ...] boxes where nothing falls (houses), wind: [x, z] units a second, group
steam, smoke, breath, chimney points: [[x, y, z], ...]; o: { size: .4 (.1 for a cup), rise: 1.4, n: 9 puffs each, color, gain: thickness .16 (.06 a hint, .3 a chimney; near a face stay under .1), speed, wind: [x, z], group }
a scent, a melody, magic, a breath of wind soft ribbons of light that swim along a path: [[x, y, z], ...]
   o: { color, width, n ribbons, wave how far they swing, speed, t: when it starts to grow, dur: how long it takes to reach the end, group }.  A smell of bread: ribbon([[2, 1, 0], [0, 1.5, .4], [-3, 1, 0]], { t: 1, dur: 2 })
something bursts, once at: [x, y, z] or f(u 0..1) -> [x, y, z] when it runs along a line (a fuse, a string of crackers).
   o: { t: start, dur: how long it goes on, kind: 'sparks' | 'confetti' | 'paper' | 'dust' | 'water', n, speed, up, size, colors, floor: height where paper comes to rest, light: false, flat: true (pure colours; by itself when look.tone is 'flat') }
a flame with its light at: [x, y, z]; o: { size height, color, light strength, range, group }
fireworks list: [{ t: when it opens, at: [x, y, z], color, color2, size radius, kind: 'peony' | 'willow' | 'ring' | 'heart', from: [x, y, z] where the rocket starts }] ; each lights the scene
```

## 载入开源素材

```
LOAD: open assets made by others (see references/open-assets.md for where to get them, and keep CREDITS.md). All paths are relative to film.html.
const car = await loadModel('assets/car.glb', { size: 1.2, at: [3, 0, 1], ry: 1.2 })
   size: height in units (the model is scaled to it and stands on the ground). o.moves: true for things that move with the camera (keeps them sharp).
   Animated models: car.play('Walk', t => t * 1.1)   the time of the clip as a function of film time, so any frame can still be asked for in any order.
   car.copy({ at, ry, size }) puts another one down.
A photographed sky or room as the light of the scene: await loadLight('assets/room.hdr', { show: false, strength: .6 })
A photographed surface. files: { map, normalMap, roughnessMap, aoMap ... } or a folder of ambientCG / Poly Haven names. repeat: tiles per uv unit.
```
