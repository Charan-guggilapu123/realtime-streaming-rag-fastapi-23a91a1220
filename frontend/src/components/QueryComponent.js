import React, { useState, useEffect, useRef } from 'react';

const WEBSOCKET_URL = process.env.REACT_APP_WS_URL || 'ws://localhost:8000/query';

function QueryComponent() {
  const [query, setQuery] = useState('');
  const [response, setResponse] = useState('');
  const [citations, setCitations] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');
  const [statusMessage, setStatusMessage] = useState('');
  
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  
  // WebSocket connection management
  useEffect(() => {
    connectWebSocket();
    
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
    };
  }, []);
  
  const connectWebSocket = () => {
    try {
      setConnectionStatus('connecting');
      const ws = new WebSocket(WEBSOCKET_URL);
      
      ws.onopen = () => {
        console.log('WebSocket connected');
        setConnectionStatus('connected');
        setError(null);
      };
      
      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          handleWebSocketMessage(message);
        } catch (err) {
          console.error('Error parsing message:', err);
        }
      };
      
      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setConnectionStatus('disconnected');
        setError('Connection error occurred');
      };
      
      ws.onclose = () => {
        console.log('WebSocket disconnected');
        setConnectionStatus('disconnected');
        
        // Attempt to reconnect after 3 seconds
        reconnectTimeoutRef.current = setTimeout(() => {
          console.log('Attempting to reconnect...');
          connectWebSocket();
        }, 3000);
      };
      
      wsRef.current = ws;
    } catch (err) {
      console.error('Error creating WebSocket:', err);
      setConnectionStatus('disconnected');
      setError('Failed to connect to server');
    }
  };
  
  const handleWebSocketMessage = (message) => {
    const { type, payload } = message;
    
    switch (type) {
      case 'status':
        setStatusMessage(payload);
        break;
        
      case 'citations':
        setCitations(payload);
        break;
        
      case 'token':
        setResponse(prev => prev + payload);
        setStatusMessage('');
        break;
        
      case 'done':
        setIsStreaming(false);
        setStatusMessage('');
        break;
        
      case 'error':
        setError(payload);
        setIsStreaming(false);
        setStatusMessage('');
        break;
        
      default:
        console.log('Unknown message type:', type);
    }
  };
  
  const handleSubmit = (e) => {
    e.preventDefault();
    
    if (!query.trim()) {
      setError('Please enter a question');
      return;
    }
    
    if (connectionStatus !== 'connected') {
      setError('Not connected to server. Please wait...');
      return;
    }
    
    // Reset state
    setResponse('');
    setCitations([]);
    setError(null);
    setStatusMessage('');
    setIsStreaming(true);
    
    // Send query via WebSocket
    try {
      wsRef.current.send(JSON.stringify({ query }));
    } catch (err) {
      setError('Failed to send query. Please try again.');
      setIsStreaming(false);
    }
  };
  
  const getConnectionStatusClass = () => {
    return `connection-status ${connectionStatus}`;
  };
  
  const getConnectionStatusText = () => {
    switch (connectionStatus) {
      case 'connected':
        return 'Connected';
      case 'connecting':
        return 'Connecting...';
      case 'disconnected':
        return 'Disconnected';
      default:
        return 'Unknown';
    }
  };
  
  return (
    <div className="query-container">
      <h2>Ask a Question</h2>
      
      <div className={getConnectionStatusClass()}>
        <span className="status-indicator"></span>
        <span>{getConnectionStatusText()}</span>
      </div>
      
      <form onSubmit={handleSubmit}>
        <div className="query-input-container">
          <input
            type="text"
            className="query-input"
            placeholder="Ask anything about your documents..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            disabled={isStreaming || connectionStatus !== 'connected'}
          />
          <button
            type="submit"
            className="query-button"
            disabled={isStreaming || connectionStatus !== 'connected'}
          >
            {isStreaming ? 'Streaming...' : 'Ask'}
          </button>
        </div>
      </form>
      
      {error && (
        <div className="error-message">
          <strong>Error:</strong> {error}
        </div>
      )}
      
      {statusMessage && (
        <div className="status-message">
          {statusMessage}
        </div>
      )}
      
      {(response || statusMessage) && (
        <div className="response-container">
          <h3>Response</h3>
          <div className={`response-text ${isStreaming ? 'streaming' : ''}`}>
            {response || statusMessage}
          </div>
        </div>
      )}
      
      {citations.length > 0 && (
        <div className="citations-container">
          <h4>Sources</h4>
          {citations.map((citation, index) => (
            <div key={index} className="citation-item">
              <div className="citation-source">
                [{citation.index}] {citation.source}
              </div>
              <div className="citation-preview">
                {citation.text_preview}
              </div>
              <div className="citation-score">
                Relevance: {(citation.relevance_score * 100).toFixed(1)}%
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default QueryComponent;
