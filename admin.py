import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, MessageHandler, filters
from database import db
from config import IMAGE_PATHS, ADMIN_IDS

class AdminPanel:
    def __init__(self):
        self.load_prices()

    def load_prices(self):
        with open('prices.json', 'r', encoding='utf-8') as f:
            self.prices = json.load(f)

    def save_prices(self):
        with open('prices.json', 'w', encoding='utf-8') as f:
            json.dump(self.prices, f, ensure_ascii=False, indent=2)

    def is_admin(self, user_id, context):
        """Проверка прав администратора"""
        return user_id in context.bot_data.get('admin_ids', ADMIN_IDS)

    async def admin_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if not self.is_admin(user_id, context):
            if update.callback_query:
                await update.callback_query.answer("❌ Доступ запрещен", show_alert=True)
            else:
                await update.message.reply_text("❌ Доступ запрещен")
            return

        keyboard = [
            [InlineKeyboardButton("📊 Статистика", callback_data="admin_stats")],
            [InlineKeyboardButton("💰 Управление ценами", callback_data="admin_prices")],
            [InlineKeyboardButton("📦 Заказы", callback_data="admin_orders")],
            [InlineKeyboardButton("👥 Пользователи", callback_data="admin_users")],
            [InlineKeyboardButton("💳 Платежи", callback_data="admin_payments")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        # Проверяем откуда пришел запрос
        if update.callback_query:
            await update.callback_query.edit_message_text("🛠️ Админ панель", reply_markup=reply_markup)
        else:
            await update.message.reply_text("🛠️ Админ панель", reply_markup=reply_markup)

    async def admin_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        if not self.is_admin(update.effective_user.id, context):
            await query.answer("❌ Доступ запрещен", show_alert=True)
            return

        # Получаем статистику из базы данных
        try:
            # Общее количество пользователей
            cursor = db.conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM users')
            total_users = cursor.fetchone()[0]
            
            # Общее количество заказов
            cursor.execute('SELECT COUNT(*) FROM orders')
            total_orders = cursor.fetchone()[0]
            
            # Ожидающие заказы
            cursor.execute('SELECT COUNT(*) FROM orders WHERE status = "pending"')
            pending_orders = cursor.fetchone()[0]
            
            # Выполненные заказы
            cursor.execute('SELECT COUNT(*) FROM orders WHERE status = "completed"')
            completed_orders = cursor.fetchone()[0]
            
            # Общий доход
            cursor.execute('SELECT SUM(price) FROM orders WHERE status = "completed"')
            total_revenue = cursor.fetchone()[0] or 0

        except Exception as e:
            total_users = total_orders = pending_orders = completed_orders = total_revenue = 0

        stats_text = f"""
📊 Статистика магазина:

👥 Всего пользователей: {total_users}
📦 Всего заказов: {total_orders}
⏳ Ожидающие заказы: {pending_orders}
✅ Выполненные заказы: {completed_orders}
💰 Общий доход: {total_revenue} руб
        """

        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="admin_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(stats_text, reply_markup=reply_markup)

    async def admin_prices(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        if not self.is_admin(update.effective_user.id, context):
            await query.answer("❌ Доступ запрещен", show_alert=True)
            return

        keyboard = []
        for account_type, data in self.prices.items():
            keyboard.append([
                InlineKeyboardButton(
                    f"{data['description']} - {data['price']} руб",
                    callback_data=f"edit_price_{account_type}"
                )
            ])
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="admin_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text("💰 Управление ценами:", reply_markup=reply_markup)

    async def edit_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        if not self.is_admin(update.effective_user.id, context):
            await query.answer("❌ Доступ запрещен", show_alert=True)
            return

        account_type = query.data.replace("edit_price_", "")
        context.user_data['editing_price'] = account_type

        current_price = self.prices[account_type]['price']
        current_crypto_price = self.prices[account_type].get('crypto_price', current_price)
        
        await query.edit_message_text(
            f"Редактирование: {self.prices[account_type]['description']}\n\n"
            f"Текущая цена: {current_price} руб\n"
            f"Цена в крипте: {current_crypto_price} руб\n\n"
            "Введите новую цену в рублях:"
        )

    async def save_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        if not self.is_admin(user_id, context):
            return

        if 'editing_price' not in context.user_data:
            return

        try:
            new_price = int(update.message.text)
            account_type = context.user_data['editing_price']
            
            self.prices[account_type]['price'] = new_price
            self.prices[account_type]['crypto_price'] = new_price
            self.save_prices()
            
            del context.user_data['editing_price']
            
            await update.message.reply_text("✅ Цена успешно обновлена!")
            
            # Возвращаемся в меню управления ценами
            keyboard = [[InlineKeyboardButton("🔙 В админ панель", callback_data="admin_prices")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text("Выберите действие:", reply_markup=reply_markup)
            
        except ValueError:
            await update.message.reply_text("❌ Пожалуйста, введите корректное число")

    async def admin_orders(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        if not self.is_admin(update.effective_user.id, context):
            await query.answer("❌ Доступ запрещен", show_alert=True)
            return

        orders = db.get_orders()
        
        if not orders:
            orders_text = "📦 Заказов пока нет"
        else:
            orders_text = "📦 Последние заказы:\n\n"
            for order in orders[:10]:  # Показываем последние 10 заказов
                user = db.get_user(order[1])
                username = f"@{user[1]}" if user and user[1] else "N/A"
                status_emoji = "✅" if order[4] == 'completed' else "⏳"
                orders_text += f"{status_emoji} Заказ #{order[0]}\n"
                orders_text += f"👤 Пользователь: {username}\n"
                orders_text += f"📦 Аккаунт: {order[2]}\n"
                orders_text += f"💰 Сумма: {order[3]} руб\n"
                orders_text += f"📅 Дата: {order[5]}\n"
                orders_text += f"Статус: {order[4]}\n\n"

        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="admin_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(orders_text, reply_markup=reply_markup)

    async def admin_payments(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        if not self.is_admin(update.effective_user.id, context):
            await query.answer("❌ Доступ запрещен", show_alert=True)
            return

        # Получаем платежи из базы данных
        try:
            cursor = db.conn.cursor()
            cursor.execute('SELECT * FROM payments ORDER BY created_at DESC LIMIT 10')
            payments = cursor.fetchall()
            
            if not payments:
                payments_text = "💳 Платежей пока нет"
            else:
                payments_text = "💳 Последние платежи:\n\n"
                for payment in payments:
                    status_emoji = "✅" if payment[5] == 'completed' else "⏳"
                    payments_text += f"{status_emoji} Платеж #{payment[0]}\n"
                    payments_text += f"👤 User ID: {payment[1]}\n"
                    payments_text += f"💰 Сумма: {payment[2]} {payment[3]}\n"
                    payments_text += f"📅 Дата: {payment[7]}\n"
                    payments_text += f"Статус: {payment[5]}\n\n"
        except Exception as e:
            payments_text = "💳 Информация о платежах временно недоступна"

        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="admin_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(payments_text, reply_markup=reply_markup)

    async def admin_users(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        if not self.is_admin(update.effective_user.id, context):
            await query.answer("❌ Доступ запрещен", show_alert=True)
            return

        # Получаем пользователей из базы данных
        try:
            cursor = db.conn.cursor()
            cursor.execute('SELECT user_id, username, balance, created_at FROM users ORDER BY created_at DESC LIMIT 10')
            users = cursor.fetchall()
            
            users_text = "👥 Последние пользователи:\n\n"
            for user in users:
                username = f"@{user[1]}" if user[1] else "N/A"
                users_text += f"👤 {username} (ID: {user[0]})\n"
                users_text += f"💰 Баланс: {user[2]} руб\n"
                users_text += f"📅 Регистрация: {user[3]}\n\n"
        except Exception as e:
            users_text = "👥 Информация о пользователях временно недоступна"

        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="admin_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(users_text, reply_markup=reply_markup)

admin_panel = AdminPanel()