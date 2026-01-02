import os
import requests, time
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ChatAction
)
from telegram.ext import (
    Updater,
    CommandHandler,
    CallbackQueryHandler,
    CallbackContext
)

TOKEN = os.getenv("TOKEN")  # Railway will provide this

users = {}

def loading(chat):
    chat.send_action(ChatAction.TYPING)
    time.sleep(0.4)

def home_buttons():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📧 New Email", callback_data="new")],
        [
            InlineKeyboardButton("📥 Inbox", callback_data="inbox"),
            InlineKeyboardButton("🔄 Refresh", callback_data="refresh")
        ]
    ])

def start(update: Update, context: CallbackContext):
    loading(update.message.chat)
    update.message.reply_text(
        "╭─ ✨ *TempMail Pro*\n"
        "│\n"
        "│ 🚀 Fast • Free • Private\n"
        "│ 📬 Disposable Emails\n"
        "│\n"
        "╰──────────────",
        reply_markup=home_buttons(),
        parse_mode="Markdown"
    )

def new_email(query):
    email = requests.get(
        "https://www.1secmail.com/api/v1/?action=genRandomMailbox&count=1"
    ).json()[0]
    users[query.from_user.id] = email

    query.edit_message_text(
        f"╭─ 📧 *Your Temp Email*\n"
        f"│\n"
        f"│ `{email}`\n"
        f"│\n"
        f"│ ⏳ Waiting for messages…\n"
        f"╰──────────────",
        reply_markup=home_buttons(),
        parse_mode="Markdown"
    )

def show_inbox(query):
    uid = query.from_user.id
    if uid not in users:
        query.edit_message_text("❌ Generate an email first.")
        return

    login, domain = users[uid].split("@")
    msgs = requests.get(
        f"https://www.1secmail.com/api/v1/?action=getMessages&login={login}&domain={domain}"
    ).json()

    if not msgs:
        query.edit_message_text(
            "📭 *Inbox Empty*\n\nNo messages yet.",
            reply_markup=home_buttons(),
            parse_mode="Markdown"
        )
        return

    buttons = []
    text = "╭─ 📥 *Inbox*\n│\n"
    for m in msgs:
        text += f"│ ✉️ *{m['subject']}*\n│ {m['from']}\n│\n"
        buttons.append([
            InlineKeyboardButton(
                f"📨 Open: {m['subject'][:20]}",
                callback_data=f"read|{m['id']}"
            )
        ])
    text += "╰──────────────"

    buttons.append([InlineKeyboardButton("⬅ Back", callback_data="back")])

    query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )

def read_mail(query, mail_id):
    uid = query.from_user.id
    login, domain = users[uid].split("@")

    mail = requests.get(
        f"https://www.1secmail.com/api/v1/?action=readMessage"
        f"&login={login}&domain={domain}&id={mail_id}"
    ).json()

    query.edit_message_text(
        f"╭─ 📨 *Email*\n"
        f"│\n"
        f"│ *From:* {mail['from']}\n"
        f"│ *Subject:* {mail['subject']}\n"
        f"│\n"
        f"{mail['textBody'][:3500]}\n"
        f"╰──────────────",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅ Inbox", callback_data="inbox")]
        ]),
        parse_mode="Markdown"
    )

def callbacks(update: Update, context: CallbackContext):
    q = update.callback_query
    loading(q.message.chat)
    q.answer()

    if q.data == "new":
        new_email(q)
    elif q.data in ["inbox", "refresh"]:
        show_inbox(q)
    elif q.data == "back":
        start(q, context)
    elif q.data.startswith("read|"):
        read_mail(q, q.data.split("|")[1])

up = Updater(TOKEN)
dp = up.dispatcher

dp.add_handler(CommandHandler("start", start))
dp.add_handler(CallbackQueryHandler(callbacks))

up.start_polling()
up.idle()