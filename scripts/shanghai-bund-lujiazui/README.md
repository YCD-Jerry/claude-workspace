# 外滩 + 陆家嘴 体块模型（第一版）

用 OpenStreetMap 的建筑轮廓和高度，在云端无头 Blender 里生成的体块模型。范围约 3.0 × 2.1 km，1699 个体块。

![从外滩看陆家嘴](renders/bund_promenade.png)
![鸟瞰](renders/aerial_from_west.png)
![从陆家嘴看外滩](renders/lujiazui_to_bund.png)

## 重建

```bash
uv venv --python 3.13 ~/bqa && uv pip install --python ~/bqa/bin/python bpy shapely
~/bqa/bin/python prep_osm.py osm_raw.json data/scene.json   # 只在换范围或更新地图数据时
~/bqa/bin/python build_scene.py --blend scene.blend         # 渲染 renders/ 并保存 .blend
```

`osm_raw.json` 是 Overpass 查询结果（`out body geom`，范围见 `prep_osm.py` 的 `BBOX`），没有提交。镜像 `overpass.private.coffee` 在云端可用。

- 坐标：米，Z 向上，+X 东，+Y 北，原点 31.2380°N 121.4950°E。外滩岸线在 x ≈ -800。
- 参数（`data/scene.json`、`data/cameras.json`）和生成脚本分开，改数据后重跑即可。

## 现在的精度

| 高度来源 | 体块数 | 可信度 |
|---|---|---|
| OSM `height` | 151 | 高。陆家嘴的主要高楼都在这里，上海中心、环球、东方明珠有分段体块 |
| OSM 层数 × 3.3 m | 529 | 中 |
| 没有数据，统一 10 m | 1019 | 低。外滩的历史建筑大多在这一类 |

没有立面、屋顶造型和材质；外滩一侧只是方盒子。

地图数据 © OpenStreetMap contributors，ODbL 1.0。
