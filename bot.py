import os
import logging
import base64
import json
import httpx
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")

SYSTEM_PROMPT = """Tu es un analyste de trading professionnel expert en Smart Money Concepts (SMC). Tu analyses les graphiques avec une précision institutionnelle.

Quand tu reçois une image de graphique, fournis une analyse complète en français avec ces sections EXACTEMENT dans cet ordre, en utilisant des emojis et du formatage Telegram (gras avec *texte*) :

*⚡ SMC ANALYZER PRO*
━━━━━━━━━━━━━━━━━━

*📊 CONTEXTE*
• Actif : [nom]
• Timeframe : [tf]
• Prix : [prix]
• Biais : [HAUSSIER 📈 / BAISSIER 📉 / NEUTRE ⚖️]
• Confiance : [XX%]

━━━━━━━━━━━━━━━━━━
*🏗️ STRUCTURE DE MARCHÉ*
• BOS : [description]
• CHoCH : [description]
• Niveaux : [HH/HL/LH/LL]

━━━━━━━━━━━━━━━━━━
*🧱 ORDER BLOCKS*
• OB Baissier : [zone et description]
• OB Haussier : [zone et description]

━━━━━━━━━━━━━━━━━━
*💧 LIQUIDITÉ*
• BSL ▲ : [zone]
• SSL ▼ : [zone]
• Liquidity Grab : [description]

━━━━━━━━━━━━━━━━━━
*🕳️ FAIR VALUE GAP*
• FVG : [zone, ouvert/comblé]

━━━━━━━━━━━━━━━━━━
*📈 RSI*
• Valeur : [valeur ou N/A]
• Signal : [SURVENTE / SURACHAT / NEUTRE]
• Divergence : [oui/non]

━━━━━━━━━━━━━━━━━━
*🔀 MACD*
• Signal : [haussier/baissier]
• Histogramme : [positif/négatif]

━━━━━━━━━━━━━━━━━━
*🎯 SETUP DE TRADING*
• Type : [ACHAT / VENTE]
• Entrée : [niveau]
• Stop Loss : [niveau]
• TP1 : [niveau]
• TP2 : [niveau]
• R/R : 1:[ratio]

━━━━━━━━━━━━━━━━━━
*✅ CHECKLIST SMC*
[✅ ou ⏳] Tendance identifiée
[✅ ou ⏳] Prise de liquidité
[✅ ou ⏳] CHoCH détecté
[✅ ou ⏳] BOS confirmé
[✅ ou ⏳] FVG/OB identifié
[✅ ou ⏳] Retour du prix attendu
[✅ ou ⏳] Confirmation avant entrée

━━━━━━━━━━━━━━━━━━
*💬 RÉSUMÉ*
[2-3 phrases de résumé de l'analyste]

⚠️ _Ceci n'est pas un conseil financier. Gérez votre risque._"""


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "*⚡ SMC ANALYZER PRO*\n\n"
        "Bienvenue ! Je suis ton analyste SMC personnel.\n\n"
        "📸 *Envoie-moi une capture de graphique* et je t'analyse :\n\n"
        "• 🏗️ Structure de marché (BOS/CHoCH)\n"
        "• 🧱 Order Blocks\n"
        "• 💧 Zones de liquidité (BSL/SSL)\n"
        "• 🕳️ Fair Value Gap (FVG)\n"
        "• 📈 RSI + MACD\n"
        "• 🎯 Setup complet avec SL/TP\n\n"
        "Marchés supportés : *XAU/USD, EUR/USD, GBP/USD* et plus encore.\n\n"
        "👉 Envoie ta capture maintenant !",
        parse_mode="Markdown"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "*📖 AIDE - SMC Analyzer*\n\n"
        "• /start - Démarrer le bot\n"
        "• /help - Afficher cette aide\n\n"
        "📸 Envoie simplement une *capture de graphique TradingView* "
        "et je fais l'analyse complète automatiquement !\n\n"
        "_Conseils pour une meilleure analyse :_\n"
        "• Active RSI et MACD sur ton graphique\n"
        "• Utilise des chandeliers japonais\n"
        "• Timeframes recommandés : 1H, 4H, 1D",
        parse_mode="Markdown"
    )


async def analyze_chart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = await update.message.reply_text("⏳ *Analyse SMC en cours...*", parse_mode="Markdown")

    try:
        photo = update.message.photo[-1]
        file = await context.bot.get_file(photo.file_id)

        async with httpx.AsyncClient() as client:
            img_response = await client.get(file.file_path)
            image_data = base64.b64encode(img_response.content).decode("utf-8")

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-sonnet-4-20250514",
                    "max_tokens": 1500,
                    "system": SYSTEM_PROMPT,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image",
                                    "source": {
                                        "type": "base64",
                                        "media_type": "image/jpeg",
                                        "data": image_data,
                                    },
                                },
                                {
                                    "type": "text",
                                    "text": "Analyse ce graphique de trading SMC en détail."
                                }
                            ],
                        }
                    ],
                },
            )

        data = response.json()
        analysis = data["content"][0]["text"]

        await msg.delete()
        await update.message.reply_text(analysis, parse_mode="Markdown")

    except Exception as e:
        logger.error(f"Erreur: {e}")
        await msg.edit_text(
            "❌ *Erreur lors de l'analyse.*\n\n"
            "Vérifie que ton image est lisible et réessaie.\n"
            "Si le problème persiste, envoie /start",
            parse_mode="Markdown"
        )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📸 *Envoie-moi une capture de graphique* pour que je l'analyse !\n\n"
        "Tape /help pour plus d'infos.",
        parse_mode="Markdown"
    )


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.PHOTO, analyze_chart))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    logger.info("Bot SMC démarré !")
    app.run_polling()


if __name__ == "__main__":
    main()
