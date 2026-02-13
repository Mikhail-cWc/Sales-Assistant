import { Sidebar } from "./features/sidebar/components/Sidebar";

function App() {
  return (
    <div className="flex h-screen w-screen bg-white overflow-hidden text-gray-900">
      {/* Сайдбар */}
      <Sidebar />

      {/* Основная область (пока заглушка) */}
      <main className="flex-1 flex flex-col items-center justify-center bg-gray-50">
        <div className="text-center space-y-2">
          <h1 className="text-2xl font-bold text-gray-800">AI Assistant</h1>
          <p className="text-gray-500">Выберите чат или создайте новый</p>
        </div>
      </main>
    </div>
  );
}

export default App;
