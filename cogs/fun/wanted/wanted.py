import asyncio
import io

import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont

from utils.helpers import embed

PAPER = (245, 222, 179)


def font(size):
    for name in ("arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)  # toujours disponible, taille réglable


def centered(draw, y, text, size, fill, max_width=520):
    """Écrit `text` au centre ; réduit la police si le texte est trop large."""
    while True:
        f = font(size)
        left, _, right, _ = draw.textbbox((0, 0), text, font=f)
        if right - left <= max_width or size <= 16:
            break
        size -= 4
    draw.text(((600 - (right - left)) // 2 - left, y), text, fill=fill, font=f)


def build_poster(avatar_bytes, name):
    """Dessin avec Pillow (bloquant) : à lancer dans un thread."""
    poster = Image.new("RGB", (600, 800), PAPER)
    draw = ImageDraw.Draw(poster)
    draw.rectangle([20, 20, 580, 780], outline="black", width=5)
    avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((350, 350), Image.Resampling.LANCZOS)
    poster.paste(avatar, (125, 200), avatar)
    centered(draw, 80, "WANTED", 80, "black")
    centered(draw, 580, name.upper(), 40, "black")
    centered(draw, 660, "REWARD: 100,000$", 35, "red")
    out = io.BytesIO()
    poster.save(out, format="PNG")
    out.seek(0)
    return out


class Wanted(commands.Cog, name="🎭 Fun"):
    @commands.slash_command(name="wanted", description="Créer un poster Wanted avec l'avatar d'un membre")
    async def wanted(self, ctx, user: discord.Option(discord.Member, description="Le membre à rechercher",
                                                      required=False)):
        user = user or ctx.author
        await ctx.defer()
        avatar = await user.display_avatar.replace(size=512, format="png").read()
        image = await asyncio.to_thread(build_poster, avatar, user.display_name)
        filename = f"wanted_{user.id}.png"
        message = embed("🔫 WANTED 🔫", f"**{user.mention}** est recherché(e) !", discord.Color.red())
        message.set_image(url=f"attachment://{filename}")
        message.set_footer(text=f"Demandé par {ctx.author.display_name}")
        await ctx.respond(embed=message, file=discord.File(image, filename=filename))


def setup(bot):
    bot.add_cog(Wanted())
