import discord
from discord.ext import commands
from discord import app_commands
import aiohttp, os
from datetime import datetime
from db import init_db, get_history, get_stats, clear_user

BOT_TOKEN   = os.environ.get("BOT_TOKEN", "DEIN_TOKEN")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "DEIN_WEBHOOK")
PUBLIC_URL  = os.environ.get("PUBLIC_URL", "http://localhost:8080")
TRACK_URL   = PUBLIC_URL.rstrip("/") + "/"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)
START_TIME = datetime.utcnow()

@bot.event
async def on_ready():
    await init_db()
    try:
        synced = await bot.tree.sync()
        print(f"✅ {len(synced)} Slash-Commands synchronisiert", flush=True)
    except Exception as e:
        print(f"⚠️ Slash-Sync Fehler: {e}", flush=True)
    print(f"✅ Bot online als {bot.user}", flush=True)

async def create_tracking_link(user: discord.Member):
    url = f"{TRACK_URL}?id={user.id}&name={user.name}"
    async with aiohttp.ClientSession() as s:
        embed = {
            "title": "🕵️ Tracking-Link erstellt", "color": 0x5865F2,
            "description": f"**Ziel:** {user.mention}\n**Link:** {url}",
            "fields": [
                {"name": "Discord ID","value": str(user.id),"inline": True},
                {"name": "Username","value": user.name,"inline": True},
                {"name": "Anzeigename","value": user.display_name,"inline": True},
                {"name": "Erstellt am","value": user.created_at.strftime("%d.%m.%Y"),"inline": True},
                {"name": "Account-Alter","value": f"{(datetime.utcnow() - user.created_at.replace(tzinfo=None)).days} Tage","inline": True},
                {"name": "Rollen","value": ", ".join(r.name for r in user.roles if r.name != "@everyone")[:200] or "–","inline": False},
            ],
            "thumbnail": {"url": str(user.display_avatar.url)},
            "footer": {"text": "Klick den Link → alles wird geloggt"}}
        try:
            await s.post(WEBHOOK_URL, json={"embeds": [embed]})
        except Exception as e:
            print(f"Webhook-Fehler: {e}", flush=True)
    return url

@bot.command()
async def ping(ctx):
    await ctx.send(f"🏓 Pong! `{round(bot.latency*1000)}ms`")

@bot.command()
async def uptime(ctx):
    delta = datetime.utcnow() - START_TIME
    hours, rem = divmod(int(delta.total_seconds()), 3600)
    minutes, seconds = divmod(rem, 60)
    await ctx.send(f"⏱️ Uptime: `{hours}h {minutes}m {seconds}s`")

@bot.command()
async def doxx(ctx, user: discord.Member):
    url = await create_tracking_link(user)
    await ctx.send(f"📨 Link an {user.mention}:\n{url}")

@bot.command()
async def doxxme(ctx):
    url = await create_tracking_link(ctx.author)
    await ctx.send(f"📨 Dein Link:\n{url}")

@bot.command()
async def history(ctx, user: discord.Member = None, limit: int = 10):
    rows = await get_history(str(user.id) if user else None, limit)
    if not rows:
        await ctx.send("📭 Keine Klicks.")
        return
    lines = [f"**{r['timestamp'][:16]}** — {r['ip']} ({r.get('country','–')})" for r in rows[:limit]]
    embed = discord.Embed(title=f"📜 Letzte {len(rows)} Klicks", description="\n".join(lines), color=0xFFA500)
    await ctx.send(embed=embed)

@bot.command()
async def stats(ctx):
    s = await get_stats()
    embed = discord.Embed(title="📊 Bot-Statistiken", color=0x00ff88)
    embed.add_field(name="Klicks gesamt", value=str(s["total"]))
    embed.add_field(name="Unique Users", value=str(s["users"]))
    embed.add_field(name="Unique IPs", value=str(s["unique_ips"]))
    await ctx.send(embed=embed)

@bot.command()
async def recent(ctx):
    rows = await get_history(None, 10)
    if not rows:
        await ctx.send("📭 Keine Klicks.")
        return
    lines = [f"`{r['timestamp'][:16]}` **{r.get('discord_name','?')}** — {r['ip']}"
             for r in rows[:10]]
    await ctx.send("**Letzte 10 Klicks:**\n" + "\n".join(lines))

@bot.command()
async def clear(ctx, user: discord.Member):
    if not ctx.author.guild_permissions.admin:
        await ctx.send("❌ Nur Admins.")
        return
    await clear_user(str(user.id))
    await ctx.send(f"🗑️ Logs von {user.mention} gelöscht.")

@bot.command()
async def helpme(ctx):
    embed = discord.Embed(title="📖 Doxx-Bot", color=0x5865F2)
    embed.add_field(name="!doxx @user", value="Link senden", inline=False)
    embed.add_field(name="!doxxme", value="Selbst-Link", inline=False)
    embed.add_field(name="!history [@user]", value="Letzte Klicks", inline=False)
    embed.add_field(name="!recent", value="Letzte 10 global", inline=False)
    embed.add_field(name="!stats", value="Statistiken", inline=False)
    embed.add_field(name="!clear @user", value="Logs löschen (Admin)", inline=False)
    embed.add_field(name="!ping / !uptime", value="Bot-Info", inline=False)
    embed.add_field(name="Slash", value="/doxx /doxxme /history /stats /ping", inline=False)
    await ctx.send(embed=embed)

@bot.tree.command(name="doxx", description="Tracking-Link an User")
async def slash_doxx(interaction: discord.Interaction, user: discord.Member):
    await interaction.response.defer()
    url = await create_tracking_link(user)
    await interaction.followup.send(f"📨 Link an {user.mention}:\n{url}")

@bot.tree.command(name="doxxme", description="Tracking-Link für dich")
async def slash_doxxme(interaction: discord.Interaction):
    await interaction.response.defer()
    url = await create_tracking_link(interaction.user)
    await interaction.followup.send(f"📨 Dein Link:\n{url}")

@bot.tree.command(name="history", description="Zeigt letzte Klicks")
async def slash_history(interaction: discord.Interaction, user: discord.Member = None):
    await interaction.response.defer()
    rows = await get_history(str(user.id) if user else None, 10)
    if not rows:
        await interaction.followup.send("📭 Keine Klicks.")
        return
    lines = [f"**{r['timestamp'][:16]}** — {r['ip']}" for r in rows[:10]]
    embed = discord.Embed(title=f"📜 Letzte {len(rows)} Klicks", description="\n".join(lines), color=0xFFA500)
    await interaction.followup.send(embed=embed)

@bot.tree.command(name="stats", description="Bot-Statistiken")
async def slash_stats(interaction: discord.Interaction):
    s = await get_stats()
    embed = discord.Embed(title="📊 Statistiken", color=0x00ff88)
    embed.add_field(name="Klicks", value=str(s["total"]))
    embed.add_field(name="User", value=str(s["users"]))
    embed.add_field(name="Unique IPs", value=str(s["unique_ips"]))
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ping", description="Bot-Latenz")
async def slash_ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"🏓 Pong! `{round(bot.latency*1000)}ms`")

bot.run(BOT_TOKEN)
