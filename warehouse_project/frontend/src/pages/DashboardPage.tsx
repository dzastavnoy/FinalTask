import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { api } from "../api";
import type { Product, Recipient, Operation } from "../types";

export default function DashboardPage() {
  const { user, isAdmin, logout } = useAuth();
  const [activeTab, setActiveTab] = useState("operations");

  const tabs = [
    { id: "operations", label: "Операции", icon: "📋" },
    { id: "receipt", label: "Приёмка", icon: "📥" },
    { id: "issue", label: "Выдача", icon: "📤" },
    { id: "transfer", label: "Перемещение", icon: "🔄" },
    { id: "reports", label: "Отчёты", icon: "📊" },
    ...(isAdmin
      ? [
          { id: "products", label: "Товары", icon: "📦" },
          { id: "recipients", label: "Получатели", icon: "🏢" },
          { id: "warehouses", label: "Склады", icon: "🏭" },
        ]
      : []),
  ];

  const handleLogout = () => {
    logout();
    window.location.href = "/login";
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <span className="text-xl">🏭</span>
              <h1 className="text-lg font-bold text-gray-800">Складской учёт</h1>
            </div>
            <div className="flex items-center gap-4">
              <div className="text-sm text-gray-600">
                <span className="font-medium text-gray-800">{user?.full_name}</span>
                <span className="ml-2 px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full text-xs font-medium">
                  {isAdmin ? "Админ" : "Сотрудник"}
                </span>
              </div>
              <button
                onClick={handleLogout}
                className="text-sm text-gray-500 hover:text-red-600 transition"
              >
                Выйти
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Tabs */}
      <nav className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex gap-1 overflow-x-auto">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition whitespace-nowrap ${
                  activeTab === tab.id
                    ? "border-blue-600 text-blue-600"
                    : "border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300"
                }`}
              >
                <span>{tab.icon}</span>
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </nav>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {activeTab === "operations" && <OperationsPanel />}
        {activeTab === "receipt" && (
          <Link to="/receipt" className="block">
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center hover:shadow-md transition cursor-pointer">
              <span className="text-4xl block mb-3">📥</span>
              <h2 className="text-lg font-semibold text-gray-800 mb-2">Приёмка товара</h2>
              <p className="text-gray-500">Оприходование товара на склад</p>
            </div>
          </Link>
        )}
        {activeTab === "issue" && (
          <Link to="/issue" className="block">
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center hover:shadow-md transition cursor-pointer">
              <span className="text-4xl block mb-3">📤</span>
              <h2 className="text-lg font-semibold text-gray-800 mb-2">Выдача товара</h2>
              <p className="text-gray-500">Передача ТМЦ конкретному получателю</p>
            </div>
          </Link>
        )}
        {activeTab === "transfer" && (
          <Link to="/transfer" className="block">
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center hover:shadow-md transition cursor-pointer">
              <span className="text-4xl block mb-3">🔄</span>
              <h2 className="text-lg font-semibold text-gray-800 mb-2">Перемещение товара</h2>
              <p className="text-gray-500">Перенос ТМЦ между складами</p>
            </div>
          </Link>
        )}
        {activeTab === "products" && (
          <Link to="/products" className="block">
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center hover:shadow-md transition cursor-pointer">
              <span className="text-4xl block mb-3">📦</span>
              <h2 className="text-lg font-semibold text-gray-800 mb-2">Управление товарами</h2>
              <p className="text-gray-500">Каталог, поиск, архивация</p>
            </div>
          </Link>
        )}
        {activeTab === "recipients" && (
          <Link to="/recipients" className="block">
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center hover:shadow-md transition cursor-pointer">
              <span className="text-4xl block mb-3">🏢</span>
              <h2 className="text-lg font-semibold text-gray-800 mb-2">Управление получателями</h2>
              <p className="text-gray-500">Справочник отделов и объектов</p>
            </div>
          </Link>
        )}
        {activeTab === "warehouses" && (
          <Link to="/warehouses" className="block">
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center hover:shadow-md transition cursor-pointer">
              <span className="text-4xl block mb-3">🏭</span>
              <h2 className="text-lg font-semibold text-gray-800 mb-2">Управление складами</h2>
              <p className="text-gray-500">Справочник складов и филиалов</p>
            </div>
          </Link>
        )}
        {activeTab === "reports" && (
          <Link to="/reports" className="block">
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center hover:shadow-md transition cursor-pointer">
              <span className="text-4xl block mb-3">📊</span>
              <h2 className="text-lg font-semibold text-gray-800 mb-2">Отчёты</h2>
              <p className="text-gray-500">Приёмка, выдача, остатки по складам</p>
            </div>
          </Link>
        )}
      </main>
    </div>
  );
}

function OperationsPanel() {
  const [operations, setOperations] = useState<Operation[]>([]);
  const [loading, setLoading] = useState(true);

  React.useEffect(() => {
    api.getOperations()
      .then((data) => {
        setOperations(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <h2 className="text-lg font-semibold text-gray-800 mb-4">📋 Журнал операций</h2>
      {loading ? (
        <p className="text-gray-400">Загрузка...</p>
      ) : operations.length === 0 ? (
        <p className="text-gray-500">Операций пока нет</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 text-left text-gray-500">
                <th className="pb-2 font-medium">ID</th>
                <th className="pb-2 font-medium">Тип</th>
                <th className="pb-2 font-medium">Дата</th>
                <th className="pb-2 font-medium">Статус</th>
              </tr>
            </thead>
            <tbody>
              {operations.slice(0, 20).map((op) => (
                <tr key={op.id} className="border-b border-gray-100">
                  <td className="py-2 font-mono text-gray-600">#{op.id}</td>
                  <td className="py-2">
                    <OpTypeBadge type={op.op_type} />
                  </td>
                  <td className="py-2 text-gray-500">
                    {new Date(op.created_at).toLocaleString("ru-RU")}
                  </td>
                  <td className="py-2">
                    {op.is_cancelled ? (
                      <span className="px-2 py-0.5 bg-red-100 text-red-700 rounded-full text-xs">Отменена</span>
                    ) : (
                      <span className="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs">Выполнена</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function OpTypeBadge({ type }: { type: string }) {
  const colors: Record<string, string> = {
    RECEIPT: "bg-green-100 text-green-700",
    ISSUE: "bg-red-100 text-red-700",
    RETURN: "bg-blue-100 text-blue-700",
    WRITEOFF: "bg-orange-100 text-orange-700",
    ADJUSTMENT: "bg-purple-100 text-purple-700",
    TRANSFER: "bg-teal-100 text-teal-700",
  };
  const labels: Record<string, string> = {
    RECEIPT: "Приёмка",
    ISSUE: "Выдача",
    RETURN: "Возврат",
    WRITEOFF: "Списание",
    ADJUSTMENT: "Инвентаризация",
    TRANSFER: "Перемещение",
  };
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${colors[type] || "bg-gray-100 text-gray-700"}`}>
      {labels[type] || type}
    </span>
  );
}
