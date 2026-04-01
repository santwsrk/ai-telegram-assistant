# AI Telegram Assistant & Task Scheduler

A Python-based Telegram bot integrated with Google's Gemini 2.5 Flash LLM. This bot acts as a conversational virtual assistant while also providing robust, timezone-aware task scheduling and recurring reminders.

### Features
* **AI Conversational Agent:** Leverages the Gemini API with custom system instructions to provide professional customer service responses.
* **Natural Language Parsing:** Uses RegEx to parse user commands for scheduling (e.g., `remind me at 14:30 about meeting`).
* **Timezone-Aware Scheduling:** Handles cross-timezone datetime conversions (Europe/Vienna to Asia/Bangkok) to ensure accurate cross-border reminders.
* **Asynchronous Task Management:** Utilizes Python threading to handle delayed execution and 24-hour recurring notification loops.

### Tech Stack
* **Language:** Python 3.x
* **APIs:** Telegram Bot API, Google GenAI SDK
* **Libraries:** `requests`, `pytz`, `python-dotenv`, `threading`

### How to Run Locally
1. Clone the repository.
2. Create a virtual environment and install dependencies:
   ```bash
   pip install -r requirements.txt
3. Create a secret.env file in the root directory and add your keys:
    ```bash
    TELEGRAM_TOKEN=your_telegram_bot_token
    GEMINI_KEY=your_gemini_api_key
4. Run the bot: 
    ```bash
    python noti.py