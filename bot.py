# bot.py - FULLY AUTOMATED PREMIUM BOT
import asyncio
import re
import imaplib
import email
from datetime import datetime, timedelta
import pytz
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, Message
from pyrogram.enums import ParseMode

# Local
from database import pending_payments, subscriptions
from config import *

app = Client("premium_bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)
IST = pytz.timezone("Asia/Kolkata")

# Plans
PLANS = {
    "plan1_1m":  {"name": "All In One Combo - 1 Month",  "price": 200,  "days": 30},
    "plan1_3m":  {"name": "All In One Combo - 3 Months", "price": 500,  "days": 90},
    "plan1_6m":  {"name": "All In One Combo - 6 Months", "price": 900,  "days": 180},
    "plan1_12m": {"name": "All In One Combo - 12 Months","price": 1600, "days": 365},
    "plan2":     {"name": "Lifetime HD Videos",         "price": 200,  "days": 36500},
}

CHANNELS = {
    "plan1": [
        "All In One Combo: https://t.me/+0_3e70GLh5M1MWQ1",
        "Mixed Bulk Collection: https://t.me/+ZMy9QVl4K3UwMTQ1",
    ],
    "plan2": [
        "Lifetime HD Channel: https://t.me/+7Z4ltr7F01pkZWJl"
    ]
}

# AUTO PAYMENT CHECKER (Every 20 seconds)
async def auto_check_payments():
    while True:
        try:
            mail = imaplib.IMAP4_SSL("imap.gmail.com")
            mail.login(PAYTM_EMAIL, PAYTM_EMAIL_PASS)
            mail.select("inbox")
            status, data = mail.search(None, '(FROM "no-reply@paytm.com" SUBJECT "received")')
            ids = data[0].split()[-15:]  # Last 15 emails

            for eid in ids:
                status, msg_data = mail.fetch(eid, "(RFC822)")
                msg = email.message_from_bytes(msg_data[0][1])
                body = ""

                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            body = part.get_payload(decode=True).decode()
                            break
                else:
                    body = msg.get_payload(decode=True).decode()

                amount = re.search(r"₹([\d,]+\.?\d*)", body)
                txn = re.search(r"Txn ID[:\s]+([A-Z0-9]+)", body)

                if not amount or not txn:
                    continue

                amount = float(amount.group(1).replace(",", ""))
                txn_id = txn.group(1)

                # Find pending payment
                pending = pending_payments.find_one({
                    "amount": amount,
                    "status": "pending",
                    "txn_id": {"$exists": False}
                })

                if pending:
                    user_id = pending["user_id"]
                    plan_key = pending["plan_key"]

                    # Update payment
                    pending_payments.update_one(
                        {"_id": pending["_id"]},
                        {"$set": {"status": "success", "txn_id": txn_id, "paid_at": datetime.utcnow()}}
                    )

                    # Grant Access
                    days = PLANS[plan_key]["days"]
                    channels = CHANNELS["plan1"] if "plan1" in plan_key else CHANNELS["plan2"]

                    text = (
                        f"Payment Verified Successfully!\n\n"
                        f"<b>{PLANS[plan_key]['name']}</b>\n"
                        f"Amount: ₹{amount} | Txn: <code>{txn_id}</code>\n\n"
                        f"Your Premium Channels:\n\n" +
                        "\n".join(f"• {ch}" for ch in channels) +
                        "\n\nForwarding & Saving Allowed\n"
                        "Thank You! Enjoy Premium Content"
                    )

                    await app.send_message(user_id, text, disable_web_page_preview=True)

                    # Save Subscription
                    subscriptions.update_one(
                        {"user_id": user_id, "plan_key": plan_key},
                        {"$set": {
                            "plan_name": PLANS[plan_key]["name"],
                            "start_date": datetime.utcnow(),
                            "end_date": datetime.utcnow() + timedelta(days=days),
                            "amount": amount,
                            "txn_id": txn_id
                        }},
                        upsert=True
                    )

                    print(f"Activated {plan_key} for {user_id}")

            mail.logout()
        except Exception as e:
            print("Email Error:", e)
        await asyncio.sleep(20)

# COMMANDS
@app.on_message(filters.command("start"))
async def start(c, m: Message):
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("Our Plans", callback_data="plans")],
        [InlineKeyboardButton("My Subscription", callback_data="mysub")],
        [InlineKeyboardButton("Support", callback_data="support")]
    ])
    await m.reply_text(
        "Welcome to Premium Subscription Bot\n\n"
        "Get Instant Access After Payment!\n"
        "100% Automatic | No Waiting",
        reply_markup=kb
    )

@app.on_callback_query(filters.regex("^plans$"))
async def plans(c, cb):
    await cb.message.edit_text(
        "Choose Your Plan:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Plan 1 - All In One Combo", callback_data="plan1")],
            [InlineKeyboardButton("Plan 2 - Lifetime HD", callback_data="plan2")],
            [InlineKeyboardButton("Back", callback_data="start")]
        ])
    )

@app.on_callback_query(filters.regex("^plan1$"))
async def plan1(c, cb):
    await cb.message.edit_text(
        "<b>Plan 1 - ALL IN ONE COMBO</b>\n\n"
        "10+ Premium Channels\n"
        "Forwarding Allowed\n\n"
        "Choose Duration:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("₹200 - 1 Month", callback_data="buy_plan1_1m")],
            [InlineKeyboardButton("₹500 - 3 Months", callback_data="buy_plan1_3m")],
            [InlineKeyboardButton("₹900 - 6 Months", callback_data="buy_plan1_6m")],
            [InlineKeyboardButton("₹1600 - 12 Months", callback_data="buy_plan1_12m")],
            [InlineKeyboardButton("Back", callback_data="plans")]
        ])
    )

@app.on_callback_query(filters.regex("^plan2$"))
async def plan2(c, cb):
    await cb.message.edit_text(
        "<b>Plan 2 - Lifetime HD Videos</b>\n\n"
        "₹200 Only - Lifetime Access\n"
        "Daily Updates\n\n"
        "Click to Buy:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Buy Lifetime - ₹200", callback_data="buy_plan2")],
            [InlineKeyboardButton("Back", callback_data="plans")]
        ])
    )

@app.on_callback_query(filters.regex("^buy_"))
async def buy_plan(c, cb):
    plan_key = cb.data.split("_")[1]
    price = PLANS[plan_key]["price"]

    pending_payments.insert_one({
        "user_id": cb.from_user.id,
        "plan_key": plan_key,
        "amount": price,
        "status": "pending",
        "created_at": datetime.utcnow()
    })

    text = (
        f"<b>Pay ₹{price} to Activate {PLANS[plan_key]['name']}</b>\n\n"
        f"Pay using any app to:\n"
        f"<code>{PAYMENT_UPI}</code>\n\n"
        f"After payment, wait 10-30 seconds...\n"
        f"Access granted automatically!\n\n"
        f"<b>Do not close this chat</b>"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("I Have Paid", callback_data="paid")],
        [InlineKeyboardButton("Cancel", callback_data="plans")]
    ])
    await cb.message.edit_text(text, reply_markup=kb)
    await cb.answer("Waiting for payment...")

@app.on_callback_query(filters.regex("^paid$"))
async def paid(c, cb):
    await cb.answer("Checking latest payments...\nYou will get access in 10-30 seconds!", show_alert=True)

@app.on_callback_query(filters.regex("^mysub$"))
async def mysub(c, cb):
    subs = await subscriptions.find({"user_id": cb.from_user.id}).to_list(10)
    if not subs:
        await cb.message.edit_text("No active subscription.\nBuy now!", reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("Buy Plan", callback_data="plans")
        ]]))
        return
    text = "<b>Your Subscriptions:</b>\n\n"
    for s in subs:
        end = s["end_date"].astimezone(IST).strftime("%d %b %Y")
        text += f"{s['plan_name']}\nExpires: {end}\n\n"
    await cb.message.edit_text(text, reply_markup=InlineKeyboardMarkup([[
        InlineKeyboardButton("Back", callback_data="start")
    ]]))

@app.on_callback_query(filters.regex("^support$"))
async def support(c, cb):
    await cb.message.edit_text(
        "Need Help?\nContact Admin: @sanskarixowner",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Contact Admin", url="https://t.me/sanskarixowner")]])
    )

# ADMIN COMMANDS
@app.on_message(filters.command("stats") & filters.user(OWNER_IDS))
async def stats(c, m):
    users = await subscriptions.distinct("user_id")
    await m.reply_text(f"Total Subscribers: {len(users)}")

@app.on_message(filters.command("broadcast") & filters.user(OWNER_IDS))
async def broadcast(c, m):
    if len(m.text.split()) < 2:
        return await m.reply("Usage: /broadcast Hello everyone")
    users = await subscriptions.distinct("user_id")
    success = 0
    for user in users:
        try:
            await c.send_message(user, m.text.split(" ", 1)[1])
            success += 1
            await asyncio.sleep(0.3)
        except:
            pass
    await m.reply_text(f"Broadcast sent to {success} users")

# START
print("Premium Bot Starting with Auto Payment Detection...")
app.loop.create_task(auto_check_payments())
app.run()