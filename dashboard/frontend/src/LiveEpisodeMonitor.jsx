import React, { useState, useEffect, useRef } from 'react';

const LiveEpisodeMonitor = ({ episodeId, isActive }) => {
  const [transcript, setTranscript] = useState([]);
  const [status, setStatus] = useState('waiting');
  const [currentSpeaker, setCurrentSpeaker] = useState('');
  const wsRef = useRef(null);
  const transcriptEndRef = useRef(null);

  useEffect(() => {
    if (isActive && episodeId) {
      connectWebSocket();
    }

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [episodeId, isActive]);

  const connectWebSocket = () => {
    const wsUrl = `ws://localhost:8000/ws/episode/${episodeId}`;
    wsRef.current = new WebSocket(wsUrl);

    wsRef.current.onopen = () => {
      console.log('WebSocket connected for live monitoring');
      setStatus('connected');
    };

    wsRef.current.onmessage = (event) => {
      const data = JSON.parse(event.data);

      if (data.type === 'transcript_update') {
        setTranscript(prev => [...prev, data.line]);
        setCurrentSpeaker(data.speaker);
        setStatus('generating');
      } else if (data.type === 'episode_complete') {
        setStatus('completed');
      } else if (data.type === 'episode_error') {
        setStatus('error');
      }
    };

    wsRef.current.onclose = () => {
      console.log('WebSocket disconnected');
      setStatus('disconnected');
    };

    wsRef.current.onerror = (error) => {
      console.error('WebSocket error:', error);
      setStatus('error');
    };
  };

  useEffect(() => {
    if (transcriptEndRef.current) {
      transcriptEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [transcript]);

  const getStatusColor = () => {
    switch (status) {
      case 'connected': return 'text-green-400';
      case 'generating': return 'text-blue-400 animate-pulse';
      case 'completed': return 'text-green-400';
      case 'error': return 'text-red-400';
      case 'disconnected': return 'text-yellow-400';
      default: return 'text-gray-400';
    }
  };

  const getStatusIcon = () => {
    switch (status) {
      case 'connected': return '🔗';
      case 'generating': return '🎙️';
      case 'completed': return '✅';
      case 'error': return '❌';
      case 'disconnected': return '🔌';
      default: return '⏳';
    }
  };

  if (!isActive) {
    return (
      <div className="bg-gray-900 border border-gray-700 rounded-lg p-6">
        <div className="text-center text-gray-400">
          <div className="text-4xl mb-4">📺</div>
          <h3 className="text-lg font-semibold mb-2">Live Episode Monitor</h3>
          <p>Start an episode to begin live monitoring</p>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-gray-900 border border-gray-700 rounded-lg overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-amber-600 to-amber-500 p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="text-2xl">📺</div>
            <div>
              <h3 className="text-white font-bold text-lg">LIVE EPISODE MONITOR</h3>
              <p className="text-amber-100 text-sm">Episode #{episodeId}</p>
            </div>
          </div>
          <div className={`flex items-center space-x-2 px-3 py-1 rounded-full bg-black bg-opacity-30 ${getStatusColor()}`}>
            <span className="text-lg">{getStatusIcon()}</span>
            <span className="text-sm font-medium uppercase tracking-wide">{status}</span>
          </div>
        </div>
      </div>

      {/* Transcript Display */}
      <div className="p-4">
        <div className="bg-black bg-opacity-50 rounded-lg p-4 h-96 overflow-y-auto">
          {transcript.length === 0 ? (
            <div className="text-center text-gray-500 py-8">
              <div className="text-3xl mb-4">🎭</div>
              <p>Waiting for episode generation to begin...</p>
            </div>
          ) : (
            <div className="space-y-3">
              {transcript.map((line, index) => (
                <div key={index} className="flex space-x-3">
                  <div className="flex-shrink-0">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold ${
                      line.speaker === 'Phil' ? 'bg-blue-600 text-white' : 'bg-green-600 text-white'
                    }`}>
                      {line.speaker === 'Phil' ? 'P' : 'J'}
                    </div>
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center space-x-2 mb-1">
                      <span className={`font-semibold ${
                        line.speaker === 'Phil' ? 'text-blue-400' : 'text-green-400'
                      }`}>
                        {line.speaker}
                      </span>
                      <span className="text-xs text-gray-500">
                        {new Date(line.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                    <p className="text-gray-300 leading-relaxed">{line.text}</p>
                  </div>
                </div>
              ))}
              <div ref={transcriptEndRef} />
            </div>
          )}
        </div>

        {/* Current Speaker Indicator */}
        {status === 'generating' && currentSpeaker && (
          <div className="mt-4 flex items-center justify-center space-x-2">
            <div className="animate-pulse text-amber-400">
              <div className="w-3 h-3 bg-current rounded-full"></div>
            </div>
            <span className="text-amber-400 font-medium">
              {currentSpeaker} is speaking...
            </span>
          </div>
        )}

        {/* Status Messages */}
        {status === 'completed' && (
          <div className="mt-4 text-center">
            <div className="inline-flex items-center space-x-2 bg-green-900 bg-opacity-50 text-green-400 px-4 py-2 rounded-lg">
              <span>✅</span>
              <span>Episode generation completed!</span>
            </div>
          </div>
        )}

        {status === 'error' && (
          <div className="mt-4 text-center">
            <div className="inline-flex items-center space-x-2 bg-red-900 bg-opacity-50 text-red-400 px-4 py-2 rounded-lg">
              <span>❌</span>
              <span>An error occurred during generation</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default LiveEpisodeMonitor;