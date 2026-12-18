from datetime import datetime

from psycopg import AsyncConnection
from psycopg.rows import dict_row

from app.repositories import report_repo


def _format_rows(rows: list[dict]) -> list[dict]:
    """Превращаем все значения в строки для единообразного отображения."""
    result = []
    for row in rows:
        formatted = {}
        for key, value in row.items():
            if isinstance(value, datetime):
                formatted[key] = value.strftime("%Y-%m-%d %H:%M")
            elif value is None:
                formatted[key] = "—"
            elif isinstance(value, float):
                # Целые числа, пришедшие как float (например, INT из psycopg)
                if value == int(value):
                    formatted[key] = str(int(value))
                else:
                    formatted[key] = str(value)
            else:
                formatted[key] = str(value)
        result.append(formatted)
    return result


def _build_report_data(title: str, rows: list[dict]) -> dict:
    return {
        "title": title,
        "rows": _format_rows(rows),
    }


async def generate_receipt_report(conn: AsyncConnection, year: int, month: int) -> dict:
    """Формирует отчет по приемке товаров за месяц."""
    rows = await report_repo.get_receipts_for_month(conn, year, month)
    month_name = datetime(year, month, 1).strftime("%B %Y")
    return _build_report_data(f"Отчет по приемке товаров — {month_name}", rows)


async def generate_issue_report(conn: AsyncConnection, year: int, month: int) -> dict:
    """Формирует отчет по выдаче товаров за месяц."""
    rows = await report_repo.get_issues_for_month(conn, year, month)
    month_name = datetime(year, month, 1).strftime("%B %Y")
    return _build_report_data(f"Отчет по выдаче товаров — {month_name}", rows)


async def generate_balance_report(conn: AsyncConnection) -> dict:
    """Формирует отчет об остатках по складам."""
    rows = await report_repo.get_stock_balances(conn)
    return _build_report_data("Остатки товаров по складам", rows)
