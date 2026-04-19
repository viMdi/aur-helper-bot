import logging
import sys
import os
from datetime import datetime
from utils.log_duplicator import log_duplicator

class TelegramLogFilter(logging.Filter):
    """фильтр для предотвращения зацикливания при отправке логов в Telegram"""

    def filter(self, record):
        # исключаем логи из самого процесса
        if 'log_duplicator' in record.name or 'TelegramLog' in record.name:
            return False
        return True

def setup_logging():
    """Настройка логирования"""
    # директория для логов если ее нет
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # формат для имени директории
    current_time = datetime.now().strftime("%Y-%m-%d")
    log_file = os.path.join(log_dir, f"bot_{current_time}.log")

    # формат логов
    log_format = '%(asctime)s - %(name)s - %(levelname)s : %(message)s'

    # конфиг логов
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )

    # корневой логер
    root_logger = logging.getLogger()

    # кастомный обработчик для дублирования
    if log_duplicator.is_configured:
        class TelegramLogHandler(logging.Handler):
            """Обработчик для отправки логов в Telegram"""

            def emit(self, record):
                # форматирование 
                message = self.format(record)
                # отправляем в телеграм
                log_duplicator.send_log(record.levelname, message)

        telegram_handler = TelegramLogHandler()
        telegram_handler.setLevel(logging.INFO)
        telegram_handler.setFormatter(logging.Formatter(log_format))
        telegram_handler.addFilter(TelegramLogFilter())
        root_logger.addHandler(telegram_handler)

        print("✅ Telegram logging enabled")

    logger = logging.getLogger(__name__)
    return logger
