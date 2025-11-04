# bot.py
import os
from dotenv import load_dotenv
import discord
from discord.ext import commands
import yt_dlp
from collections import deque

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# 播放佇列
music_queue = deque()

# 最新 YouTube 播放策略（避開 SABR）
ydl_opts = {
    "format": "bestaudio[ext=m4a]/bestaudio/best",
    "quiet": True,
    "noplaylist": True,
    "extractor_args": {
        "youtube": {
            "player_client": ["android", "web"]
        }
    }
}

ffmpeg_opts = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options": "-vn"
}


@bot.event
async def on_ready():
    print(f"✅ Bot 已上線：{bot.user}")


def play_next(ctx):
    """ 播放佇列下一首 """
    if len(music_queue) > 0:
        url, title = music_queue.popleft()
        voice = ctx.voice_client
        source = discord.FFmpegPCMAudio(url, **ffmpeg_opts)
        voice.play(source, after=lambda e: play_next(ctx))
        bot.loop.create_task(ctx.send(f"▶ 正在播放：{title}"))
    else:
        bot.loop.create_task(ctx.send("📭 播放結束（佇列空）"))


@bot.command()
async def join(ctx):
    if ctx.author.voice:
        await ctx.author.voice.channel.connect()
        await ctx.send("🎧 已加入語音頻道")
    else:
        await ctx.send("⚠️ 請先加入語音")


@bot.command()
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()
        music_queue.clear()
        await ctx.send("👋 已離開並清空佇列")


@bot.command()
async def play(ctx, url: str):
    if not ctx.author.voice:
        await ctx.send("⚠️ 請先加入語音")
        return

    if not ctx.voice_client:
        await ctx.invoke(bot.get_command("join"))

    voice = ctx.voice_client

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            audio_url = info["url"]
            title = info.get("title", "未知音樂")

        # 若正在播放 → 加入佇列
        if voice.is_playing():
            music_queue.append((audio_url, title))
            await ctx.send(f"➕ 加入佇列：{title}")
        else:
            source = discord.FFmpegPCMAudio(audio_url, **ffmpeg_opts)
            voice.play(source, after=lambda e: play_next(ctx))
            await ctx.send(f"🎵 正在播放：{title}")

    except Exception as e:
        await ctx.send(f"❌ 無法播放：{e}")


@bot.command()
async def skip(ctx):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.stop()
        await ctx.send("⏭ 已跳過")
    else:
        await ctx.send("⚠️ 目前沒有播放")


@bot.command()
async def queue(ctx):
    if len(music_queue) == 0:
        await ctx.send("📭 佇列是空的")
    else:
        msg = "📚 播放佇列：\n"
        for i, item in enumerate(music_queue, start=1):
            msg += f"{i}. {item[1]}\n"
        await ctx.send(msg)


@bot.command()
async def stop(ctx):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.stop()
        music_queue.clear()
        await ctx.send("⏹ 已停止並清空佇列")
    else:
        await ctx.send("⚠️ 沒有在播放")


bot.run(TOKEN)
