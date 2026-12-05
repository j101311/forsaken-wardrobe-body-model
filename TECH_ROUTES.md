# 现成换衣/人物建模项目与技术路线

给接手建模的人参考：业界和开源社区做「3D 人物 + 换衣服」主要有五条路线。我们的面板是固定站姿、可旋转的换装展示，下面按路线说明各自怎么建人物、怎么建衣服，以及对本项目的适用性。

## 路线一：参数化人体 + 独立衣服网格（游戏换装主流）

- 人物：用参数化人体模型生成身体，如 [MakeHuman](https://github.com/makehumancommunity/makehuman) / Blender 插件 [MPFB2](https://github.com/makehumancommunity/mpfb2)（滑杆调身高、胖瘦、肌肉，导出带骨骼的人体网格）；学术界对应 [SMPL-X](https://github.com/vchoutas/smplx)（用形状/姿态参数驱动人体网格，[SMPLify-X](https://github.com/vchoutas/smplify-x) 还能从单张照片拟合出人体）。
- 衣服：每件衣服是独立网格，在 Blender/Marvelous Designer 里建好，蒙皮到同一副骨骼（权重绘制），换装 = 切换网格显隐。网页端角色定制（如 [CharacterStudio](https://github.com/M3-org/CharacterStudio)、[makehuman-js](https://github.com/makehuman-js/makehuman-js)）都是这个路子：glTF 角色 + 部件网格切换。
- 适用性：**本项目采用这条**。身体固定站姿时可省略骨骼，衣服壳直接贴合身体建模；将来要加姿势再补蒙皮。

## 路线二：缝纫版型生成衣服 + 布料模拟垂坠

- 人物：同上，参数化人体提供尺寸。
- 衣服：先按人体尺寸生成 2D 缝纫版型（纸样），再缝合、做布料物理模拟垂到身上。代表：[GarmentCode](https://github.com/maria-korosteleva/GarmentCode)（参数化版型编程框架）、[fashioncraft](https://github.com/opopina/fashioncraft)（2D 画版型 + GPU 布料模拟）。
- 适用性：衣服褶皱和垂感最真实，但流程重、需要 GPU 模拟。适合给外套/长裤做高质量版本时参考版型思路。

## 路线三：学习型衣服形变预测

- 人物：SMPL 人体参数（形状 + 姿态）。
- 衣服：用神经网络预测衣服网格随人体形状/姿态的形变，如 [TailorNet](https://github.com/chaitanya100100/TailorNet)（输入人体参数，输出衣服 3D 形变）；GPU 布料引擎如 [xrtailor](https://github.com/openxrlab/xrtailor)。
- 适用性：适合人物会动、姿势多变的场景；本项目固定站姿，用不上。

## 路线四：单图生成 3D（图片建模）

- 人物/衣服：单张照片直接生成网格，如 TripoSR（本项目已实测：CPU 约 2 分钟，人物偏软、脸糊）、Meshy/Tripo 等托管服务（质量更高，输出 GLB）。
- 适用性：只适合鞋、帽、眼镜、包等硬单品打粗模；身体本体和软衣服不适用（平铺衣服照片生成出来是团状）。

## 路线五：2D 扩散试衣（不是真 3D）

- 代表：[OOTDiffusion](https://github.com/levihsu/OOTDiffusion)、LaDI-VTON、M3D-VTON。把衣服照片合成到人物照片上，输出一张 2D 图。
- 适用性：不能旋转、没有三维结构，不适合本面板；仅可作为「照片试穿预览」的备选功能。

## 本项目结论

1. 身体：路线一。参数化人体打底（可参考 MPFB2 的人体拓扑与比例控制），再按被遗忘者特征手工雕刻修正（驼背、露骨、爪手等非标准人体特征，参数化模型给不了，必须手工改）。
2. 衣服：路线一为主（贴合身体的衣服壳 + 正面单次照片贴图），褶皱细节可借路线二的版型/垂坠思路。
3. 硬单品：路线四打粗模后手工修整对位。
4. 实时布料模拟（three.js cloth 类项目）本项目不需要：站姿固定，静态壳即可。
