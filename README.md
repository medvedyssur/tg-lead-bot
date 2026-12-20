# Telegram AI Lead Bot — ИИ-бот для заявок и ответов по базе знаний

Бот на `Python + aiogram 3 + SQLite` для автоматизации первого касания с клиентом: отвечает на вопросы по базе знаний (с опциональной генерацией ответа через OpenAI-совместимую LLM и защитой от промпт-инъекций), проводит клиента по 5 шагам квалификации, сохраняет лид в SQLite, отправляет карточку менеджеру в Telegram и дублирует заявку вебхуком в CRM / Google Sheets / n8n.

## Возможности
- **База знаний (`data/kb.json`)** + опциональный LLM-слой с границей `<user_question>` и fallback на проверенный ответ.
- **FSM-анкета из 5 шагов (`LeadForm`):** услуга → бюджет → срок → описание → контакт → подтверждение.
- **Хранение в SQLite (WAL)** и админ-команда `/export` для выгрузки `leads.csv`.
- **Карточка менеджеру в Telegram** с HTML-экранированием + **асинхронный вебхук** в CRM/n8n.
- **Интерактивное демо в браузере:** https://medvedyssur.github.io/bot-demo/

## Быстрый старт

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env  # заполните BOT_TOKEN и MANAGER_CHAT_ID
.venv\Scripts\python -m tg_lead_bot
```

## Тесты

```bash
.venv\Scripts\python -m pytest -v
```

---

## English Overview

Production-structured Telegram lead qualification & FAQ bot built with `aiogram 3`, `SQLite (WAL)`, optional OpenAI-compatible LLM grounding (with `<user_question>` prompt-injection boundary and KB fallback), manager notification cards, CSV export (`/export`, admin-gated), and optional CRM/n8n webhook forwarding.
