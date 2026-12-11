import discord
from discord.ext import commands

from utils import database
from utils.embeds import EmbedModal
from utils.helpers import OwnedView, UserError, can_embed, embed


class Picker(OwnedView):
    def __init__(self, owner_id, guild, rows):
        super().__init__(owner_id, timeout=180)
        self.guild = guild
        options = []
        for row in rows:
            channel = guild.get_channel(row["channel_id"])
            options.append(discord.SelectOption(label=f"Embed #{row['message_id'] % 100000}",
                                                value=str(row["message_id"]),
                                                description=f"#{channel.name}" if channel else "salon introuvable"))
        select = discord.ui.Select(placeholder="✏️ Choisis l'embed à modifier", options=options)

        async def pick(interaction):
            message_id = int(select.values[0])
            row = next(r for r in rows if r["message_id"] == message_id)
            channel = guild.get_channel(row["channel_id"])
            try:
                if channel is None:
                    raise discord.NotFound(None, "salon supprimé")
                message = await channel.fetch_message(message_id)
            except discord.NotFound:
                with database.tx() as conn:
                    conn.execute("DELETE FROM embeds WHERE message_id = ?", (message_id,))
                raise UserError("Cet embed a été supprimé : je l'ai retiré de ta liste.")
            await interaction.response.send_modal(EmbedModal(channel, message))

        select.callback = pick
        self.add_item(select)


class Myembed(commands.Cog):
    @commands.slash_command(name="myembed", description="Modifier les embeds que tu as créés")
    async def myembed(self, ctx):
        if not can_embed(ctx.author):
            raise UserError("Tu n'as pas le droit de créer des embeds (le créateur du serveur règle ça avec `/setup`).")
        # shortcut: les 25 plus récents seulement (limite d'un menu Discord), paginer au-delà.
        rows = database.query("SELECT * FROM embeds WHERE guild_id = ? AND author_id = ? "
                              "ORDER BY message_id DESC LIMIT 25", ctx.guild.id, ctx.author.id)
        if not rows:
            raise UserError("Tu n'as encore créé aucun embed (`/embed`).")
        await ctx.respond(embed=embed("✏️ Tes embeds", f"{len(rows)} embed(s) modifiable(s), du plus récent au plus "
                                      "ancien. Le formulaire s'ouvre prérempli."),
                          view=Picker(ctx.author.id, ctx.guild, rows), ephemeral=True)


def setup(bot):
    bot.add_cog(Myembed())
