import logging
import traceback
from functools import wraps
from utils.log_duplicator import log_duplicator

logger = logging.getLogger(__name__)

def log_errors(func):
    """декоратор для логирования ошибок"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            error_msg = f"Error in {func.__name__}: {str(e)}\n{traceback.format_exc()}"
            logger.error(error_msg)

            # дублирование крит эроров в бота
            if log_duplicator.is_configured:
                short_error = f"Error in {func.__name__}: {str(e)[:200]}\n"
                log_duplicator.send_log('ERROR', short_error)

            raise
    return wrapper

def log_user_action(action_name):
    """декоратор для логирования действий пользователей"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            message = args[0]
            user_info = f"User: {message.from_user.id} (@{message.from_user.username})"
            chat_info = f"Chat: {message.chat.id} ({message.chat.type})"

            logger.info(f"{action_name} - {user_info} - {chat_info}")

            if hasattr(message, 'text'):
                logger.debug(f"Message text: {message.text[:100]}")

            return func(*args, **kwargs)
        return wrapper
    return decorator
