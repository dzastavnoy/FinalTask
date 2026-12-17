import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../AuthContext";
import type { Warehouse } from "../types";

export default function WarehousesPage() {
  const { isAdmin } = useAuth();
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [editingWarehouse, setEditingWarehouse] = useState<Warehouse | null>(null);

  // Form state
  const [formName, setFormName] = useState("");

  const loadWarehouses = useCallback(async () => {
    const token = localStorage.getItem("token");
    if (!token) return;
    try {
      const res = await fetch("/api/v1/warehouses", {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setWarehouses(data);
    } catch {
      setError("Не удалось загрузить склады");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadWarehouses();
  }, [loadWarehouses]);

  const openCreateModal = () => {
    setEditingWarehouse(null);
    setFormName("");
    setShowModal(true);
  };

  const openEditModal = (warehouse: Warehouse) => {
    setEditingWarehouse(warehouse);
    setFormName(warehouse.name);
    setShowModal(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const token = localStorage.getItem("token");
    if (!token) return;

    try {
      if (editingWarehouse) {
        const res = await fetch(`/api/v1/warehouses/${editingWarehouse.id}`, {
          method: "PUT",
          headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
          body: JSON.stringify({
            name: formName || undefined,
          }),
        });
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.detail || "Ошибка обновления");
        }
      } else {
        const res = await fetch("/api/v1/warehouses", {
          method: "POST",
          headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
          body: JSON.stringify({
            name: formName,
          }),
        });
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.detail || "Ошибка создания");
        }
      }

      setShowModal(false);
      loadWarehouses();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Ошибка");
    }
  };

  const handleToggleActive = async (warehouse: Warehouse) => {
    const token = localStorage.getItem("token");
    if (!token) return;
    try {
      const res = await fetch(`/api/v1/warehouses/${warehouse.id}`, {
        method: "PUT",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: !warehouse.is_active }),
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || "Ошибка");
      }
      loadWarehouses();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Ошибка");
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-800">🏭 Управление складами</h2>
          {isAdmin && (
            <button
              onClick={openCreateModal}
              className="px-4 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-sm rounded-lg transition"
            >
              + Добавить склад
            </button>
          )}
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-4">
            {error}
          </div>
        )}

        {loading ? (
          <p className="text-gray-400 text-center py-8">Загрузка...</p>
        ) : warehouses.length === 0 ? (
          <p className="text-gray-500 text-center py-8">Складов нет</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-left text-gray-500">
                  <th className="pb-3 font-medium">Название</th>
                  <th className="pb-3 font-medium">Статус</th>
                  {isAdmin && <th className="pb-3 font-medium">Действия</th>}
                </tr>
              </thead>
              <tbody>
                {warehouses.map((w) => (
                  <tr key={w.id} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="py-3 font-medium text-gray-800">{w.name}</td>
                    <td className="py-3">
                      {w.is_active ? (
                        <span className="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs">Активен</span>
                      ) : (
                        <span className="px-2 py-0.5 bg-red-100 text-red-700 rounded-full text-xs">Неактивен</span>
                      )}
                    </td>
                    {isAdmin && (
                      <td className="py-3">
                        <div className="flex gap-2">
                          <button
                            onClick={() => openEditModal(w)}
                            className="text-blue-600 hover:text-blue-700 text-sm"
                          >
                            Ред.
                          </button>
                          <button
                            onClick={() => handleToggleActive(w)}
                            className={`text-sm ${
                              w.is_active ? "text-orange-600 hover:text-orange-700" : "text-green-600 hover:text-green-700"
                            }`}
                          >
                            {w.is_active ? "Блок." : "Разблок."}
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Create/Edit Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4" onClick={() => setShowModal(false)}>
          <div className="bg-white rounded-xl shadow-xl max-w-lg w-full" onClick={(e) => e.stopPropagation()}>
            <div className="p-6">
              <h3 className="text-lg font-semibold text-gray-800 mb-4">
                {editingWarehouse ? "Редактировать склад" : "Новый склад"}
              </h3>

              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Название *</label>
                  <input
                    type="text"
                    value={formName}
                    onChange={(e) => setFormName(e.target.value)}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                    required
                    placeholder="Например: Склад №3"
                  />
                </div>

                <div className="flex gap-3 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowModal(false)}
                    className="flex-1 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 text-sm font-medium transition"
                  >
                    Отмена
                  </button>
                  <button
                    type="submit"
                    className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition"
                  >
                    {editingWarehouse ? "Сохранить" : "Создать"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
