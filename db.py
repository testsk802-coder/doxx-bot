import aiosqlite
from datetime import datetime

DB_PATH = "doxx.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS clicks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_id TEXT, discord_name TEXT,
                ip TEXT, ipv4 TEXT, ipv6 TEXT,
                country TEXT, city TEXT, isp TEXT, asn TEXT,
                proxy INTEGER, hosting INTEGER,
                timezone TEXT, utc_offset TEXT, language TEXT,
                platform TEXT, screen TEXT, pixel_ratio TEXT,
                cpu_cores TEXT, ram TEXT, gpu TEXT, battery TEXT,
                webrtc_v4 TEXT, webrtc_v6 TEXT,
                user_agent TEXT, timestamp TEXT
            )
        """)
        await db.commit()

async def save_click(data: dict):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO clicks (
                discord_id, discord_name, ip, ipv4, ipv6,
                country, city, isp, asn, proxy, hosting,
                timezone, utc_offset, language, platform, screen,
                pixel_ratio, cpu_cores, ram, gpu, battery,
                webrtc_v4, webrtc_v6, user_agent, timestamp
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            data.get("Discord ID"), data.get("Discord Name"),
            data.get("Remote IP"), data.get("IPv4"), data.get("IPv6"),
            data.get("Land"), data.get("Stadt"), data.get("ISP"),
            data.get("ASN"),
            1 if "Ja" in str(data.get("VPN/Proxy")) else 0,
            1 if "Ja" in str(data.get("Hosting")) else 0,
            data.get("Zeitzone"), data.get("UTC-Offset"), data.get("Sprache"),
            data.get("Plattform"), data.get("Screen"), data.get("Pixel-Ratio"),
            data.get("CPU-Cores"), data.get("RAM"), data.get("GPU"),
            data.get("Batterie"), data.get("WebRTC IPv4"), data.get("WebRTC IPv6"),
            data.get("User-Agent"), data.get("Zeit") or datetime.utcnow().isoformat()
        ))
        await db.commit()

async def get_history(discord_id: str = None, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if discord_id:
            cur = await db.execute(
                "SELECT * FROM clicks WHERE discord_id=? ORDER BY id DESC LIMIT ?",
                (discord_id, limit))
        else:
            cur = await db.execute(
                "SELECT * FROM clicks ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in await cur.fetchall()]

async def get_stats():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM clicks")
        total = (await cur.fetchone())[0]
        cur = await db.execute("SELECT COUNT(DISTINCT discord_id) FROM clicks")
        users = (await cur.fetchone())[0]
        cur = await db.execute("SELECT COUNT(DISTINCT ip) FROM clicks")
        ips = (await cur.fetchone())[0]
        return {"total": total, "users": users, "unique_ips": ips}

async def clear_user(discord_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM clicks WHERE discord_id=?", (discord_id,))
        await db.commit()

async def export_all():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM clicks ORDER BY id DESC")
        return [dict(r) for r in await cur.fetchall()]
