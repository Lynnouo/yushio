# 离线素材清册

把同一组素材放在一起，检查哪张偏离、哪项还缺、哪道工艺可能造成偏差。先看已有目录是否能满足判断。素材很少时直接并排看即可。若还要追踪设计到实现、依赖关系或证据新鲜度，可另用[图鉴维护方法](../../hana-html-codex/SKILL.md)。

## 直接改模板

复制[清册模板](./asset-inventory-starter.html)。用支持原生对话框的浏览器打开，允许页面本地脚本。演示图随页面内嵌。改用自己的文件后，页面会按相对路径读取图片。分发时一并保留图片和原有目录结构。

修改 `id="catalog"` 的 JSON 数据块。已有生成器时改其输入与模板，保留正式清单作为可编辑来源。

| 字段 | 填法 |
| --- | --- |
| `title`、`intro` | 说明范围、源版本和这次要看什么。清掉演示标题 |
| `groups` | 按实际用途分组。每组有 `title`、`source`、`shape` 和 `items`。来源写可定位的清单名称、版本或记录范围 |
| `shape` | `square` 适合方图，`wide` 适合横幅，`medal` 为圆形裁切示意。点击后看未裁切的原图 |
| `id`、`label` | 清单中的稳定标识与名称。同一资产的多个单列变体使用不同键。缺失或重复标识会提示清单不可用 |
| `status`、`process` | 分别填定稿或候选等业务状态、工艺与批次。文件是否能读取由页面另计 |
| `src`、`preview` | 主图路径为空表示待补。可选的对照图路径用于切换背景版、旧版或目标样张 |

路径使用相对页面的目录内文件名，例如 `images/林地 01.png`。用正斜杠和原始名称，不写网址、父目录跳转或预先编码的路径。模板保留 `demo:` 前缀给演示图，不接受路径中的 `:`、`?`、`#`、`%` 等特殊字符。素材名不合适时可为清册准备预览副本，并保留与原始标识的对应关系。

## 用清单生成副本

以下 Python 3 示例把同目录下的 `items.csv` 转成一个方图组。输入列为 `id,label,status,process,src,preview`，每行都是预期项。保留缺文件的行。模板、清单和图片子目录按输出页面所在位置组织。脚本拒绝覆盖已有副本，不修改素材。

```python
import csv
import json
from pathlib import Path

template = Path("asset-inventory-starter.html").read_text(encoding="utf-8")
fields = ("id", "label", "status", "process", "src", "preview")
with Path("items.csv").open(encoding="utf-8-sig", newline="") as stream:
    reader = csv.DictReader(stream)
    if not set(fields) <= set(reader.fieldnames or []):
        raise ValueError("缺少清单列")
    rows = [{key: (row[key] or "").strip() for key in fields} for row in reader]

ids = [row["id"] for row in rows]
if not all(ids) or len(set(ids)) != len(ids):
    raise ValueError("标识为空或重复")
catalog = {
    "title": "图标清册",
    "intro": "查看缩小后的辨识度与透明边缘",
    "groups": [{"title": "图标", "shape": "square", "source": "items.csv", "items": rows}],
}
tag = '<script type="application/json" id="catalog">'
if template.count(tag) != 1:
    raise ValueError("无法唯一定位数据段")
head, rest = template.split(tag)
_, end, tail = rest.partition("</script>")
if not end:
    raise ValueError("数据段未闭合")
data = json.dumps(catalog, ensure_ascii=False, indent=2).replace("<", r"\u003c")
with Path("review.html").open("x", encoding="utf-8") as out:
    out.write(head + tag + "\n" + data + "\n" + end + tail)
```

## 读数与验收

1. 先按预期条目生成页面。目录里多出的文件另列待核，不能用额外文件抵消缺项。若有海量原图，先做可追溯的缩略图副本或分组分册，控制一次解码的体积。
2. 拷贝页面和使用的图片到独立目录，断网重新打开。核总数、分组、实际可读、待补图与异常。若仍显示载入中，不把当前数当最终结果。
3. 用测试副本故意留一个空路径、一个无法解码的图片和一个重复编号。分别确认待补、异常和清单错误可见。主图计数不含对照图，对照图需要逐项打开核验。
4. 用窄屏、键盘和指针检查导航、缩略图、深浅底切换、对照图、关闭与焦点返回。视觉检查涵盖轮廓、尺寸关系、裁切、边缘和批次间差异。
5. 回到实际产品看代表项。清册里的可读取数只表示浏览器加载结果，不能证明项目已经正确引用、完成导入或通过美术验收。
