import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../AuthContext";
import type { Operation, Warehouse } from "../types";

export default function OperationsPage() {
  const { isAdmin } = useAuth();
  const [operations, setOperations] = useState<Operation[]>([]);
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [cancelingId, setCancelingId] = useState<number | null>(null);
  const [cancelReason, setCancelReason] = useState("");
  const [showCancelModal, setShowCancelModal] = useState(false);
  const [selectedOp, setSelectedOp] = useState<Operation | null>(null);
  const [filterType, setFilterType] = useState<string>("all");

  const loadData = useCallback(async () => {
    const token = localStorage.getItem("token");
    if (!token) return;
    try {
      const [opsRes, whRes] = await Promise.all([
        fetch("/api/v1/operations", {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch("/api/v1/warehouses", {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);
      const opsData = await opsRes.json();
      const whData = await whRes.json();
      setOperations(opsData);
      setWarehouses(whData);
    } catch {
      setError("Не удалось загрузить данные");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const getWarehouseName = (id: number | null) => {
    if (!id) return null;
    return warehouses.find((w) => w.id === id)?.name || `Склад #${id}`;
  };

  const handleCancel = async () => {
    if (!selectedOp || !cancelReason.trim()) return;
    setCancelingId(selectedOp.id);
    const token = localStorage.getItem("token");
    if (!token) return;

    try {
      const res = await fetch(`/api/v1/operations/${selectedOp.id}/cancel`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ cancel_reason: cancelReason.trim() }),
      });

      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || "Ошибка отмены");
      }

      setOperations((prev) =>
        prev.map((op) =>
          op.id === selectedOp.id
            ? { ...op, is_cancelled: true, cancel_reason: cancelReason.trim() }
            : op
        )
      );
      setShowCancelModal(false);
      setSelectedOp(null);
      setCancelReason("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Ошибка отмены операции");
    } finally {
      setCancelingId(null);
    }
  };

  const filteredOps = filterType === "all" ? operations : operations.filter((op) => op.op_type === filterType);

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-800">📋 Журнал операций</h2>
          <div className="flex gap-2">
            {["all", "RECEIPT", "ISSUE", "RETURN", "WRITEOFF", "ADJUSTMENT", "TRANSFER"].map((t) => (
              <button
                key={t}
                onClick={() => setFilterType(t)}
                className={`px-3 py-1 text-xs rounded-full transition ${
                  filterType === t
                    ? "bg-blue-600 text-white"
                    : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                }`}
              >
                {t === "all" ? "Все" : opTypeLabel(t)}
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-4">
            {error}
          </div>
        )}

        {loading ? (
          <p className="text-gray-400 text-center py-8">Загрузка...</p>
        ) : filteredOps.length === 0 ? (
          <p className="text-gray-500 text-center py-8">Операций не найдено</p>
        ) : (
          <div className="space-y-3">
            {filteredOps.map((op) => (
              <OperationCard
                key={op.id}
                op={op}
                isAdmin={isAdmin}
                sourceWarehouseName={getWarehouseName(op.source_warehouse_id)}
                targetWarehouseName={getWarehouseName(op.target_warehouse_id)}
                onOpenDetail={() => setSelectedOp(op)}
                onOpenCancel={() => { setSelectedOp(op); setShowCancelModal(true); setError(""); }}
                onCancel={handleCancel}
                cancelingId={cancelingId}
                cancelReason={cancelReason}
                setCancelReason={setCancelReason}
              />
            ))}
          </div>
        )}
      </div>

      {/* Detail Modal */}
      {selectedOp && !showCancelModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4" onClick={() => setSelectedOp(null)}>
          <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full max-h-[80vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-gray-800">Операция #{selectedOp.id}</h3>
                <button onClick={() => setSelectedOp(null)} className="text-gray-400 hover:text-gray-600 text-xl">✕</button>
              </div>

              <div className="grid grid-cols-2 gap-4 text-sm mb-4">
                <div>
                  <span className="text-gray-500">Тип:</span>
                  <span className="ml-2"><OpTypeBadge type={selectedOp.op_type} /></span>
                </div>
                <div>
                  <span className="text-gray-500">Дата:</span>
                  <span className="ml-2">{new Date(selectedOp.created_at).toLocaleString("ru-RU")}</span>
                </div>
                <div>
                  <span className="text-gray-500">Статус:</span>
                  <span className="ml-2">
                    {selectedOp.is_cancelled ? (
                      <span className="text-red-600 font-medium">Отменена</span>
                    ) : (
                      <span className="text-green-600 font-medium">Выполнена</span>
                    )}
                  </span>
                </div>
                {selectedOp.op_type === "TRANSFER" && (
                  <>
                    <div>
                      <span className="text-gray-500">Откуда:</span>
                      <span className="ml-2">{selectedOp.source_warehouse_id ? getWarehouseName(selectedOp.source_warehouse_id) : "—"}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Куда:</span>
                      <span className="ml-2">{selectedOp.target_warehouse_id ? getWarehouseName(selectedOp.target_warehouse_id) : "—"}</span>
                    </div>
                  </>
                )}
                {(selectedOp.op_type !== "TRANSFER") && selectedOp.recipient_id && (
                  <div>
                    <span className="text-gray-500">Получатель:</span>
                    <span className="ml-2">ID {selectedOp.recipient_id}</span>
                  </div>
                )}
                {selectedOp.comment && (
                  <div className="col-span-2">
                    <span className="text-gray-500">Комментарий:</span>
                    <span className="ml-2">{selectedOp.comment}</span>
                  </div>
                )}
                {selectedOp.is_cancelled && selectedOp.cancel_reason && (
                  <div className="col-span-2">
                    <span className="text-gray-500">Причина отмены:</span>
                    <span className="ml-2 text-red-600">{selectedOp.cancel_reason}</span>
                  </div>
                )}
              </div>

              <h4 className="text-sm font-medium text-gray-700 mb-2">Позиции</h4>
              <div className="border border-gray-200 rounded-lg divide-y">
                {selectedOp.items.map((item, idx) => {
                  const whName = item.warehouse_id ? getWarehouseName(item.warehouse_id) : null;
                  return (
                    <div key={idx} className="px-4 py-2 flex items-center justify-between text-sm">
                      <span>Товар #{item.product_id}{whName && <span className="text-gray-400 ml-2">({whName})</span>}</span>
                      <span className="font-mono">
                        {item.qty_delta > 0 ? "+" : ""}{item.qty_delta}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Cancel Modal */}
      {showCancelModal && selectedOp && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4" onClick={() => setShowCancelModal(false)}>
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full" onClick={(e) => e.stopPropagation()}>
            <div className="p-6">
              <h3 className="text-lg font-semibold text-gray-800 mb-4">Отмена операции #{selectedOp.id}</h3>

              {error && (
                <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-4 text-sm">
                  {error}
                </div>
              )}

              <p className="text-sm text-gray-600 mb-4">
                Укажите причину отмены операции {opTypeLabel(selectedOp.op_type)}:
              </p>

              <textarea
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none mb-4"
                rows={3}
                placeholder="Например: Ошибочно проведена"
              />

              <div className="flex gap-3">
                <button
                  onClick={() => setShowCancelModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 text-sm font-medium transition"
                >
                  Отмена
                </button>
                <button
                  onClick={handleCancel}
                  disabled={cancelingId === selectedOp.id || !cancelReason.trim()}
                  className="flex-1 px-4 py-2 bg-red-600 hover:bg-red-700 disabled:bg-gray-400 text-white rounded-lg text-sm font-medium transition"
                >
                  {cancelingId === selectedOp.id ? "Отмена..." : "Отменить операцию"}
                </button>
              </div>
            </div>
          </div>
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
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${colors[type] || "bg-gray-100 text-gray-700"}`}>
      {opTypeLabel(type)}
    </span>
  );
}

function opTypeLabel(type: string): string {
  const labels: Record<string, string> = {
    RECEIPT: "Приёмка",
    ISSUE: "Выдача",
    RETURN: "Возврат",
    WRITEOFF: "Списание",
    ADJUSTMENT: "Инвентаризация",
    TRANSFER: "Перемещение",
  };
  return labels[type] || type;
}

function OperationCard({
  op,
  isAdmin: canCancel,
  sourceWarehouseName,
  targetWarehouseName,
  onOpenDetail,
  onOpenCancel,
  onCancel,
  cancelingId,
  cancelReason,
  setCancelReason,
}: {
  op: Operation;
  isAdmin: boolean;
  sourceWarehouseName: string | null;
  targetWarehouseName: string | null;
  onOpenDetail: () => void;
  onOpenCancel: () => void;
  onCancel: () => void;
  cancelingId: number | null;
  cancelReason: string;
  setCancelReason: (v: string) => void;
}) {
  return (
    <div className="border border-gray-200 rounded-lg p-4 hover:shadow-sm transition">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="text-sm font-mono text-gray-500">#{op.id}</div>
          <OpTypeBadge type={op.op_type} />
          <div className="text-sm text-gray-500">
            {new Date(op.created_at).toLocaleString("ru-RU")}
          </div>
          {op.op_type === "TRANSFER" && sourceWarehouseName && targetWarehouseName && (
            <div className="text-sm text-gray-600">
              {sourceWarehouseName} → {targetWarehouseName}
            </div>
          )}
          <div className="text-sm text-gray-600">
            {op.items.length} поз.
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${op.is_cancelled ? "bg-red-100 text-red-700" : "bg-green-100 text-green-700"}`}>
            {op.is_cancelled ? "Отменена" : "Выполнена"}
          </span>
          {op.is_cancelled && op.cancel_reason && (
            <span className="text-xs text-gray-400">"{op.cancel_reason}"</span>
          )}
          <button onClick={onOpenDetail} className="text-blue-600 hover:text-blue-700 text-sm">
            Детали
          </button>
          {canCancel && !op.is_cancelled && (
            <button onClick={onOpenCancel} className="text-red-600 hover:text-red-700 text-sm">
              Отменить
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
