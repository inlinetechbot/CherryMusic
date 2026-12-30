# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


from pyrogram import Client

from opus import config, logger


class Userbot:
    def __init__(self):
        """
        Initializes the userbot with configured assistant clients.
        """
        self.clients = []
        clients = {"one": "SESSION1", "two": "SESSION2", "three": "SESSION3"}
        for idx, (key, string_key) in enumerate(clients.items(), start=1):
            name = f"CherryUB{idx}"
            session = getattr(config, string_key)
            setattr(
                self,
                key,
                Client(
                    name=name,
                    api_id=config.API_ID,
                    api_hash=config.API_HASH,
                    session_string=session,
                )
                if session
                else None,
            )

    async def boot_client(self, num: int, ub: Client):
        if ub is None:
            return
        await ub.start()
        try:
            await ub.send_message(config.LOGGER_ID, f"Assistant {num} Started")
        except Exception:
            raise SystemExit(f"Assistant {num} failed to send message in log group.")

        ub.id = ub.me.id
        ub.name = ub.me.first_name
        ub.username = ub.me.username
        ub.mention = ub.me.mention
        self.clients.append(ub)
        logger.info(f"Assistant {num} started as @{ub.username}")

    async def boot(self):
        """Asynchronously starts the configured assistants."""
        if config.SESSION1 and self.one:
            await self.boot_client(1, self.one)
        if config.SESSION2 and self.two:
            await self.boot_client(2, self.two)
        if config.SESSION3 and self.three:
            await self.boot_client(3, self.three)

    async def exit(self):
        """Asynchronously stops the configured assistants."""
        for client in (self.one, self.two, self.three):
            if client and getattr(client, "is_connected", False):
                try:
                    await client.stop()
                except Exception:
                    pass
        logger.info("Assistants stopped.")
