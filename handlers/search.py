import telebot
import requests
from bs4 import BeautifulSoup as bs
from telebot import types
from time import sleep
import traceback
from datetime import datetime
from utils.decorators import log_errors, log_user_action

def register_search_handlers(bot, logger, user_data):
    """регистрация обработчиков поиска"""

    @bot.message_handler(func=lambda message: message.text == '🔍 Поиск')
    @log_errors
    @log_user_action("SEARCH_BUTTON")
    def search(message):
        logger.info(f"User {message.from_user.id} clicked search button")

        msg = bot.send_message(message.chat.id, '🔍 Что будем искать?\n\nНапиши название пакета или программы.')
        bot.register_next_step_handler(msg, process_search)

        logger.debug("Search prompt sent")

    @log_errors
    def process_search(message):
        search_query = message.text.strip()
        user_id = message.from_user.id

        logger.info(f"User {user_id} searching for: '{search_query}'")

        if not search_query:
            logger.warning(f"User {user_id} sent empty search query")
            bot.send_message(message.chat.id, 'Пожалуйста, введите название пакета для поиска.')
            return

        try:
            logger.debug(f"Making request to AUR for query: {search_query}")
            url = f"https://aur.archlinux.org/packages?O=0&SeB=b&K={search_query}&outdated=&SB=p&SO=d&PP=250&submit=Go"

            # Логируем URL (без sensitive данных)
            logger.debug(f"Request URL: {url.split('?')[0]}")

            r = requests.get(url, timeout=10)
            sleep(1)

            logger.debug(f"Response status code: {r.status_code}")

            if r.status_code != 200:
                error_msg = f"AUR returned status {r.status_code} for query: {search_query}"
                logger.error(error_msg)
                bot.send_message(message.chat.id, 'Ошибка при подключении к AUR. Попробуйте позже.')
                return

            soup = bs(r.text, 'lxml')
            table = soup.find("table")

            if not table:
                logger.info(f"No packages found for query: {search_query}")
                bot.send_message(message.chat.id, '✖️ Пакеты не найдены')
                return

            tbody = table.find("tbody")
            if not tbody:
                logger.info(f"No tbody found for query: {search_query}")
                bot.send_message(message.chat.id, '✖️ Пакеты не найдены')
                return

            trs = tbody.find_all("tr")

            if not trs:
                logger.info(f"No table rows found for query: {search_query}")
                bot.send_message(message.chat.id, '✖️ Пакеты не найдены')
                return

            packages = []
            for tr in trs:
                tds = tr.find_all("td")
                if len(tds) < 7:
                    continue

                name_link = tds[0].find("a")
                if not name_link:
                    continue

                name_pac = name_link.text.strip()
                version = tds[1].text.strip()
                last_update = tds[6].text.strip()
                link = "https://aur.archlinux.org" + name_link.get("href", "")

                packages.append({
                    "name": name_pac,
                    "version": version,
                    "last_update": last_update,
                    "link": link,
                })

            if not packages:
                logger.info(f"Zero valid packages parsed for query: {search_query}")
                bot.send_message(message.chat.id, '✖️ Пакеты не найдены')
                return

            # Сохраняем данные для пагинации
            user_data[message.chat.id] = {
                'packages': packages,
                'current_page': 0,
                'query': search_query,
                'message_id': None,
                'search_time': datetime.now().isoformat()
            }

            logger.info(f"Found {len(packages)} packages for query: {search_query}")
            logger.debug(f"First 3 packages: {[p['name'] for p in packages[:3]]}")

            # Отправляем первую страницу
            send_page(message.chat.id, 0)

        except requests.exceptions.Timeout:
            error_msg = f"Request timeout for query: {search_query}"
            logger.error(error_msg)
            bot.send_message(message.chat.id, '⏱️ Таймаут запроса. Попробуйте позже.')
        except requests.exceptions.ConnectionError:
            error_msg = f"Connection error for query: {search_query}"
            logger.error(error_msg)
            bot.send_message(message.chat.id, '⚠️ Ошибка подключения к сети. Проверьте интернет-соединение.')
        except requests.exceptions.RequestException as e:
            error_msg = f"Request exception for query {search_query}: {str(e)}"
            logger.error(error_msg)
            bot.send_message(message.chat.id, '⚠️ Ошибка при выполнении запроса.')
        except AttributeError as e:
            error_msg = f"Attribute error parsing response for {search_query}: {str(e)}"
            logger.error(error_msg)
            bot.send_message(message.chat.id, '✖️ Пакеты не найдены')
        except Exception as e:
            error_msg = f"Unexpected error for query {search_query}: {str(e)}\n{traceback.format_exc()}"
            logger.error(error_msg)
            bot.send_message(message.chat.id, f'⚠️ Произошла ошибка: {str(e)[:100]}')

    @log_errors
    def send_page(chat_id, page_num):
        """Отправляет или обновляет страницу с результатами"""

        logger.debug(f"Sending page {page_num} for chat {chat_id}")

        if chat_id not in user_data or 'packages' not in user_data[chat_id]:
            logger.warning(f"No search data for chat {chat_id}")
            bot.send_message(chat_id, '⚠️ Данные поиска устарели. Начните новый поиск.')
            return

        data = user_data[chat_id]
        packages = data['packages']
        query = data['query']

        items_per_page = 5
        total_pages = (len(packages) + items_per_page - 1) // items_per_page

        # проверка корректности номера страницы
        if page_num < 0:
            page_num = 0
        if page_num >= total_pages:
            page_num = total_pages - 1

        # обновляем текущую страницу
        data['current_page'] = page_num

        # получаем пакеты для текущей страницы
        start_idx = page_num * items_per_page
        end_idx = min(start_idx + items_per_page, len(packages))
        page_packages = packages[start_idx:end_idx]

        # форматирование текста сообщения
        message_text = f'🔍 <b>Результаты поиска:</b> "{query}"\n'
        message_text += f'📦 <b>Найдено пакетов:</b> {len(packages)}\n'
        message_text += f'📄 <b>Страница:</b> {page_num + 1}/{total_pages}\n\n'

        for i, pkg in enumerate(page_packages, start=1):
            message_text += (
                f'<b>{start_idx + i}. {pkg["name"]}</b>\n'
                f'<i>Версия:</i> {pkg["version"]}\n'
                f'<i>Обновлен:</i> {pkg["last_update"]}\n'
                f'<a href="{pkg["link"]}">🔗 Ссылка на AUR</a>\n\n'
            )

        # инлайн клава для навигации
        markup = types.InlineKeyboardMarkup(row_width=3)

        # кнопки навигации
        nav_buttons = []

        # кнопка назад
        if page_num > 0:
            nav_buttons.append(types.InlineKeyboardButton("❮", callback_data=f"prev_{page_num}"))

        # индикатор страницы
        nav_buttons.append(types.InlineKeyboardButton(f"{page_num + 1}/{total_pages}", callback_data="page_info"))

        # кнопка вперед
        if page_num < total_pages - 1:
            nav_buttons.append(types.InlineKeyboardButton("❯", callback_data=f"next_{page_num}"))

        if nav_buttons:
            markup.add(*nav_buttons)

        # кнопка о первом пакетею подумать мб доработать поинтересней
        if page_packages:
            markup.add(types.InlineKeyboardButton(
                f"📦 Подробнее о {page_packages[0]['name'][:20]}...",
                url=page_packages[0]['link']
            ))

        # кнопка для нового поиска
        markup.add(types.InlineKeyboardButton("🔄 Новый поиск", callback_data="new_search"))

        # если есть message_id редактируем существующее сообщение
        if data.get('message_id'):
            try:
                bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=data['message_id'],
                    text=message_text,
                    reply_markup=markup,
                    disable_web_page_preview=True
                )
                logger.debug(f"Edited message {data['message_id']} for chat {chat_id}")
            except Exception as e:
                logger.warning(f"Failed to edit message {data['message_id']}: {str(e)}")
                # если не удалось, то отправляем новое
                sent_msg = bot.send_message(
                    chat_id,
                    message_text,
                    reply_markup=markup,
                    disable_web_page_preview=True
                )
                data['message_id'] = sent_msg.message_id
                logger.debug(f"Sent new message {sent_msg.message_id}")
        else:
            # новое сообщение
            sent_msg = bot.send_message(
                chat_id,
                message_text,
                reply_markup=markup,
                disable_web_page_preview=True
            )
            data['message_id'] = sent_msg.message_id
            logger.debug(f"Sent initial message {sent_msg.message_id}")

        # рефреш данных
        user_data[chat_id] = data
        logger.info(f"Displayed page {page_num + 1}/{total_pages} for query '{query}'")

    @bot.callback_query_handler(func=lambda call: True)
    @log_errors
    def handle_callback(call):
        """обработка нажатий на inline кнопки"""

        chat_id = call.message.chat.id
        user_id = call.from_user.id
        callback_data = call.data

        logger.info(f"Callback from user {user_id}: {callback_data}")

        if call.data == "new_search":
            # чистка старых данных
            if chat_id in user_data:
                logger.debug(f"Cleared search data for chat {chat_id}")
                del user_data[chat_id]

            bot.answer_callback_query(call.id, "Введите название пакета для поиска")
            bot.send_message(chat_id, '🔍 Введите название пакета для нового поиска:')
            logger.info(f"User {user_id} initiated new search")
            return

        elif call.data == "page_info":
            bot.answer_callback_query(call.id, "Текущая страница")
            logger.debug(f"User {user_id} viewed page info")
            return

        elif call.data.startswith("prev_"):
            try:
                current_page = int(call.data.split("_")[1])
                logger.debug(f"User {user_id} navigating to previous page from {current_page}")
                send_page(chat_id, current_page - 1)
                bot.answer_callback_query(call.id)
            except Exception as e:
                error_msg = f"Error in prev navigation: {str(e)}"
                logger.error(error_msg)
                bot.answer_callback_query(call.id, f"Ошибка: {str(e)}")

        elif call.data.startswith("next_"):
            try:
                current_page = int(call.data.split("_")[1])
                logger.debug(f"User {user_id} navigating to next page from {current_page}")
                send_page(chat_id, current_page + 1)
                bot.answer_callback_query(call.id)
            except Exception as e:
                error_msg = f"Error in next navigation: {str(e)}"
                logger.error(error_msg)
                bot.answer_callback_query(call.id, f"Ошибка: {str(e)}")

    @bot.message_handler(content_types=['text'])
    @log_errors
    def handle_text(message):
        """обработка текстовых сообщений как поисковых запросов"""
        if message.text.startswith('/'):
            return
        if message.text != '🔍 Поиск':
            logger.debug(f"Text message from {message.from_user.id}: {message.text[:50]}")
            process_search(message)

    return {
        'search': search,
        'process_search': process_search,
        'send_page': send_page,
        'handle_callback': handle_callback,
        'handle_text': handle_text
    }
