from __future__ import annotations

import math
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from sqlalchemy import select, func
from app.core.config import settings
from app.db.session import SessionLocal
from app.models.device import Device


PAGE_SIZE = 10


def _admin_ids() -> set[int]:
    raw = getattr(settings, "telegram_admin_ids", "") or ""
    ids = set()
    for part in raw.split(","):
        p = part.strip()
        if p.isdigit():
            ids.add(int(p))
    return ids


def _is_admin(user_id: int) -> bool:
    ids = _admin_ids()
    if ids:
        return user_id in ids
    if getattr(settings, "telegram_chat_id", None) and str(user_id) == str(settings.telegram_chat_id):
        return True
    return False


class AddDeviceState(StatesGroup):
    name = State()
    ip_address = State()
    model = State()
    location = State()


def admin_keyboard():
    kb = InlineKeyboardBuilder()
    kb.button(text="📋 Список", callback_data="dev:list:1")
    kb.button(text="➕ Добавить", callback_data="dev:add")
    kb.button(text="🔁 Вкл/Выкл", callback_data="dev:toggle")
    kb.button(text="🗑 Удалить", callback_data="dev:delete:1")
    kb.adjust(2, 2)
    return kb.as_markup()


def _device_ip(d: Device) -> str:
    return str(getattr(d, "ip_address", None) or getattr(d, "ip", None) or "-")


def _cancel_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="❌ Отмена", callback_data="flow:cancel")
    return kb.as_markup()


def _devices_page_text(page: int = 1):
    page = max(1, page)
    with SessionLocal() as session:
        total = session.execute(select(func.count(Device.id))).scalar_one()
        total_pages = max(1, math.ceil(total / PAGE_SIZE)) if total else 1
        page = min(page, total_pages)

        offset = (page - 1) * PAGE_SIZE
        rows = (
            session.execute(
                select(Device).order_by(Device.id.desc()).offset(offset).limit(PAGE_SIZE)
            )
            .scalars()
            .all()
        )

    if not rows:
        return "Устройств пока нет.", 1, 1

    lines = [f"Устройства (стр. {page}/{total_pages}):"]
    for d in rows:
        model = getattr(d, "model", None) or "-"
        location = getattr(d, "location", None) or "-"
        is_active = bool(getattr(d, "is_active", True))
        lines.append(
            f"{d.id}. {getattr(d, 'name', '-')}"
            f" | {_device_ip(d)} | {model} | {location} | {'ON' if is_active else 'OFF'}"
        )
    return "\n".join(lines), page, total_pages


def _list_nav_kb(page: int, total_pages: int):
    kb = InlineKeyboardBuilder()
    if page > 1:
        kb.button(text="⬅️", callback_data=f"dev:list:{page-1}")
    kb.button(text=f"{page}/{total_pages}", callback_data="noop")
    if page < total_pages:
        kb.button(text="➡️", callback_data=f"dev:list:{page+1}")
    kb.button(text="🏠 Меню", callback_data="menu")
    kb.adjust(3, 1)
    return kb.as_markup()


def _delete_page_kb(page: int = 1):
    page = max(1, page)
    with SessionLocal() as session:
        total = session.execute(select(func.count(Device.id))).scalar_one()
        total_pages = max(1, math.ceil(total / PAGE_SIZE)) if total else 1
        page = min(page, total_pages)

        offset = (page - 1) * PAGE_SIZE
        rows = (
            session.execute(
                select(Device).order_by(Device.id.desc()).offset(offset).limit(PAGE_SIZE)
            )
            .scalars()
            .all()
        )

    kb = InlineKeyboardBuilder()
    for d in rows:
        kb.button(text=f"🗑 {d.id} {getattr(d, 'name', '-')}", callback_data=f"dev:delete:ask:{d.id}")

    nav_row = []
    if page > 1:
        nav_row.append(("⬅️", f"dev:delete:{page-1}"))
    nav_row.append((f"{page}/{total_pages}", "noop"))
    if page < total_pages:
        nav_row.append(("➡️", f"dev:delete:{page+1}"))

    for text, cb in nav_row:
        kb.button(text=text, callback_data=cb)

    kb.button(text="🏠 Меню", callback_data="menu")
    kb.adjust(1)
    return kb.as_markup(), page, total_pages, len(rows)


def _confirm_delete_kb(device_id: int):
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Да, удалить", callback_data=f"dev:delete:yes:{device_id}")
    kb.button(text="↩️ Отмена", callback_data="dev:delete:1")
    kb.adjust(1)
    return kb.as_markup()


async def start_admin_bot():
    token = settings.telegram_bot_token
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")

    bot = Bot(token=token)
    dp = Dispatcher()

    @dp.message(Command("start"))
    async def cmd_start(message: Message):
        if not message.from_user or not _is_admin(message.from_user.id):
            await message.answer("Привет. У тебя нет доступа к админке.")
            return
        await message.answer("Привет! Это админка устройств.\nИспользуй команду /admin")

    @dp.message(Command("admin"))
    async def cmd_admin(message: Message):
        if not message.from_user or not _is_admin(message.from_user.id):
            await message.answer("Нет доступа.")
            return
        await message.answer("Админка оборудования", reply_markup=admin_keyboard())

    @dp.callback_query(F.data == "menu")
    async def menu(cb: CallbackQuery):
        await cb.message.answer("Главное меню:", reply_markup=admin_keyboard())
        await cb.answer()

    @dp.callback_query(F.data == "noop")
    async def noop(cb: CallbackQuery):
        await cb.answer()

    @dp.callback_query(F.data == "flow:cancel")
    async def flow_cancel(cb: CallbackQuery, state: FSMContext):
        await state.clear()
        await cb.message.answer("Отменено.", reply_markup=admin_keyboard())
        await cb.answer()

    @dp.callback_query(F.data.startswith("dev:list"))
    async def dev_list(cb: CallbackQuery):
        if not cb.from_user or not _is_admin(cb.from_user.id):
            await cb.answer("Нет доступа", show_alert=True)
            return

        page = 1
        parts = cb.data.split(":")
        if len(parts) == 3 and parts[2].isdigit():
            page = int(parts[2])

        text, page, total_pages = _devices_page_text(page)
        await cb.message.answer(text, reply_markup=_list_nav_kb(page, total_pages))
        await cb.answer()

    @dp.callback_query(F.data == "dev:add")
    async def dev_add_start(cb: CallbackQuery, state: FSMContext):
        if not cb.from_user or not _is_admin(cb.from_user.id):
            await cb.answer("Нет доступа", show_alert=True)
            return
        await state.set_state(AddDeviceState.name)
        await cb.message.answer("Введите name:", reply_markup=_cancel_kb())
        await cb.answer()

    @dp.message(AddDeviceState.name)
    async def add_name(message: Message, state: FSMContext):
        await state.update_data(name=(message.text or "").strip())
        await state.set_state(AddDeviceState.ip_address)
        await message.answer("Введите ip_address:", reply_markup=_cancel_kb())

    @dp.message(AddDeviceState.ip_address)
    async def add_ip(message: Message, state: FSMContext):
        await state.update_data(ip_address=(message.text or "").strip())
        await state.set_state(AddDeviceState.model)
        await message.answer("Введите model (или -):", reply_markup=_cancel_kb())

    @dp.message(AddDeviceState.model)
    async def add_model(message: Message, state: FSMContext):
        text = (message.text or "").strip()
        await state.update_data(model=None if text == "-" else text)
        await state.set_state(AddDeviceState.location)
        await message.answer("Введите location (или -):", reply_markup=_cancel_kb())

    @dp.message(AddDeviceState.location)
    async def add_location(message: Message, state: FSMContext):
        text = (message.text or "").strip()
        data = await state.get_data()
        await state.clear()

        with SessionLocal() as session:
            payload = dict(
                name=data.get("name", ""),
                model=data.get("model"),
                location=None if text == "-" else text,
                is_active=True,
            )
            if hasattr(Device, "ip_address"):
                payload["ip_address"] = data.get("ip_address", "")
            else:
                payload["ip"] = data.get("ip_address", "")

            d = Device(**payload)
            session.add(d)
            session.commit()
            session.refresh(d)

        await message.answer(f"✅ Добавлено: #{d.id} {getattr(d, 'name', '-')}", reply_markup=admin_keyboard())

    @dp.callback_query(F.data == "dev:toggle")
    async def dev_toggle_list(cb: CallbackQuery):
        if not cb.from_user or not _is_admin(cb.from_user.id):
            await cb.answer("Нет доступа", show_alert=True)
            return

        with SessionLocal() as session:
            rows = session.execute(select(Device).order_by(Device.id.desc())).scalars().all()

        if not rows:
            await cb.message.answer("Список пуст.")
            await cb.answer()
            return

        kb = InlineKeyboardBuilder()
        for d in rows[:30]:
            kb.button(
                text=f"{d.id} {'🟢' if bool(getattr(d, 'is_active', True)) else '⚪'} {getattr(d, 'name', '-')}",
                callback_data=f"dev:toggle:{d.id}",
            )
        kb.button(text="🏠 Меню", callback_data="menu")
        kb.adjust(1)
        await cb.message.answer("Выбери устройство для переключения:", reply_markup=kb.as_markup())
        await cb.answer()

    @dp.callback_query(F.data.startswith("dev:toggle:"))
    async def dev_toggle_do(cb: CallbackQuery):
        if not cb.from_user or not _is_admin(cb.from_user.id):
            await cb.answer("Нет доступа", show_alert=True)
            return

        device_id = int(cb.data.split(":")[-1])

        with SessionLocal() as session:
            d = session.get(Device, device_id)
            if not d:
                await cb.answer("Не найдено", show_alert=True)
                return
            d.is_active = not bool(getattr(d, "is_active", True))
            session.commit()
            status = "ON" if d.is_active else "OFF"
            name = getattr(d, "name", f"#{device_id}")

        await cb.message.answer(f"Готово: {name} -> {status}", reply_markup=admin_keyboard())
        await cb.answer()

    @dp.callback_query(F.data.startswith("dev:delete:"))
    async def dev_delete(cb: CallbackQuery):
        if not cb.from_user or not _is_admin(cb.from_user.id):
            await cb.answer("Нет доступа", show_alert=True)
            return

        parts = cb.data.split(":")
        # dev:delete:1
        if len(parts) == 3 and parts[2].isdigit():
            page = int(parts[2])
            kb, page, total_pages, count = _delete_page_kb(page)
            if count == 0:
                await cb.message.answer("Список пуст.")
            else:
                await cb.message.answer(f"Выбери устройство для удаления (стр. {page}/{total_pages}):", reply_markup=kb)
            await cb.answer()
            return

        # dev:delete:ask:<id>
        if len(parts) == 4 and parts[2] == "ask" and parts[3].isdigit():
            device_id = int(parts[3])
            with SessionLocal() as session:
                d = session.get(Device, device_id)
            if not d:
                await cb.answer("Устройство не найдено", show_alert=True)
                return
            await cb.message.answer(
                f"Точно удалить #{d.id} {getattr(d, 'name', '-') }?",
                reply_markup=_confirm_delete_kb(device_id),
            )
            await cb.answer()
            return

        # dev:delete:yes:<id>
        if len(parts) == 4 and parts[2] == "yes" and parts[3].isdigit():
            device_id = int(parts[3])
            with SessionLocal() as session:
                d = session.get(Device, device_id)
                if not d:
                    await cb.answer("Устройство уже удалено", show_alert=True)
                    return
                name = getattr(d, "name", f"#{device_id}")
                session.delete(d)
                session.commit()
            await cb.message.answer(f"✅ Удалено: {name}", reply_markup=admin_keyboard())
            await cb.answer()
            return

        await cb.answer("Неизвестная команда", show_alert=True)

    await dp.start_polling(bot)