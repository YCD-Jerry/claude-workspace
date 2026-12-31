# 部件速查

从 `kit/` 各文件的说明整理，写 `film.js` 时查这里，不必打开源码。写错名字或选项，报错会列出有哪些可选。

## 坐标和朝向

- 1 个单位 = 小主角的身高；y 向上，地面 y = 0；`ry` 从上往下看逆时针转。
- 角色朝 **+x**，`heading` 转向：朝 -x 用 `Math.PI`，朝 +z 用 `-Math.PI / 2`。
- 家具、柜台、招牌、房子正面朝 **+z**：要它朝 -x，用 `ry: -Math.PI / 2`；朝 +x，用 `ry: Math.PI / 2`。独立的东西以中心定位，靠墙的东西以背面定位。

## 天空：`setSky(名字, 选项)`

```
---------- sky, moon and the light that everything reflects ----------
   Presets night, dusk, day, overcast; change any value: setSky('dusk', { sun: [.4, .2, -1] })
   sun: direction to it (a street in the shade wants it high: y .9) | hemi: [colour from above, from below, strength] = light in the shade | key: [colour, strength] of sun or moon
   fog: [r, g, b, density] | top, low, glow: colours of the sky | stars, clouds: 0..1 | env: strength of reflections
```

白天的街要亮，靠高太阳和强 `hemi`；室内暗，用 `room({ light: 1.5 })` 或自己加 `lamp`。

## 角色：`makeCritter`

```
CRITTER: an upright cartoon animal in clothes that can play almost anybody. It carries the acting, so it is built for close-ups.
     import { makeCritter, moodAt } from './kit/critter.js';
     const fox = makeCritter({ species: 'fox', outfit: 'sweater', color: 0x2f6f62, scarf: 0xe0b040, holds: 'lantern' });
     const way = fox.walk([[-4, 0, 0], [0, 0, 1], [3, 0, 0]], K([[0, 0], [5, 7]]), { t1: 5 });   // path, metres along it at time t
     in animate(t):  fox.act(t, { ...way(t), mood: moodAt([[0, 'neutral'], [2, 'scared'], [4, 'happy']], t), lookAt: [3, .7, 2] });
   It faces +x, its origin is on the ground between its feet, 1 unit = height of the child. +z is its right hand.
   Every pose is a pure function of the arguments: any t, in any order. Always pass t (breath, blink and ears live on it).

   makeCritter(o), all optional:
     species 'sheep' | 'rabbit' | 'fox' | 'cat' | 'dog' | 'bear' | 'panda' | 'mouse' | 'pig' | 'robot'
     age     'child' | 'adult' | 'elder' | 'toddler'      size: 1 (multiplies the height)      build: 1 (0.85 thin .. 1.25 stout)
     detail  1 close-ups, 0 background (20-45 k triangles instead of 60-440 k)
     coat    'wool' | 'fur'    fur: 1 (length of the fur)    colors: { coat, face, muzzle, ear, inner, nose, brow, eye, hand, foot, arm, leg, belly, tail, tip, horn }
     marks   more patches on the head: [{ c: colour, p: [x, y, z], r: [rx, ry, rz], soft: .2, side: 0 both | 1 right | -1 left }]   skull = radius 1, +x is the face; false: none, not even those of the species
     outfit  'jacket' | 'sweater' | 'overalls' | 'tunic' | 'raincoat' | 'apron' | 'cape' | 'bare', or { type, color, color2, trim, pants, shoes, knots }
     color, color2, trim, pants, shoes (false = bare paws), knots (jacket with silk knots)   the same colours without the object
     scarf, bell, bow, cape, glasses, beard, flower: true or a colour       horns: 0 none .. 1.6 (0 also for sheep)
     hat     'beanie' | 'straw' | 'cap' | 'top' | 'wizard' | 'crown' | 'chef', or { type, color, color2 }
     holds   'lantern' | any Object3D (origin in the palm, +y up, +x forwards) | { object, how: 'up' | 'hang' | 'both', glow: { color, i, range, group, y } }
     lantern { style: 'storm' | 'paper', color, glow: colour of the light, i: 1, range: 3, group: 0 }
     parent  world
```

情绪：`neutral`、`happy`、`scared`、`brave`、`sad`、`surprised`、`sleepy`、`angry`

```
================= moods =================
   Presets of the pose arguments; act({ mood: 'happy' }) or a blend { scared: .7, brave: .3 }. What is missing to 1 is neutral.
The mood at time t from a list of cues: moodAt([[0, 'neutral'], [3, 'scared'], [6, 'brave']], t, fade = .35) -> weights for act({ mood })
Where somebody is who has gone s units along a curve (THREE.Curve or list of points), at an even pace.
   o: { stride: 1.4 (take critter.STRIDE, or critter.strideOf(gait)), gait: 1 run .. 0 walk, phase: 0 } -> { at, heading, turn, run, runAmt, gait } for act() or set()
================= posing =================
     set(p): everything optional. t; run (phase, 1 = two steps), runAmt 0..1, gait 1 run .. 0 walk; lean, crouch, squash, hop, shiver; sit 0..1 with seat (height of the seat);
     headYaw (+ its left), headPitch (+ up), headRoll (+ to its right shoulder), lookX, lookY (-1..1, eyes); blink 0..1, lid (half closed), wide; brow (-1 worried .. 1 determined), browUp;
     mouth { smile -1..1, o, open, wobble }; ears (-1 flat .. 1 up); armL, armR { lift 0..1 (1 = up in the air), fwd 0..1 (stretched forwards), swing }; tail 0..1 (wagging);
       lanternSwing, lanternPower
================= acting =================
     act(t, o): set() with a mood and a few habits; still pure. Everything of set() may be given too and wins over the mood.
     at [x, y, z], heading (radians, 0 = +x, + turns left) place it; mood 'happy' | { scared: .6, sad: .4 } (see MOODS); moodAmt 1; lookAt: a point of the world it looks at with head and eyes;
     talk 0..1 moves the mouth; wave 0..1 the free arm; cheer 0..1 both arms and hops; nod, shake 0..1; turn: from walk(), leans into the bend;
       seed: shifts breath and blinks so that a crowd is not in step
walk(curve, sOfT, o) -> f(t) -> { at, heading, turn, run, runAmt, gait, lean, speed }: who goes the way sOfT(t) (units) along the curve, walking when slow and running when fast, with feet that do not slide.
     o: { t0: 0, t1: 60 (the time that matters), run: 2.0, walk: 1.0 (speeds for a child, units per second, scaled with the size) }. Give the result to act(): act(t, { ...way(t), mood })
```

## 房间、房子、街道

```
room({...}): a building with walls .32 thick, doorways, windows, ceiling, floor, roof, lamps and furniture. Everything has a default:
     style 'cottage' | 'chinese' | 'modern' (or your colours, see the top); use: 'living' 'kitchen' 'dining' 'study' 'bedroom' 'shop' 'workshop' 'empty'
     goods: what lies on its tables and shelves, any name out of THEMES: 'bakery' 'flowers' 'gifts' 'market' 'library' 'pantry' ... (a shop without it is a greengrocer)
     x, z, ry: its middle and turn; w (along x) 8, d (along z) 7, h 3.3: size inside
     doors: [{ side: 'left' | 'right' | 'back' | 'front', at: 0 (place along that wall), w: 1.6, h: 2.4, open: 1 }]   default: one left, one right, a little off the middle
     windows: [{ side, at, w, h, y (its sill) }]   default: chosen by size. [] = none
     view: 'painted' (sky and skyline drawn behind the glass; from outside a lit window) | 'open' (real holes: you see the real world, and from outside the real room)
     outside: 'trees' | 'town' | 'city' for painted windows; snow 0..1; text: a sign over the first door; light: strength of all lamps
     furnish: false leaves it bare (you must fill it); way: [[x, z], ...] where the camera will fly inside (in the room's own coordinates); furniture keeps away from it
   Returns { doors: [{ at, in, out (points [x, y, z] on the way), ry, open(k) }], way, inside: { min, max }, has(p, margin), m(x, y, z, ry) (matrix for Builder.push),
     anchors: [{ at, ry, w, side }] (free places on walls, eye height), tables, seats, lamps, group, meshes }
house({...}) or house('cottage', {...}): looks along +z, middle of its ground plan at x, z. style 'cottage' | 'chinese' | 'modern'; w, d, floors (0 = chosen by seed);
   snow 0..1; shop: true = big shop window and awning; text: its sign; detail 1 | 0 (0 = for the distance: 1-2k triangles); wall, coat: colours of wall and doors; smoke;
   B: a Builder to collect many houses in one mesh (else it makes its own); light: lamp at the door. Returns { w, d, h, door: [x, y, z], m }
ground({...}): the land with a paved way along a curve. way [[x, z], ...] runs through these points; width 2.8; paving 'cobble' | 'flags' | 'asphalt' | 'dirt' | 'none';
   snow 0..1 (else grass, land = its colour); rooms: [room(...), ...] are left free; hills 0..1 far away; size: how far the land reaches; tufts of grass 0..1.
   Returns { way: [[x, y, z], ...] every .5, at(s) -> { p, dir, side } (s in units along the way), length, height(x, z), away(x, z) distance to the way, meshes }
street({...}): ground() with houses on both sides, trees, street lamps, things in front of the doors and strings of lights over the way.
   style, all options of ground(), and how much of each: houses, back (second row and trees behind), trees, lamps, strings, props (each 0..1); names: ['TEA', ...] signs of the shops;
   setback 1.15: from the edge of the way to the walls; light: strength of the lamps; group: power group. Always free: the way itself (width 2.8) up to a height of 2.9.
   Returns what ground() returns and { houses: [{ x, z, ry, w, d, door }] }
Joins a street with the rooms it leads to: route([[x, z], ...], room1, [[x, z], ...], room2) gives one list of points for the camera and for street({ way }). Rooms are entered by
  doors[0], left by the last.
clearWay(points, { side: .6, up: 2.3 }): points [[x, z] or [x, y, z], ...] of the camera or hero (straight lines between them). Looks at every mesh of the scene, .08 to `up` above
  the way, `side` to each side.
   Returns { ok, n (triangles in the way), bad: [{ name, at: [x, y, z], n }], triangles (all of the scene) }. Steam, fire, sky and ground (below .25) do not count. skip: names to
     ignore. Call it when the set stands.
```

开门：`den.doors[0].open(k)`，k 从 0 关到 1 开，在 `animate` 里按时间写。

## 家具和道具

用法 `名字(B, { x, y, z, ry, s, seed, ...选项 })`，最后 `B.mesh()` 一次。下面是选项和默认值；颜色写 0 表示随风格或随 `seed` 变。

| 名字 | 选项 |
| --- | --- |
| `bowl` | `r: .1, colour: 0, fill: 0, stack: 1` |
| `plate` | `r: .14, colour: 0, rim: 0x23489a, stack: 1, stand: false` |
| `jar` | `h: .2, colour: 0, lid: 'cloth', lidColour: 0xc02020, label: '', labelColour: 0xb8241c` |
| `bottle` | `h: .28, colour: 0, label: 0xe8dcc0` |
| `cup` | `r: .045, colour: 0, handle: true, drink: 0xa8641c` |
| `glass` | `r: .036, h: .1, drink: 0x7a1424` |
| `teapot` | `r: .11, colour: 0x8a3a22` |
| `jug` | `h: .3, colour: 0` |
| `vase` | `h: .42, colour: 0, flowers: 0xe0304a, kind: 'branch'` |
| `fruit` | `kind: 'apple', r: .055, leaf: true` |
| `pile` | `kind: 'orange', rows: 3, r: .055` |
| `fruitBowl` | `r: .2, kinds: ['apple', 'orange', 'pear', 'lemon'], colour: 0x3b7fa0` |
| `bread` | `kind: 'loaf', r: .11` |
| `cake` | `r: .16, layers: 2, colour: 0xc98a52, icing: 0xf6e8dc, berries: 0xb8161a, candles: 0, group: 0` |
| `pie` | `r: .15, fill: 0x8a1c2c` |
| `cheese` | `r: .13, colour: 0xe8b23a` |
| `dumplings` | `r: .2, n: 14, colour: 0xfff0da` |
| `tray` | `r: .34, of: 'dumplings'` |
| `steamer` | `r: .2, n: 3, open: false` |
| `fish` | `L: .42, colour: 0xb8481a, belly: 0xe9a052, on: 'plate'` |
| `roast` | `r: .28` |
| `noodles` | `r: .16, colour: 0x2f7f8c` |
| `soup` | `r: .24, colour: 0xc8602a, material: 'copper'` |
| `vegetable` | `kind: 'cabbage'` |
| `drying` | `of: 'garlic', L: .7` |
| `books` | `w: .5, h: .24, stack: false, colours: COVERS` |
| `openBook` | `w: .36, cover: 0x7a2a22` |
| `parcels` | `n: 3, w: .34, colours: [0xc8201c, 0x1f6f68, 0xe0a030, 0x3a5a96]` |
| `candle` | `h: .2, r: .028, colour: 0xf2e6cc, stick: true, group: 0` |
| `pot` | `kind: 'herb', h: .36, colour: 0, flowers: 0xd8405a` |
| `clock` | `h: .3, hour: 10, minute: 9, wall: false, colour: 0x6b3a1e` |
| `globe` | `h: .36` |
| `radio` | `w: .4, colour: 0x7a4420, group: 0` |
| `yarn` | `r: .2, colours: [0xc8433a, 0xe0a030, 0x3a7a86, 0xe8dcc8, 0x8a4a7a]` |
| `potOf` | `of: 'spoons', h: .32, colour: 0` |
| `tool` | `kind: 'hammer', L: .34` |
| `laptop` | `w: .36, screen: 0x8ab8e0, group: 0` |
| `picture` | `w: .5, h: .4, kind: '', colour: 0x5a3018` |
| `table` | `style: 'cottage', r: 0, w: 1.5, d: .8, h: .72, cloth: 0, seats: 0, seat: 'chair', at: []` |
| `stool` | `style: 'cottage', r: .22, h: .42, cushion: 0` |
| `chair` | `style: 'cottage', h: .43, cushion: 0` |
| `bench` | `style: 'cottage', w: 1.2, back: true, snow: 0` |
| `counter` | `style: 'cottage', w: 1.8, d: .56, h: .86, doors: 0, drawers: true, colour: 0` |
| `stove` | `style: 'cottage', kind: '', w: 1.9, group: 0` |
| `kettle` | `r: .1, material: 'copper'` |
| `fireplace` | `style: 'cottage', w: 1.6, h: 1.12, top: 3.2, group: 0` |
| `shelf` | `style: 'cottage', w: 1.4, d: .28, rows: 1, gap: .42` |
| `bookcase` | `style: 'cottage', w: 1.1, h: 2, d: .32, rows: 5, colour: 0` |
| `dresser` | `style: 'cottage', w: 1.3, h: 2.05` |
| `wardrobe` | `style: 'cottage', w: 1.2, h: 2, d: .5` |
| `chest` | `style: 'cottage', w: .85, colour: 0` |
| `bed` | `style: 'cottage', w: 1.15, len: 1.9, blanket: 0` |
| `sofa` | `style: 'cottage', w: 1.7, colour: 0` |
| `armchair` | `style: 'cottage', colour: 0` |
| `desk` | `style: 'cottage', w: 1.35` |
| `workbench` | `style: 'cottage', w: 1.8` |
| `rug` | `r: 0, w: 2.2, d: 1.5, colours: [0x8a2320, 0x1c4a5a, 0xd2a552]` |
| `curtain` | `w: 1.3, h: 1.6, colour: 0xb8573a, open: .26, rod: true` |
| `ladder` | `L: 2.2, colour: 0xa87a44` |
| `broom` | `lean: .2` |
| `coats` | `n: 4, colours: [0xc8433a, 0x2f6f68, 0xe0a030, 0x3a5a96, 0x8a3a6a]` |
| `basket` | `r: .26, h: .28, fill: 'none', colour: 0xc58f4c, handle: false` |
| `crate` | `w: .6, h: .34, d: .42, fill: 'none', snow: 0` |
| `barrel` | `h: .72, colour: 0x8a5630, snow: 0` |
| `sack` | `h: .4, colour: 0xd9c7a0, fill: 0xf6eedc, label: ''` |
| `logs` | `w: 1.1, rows: 5, L: .5, snow: 0` |
| `cart` | `fill: 'apple', colour: 0x7a4a28, snow: 0` |
| `stall` | `w: 2, colour: 0xc4442a, theme: 'market', group: 0, snow: 0, sign: '', light: true` |
| `awning` | `w: 2, d: 1, y0: 2, y1: 2.35, colour: 0xc4442a, colour2: 0xf0dfc0, snow: 0` |
| `lantern` | `r: .2, colour: 0xff2a16, tall: 1, gain: 1, drop: 0, light: 1, group: 0` |
| `pendant` | `kind: 'shade', drop: .9, r: .34, colour: 0, light: 1, group: 0` |
| `wallLamp` | `style: 'cottage', light: 1, group: 0` |
| `tableLamp` | `h: .42, colour: 0xffb868, base: 0x2f6f78, light: .7, group: 0` |
| `streetLamp` | `style: 'cottage', h: 2.9, snow: 0, light: 1, group: 0` |
| `sign` | `text: 'TEA', w: .9, h: .4, colour: 0x5a2a18, ink: 0xf0cc78, arm: false, vertical: false` |
| `tree` | `kind: 'round', h: 3.2, colour: 0, snow: 0, detail: 1, lean: [0, 0]` |
| `bush` | `r: .4, colour: 0x4a7f34, flowers: 0, snow: 0` |
| `hedge` | `w: 1.6, h: .6, d: .36, colour: 0x3f7030, snow: 0` |
| `rock` | `r: .4, colour: 0x8d8f98, snow: 0, moss: 0` |
| `grass` | `r: .5, n: 40, h: .14, colour: 0x5a8a34, flowers: 0` |
| `planter` | `style: 'cottage', w: 1, h: .34, d: .32, of: 'flowers', flowers: [0xe0506a, 0xf0b040, 0xf4ece0, 0xb06ac0], snow: 0` |
| `well` | `style: 'cottage', snow: 0` |
| `fence` | `style: 'cottage', kind: 'picket', w: 2, h: 0, colour: 0, snow: 0` |
| `postBox` | `colour: 0xb8281c, h: 1.1, snow: 0` |
| `bicycle` | `colour: 0x2f6f78` |
| `board` | `text: 'OPEN', colour: 0x26302c, frame: 0x9a6a3a` |
| `longClock` | `style: 'cottage', hour: 8, minute: 50` |

摆满桌面：`dress(B, 桌子, { theme })`。主题：`feast`、`tea`、`kitchen`、`pantry`、`study`、`library`、`office`、`living`、`workshop`、`market`、`bakery`、`gifts`、`flowers`。加自己的主题：`THEMES.potions = { bottle: 4, candle: 1 }`，名字从 `ITEM_NAMES` 里选。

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
o: any value above, box: [x, y, z] size of the cloud around the camera, dry: [{min, max}, ...] boxes where nothing falls (houses), wind: [x, z] units a second, group
steam, smoke, breath, chimney points: [[x, y, z], ...]; o: { size: .4 (.1 for a cup), rise: 1.4, n: 9 puffs each, color, gain: thickness .16 (.06 a hint, .3 a chimney; near a face stay under .1), speed, wind: [x, z], group }
a scent, a melody, magic, a breath of wind soft ribbons of light that swim along a path: [[x, y, z], ...]
   o: { color, width, n ribbons, wave how far they swing, speed, t: when it starts to grow, dur: how long it takes to reach the end, group }.  A smell of bread: ribbon([[2, 1, 0], [0, 1.5, .4], [-3, 1, 0]], { t: 1, dur: 2 })
something bursts, once at: [x, y, z] or f(u 0..1) -> [x, y, z] when it runs along a line (a fuse, a string of crackers).
   o: { t: start, dur: how long it goes on, kind: 'sparks' | 'confetti' | 'paper' | 'dust' | 'water', n, speed, up, size, colors, floor: height where paper comes to rest, light: false }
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

