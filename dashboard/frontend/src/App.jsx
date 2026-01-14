import React, { useState, useEffect } from 'react';
import { Terminal, Radio, Save, AlertTriangle, Activity, Database, Play, Settings } from 'lucide-react';
import LiveEpisodeMonitor from './LiveEpisodeMonitor';

const DandyMasterControl = () => {
  const [status, setStatus] = useState('IDLE'); // IDLE, PRODUCING, SUCCESS, ERROR
  const [stats, setStats] = useState(null);
  const [currentJob, setCurrentJob] = useState(null);
  const [health, setHealth] = useState(null);
  const [security, setSecurity] = useState(null);
  const [formData, setFormData] = useState({
    episode_id: '',
    topic: '',
    key_points: [''],
    intensity: 'medium',
    target_duration: 1800
  });

  // Fetch system stats on load
  useEffect(() => {
    fetchStats();
    fetchHealth();
    fetchSecurity();

    // Set up polling for job status
    const interval = setInterval(() => {
      if (currentJob) {
        fetchJobStatus(currentJob.job_id);
      }
      fetchStats();
    }, 2000);

    return () => clearInterval(interval);
  }, [currentJob]);

  const fetchStats = async () => {
    try {
      const response = await fetch('http://localhost:8000/stats');
      const data = await response.json();
      setStats(data);
    } catch (error) {
      console.error('Failed to fetch stats:', error);
    }
  };

  const fetchHealth = async () => {
    try {
      const response = await fetch('http://localhost:8000/health');
      const data = await response.json();
      setHealth(data);
    } catch (error) {
      console.error('Failed to fetch health:', error);
    }
  };

  const fetchSecurity = async () => {
    try {
      const response = await fetch('http://localhost:8000/security');
      const data = await response.json();
      setSecurity(data);
    } catch (error) {
      console.error('Failed to fetch security:', error);
    }
  };

  const fetchJobStatus = async (jobId) => {
    try {
      const response = await fetch(`http://localhost:8000/jobs/${jobId}`);
      const data = await response.json();

      if (data.status === 'completed') {
        setStatus('SUCCESS');
        setCurrentJob(null);
      } else if (data.status === 'failed') {
        setStatus('ERROR');
        setCurrentJob(null);
      }
    } catch (error) {
      console.error('Failed to fetch job status:', error);
    }
  };

  const runProduction = async () => {
    if (!formData.topic || !formData.episode_id) {
      alert('Please fill in topic and episode ID');
      return;
    }

    setStatus('PRODUCING');

    try {
      const response = await fetch('http://localhost:8000/produce', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...formData,
          key_points: formData.key_points.filter(kp => kp.trim() !== '')
        })
      });

      const data = await response.json();
      setCurrentJob(data);
    } catch (error) {
      console.error('Failed to start production:', error);
      setStatus('ERROR');
    }
  };

  const addKeyPoint = () => {
    setFormData(prev => ({
      ...prev,
      key_points: [...prev.key_points, '']
    }));
  };

  const updateKeyPoint = (index, value) => {
    setFormData(prev => ({
      ...prev,
      key_points: prev.key_points.map((kp, i) => i === index ? value : kp)
    }));
  };

  const removeKeyPoint = (index) => {
    setFormData(prev => ({
      ...prev,
      key_points: prev.key_points.filter((_, i) => i !== index)
    }));
  };

  return (
    <div className="flex flex-col h-screen bg-broadcast-950 text-white font-mono">
      {/* Top Navigation Bar */}
      <nav className="h-16 border-b border-broadcast-800 flex items-center px-8 justify-between bg-broadcast-900/50 backdrop-blur-sm">
        <div className="flex items-center gap-3">
          <div className={`w-3 h-3 rounded-full animate-pulse-slow ${
            status === 'PRODUCING' ? 'bg-amber-500' :
            status === 'SUCCESS' ? 'bg-green-500' :
            status === 'ERROR' ? 'bg-red-500' : 'bg-slate-500'
          }`} />
          <span className="font-bold tracking-widest text-xl text-amber-500">DANDY_OS v1.0</span>
          <span className="text-xs text-slate-500 uppercase">Master Control</span>
        </div>
        <div className="flex gap-6 text-xs">
          <span className="text-slate-500">CPU: <span className="text-green-500">24%</span></span>
          <span className="text-slate-500">SKG_SYNC: <span className="text-green-500">ACTIVE</span></span>
          <span className="text-slate-500">STATUS: <span className={`${
            status === 'PRODUCING' ? 'text-amber-500' :
            status === 'SUCCESS' ? 'text-green-500' :
            status === 'ERROR' ? 'text-red-500' : 'text-slate-500'
          }`}>{status}</span></span>
        </div>
      </nav>

      <main className="flex-1 overflow-hidden grid grid-cols-12 gap-0">
        {/* Left Column: Control Panel */}
        <div className="col-span-4 border-r border-broadcast-800 p-8 overflow-y-auto">
          <h2 className="text-amber-500 font-mono text-sm mb-6 flex items-center gap-2 uppercase tracking-widest">
            <Radio size={16}/> Episode Configuration
          </h2>

          <div className="space-y-6">
            {/* Episode ID */}
            <div>
              <label className="text-xs uppercase text-slate-500 font-bold mb-2 block">Episode ID</label>
              <input
                className="w-full bg-black border border-broadcast-800 p-3 rounded font-mono text-amber-500 focus:border-amber-500 outline-none placeholder-slate-600"
                placeholder="ep_001_ai_ethics"
                value={formData.episode_id}
                onChange={(e) => setFormData(prev => ({...prev, episode_id: e.target.value}))}
              />
            </div>

            {/* Topic */}
            <div>
              <label className="text-xs uppercase text-slate-500 font-bold mb-2 block">Topic Identifier</label>
              <input
                className="w-full bg-black border border-broadcast-800 p-3 rounded font-mono text-amber-500 focus:border-amber-500 outline-none placeholder-slate-600"
                placeholder="ai_ethics_debate"
                value={formData.topic}
                onChange={(e) => setFormData(prev => ({...prev, topic: e.target.value}))}
              />
            </div>

            {/* Key Points */}
            <div>
              <label className="text-xs uppercase text-slate-500 font-bold mb-2 block">Key Points</label>
              <div className="space-y-2">
                {formData.key_points.map((kp, index) => (
                  <div key={index} className="flex gap-2">
                    <input
                      className="flex-1 bg-black border border-broadcast-800 p-2 rounded font-mono text-sm text-slate-300 focus:border-amber-500 outline-none placeholder-slate-600"
                      placeholder={`Point ${index + 1}`}
                      value={kp}
                      onChange={(e) => updateKeyPoint(index, e.target.value)}
                    />
                    {formData.key_points.length > 1 && (
                      <button
                        onClick={() => removeKeyPoint(index)}
                        className="px-2 py-1 text-red-500 hover:text-red-400 text-sm"
                      >
                        ×
                      </button>
                    )}
                  </div>
                ))}
                <button
                  onClick={addKeyPoint}
                  className="text-xs text-amber-500 hover:text-amber-400 mt-2"
                >
                  + Add Key Point
                </button>
              </div>
            </div>

            {/* Intensity */}
            <div>
              <label className="text-xs uppercase text-slate-500 font-bold mb-2 block">Banter Intensity</label>
              <select
                className="w-full bg-black border border-broadcast-800 p-3 rounded font-mono text-amber-500 focus:border-amber-500 outline-none"
                value={formData.intensity}
                onChange={(e) => setFormData(prev => ({...prev, intensity: e.target.value}))}
              >
                <option value="low">Low (Chill)</option>
                <option value="medium">Medium (Banter)</option>
                <option value="high">High (Heated)</option>
              </select>
            </div>

            {/* Duration */}
            <div>
              <label className="text-xs uppercase text-slate-500 font-bold mb-2 block">Target Duration (seconds)</label>
              <input
                type="number"
                className="w-full bg-black border border-broadcast-800 p-3 rounded font-mono text-amber-500 focus:border-amber-500 outline-none"
                value={formData.target_duration}
                onChange={(e) => setFormData(prev => ({...prev, target_duration: parseInt(e.target.value) || 1800}))}
                min="300"
                max="3600"
              />
            </div>

            {/* Production Button */}
            <button
              onClick={runProduction}
              disabled={status === 'PRODUCING'}
              className={`w-full py-4 rounded font-bold transition-all flex items-center justify-center gap-2 ${
                status === 'PRODUCING'
                  ? 'bg-slate-800 text-slate-500 cursor-not-allowed'
                  : 'bg-amber-600 hover:bg-amber-500 text-black shadow-lg shadow-amber-900/20'
              }`}
            >
              {status === 'PRODUCING' ? (
                <>
                  <Activity className="animate-spin" size={18} />
                  PRODUCTION IN PROGRESS...
                </>
              ) : (
                <>
                  <Play fill="currentColor" size={18} />
                  GENERATE EPISODE
                </>
              )}
            </button>

            {/* Progress Bar */}
            {currentJob && status === 'PRODUCING' && (
              <div className="mt-4">
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-amber-500 h-full transition-all duration-300"
                    style={{ width: `${(currentJob.progress || 0) * 100}%` }}
                  />
                </div>
                <p className="text-xs text-slate-500 mt-1 text-center">
                  {Math.round((currentJob.progress || 0) * 100)}% Complete
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Live Feed & Analytics */}
        <div className="col-span-8 bg-black/40 p-0 flex flex-col">
          {/* Audio Visualizer Mock */}
          <div className="h-48 border-b border-broadcast-800 bg-broadcast-900/20 flex items-center justify-center relative overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-r from-transparent via-amber-500/10 to-transparent animate-pulse" />
            <div className="text-center">
              <div className="flex justify-center gap-1 mb-4">
                {[...Array(20)].map((_, i) => (
                  <div
                    key={i}
                    className="w-1 bg-amber-500 animate-pulse"
                    style={{
                      height: `${Math.random() * 40 + 10}px`,
                      animationDelay: `${i * 0.1}s`
                    }}
                  />
                ))}
              </div>
              <p className="text-xs text-slate-500 uppercase tracking-widest">Audio Waveform Visualizer</p>
            </div>
          </div>

          <div className="flex-1 p-8 overflow-y-auto">
            {/* System Status */}
            <div className="grid grid-cols-3 gap-4 mb-8">
              <div className="bg-broadcast-900 p-4 rounded-lg border border-broadcast-800">
                <div className="flex items-center gap-2 mb-2">
                  <Database size={16} className="text-amber-500" />
                  <span className="text-xs uppercase text-slate-500">SKG Status</span>
                </div>
                <p className="text-green-400 font-mono text-sm">
                  {stats?.phil_skg_state?.current_mood || 'Optimistic'} / {stats?.jim_skg_state?.patience_level || 'Moderate'}
                </p>
              </div>

              <div className="bg-broadcast-900 p-4 rounded-lg border border-broadcast-800">
                <div className="flex items-center gap-2 mb-2">
                  <Activity size={16} className="text-amber-500" />
                  <span className="text-xs uppercase text-slate-500">Episodes</span>
                </div>
                <p className="text-amber-400 font-mono text-sm">
                  {stats?.episodes_created || 0} Created
                </p>
              </div>

              <div className="bg-broadcast-900 p-4 rounded-lg border border-broadcast-800">
                <div className="flex items-center gap-2 mb-2">
                  <AlertTriangle size={16} className={health?.overall_status === 'healthy' ? 'text-green-500' : 'text-red-500'} />
                  <span className="text-xs uppercase text-slate-500">System Health</span>
                </div>
                <p className={`font-mono text-sm ${health?.overall_status === 'healthy' ? 'text-green-400' : 'text-red-400'}`}>
                  {health?.overall_status?.toUpperCase() || 'UNKNOWN'}
                </p>
              </div>
            </div>

            {/* Live Episode Monitor */}
            <LiveEpisodeMonitor
              episodeId={formData.episode_id}
              isActive={status === 'PRODUCING'}
            />

            {/* Security Status */}
            {security && (
              <div className="mt-6 p-4 rounded-lg border border-broadcast-800 bg-broadcast-900/50">
                <div className="flex items-center gap-2 mb-2">
                  <Settings size={16} className={security.status === 'completed' ? 'text-green-500' : 'text-red-500'} />
                  <span className="text-xs uppercase text-slate-500">Security Audit</span>
                </div>
                <p className={`text-sm ${security.status === 'completed' ? 'text-green-400' : 'text-red-400'}`}>
                  {security.status === 'completed' ? 'All files verified' : 'Security check failed'}
                </p>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
};

export default DandyMasterControl;