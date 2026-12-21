#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Мини-проект «Спортзал».

Тема: учёт посетителей спортзала и их абонементов.

Состав проекта:
  • visitors.json  — файл с данными (JSON);
  • класс Visitor  — посетитель спортзала;
  • класс Membership — вид абонемента (услуга);
  • функции       — чтение/запись JSON, добавление, покупка абонемента,
                    поиск, удаление, отчёт;
  • консольное меню — выбор по числам, выход по пункту 0.

Запуск:
    python3 main.py
"""

import json
from datetime import date, datetime, timedelta
from pathlib import Path

# Файл с данными лежит рядом со скриптом.
DATA_FILE = Path(__file__).with_name("visitors.json")


# --------------------------------------------------------------------------- #
# Класс услуги — вид абонемента
# --------------------------------------------------------------------------- #

class Membership:
    """Вид абонемента: название, срок в днях и цена."""

    def __init__(self, code, title, days, price):
        self.code = code          # короткий код: day, month, year...
        self.title = title        # название для человека
        self.days = days          # срок действия в днях
        self.price = price        # цена в рублях

    def __str__(self):
        return f"{self.title} ({self.days} дн.) — {self.price} ₽"


# Прайс абонементов. Можно менять цены и сроки.
PLANS = [
    Membership("day", "Разовый день", 1, 500),
    Membership("month", "Месяц", 30, 3_500),
    Membership("quarter", "3 месяца", 90, 9_000),
    Membership("year", "Год", 365, 25_000),
]

PLANS_BY_CODE = {plan.code: plan for plan in PLANS}


# --------------------------------------------------------------------------- #
# Класс посетителя
# --------------------------------------------------------------------------- #

class Visitor:
    """Посетитель спортзала и его абонемент."""

    def __init__(self, visitor_id, name, phone="",
                 plan="", start="", end="", paid=0):
        self.id = visitor_id
        self.name = name
        self.phone = phone
        self.plan = plan          # название купленного абонемента
        self.start = start        # дата оформления, ISO: 2026-12-08
        self.end = end            # дата окончания, ISO
        self.paid = paid          # сколько всего заплатил, ₽

    # --- даты ---

    @property
    def start_date(self):
        return date.fromisoformat(self.start) if self.start else None

    @property
    def end_date(self):
        return date.fromisoformat(self.end) if self.end else None

    @property
    def days_left(self):
        """Сколько дней осталось до конца абонемента."""
        if not self.end_date:
            return None
        return (self.end_date - date.today()).days

    @property
    def is_active(self):
        """Действует ли абонемент сегодня."""
        return bool(self.end_date) and self.end_date >= date.today()

    @property
    def status(self):
        """Текстовый статус для таблицы."""
        if not self.end_date:
            return "без абонемента"
        if self.is_active:
            return f"активен ({self.days_left} дн.)"
        return f"просрочен ({abs(self.days_left)} дн.)"

    # --- JSON ---

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "plan": self.plan,
            "start": self.start,
            "end": self.end,
            "paid": self.paid,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            visitor_id=data.get("id", 0),
            name=data.get("name", ""),
            phone=data.get("phone", ""),
            plan=data.get("plan", ""),
            start=data.get("start", ""),
            end=data.get("end", ""),
            paid=data.get("paid", 0),
        )


# --------------------------------------------------------------------------- #
# Функции работы с JSON
# --------------------------------------------------------------------------- #

def load_visitors():
    """Читает список посетителей из visitors.json."""
    if not DATA_FILE.exists():
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            raw = json.load(file)
        return [Visitor.from_dict(item) for item in raw]
    except (json.JSONDecodeError, TypeError, ValueError):
        print("⚠ Файл visitors.json повреждён — начинаю с пустого списка.")
        return []


def save_visitors(visitors):
    """Записывает список посетителей в visitors.json."""
    data = [visitor.to_dict() for visitor in visitors]
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


# --------------------------------------------------------------------------- #
# Функции бизнес-логики
# --------------------------------------------------------------------------- #

def next_id(visitors):
    """Следующий свободный ID."""
    return max((visitor.id for visitor in visitors), default=0) + 1


def add_visitor(visitors, name, phone=""):
    """Добавляет нового посетителя (без абонемента)."""
    visitor = Visitor(next_id(visitors), name, phone)
    visitors.append(visitor)
    save_visitors(visitors)
    return visitor


def find_by_id(visitors, visitor_id):
    """Ищет посетителя по ID. Возвращает объект или None."""
    for visitor in visitors:
        if visitor.id == visitor_id:
            return visitor
    return None


def buy_membership(visitors, visitor_id, plan_code, start_date=None):
    """
    Продаёт или продлевает абонемент.

    Если абонемент ещё действует — новый срок добавляется к текущему
    окончанию. Если истёк или не было — срок считается с сегодняшнего дня.
    """
    visitor = find_by_id(visitors, visitor_id)
    if visitor is None:
        return None

    plan = PLANS_BY_CODE.get(plan_code)
    if plan is None:
        return None

    start_date = start_date or date.today()

    if visitor.is_active and visitor.end_date:
        # Продление: начинаем на следующий день после текущего окончания.
        start = visitor.end_date + timedelta(days=1)
    else:
        start = start_date

    end = start + timedelta(days=plan.days - 1)

    visitor.plan = plan.title
    visitor.start = start.isoformat()
    visitor.end = end.isoformat()
    visitor.paid += plan.price

    save_visitors(visitors)
    return visitor


def delete_visitor(visitors, visitor_id):
    """Удаляет посетителя по ID. Возвращает True/False."""
    visitor = find_by_id(visitors, visitor_id)
    if visitor is None:
        return False
    visitors.remove(visitor)
    save_visitors(visitors)
    return True


def find_visitors(visitors, query):
    """Ищет посетителей по части имени или телефона."""
    query = query.strip().lower()
    return [
        visitor for visitor in visitors
        if query in visitor.name.lower() or query in visitor.phone.lower()
    ]


# --------------------------------------------------------------------------- #
# Вывод на экран
# --------------------------------------------------------------------------- #

def format_date(value):
    return value.strftime("%d.%m.%Y") if value else "—"


def format_money(value):
    return f"{value:,.0f}".replace(",", " ") + " ₽"


def print_visitors(visitors, title="ПОСЕТИТЕЛИ"):
    """Печатает таблицу посетителей."""
    if not visitors:
        print("\nСписок пуст.\n")
        return

    print(f"\n{title}")
    print("-" * 108)
    print(f"{'ID':>3}  {'Имя':<18} {'Телефон':<15} {'Абонемент':<15} "
          f"{'Оформлен':<11} {'Действует до':<13} {'Статус':<22} {'Оплачено':>10}")
    print("-" * 108)

    for visitor in visitors:
        print(
            f"{visitor.id:>3}  {visitor.name[:18]:<18} {visitor.phone[:15]:<15} "
            f"{visitor.plan[:15] or '—':<15} "
            f"{format_date(visitor.start_date):<11} "
            f"{format_date(visitor.end_date):<13} "
            f"{visitor.status:<22} {format_money(visitor.paid):>10}"
        )
    print("-" * 108 + "\n")


def print_report(visitors):
    """Отчёт: сколько посетителей, активных, просроченных и выручка."""
    if not visitors:
        print("\nНет данных для отчёта.\n")
        return

    active = [v for v in visitors if v.is_active]
    expired = [v for v in visitors if v.end_date and not v.is_active]
    without = [v for v in visitors if not v.end_date]
    revenue = sum(v.paid for v in visitors)

    print("\n" + "=" * 46)
    print(" ОТЧЁТ ПО СПОРТЗАЛУ")
    print("=" * 46)
    print(f" Всего посетителей:   {len(visitors)}")
    print(f" Активный абонемент:  {len(active)}")
    print(f" Просрочен:           {len(expired)}")
    print(f" Без абонемента:      {len(without)}")
    print("-" * 46)
    print(f" Общая выручка:       {format_money(revenue)}")
    print("=" * 46 + "\n")


# --------------------------------------------------------------------------- #
# Диалоги меню
# --------------------------------------------------------------------------- #

def ask_int(prompt):
    """Спрашивает целое число, пока пользователь не введёт корректно."""
    while True:
        raw = input(prompt).strip()
        try:
            return int(raw)
        except ValueError:
            print("Нужно ввести число.")


def choose_plan():
    """Показывает прайс и возвращает код выбранного абонемента."""
    print("\nАбонементы:")
    for index, plan in enumerate(PLANS, start=1):
        print(f"  {index}. {plan}")
    while True:
        choice = ask_int("Выберите номер абонемента: ")
        if 1 <= choice <= len(PLANS):
            return PLANS[choice - 1].code
        print("Нет такого номера.")


def menu_add(visitors):
    print("\n--- Добавление посетителя ---")
    name = input("Имя: ").strip()
    if not name:
        print("Имя не может быть пустым.")
        return
    phone = input("Телефон (можно пропустить): ").strip()
    visitor = add_visitor(visitors, name, phone)
    print(f"✅ Посетитель #{visitor.id} «{visitor.name}» добавлен.\n")


def menu_buy(visitors):
    print_visitors(visitors)
    if not visitors:
        return

    visitor_id = ask_int("ID посетителя (0 — отмена): ")
    if visitor_id == 0:
        return
    if find_by_id(visitors, visitor_id) is None:
        print("Посетитель с таким ID не найден.\n")
        return

    plan_code = choose_plan()
    visitor = buy_membership(visitors, visitor_id, plan_code)

    print("\n✅ Абонемент оформлен:")
    print(f"   Посетитель:  {visitor.name}")
    print(f"   Абонемент:   {visitor.plan}")
    print(f"   Оформлен:    {format_date(visitor.start_date)}")
    print(f"   Действует до:{format_date(visitor.end_date)}")
    print(f"   Оплачено:    {format_money(visitor.paid)}\n")


def menu_find(visitors):
    query = input("\nИмя или телефон для поиска: ").strip()
    found = find_visitors(visitors, query)
    if found:
        print_visitors(found, title="РЕЗУЛЬТАТЫ ПОИСКА")
    else:
        print("Ничего не найдено.\n")


def menu_delete(visitors):
    print_visitors(visitors)
    if not visitors:
        return

    visitor_id = ask_int("ID для удаления (0 — отмена): ")
    if visitor_id == 0:
        return

    visitor = find_by_id(visitors, visitor_id)
    if visitor is None:
        print("Посетитель с таким ID не найден.\n")
        return

    confirm = input(f"Удалить «{visitor.name}»? (да/нет): ").strip().lower()
    if confirm in ("да", "д", "yes", "y"):
        delete_visitor(visitors, visitor_id)
        print("✅ Посетитель удалён.\n")
    else:
        print("Удаление отменено.\n")


# --------------------------------------------------------------------------- #
# Главное меню
# --------------------------------------------------------------------------- #

MENU = """
========== СПОРТЗАЛ ==========
1. Добавить посетителя
2. Продать / продлить абонемент
3. Показать всех посетителей
4. Найти посетителя
5. Удалить посетителя
6. Отчёт
0. Выход
=============================="""


def main():
    visitors = load_visitors()

    while True:
        print(MENU)
        choice = input("Выбор: ").strip()

        if choice == "1":
            menu_add(visitors)
        elif choice == "2":
            menu_buy(visitors)
        elif choice == "3":
            print_visitors(visitors)
        elif choice == "4":
            menu_find(visitors)
        elif choice == "5":
            menu_delete(visitors)
        elif choice == "6":
            print_report(visitors)
        elif choice == "0":
            save_visitors(visitors)
            print("Данные сохранены. Выход.")
            break
        else:
            print("Нет такого пункта меню.\n")


if __name__ == "__main__":
    main()
