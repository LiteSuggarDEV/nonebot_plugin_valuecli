import unittest
from unittest.mock import Mock

import nonebot
from nonebot.adapters import Bot, Event

nonebot.init(
    superusers={"admin", "onebot:other"},
    command_start={"/"},
    sqlalchemy_database_url="sqlite+aiosqlite://",
    localstore_data_dir=".venv/test-data",
    localstore_config_dir=".venv/test-data",
    localstore_cache_dir=".venv/test-data",
)
nonebot.require("nonebot_plugin_valuecli")

import nonebot_plugin_orm as orm
import nonebot_plugin_value as value

from nonebot_plugin_valuecli import HELP, command, execute, money


async def run_command(text):
    return await execute(command.parse("/money " + text), "admin")


class ValueCLITest(unittest.IsolatedAsyncioTestCase):
    def test_english_only(self):
        self.assertFalse(command.parse("/money 增加 001 10").matched)
        self.assertTrue(command.parse("/money help").matched)

    async def test_permission(self):
        bot, event = Mock(spec=Bot), Mock(spec=Event)
        bot.config = nonebot.get_driver().config
        bot.adapter = Mock()
        bot.adapter.get_name.return_value = "OneBot V11"
        for uid in ("admin", "other", "guest"):
            event.get_user_id.return_value = uid
            self.assertEqual(await money.permission(bot, event), uid != "guest")

    async def test_management(self):
        # 仅为内存库创建表，不在测试中执行 Alembic 迁移。
        orm._init_orm()
        engine = orm._engines[""]
        self.addAsyncCleanup(engine.dispose)
        async with engine.begin() as conn:
            await conn.run_sync(orm._metadatas[""].create_all)
        await value.init_db()
        self.assertEqual(await run_command("add 123"), HELP)
        self.assertIn("已创建", await run_command("create gold 金币 G"))
        self.assertIn("已存在", await run_command("create gold 金币 G"))
        self.assertIn("gold", await run_command("currencies"))
        self.assertIn("4.5", await run_command("add 001 4.5 gold"))
        self.assertIn("3.5", await run_command("sub 001 1 gold"))
        self.assertIn("ValueCLI:admin", await run_command("history 001"))
        self.assertIn("0.0", await run_command("balance 001"))
        await run_command("freeze 001 gold")
        self.assertIn("已冻结", await run_command("balance 001 gold"))
        await run_command("unfreeze 001 gold")
        for amount in ("0", "-1", "nan", "inf", "abc"):
            self.assertIn("金额", await run_command(f"add 001 {amount} gold"))
        self.assertIn("3.5 G（正常）", await run_command("balance 001 gold"))
