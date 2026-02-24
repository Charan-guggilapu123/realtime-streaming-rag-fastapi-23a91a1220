import React, { useState, useEffect } from 'react';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function Stats() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  useEffect(() => {
    fetchStats();
    
    // Refresh stats every 10 seconds
    const interval = setInterval(fetchStats, 10000);
    
    return () => clearInterval(interval);
  }, []);
  
  const fetchStats = async () => {
    try {
      const response = await fetch(`${API_URL}/stats`);
      
      if (!response.ok) {
        throw new Error('Failed to fetch stats');
      }
      
      const data = await response.json();
      setStats(data);
      setError(null);
    } catch (err) {
      console.error('Error fetching stats:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };
  
  if (loading) {
    return (
      <div className="stats-container">
        <h2>System Statistics</h2>
        <div className="loading">Loading statistics...</div>
      </div>
    );
  }
  
  if (error) {
    return (
      <div className="stats-container">
        <h2>System Statistics</h2>
        <div className="error-message">Failed to load statistics: {error}</div>
      </div>
    );
  }
  
  return (
    <div className="stats-container">
      <h2>System Statistics</h2>
      
      <div className="stats-grid">
        <div className="stat-item">
          <span className="stat-value">{stats?.total_documents || 0}</span>
          <span className="stat-label">Documents</span>
        </div>
        
        <div className="stat-item">
          <span className="stat-value">{stats?.llm_model?.split('-')[0].toUpperCase() || 'GPT'}</span>
          <span className="stat-label">LLM Model</span>
        </div>
        
        <div className="stat-item">
          <span className="stat-value">ADA</span>
          <span className="stat-label">Embeddings</span>
        </div>
      </div>
      
      <div style={{ marginTop: '20px', fontSize: '0.85rem', color: '#666', textAlign: 'center' }}>
        <p>Statistics refresh automatically every 10 seconds</p>
      </div>
    </div>
  );
}

export default Stats;
