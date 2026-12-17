import type { ReportData } from "./types";

/**
 * Генерирует HTML-документ из данных отчета для скачивания.
 */
export function generateHtmlReport(report: ReportData): string {
  const { title, rows } = report;

  if (!rows.length) {
    return `<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><title>${title}</title>
<style>body{font-family:Arial,sans-serif;margin:40px}h1{color:#333}</style>
</head><body><h1>${title}</h1><p>Нет данных</p></body></html>`;
  }

  const headers = Object.keys(rows[0]);

  const tableRows = rows
    .map(
      (row) =>
        `<tr>${headers.map((h) => `<td>${row[h] ?? ""}</td>`).join("")}</tr>`
    )
    .join("\n");

  const headersHtml = headers.map((h) => `<th>${h}</th>`).join("");

  return `<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <title>${title}</title>
  <style>
    body {
      font-family: Arial, sans-serif;
      margin: 40px;
      background: #f9f9f9;
      color: #333;
    }
    h1 {
      color: #2c3e50;
      border-bottom: 3px solid #4a90d9;
      padding-bottom: 12px;
    }
    table {
      border-collapse: collapse;
      width: 100%;
      background: white;
      box-shadow: 0 2px 8px rgba(0,0,0,0.1);
      margin-top: 20px;
    }
    th, td {
      border: 1px solid #ddd;
      padding: 10px 14px;
      text-align: left;
    }
    th {
      background: #4a90d9;
      color: white;
      font-weight: 600;
    }
    tr:nth-child(even) {
      background: #f5f7fa;
    }
    tr:hover {
      background: #e8f0fe;
    }
    .summary {
      margin-top: 24px;
      color: #666;
      font-size: 14px;
      font-style: italic;
    }
    .footer {
      margin-top: 40px;
      padding-top: 16px;
      border-top: 1px solid #ddd;
      color: #999;
      font-size: 12px;
      text-align: center;
    }
  </style>
</head>
<body>
  <h1>${title}</h1>
  <table>
    <thead>
      <tr>${headersHtml}</tr>
    </thead>
    <tbody>
      ${tableRows}
    </tbody>
  </table>
  <p class="summary">
    Всего записей: ${rows.length}
    ${report._generated_at ? ` | Сформировано: ${report._generated_at}` : ""}
  </p>
  <div class="footer">Warehouse System &copy; ${new Date().getFullYear()}</div>
</body>
</html>`;
}

/**
 * Скачивает HTML-файл в браузер.
 */
export function downloadHtmlReport(report: ReportData, filename: string): void {
  const html = generateHtmlReport(report);
  const blob = new Blob([html], { type: "text/html;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${filename}.html`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
