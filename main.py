import asyncio
import logging
import os
import re
from datetime import datetime, timedelta
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from database import (
    add_deadline,
    delete_deadline,
    get_deadlines_for_dates,
    get_user_deadlines,
    get_users_by_reminder_time,
    init_db,
    set_user_reminder,
)

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)

router = Router()


class AddDeadline(StatesGroup):
  waiting_for_subject = State()
  waiting_for_task = State()
  waiting_for_date = State()


class SetReminder(StatesGroup):
  waiting_for_time = State()


def get_main_menu_keyboard():
  return InlineKeyboardMarkup(
      inline_keyboard=[
          [InlineKeyboardButton(text="➕ Add Deadline", callback_data="start_add")],
          [InlineKeyboardButton(text="📋 My list", callback_data="show_list")],
          [InlineKeyboardButton(text="⏰ Set Reminder", callback_data="start_reminder")],
      ]
  )


def get_cancel_keyboard():
  return InlineKeyboardMarkup(
      inline_keyboard=[[InlineKeyboardButton(text="❌ Cancel", callback_data="cancel_action")]]
  )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
  await state.clear()
  await message.answer(
      "🦆 *Quack! Welcome to Deadline Duck!*\n\n"
      "I'm here to help you keep track of your homework and deadlines.\n"
      "Choose an option below:",
      reply_markup=get_main_menu_keyboard(),
      parse_mode="Markdown",
  )


@router.callback_query(F.data == "start_add")
async def start_add_process(callback: CallbackQuery, state: FSMContext):
  await state.set_state(AddDeadline.waiting_for_subject)
  await callback.message.edit_text(
      "📚 *Step 1/3: Subject*\n\n"
      "Please enter the subject name (e.g., Math, Physics):",
      reply_markup=get_cancel_keyboard(),
      parse_mode="Markdown",
  )
  await callback.answer()


@router.callback_query(F.data == "start_reminder")
async def start_reminder_process(callback: CallbackQuery, state: FSMContext):
  await state.set_state(SetReminder.waiting_for_time)
  await callback.message.edit_text(
      "⏰ *Set Daily Reminder Time*\n\n"
      "Please enter the time you want to receive your daily reminders in *HH:MM* format (24-hour clock, e.g., 09:00 or 21:30).\n\n"
      "⚠️ *Time Zone Notice:* Reminders are sent based on the **Server's Local Time Zone**.",
      reply_markup=get_cancel_keyboard(),
      parse_mode="Markdown",
  )
  await callback.answer()


@router.callback_query(F.data == "cancel_action")
async def cancel_process(callback: CallbackQuery, state: FSMContext):
  await state.clear()
  await callback.message.edit_text(
      "❌ Action cancelled. Choose an option:", reply_markup=get_main_menu_keyboard()
  )
  await callback.answer()


@router.message(SetReminder.waiting_for_time)
async def process_reminder_time(message: Message, state: FSMContext):
  time_str = message.text.strip()

  # Validate HH:MM format
  if not re.match(r"^\d{2}:\d{2}$", time_str):
    await message.answer(
        "❌ *Invalid format!* Please use `HH:MM` format (24-hour clock, e.g., 09:00). Try again:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="Markdown",
    )
    return

  # Validate actual time values
  try:
    parsed_time = datetime.strptime(time_str, "%H:%M")
    formatted_time = parsed_time.strftime("%H:%M")
  except ValueError:
    await message.answer(
        "❌ *Invalid time!* Please enter a valid time (e.g., 23:45 is valid, 25:61 is not). Try again:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="Markdown",
    )
    return

  user_id = message.from_user.id
  set_user_reminder(user_id, formatted_time)
  await state.clear()

  keyboard = InlineKeyboardMarkup(
      inline_keyboard=[[InlineKeyboardButton(text="🏠 Main Menu", callback_data="main_menu")]]
  )
  await message.answer(
      f"✅ *Reminder Successfully Set!* 🦆\n\n"
      f"I will send you a reminder every day at *{formatted_time}* (Server Local Time) for tasks due today and tomorrow.",
      reply_markup=keyboard,
      parse_mode="Markdown",
  )


@router.callback_query(F.data == "show_list")
async def show_list_process(callback: CallbackQuery, state: FSMContext):
  await state.clear()
  user_id = callback.from_user.id
  deadlines = get_user_deadlines(user_id)

  if not deadlines:
    text = "📋 *Your Deadlines*\n\nYour list is currently empty! Quack 🦆"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Add Deadline", callback_data="start_add")],
            [InlineKeyboardButton(text="🏠 Main Menu", callback_data="main_menu")],
        ]
    )
  else:
    text = "📋 *Your Deadlines (Sorted by Date)*:\n\n"
    keyboard_rows = []
    for idx, (deadline_id, subject, task, due_date_str) in enumerate(deadlines, 1):
      dt = datetime.strptime(due_date_str, "%Y-%m-%d")
      pretty_date = dt.strftime("%d %B (%Y)")
      text += f"*{idx}. {subject}* - {task}\n   📅 Due: `{pretty_date}`\n\n"

      keyboard_rows.append([
          InlineKeyboardButton(text="✅ Done", callback_data=f"done_{deadline_id}"),
          InlineKeyboardButton(text="🗑 Delete", callback_data=f"ask_delete_{deadline_id}"),
      ])

    keyboard_rows.append([
        InlineKeyboardButton(text="➕ Add Deadline", callback_data="start_add"),
        InlineKeyboardButton(text="🏠 Main Menu", callback_data="main_menu"),
    ])
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_rows)

  await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
  await callback.answer()


@router.callback_query(F.data.startswith("done_"))
async def done_deadline(callback: CallbackQuery, state: FSMContext):
  deadline_id = int(callback.data.split("_")[1])
  delete_deadline(deadline_id)
  await callback.answer("✅ Great job! Task marked as done.")
  await show_list_process(callback, state)


@router.callback_query(F.data.startswith("ask_delete_"))
async def ask_delete_deadline(callback: CallbackQuery, state: FSMContext):
  deadline_id = int(callback.data.split("_")[2])
  keyboard = InlineKeyboardMarkup(
      inline_keyboard=[
          [
              InlineKeyboardButton(text="✅ Yes, Delete", callback_data=f"conf_del_{deadline_id}"),
              InlineKeyboardButton(text="❌ No, Cancel", callback_data="show_list"),
          ]
      ]
  )
  await callback.message.edit_text(
      "🗑 *Are you sure you want to delete this deadline?*",
      reply_markup=keyboard,
      parse_mode="Markdown",
  )
  await callback.answer()


@router.callback_query(F.data.startswith("conf_del_"))
async def confirm_delete_deadline(callback: CallbackQuery, state: FSMContext):
  deadline_id = int(callback.data.split("_")[2])
  delete_deadline(deadline_id)
  await callback.answer("🗑 Deadline deleted successfully.")
  await show_list_process(callback, state)


@router.callback_query(F.data == "main_menu")
async def main_menu_process(callback: CallbackQuery, state: FSMContext):
  await state.clear()
  await callback.message.edit_text(
      "🦆 *Deadline Duck Menu*:\n\nChoose an option below:",
      reply_markup=get_main_menu_keyboard(),
      parse_mode="Markdown",
  )
  await callback.answer()


@router.message(AddDeadline.waiting_for_subject)
async def process_subject(message: Message, state: FSMContext):
  subject = message.text.strip()
  if not subject:
    await message.answer(
        "Subject cannot be empty. Please enter the subject name:",
        reply_markup=get_cancel_keyboard(),
    )
    return

  await state.update_data(subject=subject)
  await state.set_state(AddDeadline.waiting_for_task)
  await message.answer(
      f"📝 *Step 2/3: Task*\n\n"
      f"Subject: *{subject}*\n\n"
      "Please enter the task description (e.g., Chapter 4 Homework):",
      reply_markup=get_cancel_keyboard(),
      parse_mode="Markdown",
  )


@router.message(AddDeadline.waiting_for_task)
async def process_task(message: Message, state: FSMContext):
  task = message.text.strip()
  if not task:
    await message.answer(
        "Task description cannot be empty. Please enter the task:",
        reply_markup=get_cancel_keyboard(),
    )
    return

  await state.update_data(task=task)
  await state.set_state(AddDeadline.waiting_for_date)
  await message.answer(
      "📅 *Step 3/3: Due Date*\n\n"
      "Please enter the due date in format *DD.MM* (e.g., 25.12):",
      reply_markup=get_cancel_keyboard(),
      parse_mode="Markdown",
  )


@router.message(AddDeadline.waiting_for_date)
async def process_date(message: Message, state: FSMContext):
  date_str = message.text.strip()

  # Validate format DD.MM
  if not re.match(r"^\d{2}\.\d{2}$", date_str):
    await message.answer(
        "❌ *Invalid format!* Please use `DD.MM` format (e.g., 15.06 for June 15th). Try again:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="Markdown",
    )
    return

  # Validate actual calendar date
  try:
    current_year = datetime.now().year
    parsed_date = datetime.strptime(f"{date_str}.{current_year}", "%d.%m.%Y")
    # If date is in the past, assume next year
    if parsed_date.date() < datetime.now().date():
      parsed_date = datetime.strptime(f"{date_str}.{current_year + 1}", "%d.%m.%Y")
  except ValueError:
    await message.answer(
        "❌ *Invalid date!* Please enter a real calendar date in `DD.MM` format (e.g., 31.04 is invalid). Try again:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="Markdown",
    )
    return

  data = await state.get_data()
  subject = data.get("subject")
  task = data.get("task")
  iso_date = parsed_date.strftime("%Y-%m-%d")
  pretty_date = parsed_date.strftime("%d %B")

  # Save to SQLite database separately for each user
  user_id = message.from_user.id
  add_deadline(user_id, subject, task, iso_date)

  await state.clear()

  keyboard = InlineKeyboardMarkup(
      inline_keyboard=[
          [InlineKeyboardButton(text="➕ Add Another", callback_data="start_add")],
          [InlineKeyboardButton(text="📋 My list", callback_data="show_list")],
      ]
  )

  await message.answer(
      "✅ *Deadline Successfully Saved!* 🦆\n\n"
      f"📚 Subject: *{subject}*\n"
      f"📝 Task: *{task}*\n"
      f"📅 Due Date: *{pretty_date}*",
      reply_markup=keyboard,
      parse_mode="Markdown",
  )


async def check_reminders(bot: Bot):
  now = datetime.now()
  current_hhmm = now.strftime("%H:%M")
  users = get_users_by_reminder_time(current_hhmm)

  if users:
    today_str = now.strftime("%Y-%m-%d")
    tomorrow_str = (now + timedelta(days=1)).strftime("%Y-%m-%d")

    for user_id in users:
      deadlines = get_deadlines_for_dates(user_id, [today_str, tomorrow_str])
      if deadlines:
        text = (
            "⏰ *Deadline Duck Reminder!* 🦆\n\n"
            "Here are your tasks due today and tomorrow:\n\n"
        )
        for subject, task, due_date_str in deadlines:
          when = "Today" if due_date_str == today_str else "Tomorrow"
          dt = datetime.strptime(due_date_str, "%Y-%m-%d")
          pretty_dt = dt.strftime("%d %B")
          text += f"• *{subject}* - {task} (Due: *{when}* - `{pretty_dt}`)\n"

        try:
          await bot.send_message(user_id, text, parse_mode="Markdown")
        except Exception as e:
          logging.error(f"Failed to send reminder to user {user_id}: {e}")


async def main():
  if not TOKEN:
    print("Error: BOT_TOKEN is not set in .env file.")
    return

  # Initialize SQLite database
  init_db()

  bot = Bot(token=TOKEN)
  dp = Dispatcher(storage=MemoryStorage())
  dp.include_router(router)

  # Setup APScheduler for daily reminders checking every minute
  scheduler = AsyncIOScheduler()
  scheduler.add_job(check_reminders, "interval", minutes=1, args=[bot])
  scheduler.start()

  print("Deadline Duck is starting with daily reminder scheduler...")
  await dp.start_polling(bot)


if __name__ == "__main__":
  asyncio.run(main())
