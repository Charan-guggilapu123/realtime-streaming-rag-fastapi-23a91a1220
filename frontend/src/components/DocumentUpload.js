import React, { useState } from 'react';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function DocumentUpload() {
  const [file, setFile] = useState(null);
  const [uploadStatus, setUploadStatus] = useState(null);
  const [uploadMessage, setUploadMessage] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [taskId, setTaskId] = useState(null);
  
  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      // Validate file type
      const allowedTypes = ['text/plain', 'application/pdf', 'text/markdown'];
      const allowedExtensions = ['.txt', '.pdf', '.md'];
      const fileExtension = selectedFile.name.substring(selectedFile.name.lastIndexOf('.')).toLowerCase();
      
      if (!allowedTypes.includes(selectedFile.type) && !allowedExtensions.includes(fileExtension)) {
        setUploadStatus('error');
        setUploadMessage('Invalid file type. Please upload .txt, .pdf, or .md files.');
        setFile(null);
        return;
      }
      
      // Validate file size (max 10MB)
      if (selectedFile.size > 10 * 1024 * 1024) {
        setUploadStatus('error');
        setUploadMessage('File too large. Maximum size is 10MB.');
        setFile(null);
        return;
      }
      
      setFile(selectedFile);
      setUploadStatus(null);
      setUploadMessage('');
    }
  };
  
  const handleUpload = async () => {
    if (!file) {
      setUploadStatus('error');
      setUploadMessage('Please select a file first');
      return;
    }
    
    setIsUploading(true);
    setUploadStatus('uploading');
    setUploadMessage(`Uploading ${file.name}...`);
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
      const response = await fetch(`${API_URL}/ingest`, {
        method: 'POST',
        body: formData,
      });
      
      if (!response.ok) {
        throw new Error(`Upload failed: ${response.statusText}`);
      }
      
      const data = await response.json();
      
      setUploadStatus('success');
      setUploadMessage(`Successfully uploaded ${file.name}. Processing in background...`);
      setTaskId(data.task_id);
      setFile(null);
      
      // Reset file input
      const fileInput = document.getElementById('file-input');
      if (fileInput) {
        fileInput.value = '';
      }
      
      // Poll for task status
      pollTaskStatus(data.task_id);
      
    } catch (error) {
      console.error('Upload error:', error);
      setUploadStatus('error');
      setUploadMessage(`Upload failed: ${error.message}`);
    } finally {
      setIsUploading(false);
    }
  };
  
  const pollTaskStatus = async (taskId, attempts = 0) => {
    if (attempts >= 30) {
      // Stop polling after 30 attempts (30 seconds)
      return;
    }
    
    try {
      const response = await fetch(`${API_URL}/ingest/status/${taskId}`);
      
      if (response.ok) {
        const data = await response.json();
        
        if (data.status === 'completed') {
          setUploadStatus('success');
          setUploadMessage(`Document processed successfully! ${data.details?.chunks_processed || 'Multiple'} chunks indexed.`);
          return;
        } else if (data.status === 'failed') {
          setUploadStatus('error');
          setUploadMessage(`Processing failed: ${data.details?.error || 'Unknown error'}`);
          return;
        }
        
        // Continue polling
        setTimeout(() => pollTaskStatus(taskId, attempts + 1), 1000);
      }
    } catch (error) {
      console.error('Error checking task status:', error);
    }
  };
  
  return (
    <div className="upload-container">
      <h2>Upload Documents</h2>
      
      <div className="file-input-wrapper">
        <input
          id="file-input"
          type="file"
          className="file-input"
          accept=".txt,.pdf,.md"
          onChange={handleFileChange}
          disabled={isUploading}
        />
      </div>
      
      {file && (
        <div style={{ marginBottom: '15px', color: '#666', fontSize: '0.9rem' }}>
          Selected: {file.name} ({(file.size / 1024).toFixed(2)} KB)
        </div>
      )}
      
      <button
        className="upload-button"
        onClick={handleUpload}
        disabled={!file || isUploading}
      >
        {isUploading ? 'Uploading...' : 'Upload Document'}
      </button>
      
      {uploadStatus && (
        <div className={`upload-status ${uploadStatus}`}>
          {uploadMessage}
        </div>
      )}
      
      <div style={{ marginTop: '20px', fontSize: '0.85rem', color: '#666' }}>
        <p><strong>Supported formats:</strong> .txt, .pdf, .md</p>
        <p><strong>Maximum size:</strong> 10 MB</p>
        <p>Documents are processed asynchronously and become searchable within seconds.</p>
      </div>
    </div>
  );
}

export default DocumentUpload;
