# 猹 · 交互式 3D 查看器

直接打开 [demo.html](demo.html) 即可离线体验。默认是哑光软胶，点舞台左上的「绒毛」切换为短绒和针织衫。两种外观使用同一套模型、表情和动作，切换不会重置姿势、视角或暂停状态。

## 嵌入网页

只需复制 `dist/viewer.js`。它是普通脚本（IIFE），已内联 Three.js、模型、样式、静态预览图和依赖许可，无需额外的 CSS、CDN、模块加载器或资源服务器。下面的示例假设 HTML 与 `viewer.js` 在同一个目录。

```html
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<div id="cha" style="max-width:1200px;margin:auto"></div>
<script src="./viewer.js"></script>
<script>
  const viewer = window.mountCha(document.getElementById('cha'), {
    background: '#f4f4f2',
    look: 'vinyl'
  });
  viewer.setExpression('laugh');
  viewer.setAction('wave');
  // 也可以从自己的按钮调用 viewer.setLook('fur')。
  // 单页应用卸载组件时调用 viewer.dispose()。
</script>
```

容器要有可用宽度，高度由查看器决定。它会添加舞台及中文操作面板，不替换已有节点。窄容器自动改为上下布局。页面隐藏或舞台滚出视口时停止逐帧绘制。

## API

`window.mountCha(element, options?)` 返回一个实例，可在同一页挂载多次。`options.look` 默认为 `'vinyl'`，`options.background` 默认为 `'#f4f4f2'`。

| 方法 | 说明 |
| --- | --- |
| `setLook('vinyl' \| 'fur')` | 约 260 ms 渐变。软胶不绘制绒毛层、黑耳线或缝线。 |
| `setExpression(key)` | 渐变到指定表情，不改变动作。 |
| `setAction(key)` | 从当前姿势进入指定循环并恢复播放。再次选择同一动作也会重播。 |
| `setBackground(color)` | CSS 颜色字符串或 `0xRRGGBB` 数字。仅更改舞台背景。 |
| `dispose()` | 停止动画，移除监听、观察器和实例 DOM，释放该实例的 GPU 资源。可重复调用。 |

不支持的外观、动作和表情键会被忽略。初始化时无效的 `look` 回退到软胶。

- **动作**：`idle` 站立、`wave` 挥手、`jump` 蹦跳、`bow` 鞠躬、`cheeks` 捧脸、`run` 奔跑、`sit` 坐下、`dance` 扭一扭。
- **表情**：`default`、`laugh`、`squeeze`、`wink`、`stars`、`bashful`、`love`、`proud`、`sly`、`sleepy`、`surprise`、`omg`、`puzzled`、`awkward`、`dizzy`、`please`、`bawl`、`angry`、`disdain`、`speechless`。源数据在 [`src/expressions.json`](../src/expressions.json)。

拖动旋转，滚轮或双指缩放，双击或双点复位。点肚子会短暂压缩再回弹，点其他部位会触发全身反应。画布获得焦点后可用方向键、`+` / `-`、`0`、回车操作。拍照导出带背景的 PNG，不含操作面板。

## 从源码构建

使用 Node.js 22 或更高版本和 pnpm。以下命令从仓库根目录开始。已有导出数据时不需要安装 Blender。

```sh
cd web
pnpm install --frozen-lockfile
pnpm build
pnpm test
```

`build.mjs` 为绒毛层生成简化索引，复用基础网格的顶点缓冲，再将压缩数据交给 esbuild 打包。产物为 `dist/viewer.js` 和内嵌相同脚本的 `demo.html`。构建会检查 9 MB 脚本和 15 MB 示例页上限。

### 模型更新后重新导出

从**仓库根目录**运行 Blender 5 的命令行版本，确保 `models/cha.blend` 与同一版本的 `src/` 配套：

```sh
blender -b models/cha.blend --disable-autoexec --python-exit-code 1 -P web/export.py -- web/assets/cha.bin
cd web
pnpm build
pnpm test
```

`export.py` 只在内存中切换姿势、表情及材质控制，不保存工程或渲染图片。它导出一份拓扑、臂截面、脚部及脸部差分和外观参数。两张透明 WebP 降级图独立维护：`assets/front.webp` 为软胶正面，`assets/fur.webp` 为绒毛正面。更换造型时需要同步替换它们。

## 验证与调试

- `pnpm test` 检查两种外观是否共用几何、切换前后姿势是否一致、腹部体积、手臂弧长、肩袖焊接、网格交叉、尾根埋入、跑动时手掌可见性及相机留白。快速几何检查：`node tests/clearance.mjs --quick`。
- 在启用 WebGL 2 的浏览器中打开 `tests/bench.html?t=0` 或 `tests/bench.html?t=0&look=fur`，在控制台查看帧率、实例绘制、切换、点击和停止渲染检查。测试时保持标签页可见。
- 复现静帧：`demo.html?look=fur&act=wave&expr=laugh&t=0.6&yaw=40`。`t` 是秒，设置后暂停；`yaw` 和 `pitch` 为角度。`demo.html?act=dance&t=0.6` 检查右爪留白。`demo.html?t=0&tap=0.07&detail=belly` 检查腹部按压。调试参数从当前页面 URL 读取，嵌入页面时请避免与这些键冲突。

### 对照定妆照

在 `web/` 下用 Chromium 和 Python 运行。若系统找不到 Chromium，可设置 `CHROME` 环境变量指定浏览器可执行文件。`uv` 可按需安装 Pillow：

```sh
uv run --no-project --with pillow python tests/shots.py views
uv run --no-project --with pillow python tests/shots.py fur faces actions mobile
```

不带参数会拍摄两种外观的全部检查图，耗时较长。`views` 使用公开的 [`renders/looks.png`](../renders/looks.png)（2816 × 1366 像素）。第一行是软胶，第二行是绒毛；每行从左到右为正面、−39°、侧面、背面。脚本裁出每个视图，与同机位网页截图并排。

Blender 和网页的正面图分别检查。脚本将正面配准到每模型单位 146 像素，以 7×7 块的 Rec.709 亮度均值测量 `(额头−下巴)/额头` 和 `|衣服左−右|/较亮侧`，分别检查 15%～18% 和 ≤25%，同时检查渐变、过曝与衣摆阴影。输出仅保留两张总览：[软胶](tests/evidence/vinyl.webp) · [绒毛](tests/evidence/fur.webp)。其余截图在本地 `.checks/`。

## 已知限制

- 交互需要 WebGL 2 和现代浏览器。无法创建上下文时显示所选外观的静态图，`setLook`、背景和销毁仍可用，动作和表情无效果。严格 CSP 需要允许组件注入样式和加载 `data:` 图片。
- 使用实时着色近似棚灯、皮下散射、接触阴影和短绒，不是离线路径追踪。绒毛在斜视或放大时可能看到颗粒；持续低帧率时会减少层数及渲染分辨率。性能取决于 GPU、画布尺寸与浏览器。
- 全身构图保证针对默认缩放；手动放大或细节检查会有意裁切。几何回归是离散采样，不是所有连续姿势的数学证明。身体内部的肩窝、衣摆内折及毛尖不作为实体穿模判断。
- 导出器针对本仓库的角色和拓扑，不是通用 Blender 加载器。修改网格行列、袖口、尾巴或材质命名时，请一并检查 `export.py`、`src/jersey.js`、`src/motion.js` 和 `src/material.js`。
