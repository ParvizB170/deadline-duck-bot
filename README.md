# Deadline Duck Bot 🦆

A Telegram bot built with Python, `aiogram 3`, **SQLite**, and **APScheduler** to track subjects, tasks, and deadlines.

## Features
- `/start` command shows a persistent **Reply Keyboard** menu with:
  - **➕ Add Deadline**
  - **📋 My list** (shows user's deadlines sorted chronologically by due date)
  - **⏰ Set Reminder** (lets users choose a daily reminder time in `HH:MM` format)
- **Daily Reminders**:
  - Automatically checks every day at the user-specified time and sends a notification listing tasks due **today** and **tomorrow**.
  - ⚠️ **Time Zone Notice**: Reminders operate based on the **Server's Local Time Zone** where the Python script is running.
- **List Management via Chat Commands/Reply**:
  - In "📋 My list", tasks are numbered. Type `done <number>` (e.g. `done 1`) to mark as done and remove, or `delete <number>` (e.g. `delete 1`) to prompt a confirmation ("Yes / No").
- Step-by-step FSM workflow for adding deadlines:
  1. Subject
  2. Task description
  3. Due date (`DD.MM` format with strict calendar validation & refusal of incorrect dates)
- Persistent SQLite storage (`deadlines.db`), keeping each user's homework and reminder schedules separate.
- **❌ Cancel** reply button available at every step.
- Secrets loaded securely from `.env`.

---

## How to Run

1. **Clone or open the repository folder** (`deadline-duck-bot`).

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**:
   - On Windows (PowerShell):
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Configure environment variables**:
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Open `.env` and replace `your_telegram_bot_token_here` with your actual Bot Token from [@BotFather](https://t.me/BotFather).

6. **Run the bot**:
   ```bash
   python main.py
   ```
