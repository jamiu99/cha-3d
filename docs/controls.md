# 猹 CHA · Blender 角色使用指南

打开 [`models/cha.blend`](../models/cha.blend)，在相机视图按 **F12** 就能得到透明底的角色图。推荐使用 Blender **5.3.1** 和 Cycles。模型内含灯光、相机、两套材质和程序化短绒，渲染不需要下载贴图、安装插件或开启脚本自动运行。模型里的 `00 · CHA | START HERE` 是简短操作卡。

## 切换外观

在大纲视图选中 **CHA**，打开 **物体属性 → 自定义属性 → Vinyl**。两种外观共用头身、表情、姿势及灯光，切换时不用重新摆姿势。

| Vinyl | 脚本 | 外观 | 展示 |
|---|---|---|---|
| 开（默认） | `set_look('B')` | 哑光软胶、鲜绿短袖、浅耳窝，日常眼睛仅保留微光 | [五视图](../renders/vinyl/turnaround.png) · [表情](../renders/vinyl/expressions.png) · [姿势](../renders/vinyl/range.png) · [面部](../renders/vinyl/face-closeup.png) |
| 关 | `set_look('A')` | 奶白短绒、薄荷绿针织衣、走线和黑色弧形耳线 | [五视图](../renders/fur/turnaround.png) · [表情](../renders/fur/expressions.png) · [姿势](../renders/fur/range.png) · [面部](../renders/fur/face-closeup.png) |

实心视图不是材质预览。为节省资源，绒毛节点仅在渲染时启用。软胶的小口是白色的，张大嘴、伸舌或做圆口时逐渐露出粉舌和深色口腔；水光眼和闭笑的闪光随表情出现。

## 第一张自定义表情

要改表情、摆姿势或生成动画，保留 `models/` 和 `src/` 的相对位置。打开模型，在 Blender 的 Python 控制台（Shift + F4）逐行运行：

```python
import bpy, sys
sys.path.insert(0, bpy.path.abspath('//../src'))
from look import set_look
from cha import perform, set_expression, set_pose, put_hand, attach_prop
set_look('B')
perform('please', face={'gleam': 1, 'blush': .65})
```

`perform()` 一次设好表情和对应的头部角度。若想只换表情、保留身体动作，用 `set_expression()`；反过来用 `set_pose()`。这两个函数每次都从各自的默认值计算，连续调用不会累积增量。

```python
set_expression('laugh', blink_l=.32, jaw_open=.68)
set_pose(head=(4, -7, 12), arm_l=(26, 20, 8), tail=(0, 8, -5))
set_expression(); set_pose()  # 静态复位，外观不变
```

### 表情

[`expressions.json`](../src/expressions.json) 中的 `_portraits` 决定表情图顺序和默认头部方向。每组五个，按总览从左到右排列：

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 1 | `default` 中性 | `laugh` 大笑 | `squeeze` 开心 | `wink` 调皮 | `stars` 星星眼 |
| 2 | `bashful` 害羞 | `love` 心动 | `proud` 得意 | `sly` 坏笑 | `sleepy` 困倦 |
| 3 | `surprise` 惊讶 | `omg` OMG | `puzzled` 疑惑 | `awkward` 尴尬 | `dizzy` 晕乎 |
| 4 | `please` 求求了 | `bawl` 大哭 | `angry` 生气 | `disdain` 不屑 | `speechless` 无语 |

另有 `closed`、`open`、`half` 三种基础状态，供 `set_expression()` 使用。参数范围均为 **0～1**；可覆盖预设的任意一项。左右以角色正视图的画面为准，`l` 在画面左边。

- 眼睛：`blink_l/r` 从睁眼到闭眼，`eye_smile` 控制眼弧，`look_x/y` 的中点是 .5。`wide` 放大睁眼幅度，`gleam` 增强眼神光。`tear` 控制泪膜和泪滴，`rivers` 控制大哭泪流。
- 嘴和面颊：`smile`、`frown`、`smirk`、`pout`、`puff`、`blush`；`jaw_open` 控制开口，`mouth_o` 控制圆口，`tongue`、`tongue_out` 控制舌头，`wail` 控制哭口。
- 眉毛：`brow_l/r` 控制显现，`brow_height_l/r`、`brow_tilt_l/r`、`brow_arch` 控制高度、倾角和弧度。中性状态没有眉毛。
- 漫画部件：`squeeze`、`stars`、`hearts`、`spin`、`sweat`、`stress`。部分部件会切换显隐，不是线性变形。建议一次只选一种替代眼形。

### 姿势和抓握

角度单位为度。角色面向 −Y，+Z 向上。`head=(点头,歪头,转头)`，`arm_l/r=(外展,前伸,屈肘)`，`hand_l/r=(手掌旋转,弯曲)`，`leg_l/r=(抬腿,外撇)`。`root` 和 `tail` 是三轴角度，`position` 是整体位移。可直接复用 [`poses.py`](../src/poses.py) 中的 `TESTS`：

```python
import poses
name, az, pitch, face, body = poses.TESTS[9]  # 挥手
set_expression(**face)
misses = set_pose(**body)
```

`set_pose(ik_r=...)` 使用角色局部坐标，返回两手各自未到达的距离。`put_hand()` 则在当前姿势下单独摆一只手，目标、朝向和返回的误差均在世界空间。以下示例从站姿开始：

```python
set_pose()
palm, miss = put_hand('r', (.71, -1.48, 1.57), roll=1,
                      fingers=(0, -1, .04), normal=(0, 0, 1))
print(miss)
# prop 是场景中已有的 Blender 物体，例如 bpy.data.objects['MyProp']
# attach_prop('r', prop, offset=(0, .25, 0), rotation=(0, 0, 0))
```

- `Grip.l/r` 原点是掌心，局部 +Z 指向爪尖，+Y 指向掌面外侧。`fingers` 和 `normal` 不能平行。道具偏移使用掌心坐标；道具原点不在接触面时需另加厚度。
- 肩至掌心弧长为 .985 个模型单位。超出可达区的目标会被截到最近可达处，手臂不会伸长。若 `miss` 不为零，请移动道具、调整肘极 `elbow` 或让肩膀前滚 `roll`（0～1）。不传 `roll` 时 `put_hand()` 沿用当前肩位。`point_l/r` 用整只圆爪指向，不会长出独立食指。
- 到达目标不等于抓稳物品。拍摄前请从侧面和掌心方向检查接触。控制器不会自动解算任意道具、自碰撞或极限复合姿势。

### 逐帧动画

从没有动画的模型副本开始。在控制台先导入上面的函数，再运行下面的代码块（也可放入 Blender 文本编辑器）。函数会把网格变化、物体变换、材质权重和漫画部件显隐记录到对应帧。

```python
import math
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 24
for f in range(1, 25):
    t = (1 - math.cos(2 * math.pi * (f - 1) / 24)) / 2
    set_expression('laugh', jaw_open=.35 + .65*t, blush=.3 + .4*t, frame=f)
    set_pose(head=(6 - 12*t, -4*t, 0), arm_l=(20 + 28*t, 18, 10), frame=f)

scene.frame_set(1)
```

请另存动画文件。静态复位不会删除已写入的关键帧；长时间逐帧烘焙会增加文件体积。闭环不要在最后重复第一帧。贴纸的周期表演直接按相位求值，不需要把整段烘焙进角色文件。

## 从源码重建和渲染展示图

在项目根目录用 Bash 运行。需要 Blender 5.3.1；拼图和贴纸编码另需 `uv` 与 Pillow。Linux、macOS 把环境变量 `BLENDER` 设为本机 Blender 可执行文件，或将 `blender` 放在 PATH 中。WSL 可把 `BLENDER` 指向 Windows 的 `blender.exe`，启动器只在调用 `.exe` 时转换绝对路径。路径含空格时请加引号。

```bash
# 创建独立的模型，不覆盖原件
tools/bl src/build.py -- "$PWD/models/rebuilt.blend"
tools/bl models/rebuilt.blend src/check.py

# 使用 models/cha.blend，分别重出两套展示图
tools/gallery vinyl
tools/gallery fur
```

若从空目录结构开始，先将构建输出名改为 `cha.blend`。`check.py` 会检查网格、控制、动作与关键帧，并将五张测试帧写入 `renders/tmp/`。展示图位于 `renders/<款式>/` 的 `plates/`、`faces/`、`poses/`、`face-closeup.png` 及相应总览。五视图中的 `rear` 是正背，`back` 是斜背。侧面远耳和远脚会被近侧遮挡，背面大尾巴会挡住部分衣摆。不同设备、渲染器版本和降噪器可能产生细微像素差异。

[表情包目录、单镜渲染及动画编码](stickers.md)
