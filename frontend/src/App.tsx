import { Chat } from "./components/Chat";
import "./App.css";

function App() {
  return (
    <main className="app">
      <header className="header">
        <h1>Dash AI</h1>
        <span>Ask your documents</span>
      </header>

      <Chat />
    </main>
  );
}

export default App;
