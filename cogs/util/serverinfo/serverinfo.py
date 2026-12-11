from discord.ext import commands

from utils.helpers import embed, ts


class Serverinfo(commands.Cog):
    @commands.command(aliases=["si", "guildinfo"])
    async def serverinfo(self, ctx):
        """Infos sur le serveur"""
        guild = ctx.guild
        message = embed(f"🏠 {guild.name}")
        if guild.icon:
            message.set_thumbnail(url=guild.icon.url)
        message.add_field(name="Propriétaire", value=f"<@{guild.owner_id}>")
        message.add_field(name="Membres", value=str(guild.member_count))
        message.add_field(name="Créé", value=ts(guild.created_at))
        message.add_field(name="Salons", value=f"{len(guild.text_channels)} textuels • {len(guild.voice_channels)} vocaux")
        message.add_field(name="Rôles", value=str(len(guild.roles) - 1))
        message.set_footer(text=f"ID : {guild.id}")
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Serverinfo())
