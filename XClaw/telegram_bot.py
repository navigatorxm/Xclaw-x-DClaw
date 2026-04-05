from telegram.ext import Application, CommandHandler, MessageHandler, filters
from XClaw.data_layer import DataLayer
from XClaw.agents.crawler_swarm import CrawlerSwarm
import os
from shared.utils import log_task

TOKEN = os.getenv('TELEGRAM_TOKEN')

async def research(update, context):
    query = update.message.text
    log_task(f'Telegram research: {query}', 'XClaw')
    swarm = CrawlerSwarm()
    result = swarm.research_task(query)
    await update.message.reply_text(str(result)[:4000])

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, research))
    app.run_polling()

if __name__ == "__main__":
    main()

