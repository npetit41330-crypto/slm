import discord
from discord.ext import commands

from utils import database
from utils.helpers import UserError, embed, is_staff, log, reply_error

OWNER_PERMS = dict(connect=True, view_channel=True, speak=True, manage_channels=True,
                   mute_members=True, move_members=True)


def config(guild_id):
    rows = database.query("SELECT trigger_channel_id, category_id FROM privvoc_config WHERE guild_id = ?", guild_id)
    return rows[0] if rows else None


def owner_of(channel_id):
    rows = database.query("SELECT owner_id FROM privvoc WHERE channel_id = ?", channel_id)
    return rows[0]["owner_id"] if rows else None


def forget(channel_id):
    with database.tx() as conn:
        conn.execute("DELETE FROM privvoc WHERE channel_id = ?", (channel_id,))


def inherited(channel, permission):
    """Valeur d'origine pour @everyone (celle de la catégorie), pour ne pas écraser ses réglages."""
    if channel.category is None:
        return None
    return getattr(channel.category.overwrites_for(channel.guild.default_role), permission)


class RenameModal(discord.ui.Modal):
    def __init__(self, channel):
        super().__init__(discord.ui.InputText(label="Nouveau nom", max_length=50), title="✏️ Renommer le vocal")
        self.channel = channel

    async def callback(self, interaction):
        name = self.children[0].value.strip()
        if not name:
            raise UserError("Le nom ne peut pas être vide.")
        await interaction.response.defer(ephemeral=True)  # renommer peut attendre la limite de Discord
        await self.channel.edit(name=name)
        await interaction.followup.send(embed=embed(description=f"✅ Vocal renommé en **{discord.utils.escape_markdown(name)}**."), ephemeral=True)

    async def on_error(self, error, interaction):
        await reply_error(interaction, error)


class LimitModal(discord.ui.Modal):
    def __init__(self, channel):
        super().__init__(discord.ui.InputText(label="Nombre maximum de personnes", placeholder="0 = illimité (max 99)",
                                              max_length=2), title="👥 Limiter le vocal")
        self.channel = channel

    async def callback(self, interaction):
        text = self.children[0].value.strip()
        if not text.isdigit():
            raise UserError("Entre un nombre entre 0 et 99 (0 = illimité).")
        limit = int(text)
        await interaction.response.defer(ephemeral=True)
        await self.channel.edit(user_limit=limit)
        await interaction.followup.send(embed=embed(description=f"✅ Limite : {limit or 'illimitée'}."), ephemeral=True)

    async def on_error(self, error, interaction):
        await reply_error(interaction, error)


class Panel(discord.ui.View):
    """Panneau de contrôle. Il ne garde aucun état : tout est relu à chaque clic,
    donc il survit aux redémarrages du bot."""

    def __init__(self):
        super().__init__(timeout=None)

    async def interaction_check(self, interaction):
        owner_id = owner_of(interaction.channel_id)
        if owner_id is None:
            await interaction.response.send_message(embed=embed(description="❌ Ce vocal n'est plus géré par le bot."), ephemeral=True)
            return False
        if interaction.user.id == owner_id or is_staff(interaction.user):
            return True
        await interaction.response.send_message(embed=embed(description="❌ Seul le propriétaire du vocal peut faire ça."), ephemeral=True)
        return False

    async def on_error(self, error, item, interaction):
        await reply_error(interaction, error)

    @discord.ui.button(label="Verrou", emoji="🔒", style=discord.ButtonStyle.danger, custom_id="pv_lock")
    async def lock(self, button, interaction):
        channel, everyone = interaction.channel, interaction.guild.default_role
        locked = channel.overwrites_for(everyone).connect is False
        await channel.set_permissions(everyone, connect=inherited(channel, "connect") if locked else False)
        text = "🔓 Vocal ouvert." if locked else "🔒 Vocal fermé : seuls les invités peuvent entrer."
        await interaction.response.send_message(embed=embed(description=text), ephemeral=True)

    @discord.ui.button(label="Visibilité", emoji="👻", style=discord.ButtonStyle.secondary, custom_id="pv_hide")
    async def hide(self, button, interaction):
        channel, everyone = interaction.channel, interaction.guild.default_role
        hidden = channel.overwrites_for(everyone).view_channel is False
        await channel.set_permissions(everyone, view_channel=inherited(channel, "view_channel") if hidden else False)
        text = "👁️ Vocal visible." if hidden else "👻 Vocal caché."
        await interaction.response.send_message(embed=embed(description=text), ephemeral=True)

    @discord.ui.button(label="Renommer", emoji="✏️", style=discord.ButtonStyle.primary, custom_id="pv_rename")
    async def rename(self, button, interaction):
        await interaction.response.send_modal(RenameModal(interaction.channel))

    @discord.ui.button(label="Limite", emoji="👥", style=discord.ButtonStyle.secondary, custom_id="pv_limit")
    async def limit(self, button, interaction):
        await interaction.response.send_modal(LimitModal(interaction.channel))

    @discord.ui.button(label="Supprimer", emoji="🗑️", style=discord.ButtonStyle.danger, custom_id="pv_delete")
    async def delete(self, button, interaction):
        await interaction.response.send_message(embed=embed(description="🗑️ Suppression du vocal..."), ephemeral=True)
        forget(interaction.channel_id)
        await interaction.channel.delete()

    @discord.ui.user_select(placeholder="➕ Inviter un membre", custom_id="pv_invite", row=1)
    async def invite(self, select, interaction):
        member = select.values[0]
        await interaction.channel.set_permissions(member, connect=True, view_channel=True, speak=True)
        await interaction.response.send_message(embed=embed(description=f"➕ {member.mention} peut rejoindre le vocal."), ephemeral=True)

    @discord.ui.user_select(placeholder="👢 Expulser un membre", custom_id="pv_kick", row=2)
    async def kick(self, select, interaction):
        member = select.values[0]
        channel = interaction.channel
        if member.id == owner_of(channel.id) or member.bot or is_staff(member):
            raise UserError("Tu ne peux pas expulser cette personne.")
        if member.voice and member.voice.channel == channel:
            await member.move_to(None)
        await channel.set_permissions(member, connect=False, view_channel=False)
        await interaction.response.send_message(embed=embed(description=f"👢 {member.mention} a été expulsé du vocal."), ephemeral=True)


class PrivateVoc(commands.Cog, name="🎧 Vocaux privés"):
    def __init__(self, bot):
        self.bot = bot
        self.started = False
        self.creating = set()
        if bot.is_ready():  # module rechargé à chaud
            bot.loop.create_task(self.start())

    @commands.Cog.listener()
    async def on_ready(self):
        await self.start()

    async def start(self):
        """Une seule fois : branche le panneau et supprime les vocaux devenus vides ou disparus."""
        if self.started:
            return
        self.started = True
        self.bot.add_view(Panel())
        for row in database.query("SELECT channel_id FROM privvoc"):
            channel = self.bot.get_channel(row["channel_id"])
            if channel is None:
                forget(row["channel_id"])
            elif not channel.members:
                await self.remove(channel)

    async def remove(self, channel):
        forget(channel.id)
        try:
            await channel.delete(reason="Vocal privé vide")
        except discord.HTTPException:
            log.warning("Vocal privé %s non supprimé", channel.id, exc_info=True)

    @commands.slash_command(name="setprivvoc", description="Définir le vocal déclencheur des vocaux privés")
    async def setprivvoc(self, ctx, vocal: discord.VoiceChannel, category: discord.CategoryChannel):
        if ctx.author.id != ctx.guild.owner_id:
            raise UserError("Seul le propriétaire du serveur peut configurer ce système.")
        needed = category.permissions_for(ctx.guild.me)
        if not (needed.manage_channels and needed.move_members):
            raise UserError(f"Il me faut les permissions *Gérer les salons* et *Déplacer des membres* "
                            f"dans la catégorie **{category.name}**.")
        with database.tx() as conn:
            conn.execute("INSERT OR REPLACE INTO privvoc_config (guild_id, trigger_channel_id, category_id) "
                         "VALUES (?, ?, ?)", (ctx.guild.id, vocal.id, category.id))
        await ctx.respond(embed=embed("✅ Vocaux privés activés",
                                      f"Quand quelqu'un rejoint {vocal.mention}, un vocal est créé dans "
                                      f"**{category.name}** et supprimé dès qu'il est vide."), ephemeral=True)

    @commands.slash_command(name="removeprivvoc", description="Désactiver les vocaux privés")
    async def removeprivvoc(self, ctx):
        if ctx.author.id != ctx.guild.owner_id:
            raise UserError("Seul le propriétaire du serveur peut modifier ce système.")
        with database.tx() as conn:
            removed = conn.execute("DELETE FROM privvoc_config WHERE guild_id = ?", (ctx.guild.id,)).rowcount
        if not removed:
            raise UserError("Les vocaux privés ne sont pas activés ici.")
        await ctx.respond("✅ Vocaux privés désactivés (les vocaux existants restent jusqu'à ce qu'ils soient vides).",
                          ephemeral=True)

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        cfg = config(member.guild.id)
        if cfg and after.channel and after.channel.id == cfg["trigger_channel_id"]:
            await self.create(member, cfg)
        left = before.channel
        if left and left != after.channel and not left.members and owner_of(left.id) is not None:
            await self.remove(left)

    async def create(self, member, cfg):
        category = member.guild.get_channel(cfg["category_id"])
        if category is None or member.id in self.creating:
            return
        self.creating.add(member.id)
        try:
            channel = await member.guild.create_voice_channel(f"🔊 {member.display_name}"[:100], category=category)
            with database.tx() as conn:
                conn.execute("INSERT INTO privvoc (guild_id, channel_id, owner_id) VALUES (?, ?, ?)",
                             (member.guild.id, channel.id, member.id))
            await channel.set_permissions(member, **OWNER_PERMS)
            try:
                await member.move_to(channel)
            except discord.HTTPException:  # le membre est parti entre-temps
                return await self.remove(channel)
            message = embed("🎧 Vocal privé créé", f"Bienvenue {member.mention} ! Tu es le propriétaire de ce vocal.\n"
                            "Utilise le panneau ci-dessous. Le vocal disparaît quand il est vide.")
            await channel.send(embed=message, view=Panel())
        except discord.HTTPException:
            log.exception("Création du vocal privé impossible")
        finally:
            self.creating.discard(member.id)


def setup(bot):
    bot.add_cog(PrivateVoc(bot))
