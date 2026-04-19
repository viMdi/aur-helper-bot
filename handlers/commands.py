import telebot
from telebot import types
from collections import defaultdict
import os
from utils.decorators import log_errors, log_user_action
from utils.log_duplicator import log_duplicator

user_data = defaultdict(dict)

def register_handlers(bot, logger):
    """регистрация обработчиков команд"""

    @bot.message_handler(commands=['start'])
    @log_errors
    @log_user_action("START_COMMAND")
    def start_msg(message):
        logger.info(f"User {message.from_user.id} started the bot")

        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(types.KeyboardButton('🔍 Поиск'))

        bot.send_message(
            message.chat.id,
            '<b>Добро пожаловать в наш бот!</b>\n\n🔍 Чтобы начать, просто введите название пакета, который вас интересует, и бот поможет найти соответствующие файлы из пользовательского репозитория Arch.',
            reply_markup=markup)

        logger.debug("Start message sent successfully")

    @bot.message_handler(commands=['dev'])
    @log_errors
    @log_user_action("DEV_COMMAND")
    def link_tg(message):
        logger.info(f"User {message.from_user.id} requested dev info")

        tg = types.InlineKeyboardMarkup()
        tg.add(types.InlineKeyboardButton('Написать мне', url='https://t.me/dvv_m'))
        bot.send_message(message.chat.id, 'Контакты 👇', reply_markup=tg)

        logger.debug("Dev info sent")

    @bot.message_handler(commands=['clear'])
    @log_errors
    @log_user_action("CLEAR_COMMAND")
    def clear_data(message):
        if message.chat.id in user_data:
            del user_data[message.chat.id]
            logger.info(f"Cleared search data for user {message.from_user.id}")

        bot.send_message(message.chat.id, '✅ Данные поиска очищены. Вы можете начать новый поиск.')
        logger.debug("Clear confirmation sent")

    @bot.message_handler(commands=['logs'])
    @log_errors
    @log_user_action("LOGS_COMMAND")
    def logs_info(message):
        logger.info(f"User {message.from_user.id} requested logs info")

        log_dir = "logs"
        log_files = []

        if os.path.exists(log_dir):
            log_files = [f for f in os.listdir(log_dir) if f.endswith('.log')]

        info_text = (
            f"📊 <b>Информация о логах</b>\n\n"
            f"<b>Уровень логирования:</b> INFO\n"
            f"<b>Директория логов:</b> {log_dir}\n"
            f"<b>Файлов логов:</b> {len(log_files)}\n\n"
        )

        if log_files:
            info_text += "<b>Последние файлы:</b>\n"
            for log_file in sorted(log_files)[-5:]:
                file_path = os.path.join(log_dir, log_file)
                size = os.path.getsize(file_path)
                info_text += f"• {log_file} ({size/1024:.1f} KB)\n"

        bot.send_message(message.chat.id, info_text)
        logger.debug("Logs info sent")

    @bot.message_handler(commands=['logstatus'])
    @log_errors
    @log_user_action("LOGSTATUS_COMMAND")
    def log_status(message):
        """статусы дубля логов"""
        if log_duplicator.is_configured:
            status_text = (
                "✅ <b>Репит логов включен</b>\n\n"
                f"Все логи уровня INFO и выше отправляются в Telegram"
            )
        else:
            status_text = (
                "❌ <b>Репит логов отключен</b>\n\n"
                "Проверить LOG_BOT_TOKEN и LOG_CHAT_ID в config.py"
            )

        bot.send_message(message.chat.id, status_text)
        logger.info(f"User {message.from_user.id} requested log status")

    return {
        'user_data': user_data,
        'start_msg': start_msg,
        'link_tg': link_tg,
        'clear_data': clear_data,
        'logs_info': logs_info,
        'log_status': log_status
    }
