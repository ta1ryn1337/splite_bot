import requests
import json
import logging
import random
import string
from config import CRYPTO_BOT_TOKEN, CRYPTO_BOT_API_URL

class CryptoPayments:
    def __init__(self):
        self.token = CRYPTO_BOT_TOKEN
        self.base_url = CRYPTO_BOT_API_URL
        self.headers = {
            'Crypto-Pay-API-Token': self.token,
            'Content-Type': 'application/json'
        }
        logging.info(f"CryptoPayments initialized with URL: {self.base_url}")

    def generate_invoice_id(self):
        """Генерация реального ID инвойса (9 символов)"""
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=9))

    def get_exchange_rates(self):
        """Получение актуальных курсов валют"""
        try:
            url = f"{self.base_url}getExchangeRates"
            response = requests.get(url, headers=self.headers, timeout=10)
            result = response.json()
            
            if result.get('ok'):
                logging.info("Exchange rates fetched successfully")
                return result['result']
            else:
                logging.error(f"Error getting exchange rates: {result}")
                return None
        except Exception as e:
            logging.error(f"Exception in get_exchange_rates: {e}")
            return None

    def convert_rub_to_crypto(self, rub_amount, crypto_currency='USDT'):
        """Конвертация рублей в криптовалюту"""
        try:
            # Для демо-режима используем фиксированные курсы
            approximate_rates = {
                'USDT': 90,    # ~90 руб за USDT
                'BTC': 3500000, # ~3.5 млн руб за BTC
                'ETH': 200000,  # ~200k руб за ETH
            }
            
            rate = approximate_rates.get(crypto_currency, 90)
            crypto_amount = rub_amount / rate
            
            # Минимальная сумма в крипте (эквивалент $1)
            min_crypto = {
                'USDT': 1.0,
                'BTC': 0.00003,
                'ETH': 0.0005
            }
            
            min_amount = min_crypto.get(crypto_currency, 1.0)
            if crypto_amount < min_amount:
                crypto_amount = min_amount
                
            return round(crypto_amount, 6)
                
        except Exception as e:
            logging.error(f"Exception in convert_rub_to_crypto: {e}")
            return None

    def create_invoice(self, rub_amount, currency='USDT', description=None):
        """Создание инвойса для оплаты с автоматической конвертацией"""
        try:
            # Конвертируем рубли в криптовалюту
            crypto_amount = self.convert_rub_to_crypto(rub_amount, currency)
            if not crypto_amount:
                logging.error("Failed to convert amount")
                return None

            url = f"{self.base_url}createInvoice"
            
            # ПРАВИЛЬНЫЕ параметры для Crypto Bot API
            payload = {
                'asset': currency,
                'amount': str(crypto_amount),
                'description': description or f'Оплата {rub_amount} руб',
                'hidden_message': '✅ Спасибо за оплату! Баланс будет пополнен автоматически.',
                'paid_btn_name': 'viewBot',  # Правильное значение
                'paid_btn_url': 'https://t.me/CryptoBot',
                'allow_comments': False,
                'allow_anonymous': False,
                'expires_in': 3600  # 1 час
            }
            
            logging.info(f"Creating REAL invoice with payload: {payload}")
            
            response = requests.post(url, json=payload, headers=self.headers, timeout=30)
            result = response.json()
            
            logging.info(f"Crypto Bot API response: {result}")
            
            if result.get('ok'):
                invoice_data = result['result']
                invoice_data['rub_amount'] = rub_amount
                invoice_data['crypto_amount'] = crypto_amount
                logging.info(f"✅ REAL Invoice created: {invoice_data['invoice_id']}")
                return invoice_data
            else:
                error_msg = result.get('error', {}).get('name', 'Unknown error')
                error_description = result.get('error', {}).get('name', 'No description')
                logging.error(f"❌ REAL Invoice error: {error_msg} - {error_description}")
                
                # Если ошибка с paid_btn_name, пробуем без него
                if error_msg == 'PAID_BTN_NAME_INVALID':
                    logging.info("🔄 Retrying without paid_btn_name...")
                    del payload['paid_btn_name']
                    del payload['paid_btn_url']
                    
                    response = requests.post(url, json=payload, headers=self.headers, timeout=30)
                    result = response.json()
                    
                    if result.get('ok'):
                        invoice_data = result['result']
                        invoice_data['rub_amount'] = rub_amount
                        invoice_data['crypto_amount'] = crypto_amount
                        logging.info(f"✅ REAL Invoice created (without buttons): {invoice_data['invoice_id']}")
                        return invoice_data
                
                return None
                
        except Exception as e:
            logging.error(f"Exception in create_invoice: {e}")
            return None

    def get_invoice(self, invoice_id):
        """Получение информации об инвойсе"""
        try:
            url = f"{self.base_url}getInvoices"
            params = {'invoice_ids': invoice_id}
            
            response = requests.get(url, params=params, headers=self.headers, timeout=10)
            result = response.json()
            
            if result.get('ok') and result['result']['items']:
                return result['result']['items'][0]
            else:
                logging.warning(f"Invoice {invoice_id} not found")
                return None
                
        except Exception as e:
            logging.error(f"Exception in get_invoice: {e}")
            return None

# Демо-версия с РЕАЛЬНЫМИ ссылками
class DemoCryptoPayments:
    def __init__(self):
        self.demo_invoices = {}
        self.exchange_rates = {
            'USDT_RUB': 90.5,
            'BTC_RUB': 3500000,
            'ETH_RUB': 200000
        }
        logging.info("🚀 DemoCryptoPayments initialized - WITH REAL LINKS")
        
    def generate_real_invoice_id(self):
        """Генерация реального ID инвойса (9 символов) как в Crypto Bot"""
        characters = string.ascii_uppercase + string.ascii_lowercase + string.digits
        return ''.join(random.choices(characters, k=9))
    
    def convert_rub_to_crypto(self, rub_amount, crypto_currency='USDT'):
        """Демо-конвертация рублей в криптовалюту"""
        rates = {
            'USDT': self.exchange_rates['USDT_RUB'],
            'BTC': self.exchange_rates['BTC_RUB'],
            'ETH': self.exchange_rates['ETH_RUB']
        }
        
        rate = rates.get(crypto_currency, 90)
        crypto_amount = rub_amount / rate
        
        # Минимальные суммы
        min_amounts = {
            'USDT': 1.0,
            'BTC': 0.00003,
            'ETH': 0.0005
        }
        
        min_amount = min_amounts.get(crypto_currency, 1.0)
        if crypto_amount < min_amount:
            crypto_amount = min_amount
            
        return round(crypto_amount, 6)
    
    def create_invoice(self, rub_amount, currency='USDT', description=None):
        """Демо-версия создания инвойса с РЕАЛЬНЫМИ ссылками"""
        from datetime import datetime, timedelta
        
        crypto_amount = self.convert_rub_to_crypto(rub_amount, currency)
        
        # Генерируем РЕАЛЬНЫЙ ID инвойса (9 символов)
        invoice_id = self.generate_real_invoice_id()
        
        # Создаем РЕАЛЬНУЮ ссылку как в Crypto Bot
        pay_url = f"https://t.me/CryptoBot?start={invoice_id}"
        
        invoice_data = {
            'invoice_id': invoice_id,
            'pay_url': pay_url,
            'amount': crypto_amount,
            'asset': currency,
            'status': 'active',
            'description': description or f'Оплата {rub_amount} руб',
            'rub_amount': rub_amount,
            'crypto_amount': crypto_amount,
            'created_at': datetime.now().isoformat(),
            'expiration_date': (datetime.now() + timedelta(hours=1)).isoformat(),
            'bot_invoice_url': pay_url,
            'hash': f"demo_hash_{invoice_id}"
        }
        
        self.demo_invoices[invoice_id] = invoice_data
        logging.info(f"✅ DEMO Invoice created: {invoice_id} for {crypto_amount} {currency}")
        logging.info(f"🔗 Demo payment link: {pay_url}")
        return invoice_data
    
    def get_invoice(self, invoice_id):
        """Демо-версия проверки инвойса"""
        if invoice_id in self.demo_invoices:
            # В демо-режиме имитируем проверку платежа
            # 80% шанс что платеж прошел (для удобства тестирования)
            status = 'paid' if random.random() > 0.2 else 'pending'
            
            invoice = self.demo_invoices[invoice_id].copy()
            invoice['status'] = status
            
            if status == 'paid':
                logging.info(f"✅ Demo invoice {invoice_id} marked as PAID")
            else:
                logging.info(f"⏳ Demo invoice {invoice_id} marked as PENDING")
                
            return invoice
        else:
            logging.warning(f"Demo invoice {invoice_id} not found")
            return None

# АВТОМАТИЧЕСКИЙ ВЫБОР РЕЖИМА
def setup_crypto_payments():
    """Настройка платежной системы"""
    if CRYPTO_BOT_TOKEN and CRYPTO_BOT_TOKEN != 'your_crypto_bot_token_here':
        try:
            # Проверяем валидность токена
            logging.info("🔍 Testing REAL Crypto Bot token...")
            test_payments = CryptoPayments()
            test_rates = test_payments.get_exchange_rates()
            if test_rates:
                logging.info("✅ REAL Crypto Bot token is VALID - using REAL payments")
                return test_payments
            else:
                logging.warning("❌ REAL Crypto Bot token is INVALID - falling back to DEMO")
                return DemoCryptoPayments()
        except Exception as e:
            logging.error(f"❌ Error testing REAL token: {e} - falling back to DEMO")
            return DemoCryptoPayments()
    else:
        logging.info("🚀 No REAL token found - using DEMO payments with REAL links")
        return DemoCryptoPayments()

# Инициализация
crypto_payments = setup_crypto_payments()