import telebot
import logging
from config import LOG_BOT_TOKEN, LOG_CHAT_ID

class LogDuplicator:
    """класс для дубля логов во второго бота"""

    def __init__(self):
        self.bot = None
        self.chat_id = LOG_CHAT_ID
        self.is_configured = False

        if LOG_BOT_TOKEN and LOG_CHAT_ID:
            try:
                self.bot = telebot.TeleBot(LOG_BOT_TOKEN)
                self.is_configured = True
                print("✅ Log duplicator initialized")
            except Exception as e:
                print(f"❌ Failed to initialize log duplicator: {str(e)}")
        else:
            print("⚠️ Log duplicator not configured - check LOG_BOT_TOKEN and LOG_CHAT_ID")

    def send_log(self, level, message):
        """отправка логов второму боту"""
        if not self.is_configured:
            return

        try:
            icons = {
                'INFO': '📝',
                'DEBUG': '🔍',
                'WARNING': '⚠️',
                'ERROR': '❌',
                'CRITICAL': '🚨'
            }

            icon = icons.get(level, '📌')
            formatted_message = f"{icon} <b>[{level}]</b>\n{message[:3000]}"  # ограничить длину

            self.bot.send_message(self.chat_id, formatted_message, parse_mode='HTML')
        except Exception as e:
            print(f"Failed to send log to second bot: {str(e)}")

# глобальный экземпляр
log_duplicator = LogDuplicator()
