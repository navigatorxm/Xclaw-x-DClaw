"""
XClaw Telegram Interface — Bot for remote access to XClaw.

Commands:
    /start   — welcome message
    /help    — show commands
    /status  — LLM provider status
    /kali    — run Kali tool
    /pi      — SSH Pi command
    Any text — sent to XClaw agent loop
"""

from __future__ import annotations

import asyncio
import logging
import os
import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from XClaw.core.gateway import Gateway

logger = logging.getLogger(__name__)


async def run_telegram(gateway: "Gateway") -> None:
    """Run Telegram bot (blocking)."""
    token = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN")
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN not set in .env")
        return

    try:
        from telegram.ext import Application, CommandHandler, MessageHandler, filters
        from telegram import Update
        from telegram.ext import ContextTypes
    except ImportError:
        logger.error("python-telegram-bot not installed. Run: pip install python-telegram-bot")
        return

    from XClaw.core.gateway import Channel

    async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await update.message.reply_text(
            "🦀 *XClaw Active*\n\n"
            "Terminal-first AI agent with Kali Linux, IoT, and swarm capabilities.\n\n"
            "Send any message to research, analyze, or execute tasks.\n"
            "Commands: /help /status /kali /pi",
            parse_mode="Markdown",
        )

    async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await update.message.reply_text(
            "🦀 *XClaw Commands*\n\n"
            "/start — Welcome\n"
            "/status — LLM provider status\n"
            "/kali <tool> [args] — Run Kali tool\n"
            "/pi <command> — SSH Pi command\n\n"
            "Any text → XClaw agent loop (research, analysis, execution)",
            parse_mode="Markdown",
        )

    async def status_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await update.message.reply_text(
            "🧠 *XClaw Brain Status*\n\n"
            "Set API keys in .env:\n"
            "• GROQ\\_API\\_KEY\n"
            "• GEMINI\\_API\\_KEY\n"
            "• OPENAI\\_API\\_KEY\n"
            "• OLLAMA\\_HOST (local)\n\n"
            "Routing: cheap → standard → premium (auto)",
            parse_mode="Markdown",
        )

    async def kali_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not context.args:
            await update.message.reply_text("Usage: /kali <tool> [args]\nExample: /kali nmap -sV 192.168.1.1")
            return
        from XClaw.agents.tools import kali_tool
        tool = context.args[0]
        args = " ".join(context.args[1:])
        msg  = await update.message.reply_text(f"⚙️ Running Kali: `{tool}`...", parse_mode="Markdown")
        result = await kali_tool(tool, args)
        await msg.edit_text(f"```\n{result[:3500]}\n```", parse_mode="Markdown")

    async def pi_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not context.args:
            await update.message.reply_text("Usage: /pi <command>\nExample: /pi uname -a")
            return
        from XClaw.agents.tools import pi_ssh
        cmd    = " ".join(context.args)
        msg    = await update.message.reply_text(f"🔌 SSH Pi: `{cmd}`...", parse_mode="Markdown")
        result = await pi_ssh(cmd)
        await msg.edit_text(f"```\n{result[:3500]}\n```", parse_mode="Markdown")

    async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        text       = update.message.text
        session_id = f"tg-{update.effective_user.id}"
        msg        = await update.message.reply_text("🦀 XClaw processing...")
        try:
            response = await gateway.handle(text, Channel.TELEGRAM, session_id)
            reply    = response.text[:4000] if response.text else "(no response)"
            await msg.edit_text(reply)
        except Exception as exc:
            await msg.edit_text(f"Error: {exc}")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start",  start))
    app.add_handler(CommandHandler("help",   help_cmd))
    app.add_handler(CommandHandler("status", status_cmd))
    app.add_handler(CommandHandler("kali",   kali_cmd))
    app.add_handler(CommandHandler("pi",     pi_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("XClaw Telegram bot starting...")
    await app.run_polling()


async def run_telegram_async(gateway: "Gateway") -> None:
    """Run Telegram bot as async task (for --interface all)."""
    await run_telegram(gateway)
