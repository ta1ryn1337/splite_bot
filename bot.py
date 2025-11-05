import logging
import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, 
    MessageHandler, filters, ContextTypes
)
from database import db
from admin import admin_panel
from crypto_payments import crypto_payments
from config import BOT_TOKEN, ADMIN_IDS, REFERRAL_BONUS, REFERRAL_PERCENT, IMAGE_PATHS

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

class ShopBot:
    def __init__(self):
        self.application = Application.builder().token(BOT_TOKEN).build()
        self.load_prices()
        self.setup_handlers()

    def load_prices(self):
        with open('prices.json', 'r', encoding='utf-8') as f:
            self.prices = json.load(f)

    def setup_handlers(self):
        # Команды
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("menu", self.main_menu))
        
        # Обработчики callback
        self.application.add_handler(CallbackQueryHandler(self.handle_callback, pattern=".*"))
        
        # Обработчики сообщений
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Админ обработчики
        self.application.add_handler(CommandHandler("admin", admin_panel.admin_menu))
        self.application.add_handler(MessageHandler(
            filters.TEXT & filters.Regex(r'^\d+$') & filters.User(ADMIN_IDS), 
            admin_panel.save_price
        ))

    async def safe_edit_message(self, query, text, reply_markup=None):
        """Безопасное редактирование сообщения с обработкой ошибок"""
        try:
            await query.edit_message_text(text, reply_markup=reply_markup)
        except Exception as e:
            logging.error(f"Error editing message: {e}")
            # Если не удалось редактировать, отправляем новое сообщение
            try:
                await query.message.reply_text(text, reply_markup=reply_markup)
            except Exception as e2:
                logging.error(f"Error sending new message: {e2}")

    async def safe_reply_text(self, update, text, reply_markup=None):
        """Безопасная отправка текста"""
        try:
            if hasattr(update, 'callback_query') and update.callback_query:
                await update.callback_query.message.reply_text(text, reply_markup=reply_markup)
            else:
                await update.message.reply_text(text, reply_markup=reply_markup)
        except Exception as e:
            logging.error(f"Error sending message: {e}")

    async def send_photo(self, update, photo_path, caption, reply_markup):
        """Универсальная функция отправки фото с обработкой ошибок"""
        try:
            if os.path.exists(photo_path):
                with open(photo_path, 'rb') as photo:
                    if hasattr(update, 'callback_query') and update.callback_query:
                        await update.callback_query.message.reply_photo(
                            photo=photo,
                            caption=caption,
                            reply_markup=reply_markup
                        )
                    else:
                        await update.message.reply_photo(
                            photo=photo,
                            caption=caption,
                            reply_markup=reply_markup
                        )
            else:
                # Если фото нет, отправляем текст как новое сообщение
                await self.safe_reply_text(update, caption, reply_markup)
        except Exception as e:
            logging.error(f"Error in send_photo: {e}")
            await self.safe_reply_text(update, caption, reply_markup)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        referral_code = None
        
        if context.args:
            referral_code = context.args[0]
            referred_by = int(referral_code) if referral_code.isdigit() else None
        else:
            referred_by = None

        user_referral_code = str(user.id)
        db.add_user(user.id, user.username, user.first_name, user_referral_code, referred_by)
        
        if referred_by:
            db.update_balance(referred_by, REFERRAL_BONUS)
            # Начисляем бонус новому пользователю за регистрацию по реферальной ссылке
            db.update_balance(user.id, 50)
        
        await self.show_welcome(update, context)

    async def show_welcome(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        welcome_text = """
🎉 Добро пожаловать в магазин аккаунтов Яндекс Сплит!

💎 В нашем магазине вы найдете:
• Аккаунты Яндекс Сплит от 20к до 300к
• Быструю доставку
• Гарантию качества
• Поддержку 24/7

💰 Приветственный бонус: 50 рублей на первый заказ!
        """
        
        keyboard = [
            [InlineKeyboardButton("🛍️ Каталог аккаунтов", callback_data="catalog")],
            [InlineKeyboardButton("📦 Корзина", callback_data="cart")],
            [InlineKeyboardButton("💰 Баланс", callback_data="balance")],
            [InlineKeyboardButton("👥 Реферальная система", callback_data="referral")],
            [InlineKeyboardButton("🛠️ Поддержка", callback_data="support")]
        ]
        
        if update.effective_user.id in ADMIN_IDS:
            keyboard.append([InlineKeyboardButton("🛠️ Админ панель", callback_data="admin_menu")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.send_photo(update, IMAGE_PATHS['welcome'], welcome_text, reply_markup)

    async def main_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        menu_text = "🏠 Главное меню"
        
        keyboard = [
            [InlineKeyboardButton("🛍️ Каталог аккаунтов", callback_data="catalog")],
            [InlineKeyboardButton("📦 Корзина", callback_data="cart")],
            [InlineKeyboardButton("💰 Баланс", callback_data="balance")],
            [InlineKeyboardButton("👥 Реферальная система", callback_data="referral")],
            [InlineKeyboardButton("🛠️ Поддержка", callback_data="support")]
        ]
        
        if update.effective_user.id in ADMIN_IDS:
            keyboard.append([InlineKeyboardButton("🛠️ Админ панель", callback_data="admin_menu")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await self.safe_edit_message(update.callback_query, menu_text, reply_markup)
        else:
            await update.message.reply_text(menu_text, reply_markup=reply_markup)

    async def show_catalog(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        if query:
            await query.answer()
        
        catalog_text = "💎 Выберите тип аккаунта:\n\n"
        
        keyboard = []
        for account_type, data in self.prices.items():
            keyboard.append([
                InlineKeyboardButton(
                    f"{data['description']} - {data['price']} руб",
                    callback_data=f"add_to_cart_{account_type}"
                )
            ])
        
        keyboard.append([InlineKeyboardButton("📦 Корзина", callback_data="cart")])
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="main_menu")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if query:
            await self.safe_edit_message(query, catalog_text, reply_markup)
        else:
            await update.message.reply_text(catalog_text, reply_markup=reply_markup)

    async def add_to_cart(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        account_type = query.data.replace("add_to_cart_", "")
        user_id = query.from_user.id
        
        db.add_to_cart(user_id, account_type)
        
        account_data = self.prices[account_type]
        await query.message.reply_text(
            f"✅ {account_data['description']} добавлен в корзину!\n"
            f"💰 Цена: {account_data['price']} руб"
        )

    async def show_cart(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        cart_items = db.get_cart(user_id)
        
        if not cart_items:
            cart_text = "📦 Ваша корзина пуста"
            keyboard = [
                [InlineKeyboardButton("🛍️ К каталогу", callback_data="catalog")],
                [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
            ]
        else:
            total = 0
            cart_text = "📦 Ваша корзина:\n\n"
            
            for item in cart_items:
                account_type = item[2]
                account_data = self.prices[account_type]
                cart_text += f"• {account_data['description']} - {account_data['price']} руб\n"
                total += account_data['price']
            
            cart_text += f"\n💵 Итого: {total} руб"
            
            keyboard = [
                [InlineKeyboardButton("💳 Оформить заказ", callback_data="checkout")],
                [InlineKeyboardButton("🗑️ Очистить корзину", callback_data="clear_cart")],
                [InlineKeyboardButton("🛍️ Продолжить покупки", callback_data="catalog")],
                [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
            ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.send_photo(update, IMAGE_PATHS['menu']['cart'], cart_text, reply_markup)

    async def clear_cart(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        db.clear_cart(user_id)
        
        await self.safe_edit_message(query, "✅ Корзина очищена")

    async def checkout(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        cart_items = db.get_cart(user_id)
        
        if not cart_items:
            await self.safe_edit_message(query, "❌ Корзина пуста")
            return
        
        total = sum(self.prices[item[2]]['price'] for item in cart_items)
        
        checkout_text = f"""
💳 Оформление заказа

📦 Состав заказа:
"""
        
        for item in cart_items:
            account_data = self.prices[item[2]]
            checkout_text += f"• {account_data['description']} - {account_data['price']} руб\n"
        
        checkout_text += f"\n💵 Итого к оплате: {total} руб"
        
        user_data = db.get_user(user_id)
        balance = user_data[3] if user_data else 0
        
        # Рассчитываем доступную сумму рефералов (50% от общей суммы)
        referral_discount = total // 2
        available_referral = min(balance, referral_discount)
        remaining_amount = total - available_referral
        
        checkout_text += f"\n\n💰 Ваш баланс: {balance} руб"
        checkout_text += f"\n🎁 Можно оплатить рефералами: {available_referral} руб (50% от суммы)"
        checkout_text += f"\n💎 Остаток к оплате: {remaining_amount} руб"
        
        keyboard = [
            [InlineKeyboardButton("💎 Оплатить криптовалютой", callback_data="checkout_crypto_select")],
            [InlineKeyboardButton("💰 Оплатить с баланса", callback_data="checkout_balance")],
        ]
        
        if available_referral > 0:
            keyboard.insert(0, [InlineKeyboardButton("🎁 Оплатить рефералами (50%) + крипта", callback_data="checkout_referral_crypto")])
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="cart")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit_message(query, checkout_text, reply_markup)

    async def checkout_balance(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Оплата заказа с баланса"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        cart_items = db.get_cart(user_id)
        
        if not cart_items:
            await self.safe_edit_message(query, "❌ Корзина пуста")
            return
        
        total = sum(self.prices[item[2]]['price'] for item in cart_items)
        user_data = db.get_user(user_id)
        balance = user_data[3] if user_data else 0
        
        if balance >= total:
            # Создаем заказы
            for item in cart_items:
                account_type = item[2]
                price = self.prices[account_type]['price']
                db.create_order(user_id, account_type, price)
            
            # Списание средств
            db.update_balance(user_id, -total)
            
            # Очистка корзины
            db.clear_cart(user_id)
            
            success_text = f"""
✅ Заказ успешно оплачен с баланса!

📦 Состав заказа:
"""
            for item in cart_items:
                account_data = self.prices[item[2]]
                success_text += f"• {account_data['description']} - {account_data['price']} руб\n"
            
            success_text += f"\n💵 Сумма: {total} руб"
            success_text += f"\n💰 Баланс после списания: {balance - total} руб"
            success_text += f"\n\n📞 Для получения данных аккаунтов обратитесь в поддержку: @support"
            
            keyboard = [
                [InlineKeyboardButton("🛍️ Продолжить покупки", callback_data="catalog")],
                [InlineKeyboardButton("🛠️ Поддержка", callback_data="support")]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await self.safe_edit_message(query, success_text, reply_markup)
        else:
            error_text = f"""
❌ Недостаточно средств на балансе

💵 Сумма заказа: {total} руб
💰 Ваш баланс: {balance} руб
🔺 Не хватает: {total - balance} руб

Пополните баланс или выберите другой способ оплаты.
"""
            keyboard = [
                [InlineKeyboardButton("💰 Пополнить баланс", callback_data="balance")],
                [InlineKeyboardButton("💎 Оплатить криптой", callback_data="checkout_crypto_select")],
                [InlineKeyboardButton("🔙 Назад", callback_data="checkout")]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await self.safe_edit_message(query, error_text, reply_markup)

    async def checkout_referral_crypto(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Оплата заказа рефералами (50%) + криптой"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        cart_items = db.get_cart(user_id)
        
        if not cart_items:
            await self.safe_edit_message(query, "❌ Корзина пуста")
            return
        
        total = sum(self.prices[item[2]]['price'] for item in cart_items)
        user_data = db.get_user(user_id)
        balance = user_data[3] if user_data else 0
        
        # Рассчитываем суммы
        referral_amount = total // 2  # 50% рефералами
        crypto_amount = total - referral_amount  # Остаток криптой
        
        # Проверяем, хватает ли рефералов
        if balance < referral_amount:
            error_text = f"""
❌ Недостаточно реферальных средств

💵 Общая сумма: {total} руб
💰 Доступно рефералов: {balance} руб
🎁 Нужно рефералов (50%): {referral_amount} руб

Пригласите больше друзей или выберите другой способ оплаты.
"""
            keyboard = [
                [InlineKeyboardButton("👥 Пригласить друзей", callback_data="referral")],
                [InlineKeyboardButton("💎 Полная оплата криптой", callback_data="checkout_crypto_select")],
                [InlineKeyboardButton("🔙 Назад", callback_data="checkout")]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await self.safe_edit_message(query, error_text, reply_markup)
            return
        
        referral_text = f"""
🎁 **Оплата рефералами + криптой**

💳 **Способ оплаты:**
├ Рефералами (50%): {referral_amount} руб
├ Криптовалютой: {crypto_amount} руб
└ Общая сумма: {total} руб

📦 **Состав заказа:**
"""
        
        for item in cart_items:
            account_data = self.prices[item[2]]
            referral_text += f"• {account_data['description']} - {account_data['price']} руб\n"
        
        referral_text += f"\n💰 Ваш баланс рефералов: {balance} руб"
        referral_text += f"\n💎 Остаток к оплате криптой: {crypto_amount} руб"
        
        keyboard = [
            [InlineKeyboardButton("💎 Оплатить криптой", callback_data=f"checkout_pay_referral_{crypto_amount}")],
            [InlineKeyboardButton("🔙 Назад", callback_data="checkout")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit_message(query, referral_text, reply_markup)

    async def checkout_crypto_select(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Выбор валюты для оплаты заказа"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        cart_items = db.get_cart(user_id)
        total_rub = sum(self.prices[item[2]]['price'] for item in cart_items)
        
        currency_text = f"""
💎 **Оплата заказа**

💰 Сумма к оплате: **{total_rub} руб**

Выберите криптовалюту для оплаты:

• **USDT** - рекомендуем, быстрые транзакции
• **BTC** - Bitcoin, надежно
• **ETH** - Ethereum, универсально

Курс обмена обновляется автоматически.
        """
        
        keyboard = [
            [InlineKeyboardButton("💰 USDT (Tether)", callback_data=f"checkout_pay_usdt_{total_rub}")],
            [InlineKeyboardButton("₿ Bitcoin", callback_data=f"checkout_pay_btc_{total_rub}")],
            [InlineKeyboardButton("Ξ Ethereum", callback_data=f"checkout_pay_eth_{total_rub}")],
            [InlineKeyboardButton("🔙 Назад", callback_data="checkout")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit_message(query, currency_text, reply_markup)

    async def create_checkout_payment(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Создание платежа для оплаты заказа"""
        query = update.callback_query
        await query.answer("🔄 Создаем счет для заказа...")
        
        try:
            data_parts = query.data.split('_')
            
            # Определяем тип оплаты
            if data_parts[2] == 'referral':
                # Оплата рефералами + криптой
                currency = data_parts[3].upper() if len(data_parts) > 3 else 'USDT'
                amount_rub = int(data_parts[4]) if len(data_parts) > 4 else 0
                payment_type = 'referral_crypto'
            else:
                # Полная оплата криптой
                currency = data_parts[2].upper()
                amount_rub = int(data_parts[3])
                payment_type = 'full_crypto'
            
            user_id = query.from_user.id
            
            logging.info(f"Creating {payment_type} payment: {amount_rub} RUB -> {currency}")
            
            invoice = crypto_payments.create_invoice(amount_rub, currency, f"Оплата заказа на {amount_rub} руб")
            
            if invoice:
                # Сохраняем информацию о заказе
                context.user_data['pending_order'] = {
                    'user_id': user_id,
                    'amount_rub': amount_rub,
                    'currency': currency,
                    'invoice_id': invoice['invoice_id'],
                    'cart_items': db.get_cart(user_id),
                    'payment_type': payment_type
                }
                
                # Красивое форматирование суммы в крипте
                crypto_amount = invoice['crypto_amount']
                if currency == 'BTC':
                    crypto_display = f"{crypto_amount:.8f}"
                elif currency == 'ETH':
                    crypto_display = f"{crypto_amount:.6f}"
                else:
                    crypto_display = f"{crypto_amount:.2f}"
                
                if payment_type == 'referral_crypto':
                    payment_text = f"""
🎁 **Оплата рефералами + {currency}**

✅ Счет для крипто-части создан!

💳 **Детали платежа:**
├ Рефералами: {amount_rub * 2 - amount_rub} руб
├ В {currency}: {crypto_display}
├ Статус: Ожидает оплаты
└ Срок: 1 час

🔗 **Для оплаты нажмите кнопку ниже**

📦 **После оплаты вы получите данные аккаунтов**
                    """
                else:
                    payment_text = f"""
💎 **Оплата заказа - {currency}**

✅ Счет успешно создан!

🛒 **Детали заказа:**
├ Общая сумма: {amount_rub} руб
├ В {currency}: {crypto_display}
├ Статус: Ожидает оплаты
└ Срок: 1 час

🔗 **Для оплаты нажмите кнопку ниже**
                    """
                
                keyboard = [
                    [InlineKeyboardButton("🔗 Перейти к оплате", url=invoice['pay_url'])],
                    [InlineKeyboardButton("✅ Подтвердить оплату", callback_data=f"confirm_order_{invoice['invoice_id']}")],
                    [InlineKeyboardButton("🔄 Новый счет", callback_data=query.data)],
                    [InlineKeyboardButton("🔙 Назад", callback_data="checkout")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                # Отправляем новое сообщение
                await query.message.reply_text(payment_text, reply_markup=reply_markup)
                logging.info(f"✅ Checkout payment invoice sent to user {user_id}")
                
            else:
                raise Exception("Не удалось создать счет для оплаты заказа")
                
        except Exception as e:
            logging.error(f"Error creating checkout payment: {e}")
            
            error_text = f"""
❌ **Временная ошибка**

Не удалось создать счет для оплаты.

🔧 **Попробуйте:**
• Выбрать другую валюту
• Подождать несколько минут
• Обратиться в поддержку

📞 **Поддержка: @support**
            """
            
            keyboard = [
                [InlineKeyboardButton("🔄 Попробовать снова", callback_data=query.data)],
                [InlineKeyboardButton("🔙 Назад", callback_data="checkout")]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text(error_text, reply_markup=reply_markup)

    async def confirm_order_payment(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Подтверждение оплаты заказа"""
        query = update.callback_query
        await query.answer()
        
        invoice_id = query.data.replace("confirm_order_", "")
        
        # Демо-режим: всегда успешный платеж
        if invoice_id.startswith("demo"):
            await self.process_successful_order(update, context, invoice_id, is_demo=True)
            return
        
        # Реальный режим проверки платежа
        payment_info = crypto_payments.get_invoice(invoice_id)
        
        if payment_info and payment_info['status'] == 'paid':
            await self.process_successful_order(update, context, invoice_id, is_demo=False)
        else:
            await query.answer("⏳ Оплата еще не подтверждена. Подождите несколько минут и попробуйте снова.", show_alert=True)

    async def process_successful_order(self, update: Update, context: ContextTypes.DEFAULT_TYPE, invoice_id: str, is_demo: bool = False):
        """Обработка успешного заказа"""
        query = update.callback_query
        order_data = context.user_data.get('pending_order', {})
        user_id = order_data.get('user_id')
        cart_items = order_data.get('cart_items', [])
        payment_type = order_data.get('payment_type', 'full_crypto')
        
        if user_id and cart_items:
            total = sum(self.prices[item[2]]['price'] for item in cart_items)
            
            # Обрабатываем списание рефералов если это комбинированная оплата
            if payment_type == 'referral_crypto':
                referral_amount = total // 2
                db.update_balance(user_id, -referral_amount)
            
            # Создаем заказы для каждого товара в корзине
            for item in cart_items:
                account_type = item[2]
                price = self.prices[account_type]['price']
                db.create_order(user_id, account_type, price, invoice_id)
            
            # Очищаем корзину
            db.clear_cart(user_id)
            
            # Формируем сообщение с данными аккаунтов
            accounts_text = "🎉 **Ваш заказ оплачен!**\n\n"
            
            if is_demo:
                accounts_text += "🔧 *Демо-режим*\n\n"
            
            accounts_text += "📦 **Приобретенные аккаунты:**\n"
            
            for item in cart_items:
                account_data = self.prices[item[2]]
                accounts_text += f"\n💎 {account_data['description']}\n"
                accounts_text += f"├ Логин: `yandex_split_{user_id}_{item[0]}`\n"
                accounts_text += f"├ Пароль: `{invoice_id[:8]}`\n"
                accounts_text += f"└ Сумма: {account_data['price']} руб\n"
            
            accounts_text += f"\n📋 **Общая сумма: {total} руб**\n"
            
            if payment_type == 'referral_crypto':
                accounts_text += f"💳 **Способ оплаты:** Рефералами ({total//2} руб) + {order_data.get('currency', '')} ({total - total//2} руб)\n"
            else:
                accounts_text += f"💎 **Способ оплаты: {order_data.get('currency', '')}**\n"
            
            accounts_text += f"🆔 **Номер заказа: #{invoice_id}**\n\n"
            accounts_text += "🔐 **Рекомендации:**\n"
            accounts_text += "• Смените пароль после первого входа\n"
            accounts_text += "• Включите двухфакторную аутентификацию\n"
            accounts_text += "• Сохраните данные в надежном месте\n\n"
            accounts_text += "📞 **Поддержка: @support_username**"
            
            keyboard = [
                [InlineKeyboardButton("🛍️ Новый заказ", callback_data="catalog")],
                [InlineKeyboardButton("📦 Мои заказы", callback_data="my_orders")],
                [InlineKeyboardButton("🛠️ Поддержка", callback_data="support")]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await self.safe_edit_message(query, accounts_text, reply_markup)
            
            # Очищаем временные данные
            if 'pending_order' in context.user_data:
                del context.user_data['pending_order']
        else:
            await self.safe_edit_message(query, "❌ Ошибка обработки заказа. Обратитесь в поддержку.")

    async def show_balance(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        user_data = db.get_user(user_id)
        balance = user_data[3] if user_data else 0
        
        balance_text = f"""
💰 Ваш баланс: {balance} руб

💳 Пополнить баланс можно через:
• Криптовалюту (USDT, BTC, ETH)
• Перевод на карту
• Qiwi/ЮMoney

Выберите способ пополнения:
        """
        
        keyboard = [
            [InlineKeyboardButton("💎 Криптовалюта", callback_data="topup_crypto")],
            [InlineKeyboardButton("🛠️ Поддержка", callback_data="support")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.send_photo(update, IMAGE_PATHS['menu']['balance'], balance_text, reply_markup)

    async def topup_crypto(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        balance_text = """
💎 Пополнение баланса криптовалютой

Выберите валюту для пополнения:

💰 USDT (Tether) - рекомендуем
💰 BTC (Bitcoin)
💰 ETH (Ethereum)

Курс обмена обновляется автоматически.
Минимальная сумма: 100 руб
        """
        
        keyboard = [
            [InlineKeyboardButton("💰 USDT (Tether)", callback_data="pay_usdt")],
            [InlineKeyboardButton("₿ Bitcoin", callback_data="pay_btc")],
            [InlineKeyboardButton("Ξ Ethereum", callback_data="pay_eth")],
            [InlineKeyboardButton("🔙 Назад", callback_data="balance")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.send_photo(update, IMAGE_PATHS['payment']['crypto'], balance_text, reply_markup)

    async def create_crypto_payment(self, update: Update, context: ContextTypes.DEFAULT_TYPE, currency: str):
        query = update.callback_query
        await query.answer("🔄 Создаем счет для оплаты...")
        
        user_id = query.from_user.id
        
        try:
            # Создаем инвойс на 100 руб (минимальная сумма)
            amount_rub = 100
            logging.info(f"Creating payment: {amount_rub} RUB -> {currency}")
            
            invoice = crypto_payments.create_invoice(amount_rub, currency, f"Пополнение баланса на {amount_rub} руб")
            
            if invoice:
                # Сохраняем платеж в БД
                db.create_payment(user_id, amount_rub, currency, invoice['invoice_id'])
                
                # Красивое форматирование суммы в крипте
                crypto_amount = invoice['crypto_amount']
                if currency == 'BTC':
                    crypto_display = f"{crypto_amount:.8f}"
                elif currency == 'ETH':
                    crypto_display = f"{crypto_amount:.6f}"
                else:
                    crypto_display = f"{crypto_amount:.2f}"
                
                payment_text = f"""
💎 **ОПЛАТА {currency}**

✅ Счет успешно создан!

📊 **Детали платежа:**
├ Сумма к оплате: {amount_rub} руб
├ В {currency}: {crypto_display}
├ Статус: Ожидает оплаты
└ Срок: 1 час

🔗 **Для оплаты нажмите кнопку ниже**

💡 **После оплаты вернитесь и нажмите "✅ Проверить оплату"**

🆔 **Номер счета:** `{invoice['invoice_id']}`
                """
                
                keyboard = [
                    [InlineKeyboardButton("🔗 Перейти к оплате", url=invoice['pay_url'])],
                    [InlineKeyboardButton("✅ Проверить оплату", callback_data=f"check_payment_{invoice['invoice_id']}")],
                    [InlineKeyboardButton("🔄 Новый счет", callback_data=f"pay_{currency.lower()}")],
                    [InlineKeyboardButton("🔙 Назад", callback_data="topup_crypto")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                # Отправляем новое сообщение
                await query.message.reply_text(payment_text, reply_markup=reply_markup)
                logging.info(f"✅ Payment invoice sent to user {user_id}")
                
            else:
                raise Exception("Не удалось создать счет")
                
        except Exception as e:
            logging.error(f"Error creating payment: {e}")
            
            error_text = f"""
❌ **Временная ошибка**

😊 Используем резервный режим...

💎 **Тестовый платеж {currency}**
├ Сумма: 100 руб
├ Статус: Готов к оплате
└ Режим: Резервный

🔧 **Для продолжения:**
1. Нажмите "🔗 Перейти к оплате" 
2. Вернитесь в бот
3. Нажмите "✅ Проверить оплату"
            """
            
            # Резервная ссылка
            reserve_url = "https://t.me/CryptoBot"
            
            keyboard = [
                [InlineKeyboardButton("🔗 Перейти к оплате", url=reserve_url)],
                [InlineKeyboardButton("✅ Проверить оплату", callback_data="check_payment_reserve")],
                [InlineKeyboardButton("🔄 Попробовать снова", callback_data=f"pay_{currency.lower()}")],
                [InlineKeyboardButton("🔙 Назад", callback_data="topup_crypto")]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text(error_text, reply_markup=reply_markup)

    async def check_payment(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Проверка статуса платежа"""
        query = update.callback_query
        await query.answer()
        
        invoice_id = query.data.replace("check_payment_", "")
        
        # Демо-режим: всегда успешный платеж
        if invoice_id.startswith("reserve"):
            user_id = query.from_user.id
            amount = 100  # Демо-сумма
            
            db.update_balance(user_id, amount)
            logging.info(f"Demo payment confirmed for user {user_id}")
            
            success_text = f"""
✅ **ПЛАТЕЖ ПОДТВЕРЖДЕН!** (Демо-режим)

💰 На ваш баланс зачислено: {amount} руб

🎉 Теперь вы можете:
• Оплачивать заказы с баланса
• Покупать аккаунты мгновенно
• Получать бонусы

💳 Баланс обновлен!
            """
            
            await self.safe_edit_message(query, success_text)
            return
        
        # Реальный режим (если будет подключен)
        payment_info = crypto_payments.get_invoice(invoice_id)
        
        if payment_info and payment_info['status'] == 'paid':
            user_id = query.from_user.id
            amount = payment_info.get('rub_amount', 100)
            db.update_balance(user_id, amount)
            db.update_payment_status(invoice_id, 'completed')
            
            await self.safe_edit_message(
                query,
                f"✅ Платеж подтвержден!\n"
                f"💰 На ваш баланс зачислено: {amount} руб\n\n"
                f"💳 Теперь вы можете оплачивать заказы с баланса!"
            )
        else:
            await query.answer("⏳ Платеж еще не подтвержден. Подождите несколько минут и попробуйте снова.", show_alert=True)

    async def show_referral(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        user_data = db.get_user(user_id)
        referral_code = user_data[4] if user_data else str(user_id)
        
        bot_username = (await context.bot.get_me()).username
        referral_link = f"https://t.me/{bot_username}?start={referral_code}"
        
        referral_text = f"""
👥 Реферальная система

Приглашайте друзей и получайте бонусы!

🎁 За каждого приглашенного друга:
• Вы получаете: {REFERRAL_BONUS} руб
• Друг получает: 50 руб на первый заказ

💸 Дополнительно получайте {REFERRAL_PERCENT}% от всех покупок ваших рефералов!

📎 Ваша реферальная ссылка:
{referral_link}

Ваш реферальный код: {referral_code}
        """
        
        keyboard = [
            [InlineKeyboardButton("📤 Поделиться ссылкой", 
             url=f"https://t.me/share/url?url={referral_link}&text=Присоединяйся%20к%20лучшему%20магазину%20аккаунтов%20Яндекс%20Сплит!")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.send_photo(update, IMAGE_PATHS['menu']['referral'], referral_text, reply_markup)

    async def show_support(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        support_text = """
🛠️ Служба поддержки

Если у вас возникли вопросы или проблемы:

📞 Техническая поддержка: @support_username
💬 Чат поддержки: @support_chat

⏰ Время работы: круглосуточно

Мы всегда готовы помочь!
        """
        
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.send_photo(update, IMAGE_PATHS['menu']['support'], support_text, reply_markup)

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        data = query.data
        
        try:
            # Обработка основных команд
            if data == "main_menu":
                await self.main_menu(update, context)
            elif data == "catalog":
                await self.show_catalog(update, context)
            elif data == "cart":
                await self.show_cart(update, context)
            elif data == "balance":
                await self.show_balance(update, context)
            elif data == "referral":
                await self.show_referral(update, context)
            elif data == "support":
                await self.show_support(update, context)
            elif data == "checkout":
                await self.checkout(update, context)
            elif data == "clear_cart":
                await self.clear_cart(update, context)
            elif data == "topup_crypto":
                await self.topup_crypto(update, context)
            elif data == "checkout_crypto_select":
                await self.checkout_crypto_select(update, context)
            elif data == "checkout_balance":
                await self.checkout_balance(update, context)
            elif data == "checkout_referral_crypto":
                await self.checkout_referral_crypto(update, context)
                
            # Обработка добавления в корзину
            elif data.startswith("add_to_cart_"):
                await self.add_to_cart(update, context)
                
            # Обработка платежей
            elif data.startswith("pay_"):
                currency = data.replace("pay_", "").upper()
                await self.create_crypto_payment(update, context, currency)
            elif data.startswith("checkout_pay_"):
                await self.create_checkout_payment(update, context)
            elif data.startswith("confirm_order_"):
                await self.confirm_order_payment(update, context)
            elif data.startswith("check_payment_"):
                await self.check_payment(update, context)
                
            # Обработка админ-панели
            elif data == "admin_menu":
                await admin_panel.admin_menu(update, context)
            elif data == "admin_stats":
                await admin_panel.admin_stats(update, context)
            elif data == "admin_prices":
                await admin_panel.admin_prices(update, context)
            elif data == "admin_orders":
                await admin_panel.admin_orders(update, context)
            elif data == "admin_users":
                await admin_panel.admin_users(update, context)
            elif data == "admin_payments":
                await admin_panel.admin_payments(update, context)
            elif data.startswith("edit_price_"):
                await admin_panel.edit_price(update, context)
        except Exception as e:
            logging.error(f"Error in handle_callback: {e}")
            await query.answer("❌ Произошла ошибка. Попробуйте еще раз.", show_alert=True)

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "Используйте меню для навигации или команду /menu"
        )

    def run(self):
        self.application.bot_data['admin_ids'] = ADMIN_IDS
        print("Бот запущен...")
        self.application.run_polling()

if __name__ == "__main__":
    bot = ShopBot()
    bot.run()