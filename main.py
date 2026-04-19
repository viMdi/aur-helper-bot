import telebot
import traceback
import logging
from datetime import datetime
from config import TOKEN
from utils.logging_utils import setup_logging
from utils.log_duplicator import log_duplicator
from handlers.commands import register_handlers
from handlers.search import register_search_handlers

# инициализация логгера
logger = setup_logging()

# инициализация основного бота
bot = telebot.TeleBot(TOKEN, parse_mode='html')

# регистрация обработчиков
handlers = register_handlers(bot, logger)
user_data = handlers['user_data']

search_handlers = register_search_handlers(bot, logger, user_data)

# логи для старта бота
logger.info(f'{"=" * 50}\n')
logger.info("Bot starting...")
logger.info(f"Start time: {datetime.now().isoformat()}")
logger.info(f"BOTLOGGG: {'Its horosho ✅' if log_duplicator.is_configured else 'Its NEHOROSHO ❌'}\n")
logger.info(f'{"=" * 50}\n')

# инфа о запуске в Telegram
if log_duplicator.is_configured:
    try:
        startup_msg = (
            "🚀<b>Bot running</b>\n\n"
            f"<b>Bot up:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        )
        log_duplicator.bot.send_message(log_duplicator.chat_id, startup_msg, parse_mode='HTML')
        logger.info("Startup notification sent to second bot")
    except Exception as e:
        logger.error(f"Failed to send startup notification: {str(e)}")

try:
    bot.infinity_polling()
except Exception as e:
    logger.critical(f"Bot crashed: {str(e)}\n{traceback.format_exc()}")

    # инфо об ошибке
    if log_duplicator.is_configured:
        try:
            crash_msg = (
                "💥 <b>Bot crashed!</b>\n\n"
                f"<b>Time down:</b> {datetime.now().strftime('%H:%M:%S')}\n"
                f"❌ <b>ERoRr:</b> {str(e)[:200]}"
            )
            log_duplicator.bot.send_message(log_duplicator.chat_id, crash_msg, parse_mode='HTML')
        except Exception as te:
            print(f"Failed to send crash notification: {str(te)}")

    raise
finally:
    # инфо об остановке бота
    if log_duplicator.is_configured:
        try:
            shutdown_msg = (
                "🛑 <b>Bot stoped</b>\n\n"
                f"<b>Time stop:</b> {datetime.now().strftime('%H:%M:%S')}\n"
                f"<b>Active sessions:</b> {len(user_data)}"
            )
            log_duplicator.bot.send_message(log_duplicator.chat_id, shutdown_msg, parse_mode='HTML')
        except Exception as e:
            logger.error(f"Failed to send shutdown notification: {str(e)}")

    logger.info(f'{"=" * 50}\n')
    logger.info("Bot stopped")
    logger.info(f"Stop time: {datetime.now().isoformat()}")
    logger.info(f"Active sessions: {len(user_data)}\n")
    logger.info(f'{"=" * 50}\n')
