import aiohttp
from aiohttp import web
import json, os, time
import asyncio
from datetime import datetime, timezone
from db import init_db, save_click, get_history, get_stats, export_all

WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "DEIN_WEBHOOK")

# Deduplizierung: IP -> letzter Zeitstempel (60 Sekunden)
_last_log = {}
_last_log_lock = asyncio.Lock()
PUBLIC_URL  = os.environ.get("PUBLIC_URL", "http://localhost:8080")

async def send_webhook(data: dict):
    async with aiohttp.ClientSession() as s:
        embed = {"title": "🎯 Neuer Klick geloggt", "color": 0x00ff88,
                 "timestamp": datetime.now(timezone.utc).isoformat(),
                 "fields": []}
        for k, v in list(data.items())[:25]:
            embed["fields"].append({"name": str(k)[:256],
                "value": f"```{str(v)[:1000]}```" if v else "`–`",
                "inline": False})
        try:
            async with s.post(WEBHOOK_URL, json={"embeds": [embed]}) as resp:
                print(f"[SRV] ✅ Webhook-Status: {resp.status}", flush=True)
                if resp.status != 204:
                    txt = await resp.text()
                    print(f"[SRV] ⚠️ Webhook-Response: {txt[:500]}", flush=True)
        except Exception as e:
            print(f"[SRV] ❌ Webhook-Fehler: {e}", flush=True)

async def geo_lookup(ip: str):
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(
                f"http://ip-api.com/json/{ip}?fields=status,country,city,regionName,isp,org,as,proxy,hosting",
                timeout=aiohttp.ClientTimeout(total=5)) as r:
                g = await r.json()
                if g.get("status") == "success":
                    return {
                        "Land": g.get("country","–"), "Stadt": g.get("city","–"),
                        "Region": g.get("regionName","–"), "ISP": g.get("isp","–"),
                        "ASN": g.get("as","–"),
                        "VPN/Proxy": "✅ Ja" if g.get("proxy") else "❌ Nein",
                        "Hosting": "✅ Ja" if g.get("hosting") else "❌ Nein"}
    except Exception as e:
        print("Geo-Fehler:", e, flush=True)
    return {}

async def index(request):
    try:
        with open("templates/index.html","r",encoding="utf-8") as f:
            return web.Response(text=f.read(), content_type="text/html")
    except Exception as e:
        return web.Response(text=f"index.html fehlt: {e}", status=500)

async def log(request):
    client_ip = request.headers.get("X-Forwarded-For", request.remote)
    if "," in client_ip: client_ip = client_ip.split(",")[0].strip()
    ipv4 = ipv6 = None
    if ":" in client_ip: ipv6 = client_ip
    else: ipv4 = client_ip

    try: body = await request.json()
    except Exception: body = {}

    geo = await geo_lookup(client_ip)
    data = {
        "Discord Name": body.get("discordName","Unbekannt"),
        "Discord ID":   body.get("discordId","Unbekannt"),
        "IPv4": ipv4 or "–", "IPv6": ipv6 or "–", "Remote IP": client_ip,
        **geo,
        "UTC-Offset": body.get("utcOffset","–"), "Zeitzone": body.get("timezone","–"),
        "Sprache": body.get("language","–"), "Plattform": body.get("platform","–"),
        "Screen": body.get("screen","–"), "Pixel-Ratio": body.get("pixelRatio","–"),
        "CPU-Cores": body.get("cpuCores","–"), "RAM": body.get("ram","–"),
        "User-Agent": request.headers.get("User-Agent","–"),
        "Batterie": body.get("battery","–"), "GPU": body.get("gpu","–"),
        "WebRTC IPv4": body.get("webrtcIPv4","–"),
        "WebRTC IPv6": body.get("webrtcIPv6","–"),
        "DNT": body.get("dnt","–"), "Online": body.get("online","–"),
        "Conn-Type": body.get("connType","–"),
        "Referer": request.headers.get("Referer","–"),
        "Zeit": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    print("⚡ Log:", json.dumps(data, indent=2, ensure_ascii=False), flush=True)
    await save_click(data)
    # Deduplizierung: gleiche IP innerhalb 60 Sekunden → skip
    try:
        client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
        async with _last_log_lock:
            now_ts = time.time()
            last_ts = _last_log.get(client_ip, 0)
            if now_ts - last_ts < 60:
                print(f"[SRV] 🔁 Duplikat von {client_ip} (letzter vor {now_ts - last_ts:.1f}s) - Webhook übersprungen", flush=True)
                return web.json_response({"ok": True, "duplicate": True})
            _last_log[client_ip] = now_ts
    except Exception as e:
        print(f"[SRV] ⚠️ Dedup-Fehler: {e}", flush=True)

    await send_webhook(data)
    return web.json_response({"ok": True})

async def api_history(request):
    discord_id = request.query.get("id")
    limit = int(request.query.get("limit","20"))
    return web.json_response({"items": await get_history(discord_id, limit)})

async def api_stats(request):
    return web.json_response(await get_stats())

async def api_export(request):
    rows = await export_all()
    return web.json_response({"count": len(rows), "items": rows})

async def debug(request):
    return web.json_response({
        "BOT_TOKEN_set": bool(os.environ.get("BOT_TOKEN")),
        "WEBHOOK_URL_set": bool(os.environ.get("WEBHOOK_URL")),
        "PUBLIC_URL": os.environ.get("PUBLIC_URL","MISSING"),
    })

async def on_startup(app):
    await init_db()
    print("💾 DB initialisiert", flush=True)

app = web.Application()
app.router.add_get("/", index)
app.router.add_post("/log", log)
app.router.add_get("/api/history", api_history)
app.router.add_get("/api/stats", api_stats)
app.router.add_get("/api/export", api_export)
app.router.add_get("/debug", debug)
app.on_startup.append(on_startup)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"🚀 Server läuft auf Port {port}", flush=True)
    web.run_app(app, host="0.0.0.0", port=port)