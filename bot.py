import os
import json
import random
from dotenv import load_dotenv
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder, ChatJoinRequestHandler,
    CallbackQueryHandler, CommandHandler, ContextTypes
)

# ---------------- ENV ----------------
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
BOT_USERNAME = "shaidayee_maa_bot"

# ---------------- سوال‌ها ----------------
with open("questions.json", "r", encoding="utf-8") as f:
    QUESTIONS = json.load(f)

# ذخیره وضعیت کاربرها
pending_users = {}  # user_id: {"q":..., "answer":..., "req":...}

# ---------------- درخواست عضویت ----------------
async def join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    req = update.chat_join_request
    user = req.from_user
    user_id = user.id

    # انتخاب سوال
    q = random.choice(QUESTIONS)
    pending_users[user_id] = {"q": q, "answer": q["answer"], "req": req}

    # دکمه‌ها
    keyboard = [
        [InlineKeyboardButton(f"{i+1}️⃣ {opt}", callback_data=str(i))]
        for i, opt in enumerate(q["options"])
    ]

    # پیام سوال به کاربر
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=f"سلام {user.first_name}!\nبرای ورود به گروه باید به این سوال پاسخ بدهی:\n\n❓ {q['q']}",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    except:
        # اگر PV بسته باشد، لینک start بدهد
        invite_url = f"https://t.me/{BOT_USERNAME}?start=verify_{user_id}"
        await context.bot.send_message(
            chat_id=user_id,
            text="لطفاً برای شروع تست روی دکمه زیر کلیک کنید:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("شروع تست", url=invite_url)]])
        )

# ---------------- پاسخ کاربر ----------------
async def answer_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    if user_id not in pending_users:
        await query.edit_message_text("ابتدا باید درخواست عضویت بدهید.")
        return

    data = pending_users[user_id]
    correct = data["answer"]
    req = data["req"]
    chosen = int(query.data)

    if chosen == correct:
        await req.approve()
        await query.edit_message_text("🎉 پاسخ درست بود! شما به گروه اضافه شدید.")
        del pending_users[user_id]
    else:
        await query.edit_message_text("❌ پاسخ اشتباه بود. مدیر باید تصمیم بگیرد.")

        keyboard = [
            [
                InlineKeyboardButton("✔ تایید عضویت", callback_data=f"approve_{user_id}"),
                InlineKeyboardButton("❌ رد عضویت", callback_data=f"reject_{user_id}")
            ]
        ]
        await context.bot.send_message(
            ADMIN_ID,
            text=f"⚠️ کاربر {query.from_user.first_name} تست را غلط پاسخ داده است.\nآیا می‌خواهید عضو شود؟",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

# ---------------- دکمه‌های مدیر ----------------
async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    action, uid = data.split("_")
    uid = int(uid)

    if uid not in pending_users:
        await query.edit_message_text("درخواست منقضی شده است.")
        return

    req = pending_users[uid]["req"]

    if action == "approve":
        await req.approve()
        await context.bot.send_message(uid, "✅ مدیر شما را تایید کرد و وارد گروه شدید.")
        await query.edit_message_text("✔ کاربر تایید شد.")
        del pending_users[uid]
    elif action == "reject":
        await req.decline()
        await context.bot.send_message(uid, "❌ مدیر درخواست شما را رد کرد.")
        await query.edit_message_text("❌ درخواست رد شد.")
        del pending_users[uid]

# ---------------- start برای لینک ----------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args and context.args[0].startswith("verify_"):
        user_id = int(context.args[0].replace("verify_", ""))
        if user_id == update.effective_user.id:
            q = random.choice(QUESTIONS)
            pending_users[user_id] = {"q": q, "answer": q["answer"], "req": None}  # req=None
            keyboard = [
                [InlineKeyboardButton(f"{i+1}️⃣ {opt}", callback_data=str(i))]
                for i, opt in enumerate(q["options"])
            ]
            await update.message.reply_text(
                f"سلام! تست عضویت شروع شد.\n❓ {q['q']}",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

# ---------------- main ----------------
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(ChatJoinRequestHandler(join_request))
    app.add_handler(CallbackQueryHandler(answer_callback, pattern="^[0-9]$"))  # کاربر
    app.add_handler(CallbackQueryHandler(admin_callback, pattern="^(approve|reject)_"))  # مدیر
    app.add_handler(CommandHandler("start", start))

    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
