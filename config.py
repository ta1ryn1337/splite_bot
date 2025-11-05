import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_IDS = [int(x) for x in os.getenv('ADMIN_IDS', '').split(',') if x]

# Настройки реферальной системы
REFERRAL_BONUS = 100
REFERRAL_PERCENT = 10

# Настройки крипто-платежей
CRYPTO_BOT_TOKEN = os.getenv('CRYPTO_BOT_TOKEN')
CRYPTO_BOT_API_URL = "https://pay.crypt.bot/api/"

# Пути к изображениям
IMAGE_PATHS = {
    'welcome': 'images/welcome.jpg',
    'accounts': {
        '20000': 'images/accounts/20000.jpg',
        '30000': 'images/accounts/30000.jpg', 
        '50000': 'images/accounts/50000.jpg',
        '80000': 'images/accounts/80000.jpg',
        '100000': 'images/accounts/100000.jpg',
        '150000': 'images/accounts/150000.jpg',
        '300000': 'images/accounts/300000.jpg'
    },
    'menu': {
        'cart': 'images/menu/cart.jpg',
        'balance': 'images/menu/balance.jpg',
        'referral': 'images/menu/referral.jpg',
        'support': 'images/menu/support.jpg'
    },
    'payment': {
        'crypto': 'images/payment/crypto.jpg',
        'btc': 'images/payment/btc.jpg',
        'eth': 'images/payment/eth.jpg',
        'usdt': 'images/payment/usdt.jpg'
    }
}