# AUR Helper Bot

Телеграм-бот для поиска пакетов в Arch User Repository (AUR).

## Возможности
- Поиск пакетов по названию
- Вывод версии, описания, голосов, популярности
- Парсинг данных с aur.archlinux.org

## Стек
- Python 3
- telebot (pyTelegramBotAPI)
- requests / BeautifulSoup

## Запуск
1. Клонировать репозиторий
2. Создать виртуальное окружение
3. Установить зависимости: `pip install -r requirements.txt`
4. Создать `config.py` с токеном бота (пример в `config.example.py`)
5. Запустить: `python bot.py`
