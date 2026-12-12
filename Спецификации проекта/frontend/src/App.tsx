import React, { useEffect, useState } from "react";

export default function App() {
  const [status, setStatus] = useState<string>("Проверка соединения...");

  useEffect(() => {
    fetch("/api/v1/health")
      .then((res) => res.json())
      .then((data) => setStatus(`API работает (${data.status})`))
      .catch(() => setStatus("Ошибка подключения к API"));
  }, []);

  return (
    <div style={{ fontFamily: "sans-serif", maxWidth: 640, margin: "40px auto", padding: 20 }}>
      <h1>Система автоматизации склада</h1>
      <p>Статус бэкенда: <strong>{status}</strong></p>
      <p>
        Документация API: <a href="/docs">/docs (Swagger UI)</a>
      </p>
      <hr />
      <p>Демо-доступ: <code>admin / admin123</code> или <code>worker / worker123</code></p>
    </div>
  );
}


