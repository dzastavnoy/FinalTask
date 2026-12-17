import { useState } from "react";
import { api } from "../api";
import type { ReportData } from "../types";
import { downloadHtmlReport } from "../utils/reportHtml";

type ReportType = "receipts" | "issues" | "balances";

const MONTH_NAMES = [
  "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
  "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
];

export default function ReportsPage() {
  const [reportType, setReportType] = useState<ReportType>("receipts");
  const [year, setYear] = useState(new Date().getFullYear().toString());
  const [month, setMonth] = useState((new Date().getMonth() + 1).toString().padStart(2, "0"));
  const [loading, setLoading] = useState(false);
  const [reportData, setReportData] = useState<ReportData | null>(null);
  const [error, setError] = useState<string | null>(null);

  const isDateReport = reportType !== "balances";

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    setReportData(null);

    try {
      let data: ReportData;
      if (reportType === "receipts") {
        data = await api.getReceiptReport(parseInt(year), parseInt(month));
      } else if (reportType === "issues") {
        data = await api.getIssueReport(parseInt(year), parseInt(month));
      } else {
        data = await api.getBalanceReport();
      }
      setReportData(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Ошибка формирования отчета";
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = () => {
    if (!reportData) return;
    const suffix = reportType === "receipts"
      ? `priemka_${year}-${month}`
      : reportType === "issues"
        ? `vydacha_${year}-${month}`
        : `ostatki`;
    downloadHtmlReport(reportData, suffix);
  };

  const getReportTitle = (): string => {
    if (reportType === "receipts") return "Отчет по приемке товаров";
    if (reportType === "issues") return "Отчет по выдаче товаров";
    return "Остатки по складам";
  };

  return (
    <div className="max-w-6xl mx-auto py-8 px-4">
      <h1 className="text-3xl font-bold text-gray-800 mb-8">📋 Отчеты</h1>

      {/* Фильтры */}
      <div className="bg-white rounded-xl shadow-md p-6 mb-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Тип отчета</label>
            <select
              value={reportType}
              onChange={(e) => {
                setReportType(e.target.value as ReportType);
                setReportData(null);
                setError(null);
              }}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition"
            >
              <option value="receipts">📦 Приемка товаров</option>
              <option value="issues">📤 Выдача товаров</option>
              <option value="balances">📊 Остатки по складам</option>
            </select>
          </div>

          {isDateReport && (
            <>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Год</label>
                <input
                  type="number"
                  value={year}
                  onChange={(e) => setYear(e.target.value)}
                  min={2000}
                  max={2100}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Месяц</label>
                <select
                  value={month}
                  onChange={(e) => setMonth(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition"
                >
                  {MONTH_NAMES.map((name, i) => (
                    <option key={i} value={(i + 1).toString().padStart(2, "0")}>
                      {name}
                    </option>
                  ))}
                </select>
              </div>
            </>
          )}

          <div>
            <button
              onClick={handleGenerate}
              disabled={loading}
              className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-medium py-2.5 rounded-lg transition"
            >
              {loading ? "⏳ Формирование..." : "📄 Сформировать"}
            </button>
          </div>
        </div>
      </div>

      {/* Ошибка */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
          {error}
        </div>
      )}

      {/* Результат */}
      {reportData && (
        <div className="bg-white rounded-xl shadow-md overflow-hidden">
          {/* Заголовок + кнопка скачать */}
          <div className="px-6 py-4 border-b border-gray-200 flex items-center justify-between bg-gray-50">
            <h2 className="text-lg font-semibold text-gray-800">{reportData.title}</h2>
            <button
              onClick={handleDownload}
              className="flex items-center gap-2 bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              Скачать HTML
            </button>
          </div>

          {/* Таблица */}
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="bg-gray-100">
                  {Object.keys(reportData.rows[0] || {}).map((key) => (
                    <th
                      key={key}
                      className="px-4 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider border-b"
                    >
                      {key}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {reportData.rows.length === 0 ? (
                  <tr>
                    <td
                      colSpan={Object.keys(reportData.rows[0] || {}).length || 1}
                      className="px-4 py-8 text-center text-gray-500"
                    >
                      Нет данных за указанный период
                    </td>
                  </tr>
                ) : (
                  reportData.rows.map((row, idx) => (
                    <tr key={idx} className={idx % 2 === 0 ? "bg-white" : "bg-gray-50"}>
                      {Object.values(row).map((val, i) => (
                        <td key={i} className="px-4 py-3 text-sm text-gray-700">
                          {val ?? "—"}
                        </td>
                      ))}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {/* Итого */}
          <div className="px-6 py-3 bg-gray-50 border-t border-gray-200 text-sm text-gray-500">
            Записей: {reportData.rows.length}
            {reportData._generated_at && ` | Сформировано: ${reportData._generated_at}`}
          </div>
        </div>
      )}
    </div>
  );
}
