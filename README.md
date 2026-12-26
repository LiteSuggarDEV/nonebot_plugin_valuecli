# ValueCLI

使用 Alconna 管理 nonebot_plugin_value 1.x。所有命令（含帮助、查询）都要求 NoneBot 内置的 SUPERUSER 权限，不授予群管理员额外权限。

## 安装与配置

使用 Python 3.13+，在 Bot 环境中执行 `pip install ./nonebot_plugin_valuecli`（从仓库上级目录执行），并在 NoneBot 插件列表中添加 `nonebot_plugin_valuecli`。Value 和 Alconna 会自动加载。按 nonebot-plugin-orm 的说明配置数据库、安装对应异步驱动并执行迁移（已有库先备份）。

在 Bot 的环境配置中填写超级管理员用户 ID，例如：

~~~dotenv
SUPERUSERS=["123456789", "onebot:987654321"]
COMMAND_START=["/"]
~~~

## 使用

命令前缀跟随 COMMAND_START。用户 ID 为原始字符串，不带 @。省略币种 ID 时使用 Value 默认币种。

| 示例 | 作用 |
| --- | --- |
| /money help | 查看用法，也可直接发送 /money |
| /money currencies | 列出币种 ID、名称和符号 |
| /money create gold 金币 G | 创建币种，初始余额为 0，不允许透支 |
| /money balance 123 gold | 查询余额和冻结状态 |
| /money add 123 10.5 gold | 增加余额 |
| /money sub 123 2 gold | 扣除余额 |
| /money freeze 123 gold | 冻结指定币种账户 |
| /money unfreeze 123 gold | 解冻指定币种账户 |
| /money history 123 10 | 跨币种最近流水，默认 5 条，可选 1–20 条 |

余额查询和冻结操作会通过 Value 自动创建不存在的账户。增减金额必须为有限正数，流水来源包含操作人 ID。回复会发送到当前会话，建议私聊使用。流水时间按 Value 存储值显示。

## 测试

安装项目依赖及 `nonebot2[fastapi]`、`aiosqlite`，在仓库根目录运行 `python -m unittest discover -s tests`。测试使用内存 SQLite，不连接生产库。
