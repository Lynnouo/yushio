# 制作工艺与可运行示例

以下片段用 Python 3 演示可复用的工序。按需选择。第一段和最后一段可以依次在同一解释器运行，最后一段只在指定工作目录新建一个示例页面。字形片段独立使用，需要已有的字体工具和获准使用的字库。

## 从同一几何生成标志变体

用相向的两段折线演示连接。几何参数集中控制，深底、浅底与单色共用轮廓。示例色仅用于观察关系。

```python
from xml.etree import ElementTree as ET

def mark(ink, accent, gap=18):
    if not 12 <= gap <= 32:
        raise ValueError("示例间隙超出画布设计范围")
    root = ET.Element("svg", {
        "xmlns": "http://www.w3.org/2000/svg", "viewBox": "0 0 120 80",
        "fill": "none", "stroke-width": "10", "stroke-linejoin": "round",
    })
    for color, start, sign in [(ink, 12, 1), (accent, 108, -1)]:
        end = 60 - sign * gap / 2
        path = f"M{start} 16 V40 H{end:g} V64"
        ET.SubElement(root, "path", {"d": path, "stroke": color})
    return ET.tostring(root, encoding="utf-8")

dark, light, accent = "#153A3B", "#FFF9EF", "#C45222"
variants = {
    "primary": mark(dark, accent),
    "reverse": mark(light, light),
    "mono": mark(dark, dark),
}
```

先看轮廓是否完整落在画布里，再在最小显示尺寸检查间隙。示例的 `gap` 是线条中心距，扣除笔画宽度才是实际留白。间隙过小时即使文件可生成，形状仍会粘连。调整后同步检查全部变体。

## 核字形再改轮廓

先按当前字体文件、语言与字重核字形，保留可编辑文字源。需要局部调整时，在副本中查看笔画和内腔，按轮廓位置定位。不同字库的轮廓序号可能不同。

```python
from fontTools.pens.svgPathPen import SVGPathPen

def glyph_outline(font, char):
    if len(char) != 1:
        raise ValueError("此示例只检查一个码位")
    name = (font.getBestCmap() or {}).get(ord(char))
    if not name or name == ".notdef":
        raise ValueError(f"字库缺字 {char}")
    glyphs = font.getGlyphSet()
    pen = SVGPathPen(glyphs)
    glyphs[name].draw(pen)
    path = pen.getCommands()
    if not path:
        raise ValueError(f"没有可用轮廓 {char}")
    return path, glyphs[name].width, font["head"].unitsPerEm
```

传入已打开的 `TTFont` 对象和一个字。返回轮廓、前进宽度和每个 em 的单位数。将轮廓置于 SVG 时，以基线为参照翻转纵轴，例如先在分组上设置 `translate(0 900) scale(1 -1)`，其中 900 要换成实际基线。核字面边界，避免下伸或斜体笔画被裁切。

单字提取无法替代完整排版。连字、字距、区域字形、组合标记和可变字体先在排版环境确定，再按实际字形核对。若要嵌入、子集化或随包提供字体，分别查看相应许可。导出前后逐字核对拼写、笔画、标点和替换字体。

## 样机合成与海报

- **真实照片**。选有使用依据的底图，确认可印区域。平面先配透视，曲面再配局部变形。分开处理遮挡、材质高光和阴影。检查边缘、折痕前后关系、颜色和印刷比例。
- **生成场景**。给出构图、视角、光向和空白区域。例如“左上为无纹理墙面，右下是纸袋，正面平整，保留标签位置”。需要精确标志时将母版单独合成。若工具根据参考重画图形，逐张核对轮廓、字形与角色特征。
- **版式与文字**。先预留标题、正文和落版空间，分别管理底图与可编辑文字。确认字体已经实际加载，再放大核字、缩小看层级，并检查各渠道裁切。
- **批量制作**。为单项记录场景、规格、母版版本、背景版本、处理参数和验收状态。版本与结果不符时重做受影响项。额度不足、授权不明或持续失败时停止相关外部调用，保留可复用成果。
- **平面示意**。用同一矢量资产在不同底色和版式里检验尺寸与留白。明确标成示意。要求拟真样机或实物证明时，需要相应的交付与检验。

## 离线样张

这里把同一母版的三个版本内嵌到 HTML。重复运行时拒绝覆盖已有文件。图形占位按实物比例另行调整。这段示例只处理上面生成的 SVG。

```python
from base64 import b64encode
from pathlib import Path

def proof_sheet(variants):
    cells = []
    for key, label, background, ink in [
        ("primary", "主标", light, dark),
        ("reverse", "反白", dark, light),
        ("mono", "单色", light, dark),
    ]:
        uri = "data:image/svg+xml;base64," + b64encode(variants[key]).decode("ascii")
        cells.append(
            f'<figure style="background:{background};color:{ink}">'
            f'<img src="{uri}" width="120" height="80" alt="{label}示例">'
            f'<figcaption>{label}</figcaption></figure>'
        )
    return (
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>标志组合校样</title><style>'
        'main{display:flex;flex-wrap:wrap}figure{margin:0;padding:2rem;text-align:center}'
        '</style><main>' + "".join(cells) + '</main></html>'
    )

with Path("proof.html").open("x", encoding="utf-8") as out:
    out.write(proof_sheet(variants))
```

交付完整画册时还要核背景图、图像候选集、字体、样式、脚本、视频封面和 SVG 内部资源。用实际构建链或显式资源清单打包，避免只替换一种引号形式的图片路径。保留透明素材的透明通道，照片压缩前后看细节和文字边缘。

把发布副本放到不含源资源的干净目录，使用无缓存环境断网打开，滚动至末尾并逐章检查图片、字形、锚点、键盘与窄屏布局。若承诺无脚本也可阅读，再单独关闭脚本复测。关闭脚本不能证明离线依赖完整。
