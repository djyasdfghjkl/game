# 哥布林 3D 角色制作与 Cocos Creator 接入文档

本文档记录了面向 **Cocos Creator 3.8.8 + 微信小游戏** 的哥布林兵种（近战哥布林、弓箭手哥布林、废料盾卫）在 **Blender 5.2.3 LTS** 中的完整程序化建模、骨骼绑定、动画制作、导出与引擎接入流程。

---

## 一、整体技术路线

采用 **Blender 无头 Python 脚本（`bpy` + `bmesh`）** 全流程自动化生成模型、材质、骨骼与动画，配合多视角渲染自检与迭代：

1. **执行方式**：直接调用本地 Blender CLI 执行 Python 脚本：
   ```bash
   /Applications/Blender.app/Contents/MacOS/Blender -b --python <script.py>
   ```
2. **美术与性能规范**：
   - 风格：欧美卡通低多边形（参考《部落冲突》《皇室战争》头身比与剪影辨识度）。
   - 面数：单角色控制在 8,000 三角面左右，适合微信小游戏移动端性能。
   - 坐标与单位：米制单位、Y-up（导出 GLB 时由 Blender 自动转换）、脚底原点（`Z = 0`）、已应用变换。
   - 贴图与材质：主体采用 512×512 烘焙 `BaseColor` 图集（`M_Goblin_Atlas`），装备复用少量 PBR 基础材质（木、皮、铁、青铜等），控制 Draw Call。

---

## 二、建模与材质制作方法

### 1. 程序化低多边形建模（`bmesh`）
不使用简陋的球体拼接，而是通过 `bmesh` 构造分段轮廓、挤出与平滑着色：
- **主体结构**：按解剖比例构建大头、尖长耳、眉骨、大鼻、露齿嘴部、粗壮躯干与四肢，统一保持脚底接地（`Z = 0`）。
- **近战哥布林 — 尖刺狼牙棒**（`tools/goblin_v2/upgrade_melee_spiked_club.py`）：
  - 以 `Weapon_R` 骨骼的 `head_local -> tail_local` 建立正交局部坐标系，确保握持方向与现有动画完全对齐。
  - 使用车削轮廓函数 `add_profile_lathe` 分段生成青铜配重球、皮革缠柄、青铜护手、渐粗木质棒身与 3 道锻铁加固环。
  - 使用 `add_spike` 在棒身周围错落排布 3 圈共 18 根径向铁尖刺 + 1 根顶部主刺。
- **弓箭手哥布林 — 弓、背负箭袋与独立箭矢**（`tools/goblin_archer/`）：
  - 背部箭袋独立建模并绑定到背部骨骼，内含 8 支独立可显隐的 `QuiverArrow_0..7`。
  - 独立导出飞行箭矢 `goblin_arrow.glb`，严格约定局部 `+X` 为箭头方向、`-X` 为箭尾方向。
- **废料盾卫 — 彩色部落废料盾与钉锤**（`tools/goblin_scrap_guard/upgrade_shield_colors.py`）：
  - 多块高低错落的破木板拼接，搭配部落红、青绿、明黄战漆涂装、橙锈金属补丁、半块灰铁锅底、亮黄铜铆钉及歪斜象牙白骷髅。
  - 倒扣生锈铁桶头盔 + 破羽毛独立绑定，盾牌占据约 60% 视觉主体。

### 2. 材质管理
- 主体模型使用 UV 展开 + 512×512 烘焙基础色贴图，减少运行时着色器复杂度。
- 装备（武器、盾牌、护甲扣、耳环）复用少量 Principled BSDF 材质（`M_Wood_Handle`、`M_Leather_Tan`、`M_Iron_Forged`、`M_Bronze` 等），在 GLB 中自动打包。

---

## 三、骨骼绑定与动画系统

### 1. 人形骨骼与独立挂点
每个角色约 20–22 根骨骼，兼顾表现力与移动端蒙皮开销：
- **基础人形链**：`Root` → `Pelvis` → `Spine` → `Chest` → `Neck` → `Head`（含 `Ear_L/R`）、左右臂（`UpperArm` / `Forearm` / `Hand`）、左右腿（`Thigh` / `Shin` / `Foot`）。
- **独立装备骨骼**：
  - 近战哥布林：`Weapon_R`（狼牙棒刚性权重 `1.0` 绑定）。
  - 废料盾卫：`Helmet`、`Shield_L`、`Weapon_R`（盾牌、头盔、钉锤独立控制）。
  - 弓箭手：`Bow_L`、`BowString_Mid`、`DrawnArrowBone`，以及 3 个逻辑挂点 `ArrowBagSocket`、`ArrowHandSocket`、`BowArrowSocket`。

### 2. 防止"东倒西歪"的旋转映射方法
早期直接对骨骼写局部欧拉角容易因骨骼 Rest Pose 朝向不同导致身体歪斜、关节反转。修复方案为**世界空间解剖旋转 → 骨骼局部四元数映射**：
```python
# M 为骨骼在 Rest Pose 下的 3x3 世界旋转矩阵
R_local = M.transposed() @ R_world @ M
pose_bone.rotation_mode = 'QUATERNION'
pose_bone.rotation_quaternion = R_local.to_quaternion()
```
配合以下运动学规则：
- 所有动画采用 **In-place 原地移动**，由 Cocos 控制角色位移。
- 行走/奔跑严格保证左右腿交替迈步、双臂反向摆动、骨盆与胸腔轻微反向扭转、支撑脚落地不滑步。
- 攻击动作按 **站姿 → 转腰蓄力 → 爆发挥击（重心前移） → 收招回位** 分阶段关键帧。
- 弓箭手取箭与搭箭使用 **2-Bone IK** 解算手臂姿态，确保手掌真实触及背部箭袋并将箭沿弧线转移到弓弦。

### 3. 独立 Action 列表
| 兵种 | 独立动画 Actions |
| --- | --- |
| 近战哥布林 (`goblin_melee.glb`) | `Idle`, `Walk`, `Run`, `Attack`, `Hit`, `Death` |
| 弓箭手哥布林 (`goblin_archer.glb`) | `Idle`, `Walk`, `Run`, `Aim` / `DrawAndNock`, `Shoot`, `Hit`, `Death` |
| 废料盾卫 (`goblin_scrap_guard.glb`) | `Idle`, `Walk`, `Run`, `Defend`, `Attack`, `Hit`, `Death` |

---

## 四、质量检查与导出流程

1. **多视角渲染验收**：每次修改后由脚本自动调用 `BLENDER_EEVEE` 渲染正面、侧面、背面、45° 及关键动作帧（如蓄力、挥击、举盾、取箭/搭箭），通过视觉检查确认无穿模、无重心失衡、无错误朝向后再交付。
2. **双格式导出与同步**：
   - 导出 `.glb`（`export_animations=True`, `export_def_bones=True`）并同步至 `assets/models/` 与 `assets/resources/models/`。
   - 导出 `.fbx`（`add_leaf_bones=False`, `bake_anim=True`, `embed_textures=True`）留档备用。
   - 保存 `.blend` 工程源文件，便于后续迭代（如更换武器或盾牌配色时无需重做骨骼和动画）。

---

## 五、Cocos Creator 3.8.8 接入结构

- **模型资源目录**：
  - `assets/resources/models/goblin_melee.glb`
  - `assets/resources/models/goblin_archer.glb` + `goblin_arrow.glb`
  - `assets/resources/models/goblin_scrap_guard.glb`
- **TypeScript 控制脚本**（`assets/scripts/`）：
  - `GoblinController.ts`：控制近战哥布林动画状态机并负责在场景中生成其他兵种。
  - `GoblinArcherController.ts`：通过动画时机与挂点（`ArrowBagSocket` / `ArrowHandSocket` / `BowArrowSocket`）驱动箭袋扣箭、手持显隐、弓上搭箭及独立箭矢 `goblin_arrow.glb` 的世界坐标发射与飞行。
  - `GoblinScrapGuardController.ts`：控制废料盾卫的待机、行进、举盾防御、侧身锤击、受击与死亡动作切换。

---

## 六、关键脚本与资产索引

- 近战哥布林脚本：`tools/goblin_v2/upgrade_melee_spiked_club.py`
- 废料盾卫盾牌配色脚本：`tools/goblin_scrap_guard/upgrade_shield_colors.py`
- 弓箭手脚本目录：`tools/goblin_archer/`
- Blender 源文件：
  - `assets/models/goblin_v2/goblin_warrior_v2_rigged.blend`
  - `assets/models/goblin_archer/goblin_archer.blend`
  - `assets/models/goblin_scrap_guard/goblin_scrap_guard.blend`
