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
        await interaction.response.send_modal(ModalDatosBase("MX"))

    @discord.ui.button(label="🇺🇸 Driver's License (USA)", style=discord.ButtonStyle.primary)
    async def btn_us(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalDatosBase("US"))

# ─────────────────────────────────────────────────────────────────────────────
#  MODAL PASO 1 — DATOS BASE (nombre, fecha, ocupación, lugar)
# ─────────────────────────────────────────────────────────────────────────────

class ModalDatosBase(discord.ui.Modal):
    nombre = discord.ui.TextInput(label="Nombre(s)",                         placeholder="Ej: Carlos Alejandro",          max_length=50)
    apellidos = discord.ui.TextInput(label="Apellido(s)",                    placeholder="Ej: Ramírez Domínguez",          max_length=60)
    fecha_nacimiento = discord.ui.TextInput(label="Fecha de Nacimiento (DD/MM/YYYY)", placeholder="Ej: 15/03/1995",      max_length=10)
    ocupacion = discord.ui.TextInput(label="Ocupación / Profesión",          placeholder="Ej: Policía, Médico, Mecánico", max_length=60)
    lugar_nacimiento = discord.ui.TextInput(label="Lugar de Nacimiento",     placeholder="Ej: Ciudad de México, Texas",   max_length=60)

    def __init__(self, pais: str):
        titulo = "🇲🇽 Credencial INE — Frontera RP" if pais == "MX" else "🇺🇸 Driver License — Frontera RP"
        super().__init__(title=titulo)
        self.pais = pais

    async def on_submit(self, interaction: discord.Interaction):
        # Validar fecha antes de avanzar
        edad = calcular_edad(self.fecha_nacimiento.value)
        if edad is None or not (0 <= edad <= 120):
            await interaction.response.send_message(
                "❌ **Fecha inválida.** Usa el formato exacto `DD/MM/YYYY`.\nEjemplo: `15/03/1995`",
                ephemeral=True
            )
            return

        # Guardar datos temporales en la sesión del usuario (via UserSession dict)
        UserSession.set(interaction.user.id, {
            "pais":             self.pais,
            "nombre":           self.nombre.value.strip(),
            "apellidos":        self.apellidos.value.strip(),
            "fecha_nacimiento": self.fecha_nacimiento.value.strip(),
            "ocupacion":        self.ocupacion.value.strip(),
            "lugar_nacimiento": self.lugar_nacimiento.value.strip(),
            "edad":             edad,
        })

        # Avanzar al paso 2 con selects
        label_pais = "🇲🇽 Lado Mexicano" if self.pais == "MX" else "🇺🇸 American Side"
        await interaction.response.send_message(
            f"✅ **Paso 1 completado** — {label_pais}\n"
            f"Ahora selecciona tu **Sexo**, **Estado Civil** y **Tipo de Sangre** en los menús de abajo.\n"
            f"*(Una vez que selecciones los tres, continuarás automáticamente al siguiente paso)*",
            ephemeral=True,
            view=SelectsView(self.pais, interaction.user.id)
        )

# ─────────────────────────────────────────────────────────────────────────────
#  SESIÓN TEMPORAL EN MEMORIA
# ─────────────────────────────────────────────────────────────────────────────

class UserSession:
    _data: dict = {}

    @classmethod
    def set(cls, uid: int, data: dict):
        cls._data[uid] = data

    @classmethod
    def get(cls, uid: int) -> dict | None:
        return cls._data.get(uid)

    @classmethod
    def update(cls, uid: int, **kwargs):
        if uid in cls._data:
            cls._data[uid].update(kwargs)

    @classmethod
    def clear(cls, uid: int):
        cls._data.pop(uid, None)

# ─────────────────────────────────────────────────────────────────────────────
#  SELECTS VIEW — PASO 2 (Sexo + Estado Civil + Tipo de Sangre)
#  ARQUITECTURA CLAVE: cada select responde con send_message ephemeral,
#  luego cuando los 3 están llenos manda un followup con el siguiente paso.
#  NO hace edit del mensaje original (que es ephemeral y no editable así).
# ─────────────────────────────────────────────────────────────────────────────

OPT_SEXO_MX = [
    discord.SelectOption(label="Masculino", value="Masculino", emoji="👨"),
    discord.SelectOption(label="Femenino",  value="Femenino",  emoji="👩"),
]
OPT_SEXO_US = [
    discord.SelectOption(label="Male",   value="Male",   emoji="👨"),
    discord.SelectOption(label="Female", value="Female", emoji="👩"),
]
OPT_CIVIL_MX = [
    discord.SelectOption(label="Soltero/a",    value="Soltero/a",    emoji="💔"),
    discord.SelectOption(label="Casado/a",     value="Casado/a",     emoji="💍"),
    discord.SelectOption(label="Divorciado/a", value="Divorciado/a", emoji="📜"),
    discord.SelectOption(label="Viudo/a",      value="Viudo/a",      emoji="🕊️"),
    discord.SelectOption(label="Unión Libre",  value="Unión Libre",  emoji="🤝"),
]
OPT_CIVIL_US = [
    discord.SelectOption(label="Single",     value="Single",     emoji="💔"),
    discord.SelectOption(label="Married",    value="Married",    emoji="💍"),
    discord.SelectOption(label="Divorced",   value="Divorced",   emoji="📜"),
    discord.SelectOption(label="Widowed",    value="Widowed",    emoji="🕊️"),
    discord.SelectOption(label="Common Law", value="Common Law", emoji="🤝"),
]
OPT_SANGRE = [
    discord.SelectOption(label="A+",  value="A+",  emoji="🩸"),
    discord.SelectOption(label="A-",  value="A-",  emoji="🩸"),
    discord.SelectOption(label="B+",  value="B+",  emoji="🩸"),
    discord.SelectOption(label="B-",  value="B-",  emoji="🩸"),
    discord.SelectOption(label="AB+", value="AB+", emoji="🩸"),
    discord.SelectOption(label="AB-", value="AB-", emoji="🩸"),
    discord.SelectOption(label="O+",  value="O+",  emoji="🩸"),
    discord.SelectOption(label="O-",  value="O-",  emoji="🩸"),
]


class SelectsView(discord.ui.View):
    def __init__(self, pais: str, uid: int):
        super().__init__(timeout=300)
        self.pais    = pais
        self.uid     = uid
        self._sexo   = None
        self._civil  = None
        self._sangre = None

        # Construir selects según país
        sexo_opts  = OPT_SEXO_MX  if pais == "MX" else OPT_SEXO_US
        civil_opts = OPT_CIVIL_MX if pais == "MX" else OPT_CIVIL_US

        self.sel_sexo  = discord.ui.Select(placeholder="⚧️ Selecciona tu Sexo",       options=sexo_opts,  row=0)
        self.sel_civil = discord.ui.Select(placeholder="💑 Estado Civil",              options=civil_opts, row=1)
        self.sel_sang  = discord.ui.Select(placeholder="🩸 Tipo de Sangre",            options=OPT_SANGRE, row=2)

        self.sel_sexo.callback  = self._cb_sexo
        self.sel_civil.callback = self._cb_civil
        self.sel_sang.callback  = self._cb_sang

        self.add_item(self.sel_sexo)
        self.add_item(self.sel_civil)
        self.add_item(self.sel_sang)

    # ── Callbacks individuales ─────────────────────────────────────────────

    async def _cb_sexo(self, interaction: discord.Interaction):
        self._sexo = self.sel_sexo.values[0]
        self.sel_sexo.disabled = True
        await interaction.response.edit_message(
            content=self._status_msg(),
            view=self
        )
        await self._check(interaction)

    async def _cb_civil(self, interaction: discord.Interaction):
        self._civil = self.sel_civil.values[0]
        self.sel_civil.disabled = True
        await interaction.response.edit_message(
            content=self._status_msg(),
            view=self
        )
        await self._check(interaction)

    async def _cb_sang(self, interaction: discord.Interaction):
        self._sangre = self.sel_sang.values[0]
        self.sel_sang.disabled = True
        await interaction.response.edit_message(
            content=self._status_msg(),
            view=self
        )
        await self._check(interaction)

    def _status_msg(self) -> str:
        """Muestra el estado actual de selección al usuario."""
        sx  = f"✅ **Sexo:** {self._sexo}"         if self._sexo   else "⬜ Sexo — pendiente"
        cv  = f"✅ **Estado Civil:** {self._civil}" if self._civil  else "⬜ Estado Civil — pendiente"
        sg  = f"✅ **Tipo de Sangre:** {self._sangre}" if self._sangre else "⬜ Tipo de Sangre — pendiente"
        return f"Selecciona los tres campos para continuar:\n{sx}\n{cv}\n{sg}"

    async def _check(self, interaction: discord.Interaction):
        """Cuando los 3 están listos, avanza al paso de Roblox."""
        if not (self._sexo and self._civil and self._sangre):
            return

        # Persistir en sesión
        UserSession.update(
            self.uid,
            sexo=self._sexo,
            estado_civil=self._civil,
            tipo_sangre=self._sangre
        )

        # Enviar siguiente paso via followup (la interacción ya fue respondida con edit_message)
        await interaction.followup.send(
            "🎮 **Paso 2 completado.** ¡Ya casi!\n"
            "Presiona el botón de abajo para ingresar tu **usuario de Roblox** y finalizar tu DNI.",
            ephemeral=True,
            view=BotonRoblox(self.uid)
        )

# ─────────────────────────────────────────────────────────────────────────────
#  BOTÓN ROBLOX — PASO 3
# ─────────────────────────────────────────────────────────────────────────────

class BotonRoblox(discord.ui.View):
    def __init__(self, uid: int):
        super().__init__(timeout=300)
        self.uid = uid

    @discord.ui.button(label="🎮 Introducir usuario de Roblox", style=discord.ButtonStyle.success)
    async def btn_roblox(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalRoblox(self.uid))

# ─────────────────────────────────────────────────────────────────────────────
#  MODAL ROBLOX — PASO 3 (modal limpio, 1 solo campo)
# ─────────────────────────────────────────────────────────────────────────────

class ModalRoblox(discord.ui.Modal, title="🎮 Usuario de Roblox — Paso Final"):
    roblox_username = discord.ui.TextInput(
        label="Tu nombre de usuario en Roblox",
        placeholder="Ej: xXCoolPlayer123Xx",
        max_length=50
    )

    def __init__(self, uid: int):
        super().__init__()
        self.uid = uid

    async def on_submit(self, interaction: discord.Interaction):
        # Defer inmediato para tener tiempo de llamar a la API de Roblox
        await interaction.response.defer(ephemeral=True, thinking=True)

        session = UserSession.get(self.uid)
        if not session:
            await interaction.followup.send(
                "❌ Tu sesión expiró. Vuelve a usar `/crear-dni`.",
                ephemeral=True
            )
            return

        roblox_user = self.roblox_username.value.strip()
        hoy = datetime.date.today().strftime("%d/%m/%Y")

        dni_data = {
            "pais":             session["pais"],
            "nombre":           session["nombre"],
            "apellidos":        session["apellidos"],
            "fecha_nacimiento": session["fecha_nacimiento"],
            "edad":             session["edad"],
            "sexo":             session.get("sexo", "—"),
            "ocupacion":        session["ocupacion"],
            "lugar_nacimiento": session["lugar_nacimiento"],
            "estado_civil":     session.get("estado_civil", "—"),
            "tipo_sangre":      session.get("tipo_sangre", "—"),
            "roblox_username":  roblox_user,
            "fecha_creacion":   hoy,
            "custom_color":     None,
            "banner_url":       None,
            "lema":             None,
        }

        if session["pais"] == "MX":
            dni_data["curp"]     = generar_curp(session["nombre"], session["apellidos"], session["fecha_nacimiento"], session.get("sexo","M"))
            dni_data["folio_mx"] = generar_folio()
        else:
            dni_data["dl_number"] = generar_dl_number()

        set_dni(self.uid, dni_data)
        UserSession.clear(self.uid)

        pais_label = "🇲🇽 Credencial INE Mexicana" if session["pais"] == "MX" else "🇺🇸 Driver's License USA"
        nombre_completo = f"{session['nombre']} {session['apellidos']}"

        await interaction.followup.send(
            f"✅ **¡DNI creado exitosamente!**\n\n"
            f"**Tipo:** {pais_label}\n"
            f"**Nombre:** {nombre_completo.upper()}\n"
            f"**Edad:** {session['edad']} años\n"
            f"**Roblox:** `{roblox_user}`\n\n"
            f"Usa `/ver-dni` para ver tu credencial con tu avatar de Roblox. 🎉"
            + CREDIT_MSG,
            ephemeral=True
        )

# ─────────────────────────────────────────────────────────────────────────────
#  MODAL PERSONALIZAR (VIP)
# ─────────────────────────────────────────────────────────────────────────────

class ModalPersonalizar(discord.ui.Modal, title="✨ Personalizar DNI — VIP"):
    color_hex = discord.ui.TextInput(
        label="Color del Embed (6 dígitos HEX, sin #)",
        placeholder="Ej: FF5733  |  vacío = sin cambio",
        required=False, max_length=6
    )
    banner_url = discord.ui.TextInput(
        label="URL de Banner / Imagen de Fondo",
        placeholder="https://i.imgur.com/... (vacío = sin cambio)",
        required=False, max_length=300
    )
    lema = discord.ui.TextInput(
        label="Lema o Frase de tu Personaje",
        placeholder="Ej: 'La ley es la ley, siempre.'",
        required=False, max_length=120
    )
    roblox_username = discord.ui.TextInput(
        label="Actualizar Usuario de Roblox",
        placeholder="Nuevo nombre en Roblox (vacío = sin cambio)",
        required=False, max_length=50
    )

    async def on_submit(self, interaction: discord.Interaction):
        dni = get_dni(interaction.user.id)
        if not dni:
            await interaction.response.send_message("❌ No tienes un DNI creado. Usa `/crear-dni`.", ephemeral=True)
            return

        cambios = []
        if self.color_hex.value.strip():
            try:
                int(self.color_hex.value.strip(), 16)
                dni["custom_color"] = self.color_hex.value.strip().upper()
                cambios.append(f"🎨 Color → `#{self.color_hex.value.strip().upper()}`")
            except ValueError:
                pass
        if self.banner_url.value.strip():
            dni["banner_url"] = self.banner_url.value.strip()
            cambios.append("🖼️ Banner actualizado")
        if self.lema.value.strip():
            dni["lema"] = self.lema.value.strip()
            cambios.append(f"✨ Lema → *\"{self.lema.value.strip()}\"*")
        if self.roblox_username.value.strip():
            dni["roblox_username"] = self.roblox_username.value.strip()
            cambios.append(f"🎮 Roblox → `{self.roblox_username.value.strip()}`")

        set_dni(interaction.user.id, dni)

        resumen = "\n".join(cambios) if cambios else "*(Sin cambios aplicados)*"
        await interaction.response.send_message(
            f"✅ **DNI personalizado exitosamente.**\n\n{resumen}\n\nUsa `/ver-dni` para verlo.",
            ephemeral=True
        )

# ─────────────────────────────────────────────────────────────────────────────
#  BOT & COMANDOS
# ─────────────────────────────────────────────────────────────────────────────

intents         = discord.Intents.default()
intents.members = True
bot             = commands.Bot(command_prefix="!", intents=intents)
tree            = bot.tree


@bot.event
async def on_ready():
    global LOGO_FALLBACK
    await tree.sync()

    # Capturar ícono del servidor al arrancar y guardarlo como fallback permanente
    guild = bot.get_guild(GUILD_ID)
    if guild and guild.icon:
        LOGO_FALLBACK = guild.icon.url
        print(f"🖼️  Logo capturado: {LOGO_FALLBACK}")
    else:
        print("⚠️  No se pudo obtener el ícono del servidor. Revisa que el bot esté en el servidor.")

    activity = discord.Activity(type=discord.ActivityType.watching, name="la frontera 🛂 | /crear-dni")
    await bot.change_presence(status=discord.Status.online, activity=activity)
    print(f"✅  Frontera RP DNI Bot v3.0 conectado como {bot.user}")
    print(f"    Servidores: {len(bot.guilds)}")


# ── /crear-dni ───────────────────────────────────────────────────────────────

@tree.command(name="crear-dni", description="🪪 Crea tu identificación de Frontera RP (México 🇲🇽 o USA 🇺🇸)")
async def cmd_crear_dni(interaction: discord.Interaction):
    e = discord.Embed(
        title="🛂  FRONTERA RP — SISTEMA DE IDENTIFICACIÓN DUAL",
        description=(
            "Bienvenido al sistema de documentación de identidad de **Frontera RP**.\n\n"
            "Selecciona el **lado de la frontera** donde vas a rolear:\n\n"
            "🇲🇽 **Lado Mexicano** → Credencial de Elector (INE)\n"
            "🇺🇸 **Lado Americano** → Driver's License del Estado\n\n"
            "*Cada documento tiene un diseño único, datos distintos y lógica de generación diferente.*\n"
            "*El proceso toma menos de 2 minutos.*"
        ),
        color=0x1A1A2E
    )
    e.set_author(name="Frontera RP — Liberty County Roleplay", icon_url=logo(interaction.guild))
    e.set_thumbnail(url=logo(interaction.guild))
    e.set_footer(
        text="Sistema de DNI Dual v3.0  ·  Frontera RP",
        icon_url=logo(interaction.guild)
    )
    await interaction.response.send_message(embed=e, view=PaisSelector(), ephemeral=True)


# ── /ver-dni ─────────────────────────────────────────────────────────────────

@tree.command(name="ver-dni", description="🪪 Muestra el DNI de un usuario con avatar de Roblox")
@app_commands.describe(usuario="Usuario cuyo DNI quieres ver (vacío = el tuyo)")
async def cmd_ver_dni(interaction: discord.Interaction, usuario: discord.Member = None):
    await interaction.response.defer()

    target = usuario or interaction.user
    dni    = get_dni(target.id)

    if not dni:
        e = discord.Embed(
            title="❌ DNI no encontrado",
            description=(
                f"**{target.display_name}** no tiene un documento registrado en Frontera RP.\n\n"
                f"Usa `/crear-dni` para crear uno."
            ),
            color=0xFF0000
        )
        e.set_author(name="Frontera RP — Sistema DNI", icon_url=logo(interaction.guild))
        await interaction.followup.send(embed=e, ephemeral=True)
        return

    # Obtener avatar de Roblox
    avatar_url = await get_roblox_avatar(dni.get("roblox_username", ""))

    pais = dni.get("pais", "MX")
    embed = embed_frente_mx(dni, avatar_url, interaction.guild) if pais == "MX" \
            else embed_frente_us(dni, avatar_url, interaction.guild)

    view = DNIView(dni=dni, avatar_url=avatar_url, guild=interaction.guild, owner_id=interaction.user.id)
    await interaction.followup.send(embed=embed, view=view)


# ── /personalizar-dni ────────────────────────────────────────────────────────

@tree.command(name="personalizar-dni", description="✨ [VIP] Personaliza el color, banner y lema de tu DNI")
async def cmd_personalizar_dni(interaction: discord.Interaction):
    if not tiene_vip(interaction.user):
        e = discord.Embed(
            title="⛔ Acceso VIP Requerido",
            description=(
                "Este comando es exclusivo para usuarios con roles **VIP, Donador o Staff**.\n"
                "Contacta a la administración de **Frontera RP** para obtener acceso."
            ),
            color=0xFF0000
        )
        e.set_author(name="Frontera RP — Sistema DNI", icon_url=logo(interaction.guild))
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    if not get_dni(interaction.user.id):
        await interaction.response.send_message(
            "❌ No tienes un DNI creado. Usa `/crear-dni` primero.", ephemeral=True
        )
        return

    await interaction.response.send_modal(ModalPersonalizar())


# ── /dni-info ─────────────────────────────────────────────────────────────────

@tree.command(name="dni-info", description="📊 Estadísticas del sistema de DNI del servidor")
async def cmd_dni_info(interaction: discord.Interaction):
    db       = load_db()
    total    = len(db)
    mx       = sum(1 for v in db.values() if v.get("pais") == "MX")
    us       = sum(1 for v in db.values() if v.get("pais") == "US")
    vip_cnt  = sum(1 for v in db.values() if any([v.get("lema"), v.get("banner_url"), v.get("custom_color")]))

    e = discord.Embed(title="📊  FRONTERA RP — REGISTRO CIVIL", color=0x1A1A2E)
    e.set_author(name="Frontera RP — Sistema DNI Dual v3.0", icon_url=logo(interaction.guild))
    e.set_thumbnail(url=logo(interaction.guild))
    e.add_field(name="🪪  Total DNIs",     value=f"```{total}```",    inline=True)
    e.add_field(name="🇲🇽  INE Mexicanos", value=f"```{mx}```",       inline=True)
    e.add_field(name="🇺🇸  DL Americanos", value=f"```{us}```",       inline=True)
    e.add_field(name="✨  DNIs VIP",       value=f"```{vip_cnt}```",  inline=True)
    e.add_field(name="📅  Fecha",          value=f"```{datetime.date.today().strftime('%d/%m/%Y')}```", inline=True)
    e.set_footer(text="Frontera RP  ·  Liberty County Roleplay", icon_url=logo(interaction.guild))
    await interaction.response.send_message(embed=e)


# ── /eliminar-dni ─────────────────────────────────────────────────────────────

@tree.command(name="eliminar-dni", description="🗑️ Elimina tu DNI del sistema (acción permanente)")
async def cmd_eliminar_dni(interaction: discord.Interaction):
    if not get_dni(interaction.user.id):
        await interaction.response.send_message("❌ No tienes un DNI registrado.", ephemeral=True)
        return

    e = discord.Embed(
        title="⚠️ ¿Confirmar eliminación?",
        description="Esta acción es **permanente** y no se puede deshacer.\n¿Seguro que deseas eliminar tu DNI de Frontera RP?",
        color=0xFF6B00
    )
    e.set_author(name="Frontera RP — Sistema DNI", icon_url=logo(interaction.guild))
    await interaction.response.send_message(embed=e, view=ConfirmarEliminar(), ephemeral=True)


class ConfirmarEliminar(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=30)

    @discord.ui.button(label="✅ Sí, eliminar", style=discord.ButtonStyle.danger)
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button):
        delete_dni(interaction.user.id)
        await interaction.response.edit_message(
            content="🗑️ Tu DNI ha sido eliminado del sistema de **Frontera RP**.",
            embed=None, view=None
        )

    @discord.ui.button(label="❌ Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="✅ Eliminación cancelada. Tu DNI sigue activo.",
            embed=None, view=None
        )


# ── /admin-dni ────────────────────────────────────────────────────────────────

@tree.command(name="admin-dni", description="🔧 [Admin] Elimina el DNI de cualquier usuario")
@app_commands.describe(usuario="El usuario cuyo DNI quieres eliminar")
@app_commands.checks.has_permissions(administrator=True)
async def cmd_admin_dni(interaction: discord.Interaction, usuario: discord.Member):
    if not get_dni(usuario.id):
        await interaction.response.send_message(
            f"❌ **{usuario.display_name}** no tiene un DNI registrado.", ephemeral=True
        )
        return
    delete_dni(usuario.id)
    await interaction.response.send_message(
        f"🗑️ DNI de **{usuario.display_name}** eliminado del sistema.", ephemeral=True
    )

@cmd_admin_dni.error
async def admin_error(interaction: discord.Interaction, error):
    await interaction.response.send_message("⛔ Solo administradores pueden usar este comando.", ephemeral=True)


# ─────────────────────────────────────────────────────────────────────────────
#  ARRANQUE
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    bot.run(TOKEN)
