#!/usr/bin/env python3
"""
Bot Telegram - Traducteur automatique vers le français
+ commande /fr pour traduire vers l'anglais
"""

import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    MessageHandler,
    CallbackQueryHandler,
    CommandHandler,
    filters,
    ContextTypes,
)
from deep_translator import GoogleTranslator
from langdetect import detect, LangDetectException

# ── Config ────────────────────────────────────────────────────────────────────
BOT_TOKEN = os.getenv("BOT_TOKEN", "8677966875:AAGOMYxbroRn2CltRWh0nqvS-u0e4c8aDpI")

# IDs des groupes surveillés — laisser vide = tous les groupes
WATCHED_GROUPS: set[int] = set()

TARGET_LANG = "fr"
MIN_LENGTH = 5

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

LANG_NAMES = {
    "en": "🇬🇧 Anglais", "ar": "🇸🇦 Arabe", "es": "🇪🇸 Espagnol",
    "de": "🇩🇪 Allemand", "it": "🇮🇹 Italien", "pt": "🇵🇹 Portugais",
    "ru": "🇷🇺 Russe", "zh-cn": "🇨🇳 Chinois", "ja": "🇯🇵 Japonais",
    "ko": "🇰🇷 Coréen", "tr": "🇹🇷 Turc", "nl": "🇳🇱 Néerlandais",
    "pl": "🇵🇱 Polonais", "sv": "🇸🇪 Suédois", "fr": "🇫🇷 Français",
}

def get_lang_name(code: str) -> str:
    return LANG_NAMES.get(code, f"🌐 {code.upper()}")


# ── Handlers ──────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Bot Traducteur actif !\n\n"
        "• Je détecte automatiquement la langue et propose de traduire en 🇫🇷\n"
        "• /fr <texte> — traduit ton texte en 🇬🇧 Anglais\n\n"
        "Commandes :\n"
        "/start — ce message\n"
        "/id — voir l'ID du chat actuel\n"
        "/status — groupes surveillés\n"
        "/fr <texte> — traduire en anglais",
    )


async def cmd_id(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    await update.message.reply_text(
        f"ID de ce chat : {chat.id}\n"
        f"Nom : {chat.title or chat.first_name}\n"
        f"Type : {chat.type}",
    )


async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if WATCHED_GROUPS:
        groups = "\n".join(f"• {gid}" for gid in WATCHED_GROUPS)
        msg = f"Groupes surveillés :\n{groups}"
    else:
        msg = "Surveillance de tous les groupes où je suis présent."
    await update.message.reply_text(msg)


async def cmd_fr(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Traduit le texte fourni après /fr en anglais."""
    if not ctx.args:
        await update.message.reply_text(
            "Usage : /fr <ton texte>\n"
            "Exemple : /fr Bonjour comment vas-tu ?"
        )
        return

    texte = " ".join(ctx.args)

    try:
        traduit = GoogleTranslator(source="auto", target="en").translate(texte)
    except Exception as e:
        logger.error(f"Erreur traduction /fr : {e}")
        await update.message.reply_text("Erreur lors de la traduction.")
        return

    await update.message.reply_text(
        f"🇬🇧 Traduction en anglais :\n\n{traduit}",
        reply_to_message_id=update.message.message_id,
    )


async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    message = update.message or update.channel_post
    if not message or not message.text:
        return

    chat_id = message.chat_id
    text = message.text.strip()

    if WATCHED_GROUPS and chat_id not in WATCHED_GROUPS:
        return

    if len(text) < MIN_LENGTH or text.startswith("/"):
        return

    try:
        lang = detect(text)
    except LangDetectException:
        return

    if lang == TARGET_LANG:
        return

    lang_name = get_lang_name(lang)
    logger.info(f"[{chat_id}] Langue : {lang} — {text[:40]!r}")

    msg_key = f"{chat_id}:{message.message_id}"
    ctx.bot_data[msg_key] = {"text": text, "lang": lang}

    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            f"🇫🇷 Traduire ({lang_name})",
            callback_data=f"translate:{msg_key}",
        )
    ]])

    await message.reply_text(
        f"🌐 Message en {lang_name} détecté.",
        reply_markup=keyboard,
        reply_to_message_id=message.message_id,
    )


async def handle_translate_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    _, msg_key = data.split(":", 1)

    stored = ctx.bot_data.get(msg_key)
    if not stored:
        await query.edit_message_text("Message expiré, impossible de traduire.")
        return

    original_text = stored["text"]
    source_lang = stored["lang"]

    try:
        translated = GoogleTranslator(source=source_lang, target=TARGET_LANG).translate(original_text)
    except Exception as e:
        logger.error(f"Erreur traduction : {e}")
        await query.edit_message_text("Erreur lors de la traduction.")
        return

    lang_name = get_lang_name(source_lang)
    response = f"Traduction ({lang_name} -> Français)\n\n{translated}"

    await query.edit_message_text(response)
    ctx.bot_data.pop(msg_key, None)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    if BOT_TOKEN == "METS_TON_TOKEN_ICI":
        print("Configure BOT_TOKEN dans le fichier .env !")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("id", cmd_id))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("fr", cmd_fr))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_translate_button, pattern=r"^translate:"))

    logger.info("Bot démarré — en attente de messages... (Ctrl+C pour arrêter)")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()