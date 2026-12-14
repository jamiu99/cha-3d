# cha-3d

「猹」的 3D 角色、表情包和网页互动版。全部由 Blender Python 脚本生成，有两种质感：**软胶**（默认）和**绒毛**。

![软胶款](renders/vinyl/turnaround.png)
![绒毛款](renders/fur/turnaround.png)

下载仓库后双击 `index.html`，可以离线查看全部成果，也能转动、点击那只会动的猹。

## 里面有什么

| 内容 | 位置 |
| --- | --- |
| 静态表情，每款 20 张 | `stickers/{vinyl,fur}/static/`（1024 px 透明 PNG）、`static-240/`（240 px） |
| 动图表情，每款 10 个 | `stickers/{vinyl,fur}/animated/`（240 px GIF、512 px 透明 WebP） |
| Blender 模型 | `models/cha.blend`，两种质感在同一个文件里 |
| 建模、表情、姿势和渲染脚本 | `src/` |
| 网页 3D 组件 | `web/dist/viewer.js`，单文件、无外部依赖 |
| 渲染图 | `renders/{vinyl,fur}/` |

![表情包](renders/vinyl/stickers.png)

## 放进网页

```html
<div id="cha"></div>
<script src="viewer.js"></script>
<script>
  const cha = mountCha(document.getElementById('cha'), { look: 'vinyl' });
  cha.setLook('fur');
</script>
```

表情、动作和其他接口见 [web/README.md](web/README.md)。

## 重新生成

需要 Blender 5.3 和 [uv](https://docs.astral.sh/uv/)。`tools/bl` 会查找 `blender` 命令，也可以用 `BLENDER` 环境变量指定路径；WSL 里可以直接用 Windows 版 Blender。

```bash
tools/bl src/build.py -- "$PWD/models/cha.blend"             # 从零重建模型
tools/bl models/cha.blend src/check.py                       # 检查手臂长度、穿模和表情控制
uv run --no-project --with pillow python tools/preview.py    # 重新生成 index.html
```

- 表情和姿势参数：[docs/controls.md](docs/controls.md)
- 表情包清单和已知限制：[docs/stickers.md](docs/stickers.md)

## 许可

代码使用 [MIT](LICENSE) 许可证。猹的形象、模型、渲染图和表情包版权归观猹所有，**未经许可不得商用**，详见 [LICENSE-ARTWORK.md](LICENSE-ARTWORK.md)。
