"""Contextes qui envoient TOUT en embed et appliquent la couleur / l'image choisies pour la commande."""
import discord
from discord.ext import commands

from utils import settings
from utils.helpers import ERROR_COLOR, embed


def prepare(content, message, guild, command):
    """Retourne (texte, embed) : un texte seul devient un embed, puis le style du serveur est appliqué."""
    if message is None and content:
        message, content = embed(description=str(content)[:4096]), None
    if message is not None and guild is not None and command is not None:
        style = settings.command(guild.id, command.qualified_name)
        if style["color"] is not None and message.color != ERROR_COLOR:
            message.color = discord.Color(style["color"])
        if style["image"] and not getattr(message.image, "url", None):
            message.set_image(url=style["image"])
    return content, message


def with_embed(kwargs, message):
    if message is not None:
        kwargs["embed"] = message
    return kwargs


class Context(commands.Context):
    async def send(self, content=None, **kwargs):
        content, message = prepare(content, kwargs.pop("embed", None), self.guild, self.command)
        return await super().send(content, **with_embed(kwargs, message))


class AppContext(discord.ApplicationContext):
    async def respond(self, content=None, *args, **kwargs):
        content, message = prepare(content, kwargs.pop("embed", None), self.guild, self.command)
        return await super().respond(content, *args, **with_embed(kwargs, message))


class Bot(commands.Bot):
    async def get_context(self, message, *, cls=Context):
        return await super().get_context(message, cls=cls)

    async def get_application_context(self, interaction, cls=AppContext):
        return await super().get_application_context(interaction, cls)
