"""Musique (YouTube via yt-dlp). Prérequis : FFmpeg, Deno (voir LISEZMOI.md)."""
import asyncio
import os
import re
import shutil
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import discord
import yt_dlp
from discord.ext import commands

from utils.helpers import UserError, embed, log, ts

FFMPEG = os.getenv("FFMPEG_PATH") or "ffmpeg"
FFMPEG_OPTIONS = {"before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
                  "options": "-vn"}
YDL_OPTIONS = {"format": "bestaudio/best", "noplaylist": True, "quiet": True, "no_warnings": True,
               "default_search": "ytsearch1"}
MAX_QUEUE = 50


def fmt_duration(seconds):
    if not seconds:
        return "?:??"
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


@dataclass
class Track:
    url: str  # shortcut: lien de flux qui expire au bout de ~6 h ; une file qui attend plus longtemps échouera
    title: str
    duration: int | None
    page: str
    thumbnail: str | None
    requester: str

    @property
    def label(self):
        title = discord.utils.escape_markdown(re.sub(r"[\x00-\x1f\x7f-\x9f]", "", self.title))[:100]
        title = title.replace("[", "(").replace("]", ")")  # un crochet casserait le lien
        return f"[{title}]({self.page})" if self.page.startswith("http") else title


def extract(query, requester):
    """Appel yt-dlp bloquant : à lancer dans un thread. Une URL ou un titre à chercher."""
    with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
        info = ydl.extract_info(query, download=False)
    if info and "entries" in info:  # résultat de recherche
        info = next(iter(info["entries"] or []), None)
    if not info or not info.get("url"):
        raise UserError("Je n'ai rien trouvé pour cette recherche.")
    return Track(info["url"], info.get("title") or "Sans titre", info.get("duration"),
                 info.get("webpage_url") or "", info.get("thumbnail"), requester)


class GuildState:
    def __init__(self, guild_id, text_channel):
        self.guild_id = guild_id
        self.text_channel = text_channel
        self.queue = deque()
        self.current = None
        self.volume = 1.0
        self.started = None  # début du morceau, décalé à chaque pause
        self.paused_at = None
        self.message = None  # panneau de contrôle
        self.view = None
        self.lock = asyncio.Lock()


class Player(discord.ui.View):
    def __init__(self, cog, guild_id):
        super().__init__(timeout=None)
        self.cog, self.guild_id = cog, guild_id

    async def interaction_check(self, interaction):
        voice = interaction.guild.voice_client
        member_voice = interaction.user.voice
        if voice and member_voice and member_voice.channel == voice.channel:
            return True
        await interaction.response.send_message(embed=embed(description="❌ Rejoins le salon vocal du bot pour l'utiliser."), ephemeral=True)
        return False

    @property
    def state(self):
        return self.cog.states.get(self.guild_id)

    async def on_error(self, error, item, interaction):
        log.error("Erreur du lecteur", exc_info=error)
        await interaction.respond(embed=embed(description="❌ Une erreur est survenue."), ephemeral=True)

    async def done(self, interaction):
        """Met à jour le panneau puis acquitte le clic."""
        await self.cog.refresh(self.state)
        if not interaction.response.is_done():
            await interaction.response.defer()

    @discord.ui.button(emoji="⏯️", style=discord.ButtonStyle.primary)
    async def pause(self, button, interaction):
        self.cog.toggle_pause(interaction.guild)
        await self.done(interaction)

    @discord.ui.button(emoji="⏭️", style=discord.ButtonStyle.secondary)
    async def skip(self, button, interaction):
        self.cog.skip(interaction.guild)
        await interaction.response.defer()

    @discord.ui.button(emoji="⏹️", style=discord.ButtonStyle.danger)
    async def stop_button(self, button, interaction):
        await interaction.response.defer()
        await self.cog.end_session(interaction.guild)

    @discord.ui.button(emoji="🔉", style=discord.ButtonStyle.secondary)
    async def volume_down(self, button, interaction):
        self.cog.change_volume(interaction.guild, -0.1)
        await self.done(interaction)

    @discord.ui.button(emoji="🔊", style=discord.ButtonStyle.secondary)
    async def volume_up(self, button, interaction):
        self.cog.change_volume(interaction.guild, +0.1)
        await self.done(interaction)

    @discord.ui.button(label="File", emoji="📋", style=discord.ButtonStyle.primary)
    async def show_queue(self, button, interaction):
        await interaction.response.send_message(embed=self.cog.queue_embed(self.state), ephemeral=True)


class Music(commands.Cog, name="🎵 Musique"):
    def __init__(self, bot):
        self.bot = bot
        self.states = {}
        if not shutil.which(FFMPEG):
            log.warning("FFmpeg introuvable (%s) : la musique ne fonctionnera pas. Voir LISEZMOI.md.", FFMPEG)

    # ------------------------------------------------------------ affichage
    def panel_embed(self, state):
        track = state.current
        if track is None:
            return embed("🎵 Musique", "Plus rien à jouer. Utilise `/play` pour relancer.", discord.Color.dark_grey())
        if state.paused_at:
            status = "⏸️ En pause"
        elif track.duration:
            status = f"▶️ Se termine {ts(state.started + timedelta(seconds=track.duration))}"
        else:
            status = "▶️ En cours"
        message = embed("🎵 En lecture", f"**{track.label}**\n{status} · `{fmt_duration(track.duration)}`",
                        discord.Color.blurple())
        if track.thumbnail:
            message.set_thumbnail(url=track.thumbnail)
        message.set_footer(text=f"Demandé par {track.requester} · 🔊 {int(state.volume * 100)}% · "
                                f"{len(state.queue)} en attente")
        return message

    def queue_embed(self, state):
        if state is None or (state.current is None and not state.queue):
            return embed("📋 File d'attente", "La file est vide.")
        lines = [f"`{i}.` {t.label} — `{fmt_duration(t.duration)}`" for i, t in enumerate(list(state.queue)[:10], 1)]
        if len(state.queue) > 10:
            lines.append(f"… et {len(state.queue) - 10} autre(s)")
        return embed("📋 File d'attente", "\n".join(lines) or "Aucun titre après celui en cours.")

    async def refresh(self, state):
        """Met à jour (ou recrée) le panneau ; le supprime quand il n'y a plus rien à jouer."""
        if state is None:
            return
        playing = state.current is not None
        view = state.view if playing else None
        try:
            if state.message is None and playing:
                state.message = await state.text_channel.send(embed=self.panel_embed(state), view=view)
            elif state.message is not None:
                await state.message.edit(embed=self.panel_embed(state), view=view)
        except discord.HTTPException:
            state.message = None  # message supprimé : le prochain refresh en recrée un
        if not playing:
            state.message = None

    # ------------------------------------------------------------ lecture
    def begin(self, vc, state):
        source = discord.PCMVolumeTransformer(
            discord.FFmpegPCMAudio(state.current.url, executable=FFMPEG, **FFMPEG_OPTIONS), state.volume)
        state.started, state.paused_at = datetime.now(timezone.utc), None
        vc.play(source, after=lambda error: asyncio.run_coroutine_threadsafe(
            self.finished(state.guild_id, error), self.bot.loop))

    async def finished(self, guild_id, error):
        if error:
            log.warning("Erreur de lecture : %s", error)
        guild = self.bot.get_guild(guild_id)
        if guild:
            await self.play_next(guild)

    async def play_next(self, guild):
        state, vc = self.states.get(guild.id), guild.voice_client
        if state is None or vc is None or vc.is_playing() or vc.is_paused():
            return
        state.current = state.queue.popleft() if state.queue else None
        if state.current:
            try:
                self.begin(vc, state)
            except discord.ClientException as error:  # FFmpeg introuvable, par exemple
                log.error("Lecture impossible : %s", error)
                state.current = None
                state.queue.clear()
                await state.text_channel.send(embed=embed(description="❌ Lecture impossible : FFmpeg est introuvable (voir `FFMPEG_PATH`)."))
        await self.refresh(state)

    def toggle_pause(self, guild):
        state, vc = self.states.get(guild.id), guild.voice_client
        if state is None or state.current is None:
            return
        now = datetime.now(timezone.utc)
        if vc.is_paused():
            vc.resume()
            state.started += now - state.paused_at
            state.paused_at = None
        elif vc.is_playing():
            vc.pause()
            state.paused_at = now

    def skip(self, guild):
        vc = guild.voice_client
        if vc and (vc.is_playing() or vc.is_paused()):
            vc.stop()  # déclenche `finished`, qui lance le titre suivant

    def change_volume(self, guild, delta):
        state, vc = self.states.get(guild.id), guild.voice_client
        if state is None:
            return
        state.volume = round(min(2.0, max(0.0, state.volume + delta)), 1)
        if vc and vc.source:
            vc.source.volume = state.volume

    async def end_session(self, guild):
        state = self.states.pop(guild.id, None)
        vc = guild.voice_client
        if state:
            state.queue.clear()
            state.current = None
            if state.view:
                state.view.stop()
            await self.refresh(state)
        if vc:
            vc.stop()
            await vc.disconnect()

    # ------------------------------------------------------------ commandes
    @commands.slash_command(name="play", description="Joue une musique (URL ou titre)")
    async def play(self, ctx, query: discord.Option(str, description="Lien YouTube ou titre", max_length=200)):
        voice = ctx.author.voice
        if voice is None or voice.channel is None:
            raise UserError("Rejoins d'abord un salon vocal.")
        await ctx.defer()
        track = await asyncio.to_thread(extract, query, ctx.author.display_name)
        async with self.states.setdefault(ctx.guild.id, GuildState(ctx.guild.id, ctx.channel)).lock:
            state = self.states[ctx.guild.id]
            vc = ctx.guild.voice_client
            if vc is None:
                vc = await voice.channel.connect()
            elif vc.channel != voice.channel:
                if state.current:
                    raise UserError("Je joue déjà dans un autre salon vocal.")
                await vc.move_to(voice.channel)
            if len(state.queue) >= MAX_QUEUE:
                raise UserError(f"La file est pleine ({MAX_QUEUE} titres).")
            state.text_channel = ctx.channel
            state.queue.append(track)
            if state.view is None:
                state.view = Player(self, ctx.guild.id)
            position = len(state.queue) + (1 if state.current else 0) - 1
            await self.play_next(ctx.guild)
        if position:
            await ctx.respond(f"✅ {track.label} ajouté à la file (position {position}).")
        else:
            await ctx.respond(f"▶️ {track.label}")

    @commands.slash_command(name="skip", description="Passe au titre suivant")
    async def skip_command(self, ctx):
        self.require_session(ctx)
        self.skip(ctx.guild)
        await ctx.respond("⏭️ Titre passé.")

    @commands.slash_command(name="stop", description="Arrête la musique et quitte le salon vocal")
    async def stop_command(self, ctx):
        self.require_session(ctx)
        await self.end_session(ctx.guild)
        await ctx.respond("⏹️ Musique arrêtée.")

    @commands.slash_command(name="queue", description="Affiche la file d'attente")
    async def queue_command(self, ctx):
        await ctx.respond(embed=self.queue_embed(self.states.get(ctx.guild.id)), ephemeral=True)

    def require_session(self, ctx):
        voice = ctx.guild.voice_client
        if voice is None or ctx.author.voice is None or ctx.author.voice.channel != voice.channel:
            raise UserError("Tu dois être dans le même salon vocal que moi.")

    # ------------------------------------------------------------ événements
    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        guild = member.guild
        if member.id == self.bot.user.id:
            if after.channel is None:  # déconnecté de force : on oublie la session
                self.states.pop(guild.id, None)
            return
        vc = guild.voice_client
        if vc and before.channel == vc.channel and all(m.bot for m in vc.channel.members):
            await self.end_session(guild)  # plus personne : on quitte


def setup(bot):
    bot.add_cog(Music(bot))
