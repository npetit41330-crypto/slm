import random

import discord
from discord.ext import commands

from utils import settings
from utils.games import place_bet, settle
from utils.helpers import OwnedView, embed

CARDS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]


def hand_value(hand):
    value = sum(11 if c == "A" else 10 if c in "JQK" else int(c) for c in hand)
    aces = hand.count("A")
    while value > 21 and aces:
        value -= 10
        aces -= 1
    return value


def show(hand):
    return f"**{' '.join(hand)}** = **{hand_value(hand)}**"


class BlackjackView(OwnedView):
    def __init__(self, guild_id, owner_id, m, bet, info):
        super().__init__(owner_id, timeout=60)
        self.guild_id, self.m, self.bet, self.info = guild_id, m, bet, info
        self.deck = CARDS * 4
        random.shuffle(self.deck)
        self.player = [self.deck.pop(), self.deck.pop()]
        self.dealer = [self.deck.pop(), self.deck.pop()]

    def table(self):
        message = embed("🃏 Blackjack", f"Ta main : {show(self.player)}\nCroupier : **{self.dealer[0]}** ?")
        message.set_footer(text=f"Mise : {self.m(self.bet)} • {self.info}")
        return message

    def finish(self):
        self.done = True
        self.stop()
        mine = hand_value(self.player)
        if mine <= 21:
            while hand_value(self.dealer) < 17:
                self.dealer.append(self.deck.pop())
        theirs = hand_value(self.dealer)
        if mine > 21 or (theirs <= 21 and theirs > mine):
            won = 0
        elif mine == theirs:
            won = self.bet
        else:
            won = self.bet * 2
        text = f"Ta main : {show(self.player)}\nCroupier : {show(self.dealer)}"
        return settle(self.guild_id, self.owner_id, self.m, self.bet, won, "🃏 Blackjack", text, self.info)

    @discord.ui.button(label="Tirer", style=discord.ButtonStyle.primary, emoji="🎴")
    async def hit(self, button, interaction):
        if self.done:
            return await interaction.response.defer()
        self.player.append(self.deck.pop())
        if hand_value(self.player) >= 21:
            return await interaction.response.edit_message(embed=self.finish(), view=None)
        await interaction.response.edit_message(embed=self.table())

    @discord.ui.button(label="Rester", style=discord.ButtonStyle.success, emoji="✋")
    async def stand(self, button, interaction):
        if self.done:
            return await interaction.response.defer()
        await interaction.response.edit_message(embed=self.finish(), view=None)

    async def on_timeout(self):
        # Pas de réponse = « Rester » : la mise n'est jamais perdue sans jouer la main.
        if not self.done:
            message = self.finish()
            if self.message:
                await self.message.edit(embed=message, view=None)


class Blackjack(commands.Cog):
    @commands.command(aliases=["bj"])
    async def blackjack(self, ctx, mise: str):
        """Blackjack (8 par jour)"""
        m = settings.money(ctx.guild.id)
        bet, info = place_bet(ctx.guild.id, ctx.author.id, m, "blackjack", mise, 100)
        view = BlackjackView(ctx.guild.id, ctx.author.id, m, bet, info)
        if hand_value(view.player) == 21:
            view.stop()
            return await ctx.send(embed=settle(ctx.guild.id, ctx.author.id, m, bet, int(bet * 2.5),
                                               "🃏 Blackjack naturel (x2.5)", f"Ta main : {show(view.player)}", info))
        await ctx.send(embed=view.table(), view=view)


def setup(bot):
    bot.add_cog(Blackjack())
