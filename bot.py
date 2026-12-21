import discord
from discord.ext import commands
import aiohttp
import os

BOT_TOKEN   = os.environ.get("BOT_TOKEN", "DEIN_TOKEN")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "DEIN_WEBHOOK")
PUBLIC_URL  = os.environ.get("PUBLIC_URL", "http://localhost:8080")
TRACK_URL   = PUBLIC_URL.rstrip("/") + "/"

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Bot online als {bot.user}", flush=True)

@bot.command()
async def doxx(ctx, user: discord.Member):
    url = f"{TRACK_URL}?id={user.id}&name={user.name}"

    async with aiohttp.ClientSession() as s:
        embed = {
            "title": "Tracking-Link erstellt",
            "color": 0x5865F2,
            "description": f"**Ziel:** {user.mention}\n**Link:** {url}",
            "fields": [
                {"name": "Discord ID",  "value": str(user.id), "inline": True},
                {"name": "Username",    "value": user.name,    "inline": True},
                {"name": "Anzeigename", "value": user.display_name, "inline": True},
                {"name": "Erstellt am", "value": user.created_at.strftime("%d.%m.%Y"), "inline": True},
            ],
            "thumbnail": {"url": str(user.display_avatar.url)},
            "footer": {"text": "Klick den Link - alles wird geloggt"}
        }
        await s.post(WEBHOOK_URL, json={"embeds": [embed]})

    await ctx.send(f"Link an {user.mention} geschickt:\n{url}")

bot.run(BOT_TOKEN)
