# ----------------------------------------------------------------------
# Copyright (C) 2026 Junior (NOT THE FACE / Player.banned).
# Todos los derechos reservados.
#
# Este sistema de DNI es propiedad intelectual exclusiva de:
# - Nombre de Usuario (Discord/Plataformas): Player.banned
# - Apodo Común: NOT THE FACE
# - Nombre de Rol: Junior
#
# Queda estrictamente prohibida la copia, traducción, modificación,
# distribución o replicación de este código y su lógica en otros
# servidores sin el consentimiento explícito y por escrito del autor.
# ----------------------------------------------------------------------
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║          FRONTERA RP — SISTEMA DE DNI DUAL AVANZADO v3.0                   ║
║          Desarrollado para Liberty County Roleplay                          ║
║          Soporta: 🇲🇽 Credencial INE Mexicana | 🇺🇸 Driver's License USA   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import discord
from discord.ext import commands
from discord import app_commands
import json
import os
import datetime
import aiohttp
import random
import string
from flask import Flask
import threading

# ─────────────────────────────────────────────────────────────────────────────
#  CONFIGURACIÓN
# ─────────────────────────────────────────────────────────────────────────────

TOKEN    = os.environ.get("DISCORD_TOKEN", "TU_TOKEN_AQUI")
DB_FILE  = "dni_database.json"
CREDIT_MSG = (
    "\n```\n"
    "# ----------------------------------------------------------------------\n"
    "# Copyright (C) 2026 Junior (NOT THE FACE / Player.banned).\n"
    "# Todos los derechos reservados.\n"
    "#\n"
    "# Este sistema de DNI es propiedad intelectual exclusiva de:\n"
    "# - Nombre de Usuario (Discord/Plataformas): Player.banned\n"
    "# - Apodo Común: NOT THE FACE\n"
    "# - Nombre de Rol: Junior\n"
    "#\n"
    "# Queda estrictamente prohibida la copia, traducción, modificación,\n"
    "# distribución o replicación de este código y su lógica en otros\n"
    "# servidores sin el consentimiento explícito y por escrito del autor.\n"
    "# ----------------------------------------------------------------------\n"
    "```"
)

VIP_ROLES = ["VIP", "Donador", "Staff", "Administrador", "Moderador", "Owner"]

# ─────────────────────────────────────────────────────────────────────────────
#  LOGO DEL SERVIDOR — Frontera RP
#  El bot obtiene guild.icon.url en tiempo real (permanente).
#  LOGO_FALLBACK se rellena en on_ready con el mismo ícono via API de Discord.
# ─────────────────────────────────────────────────────────────────────────────
GUILD_ID      = 1519704690466754751   # ID del servidor Frontera RP
LOGO_FALLBACK = None                  # Se rellena automáticamente en on_ready

COLORS = {
    "MX": {"primary": 0x006847, "secondary": 0xCE1126},
    "US": {"primary": 0x002868, "secondary": 0xBF0A30},
}

# ─────────────────────────────────────────────────────────────────────────────
#  KEEP-ALIVE
# ─────────────────────────────────────────────────────────────────────────────

flask_app = Flask(__name__)

@flask_app.route("/")
def home():
    return "🛂 Frontera RP DNI Bot v3.0 — Online"

threading.Thread(target=lambda: flask_app.run(host="0.0.0.0", port=8080), daemon=True).start()

# ─────────────────────────────────────────────────────────────────────────────
#  BASE DE DATOS JSON
# ─────────────────────────────────────────────────────────────────────────────

def load_db() -> dict:
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(data: dict):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_dni(user_id: int) -> dict | None:
    return load_db().get(str(user_id))

def set_dni(user_id: int, data: dict):
    db = load_db()
    db[str(user_id)] = data
    save_db(db)

def delete_dni(user_id: int):
    db = load_db()
    db.pop(str(user_id), None)
    save_db(db)

# ─────────────────────────────────────────────────────────────────────────────
#  UTILIDADES
# ─────────────────────────────────────────────────────────────────────────────

def calcular_edad(fecha_str: str) -> int | None:
    """Calcula la edad exacta desde DD/MM/YYYY comparando con hoy."""
    try:
        d, m, y = fecha_str.strip().split("/")
        nac = datetime.date(int(y), int(m), int(d))
        hoy = datetime.date.today()
        return hoy.year - nac.year - ((hoy.month, hoy.day) < (nac.month, nac.day))
    except Exception:
        return None

def generar_curp(nombre: str, apellido: str, fecha: str, sexo: str) -> str:
    try:
        d, m, y = fecha.strip().split("/")
        a1 = apellido[0].upper() if apellido else "X"
        v1 = next((c for c in apellido[1:].upper() if c in "AEIOU"), "X")
        n1 = nombre[0].upper() if nombre else "X"
        c1 = next((c for c in apellido[1:].upper() if c not in "AEIOU "), "X")
        sx = "H" if sexo.upper() in ["M","MASCULINO","MALE","H","HOMBRE"] else "M"
        sfx = "".join(random.choices(string.ascii_uppercase + string.digits, k=2))
        return f"{a1}{v1}{c1}{n1}{y[2:]}{m}{d}{sx}NL{sfx}".upper()[:18]
    except Exception:
        return "XXXX000000HNLXX00"

def generar_dl_number() -> str:
    return random.choice(string.ascii_uppercase) + "".join(random.choices(string.digits, k=7))

def generar_folio() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=18))

def barcode(seed: str) -> str:
    random.seed(seed)
    return "".join(random.choice(["█","▌","│","▐","║","▏","▎","▊"]) for _ in range(36))

async def get_roblox_avatar(username: str) -> str | None:
    """Obtiene el thumbnail headshot del avatar de Roblox."""
    try:
        async with aiohttp.ClientSession() as s:
            async with s.post(
                "https://users.roblox.com/v1/usernames/users",
                json={"usernames": [username], "excludeBannedUsers": False}
            ) as r:
                if r.status != 200:
                    return None
                data = await r.json()
                users = data.get("data", [])
                if not users:
                    return None
                uid = users[0]["id"]

            async with s.get(
                f"https://thumbnails.roblox.com/v1/users/avatar-headshot"
                f"?userIds={uid}&size=420x420&format=Png&isCircular=false"
            ) as r:
                if r.status != 200:
                    return None
                data = await r.json()
                thumbs = data.get("data", [])
                return thumbs[0].get("imageUrl") if thumbs else None
    except Exception:
        return None

def tiene_vip(member: discord.Member) -> bool:
    return any(r.name in VIP_ROLES for r in member.roles)

def logo(guild: discord.Guild | None = None) -> str:
    """Obtiene el ícono del servidor. Prioridad: guild.icon > LOGO_FALLBACK > string vacío."""
    if guild and guild.icon:
        return guild.icon.url
    if LOGO_FALLBACK:
        return LOGO_FALLBACK
    # Último recurso: buscar el guild por ID en la caché del bot
    g = bot.get_guild(GUILD_ID) if 'bot' in dir() else None
    if g and g.icon:
        return g.icon.url
    return ""

# ─────────────────────────────────────────────────────────────────────────────
#  EMBEDS — FRENTE MX
# ─────────────────────────────────────────────────────────────────────────────

def embed_frente_mx(dni: dict, avatar_url: str | None, guild: discord.Guild | None) -> discord.Embed:
    color_raw = dni.get("custom_color")
    color = int(color_raw, 16) if color_raw else COLORS["MX"]["primary"]

    e = discord.Embed(color=color)
    e.set_author(
        name="🇲🇽  INSTITUTO NACIONAL ELECTORAL  ·  CREDENCIAL PARA VOTAR",
        icon_url=logo(guild)
    )
    e.description = (
        "```ansi\n"
        "\u001b[0;32m┌─────────────────────────────────────────────┐\u001b[0m\n"
        "\u001b[0;32m│\u001b[0m  \u001b[1;37mESTADOS UNIDOS MEXICANOS  —  I N E\u001b[0m         \u001b[0;32m│\u001b[0m\n"
        "\u001b[0;32m│\u001b[0m  \u001b[0;33mFRONTERA RP  ·  LIBERTY COUNTY ROLEPLAY\u001b[0m    \u001b[0;32m│\u001b[0m\n"
        "\u001b[0;32m└─────────────────────────────────────────────┘\u001b[0m\n"
        "```"
    )

    nombre = f"{dni['nombre']} {dni['apellidos']}"
    e.add_field(name="👤  NOMBRE COMPLETO",     value=f"```{nombre.upper()}```",              inline=False)
    e.add_field(name="📅  FECHA DE NACIMIENTO", value=f"```{dni['fecha_nacimiento']}```",      inline=True)
    e.add_field(name="🔢  EDAD",                value=f"```{dni['edad']} años```",             inline=True)
    e.add_field(name="⚧️  SEXO",               value=f"```{dni['sexo']}```",                  inline=True)
    e.add_field(name="💼  OCUPACIÓN",           value=f"```{dni['ocupacion']}```",             inline=True)
    e.add_field(name="🏙️  LUGAR DE NACIMIENTO", value=f"```{dni['lugar_nacimiento']}```",     inline=True)
    e.add_field(name="🎮  USUARIO ROBLOX",      value=f"```{dni['roblox_username']}```",       inline=True)
    e.add_field(name="🔐  CURP",                value=f"```{dni.get('curp','—')}```",          inline=False)

    if dni.get("lema"):
        e.add_field(name="✨  LEMA PERSONAL", value=f"*\"{dni['lema']}\"*", inline=False)

    e.set_footer(
        text=f"🗳️ Clave: {dni.get('folio_mx','—')}  ·  Emitida: {dni.get('fecha_creacion','—')}  ·  FRONTERA RP\n🛡️ Sistema desarrollado por Player.banned (NOT THE FACE)  ·  © 2026",
        icon_url=logo(guild)
    )
    if avatar_url:
        e.set_thumbnail(url=avatar_url)
    if dni.get("banner_url"):
        e.set_image(url=dni["banner_url"])
    return e

# ─────────────────────────────────────────────────────────────────────────────
#  EMBEDS — FRENTE US
# ─────────────────────────────────────────────────────────────────────────────

def embed_frente_us(dni: dict, avatar_url: str | None, guild: discord.Guild | None) -> discord.Embed:
    color_raw = dni.get("custom_color")
    color = int(color_raw, 16) if color_raw else COLORS["US"]["primary"]

    e = discord.Embed(color=color)
    e.set_author(
        name="🇺🇸  STATE OF NEW LIBERTY  ·  DRIVER LICENSE",
        icon_url=logo(guild)
    )
    e.description = (
        "```ansi\n"
        "\u001b[0;34m┌─────────────────────────────────────────────┐\u001b[0m\n"
        "\u001b[0;34m│\u001b[0m  \u001b[1;37mSTATE OF NEW LIBERTY  —  D M V\u001b[0m             \u001b[0;34m│\u001b[0m\n"
        f"\u001b[0;34m│\u001b[0m  \u001b[0;36mDL# {dni.get('dl_number','—'):20s}  CLASS C\u001b[0m       \u001b[0;34m│\u001b[0m\n"
        "\u001b[0;34m└─────────────────────────────────────────────┘\u001b[0m\n"
        "```"
    )

    nombre = f"{dni['nombre']} {dni['apellidos']}"
    e.add_field(name="👤  FULL NAME",     value=f"```{nombre.upper()}```",           inline=False)
    e.add_field(name="📅  DATE OF BIRTH", value=f"```{dni['fecha_nacimiento']}```",   inline=True)
    e.add_field(name="🔢  AGE",           value=f"```{dni['edad']} yrs```",           inline=True)
    e.add_field(name="⚧️  SEX",           value=f"```{dni['sexo']}```",               inline=True)
    e.add_field(name="💼  OCCUPATION",    value=f"```{dni['ocupacion']}```",           inline=True)
    e.add_field(name="🏙️  CITY OF BIRTH", value=f"```{dni['lugar_nacimiento']}```",  inline=True)
    e.add_field(name="🎮  ROBLOX USER",   value=f"```{dni['roblox_username']}```",    inline=True)
    e.add_field(name="🪪  LICENSE #",     value=f"```{dni.get('dl_number','—')}```",  inline=False)

    if dni.get("lema"):
        e.add_field(name="✨  PERSONAL MOTTO", value=f"*\"{dni['lema']}\"*", inline=False)

    exp = datetime.date.today().year + 4
    e.set_footer(
        text=f"🗓️ EXP: {exp}  ·  CLASS C  ·  New Liberty DMV  ·  FRONTERA RP\n🛡️ Sistema desarrollado por Player.banned (NOT THE FACE)  ·  © 2026",
        icon_url=logo(guild)
    )
    if avatar_url:
        e.set_thumbnail(url=avatar_url)
    if dni.get("banner_url"):
        e.set_image(url=dni["banner_url"])
    return e

# ─────────────────────────────────────────────────────────────────────────────
#  EMBEDS — REVERSO MX
# ─────────────────────────────────────────────────────────────────────────────

def embed_reverso_mx(dni: dict, guild: discord.Guild | None) -> discord.Embed:
    color_raw = dni.get("custom_color")
    color = int(color_raw, 16) if color_raw else COLORS["MX"]["secondary"]

    e = discord.Embed(color=color)
    e.set_author(
        name="🇲🇽  INE — REVERSO DE CREDENCIAL  ·  FRONTERA RP",
        icon_url=logo(guild)
    )
    e.description = (
        "```ansi\n"
        "\u001b[0;31m╔══════════════════════════════════════════════╗\u001b[0m\n"
        "\u001b[0;31m║\u001b[0m   \u001b[1;37mDAT O S   A D I C I O N A L E S\u001b[0m          \u001b[0;31m║\u001b[0m\n"
        "\u001b[0;31m╚══════════════════════════════════════════════╝\u001b[0m\n"
        "```"
    )

    e.add_field(name="💑  ESTADO CIVIL",  value=f"```{dni.get('estado_civil','—')}```", inline=True)
    e.add_field(name="🩸  TIPO DE SANGRE", value=f"```{dni.get('tipo_sangre','—')}```", inline=True)
    e.add_field(name="🗳️  SECCIÓN",       value=f"```{random.randint(1000,9999)}```",   inline=True)
    e.add_field(name="📋  CURP COMPLETA",  value=f"```{dni.get('curp','—')}```",         inline=False)
    e.add_field(
        name="▦  CÓDIGO DE BARRAS",
        value=f"```{barcode(dni.get('curp','FRONTERA'))}```",
        inline=False
    )
    e.add_field(
        name="✍️  FIRMAS DE AUTORIDAD",
        value=(
            "```\n"
            f"Director General INE (RP):  {'_'*22}\n"
            f"Secretario Municipal:       {'_'*22}\n"
            f"Autoridad Frontera RP:      {'_'*22}\n"
            "```"
        ),
        inline=False
    )
    e.add_field(
        name="⚖️  AVISO LEGAL",
        value=(
            "*Documento de uso exclusivo para el servidor de roleplay **Frontera RP — Liberty County**. "
            "Cualquier falsificación o uso indebido será sancionado conforme al reglamento del servidor.*"
        ),
        inline=False
    )
    e.set_footer(
        text=f"🔏 Folio: {dni.get('folio_mx','—')}  ·  Emitida: {dni.get('fecha_creacion','—')}  ·  FRONTERA RP\n🛡️ Sistema desarrollado por Player.banned (NOT THE FACE)  ·  © 2026",
        icon_url=logo(guild)
    )
    return e

# ─────────────────────────────────────────────────────────────────────────────
#  EMBEDS — REVERSO US
# ─────────────────────────────────────────────────────────────────────────────

def embed_reverso_us(dni: dict, guild: discord.Guild | None) -> discord.Embed:
    color_raw = dni.get("custom_color")
    color = int(color_raw, 16) if color_raw else COLORS["US"]["secondary"]

    e = discord.Embed(color=color)
    e.set_author(
        name="🇺🇸  NEW LIBERTY DMV — BACK OF LICENSE  ·  FRONTERA RP",
        icon_url=logo(guild)
    )
    e.description = (
        "```ansi\n"
        "\u001b[0;31m╔══════════════════════════════════════════════╗\u001b[0m\n"
        "\u001b[0;31m║\u001b[0m   \u001b[1;37mADDITIONAL  INFORMATION\u001b[0m                   \u001b[0;31m║\u001b[0m\n"
        "\u001b[0;31m╚══════════════════════════════════════════════╝\u001b[0m\n"
        "```"
    )

    opciones_restrict = ["CORRECTIVE LENSES", "NONE", "DAYLIGHT ONLY", "NO HIGHWAY"]
    random.seed(str(dni.get("dl_number", "X")))

    e.add_field(name="💑  MARITAL STATUS",  value=f"```{dni.get('estado_civil','—')}```",            inline=True)
    e.add_field(name="🩸  BLOOD TYPE",      value=f"```{dni.get('tipo_sangre','—')}```",              inline=True)
    e.add_field(name="🚫  RESTRICTIONS",    value=f"```{random.choice(opciones_restrict)}```",        inline=True)
    e.add_field(name="🪪  CLASS",           value="```CLASS C — NON-COMMERCIAL```",                   inline=True)
    e.add_field(name="👁️  EYES",           value=f"```{'BRN' if random.random()>0.5 else 'BLU'}```", inline=True)
    e.add_field(name="📏  HEIGHT",          value=f"```{random.randint(5,6)}' {random.randint(0,11)}\"```", inline=True)
    e.add_field(
        name="▦  PDF417 BARCODE",
        value=f"```{barcode(dni.get('dl_number','FRONTERA'))}```",
        inline=False
    )
    e.add_field(
        name="✍️  AUTHORITY SIGNATURES",
        value=(
            "```\n"
            f"DMV Director (RP):          {'_'*22}\n"
            f"State Secretary:            {'_'*22}\n"
            f"Frontera RP Authority:      {'_'*22}\n"
            "```"
        ),
        inline=False
    )
    e.add_field(
        name="⚖️  LEGAL NOTICE",
        value=(
            "*Simulated document for use in **Frontera RP — Liberty County** roleplay server only. "
            "Any misuse will be penalized under server regulations.*"
        ),
        inline=False
    )
    exp = datetime.date.today().year + 4
    e.set_footer(
        text=f"🔏 DL#: {dni.get('dl_number','—')}  ·  EXP: {exp}  ·  FRONTERA RP\n🛡️ Sistema desarrollado por Player.banned (NOT THE FACE)  ·  © 2026",
        icon_url=logo(guild)
    )
    return e

# ─────────────────────────────────────────────────────────────────────────────
#  VIEW DOBLE CARA
# ─────────────────────────────────────────────────────────────────────────────

class DNIView(discord.ui.View):
    def __init__(self, dni: dict, avatar_url: str | None, guild: discord.Guild | None, owner_id: int):
        super().__init__(timeout=300)
        self.dni       = dni
        self.avatar    = avatar_url
        self.guild     = guild
        self.owner_id  = owner_id
        self.cara      = "frente"
        # Frente ya visible al abrir
        self.btn_frente.disabled = True

    def _build(self) -> discord.Embed:
        pais = self.dni.get("pais", "MX")
        if self.cara == "frente":
            return embed_frente_mx(self.dni, self.avatar, self.guild) if pais == "MX" \
                   else embed_frente_us(self.dni, self.avatar, self.guild)
        else:
            return embed_reverso_mx(self.dni, self.guild) if pais == "MX" \
                   else embed_reverso_us(self.dni, self.guild)

    @discord.ui.button(label="🪪 Ver Frente", style=discord.ButtonStyle.success)
    async def btn_frente(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.cara = "frente"
        self.btn_frente.disabled  = True
        self.btn_reverso.disabled = False
        await interaction.response.edit_message(embed=self._build(), view=self)

    @discord.ui.button(label="🔄 Ver Reverso", style=discord.ButtonStyle.primary)
    async def btn_reverso(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.cara = "reverso"
        self.btn_frente.disabled  = False
        self.btn_reverso.disabled = True
        await interaction.response.edit_message(embed=self._build(), view=self)

    @discord.ui.button(label="🗑️ Cerrar", style=discord.ButtonStyle.danger)
    async def btn_cerrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("⛔ Solo quien usó el comando puede cerrarlo.", ephemeral=True)
            return
        await interaction.message.delete()

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

# ─────────────────────────────────────────────────────────────────────────────
#  SELECTOR DE PAÍS
# ─────────────────────────────────────────────────────────────────────────────

class PaisSelector(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=120)

    @discord.ui.button(label="🇲🇽 Credencial INE (México)", style=discord.ButtonStyle.success)
    async def btn_mx(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalDatosBas