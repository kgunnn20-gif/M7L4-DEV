import discord
from discord import app_commands
from discord.ext import commands
import json
import os
import re
print("meraba...")
TOKEN = "tokeniyazın"  # Buraya kendi bot tokeninizi yazın

DATA_FILE = "anket_data.json"

intents = discord.Intents.default()
intents.message_content = True  # mesaj içeriğini okuyup saymak için
bot = commands.Bot(command_prefix="!", intents=intents)

# -------------------- Veri --------------------

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

data = load_data()

def get_guild_settings(guild_id: int):
    gid = str(guild_id)
    if gid not in data:
        data[gid] = {
            "word1": "",
            "word2": "",
            "count1": 0,
            "count2": 0
        }
    return data[gid]

def count_keyword(text: str, keyword: str) -> int:
    if not keyword:
        return 0
    # kelimeyi/ifadeyi tam eşleşmeye yakın sayar
    pattern = re.compile(r"(?<!\w)" + re.escape(keyword) + r"(?!\w)", re.IGNORECASE)
    return len(pattern.findall(text))

# -------------------- Modal --------------------

class AnketModal(discord.ui.Modal, title="Anket Ayarı"):
    word1 = discord.ui.TextInput(
        label="Birinci kelime",
        placeholder="Örnek: kiraz",
        max_length=50
    )
    word2 = discord.ui.TextInput(
        label="İkinci kelime",
        placeholder="Örnek: elma",
        max_length=50
    )

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.guild is None:
            await interaction.response.send_message("Bu komut sadece sunucuda çalışır.", ephemeral=True)
            return

        settings = get_guild_settings(interaction.guild.id)
        settings["word1"] = str(self.word1.value).strip()
        settings["word2"] = str(self.word2.value).strip()
        settings["count1"] = 0
        settings["count2"] = 0
        save_data(data)

        await interaction.response.send_message(
            f"Ayarlandı:\n"
            f"1) {settings['word1']} → 0\n"
            f"2) {settings['word2']} → 0",
            ephemeral=True
        )

# -------------------- Slash komutlar --------------------

@bot.tree.command(name="anket", description="İki kelimeyi ayarla")
async def anket(interaction: discord.Interaction):
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sadece sunucuda çalışır.", ephemeral=True)
        return

    # Sadece sunucu sahibi açsın istersen:
    if interaction.user.id != interaction.guild.owner_id:
        await interaction.response.send_message("Bu komutu sadece sunucu sahibi kullanabilir.", ephemeral=True)
        return

    await interaction.response.send_modal(AnketModal())

@bot.tree.command(name="anketdurum", description="Anket sayaçlarını göster")
async def anketdurum(interaction: discord.Interaction):
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sadece sunucuda çalışır.", ephemeral=True)
        return

    settings = get_guild_settings(interaction.guild.id)

    if not settings["word1"] or not settings["word2"]:
        await interaction.response.send_message("Önce `/anket` ile iki kelime ayarla.", ephemeral=True)
        return

    await interaction.response.send_message(
        f"**Sunucu sayacı**\n"
        f"{settings['word1']}: {settings['count1']}\n"
        f"{settings['word2']}: {settings['count2']}",
        ephemeral=True
    )

# -------------------- Mesaj yakalama --------------------

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot or message.guild is None:
        return

    settings = get_guild_settings(message.guild.id)

    w1 = settings["word1"]
    w2 = settings["word2"]

    if w1 and w2:
        c1 = count_keyword(message.content, w1)
        c2 = count_keyword(message.content, w2)

        changed = False
        if c1 > 0:
            settings["count1"] += c1
            changed = True
        if c2 > 0:
            settings["count2"] += c2
            changed = True

        if changed:
            save_data(data)

    await bot.process_commands(message)

# -------------------- Hazır olunca sync --------------------

@bot.event
async def on_ready():
    try:
        await bot.tree.sync()
        print(f"Giriş yapıldı: {bot.user}")
        print("Slash komutlar sync edildi.")
    except Exception as e:
        print("Sync hatası:", e)

bot.run(TOKEN)
