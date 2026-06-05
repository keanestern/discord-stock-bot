import os
import re
import discord
from discord.ext import commands
from dotenv import load_dotenv
import yfinance as yf

# Load environment variables
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

# ----------------------------
# Discord setup (required v2+)
# ----------------------------
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ----------------------------
# Cashtag matcher ($TSLA etc.)
# ----------------------------
CASHTAG_PATTERN = re.compile(r"\$([A-Za-z]{1,5})")

# ----------------------------
# Stock data function
# ----------------------------
def get_stock_data(ticker: str):
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        price = info.get("regularMarketPrice")
        change = info.get("regularMarketChangePercent")
        name = info.get("shortName", ticker.upper())

        if price is None:
            return None

        return {
            "name": name,
            "price": price,
            "change": change or 0
        }

    except Exception:
        return None

# ----------------------------
# Embed builder
# ----------------------------
def create_stock_embed(ticker, data):
    change = data["change"]
    price = data["price"]

    is_positive = change >= 0
    color = discord.Color.green() if is_positive else discord.Color.red()
    arrow = "📈" if is_positive else "📉"

    embed = discord.Embed(
        title=f"{data['name']} ({ticker.upper()})",
        color=color
    )

    embed.add_field(
        name="Price",
        value=f"${price:.2f}",
        inline=True
    )

    embed.add_field(
        name="Change",
        value=f"{arrow} {change:.2f}%",
        inline=True
    )

    embed.set_footer(text="Live market data (Yahoo Finance)")

    return embed

# ----------------------------
# Bot events
# ----------------------------
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    matches = CASHTAG_PATTERN.findall(message.content)

    if matches:
        for ticker in matches:
            data = get_stock_data(ticker)

            if not data:
                await message.channel.send(f"❌ Could not find `{ticker.upper()}`")
                continue

            embed = create_stock_embed(ticker, data)
            await message.channel.send(embed=embed)

    await bot.process_commands(message)

# ----------------------------
# Manual command fallback
# ----------------------------
@bot.command()
async def stock(ctx, ticker: str):
    data = get_stock_data(ticker)

    if not data:
        await ctx.send("Stock not found.")
        return

    embed = create_stock_embed(ticker, data)
    await ctx.send(embed=embed)

# ----------------------------
# Run bot
# ----------------------------
bot.run(TOKEN)
