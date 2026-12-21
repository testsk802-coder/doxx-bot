import asyncio
import sys

async def start(script):
    return await asyncio.create_subprocess_exec(
        sys.executable, script,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

async def pipe(stream, prefix):
    async for line in stream:
        print(f"{prefix} {line.decode().rstrip()}", flush=True)

async def main():
    print("Starte Bot + Server...", flush=True)
    bot_proc    = await start("bot.py")
    server_proc = await start("server.py")
    await asyncio.gather(
        pipe(bot_proc.stdout,    "[BOT]  "),
        pipe(bot_proc.stderr,    "[BOT!] "),
        pipe(server_proc.stdout, "[SRV]  "),
        pipe(server_proc.stderr, "[SRV!] "),
    )

if __name__ == "__main__":
    asyncio.run(main())
