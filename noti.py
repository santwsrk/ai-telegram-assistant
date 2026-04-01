import requests
import time
import re
import threading
import os
import pytz
from google import genai
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv("secret.env")
GEMINI_KEY = os.getenv("GEMINI_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

# genai.configure(api_key=GEMINI_KEY)
client = genai.Client(api_key=os.getenv("GEMINI_KEY"))

BASE_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
DEFAULT_CHAT_ID = "1800844650"
GROUP_CHAT_ID = "-4866539967"
GROUP_MESSAGE_GREETING = "Hello, welcome"
GROUP_MESSAGE_QUESTION = "How can I assist you?"
BOT_RESPONSE_TEXT = "I have scheduled a reminder for {when} regarding: {reminder_text}."
USER_REMIND_MESSAGE = " Automated Reminder: Please attend to '{message}'."
DONE_MESSAGE = "Acknowledged. The reminder for '{task_name}' has been successfully cancelled."
TASK_DONE_NOT_FOUND_MESSAGE = "I couldn't find an active reminder for '{task_name}'. Maybe check the spelling?"
NO_ACTIVE_REMINDERS_MESSAGE = "There are currently no active reminders on your account."
TASKS_LIST_MESSAGE = "Here are your active reminders:\n {list_str}"

pending_tasks = set()


def send_telegram_message(message: str, chat_id: str = DEFAULT_CHAT_ID):
    url = f"{BASE_URL}/sendMessage"
    payload = {
                "chat_id": chat_id,
                "text": message
              }
    try:
        response = requests.post(url, data=payload, timeout=10)
        response.raise_for_status()
        result = response.json()
        if not result.get("ok"):
            print("Telegram API return error:", result)
        else:
            print("Message sent:", result["result"]["text"])
    except requests.RequestException as e:
        print("Failed to send message:", e)


def schedule_notification(chat_id, when, message):
    task_key = (chat_id, message.strip().lower())
    pending_tasks.add(task_key)

    local_tz = pytz.timezone("Europe/Vienna")
    target_tz = pytz.timezone("Asia/Bangkok")
    now_bkk = datetime.now(target_tz)

    target_time = datetime.strptime(when, "%H:%M").time()
    target_bkk = target_tz.localize(datetime.combine(now_bkk.date(), target_time))
    if target_bkk < now_bkk:
            target_bkk += timedelta(days=1)

    initial_delay = (target_bkk - now_bkk).total_seconds()
    def trigger_and_recur():
        if task_key in pending_tasks:
            send_telegram_message(
                USER_REMIND_MESSAGE.format(message=message), 
                chat_id
            )
            threading.Timer(86400, trigger_and_recur).start()
            print(f"Recurring reminder set for {message} in 24 hours.")
        else:
            print(f"Task {message} was marked done. Stopping reminder loop.")

    threading.Timer(initial_delay, trigger_and_recur).start()
    print(f"Reminder set for {target_bkk.strftime('%Y-%m-%d %H:%M')} BKK time")



def handle_incoming_message(chat_id, text):
    text = text.strip().lower()

    # list remainding tasks
    if text == 'l':
        user_tasks = [t for cid, t in pending_tasks if cid == chat_id]
        if user_tasks:
            list_str = "\n". join([f"• {t}" for t in user_tasks])
            send_telegram_message(TASKS_LIST_MESSAGE.format(list_str = list_str), chat_id)
        else:
            send_telegram_message(NO_ACTIVE_REMINDERS_MESSAGE, chat_id)
        return


    remind_match = re.match(r"remind me at (\d{2}:\d{2}) about (.+)", text)
    done_match = re.match(r"(.+) done$", text, re.IGNORECASE)
    greeting_match = re.match(r"(hey|hi|hello)", text)

    if remind_match:
        when, reminder_text = remind_match.groups()
        send_telegram_message(
            BOT_RESPONSE_TEXT.format(when=when, reminder_text=reminder_text), chat_id
        )
        schedule_notification(chat_id, when, reminder_text)
    elif done_match:
        task_name = done_match.group(1).strip().lower()
        task_key = (chat_id, task_name)
        if task_key in pending_tasks:
            pending_tasks.remove(task_key)
            send_telegram_message(DONE_MESSAGE.format(task_name=task_name), chat_id)
        else:
            send_telegram_message(TASK_DONE_NOT_FOUND_MESSAGE.format(task_name=task_name), chat_id)
            user_tasks = [t for cid, t in pending_tasks if cid == chat_id]
            if user_tasks:
                list_str = "\n".join([f"• {t}" for t in user_tasks])
                send_telegram_message(TASKS_LIST_MESSAGE.format(list_str = list_str), chat_id)
            else:
                send_telegram_message(NO_ACTIVE_REMINDERS_MESSAGE, chat_id)
    elif greeting_match:
        send_telegram_message(GROUP_MESSAGE_GREETING, chat_id)
    else:
        answer = ask_gemini(text)
        send_telegram_message(answer, chat_id)



def poll_updates():
    offset = None 
    while True:
        try:
            url = f"{BASE_URL}/getUpdates"
            params = {"timeout": 10, "offset": offset}
            response = requests.get(url, params=params, timeout=15).json()

            for update in response.get("result", []):
                offset = update["update_id"] + 1  
                if "message" in update:
                    chat_id = update["message"]["chat"]["id"]
                    text = update["message"].get("text", "")
                    # DEBUG
                    print(f"Received from {chat_id}: {text}")
                    handle_incoming_message(chat_id, text)
        except Exception as e:
            print("Polling error:", e)
        time.sleep(1)


def ask_gemini(prompt: str) -> str:
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt, 
            config={
                'system_instruction': (
                    'You are a highly capable, professional, and courteous customer service '
                    'virtual assistant. Provide clear, concise, and helpful answers to user inquiries.'
                    'Maintain a polite and formal tone at all times.'
                )
            }
        )
        return response.text
    except Exception as e:
        print(f"Detailed error: {e}")
        return "I apologize, but I am currently experiencing a technical issue. Please try again shortly."


def main():
    send_telegram_message(GROUP_MESSAGE_GREETING)
    send_telegram_message(GROUP_MESSAGE_QUESTION)
    poll_updates()


if __name__ == "__main__":
    main()
