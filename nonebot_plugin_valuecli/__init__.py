from math import isfinite

from nonebot import logger
from nonebot.adapters import Event
from nonebot.permission import SUPERUSER
from nonebot.plugin import PluginMetadata, require

require("nonebot_plugin_value")
require("nonebot_plugin_alconna")

from nonebot_plugin_alconna import Alconna, Args, Arparma, Subcommand, on_alconna
from nonebot_plugin_value import api_balance, api_currency, api_transaction
from nonebot_plugin_value.exception import AccountFrozen, TransactionException
from nonebot_plugin_value.pyd_models.currency_pyd import CurrencyData

HELP = """ValueCLI（仅超级管理员）
/money help
/money balance|freeze|unfreeze <用户ID> [币种ID]
/money add|sub <用户ID> <金额> [币种ID]
/money history <用户ID> [条数，默认5，最多20]
/money currencies
/money create <币种ID> <名称> <符号>
省略币种时使用默认币种，流水包含所有币种。"""

__plugin_meta__ = PluginMetadata(
    name="ValueCLI",
    description="管理 Value 账户、余额、流水与币种",
    usage=HELP,
    type="application",
    homepage="https://github.com/LiteSuggarDEV/nonebot_plugin_valuecli",
    supported_adapters=None,
)

command = Alconna(
    "money",
    Subcommand("help"),
    Subcommand("currencies"),
    Subcommand("create", Args["currency", str]["name", str]["symbol", str]),
    Subcommand("history", Args["uid", str]["limit?", int]),
    *(
        Subcommand(action, Args["uid", str]["currency?", str])
        for action in ("balance", "freeze", "unfreeze")
    ),
    *(
        Subcommand(action, Args["uid", str]["amount", str]["currency?", str])
        for action in ("add", "sub")
    ),
)
money = on_alconna(
    command,
    use_cmd_start=True,
    permission=SUPERUSER,
    auto_send_output=False,
    skip_for_unmatch=False,
    block=True,
)


async def execute(result: Arparma, operator: str) -> str:
    if not result.matched or len(result.subcommands) != 1:
        return HELP
    action, sub = next(iter(result.subcommands.items()))
    args = sub.args
    if action == "help":
        return HELP
    if action == "currencies":
        currencies = await api_currency.list_currencies()
        return "币种列表（ID / 名称 / 符号）" + "".join(
            f"\n{c.id} / {c.display_name} / {c.symbol}" for c in currencies
        )

    if any(
        isinstance(v, str) and not 1 <= len(v.strip()) <= 255 for v in args.values()
    ):
        return "参数不能为空或超过 255 个字符。"
    cid = args.get("currency")
    if action == "create":
        if not isinstance(cid, str):
            return HELP
        if len(args["symbol"]) > 5:
            return "货币符号最多 5 个字符。"
        if await api_currency.get_currency(cid, no_cache=True):
            return "币种 ID 已存在。"
        await api_currency.create_currency(
            CurrencyData(id=cid, display_name=args["name"], symbol=args["symbol"])
        )
        return f"已创建币种 {cid}。"

    uid = args["uid"]
    if action == "history":
        limit = args.get("limit", 5)
        if not 1 <= limit <= 20:
            return "流水条数应为 1 至 20。"
        rows = await api_transaction.get_transaction_history(uid, limit=limit)
        if not rows:
            return f"{uid} 暂无流水。"
        return f"{uid} 最近流水：" + "".join(
            f"\n{r.timestamp:%Y-%m-%d %H:%M} {r.currency_id} "
            f"{r.balance_before} → {r.balance_after} ({r.source})"
            for r in rows
        )

    currency = (
        await api_currency.get_currency(cid, no_cache=True)
        if cid is not None
        else await api_currency.get_default_currency()
    )
    if currency is None:
        return "币种不存在，请使用 /money currencies 查看 ID。"
    label = f"{uid} [{currency.display_name}]"
    if action in ("freeze", "unfreeze"):
        await api_balance.set_frozen(uid, currency.id, action == "freeze")
        return f"{label} 已{'冻结' if action == 'freeze' else '解冻'}。"
    if action in ("add", "sub"):
        try:
            amount = float(args["amount"])
        except ValueError:
            return "金额必须是数字。"
        if not isfinite(amount) or amount <= 0:
            return "金额必须是有限正数。"
        change = api_balance.add_balance if action == "add" else api_balance.del_balance
        await change(
            uid, amount, source=f"ValueCLI:{operator}", currency_id=currency.id
        )

    account = await api_balance.get_or_create_account(
        uid, currency.id, no_cache_use=True
    )
    status = "已冻结" if account.frozen else "正常"
    return f"{label} 余额：{account.balance} {currency.symbol}（{status}）"


@money.handle()
async def handle_money(event: Event, result: Arparma):
    try:
        reply = await execute(result, event.get_user_id())
    except AccountFrozen:
        reply = "账户已冻结。"
    except TransactionException:
        reply = "交易被拒绝，请检查账户余额。"
    except Exception:  # noqa: BLE001 - 在命令边界记录异常，不向聊天窗口暴露内部信息
        logger.exception("ValueCLI 操作异常")
        reply = "操作异常，请核对余额和流水后再重试。"
    await money.finish(reply)
