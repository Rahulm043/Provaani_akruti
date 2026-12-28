import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Play, Pause, Headphones, Loader2, RotateCw } from 'lucide-react';
import { formatDuration, API_BASE, getToken } from '../utils/api.js';

export default function RecordingPlayer({ publicToken, runId, defaultDuration }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isBuffering, setIsBuffering] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(defaultDuration || 0);
  const [isScrubbing, setIsScrubbing] = useState(false);
  const [srcError, setSrcError] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const audioRef = useRef(null);
  const retryTimerRef = useRef(null);

  const primarySrc = runId
    ? `${API_BASE}/voice-audio/recordings/${runId}.wav`
    : publicToken
    ? `${API_BASE}/api/v1/public/download/workflow/${publicToken}/recording`
    : null;

  const [activeSrc, setActiveSrc] = useState(null);

  useEffect(() => {
    if (retryTimerRef.current) clearTimeout(retryTimerRef.current);
    let cancelled = false;
    let blobUrl = null;
    setSrcError(false);
    setIsBuffering(false);
    setIsPlaying(false);
    setCurrentTime(0);
    setDuration(defaultDuration || 0);
    setRetryCount(0);

    if (runId) {
      setActiveSrc(null);
      setIsBuffering(true);
      const token = getToken();
      fetch(`${API_BASE}/voice-audio/recordings/${runId}.wav`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
        .then((res) => {
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          return res.blob();
        })
        .then((blob) => {
          if (cancelled) return;
          blobUrl = URL.createObjectURL(blob);
          setActiveSrc(blobUrl);
          setIsBuffering(false);
        })
        .catch(() => {
          if (cancelled) return;
          if (publicToken) {
            setActiveSrc(`${API_BASE}/api/v1/public/download/workflow/${publicToken}/recording`);
          } else {
            setSrcError(true);
          }
          setIsBuffering(false);
        });
    } else {
      setActiveSrc(primarySrc);
    }

    return () => {
      cancelled = true;
      if (retryTimerRef.current) clearTimeout(retryTimerRef.current);
      if (blobUrl) URL.revokeObjectURL(blobUrl);
    };
  }, [primarySrc, runId, publicToken, defaultDuration]);

  const handleManualRetry = useCallback(() => {
    setSrcError(false);
    setIsBuffering(true);
    setRetryCount((c) => c + 1);
    const audio = audioRef.current;
    if (audio && activeSrc) {
      const sep = activeSrc.includes('?') ? '&' : '?';
      audio.src = `${activeSrc.split('?')[0]}${sep}t=${Date.now()}`;
      audio.load();
      audio.play().then(() => {
        setIsPlaying(true);
        setIsBuffering(false);
      }).catch(() => {
        setIsBuffering(false);
      });
    }
  }, [activeSrc]);

  const handleAudioError = () => {
    setIsPlaying(false);
    setIsBuffering(false);

    if (publicToken && activeSrc && !activeSrc.includes('/public/download/')) {
      setActiveSrc(`${API_BASE}/api/v1/public/download/workflow/${publicToken}/recording`);
      return;
    }

    if (retryCount < 2) {
      const nextRetry = retryCount + 1;
      setRetryCount(nextRetry);
      retryTimerRef.current = setTimeout(() => {
        const audio = audioRef.current;
        if (audio && activeSrc) {
          const base = activeSrc.split('?')[0];
          audio.src = `${base}?r=${nextRetry}`;
          audio.load();
        }
      }, 1500);
      return;
    }

    setSrcError(true);
  };

  const handleTimeUpdate = () => {
    if (!isScrubbing && audioRef.current) {
      setCurrentTime(audioRef.current.currentTime);
    }
  };

  const handleLoadedMetadata = () => {
    if (audioRef.current && Number.isFinite(audioRef.current.duration) && audioRef.current.duration > 0) {
      setDuration(audioRef.current.duration);
    }
    setIsBuffering(false);
  };

  const handleEnded = () => {
    setIsPlaying(false);
    setIsBuffering(false);
    setCurrentTime(0);
  };

  const togglePlay = async () => {
    const audio = audioRef.current;
    if (!audio) return;

    if (isPlaying) {
      audio.pause();
      setIsPlaying(false);
      setIsBuffering(false);
      return;
    }

    try {
      if (audio.readyState === 0) {
        setIsBuffering(true);
        audio.load();
      }
      await audio.play();
      setIsPlaying(true);
      setIsBuffering(false);
    } catch (err) {
      setIsPlaying(false);
      setIsBuffering(false);
    }
  };

  const handleScrub = (e) => {
    const newTime = parseFloat(e.target.value);
    setCurrentTime(newTime);
    if (audioRef.current) {
      audioRef.current.currentTime = newTime;
    }
  };

  if (!activeSrc || srcError) {
    return (
      <div className="player-empty-state">
        <Headphones size={15} aria-hidden="true" className="player-empty-icon" />
        <span className="player-empty-text">Audio recording unavailable</span>
        {activeSrc && (
          <button
            type="button"
            className="inline-transcript-expand"
            onClick={handleManualRetry}
            style={{ marginLeft: 'auto' }}
          >
            <RotateCw size={12} aria-hidden="true" />
            <span>Retry</span>
          </button>
        )}
      </div>
    );
  }

  const effectiveDuration = duration || defaultDuration || 0;
  const progress = effectiveDuration > 0 ? Math.min(100, (currentTime / effectiveDuration) * 100) : 0;

  return (
    <div className="rp-bar">
      <audio
        ref={audioRef}
        src={activeSrc}
        preload="metadata"
        onTimeUpdate={handleTimeUpdate}
        onLoadedMetadata={handleLoadedMetadata}
        onLoadedData={() => setIsBuffering(false)}
        onCanPlay={() => setIsBuffering(false)}
        onPlaying={() => {
          setIsPlaying(true);
          setIsBuffering(false);
        }}
        onWaiting={() => {
          if (isPlaying) setIsBuffering(true);
        }}
        onPause={() => setIsPlaying(false)}
        onEnded={handleEnded}
        onError={handleAudioError}
      />

      <button
        className="rp-play"
        onClick={togglePlay}
        aria-label={isPlaying ? 'Pause audio' : 'Play audio'}
        type="button"
      >
        {isBuffering ? (
          <Loader2 size={14} className="spinner-loader" aria-hidden="true" />
        ) : isPlaying ? (
          <Pause size={14} aria-hidden="true" />
        ) : (
          <Play size={14} fill="currentColor" style={{ marginLeft: 1.5 }} aria-hidden="true" />
        )}
      </button>

      <input
        type="range"
        className="rp-range"
        min={0}
        max={effectiveDuration || 100}
        step={0.1}
        value={currentTime}
        style={{
          background: `linear-gradient(to right, rgba(255, 255, 255, 0.85) ${progress}%, rgba(255, 255, 255, 0.14) ${progress}%)`,
        }}
        onChange={handleScrub}
        onMouseDown={() => setIsScrubbing(true)}
        onMouseUp={() => setIsScrubbing(false)}
        onTouchStart={() => setIsScrubbing(true)}
        onTouchEnd={() => setIsScrubbing(false)}
        aria-label="Audio playback seeker"
      />

      <span className="rp-time" aria-live="off">
        {`${formatDuration(currentTime)} / ${formatDuration(effectiveDuration)}`}
      </span>
    </div>
  );
}
