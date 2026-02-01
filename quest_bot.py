import telebot
from telebot import types
import time
import logging
from datetime import datetime
import re

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(message)s",
    handlers=[
        logging.FileHandler("user_inputs.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

BOT_TOKEN = ""
QUEST_LINK = ""

bot = telebot.TeleBot(BOT_TOKEN)

user_states = {}


def escape_markdown_v2(text: str) -> str:
    """
    Экранирует все зарезервированные символы MarkdownV2 в тексте.
    """
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return re.sub(r'([{}])'.format(re.escape(escape_chars)), r'\\\1', text)


questions = [
    {
        "category": "✨ Последний вопрос",
        "question": "Что всегда увеличивается, но никогда не уменьшается?",
        "answer": "возраст",
        "hint": "Время не останавливается.",
        "type": "text"
    }
]


@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    user_states[user_id] = {'step': 0, 'answers': []}

    welcome_text = (
        "Начнем?"
    )

    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    btn_yes = types.KeyboardButton("Да")
    markup.add(btn_yes)

    bot.send_message(message.chat.id, welcome_text, reply_markup=markup)

def send_question(chat_id, step):
    if step >= len(questions):
        bot.send_message(chat_id, f"🎉 Поздравляююю! ты прошел квест (🤭)!\n\твоя награда:\n\n🔗 {QUEST_LINK}\n\nСпасибо за участие")
        return

    q = questions[step]
    category = q['category']
    question = q['question']
    hint = q['hint']
    text = f"*{category}*\n\n{question}\n\n_Подсказка: {hint}_"
    markup = types.ReplyKeyboardRemove()

    # Экранируем ВСЕ тексты перед отправкой!
    category = escape_markdown_v2(category)
    question = escape_markdown_v2(question)
    if hint:
        hint = escape_markdown_v2(hint)

    # Формируем текст с MarkdownV2
    if hint:
        text = f"*{category}*\n\n{question}\n\n_Подсказка: {hint}_"
    else:
        text = f"*{category}*\n\n{question}"

    if q['type'] == 'photo':
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode="MarkdownV2")
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode="MarkdownV2")

@bot.message_handler(func=lambda message: True)
def handle_text(message):
    user_id = message.from_user.id
    if user_id not in user_states:
        return

    state = user_states[user_id]
    step = state['step']

    if step >= len(questions):
        return

    q = questions[step]
    correct_answer = q['answer'].strip().lower()
    user_input = message.text.strip()

    if q['type'] == 'text':
        # Формируем лог
        username = message.from_user.username or "Аноним"
        full_name = f"{message.from_user.first_name or ''} {message.from_user.last_name or ''}".strip()
        display_name = full_name if full_name else username

        is_correct = correct_answer in user_input.lower() or user_input.lower() in correct_answer
        result_emoji = "✅" if is_correct else "❌"
        log_message = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [ID:{user_id}] [{display_name}] → \"{message.text.strip().lower()}\" | Ответ: \"{correct_answer}\" | Результат: {result_emoji}"
        logging.info(log_message)

        if message.text.strip().lower() == q['answer'].lower():
            state['answers'].append(True)
            bot.send_message(message.chat.id, "✅ Правильно! Идём дальше...")
            time.sleep(1)
            state['step'] += 1
            send_question(message.chat.id, state['step'])
        else:
            bot.send_message(message.chat.id, "❌ Неверно. Попробуй ещё раз!")
    else:
        # Это не текстовый вопрос — пропускаем
        bot.send_message(message.chat.id, "⚠️ Nope. Попробуй снова.")

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    user_id = message.from_user.id
    if user_id not in user_states:
        return

    state = user_states[user_id]
    step = state['step']

    if step >= len(questions):
        return

    q = questions[step]

    if q['type'] == 'photo':
        state['answers'].append(True)
        bot.send_message(message.chat.id, "📸 Фото получено! Спасибо. Идём дальше...")
        time.sleep(1)
        state['step'] += 1
        send_question(message.chat.id, state['step'])
    else:
        bot.send_message(message.chat.id, "Я жду текстовый ответ. Пожалуйста, отправь текст.")


if __name__ == '__main__':
    print("🚀 Бот запущен...")
    bot.polling(none_stop=True)

