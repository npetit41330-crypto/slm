import asyncio

import discord
from deep_translator import GoogleTranslator
from discord.ext import commands

from utils.helpers import UserError, embed, log

LANGUAGES = {
    "fr": "français", "en": "anglais", "es": "espagnol", "de": "allemand", "it": "italien",
    "pt": "portugais", "ru": "russe", "ja": "japonais", "ko": "coréen", "zh-CN": "chinois",
    "ar": "arabe", "nl": "néerlandais", "pl": "polonais", "tr": "turc", "sv": "suédois",
    "no": "norvégien", "fi": "finnois", "da": "danois", "cs": "tchèque", "ro": "roumain",
    "hu": "hongrois", "el": "grec", "th": "thaï", "vi": "vietnamien", "id": "indonésien",
    "hi": "hindi", "uk": "ukrainien",
}
# « EN », « zh-cn » ou « anglais » : tout est accepté, quelle que soit la casse.
LOOKUP = {**{code.lower(): code for code in LANGUAGES}, **{name: code for code, name in LANGUAGES.items()}}


async def suggest(ctx: discord.AutocompleteContext):
    typed = ctx.value.lower()
    return [discord.OptionChoice(f"{name} ({code})", code) for code, name in LANGUAGES.items()
            if typed in code.lower() or typed in name][:25]


class Translate(commands.Cog, name="🌐 Traduction"):
    @commands.slash_command(name="translate", description="Traduire un texte dans une autre langue")
    async def translate(self, ctx,
                        langue: discord.Option(str, description="Langue de destination", autocomplete=suggest),
                        texte: discord.Option(str, description="Le texte à traduire", max_length=1000)):
        code = LOOKUP.get(langue.strip().lower())
        if code is None:
            raise UserError("Langue inconnue. Utilise `/languages` pour voir la liste.")
        await ctx.defer(ephemeral=True)
        try:  # la bibliothèque est bloquante : on la sort de la boucle du bot
            translated = await asyncio.to_thread(GoogleTranslator(source="auto", target=code).translate, texte)
        except Exception:
            log.exception("Traduction échouée")
            raise UserError("Le service de traduction ne répond pas, réessaie dans un instant.")
        message = embed("🌐 Traduction")
        message.add_field(name="📝 Texte original", value=texte, inline=False)
        message.add_field(name=f"✅ Traduction ({LANGUAGES[code]})", value=(translated or "—")[:1024], inline=False)
        await ctx.respond(embed=message)

    @commands.slash_command(name="languages", description="Afficher les langues disponibles")
    async def languages(self, ctx):
        lines = [f"`{code}` {name.capitalize()}" for code, name in LANGUAGES.items()]
        await ctx.respond(embed=embed("🌐 Langues disponibles", "\n".join(lines)), ephemeral=True)


def setup(bot):
    bot.add_cog(Translate())
