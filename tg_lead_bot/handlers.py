from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from .config import Settings
from .crm import format_manager_card, send_crm_webhook
from .kb import answer_question, load_kb
from .storage import Lead, export_leads_csv, save_lead


class LeadForm(StatesGroup):
    service = State()
    budget = State()
    timeline = State()
    details = State()
    contact = State()
    confirm = State()


SERVICES = [
    "Telegram-бот / ИИ",
    "Python / парсер / Excel",
    "Автоматизация n8n",
    "Веб-сервис / FastAPI",
]
BUDGETS = ["до 15 000 ₽", "15 000–35 000 ₽", "35 000–80 000 ₽", "обсудим"]
TIMELINES = ["до 3 дней", "1 неделя", "2–4 недели", "не срочно"]


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Оставить заявку на проект", callback_data="lead:start")],
            [InlineKeyboardButton(text="Частые вопросы (цены / сроки)", callback_data="faq:show")],
        ]
    )


def choice_kb(prefix: str, options: list[str]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=opt, callback_data=f"{prefix}:{idx}")] for idx, opt in enumerate(options)]
    rows.append([InlineKeyboardButton(text="Отменить", callback_data="lead:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Отправить заявку", callback_data="lead:submit")],
            [InlineKeyboardButton(text="Отменить", callback_data="lead:cancel")],
        ]
    )


def build_router(settings: Settings) -> Router:
    router = Router()
    kb_entries = load_kb(settings.kb_path)

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            "Привет! Я ассистент MedvedyS.\n"
            "Могу ответить на вопросы по услугам, срокам и ценам — или собрать заявку и передать её разработчику.",
            reply_markup=main_menu_kb(),
        )

    @router.message(Command("cancel"))
    async def cmd_cancel(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer("Заявка отменена. Напишите вопрос или нажмите кнопку ниже.", reply_markup=main_menu_kb())

    @router.message(Command("faq"))
    async def cmd_faq(message: Message) -> None:
        lines = ["<b>Частые вопросы:</b>"]
        for entry in kb_entries:
            lines.append(f"\n<b>{entry['title']}</b>\n{entry['answer']}")
        await message.answer("\n".join(lines), parse_mode="HTML", reply_markup=main_menu_kb())

    @router.message(Command("export"))
    async def cmd_export(message: Message) -> None:
        if settings.manager_chat_id is None or message.from_user is None or message.from_user.id != settings.manager_chat_id:
            await message.answer("Команда доступна только администратору.")
            return
        csv_text = export_leads_csv(settings.db_path)
        doc = BufferedInputFile(csv_text.encode("utf-8-sig"), filename="leads.csv")
        await message.answer_document(doc, caption="Выгрузка заявок из SQLite.")

    @router.callback_query(F.data == "faq:show")
    async def cb_faq(call: CallbackQuery) -> None:
        await call.answer()
        lines = ["<b>Частые вопросы:</b>"]
        for entry in kb_entries:
            lines.append(f"\n<b>{entry['title']}</b>\n{entry['answer']}")
        await call.message.answer("\n".join(lines), parse_mode="HTML", reply_markup=main_menu_kb())

    @router.callback_query(F.data == "lead:cancel")
    async def cb_cancel(call: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        await call.answer("Отменено")
        await call.message.answer("Заявка отменена.", reply_markup=main_menu_kb())

    @router.callback_query(F.data == "lead:start")
    async def cb_lead_start(call: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        await state.set_state(LeadForm.service)
        await call.answer()
        await call.message.answer("Шаг 1 из 5 — какая задача интересует?", reply_markup=choice_kb("svc", SERVICES))

    @router.callback_query(LeadForm.service, F.data.startswith("svc:"))
    async def cb_service(call: CallbackQuery, state: FSMContext) -> None:
        idx = int(call.data.split(":", 1)[1])
        if not 0 <= idx < len(SERVICES):
            await call.answer("Неверный выбор", show_alert=True)
            return
        await state.update_data(service=SERVICES[idx])
        await state.set_state(LeadForm.budget)
        await call.answer()
        await call.message.answer("Шаг 2 из 5 — ориентировочный бюджет?", reply_markup=choice_kb("bdg", BUDGETS))

    @router.callback_query(LeadForm.budget, F.data.startswith("bdg:"))
    async def cb_budget(call: CallbackQuery, state: FSMContext) -> None:
        idx = int(call.data.split(":", 1)[1])
        if not 0 <= idx < len(BUDGETS):
            await call.answer("Неверный выбор", show_alert=True)
            return
        await state.update_data(budget=BUDGETS[idx])
        await state.set_state(LeadForm.timeline)
        await call.answer()
        await call.message.answer("Шаг 3 из 5 — желаемые сроки?", reply_markup=choice_kb("tml", TIMELINES))

    @router.callback_query(LeadForm.timeline, F.data.startswith("tml:"))
    async def cb_timeline(call: CallbackQuery, state: FSMContext) -> None:
        idx = int(call.data.split(":", 1)[1])
        if not 0 <= idx < len(TIMELINES):
            await call.answer("Неверный выбор", show_alert=True)
            return
        await state.update_data(timeline=TIMELINES[idx])
        await state.set_state(LeadForm.details)
        await call.answer()
        await call.message.answer("Шаг 4 из 5 — опишите задачу в 1–3 предложениях.")

    @router.message(LeadForm.details, F.text)
    async def msg_details(message: Message, state: FSMContext) -> None:
        text = message.text.strip()
        if len(text) < 5:
            await message.answer("Опишите задачу чуть подробнее (минимум 5 символов).")
            return
        await state.update_data(details=text[:2000])
        await state.set_state(LeadForm.contact)
        await message.answer("Шаг 5 из 5 — как с вами связаться? (Telegram @username, почта или телефон)")

    @router.message(LeadForm.contact, F.text)
    async def msg_contact(message: Message, state: FSMContext) -> None:
        contact = message.text.strip()
        if len(contact) < 3:
            await message.answer("Укажите корректный контакт для связи.")
            return
        await state.update_data(contact=contact[:250])
        data = await state.get_data()
        await state.set_state(LeadForm.confirm)
        preview = (
            "Проверьте заявку:\n"
            f"• Услуга: {data['service']}\n"
            f"• Бюджет: {data['budget']}\n"
            f"• Срок: {data['timeline']}\n"
            f"• Задача: {data['details']}\n"
            f"• Контакт: {data['contact']}"
        )
        await message.answer(preview, reply_markup=confirm_kb())

    @router.callback_query(LeadForm.confirm, F.data == "lead:submit")
    async def cb_submit(call: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        user = call.from_user
        lead = save_lead(
            settings.db_path,
            Lead(
                user_id=user.id if user else None,
                username=(user.username or "") if user else "",
                service=data["service"],
                budget=data["budget"],
                timeline=data["timeline"],
                details=data["details"],
                contact=data["contact"],
            ),
        )
        card = format_manager_card(lead)
        if settings.manager_chat_id is not None:
            try:
                await call.bot.send_message(settings.manager_chat_id, card, parse_mode="HTML")
            except Exception:
                pass
        if settings.webhook_url:
            await send_crm_webhook(settings.webhook_url, lead)

        await state.clear()
        await call.answer("Заявка отправлена!")
        await call.message.answer(
            f"Готово! Заявка #{lead.id} сохранена и передана разработчику. Скоро свяжемся.",
            reply_markup=main_menu_kb(),
        )

    @router.message(F.text)
    async def msg_faq_ai(message: Message) -> None:
        reply = await answer_question(
            message.text,
            kb_entries,
            llm_api_key=settings.llm_api_key,
            llm_base_url=settings.llm_base_url,
            llm_model=settings.llm_model,
        )
        await message.answer(reply, reply_markup=main_menu_kb())

    return router
