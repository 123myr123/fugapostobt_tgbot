import json
import uuid
import gspread
import logging
from telegram import Update,InlineKeyboardButton,InlineKeyboardMarkup,ReplyKeyboardMarkup
from telegram.error import BadRequest, TelegramError
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes,CallbackQueryHandler
from logging.handlers import RotatingFileHandler
#Копирование токена из json
file = open("settings.json",'r',encoding="UTF-8")
data = json.load(file)
file.close()
TOKEN = data["TOKEN"]
# Настройка логирования
logger = logging.getLogger()
handler = RotatingFileHandler("app.log", maxBytes=1_024_1024, backupCount=2, encoding="utf-8")
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s",)
handler.setFormatter(formatter)
logger.addHandler(handler)
#Настройка гугл таблиц
gc = gspread.service_account()
sh = gc.open("Батальоны и взводы")
post_ch = gc.open("42_pasta")
report_ch = gc.open("Отчёты")
worksheet_post = post_ch.worksheet("42")
worksheet_42 = post_ch.worksheet("42")
worksheet_stats = post_ch.worksheet("Лист2")
worksheet_top = post_ch.worksheet("Рейтинг")
batalion = sh.worksheet("настройка чатов")

#Команды
async def start(update: Update, context):
    user_id = update.effective_user.id
    if worksheet_stats.find(str(user_id)) == None:
            worksheet_stats.append_row([user_id,"",""])
    keyboard =[
          ["Пасты","Добавить пасту","топ_паст"],
          ["Статистика","отчёты"],
          ["Админам"]
     ]
    reply_markup = ReplyKeyboardMarkup(keyboard)
    await update.message.reply_text("Мы начили проверку на то в каких группах вы есть. Это может занять от 1 до 3 минут, можите дальше пользоватся ботом",reply_markup=reply_markup)
    platoon = ""
    i = 1
    grops_name = batalion.cell(i,2).value
    group_id =  batalion.cell(i,1).value
    while group_id != None:
            worksheet = sh.worksheet(str(group_id))
            # В некоторых группах Telegram может вернуть BadRequest
            # (например, "Member not found"), если пользователь не найден
            # или бот не может проверить его членство. Пропускаем такой чат,
            # чтобы /start продолжал работать с остальными взводами.
            try:
                member = await context.bot.get_chat_member(
                    chat_id=group_id,
                    user_id=int(user_id)
                )
            except BadRequest as exc:
                logger.warning(
                    "Не удалось проверить членство user_id=%s в группе %s (%s): %s",
                    user_id, grops_name, group_id, exc
                )
                continue
            except TelegramError:
                logger.exception(
                    "Ошибка Telegram при проверке членства user_id=%s в группе %s",
                    user_id, grops_name
                )
                continue

            if member.status in ['creator', 'administrator', 'member']:
                if worksheet.find(str(user_id)) is None:
                    worksheet.append_row((str(user_id), update.effective_user.first_name))
                platoon = platoon + f" {grops_name},"
            i = i +1
            grops_name = batalion.cell(i,2).value
            group_id =  batalion.cell(i,1).value
    await update.message.reply_html(f"Привет \nТы можешь посмотерть пасты на /post или используй /help \nТы был записан в \n{platoon}. \n Используй кнопки ниже для работы с ботом", reply_markup=reply_markup)

async def menu(update: Update,context):
     context.user_data.clear()
     keyboard =[
          ["Пасты","Добавить пасту","топ_паст"],
          ["Статистика","отчёты"],
          ["Админам"]
     ]
     reply_markup = ReplyKeyboardMarkup(keyboard)
     await update.message.reply_html("<b>Выберите нужный вам раздел</b>",reply_markup=reply_markup)

async def help(update,context): 
        message = update.message
        await message.reply_text(
        "Привет, тут я постораюсь ответить на самые частые вопросы.\n"
        "Код проекта:https://github.com/123myr123/fugapostobt_tgbot/tree/main\n"
        "Список паст из /post обьединеный в гугл таблицу: https://docs.google.com/spreadsheets/d/e/2PACX-1vRAAd_FUx7BD9kQN37XBJIf6YlNmexV4CL0D5S8GDEwhyM7JBV0FUd8DC_feihOvzL1lPd4xGikJvpt/pubhtml"
        "\nКаналл с новостями по боту: https://t.me/fugapostnews"
        )
async def my_id(update: Update,context):
    """Айди чата и пользователя"""
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    group = update.effective_chat.id
    await update.message.reply_text(f"Привет, {user_name}! Твой ID: {user_id}, ID групы:{group}")
async def add_post(update: Update,context):
    button_list = [
        [InlineKeyboardButton("Отменить отправку", callback_data="No")]
    ]
    reply_markup = InlineKeyboardMarkup(button_list)
    context.user_data.clear
    context.user_data["post_add"] = True
    await update.message.reply_text("Для сохранения пасты скиньте её текст следующим сообщением.",reply_markup=reply_markup)
async def atack_time(update: Update,context):
    """Запуск атаки"""
    user_id = update.effective_user.id
    i = 1
    grops_name = batalion.cell(i,2)
    group_id =  batalion.cell(i,1)
    while group_id != None:
            try:
                member = await context.bot.get_chat_member(
                    chat_id=group_id,
                    user_id=int(user_id)
                )
            except BadRequest as exc:
                logger.warning(
                    "Не удалось проверить членство user_id=%s в группе %s (%s): %s",
                    user_id, grops_name, group_id, exc
                )
                continue
            except TelegramError:
                logger.exception(
                    "Ошибка Telegram при проверке членства user_id=%s в группе %s",
                    user_id, grops_name
                )
                continue
            if member.status in ['creator', 'administrator']:
                await update.message.reply_text("Прова найдены напишите текст для атаки")
                context.user_data["atack"] = 1
                return
    await update.message.reply_text("лох")
async def post(update:Update, context):
    """Список паст"""
    keyboard = [
                [
                InlineKeyboardButton("Следущюя", callback_data='+'),
                ],
                [
                InlineKeyboardButton("1🌟", callback_data='1'),
                InlineKeyboardButton("2🌟", callback_data='2'),
                InlineKeyboardButton("3🌟", callback_data='3'),
                InlineKeyboardButton("4🌟", callback_data='4'),
                InlineKeyboardButton("5🌟", callback_data='5'),
                ]
            ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    rows = worksheet_42.cell(1,2).value
    post = worksheet_42.cell(int(rows), 1).value
    context.user_data["post"] = 1
    await update.message.reply_text(f"{post}",reply_markup=reply_markup)
async def top_post(update: Update,context):
    """Список лучших паст"""
    values_list = worksheet_top.col_values(2)
    values_list.sort(reverse=True)
    top_past =  worksheet_top.find(values_list[0])
    keyboard = [
                [
                InlineKeyboardButton("Следущюя", callback_data='++'),
                ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    context.user_data["post"] = 0
    await update.message.reply_text(f"{worksheet_top.cell(top_past.row,1).value}",reply_markup=reply_markup)

async def check(update: Update,context):
    """Проверка пользователя """
    message = update.effective_message
    chat_id = message.id
    if not message:
        return

    target_user = None
    platoon = ""

    if message.reply_to_message:
        target_user = message.reply_to_message.from_user
        worksheet = sh.worksheet(str(chat_id))
        if worksheet.find(str(target_user.id)) != None:
             platoon = "Пользователь запускал бота"
        if platoon == "":
            await message.reply_text("Пользователь нигде не найден, скорее всего он не запускал бота")
        else:
            await message.reply_text(f"Пользователь найден в {platoon}")

async def  report_start(update: Update,context):
    """Запуск сбора отчётов"""
    user_id = update.effective_user.id
    i = 1
    grops_name = batalion.cell(i,2)
    group_id =  batalion.cell(i,1)
    while group_id != None:
            worksheet = sh.worksheet(str(group_id))
            try:
                member = await context.bot.get_chat_member(
                    chat_id=group_id,
                    user_id=int(user_id)
                )
            except BadRequest as exc:
                logger.warning(
                    "Не удалось проверить членство user_id=%s в группе %s (%s): %s",
                    user_id, grops_name, group_id, exc
                )
                continue
            except TelegramError:
                logger.exception(
                    "Ошибка Telegram при проверке членства user_id=%s в группе %s",
                    user_id, grops_name
                )
                continue
            if member.status in ['creator', 'administrator']:
                await update.message.reply_text("Прова найдены напишите название отчета")
                context.user_data["report_start"] = 1
                return
            i = i +1
            grops_name = batalion.cell(i,2)
            group_id =  batalion.cell(i,1)
    await update.message.reply_text("лох")

async def report(update: Update,context):
    report = context.bot_data.get("report")
    if report == None:
        return
    user_id = update.effective_user.id
    keyboard = []
    i = 1
    grops_name = batalion.cell(i,2)
    group_id =  batalion.cell(i,1)
    while group_id != None:
                worksheet = sh.worksheet(str(group_id))
                worksheet = sh.worksheet(str(grops_name))
                try:
                    member = await context.bot.get_chat_member(
                        chat_id=group_id,
                        user_id=int(user_id)
                    )
                except BadRequest as exc:
                    logger.warning(
                        "Не удалось проверить членство user_id=%s в группе %s (%s): %s",
                        user_id, grops_name, group_id, exc
                    )
                    continue
                except TelegramError:
                    logger.exception(
                        "Ошибка Telegram при проверке членства user_id=%s в группе %s",
                        user_id, grops_name
                    )
                    continue
    
                if member.status in ['creator', 'administrator', 'member']:
                    if worksheet.find(str(user_id)) is None:
                        worksheet.append_row((str(user_id), update.effective_user.first_name))
                    keyboard.append([(grops_name)])
    reply_markup = ReplyKeyboardMarkup(keyboard)
    context.user_data["report"] = 1
    await update.message.reply_text("Сбор отчётов видется выберите взвод",reply_markup=reply_markup)

async def my_stat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    worksheet = sh.worksheet(str(chat_id))
    rows = worksheet.find(str(user_id)).row
    stat = worksheet.cell(rows,4).value
    await update.message.reply_text(f"Твоя статистика в этом чате равна:{stat} очкам")

async def seting(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    id_chat = update.effective_chat.id
    chat_name = update.effective_chat.effective_name
    member = await context.bot.get_chat_member(id_chat, user_id)
    
    if member.status == "member":
        await update.message.reply_text("Команда доступна только администраторам чата.")
        return
    keyboard =[
          ["Создать таблицу группы","Среднее количество очков"],
          ["Посмотреть название группы","Сменить название группы"]
     ]
    keyboard = [
        [
        InlineKeyboardButton("Создать таблицу группы", callback_data=f'&&{id_chat}&&create'),
        ],
        [
        InlineKeyboardButton("Посмотреть название группы", callback_data=f'&&{id_chat}&&name'),
        InlineKeyboardButton("Сменить название группы", callback_data=f'&&{id_chat}&&rename'),
        ]
        ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await context.bot.send_message(
        chat_id= user_id,
        text=f"Настройка группы открыта выберите, что хотите сделать\n id вашей группы:<code>{id_chat}</code>\n Имя группы в телеграми:<code>{chat_name}</code>",
        parse_mode="HTML",
        reply_markup=reply_markup
    )
    await update.message.reply_text("Сообщение отправлено вам в лс")
#Обработка текста
async def message(update: Update,context: ContextTypes.DEFAULT_TYPE):
    if update.message.text:
        user_text = update.message.text
    elif update.message.caption:
        user_text = update.message.caption
    else:
        user_text = None
    user_id = update.effective_user.id
    state = context.user_data.get("atack")
    report = context.user_data.get("report_start")
    User_report = context.user_data.get("report")
    group_create = context.user_data.get("create_table")
    group_rename = context.user_data.get("rename")
    if group_rename != None:
        context.user_data.clear()
        await update.message.reply_html("Начинаем смену имени")
        rows = batalion.find(group_rename).row
        batalion.update_cell(rows,2,str(user_text))
        await update.message.reply_html("Имя успешно изменено")
    if group_create != None:
        context.user_data.clear()
        await update.message.reply_text("Начинаю создание таблицы")
        batalion.append_row((group_create,str(user_text)))
        worksheet = sh.add_worksheet(title=group_create, rows=100, cols=20)
        await update.message.reply_text("Ваша таблица создана, Чтобы попасть в таблицу вашей группы люди должны использовать /start")
    if User_report != None:
        if User_report == 1:
            try:
                reports = context.bot_data.get("report", {})
                del context.user_data["report"]

            # user_text — название выбранного взвода
                worksheet_ids = reports.get(user_text)

                if not worksheet_ids:
                    await update.message.reply_text(
                    "ЭТОТ ВЗВОД НЕ СОБИРАЕТ ОТЧЁТЫ"
                    )
                    return

                worksheet_id = worksheet_ids[0]
                
                context.user_data["report"] = 2
                context.user_data["report_table"] = worksheet_id

                await update.message.reply_text(
                    "Отправьте фото и количество собщений/акаунтов и т.д. УЧТИТЕ ЧТО ПРИНЕМАЕТСЯ ТОЛЬКО ОДНО ФОТО, ЕСЛИ У ВАС ИХ НЕСКОЛЬКО ТО ОБЪЕДИНИТЕ ИХ ЧЕРЕЗ ЛЮБОЙ УДОБНЫЙ ВАМ РЕДАКТОР ФОТО И ОТПРАВТЕ СЮДА.\n Или отправте из в ветку отчеты и прикрепите ссылку в коментарие"
                )

            except (KeyError, TypeError, IndexError):
                await update.message.reply_text(
                "ЭТОТ ВЗВОД НЕ СОБИРАЕТ ОТЧЁТЫ"
                )
            return
        if User_report == 2:
            message_id = update.message.id
            context.user_data["message_id"] = message_id
            context.user_data["user_int"] = user_text
            context.user_data["report"] = 3
            await update.message.reply_text("Добавте коментарий от себя к своему отчёту")

        if User_report == 3:
            id = context.user_data["report_table"]
            user_int = context.user_data["user_int"]
            message_id = context.user_data["message_id"]
            worksheet = report_ch.worksheet(id)
            worksheet.append_row([str(user_id),str(user_int),str(message_id),str(user_text)])
            await update.message.reply_text("Ваш отчет зафиксирован")
            del context.user_data["report"]
            return
              
    if report != None:
        if report == 2:
            tema = context.user_data["text"]
            del  context.user_data["text"]
            await update.message.reply_text("Начинаю подготовку ко сбору отчетов")
            del context.user_data["report_start"]
            worksheet_id = uuid.uuid4().hex[:12]
            worksheet =report_ch.add_worksheet(worksheet_id,500,20)
            worksheet_idfilter = uuid.uuid4().hex[:12]
            worksheet =report_ch.add_worksheet(worksheet_idfilter,500,20)
            context.bot_data.setdefault("report", {})
            context.bot_data["report"][user_text] = [worksheet_id]
            worksheet = sh.worksheet(str(user_text))
            id_messag = worksheet.cell(1,1).value
            i = 1
            while id_messag != None:
                    try:
                        await context.bot.send_message(
                    chat_id=id_messag,
                    text = "Начался сбор отчётов команда.Раздел отёты доступен в /menu"
                    f"\nТЕМА ОТЧЁТОВ:{tema}"
                )
                        i = i+1
                    except:
                        i = i+1
                    id_messag =worksheet.cell(i,1).value
            context.job_queue.run_once(finalizing_reports, 43200, data=[worksheet_id,worksheet_idfilter,user_text], chat_id=user_id)
            await update.message.reply_text("Подготовка завершина, сбор начат")
              
        elif report ==1:
            context.user_data["text"] = user_text
            context.user_data["report_start"] = 2
            await update.message.reply_text("Напишите айди чата где будите собирать отчёты.")
            

    if state is None:
        state = context.user_data.get("post_add")
        if state is None:
            return
        if context.user_data["post_add"] == True:
            del context.user_data["post_add"]
            context.user_data.clear()
            await update.message.reply_text("Паста добавлена")
            values = [user_text,"",""]
            worksheet_42.append_row(values)
            return
    user_text = update.message.text
    user_data= context.user_data["atack"]
    del context.user_data["atack"]
    context.user_data.clear
    if user_data == 1:
        context.user_data["text"] = user_text
        await update.message.reply_text("Напишите айди чата где будет атака")
        context.user_data["atack"] = 2
    if user_data == 3:
        text = context.user_data["text"]
        del context.user_data["text"]
        i = 1
        worksheet = sh.worksheet(str(context.user_data["grops"]))
        del context.user_data["grops"]
        context.user_data.clear

        # Сохраняем подробности отдельно для каждого призыва.
        details_id = uuid.uuid4().hex[:12]
        context.bot_data.setdefault("second_texts", {})
        context.bot_data["second_texts"][details_id] = {
            "text": user_text,
            "worksheet": worksheet.title,
        }

        keyboard = [
            [InlineKeyboardButton(
                "Подробности",
                callback_data=f"detail:{details_id}"
            )]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        id_messag =worksheet.cell(1,1).value
        while id_messag != None:
                    try:
                        await context.bot.send_message(
                    chat_id=id_messag,
                    text = text,
                    reply_markup = reply_markup
                )
                        i = i+1
                    except:
                        i = i+1
                    id_messag =worksheet.cell(i,1).value
        await update.message.reply_text("Призыв окончен")
    if user_data == 2:
        context.user_data["grops"] = user_text
        await update.message.reply_text("Вы выбрали взвод, напишите текст который будет высвечиватся после")
        context.user_data["atack"] = 3
    state = context.user_data.get("post_add")

async def add_post_bm(update: Update,context):
    button_list = [
        [InlineKeyboardButton("Отменить отправку", callback_data="No")]
    ]
    reply_markup = InlineKeyboardMarkup(button_list)
    context.user_data.clear
    context.user_data["post_add"] = True
    await update.message.reply_text("Для сохранения пасты скиньте её текст следующим сообщением.",reply_markup=reply_markup)
async def atack_time_bm(update: Update,context):
    """Запуск атаки"""
    context.user_data.clear()
    user_id = update.effective_user.id
    i = 1
    grops_name = batalion.cell(i,2).value
    group_id =  batalion.cell(i,1).value
    while group_id != None:
            try:
                member = await context.bot.get_chat_member(
                    chat_id=group_id,
                    user_id=int(user_id)
                )
            except BadRequest as exc:
                logger.warning(
                    "Не удалось проверить членство user_id=%s в группе %s (%s): %s",
                    user_id, grops_name, group_id, exc
                )
                continue
            except TelegramError:
                logger.exception(
                    "Ошибка Telegram при проверке членства user_id=%s в группе %s",
                    user_id, grops_name
                )
                continue
            if member.status in ['creator', 'administrator']:
                await update.message.reply_text("Прова найдены напишите текст для атаки")
                context.user_data["atack"] = 1
                return
            i = i+1
            grops_name = batalion.cell(i,2).value
            group_id =  batalion.cell(i,1).value
    await update.message.reply_text("лох")
async def post_bm(update:Update, context):
    """Список паст"""
    context.user_data.clear()
    keyboard = [
                [
                InlineKeyboardButton("Следущюя", callback_data='+'),
                ],
                [
                InlineKeyboardButton("1🌟", callback_data='1'),
                InlineKeyboardButton("2🌟", callback_data='2'),
                InlineKeyboardButton("3🌟", callback_data='3'),
                InlineKeyboardButton("4🌟", callback_data='4'),
                InlineKeyboardButton("5🌟", callback_data='5'),
                ]
            ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    rows = worksheet_42.cell(1,2).value
    post = worksheet_42.cell(int(rows), 1).value
    context.user_data["post"] = 1
    await update.message.reply_text(f"{post}",reply_markup=reply_markup)
async def top_post_bm(update: Update,context):
    """Список лучших паст"""
    context.user_data.clear()
    values_list = worksheet_top.col_values(2)
    values_list.sort(reverse=True)
    top_past =  worksheet_top.find(values_list[0])
    keyboard = [
                [
                InlineKeyboardButton("Следущюя", callback_data='++'),
                ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    context.user_data["post"] = 0
    await update.message.reply_text(f"{worksheet_top.cell(top_past.row,1).value}",reply_markup=reply_markup)
async def  report_start_bm(update: Update,context):
    context.user_data.clear()
    """Запуск сбора отчётов"""
    user_id = update.effective_user.id
    i = 1
    grops_name = batalion.cell(i,2).value
    group_id =  batalion.cell(i,1).value
    while group_id != None:
            try:
                member = await context.bot.get_chat_member(
                    chat_id=group_id,
                    user_id=int(user_id)
                )
            except BadRequest as exc:
                logger.warning(
                    "Не удалось проверить членство user_id=%s в группе %s (%s): %s",
                    user_id, grops_name, group_id, exc
                )
                continue
            except TelegramError:
                logger.exception(
                    "Ошибка Telegram при проверке членства user_id=%s в группе %s",
                    user_id, grops_name
                )
                continue
            if member.status in ['creator', 'administrator']:
                await update.message.reply_text("Прова найдены напишите название отчета")
                context.user_data["report_start"] = 1
                return
            i = i +1
            grops_name = batalion.cell(i,2).value
            group_id =  batalion.cell(i,1).value
    await update.message.reply_text("лох")

async def report_bm(update: Update,context):
    context.user_data.clear()
    report = context.bot_data.get("report")
    if report == None:
        return
    user_id = update.effective_user.id
    keyboard = []
    text = ""
    i = 1
    grops_name = batalion.cell(i,2).value
    group_id =  batalion.cell(i,1).value
    while group_id != None:
                try:
                    member = await context.bot.get_chat_member(
                        chat_id=group_id,
                        user_id=int(user_id)
                    )
                except BadRequest as exc:
                    logger.warning(
                        "Не удалось проверить членство user_id=%s в группе %s (%s): %s",
                        user_id, grops_name, group_id, exc
                    )
                    continue
                except TelegramError:
                    logger.exception(
                        "Ошибка Telegram при проверке членства user_id=%s в группе %s",
                        user_id, grops_name
                    )
                    continue
    
                if member.status in ['creator', 'administrator', 'member']:
                    keyboard.append([(grops_name)])
                    text = text + f"{grops_name}:<code>{group_id}</code>\n"
                i = i+1
                grops_name = batalion.cell(i,2).value
                group_id =  batalion.cell(i,1).value
    reply_markup = ReplyKeyboardMarkup(keyboard)
    context.user_data["report"] = 1
    await update.message.reply_html(f"Сбор отчётов видется напишите айди вашего взвода.\n{text}. ")

async def my_stat_bm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    user_id = update.effective_user.id
    platoon = "Ты состоишь в: "
    i = 1
    grops_name = batalion.cell(i,2).value
    group_id =  batalion.cell(i,1).value
    while group_id != None:
                worksheet = sh.worksheet(str(group_id))
    
                # В некоторых группах Telegram может вернуть BadRequest
                # (например, "Member not found"), если пользователь не найден
                # или бот не может проверить его членство. Пропускаем такой чат,
                # чтобы /start продолжал работать с остальными взводами.
                try:
                    member = await context.bot.get_chat_member(
                        chat_id=group_id,
                        user_id=int(user_id)
                    )
                except BadRequest as exc:
                    logger.warning(
                        "Не удалось проверить членство user_id=%s в группе %s (%s): %s",
                        user_id, grops_name, group_id, exc
                    )
                    continue
                except TelegramError:
                    logger.exception(
                        "Ошибка Telegram при проверке членства user_id=%s в группе %s",
                        user_id, grops_name
                    )
                    continue
    
                if member.status in ['creator', 'administrator', 'member']:
                    row = worksheet.find(str(user_id))
                    if row != None:
                        valie =worksheet.cell(row.row,4).value
                    platoon= platoon + f"\n{grops_name}, количество очков у тебя в этой группе:{valie}"
                i = i+1
                grops_name = batalion.cell(i,2).value
                group_id =  batalion.cell(i,1).value
    await update.message.reply_text(platoon)
async def admin(update: Update,context):
     context.user_data.clear()
     keyboard =[
          ["Атака","Сбор отчётов"],
     ]
     reply_markup = ReplyKeyboardMarkup(keyboard)
     await update.message.reply_html("<b>Выберите нужный вам раздел</b>",reply_markup=reply_markup)
    
    
#Кнопки
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    variant = query.data
    if  variant.startswith("&&"):
        text = variant.split("&&")
        if text[2] == "create":
            if batalion.find(text[1]) != None:
                await query.answer(
                    "ВЫ УЖЕ СДЕЛАЛИ ТАБЛИЦУ ЭТОЙ ГРУППЫ",
                    show_alert=True      
                )
                return
            context.user_data["create_table"] = text[1]
            await query.edit_message_text("Напишите название для группы")
            return
        elif text[2] == "name":
            rows = batalion.find(text[1]).row
            if rows != None:
                name = batalion.cell(rows,2).value
                await query.answer(
                f"Ваше имя: {name}",
                show_alert=True      
                )
                return
            else:
                await query.answer(
                f"ВЫ НЕ СОЗДАЛИ ТАБЛИЦУ ВЗВОДА",
                show_alert=True      
                )
        elif text[2]=="rename":
            if batalion.find(text[1]) == None:
                await query.answer(
                    f"ВЫ НЕ СОЗДАЛИ ТАБЛИЦУ ВЗВОДА",
                    show_alert=True      
                )
                return
            context.user_data["rename"] = text[1]
            await query.edit_message_text("Напишите новое имя для вашего чата")
    if  variant.startswith("#"):
        b, id, id_chat = str(variant)[1:].split("_")
        b = b.replace("#", "")
        worksheet = sh.worksheet(str(id_chat))
        serch = worksheet.find(id)
        if serch != None:
            i = worksheet.cell(serch.row,4).value
            if i == None:
                 worksheet.update_cell(serch.row,4,int(b))
            else:
                worksheet.update_cell(serch.row,4,str(int(i) + int(b)))
            await query.answer(
                "Оценка зафиксирована",
                show_alert=True      
            )  
        return        
    # Кнопки подробностей новых призывов используют уникальный ID.
    if variant.startswith("detail:"):
        details_id = variant.split(":", 1)[1]
        details = context.bot_data.get("second_texts", {}).get(details_id)

        if not details:
            await query.edit_message_text(
                "Подробности этого призыва больше недоступны."
            )
            return

        # Учитываем нажатие в листе именно того взвода,
        # для которого был отправлен этот призыв.
        user_id = str(query.from_user.id)
        platoon_sheet = sh.worksheet(details["worksheet"])
        member_cell = platoon_sheet.find(user_id, in_column=1)

        if member_cell is None:
            await query.answer(
                "Не удалось найти вас в таблице этого взвода.",
                show_alert=True
            )
            return

        # Увеличиваем значение в третьем столбце строки пользователя на 1.
        count_cell = platoon_sheet.cell(member_cell.row, 3).value
        try:
            count = int(count_cell) if count_cell not in (None, "") else 0
        except (TypeError, ValueError):
            await query.answer(
                "В третьем столбце указано не число.",
                show_alert=True
            )
            return

        platoon_sheet.update_cell(member_cell.row, 3, count + 1)

        await query.edit_message_text(details["text"])
        return
    if variant =="++":
        post =context.user_data["post"]
        del context.user_data["post"]
        keyboard = [
                    [
                    InlineKeyboardButton("Прошлая", callback_data='--'),
                    InlineKeyboardButton("Следющая", callback_data='++'),
                    ]
                ]
        values_list = worksheet_top.col_values(2)
        values_list.sort(reverse=True)
        top_past =  worksheet_top.find(values_list[post + 1])
        reply_markup = InlineKeyboardMarkup(keyboard)
        context.user_data["post"] = post + 1
        await query.edit_message_text(f"{worksheet_top.cell(top_past.row,1).value}",reply_markup=reply_markup)
        return
    if variant =="--":
            post =context.user_data["post"]
            del context.user_data["post"]
            keyboard = [
                        [
                        InlineKeyboardButton("Прошлая", callback_data='--'),
                        InlineKeyboardButton("Следющая", callback_data='++'),
                        ]
                    ]
            values_list = worksheet_top.col_values(2)
            values_list.sort(reverse=True)
            top_past =  worksheet_top.find(values_list[post - 1])
            reply_markup = InlineKeyboardMarkup(keyboard)
            context.user_data["post"] = post - 1
            await query.edit_message_text(f"{worksheet_top.cell(top_past.row,1).value}",reply_markup=reply_markup)
            return
    
    try:
        if int(variant) <= 5:
            post = context.user_data["post"]
            del context.user_data["post"]
            i = int(post)
            context.user_data["post"] = i
            post = worksheet_42.cell(i, 1).value
            text =worksheet_stats.find(post)
            user = worksheet_stats.find(str(update.effective_user.id))
            worksheet_stats.update_cell(user.row,text.col,variant)
            await context.bot.send_message(chat_id = update.effective_user.id, text="Ваша оценка добавлена/изменина")
            keyboard = [
                    [
                    InlineKeyboardButton("Прошлая", callback_data='-'),
                    InlineKeyboardButton("Следющая", callback_data='+'),
                    ]
                ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(f"{post}",reply_markup=reply_markup)
            return
    except:
        post = 1
    if variant == "No":
        del context.user_data["post_add"]
        context.user_data.clear()
        await query.edit_message_text("Отправка отменина")
        return
    elif variant == "+" or variant == "-":
        try:
            post = context.user_data["post"]
            if variant == "+":
                del context.user_data["post"]
                i = int(post) + 1
                post = worksheet_42.cell(i, 1).value
                context.user_data["post"] = i
                if post == None:
                  post = worksheet_42.cell(1, 1).value
                  del context.user_data["post"]
                  context.user_data["post"] = 1
            else:
                del context.user_data["post"]
                i = int(post) - 1
                post = worksheet_42.cell(i, 1).value
                context.user_data["post"] = i
                if post == None:
                    del context.user_data["post"]
                    context.user_data["post"] = 1
        except:
            post = "Ошибка на стороне сервера попробуйте познее"
        keyboard = [
            [
            InlineKeyboardButton("Прошлая", callback_data='-'),
            InlineKeyboardButton("Следющая", callback_data='+'),
            ],
            [
            InlineKeyboardButton("1🌟", callback_data='1'),
            InlineKeyboardButton("2🌟", callback_data='2'),
            InlineKeyboardButton("3🌟", callback_data='3'),
            InlineKeyboardButton("4🌟", callback_data='4'),
            InlineKeyboardButton("5🌟", callback_data='5'),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(f"{post}",reply_markup=reply_markup)
    # Совместимость со старыми сообщениями, отправленными до обновления.
    if variant.isdigit() and int(variant) >= 20:
        new_text = int(variant) - 20
        old_texts = context.bot_data.get("second_texts", [])
        if isinstance(old_texts, list) and 0 <= new_text < len(old_texts):
            await query.edit_message_text(old_texts[new_text])
        else:
            await query.edit_message_text(
                "Подробности этого старого призыва недоступны. "
            )
        return
# Очистака памяти каждые 24 часа + проверка ролей
async def clear_data_bot(context):
    context.bot_data["second_texts"].clear()
# завершение таблицы и перессылка сообщений
async def finalizing_reports(context):
    table = context.job.data
    user_id = context.job.chat_id
    worksheet = report_ch.worksheet(table[1])
    worksheet.update_cell(1,1,f"=SORT(FILTER('{table[0]}'!A:D;IFERROR(ISNUMBER(VALUE('{table[0]}'!B:B));FALSE));2;FALSE)")
    await context.bot.send_message(chat_id=user_id, text=f'Сбор окончен')
    context.bot_data["report"][table[2]].clear()
    id_messag = worksheet.cell(1,3).value
    id_chat = worksheet.cell(1,1).value
    id_text = worksheet.cell(1,4).value
    i=1
    while id_chat != None:
        try:
            await context.bot.forward_message(
            chat_id=user_id,
            from_chat_id=int(id_chat),
            message_id=int(id_messag),
            )
            keyboard = [
            [
            InlineKeyboardButton("1🌟", callback_data=f'#1_{id_chat}_{table[2]}'),
            InlineKeyboardButton("2🌟", callback_data=f'#2_{id_chat}_{table[2]}'),
            InlineKeyboardButton("3🌟", callback_data=f'#3_{id_chat}_{table[2]}'),
            InlineKeyboardButton("4🌟", callback_data=f'#4_{id_chat}_{table[2]}'),
            InlineKeyboardButton("5🌟", callback_data=f'#5_{id_chat}_{table[2]}'),
            ],
            [
            InlineKeyboardButton("6🌟", callback_data=f'#6_{id_chat}_{table[2]}'),
            InlineKeyboardButton("7🌟", callback_data=f'#7_{id_chat}_{table[2]}'),
            InlineKeyboardButton("8🌟", callback_data=f'#8_{id_chat}_{table[2]}'),
            InlineKeyboardButton("9🌟", callback_data=f'#9_{id_chat}_{table[2]}'),
            InlineKeyboardButton("10🌟", callback_data=f'#10_{id_chat}_{table[2]}'),
            ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await context.bot.send_message(chat_id=context.job.chat_id, text = f"Коментарий пользователя:{id_text}\nВыберите награду",reply_markup=reply_markup)
        except:
             logger.warning("не переслать сообщение")
        i = i +1
        id_messag = worksheet.cell(i,3).value
        id_chat = worksheet.cell(i,1).value
        id_text = worksheet.cell(i,4).value
    i = 1
    text = f"<b>Самые активные участники по итогам сбора отчетов:</b> "
    while i<4:
        id_chat = worksheet.cell(i,1).value
        score = worksheet.cell(i,2).value
        if score == None:
             break
        user = await context.bot.get_chat(id_chat)
        name = user.first_name
        text =text + f'\n<a href="tg://user?id={id_chat}">{name}</a>: {score}'
        i = i+1
    await context.bot.send_message(chat_id=context.job.chat_id, text = text, parse_mode="HTML")
# авто выдоча ролей только трейтий взвод пока


#кнопкпи
def main() -> None:
    """Запуск бота."""
    application = Application.builder().token(TOKEN).build()
    #очистка памяти
    job_queue = application.job_queue
    job_queue.run_repeating(clear_data_bot, interval=172800, first=10)
    # Команды
    application.add_handler(CommandHandler("start",start))
    application.add_handler(CommandHandler("my_id",my_id))
    application.add_handler(CommandHandler("post",post))
    application.add_handler(CommandHandler("add_post",add_post))
    application.add_handler(CommandHandler("top_post",top_post))
    application.add_handler(CommandHandler("help",help))
    application.add_handler(CommandHandler("check",check))
    application.add_handler(CommandHandler("my_stat",my_stat))
    application.add_handler(CommandHandler("menu",menu))
    application.add_handler(CommandHandler("seting",seting))
    #пасты
    application.add_handler(MessageHandler((filters.Regex("^Пасты$")), post_bm))
    #добавление паст
    application.add_handler(MessageHandler((filters.Regex("^Добавить пасту$")), add_post_bm))
    #пасты_топ
    application.add_handler(MessageHandler((filters.Regex("^топ_паст$")), top_post_bm))
    #Статистика
    application.add_handler(MessageHandler((filters.Regex("^Статистика$")), my_stat_bm))
    #отчёты
    application.add_handler(MessageHandler((filters.Regex("^отчёты$")), report_bm))
    #Админам
    application.add_handler(MessageHandler((filters.Regex("^Админам$")), admin))
    #Атаки
    application.add_handler(MessageHandler((filters.Regex("^Атака$")), atack_time_bm))
    #Репорт
    application.add_handler(MessageHandler((filters.Regex("^Сбор отчётов$")), report_start_bm))
    #оброботка текста
    application.add_handler(MessageHandler((filters.TEXT | filters.PHOTO | filters.VIDEO) & ~filters.COMMAND, message))
    #кнопки
    application.add_handler(CallbackQueryHandler(button))
    print("Бот запущен. Нажмите Ctrl+C для остановки.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()