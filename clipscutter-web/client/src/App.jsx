import React, { useState, useEffect, useRef } from 'react';
import ReactPlayer from 'react-player';
import { 
  Play, 
  Download, 
  Settings, 
  Layers, 
  Search, 
  Clock, 
  CheckCircle, 
  AlertCircle,
  FileVideo,
  Music,
  ChevronRight,
  ExternalLink
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const App = () => {
    const [url, setUrl] = useState('');
    const [loading, setLoading] = useState(false);
    const [videoInfo, setVideoInfo] = useState(null);
    const [startTime, setStartTime] = useState(0);
    const [endTime, setEndTime] = useState(60);
    const [quality, setQuality] = useState('1080');
    const [format, setFormat] = useState('mp4');
    const [processing, setProcessing] = useState(false);
    const [result, setResult] = useState(null);
    const [error, setError] = useState('');
    const playerRef = useRef(null);

    const fetchInfo = async () => {
        if (!url) return;
        setLoading(true);
        setError('');
        try {
            const resp = await fetch(`/api/info?url=${encodeURIComponent(url)}`);
            const data = await resp.json();
            if (data.error) throw new Error(data.error);
            setVideoInfo(data);
            setEndTime(Math.min(data.duration, 60)); // Default to 1min or max duration
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const handleProcess = async () => {
        setProcessing(true);
        setResult(null);
        setError('');
        try {
            const resp = await fetch('/api/process', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    url,
                    start: startTime,
                    end: endTime,
                    quality,
                    format
                })
            });
            const data = await resp.json();
            if (data.error) throw new Error(data.error);
            setResult(data);
        } catch (err) {
            setError(err.message);
        } finally {
            setProcessing(false);
        }
    };

    const formatTime = (seconds) => {
        const h = Math.floor(seconds / 3600);
        const m = Math.floor((seconds % 3600) / 60);
        const s = Math.floor(seconds % 60);
        return [h, m, s].map(v => v.toString().padStart(2, '0')).join(':');
    };

    return (
        <div className="container">
            <header className="hero">
                <motion.h1 
                    initial={{ opacity: 0, y: -20 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="title-gradient"
                >
                    ClipsCutter
                </motion.h1>
                <p style={{ color: 'var(--text-dim)', marginTop: '0.5rem' }}>Premium YouTube Extraction & Clipping</p>
            </header>

            <AnimatePresence mode="wait">
                {!videoInfo ? (
                    <motion.div 
                        key="search"
                        initial={{ opacity: 0, scale: 0.95 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.9 }}
                        className="glass-card"
                        style={{ margin: '2rem auto', maxWidth: '800px' }}
                    >
                        <div style={{ display: 'flex', gap: '1rem' }}>
                            <div style={{ flex: 1, position: 'relative' }}>
                                <Search style={{ position: 'absolute', left: '1.25rem', top: '1.2rem', color: 'var(--text-dim)' }} size={20} />
                                <input 
                                    className="input-glow" 
                                    style={{ paddingLeft: '3.5rem' }}
                                    placeholder="Paste YouTube video link here..." 
                                    value={url}
                                    onChange={(e) => setUrl(e.target.value)}
                                    onKeyDown={(e) => e.key === 'Enter' && fetchInfo()}
                                />
                            </div>
                            <button className="btn-primary" onClick={fetchInfo} disabled={loading || !url}>
                                {loading ? 'Loading...' : 'Go'}
                                <ChevronRight size={20} />
                            </button>
                        </div>
                        {error && <p style={{ color: 'var(--error)', marginTop: '1rem', textAlign: 'center' }}><AlertCircle size={16} inline /> {error}</p>}
                    </motion.div>
                ) : (
                    <motion.div 
                        key="editor"
                        initial={{ opacity: 0, y: 50 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="grid-cols"
                    >
                        {/* Player Column */}
                        <div className="glass-card">
                            <div className="player-wrapper">
                                <ReactPlayer 
                                    ref={playerRef}
                                    url={url} 
                                    width="100%" 
                                    height="100%" 
                                    controls 
                                    playing={false}
                                />
                            </div>
                            <div style={{ marginTop: '1.5rem' }}>
                                <h2 style={{ fontSize: '1.25rem', marginBottom: '0.5rem' }}>{videoInfo.title}</h2>
                                <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
                                    <span className="badge"><Clock size={12} /> {formatTime(videoInfo.duration)}</span>
                                    <span className="badge">YouTube</span>
                                </div>
                            </div>
                        </div>

                        {/* Controls Column */}
                        <div className="glass-card">
                            <div style={{ marginBottom: '2rem' }}>
                                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
                                    <Layers size={18} /> Smart Range Input
                                </h3>
                                <div>
                                    <label style={{ fontSize: '0.8rem', color: 'var(--text-dim)' }}>Paste range (e.g., 00:01:20 - 00:02:45)</label>
                                    <input 
                                        type="text" 
                                        className="input-glow" 
                                        defaultValue={`${formatTime(startTime)} - ${formatTime(endTime)}`}
                                        placeholder="00:00:00 - 00:01:00"
                                        onBlur={(e) => {
                                            const val = e.target.value;
                                            const parts = val.split(/[ -]+/).filter(p => p.includes(':'));
                                            if (parts.length >= 2) {
                                                const parseTimestamp = (ts) => {
                                                    const p = ts.split(':').map(Number);
                                                    if (p.length === 3) return p[0] * 3600 + p[1] * 60 + p[2];
                                                    if (p.length === 2) return p[0] * 60 + p[1];
                                                    return 0;
                                                };
                                                setStartTime(parseTimestamp(parts[0]));
                                                setEndTime(parseTimestamp(parts[1]));
                                            }
                                        }}
                                    />
                                </div>
                                <div style={{ marginTop: '0.5rem', fontSize: '0.9rem', color: 'var(--accent)', display: 'flex', justifyContent: 'space-between' }}>
                                    <span>Start: {formatTime(startTime)}</span>
                                    <span>End: {formatTime(endTime)}</span>
                                    <span>Duration: {formatTime(endTime - startTime)}</span>
                                </div>
                            </div>

                            <div style={{ marginBottom: '2rem' }}>
                                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
                                    <Settings size={18} /> Export Settings
                                </h3>
                                <div className="settings-grid">
                                    <select className="input-glow" value={format} onChange={(e) => setFormat(e.target.value)}>
                                        <option value="mp4">MP4 Video</option>
                                        <option value="mp3">MP3 Audio</option>
                                    </select>
                                    <select className="input-glow" value={quality} onChange={(e) => setQuality(e.target.value)} disabled={format === 'mp3'}>
                                        <option value="2160">2160p (4K)</option>
                                        <option value="1440">1440p (2K)</option>
                                        <option value="1080">1080p (HD)</option>
                                        <option value="720">720p</option>
                                        <option value="480">480p</option>
                                    </select>
                                </div>
                            </div>

                            <button 
                                className="btn-primary" 
                                style={{ width: '100%', justifyContent: 'center', padding: '1.2rem' }}
                                onClick={handleProcess}
                                disabled={processing}
                            >
                                {processing ? (
                                    <>Processing Magic... <motion.span animate={{ rotate: 360 }} transition={{ repeat: Infinity, ease: 'linear' }}>⚙️</motion.span></>
                                ) : (
                                    <><Play size={20} /> Create Clip</>
                                )}
                            </button>

                            {result && (
                                <motion.div 
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    style={{ marginTop: '1.5rem', padding: '1rem', background: 'rgba(34, 197, 94, 0.1)', border: '1px solid var(--success)', borderRadius: '1rem' }}
                                >
                                    <p style={{ color: 'var(--success)', display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 600 }}>
                                        <CheckCircle size={18} /> Ready for Download!
                                    </p>
                                    <a 
                                        href={result.downloadUrl} 
                                        className="btn-primary" 
                                        style={{ marginTop: '1rem', width: '100%', justifyContent: 'center' }}
                                        download
                                    >
                                        <Download size={18} /> {format === 'mp3' ? 'Download MP3' : 'Download Video'}
                                    </a>
                                </motion.div>
                            )}

                            {error && <p style={{ color: 'var(--error)', marginTop: '1rem' }}><AlertCircle size={16} inline /> {error}</p>}
                            
                            <button 
                                onClick={() => setVideoInfo(null)}
                                style={{ marginTop: '1rem', background: 'none', border: 'none', color: 'var(--text-dim)', cursor: 'pointer', fontSize: '0.9rem' }}
                            >
                                ← New Extraction
                            </button>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
};

export default App;
