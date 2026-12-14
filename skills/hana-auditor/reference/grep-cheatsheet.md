# 本地检索与判读示例

在获准检查的项目里，先从一个已知位置提取判定条件，再搜同类。以下示例使用 `rg`，假设项目根下有 `src` 和 `tests`。按实际目录、符号和语言替换。也可用编辑器查找引用、语言服务或语法树工具。检索前核对忽略规则、生成目录和排除范围。

## 先确认检索覆盖

```sh
rg --no-config --files -- src tests
rg --no-config -n -F -e 'readCount' -e 'itemCount' -- src tests
```

先看是否能搜到已知样本。命令正常结束且无匹配、路径不存在、工具不可用是三种不同结果。`rg` 通常以 0 表示找到匹配、1 表示无匹配、2 表示错误。跳过的隐藏或被忽略目录、二进制文件、运行时拼接的字段都可能需要另查。输出含私密数据时只保留必要位置和脱敏片段。

## 按失效条件选择检索

下列命令各自独立。命中表示值得阅读上下文，不能拿命中行数充当缺陷数量。

```sh
# 零值被默认值覆盖，或缺失值语义改变
rg --no-config -n -C 2 -- 'itemCount|readCount|defaultCount' src tests

# 异步保存、错误传播和成功提示
rg --no-config -n -C 3 -- 'saveDraft|catch\b|except\b|showSaved' src tests

# 共享状态的读改写、互斥范围及清理时机
rg --no-config -n -- 'currentDraft|withLock|beginTransaction|commitDraft' src tests

# 注册与释放，定时器与缓存的生命周期
rg --no-config -n -- 'addEventListener|removeEventListener|setInterval|clearInterval|new Map\b|lru_cache' src tests

# 旧字段、试验分支或测试替身仍被正式入口加载
rg --no-config -n -- 'legacyCount|deprecated|mockDraft|debugOnly' src tests
```

| 候选 | 继续沿调用链检查 | 区分合理情况的对照 |
| --- | --- | --- |
| 默认值 | 字段声明、解析、批量导入、显示与重载的缺失语义 | 数量可以为零，标题为空可能按约定使用默认名称 |
| 捕获异常 | 失败由谁处理，调用方能否区分失败，成功提示何时出现 | 已明确返回失败结果且调用方正确处理时，无需强制重新抛出 |
| 多步写入 | 同一业务对象的所有写入口，失败后的可见状态，重试会不会重复生效 | 事务已保证整体提交时，另加进程内锁可能多余 |
| 订阅与缓存 | 谁拥有资源，重复打开与关闭后数量是否回到基线 | 生命周期与进程相同的单次注册可有意常驻 |
| 旧字段或替身 | 生产构建是否真的包含并启用这段逻辑 | 兼容读取、历史迁移样本和测试夹具通常应保留 |

## 一次完整的判读

假设数量字段缺失时默认 1，显式 0 必须保留。先用相同记录分别走单条和批量导入，比较保存后重新打开的值。

```js
const readCount = row => row.itemCount ?? 1
const readBatch = rows => rows.map(row => row.itemCount || 1)
const title = row => row.title || '未命名'
```

- 单条与批量都包含 `itemCount`。输入 `{ itemCount: 0 }` 时，单条得到 0，批量得到 1。复查批量路径的默认规则，并确认空值、缺失与非法类型的约定。替换运算符本身无法完成类型校验。
- 标题也使用 `||`。若约定允许空标题替换为“未命名”，该处属于合理例外。
- 将“单条与批量重开后都保留 0”作为回归断言，另用缺失字段确认默认值仍为 1。若只执行了上面三个函数，结论仅覆盖函数结果，保存与重开仍待验证。

保留本次搜索范围、关键候选位置及排除原因。复查时若匹配量变化，先核基线和目录范围，再比对修改前后的语义。不要把项目日志或原始数据抄进通用参考。
