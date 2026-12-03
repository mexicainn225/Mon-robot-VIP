from threading import Thread
import os
import database  # Importe le fichier database.py
from flask import Flask, render_template, request
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
)
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

app = Flask(__name__, template_folder='templates', static_folder='static')
TOKEN = os.environ.get('TOKEN')
TON_ID_ADMIN = 5724620019  # ID Admin configuré

WEBAPP_URL = 'https://mon-robot-vip-1.onrender.com'
INSCRIPTION_URL = 'https://lkbb.cc/78634e'
PROMO_CODE = 'COK225'

# Dictionnaire des textes en Français et en Anglais
TEXTES = {
    'fr': {
        'already_valid': 'Re-bonjour ! Voici ton accès :',
        'launch_btn': "🚀 Lancer l'Application",
        'onboarding': (
            'Bienvenue sur le bot 1win 🚀\n\n'
            'Pour débloquer tes accès, suis ces étapes :\n\n'
            f'1️⃣ Inscris-toi ici : {INSCRIPTION_URL}\n'
            f'2️⃣ Utilise le code promo : {PROMO_CODE}\n'
            '3️⃣ Effectue une recharge sur ton compte.\n'
            '4️⃣ Envoie ton ID 1win ici pour validation.'
        ),
        'id_received': (
            "ID reçu ! J'ai transmis ta demande à l'admin. Attends la"
            ' validation. ✅'
        ),
        'validated_user': (
            '✅ Félicitations ! Ton ID a été validé. Tu peux maintenant accéder'
            ' aux signaux.'
        ),
        'bad_code_user': f'❌ Cet ID n’est pas inscrit avec le code {PROMO_CODE}.',
        'rappel_user': (
            '⚠️ **RAPPEL RECHARGE :**\n\n'
            'Ton compte a bien été vérifié avec le code promo'
            f' **{PROMO_CODE}**, mais tu n\'as pas encore effectué ta'
            ' **recharge** !\n\n'
            '👉 **Fais ton dépôt sur 1win dès maintenant**, puis renvoie ton ID'
            ' ici pour débloquer l\'accès VIP.'
        ),
    },
    'en': {
        'already_valid': 'Welcome back! Here is your access:',
        'launch_btn': '🚀 Launch App',
        'onboarding': (
            'Welcome to the 1win bot 🚀\n\n'
            'To unlock access, follow these steps:\n\n'
            f'1️⃣ Register here: {INSCRIPTION_URL}\n'
            f'2️⃣ Use promo code: {PROMO_CODE}\n'
            '3️⃣ Make a deposit on your account.\n'
            '4️⃣ Send your 1win ID here for approval.'
        ),
        'id_received': (
            'ID received! Your request has been sent to the admin. Please wait'
            ' for approval. ✅'
        ),
        'validated_user': (
            '✅ Congratulations! Your ID has been approved. You can now access'
            ' the signals.'
        ),
        'bad_code_user': (
            f'❌ This ID is not registered with promo code {PROMO_CODE}.'
        ),
        'rappel_user': (
            '⚠️ **DEPOSIT REMINDER:**\n\n'
            'Your account was checked with promo code'
            f' **{PROMO_CODE}**, but you haven\'t made your **deposit** yet!\n\n'
            '👉 **Make your deposit on 1win now**, then send your ID back here'
            ' to unlock VIP access.'
        ),
    },
}


def get_lang(context):
  return context.user_data.get('lang', 'fr')


async def envoyer_suite_demarrage(chat_id, user_id, context):
  lang = get_lang(context)
  t = TEXTES[lang]

  if database.est_valide(user_id):
    keyboard = [[
        InlineKeyboardButton(
            t['launch_btn'], web_app=WebAppInfo(url=WEBAPP_URL)
        )
    ]]
    await context.bot.send_message(
        chat_id=chat_id,
        text=t['already_valid'],
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
  else:
    await context.bot.send_message(chat_id=chat_id, text=t['onboarding'])


@app.route('/')
def home():
  return render_template('index.html')


async def start(update, context):
  # Propose le choix de la langue dès le démarrage
  lang_keyboard = [[
      InlineKeyboardButton('🇫🇷 Français', callback_data='lang_fr'),
      InlineKeyboardButton('🇬🇧 English', callback_data='lang_en'),
  ]]
  await update.message.reply_text(
      'Choisis ta langue / Choose your language :',
      reply_markup=InlineKeyboardMarkup(lang_keyboard),
  )


async def handle_message(update, context):
  user_id = update.effective_user.id
  message_text = update.message.text
  lang = get_lang(context)
  t = TEXTES[lang]

  # On enregistre l'ID 1win et on met le statut à 'pending'
  database.ajouter_utilisateur(user_id, message_text)

  await update.message.reply_text(t['id_received'])

  # Clavier interactif pour l'Admin
  admin_keyboard = [
      [
          InlineKeyboardButton(
              '✅ Valider l\'accès', callback_data=f'val_{user_id}_{lang}'
          ),
          InlineKeyboardButton(
              '❌ Mauvais code', callback_data=f'err_{user_id}_{lang}'
          ),
      ],
      [
          InlineKeyboardButton(
              '💰 Rappel Recharge', callback_data=f'rappel_{user_id}_{lang}'
          )
      ],
  ]
  admin_markup = InlineKeyboardMarkup(admin_keyboard)

  lang_label = '🇫🇷 FR' if lang == 'fr' else '🇬🇧 EN'

  # Prévenir l'admin (toi) avec boutons interactifs
  await context.bot.send_message(
      chat_id=TON_ID_ADMIN,
      text=(
          f'🚨 **Nouvelle demande ({lang_label}) :**\n'
          f'👤 User ID: `{user_id}`\n'
          f'🆔 ID 1win: `{message_text}`'
      ),
      parse_mode='Markdown',
      reply_markup=admin_markup,
  )


# Validation manuelle via commande textuelle (/valider USER_ID)
async def valider(update, context):
  if update.effective_user.id != TON_ID_ADMIN:
    return

  if context.args:
    user_id_a_valider = int(context.args[0])
    database.valider_utilisateur(user_id_a_valider)
    t = TEXTES['fr']

    keyboard = [[
        InlineKeyboardButton(
            t['launch_btn'], web_app=WebAppInfo(url=WEBAPP_URL)
        )
    ]]
    await context.bot.send_message(
        chat_id=user_id_a_valider,
        text=t['validated_user'],
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    await update.message.reply_text(
        f'Utilisateur {user_id_a_valider} validé avec succès !'
    )


# Rappel de recharge manuel via commande textuelle (/rappel USER_ID)
async def rappel(update, context):
  if update.effective_user.id != TON_ID_ADMIN:
    return

  if context.args:
    user_id_a_rappeler = int(context.args[0])
    message_rappel = TEXTES['fr']['rappel_user']
    try:
      await context.bot.send_message(
          chat_id=user_id_a_rappeler, text=message_rappel, parse_mode='Markdown'
      )
      await update.message.reply_text(
          f'Rappel de recharge envoyé à {user_id_a_rappeler} !'
      )
    except Exception as e:
      await update.message.reply_text(f'Erreur envoi rappel: {e}')


# Gestion des clics (Choix de langue + Actions Admin)
async def callback_handler(update, context):
  query = update.callback_query
  data = query.data

  # 1. Choix de langue par l'utilisateur
  if data.startswith('lang_'):
    await query.answer()
    choisie = data.split('_')[1]  # 'fr' ou 'en'
    context.user_data['lang'] = choisie

    confirmation = (
        '🇫🇷 Langue définie sur **Français**.'
        if choisie == 'fr'
        else '🇬🇧 Language set to **English**.'
    )
    await query.edit_message_text(text=confirmation, parse_mode='Markdown')
    await envoyer_suite_demarrage(
        query.message.chat_id, query.from_user.id, context
    )
    return

  # 2. Actions réservées à l'Admin
  if update.effective_user.id != TON_ID_ADMIN:
    await query.answer('Accès refusé.', show_alert=True)
    return

  await query.answer()
  parts = data.split('_')
  action = parts[0]
  user_id_target = int(parts[1])
  lang = parts[2] if len(parts) > 2 else 'fr'
  t = TEXTES.get(lang, TEXTES['fr'])

  if action == 'val':
    database.valider_utilisateur(user_id_target)

    keyboard = [[
        InlineKeyboardButton(
            t['launch_btn'], web_app=WebAppInfo(url=WEBAPP_URL)
        )
    ]]
    try:
      await context.bot.send_message(
          chat_id=user_id_target,
          text=t['validated_user'],
          reply_markup=InlineKeyboardMarkup(keyboard),
      )
    except Exception as e:
      print(f'Erreur envoi validation: {e}')

    await query.edit_message_text(
        text=query.message.text + '\n\n🟢 **STATUT : VALIDÉ & ACTIVÉ**',
        parse_mode='Markdown',
    )

  elif action == 'err':
    try:
      await context.bot.send_message(
          chat_id=user_id_target,
          text=t['bad_code_user'],
      )
    except Exception as e:
      print(f'Erreur envoi erreur: {e}')

    await query.edit_message_text(
        text=query.message.text + '\n\n🔴 **STATUT : REFUSÉ**',
        parse_mode='Markdown',
    )

  elif action == 'rappel':
    try:
      await context.bot.send_message(
          chat_id=user_id_target, text=t['rappel_user'], parse_mode='Markdown'
      )
    except Exception as e:
      print(f'Erreur envoi rappel: {e}')

    await query.edit_message_text(
        text=query.message.text + '\n\n🟡 **STATUT : RAPPEL RECHARGE ENVOYÉ**',
        parse_mode='Markdown',
    )


def run_web():
  port = int(os.environ.get('PORT', 10000))
  app.run(host='0.0.0.0', port=port)


if __name__ == '__main__':
  Thread(target=run_web).start()

  bot_app = ApplicationBuilder().token(TOKEN).build()
  bot_app.add_handler(CommandHandler('start', start))
  bot_app.add_handler(CommandHandler('valider', valider))
  bot_app.add_handler(CommandHandler('rappel', rappel))
  bot_app.add_handler(CallbackQueryHandler(callback_handler))
  bot_app.add_handler(
      MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
  )
  bot_app.run_polling()
