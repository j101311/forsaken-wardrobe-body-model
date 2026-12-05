# 交接与 PR 流程

目标：你建好的模型可以直接以 PR 形式合进这个仓库，项目所有者验收后接入面板。

## 开工前

1. 读 [MODELING_SPEC.md](MODELING_SPEC.md) 和 [reference/REFERENCE.md](reference/REFERENCE.md)。
2. 脸的立绘参考图向所有者索取（不在仓库里）。
3. 可以先跑 `blender/build_forsaken_v6.py` 看当前基线的比例与间隙口径。

## 交付物放哪

全部放在 `model/` 目录：

- `model/body.glb` — 裸身身体（含头与面部）
- `model/coat.glb`、`model/top.glb`、`model/pants.glb`、`model/shoes.glb` — 衣服壳，与身体同坐标系
- `model/anchors.md` — 各槽位锚点坐标表（帽子、眼镜、项链、手表、戒指、腰带、包、主手/副手武器）
- `model/renders/` — 裸身与着装的正/侧/背面渲染图

坐标系：Y 轴向上，人物朝向 +Z，原点在地面中心，单位米，身高约 1.7。

## PR 要求

- 从 `main` 切分支，分支名用 `model/<你的名字或主题>`。
- PR 标题：`[model] <一句话说明>`。
- 按 PR 模板逐项勾选自检：比例达标、三视图无穿帮、面数达标、锚点表齐全。
- PR 描述里贴正/侧/背面渲染图，方便直接看效果。
- 不要提交参考图、游戏资产或贴图素材；模型须为原创建模。

## 验收

所有者按 MODELING_SPEC.md 第 6 节验收：像真人亡灵、特征齐全、脸对得上立绘、穿衣无穿帮、手机尺寸下细节可读。未达标会在 PR 里指出具体部位，改完再推同一分支即可。
