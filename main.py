"""
╔══════════════════════════════════════════════════════════════════════════════╗
║          FRONTERA RP — SISTEMA DE DNI DUAL AVANZADO v2.0                   ║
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
import asyncio
import random
import string
from flask import Flask
import threading

# ─────────────────────────────────────────────────────────────────────────────
#  CONFIGURACIÓN
# ─────────────────────────────────────────────────────────────────────────────

TOKEN = os.environ.get("DISCORD_TOKEN", "TU_TOKEN_AQUI")
DB_FILE = "dni_database.json"

# Roles que pueden usar /personalizar-dni (VIP)
VIP_ROLES = ["VIP", "Donador", "Staff", "Administrador", "Moderador"]

# ─────────────────────────────────────────────────────────────────────────────
#  PALETA DE COLORES POR PAÍS
# ─────────────────────────────────────────────────────────────────────────────

COLORS = {
    "MX": {
        "primary":   0x006847,   # Verde bandera México
        "secondary": 0xCE1126,   # Rojo bandera México
        "accent":    0xFFFFFF,
        "gold":      0xD4AF37,
    },
    "US": {
        "primary":   0x002868,   # Azul bandera USA
        "secondary": 0xBF0A30,   # Rojo bandera USA
        "accent":    0xFFFFFF,
        "gold":      0xC0C0C0,
    }
}

# ─────────────────────────────────────────────────────────────────────────────
#  KEEP-ALIVE (Railway / Render)
# ─────────────────────────────────────────────────────────────────────────────

app = Flask(__name__)

@app.route("/")
def home():
    return "🛂 Frontera RP DNI Bot — Online"

def run_flask():
    app.run(host="0.0.0.0", port=8080)

threading.Thread(target=run_flask, daemon=True).start()

# ─────────────────────────────────────────────────────────────────────────────
#  BASE DE DATOS (JSON)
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
    db = load_db()
    return db.get(str(user_id))

def set_dni(user_id: int, dni_data: dict):
    db = load_db()
    db[str(user_id)] = dni_data
    save_db(db)

# ─────────────────────────────────────────────────────────────────────────────
#  UTILIDADES
# ─────────────────────────────────────────────────────────────────────────────

def calcular_edad(fecha_str: str) -> int | None:
    """Calcula la edad exacta a partir de una fecha en formato DD/MM/YYYY."""
    try:
        partes = fecha_str.strip().split("/")
        if len(partes) != 3:
            return None
        dia, mes, anio = int(partes[0]), int(partes[1]), int(partes[2])
        nacimiento = datetime.date(anio, mes, dia)
        hoy = datetime.date.today()
        edad = hoy.year - nacimiento.year - (
            (hoy.month, hoy.day) < (nacimiento.month, nacimiento.day)
        )
        return edad if edad >= 0 else None
    except Exception:
        return None

def generar_curp(nombre: str, apellido: str, fecha_str: str, sexo: str) -> str:
    """Genera una CURP simulada estilo INE México."""
    try:
        partes = fecha_str.strip().split("/")
        dia, mes, anio = partes[0], partes[1], partes[2][2:]
        inicial_nombre = nombre[0].upper() if nombre else "X"
        primera_vocal = next(
            (c for c in nombre[1:].upper() if c in "AEIOU"), "X"
        )
        inicial_apellido = apellido[0].upper() if apellido else "X"
        segunda_consonante = next(
            (c for c in apellido[1:].upper() if c not in "AEIOU"), "X"
        )
        sexo_letra = "H" if sexo.upper() in ["M", "MASCULINO", "MALE", "H", "HOMBRE"] else "M"
        sufijo = "".join(random.choices(string.ascii_uppercase + string.digits, k=2))
        curp = (
            f"{inicial_apellido}{primera_vocal}"
            f"{segunda_consonante}{inicial_nombre}"
            f"{anio}{mes}{dia}"
            f"{sexo_letra}NL{sufijo}"
        )
        return curp.upper()[:18]
    except Exception:
        return "XXXX000000HNLXX00"

def generar_dl_number() -> str:
    """Genera un número de Driver's License simulado estilo USA."""
    letra = random.choice(string.ascii_uppercase)
    numeros = "".join(random.choices(string.digits, k=7))
    return f"{letra}{numeros}"

def generar_folio_mx() -> str:
    """Genera un folio/clave de elector simulado."""
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=18))

async def get_roblox_avatar(username: str) -> str | None:
    """Obtiene la URL del thumbnail del avatar de Roblox dado el username."""
    try:
        async with aiohttp.ClientSession() as session:
            # Paso 1: Obtener el User ID
            url_user = f"https://users.roblox.com/v1/usernames/users"
            payload = {"usernames": [username], "excludeBannedUsers": False}
            async with session.post(url_user, json=payload) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                users = data.get("data", [])
                if not users:
                    return None
                user_id = users[0]["id"]

            # Paso 2: Obtener el thumbnail
            url_thumb = (
                f"https://thumbnails.roblox.com/v1/users/avatar-headshot"
                f"?userIds={user_id}&size=420x420&format=Png&isCircular=false"
            )
            async with session.get(url_thumb) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                thumbs = data.get("data", [])
                if not thumbs:
                    return None
                return thumbs[0].get("imageUrl")
    except Exception:
        return None

def tiene_rol_vip(member: discord.Member) -> bool:
    role_names = [r.name for r in member.roles]
    return any(r in role_names for r in VIP_ROLES)

# ─────────────────────────────────────────────────────────────────────────────
#  EMBEDS — CARA FRONTAL
# ─────────────────────────────────────────────────────────────────────────────

def build_embed_frente_mx(dni: dict, avatar_url: str | None) -> discord.Embed:
    """Construye el embed de la cara frontal del DNI Mexicano (estilo INE)."""
    color = int(dni.get("custom_color", hex(COLORS["MX"]["primary"])), 16)
    
    embed = discord.Embed(
        title="",
        color=color
    )

    # ── Header decorativo ──
    embed.set_author(
        name="🇲🇽  INSTITUTO NACIONAL ELECTORAL  ·  CREDENCIAL PARA VOTAR",
        icon_url="https://upload.wikimedia.org/wikipedia/commons/thumb/f/fc/Flag_of_Mexico.svg/320px-Flag_of_Mexico.svg.png"
    )

    # Línea divisoria visual
    embed.description = (
        "```\n"
        "┌─────────────────────────────────────────┐\n"
        "│   C R E D E N C I A L    P A R A       │\n"
        "│          V O T A R  ·  I N E            │\n"
        "│                                         │\n"
        f"│  ESTADOS UNIDOS MEXICANOS  ·  FRONTERA RP│\n"
        "└─────────────────────────────────────────┘\n"
        "```"
    )

    nombre_completo = f"{dni['nombre']} {dni['apellidos']}"
    embed.add_field(
        name="👤  NOMBRE COMPLETO",
        value=f"```{nombre_completo.upper()}```",
        inline=False
    )
    embed.add_field(
        name="📅  FECHA DE NACIMIENTO",
        value=f"```{dni['fecha_nacimiento']}```",
        inline=True
    )
    embed.add_field(
        name="🔢  EDAD",
        value=f"```{dni['edad']} años```",
        inline=True
    )
    embed.add_field(
        name="⚧  SEXO",
        value=f"```{dni['sexo']}```",
        inline=True
    )
    embed.add_field(
        name="💼  OCUPACIÓN",
        value=f"```{dni['ocupacion']}```",
        inline=True
    )
    embed.add_field(
        name="🏙️  LUGAR DE NACIMIENTO",
        value=f"```{dni['lugar_nacimiento']}```",
        inline=True
    )
    embed.add_field(
        name="🎮  USUARIO ROBLOX",
        value=f"```{dni['roblox_username']}```",
        inline=True
    )

    # CURP
    embed.add_field(
        name="🔐  CURP",
        value=f"```{dni.get('curp', '—')}```",
        inline=False
    )

    # Folio en footer
    embed.set_footer(
        text=f"🗳️ Clave de Elector: {dni.get('folio_mx', '—')}  •  FRONTERA RP",
        icon_url="https://upload.wikimedia.org/wikipedia/commons/thumb/f/fc/Flag_of_Mexico.svg/20px-Flag_of_Mexico.svg.png"
    )

    if avatar_url:
        embed.set_thumbnail(url=avatar_url)

    if dni.get("banner_url"):
        embed.set_image(url=dni["banner_url"])

    if dni.get("lema"):
        embed.add_field(
            name="✨  LEMA PERSONAL",
            value=f"*\"{dni['lema']}\"*",
            inline=False
        )

    return embed


def build_embed_frente_us(dni: dict, avatar_url: str | None) -> discord.Embed:
    """Construye el embed de la cara frontal del Driver's License USA."""
    color = int(dni.get("custom_color", hex(COLORS["US"]["primary"])), 16)

    embed = discord.Embed(color=color)

    embed.set_author(
        name="🇺🇸  STATE OF NEW LIBERTY  ·  DRIVER LICENSE",
        icon_url="https://upload.wikimedia.org/wikipedia/en/thumb/a/a4/Flag_of_the_United_States.svg/320px-Flag_of_the_United_States.svg.png"
    )

    estado = dni.get("lugar_nacimiento", "New Liberty").upper()
    embed.description = (
        "```\n"
        "┌─────────────────────────────────────────┐\n"
        f"│       STATE OF NEW LIBERTY — DL         │\n"
        "│         FRONTERA RP  ·  USA SIDE         │\n"
        "│─────────────────────────────────────────│\n"
        f"│  DRIVER LICENSE  #{dni.get('dl_number', '—')}         │\n"
        "└─────────────────────────────────────────┘\n"
        "```"
    )

    nombre_completo = f"{dni['nombre']} {dni['apellidos']}"
    embed.add_field(
        name="👤  FULL NAME",
        value=f"```{nombre_completo.upper()}```",
        inline=False
    )
    embed.add_field(
        name="📅  DATE OF BIRTH",
        value=f"```{dni['fecha_nacimiento']}```",
        inline=True
    )
    embed.add_field(
        name="🔢  AGE",
        value=f"```{dni['edad']} yrs```",
        inline=True
    )
    embed.add_field(
        name="⚧  SEX",
        value=f"```{dni['sexo']}```",
        inline=True
    )
    embed.add_field(
        name="💼  OCCUPATION",
        value=f"```{dni['ocupacion']}```",
        inline=True
    )
    embed.add_field(
        name="🏙️  CITY OF BIRTH",
        value=f"```{dni['lugar_nacimiento']}```",
        inline=True
    )
    embed.add_field(
        name="🎮  ROBLOX USER",
        value=f"```{dni['roblox_username']}```",
        inline=True
    )
    embed.add_field(
        name="🪪  LICENSE NUMBER",
        value=f"```{dni.get('dl_number', '—')}```",
        inline=False
    )

    exp_year = datetime.date.today().year + 4
    embed.set_footer(
        text=f"🗓️ EXP: {exp_year}  •  CLASS: C  •  FRONTERA RP  •  New Liberty DMV",
        icon_url="https://upload.wikimedia.org/wikipedia/en/thumb/a/a4/Flag_of_the_United_States.svg/20px-Flag_of_the_United_States.svg.png"
    )

    if avatar_url:
        embed.set_thumbnail(url=avatar_url)

    if dni.get("banner_url"):
        embed.set_image(url=dni["banner_url"])

    if dni.get("lema"):
        embed.add_field(
            name="✨  PERSONAL MOTTO",
            value=f"*\"{dni['lema']}\"*",
            inline=False
        )

    return embed


# ─────────────────────────────────────────────────────────────────────────────
#  EMBEDS — CARA REVERSO
# ─────────────────────────────────────────────────────────────────────────────

def _barcode(seed: str) -> str:
    """Genera un 'código de barras' ASCII decorativo."""
    random.seed(seed)
    bar = ""
    for _ in range(32):
        bar += random.choice(["█", "▌", "│", "▐", "║", "▏"])
    return bar


def build_embed_reverso_mx(dni: dict) -> discord.Embed:
    """Cara trasera del DNI Mexicano."""
    color = int(dni.get("custom_color", hex(COLORS["MX"]["secondary"])), 16)

    embed = discord.Embed(color=color)
    embed.set_author(
        name="🇲🇽  INE — REVERSO DE CREDENCIAL  ·  FRONTERA RP",
        icon_url="https://upload.wikimedia.org/wikipedia/commons/thumb/f/fc/Flag_of_Mexico.svg/320px-Flag_of_Mexico.svg.png"
    )

    barcode = _barcode(dni.get("curp", "FRONTERA"))
    embed.description = (
        "```\n"
        "  ╔══════════════════════════════════════╗\n"
        "  ║   DATOS ADICIONALES / REVERSO        ║\n"
        "  ╚══════════════════════════════════════╝\n"
        "```"
    )

    embed.add_field(
        name="💑  ESTADO CIVIL",
        value=f"```{dni.get('estado_civil', '—')}```",
        inline=True
    )
    embed.add_field(
        name="🩸  TIPO DE SANGRE",
        value=f"```{dni.get('tipo_sangre', '—')}```",
        inline=True
    )
    embed.add_field(
        name="🆔  SECCIÓN ELECTORAL",
        value=f"```{random.randint(1000, 9999)}```",
        inline=True
    )

    embed.add_field(
        name="📋  CURP COMPLETA",
        value=f"```{dni.get('curp', '—')}```",
        inline=False
    )

    # Código de barras simulado
    embed.add_field(
        name="▦  CÓDIGO DE BARRAS",
        value=f"```{barcode}```",
        inline=False
    )

    # Firmas autoridades
    embed.add_field(
        name="✍️  FIRMAS DE AUTORIDAD",
        value=(
            "```\n"
            f"Director General INE (RP):  {'_' * 20}\n"
            f"Secretario Municipal:       {'_' * 20}\n"
            f"Autoridad Frontera RP:      {'_' * 20}\n"
            "```"
        ),
        inline=False
    )

    # Leyenda legal simulada
    embed.add_field(
        name="⚖️  LEYENDA LEGAL",
        value=(
            "*Esta credencial es propiedad del Instituto Nacional Electoral (simulado). "
            "Su uso está restringido al servidor de roleplay Frontera RP. "
            "Cualquier falsificación será sancionada conforme a las reglas del servidor.*"
        ),
        inline=False
    )

    embed.set_footer(
        text=f"🔏 Folio: {dni.get('folio_mx', '—')}  •  Emitida: {dni.get('fecha_creacion', '—')}  •  FRONTERA RP"
    )
    return embed


def build_embed_reverso_us(dni: dict) -> discord.Embed:
    """Cara trasera del Driver's License USA."""
    color = int(dni.get("custom_color", hex(COLORS["US"]["secondary"])), 16)

    embed = discord.Embed(color=color)
    embed.set_author(
        name="🇺🇸  NEW LIBERTY DMV — BACK OF LICENSE  ·  FRONTERA RP",
        icon_url="https://upload.wikimedia.org/wikipedia/en/thumb/a/a4/Flag_of_the_United_States.svg/320px-Flag_of_the_United_States.svg.png"
    )

    barcode = _barcode(dni.get("dl_number", "FRONTERA"))
    embed.description = (
        "```\n"
        "  ╔══════════════════════════════════════╗\n"
        "  ║   ADDITIONAL INFORMATION / REVERSE  ║\n"
        "  ╚══════════════════════════════════════╝\n"
        "```"
    )

    embed.add_field(
        name="💑  MARITAL STATUS",
        value=f"```{dni.get('estado_civil', '—')}```",
        inline=True
    )
    embed.add_field(
        name="🩸  BLOOD TYPE",
        value=f"```{dni.get('tipo_sangre', '—')}```",
        inline=True
    )

    restricciones = ["CORRECTIVE LENSES", "NONE", "DAYLIGHT ONLY"]
    embed.add_field(
        name="🚫  RESTRICTIONS",
        value=f"```{random.choice(restricciones)}```",
        inline=True
    )

    embed.add_field(
        name="🪪  LICENSE CLASS",
        value=f"```CLASS C — NON-COMMERCIAL```",
        inline=True
    )
    embed.add_field(
        name="👁️  EYE COLOR",
        value=f"```{'BRN' if random.random() > 0.5 else 'BLU'}```",
        inline=True
    )
    embed.add_field(
        name="📏  HEIGHT",
        value=f"```{random.randint(5, 6)}' {random.randint(0, 11)}\"```",
        inline=True
    )

    # PDF417 simulado
    embed.add_field(
        name="▦  PDF417 BARCODE",
        value=f"```{barcode}```",
        inline=False
    )

    # Firmas
    embed.add_field(
        name="✍️  AUTHORITY SIGNATURES",
        value=(
            "```\n"
            f"DMV Director (RP):          {'_' * 20}\n"
            f"State Secretary:            {'_' * 20}\n"
            f"Frontera RP Authority:      {'_' * 20}\n"
            "```"
        ),
        inline=False
    )

    embed.add_field(
        name="⚖️  LEGAL NOTICE",
        value=(
            "*This document is simulated property of the New Liberty DMV for use in Frontera RP only. "
            "Any reproduction or misuse will be penalized under server rules.*"
        ),
        inline=False
    )

    exp_year = datetime.date.today().year + 4
    embed.set_footer(
        text=f"🔏 DL#: {dni.get('dl_number', '—')}  •  EXP: {exp_year}  •  FRONTERA RP  •  New Liberty"
    )
    return embed

# ─────────────────────────────────────────────────────────────────────────────
#  VIEW CON BOTONES (Frente / Reverso)
# ─────────────────────────────────────────────────────────────────────────────

class DNIView(discord.ui.View):
    def __init__(self, dni: dict, avatar_url: str | None, owner_id: int):
        super().__init__(timeout=300)
        self.dni = dni
        self.avatar_url = avatar_url
        self.owner_id = owner_id
        self.cara_actual = "frente"

    def _build_embed(self) -> discord.Embed:
        pais = self.dni.get("pais", "MX")
        if self.cara_actual == "frente":
            if pais == "MX":
                return build_embed_frente_mx(self.dni, self.avatar_url)
            else:
                return build_embed_frente_us(self.dni, self.avatar_url)
        else:
            if pais == "MX":
                return build_embed_reverso_mx(self.dni)
            else:
                return build_embed_reverso_us(self.dni)

    @discord.ui.button(label="🪪 Ver Frente", style=discord.ButtonStyle.success)
    async def ver_frente(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.cara_actual = "frente"
        button.disabled = True
        self.ver_reverso.disabled = False
        await interaction.response.edit_message(embed=self._build_embed(), view=self)

    @discord.ui.button(label="🔄 Ver Reverso", style=discord.ButtonStyle.primary)
    async def ver_reverso(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.cara_actual = "reverso"
        button.disabled = True
        self.ver_frente.disabled = False
        await interaction.response.edit_message(embed=self._build_embed(), view=self)

    @discord.ui.button(label="🗑️ Cerrar", style=discord.ButtonStyle.danger)
    async def cerrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "⛔ Solo quien usó el comando puede cerrar esto.", ephemeral=True
            )
            return
        await interaction.message.delete()

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

# ─────────────────────────────────────────────────────────────────────────────
#  MODALES
# ─────────────────────────────────────────────────────────────────────────────

class ModalDNI_MX(discord.ui.Modal, title="🇲🇽 Crear Credencial INE — Frontera RP"):
    nombre = discord.ui.TextInput(
        label="Nombre(s)",
        placeholder="Ej: Carlos Alejandro",
        max_length=50
    )
    apellidos = discord.ui.TextInput(
        label="Apellido(s)",
        placeholder="Ej: Ramírez Domínguez",
        max_length=60
    )
    fecha_nacimiento = discord.ui.TextInput(
        label="Fecha de Nacimiento (DD/MM/YYYY)",
        placeholder="Ej: 15/03/1995",
        max_length=10
    )
    ocupacion = discord.ui.TextInput(
        label="Ocupación / Profesión",
        placeholder="Ej: Mecánico, Policía, Médico...",
        max_length=60
    )
    lugar_nacimiento = discord.ui.TextInput(
        label="Lugar de Nacimiento",
        placeholder="Ej: Ciudad de México, Jalisco...",
        max_length=60
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            "✅ Datos recibidos. Ahora selecciona tu **Sexo, Estado Civil y Tipo de Sangre**:",
            ephemeral=True,
            view=SelectMenuView_MX(
                nombre=self.nombre.value,
                apellidos=self.apellidos.value,
                fecha_nacimiento=self.fecha_nacimiento.value,
                ocupacion=self.ocupacion.value,
                lugar_nacimiento=self.lugar_nacimiento.value,
            )
        )


class ModalDNI_US(discord.ui.Modal, title="🇺🇸 Create Driver License — Frontera RP"):
    nombre = discord.ui.TextInput(
        label="First Name",
        placeholder="Ex: John Michael",
        max_length=50
    )
    apellidos = discord.ui.TextInput(
        label="Last Name",
        placeholder="Ex: Williams",
        max_length=60
    )
    fecha_nacimiento = discord.ui.TextInput(
        label="Date of Birth (DD/MM/YYYY)",
        placeholder="Ex: 22/07/1990",
        max_length=10
    )
    ocupacion = discord.ui.TextInput(
        label="Occupation",
        placeholder="Ex: Police Officer, Mechanic, Nurse...",
        max_length=60
    )
    lugar_nacimiento = discord.ui.TextInput(
        label="City of Birth",
        placeholder="Ex: New Liberty City, Los Angeles...",
        max_length=60
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            "✅ Data received. Now select your **Sex, Marital Status & Blood Type**:",
            ephemeral=True,
            view=SelectMenuView_US(
                nombre=self.nombre.value,
                apellidos=self.apellidos.value,
                fecha_nacimiento=self.fecha_nacimiento.value,
                ocupacion=self.ocupacion.value,
                lugar_nacimiento=self.lugar_nacimiento.value,
            )
        )


class ModalPersonalizar(discord.ui.Modal, title="✨ Personalizar mi DNI — VIP"):
    color_hex = discord.ui.TextInput(
        label="Color del Embed (Hex sin #)",
        placeholder="Ej: FF5733  |  dejar vacío para no cambiar",
        required=False,
        max_length=6
    )
    banner_url = discord.ui.TextInput(
        label="URL de Banner/Fondo (imagen)",
        placeholder="https://... (dejar vacío para no cambiar)",
        required=False,
        max_length=300
    )
    lema = discord.ui.TextInput(
        label="Lema / Frase de tu personaje",
        placeholder="Ej: 'La ley es la ley, siempre.'",
        required=False,
        max_length=120
    )
    roblox_username = discord.ui.TextInput(
        label="Actualizar usuario de Roblox",
        placeholder="Tu nombre en Roblox (dejar vacío para no cambiar)",
        required=False,
        max_length=50
    )

    async def on_submit(self, interaction: discord.Interaction):
        dni = get_dni(interaction.user.id)
        if not dni:
            await interaction.response.send_message(
                "❌ No tienes un DNI creado aún. Usa `/crear-dni` primero.",
                ephemeral=True
            )
            return

        if self.color_hex.value.strip():
            try:
                int(self.color_hex.value.strip(), 16)
                dni["custom_color"] = "0x" + self.color_hex.value.strip().upper()
            except ValueError:
                pass

        if self.banner_url.value.strip():
            dni["banner_url"] = self.banner_url.value.strip()

        if self.lema.value.strip():
            dni["lema"] = self.lema.value.strip()

        if self.roblox_username.value.strip():
            dni["roblox_username"] = self.roblox_username.value.strip()

        set_dni(interaction.user.id, dni)
        await interaction.response.send_message(
            "✅ ¡Tu DNI ha sido personalizado con éxito! Usa `/ver-dni` para verlo.",
            ephemeral=True
        )

# ─────────────────────────────────────────────────────────────────────────────
#  SELECT MENUS (Estado Civil / Sangre / Sexo)
# ─────────────────────────────────────────────────────────────────────────────

OPCIONES_ESTADO_CIVIL = [
    discord.SelectOption(label="Soltero/a",         value="Soltero/a",         emoji="💔"),
    discord.SelectOption(label="Casado/a",          value="Casado/a",          emoji="💍"),
    discord.SelectOption(label="Divorciado/a",      value="Divorciado/a",      emoji="📜"),
    discord.SelectOption(label="Viudo/a",           value="Viudo/a",           emoji="🕊️"),
    discord.SelectOption(label="Unión Libre",       value="Unión Libre",       emoji="🤝"),
]

OPCIONES_SANGRE = [
    discord.SelectOption(label="A+",  value="A+",  emoji="🩸"),
    discord.SelectOption(label="A-",  value="A-",  emoji="🩸"),
    discord.SelectOption(label="B+",  value="B+",  emoji="🩸"),
    discord.SelectOption(label="B-",  value="B-",  emoji="🩸"),
    discord.SelectOption(label="AB+", value="AB+", emoji="🩸"),
    discord.SelectOption(label="AB-", value="AB-", emoji="🩸"),
    discord.SelectOption(label="O+",  value="O+",  emoji="🩸"),
    discord.SelectOption(label="O-",  value="O-",  emoji="🩸"),
]

OPCIONES_SEXO = [
    discord.SelectOption(label="Masculino", value="Masculino", emoji="👨"),
    discord.SelectOption(label="Femenino",  value="Femenino",  emoji="👩"),
]

OPCIONES_ROBLOX = discord.ui.TextInput(
    label="Usuario de Roblox",
    placeholder="Tu nombre de usuario en Roblox",
    max_length=50
)


class SelectMenuView_MX(discord.ui.View):
    def __init__(self, nombre, apellidos, fecha_nacimiento, ocupacion, lugar_nacimiento):
        super().__init__(timeout=180)
        self.nombre = nombre
        self.apellidos = apellidos
        self.fecha_nacimiento = fecha_nacimiento
        self.ocupacion = ocupacion
        self.lugar_nacimiento = lugar_nacimiento
        self.sexo = None
        self.estado_civil = None
        self.tipo_sangre = None

    @discord.ui.select(placeholder="⚧ Selecciona tu Sexo", options=OPCIONES_SEXO)
    async def sel_sexo(self, interaction: discord.Interaction, select: discord.ui.Select):
        self.sexo = select.values[0]
        await interaction.response.send_message(
            f"✅ Sexo registrado: **{self.sexo}**", ephemeral=True
        )
        await self._check_completado(interaction)

    @discord.ui.select(placeholder="💑 Estado Civil", options=OPCIONES_ESTADO_CIVIL)
    async def sel_civil(self, interaction: discord.Interaction, select: discord.ui.Select):
        self.estado_civil = select.values[0]
        await interaction.response.send_message(
            f"✅ Estado civil registrado: **{self.estado_civil}**", ephemeral=True
        )
        await self._check_completado(interaction)

    @discord.ui.select(placeholder="🩸 Tipo de Sangre", options=OPCIONES_SANGRE)
    async def sel_sangre(self, interaction: discord.Interaction, select: discord.ui.Select):
        self.tipo_sangre = select.values[0]
        await interaction.response.send_message(
            f"✅ Tipo de sangre registrado: **{self.tipo_sangre}**", ephemeral=True
        )
        await self._check_completado(interaction)

    async def _check_completado(self, interaction: discord.Interaction):
        if not (self.sexo and self.estado_civil and self.tipo_sangre):
            return
        # Deshabilitar todos los selects para evitar doble envío
        for item in self.children:
            item.disabled = True
        await interaction.message.edit(view=self)
        # Enviar siguiente paso via followup (la interacción ya fue respondida arriba)
        await interaction.followup.send(
            "🎮 Último paso: introduce tu **usuario de Roblox** para obtener tu avatar.",
            ephemeral=True,
            view=RobloxUsernameView(
                pais="MX",
                nombre=self.nombre,
                apellidos=self.apellidos,
                fecha_nacimiento=self.fecha_nacimiento,
                ocupacion=self.ocupacion,
                lugar_nacimiento=self.lugar_nacimiento,
                sexo=self.sexo,
                estado_civil=self.estado_civil,
                tipo_sangre=self.tipo_sangre,
            )
        )


class SelectMenuView_US(discord.ui.View):
    def __init__(self, nombre, apellidos, fecha_nacimiento, ocupacion, lugar_nacimiento):
        super().__init__(timeout=180)
        self.nombre = nombre
        self.apellidos = apellidos
        self.fecha_nacimiento = fecha_nacimiento
        self.ocupacion = ocupacion
        self.lugar_nacimiento = lugar_nacimiento
        self.sexo = None
        self.estado_civil = None
        self.tipo_sangre = None

    @discord.ui.select(
        placeholder="⚧ Select your Sex",
        options=[
            discord.SelectOption(label="Male",   value="Male",   emoji="👨"),
            discord.SelectOption(label="Female", value="Female", emoji="👩"),
        ]
    )
    async def sel_sexo(self, interaction: discord.Interaction, select: discord.ui.Select):
        self.sexo = select.values[0]
        await interaction.response.send_message(
            f"✅ Sex registered: **{self.sexo}**", ephemeral=True
        )
        await self._check_completado(interaction)

    @discord.ui.select(
        placeholder="💑 Marital Status",
        options=[
            discord.SelectOption(label="Single",    value="Single",    emoji="💔"),
            discord.SelectOption(label="Married",   value="Married",   emoji="💍"),
            discord.SelectOption(label="Divorced",  value="Divorced",  emoji="📜"),
            discord.SelectOption(label="Widowed",   value="Widowed",   emoji="🕊️"),
            discord.SelectOption(label="Common Law", value="Common Law", emoji="🤝"),
        ]
    )
    async def sel_civil(self, interaction: discord.Interaction, select: discord.ui.Select):
        self.estado_civil = select.values[0]
        await interaction.response.send_message(
            f"✅ Marital status: **{self.estado_civil}**", ephemeral=True
        )
        await self._check_completado(interaction)

    @discord.ui.select(placeholder="🩸 Blood Type", options=OPCIONES_SANGRE)
    async def sel_sangre(self, interaction: discord.Interaction, select: discord.ui.Select):
        self.tipo_sangre = select.values[0]
        await interaction.response.send_message(
            f"✅ Blood type: **{self.tipo_sangre}**", ephemeral=True
        )
        await self._check_completado(interaction)

    async def _check_completado(self, interaction: discord.Interaction):
        if not (self.sexo and self.estado_civil and self.tipo_sangre):
            return
        for item in self.children:
            item.disabled = True
        await interaction.message.edit(view=self)
        await interaction.followup.send(
            "🎮 Last step: enter your **Roblox username** to fetch your avatar.",
            ephemeral=True,
            view=RobloxUsernameView(
                pais="US",
                nombre=self.nombre,
                apellidos=self.apellidos,
                fecha_nacimiento=self.fecha_nacimiento,
                ocupacion=self.ocupacion,
                lugar_nacimiento=self.lugar_nacimiento,
                sexo=self.sexo,
                estado_civil=self.estado_civil,
                tipo_sangre=self.tipo_sangre,
            )
        )


class RobloxUsernameView(discord.ui.View):
    """Vista con botón para introducir el username de Roblox via modal."""

    def __init__(self, pais, nombre, apellidos, fecha_nacimiento,
                 ocupacion, lugar_nacimiento, sexo, estado_civil, tipo_sangre):
        super().__init__(timeout=180)
        self.pais = pais
        self.nombre = nombre
        self.apellidos = apellidos
        self.fecha_nacimiento = fecha_nacimiento
        self.ocupacion = ocupacion
        self.lugar_nacimiento = lugar_nacimiento
        self.sexo = sexo
        self.estado_civil = estado_civil
        self.tipo_sangre = tipo_sangre

    @discord.ui.button(label="🎮 Introducir usuario de Roblox", style=discord.ButtonStyle.success)
    async def btn_roblox(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = RobloxModal(
            pais=self.pais,
            nombre=self.nombre,
            apellidos=self.apellidos,
            fecha_nacimiento=self.fecha_nacimiento,
            ocupacion=self.ocupacion,
            lugar_nacimiento=self.lugar_nacimiento,
            sexo=self.sexo,
            estado_civil=self.estado_civil,
            tipo_sangre=self.tipo_sangre,
        )
        await interaction.response.send_modal(modal)


class RobloxModal(discord.ui.Modal, title="🎮 Usuario de Roblox"):
    roblox_username = discord.ui.TextInput(
        label="Nombre de Usuario en Roblox",
        placeholder="Ej: xXCool_PlayerXx",
        max_length=50
    )

    def __init__(self, pais, nombre, apellidos, fecha_nacimiento,
                 ocupacion, lugar_nacimiento, sexo, estado_civil, tipo_sangre):
        super().__init__()
        self.pais = pais
        self.nombre = nombre
        self.apellidos = apellidos
        self.fecha_nacimiento = fecha_nacimiento
        self.ocupacion = ocupacion
        self.lugar_nacimiento = lugar_nacimiento
        self.sexo = sexo
        self.estado_civil = estado_civil
        self.tipo_sangre = tipo_sangre

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        # Calcular edad
        edad = calcular_edad(self.fecha_nacimiento)
        if edad is None:
            await interaction.followup.send(
                "❌ Fecha de nacimiento inválida. Usa el formato **DD/MM/YYYY**.",
                ephemeral=True
            )
            return

        if edad < 0 or edad > 120:
            await interaction.followup.send(
                "❌ La edad calculada no es válida. Revisa tu fecha de nacimiento.",
                ephemeral=True
            )
            return

        roblox_user = self.roblox_username.value.strip()

        # Construir objeto DNI
        hoy = datetime.date.today().strftime("%d/%m/%Y")
        dni_data = {
            "pais": self.pais,
            "nombre": self.nombre,
            "apellidos": self.apellidos,
            "fecha_nacimiento": self.fecha_nacimiento,
            "edad": edad,
            "sexo": self.sexo,
            "ocupacion": self.ocupacion,
            "lugar_nacimiento": self.lugar_nacimiento,
            "estado_civil": self.estado_civil,
            "tipo_sangre": self.tipo_sangre,
            "roblox_username": roblox_user,
            "fecha_creacion": hoy,
            "custom_color": None,
            "banner_url": None,
            "lema": None,
        }

        if self.pais == "MX":
            dni_data["curp"] = generar_curp(
                self.nombre, self.apellidos, self.fecha_nacimiento, self.sexo
            )
            dni_data["folio_mx"] = generar_folio_mx()
        else:
            dni_data["dl_number"] = generar_dl_number()

        set_dni(interaction.user.id, dni_data)

        pais_label = "🇲🇽 Credencial INE Mexicana" if self.pais == "MX" else "🇺🇸 Driver's License USA"
        await interaction.followup.send(
            f"✅ ¡Tu **{pais_label}** ha sido creada exitosamente!\n"
            f"Usa `/ver-dni` para verla con tu avatar de Roblox.",
            ephemeral=True
        )


# ─────────────────────────────────────────────────────────────────────────────
#  VIEW SELECTOR DE PAÍS
# ─────────────────────────────────────────────────────────────────────────────

class PaisSelector(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=120)

    @discord.ui.button(
        label="🇲🇽 Credencial INE (México)",
        style=discord.ButtonStyle.success,
    )
    async def crear_mx(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalDNI_MX())

    @discord.ui.button(
        label="🇺🇸 Driver's License (USA)",
        style=discord.ButtonStyle.primary,
    )
    async def crear_us(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalDNI_US())


# ─────────────────────────────────────────────────────────────────────────────
#  BOT & COMANDOS
# ─────────────────────────────────────────────────────────────────────────────

intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree


@bot.event
async def on_ready():
    await tree.sync()
    print(f"✅ Frontera RP DNI Bot conectado como {bot.user} ({bot.user.id})")
    print(f"   Servidores: {len(bot.guilds)}")


# ── /crear-dni ──────────────────────────────────────────────────────────────

@tree.command(name="crear-dni", description="🪪 Crea tu DNI de Frontera RP (México 🇲🇽 o USA 🇺🇸)")
async def crear_dni(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🛂  FRONTERA RP — SISTEMA DE IDENTIFICACIÓN DUAL",
        description=(
            "Bienvenido al sistema de documentación de identidad.\n\n"
            "Selecciona el **lado de la frontera** donde vas a rolear para generar tu credencial:\n\n"
            "🇲🇽 **Lado Mexicano** → Credencial de Elector (INE)\n"
            "🇺🇸 **Lado Americano** → Driver's License del Estado\n\n"
            "*Cada DNI tiene un diseño único, campos distintos y lógica de datos diferente.*"
        ),
        color=0x2B2D31
    )
    embed.set_footer(text="Frontera RP  •  Sistema de DNI Dual v2.0  •  Liberty County RP")
    await interaction.response.send_message(
        embed=embed,
        view=PaisSelector(),
        ephemeral=True
    )


# ── /ver-dni ─────────────────────────────────────────────────────────────────

@tree.command(name="ver-dni", description="🪪 Muestra el DNI de un usuario con foto de Roblox")
@app_commands.describe(usuario="El usuario de Discord cuyo DNI quieres ver (dejar vacío = el tuyo)")
async def ver_dni(interaction: discord.Interaction, usuario: discord.Member = None):
    await interaction.response.defer()

    target = usuario or interaction.user
    dni = get_dni(target.id)

    if not dni:
        nombre = target.display_name
        await interaction.followup.send(
            f"❌ **{nombre}** no tiene un DNI registrado en Frontera RP.\n"
            f"Usa `/crear-dni` para crear uno.",
            ephemeral=True
        )
        return

    # Obtener avatar de Roblox
    avatar_url = None
    roblox_user = dni.get("roblox_username", "")
    if roblox_user:
        avatar_url = await get_roblox_avatar(roblox_user)

    pais = dni.get("pais", "MX")
    if pais == "MX":
        embed = build_embed_frente_mx(dni, avatar_url)
    else:
        embed = build_embed_frente_us(dni, avatar_url)

    view = DNIView(dni=dni, avatar_url=avatar_url, owner_id=interaction.user.id)
    view.ver_frente.disabled = True  # Ya estamos en frente

    await interaction.followup.send(embed=embed, view=view)


# ── /personalizar-dni ────────────────────────────────────────────────────────

@tree.command(
    name="personalizar-dni",
    description="✨ [VIP] Personaliza el color, banner y lema de tu DNI"
)
async def personalizar_dni(interaction: discord.Interaction):
    if not tiene_rol_vip(interaction.user):
        await interaction.response.send_message(
            "⛔ Este comando es exclusivo para usuarios **VIP / Donadores / Staff**.\n"
            "Contacta a la administración del servidor para obtener acceso.",
            ephemeral=True
        )
        return

    dni = get_dni(interaction.user.id)
    if not dni:
        await interaction.response.send_message(
            "❌ No tienes un DNI creado. Usa `/crear-dni` primero.",
            ephemeral=True
        )
        return

    await interaction.response.send_modal(ModalPersonalizar())


# ── /dni-info ────────────────────────────────────────────────────────────────

@tree.command(name="dni-info", description="ℹ️ Muestra estadísticas del sistema de DNI del servidor")
async def dni_info(interaction: discord.Interaction):
    db = load_db()
    total = len(db)
    mx_count = sum(1 for v in db.values() if v.get("pais") == "MX")
    us_count = sum(1 for v in db.values() if v.get("pais") == "US")
    vip_count = sum(1 for v in db.values() if v.get("lema") or v.get("banner_url") or v.get("custom_color"))

    embed = discord.Embed(
        title="📊  FRONTERA RP — ESTADÍSTICAS DE IDENTIFICACIÓN",
        color=0x2B2D31
    )
    embed.add_field(name="🪪  DNIs Registrados",  value=f"```{total}```",     inline=True)
    embed.add_field(name="🇲🇽  INE Mexicanos",    value=f"```{mx_count}```",  inline=True)
    embed.add_field(name="🇺🇸  DL Americanos",    value=f"```{us_count}```",  inline=True)
    embed.add_field(name="✨  DNIs VIP",          value=f"```{vip_count}```", inline=True)
    embed.set_footer(text="Frontera RP  •  Sistema de DNI Dual v2.0")
    await interaction.response.send_message(embed=embed)


# ── /eliminar-dni ─────────────────────────────────────────────────────────────

@tree.command(name="eliminar-dni", description="🗑️ Elimina tu DNI de Frontera RP (acción permanente)")
async def eliminar_dni(interaction: discord.Interaction):
    dni = get_dni(interaction.user.id)
    if not dni:
        await interaction.response.send_message(
            "❌ No tienes un DNI registrado.",
            ephemeral=True
        )
        return

    db = load_db()
    del db[str(interaction.user.id)]
    save_db(db)

    await interaction.response.send_message(
        "🗑️ Tu DNI ha sido eliminado exitosamente del sistema de Frontera RP.",
        ephemeral=True
    )


# ─────────────────────────────────────────────────────────────────────────────
#  ARRANQUE
# ─────────────────────────────────────────────────────────────────────────────

import os

# Asegúrate de que esta línea exista arriba en tu código:
TOKEN = os.getenv("TOKEN")

if __name__ == "__main__":
    bot.run(TOKEN)
