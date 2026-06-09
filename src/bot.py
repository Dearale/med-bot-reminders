from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, CallbackQueryHandler, MessageHandler, filters
from reminders.reminder_menu import ReminderMenu
from hls.hls_menu import HLSMenu
from reminders.navigation import TO_REMINDER_MENU
from hls.navigation import TO_HLS_MENU
from telegram.error import BadRequest
import pytz

class MyBot:
    app = None
    
    def __init__(self, TOKEN):
        MyBot.app = ApplicationBuilder().token(TOKEN).build()
        self.add_menus()
        self.app.add_handler(CommandHandler("start", self.start))
        
        self.app.add_handler(MessageHandler(filters.ALL, self.delete_user_message))
    
    def add_menus(self):
        self.reminder_menu = ReminderMenu(self)
        self.hls_menu = HLSMenu(self)
        #ADD MENUS HERE
        
    def run(self):
        print("Starting bot...")
        self.app.run_polling()
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.message:
            await update.message.delete()
        
        keyboard = [
            [InlineKeyboardButton("⏰ Напоминания 🔔", callback_data=TO_REMINDER_MENU)],
            [InlineKeyboardButton("💪 Здоровый образ жизни 🥦", callback_data=TO_HLS_MENU)],
            #ADD BUTTONS HERE
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        self.reminder_menu.set_up(update, context)
        user_data = self.app.user_data[update.effective_chat.id]
        if "active_message_id" in user_data and update.message:
            try:
                active_message_id = user_data.get("active_message_id")
                await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=active_message_id)
            except BadRequest as e:
                if "Message is not modified" in str(e):
                    pass
                elif "Message to delete not found":
                    pass
                else:
                    raise e
        query = update.callback_query
        sent_message = None
        if query:
            sent_message = await query.edit_message_text("📝 Выберите опцию:", reply_markup=reply_markup)
        elif update.message:
            sent_message = await update.message.reply_text("📝 Выберите опцию:", reply_markup=reply_markup)
        user_data["active_message_id"] = sent_message.message_id
    
        
    async def delete_user_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.delete()