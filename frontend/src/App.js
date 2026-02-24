import React from 'react';
import './App.css';
import QueryComponent from './components/QueryComponent';
import DocumentUpload from './components/DocumentUpload';
import Stats from './components/Stats';

function App() {
  return (
    <div className="app">
      <header className="app-header">
        <h1>Real-Time Streaming RAG</h1>
        <p>Ask questions and get AI-powered answers with live source citations</p>
      </header>
      
      <div className="app-container">
        <QueryComponent />
        <DocumentUpload />
      </div>
      
      <div className="app-main">
        <Stats />
      </div>
    </div>
  );
}

export default App;
