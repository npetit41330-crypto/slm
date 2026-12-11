import discord
from discord.ext import commands

from utils import database
from utils.config import SHOP_ITEMS
from utils.helpers import OwnedView, active_until, embed, ts
from utils.shop import label, use_item


class Inventory(commands.Cog):
    @commands.command(aliases=["inv"])
    async def inventory(self, ctx, membre: discord.Member = None):
        """Voir un inventaire et utiliser ses objets"""
        user = membre or ctx.author
        with database.account(ctx.guild.id, user.id) as acc:
            pass
        inventory = acc["inventory"]
        owned = [k for k in SHOP_ITEMS if inventory.get(k)]
        permanent = [k for k in owned if SHOP_ITEMS[k]["type"] == "permanent"]
        consumable = [k for k in owned if SHOP_ITEMS[k]["type"] == "consumable"]
        message = embed(f"🎒 Inventaire de {user.display_name}")
        message.set_thumbnail(url=user.display_avatar.url)
        if permanent:
            message.add_field(name="🔧 Permanents", inline=False,
                              value="\n".join(f"{SHOP_ITEMS[k]['emoji']} {label(k)}" for k in permanent))
        if consumable:
            message.add_field(name="⚡ Consommables", inline=False, value="\n".join(
                f"{SHOP_ITEMS[k]['emoji']} {label(k)} x{len(inventory[k])}" for k in consumable))
        effects = [(k, active_until(inventory, i.get("effect"))) for k, i in SHOP_ITEMS.items() if i.get("effect")]
        running = [f"{SHOP_ITEMS[k]['emoji']} {label(k)} : fin {ts(end)}" for k, end in effects if end]
        if running:
            message.add_field(name="✨ Effets actifs", value="\n".join(running), inline=False)
        if acc["pets"]:
            message.add_field(name="🐾 Pets", value=f"{len(acc['pets'])} (`&mypets`)", inline=False)
        if not message.fields:
            message.description = "Inventaire vide. Visite `&shop`."

        if user != ctx.author or not consumable:
            return await ctx.send(embed=message)
        view = OwnedView(ctx.author.id)
        select = discord.ui.Select(placeholder="⚡ Utiliser...", options=[
            discord.SelectOption(label=label(k), value=k, emoji=SHOP_ITEMS[k]["emoji"],
                                 description=SHOP_ITEMS[k]["description"]) for k in consumable])

        async def use_selected(interaction):
            with database.account(ctx.guild.id, ctx.author.id) as account:
                text = use_item(account, select.values[0])
            await interaction.response.send_message(embed=embed(description=text), ephemeral=True)

        select.callback = use_selected
        view.add_item(select)
        await ctx.send(embed=message, view=view)


def setup(bot):
    bot.add_cog(Inventory())
