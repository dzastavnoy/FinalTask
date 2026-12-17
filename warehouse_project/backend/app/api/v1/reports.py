from fastapi import APIRouter, Query, Response

from app.services import report_service

router = APIRouter(prefix="/reports", tags=["Reports"])


def _generate_html(report_data: dict) -> str:
    """Генерирует HTML-документ из данных отчета."""
    title = report_data["title"]
    rows = report_data["rows"]

    if not rows:
        return f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><title>{title}</title>
<style>body{{font-family:Arial,sans-serif;margin:40px}}h1{{color:#333}}</style>
</head><body><h1>{title}</h1><p>Нет данных за указанный период</p></body></html>"""

    headers = list(rows[0].keys())

    table_rows = ""
    for row in rows:
        cells = "".join(f"<td>{row.get(h, '')}</td>" for h in headers)
        table_rows += f"<tr>{cells}</tr>\n"

    headers_html = "".join(f"<th>{h}</th>" for h in headers)

    return f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><title>{title}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 40px; background: #f9f9f9; }}
  h1 {{ color: #333; border-bottom: 2px solid #4a90d9; padding-bottom: 10px; }}
  table {{ border-collapse: collapse; width: 100%; background: white; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
  th, td {{ border: 1px solid #ddd; padding: 10px 14px; text-align: left; }}
  th {{ background: #4a90d9; color: white; font-weight: 600; }}
  tr:nth-child(even) {{ background: #f5f5f5; }}
  tr:hover {{ background: #e8f0fe; }}
  .summary {{ margin-top: 20px; color: #666; font-size: 14px; }}
</style>
</head><body>
<h1>{title}</h1>
<table>
<thead><tr>{headers_html}</tr></thead>
<tbody>
{table_rows}</tbody>
</table>
<p class="summary">Всего записей: {len(rows)} | Сформировано: {report_data.get('_generated_at', '')}</p>
</body></html>"""


@router.get("/receipts")
async def get_receipts_html(
    year: int = Query(2026, ge=2000, le=2100),
    month: int = Query(12, ge=1, le=12),
):
    """Отчет по приемке — HTML для скачивания."""
    pool = None
    try:
        from app.main import app
        pool = app.state.pool  # type: ignore[attr-defined]
    except Exception:
        pass

    async with pool.connection() as conn:  # type: ignore[union-attr]
        report_data = await report_service.generate_receipt_report(conn, year, month)

    html = _generate_html(report_data)
    return Response(content=html, media_type="text/html; charset=utf-8")


@router.get("/receipts/json")
async def get_receipts_json(
    year: int = Query(2026, ge=2000, le=2100),
    month: int = Query(12, ge=1, le=12),
):
    """Отчет по приемке — JSON для отображения в UI."""
    from app.main import app
    pool = app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        report_data = await report_service.generate_receipt_report(conn, year, month)

    report_data["_generated_at"] = "Сформировано автоматически"
    return report_data


@router.get("/issues")
async def get_issues_html(
    year: int = Query(2026, ge=2000, le=2100),
    month: int = Query(12, ge=1, le=12),
):
    """Отчет по выдаче — HTML для скачивания."""
    from app.main import app
    pool = app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        report_data = await report_service.generate_issue_report(conn, year, month)

    html = _generate_html(report_data)
    return Response(content=html, media_type="text/html; charset=utf-8")


@router.get("/issues/json")
async def get_issues_json(
    year: int = Query(2026, ge=2000, le=2100),
    month: int = Query(12, ge=1, le=12),
):
    """Отчет по выдаче — JSON для отображения в UI."""
    from app.main import app
    pool = app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        report_data = await report_service.generate_issue_report(conn, year, month)

    report_data["_generated_at"] = "Сформировано автоматически"
    return report_data


@router.get("/balances")
async def get_balances_html():
    """Остатки по складам — HTML для скачивания."""
    from app.main import app
    pool = app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        report_data = await report_service.generate_balance_report(conn)

    html = _generate_html(report_data)
    return Response(content=html, media_type="text/html; charset=utf-8")


@router.get("/balances/json")
async def get_balances_json():
    """Остатки по складам — JSON для отображения в UI."""
    from app.main import app
    pool = app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        report_data = await report_service.generate_balance_report(conn)

    report_data["_generated_at"] = "Сформировано автоматически"
    return report_data
