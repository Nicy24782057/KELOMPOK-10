import {
  useEffect,
  useRef,
  useState,
  useSyncExternalStore
} from 'react';

import './DeltaReplay.css';

let store = { kamera: {}, receivedAt: 0 };
let timer = null;
let pending = null;

const listeners = new Set();

async function pollReplay() {
  if (pending || document.hidden) return;

  const controller = new AbortController();
  pending = controller;

  const timeout = setTimeout(
    () => controller.abort(), 2500
  );

  let received = false;
  try {
    const response = await fetch('/api/instansi/replay/', {
      credentials: 'same-origin',
      cache: 'no-store',
      signal: controller.signal
    });

    if (!response.ok) return;

    const data = await response.json();

    if (!data.ok || !data.kamera) return;
    received = true;

    store = {
      kamera: data.kamera,
      receivedAt: performance.now()
    };

    listeners.forEach(fn => fn());
  } catch {
    // Keep the last frame; a stale playhead must not drive playback.
  } finally {
    if (!received && performance.now() - store.receivedAt > 2500 && Object.keys(store.kamera).length) {
      store = { kamera: {}, receivedAt: 0 };
      listeners.forEach(fn => fn());
    }
    clearTimeout(timeout);
    pending = null;
  }
}

function subscribe(fn) {
  listeners.add(fn);

  if (!timer) {
    pollReplay();
    timer = setInterval(pollReplay, 750);
  }

  return () => {
    listeners.delete(fn);

    if (!listeners.size) {
      clearInterval(timer);
      timer = null;
      pending?.abort();
    }
  };
}

function getSnapshot() {
  return store;
}

function validUrl(raw, cameraId) {
  if (!raw) return null;

  try {
    const url = new URL(raw, window.location.origin);

    const expected =
      `/api/instansi/rekaman/${cameraId}/${cameraId}.mp4`;

    if (
      url.origin !== window.location.origin ||
      url.pathname !== expected
    ) return null;

    return url.pathname + url.search;
  } catch {
    return null;
  }
}

// Follow the backend freshness limit; do not extrapolate indefinitely.
const SYNC_MAX_AGE = 2500;
const SEEK_COOLDOWN = 2000;
const mediaPath = src => src?.split('?')[0];

function freshReplay(data, cameraId, now = performance.now()) {
  const replay = data.kamera[cameraId];
  const src = validUrl(replay?.url, cameraId);
  const p = replay?.playhead;
  if (!src || replay?.status !== 'tersedia' ||
      !Number.isFinite(p?.age_ms) || !Number.isFinite(p?.offset_ms) ||
      p.offset_ms < 0 || p.age_ms < 0 ||
      !replay.run_id ||
      (!replay.recording_id && replay.recording_name !== `${cameraId}.mp4`) ||
      (replay.recording_name && replay.recording_name !== `${cameraId}.mp4`) ||
      !Number.isInteger(p.loop) || p.loop < 0) return null;
  const age = p.age_ms + Math.max(0, now - data.receivedAt);
  if (!Number.isFinite(age) || age < 0 || age > SYNC_MAX_AGE) return null;
  // The deployed API can expose recording_name and run_id without a hash.
  // A new run must reload the canonical recording if its content identity
  // cannot otherwise be verified.
  return { src, recordingId: replay.recording_id ?? `run:${replay.run_id}`,
    runId: replay.run_id, loop: p.loop, age, offset: p.offset_ms };
}

function mergeSource(previous, incoming) {
  const differentPath = previous && mediaPath(previous.src) !== mediaPath(incoming.src);
  const differentRecording = previous?.recordingId && incoming.recordingId &&
    previous.recordingId !== incoming.recordingId;
  if (!previous || differentPath || differentRecording) {
    // A different recording really does need a new media element. Transient
    // playhead changes, query-string changes and freshness changes do not.
    return { src: incoming.src, recordingId: incoming.recordingId ?? null,
      generation: previous ? previous.generation + 1 : 0 };
  }
  return !previous.recordingId && incoming.recordingId
    ? { ...previous, recordingId: incoming.recordingId } : previous;
}

function matchesSource(replay, source) {
  return Boolean(replay && mediaPath(replay.src) === mediaPath(source.src) &&
    (!replay.recordingId || !source.recordingId || source.recordingId === replay.recordingId));
}

// Compute a seek only when synchronization requires a substantial correction.
// A loop boundary is meaningful, but a temporarily missing playhead is not.
function alignmentFor(replay, duration, currentTime, loopKey, lastSeek, now) {
  if (!Number.isFinite(duration) || duration <= 0 ||
      !Number.isFinite(currentTime)) return null;
  const target = Math.max(0, Math.min(duration - 0.05,
    (replay.offset + replay.age) / 1000));
  const key = String(replay.runId) + '/' + String(replay.loop);
  const diff = target - currentTime;
  const drift = Math.abs(diff);
  const needsSeek = drift > 1.2 || (key !== loopKey && drift > 0.65);
  return { target, key, drift, needsSeek,
    seek: needsSeek && now - lastSeek >= SEEK_COOLDOWN,
    rate: drift < 0.25 ? 1 : diff > 0 ? 1.05 : 0.95 };
}

function StablePlayer({ cameraId, source }) {
  const video = useRef(null);
  const sourceRef = useRef(source);
  const syncRef = useRef(null);
  const [mode, setMode] = useState('waiting');
  const [hasFrame, setHasFrame] = useState(false);
  const [error, setError] = useState(false);
  const [slow, setSlow] = useState(false);
  const [blocked, setBlocked] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const blockedRef = useRef(false);

  useEffect(() => { sourceRef.current = source; }, [source]);

  useEffect(() => {
    let active = true;
    let loopKey = '';
    let lastSeek = -Infinity;
    let lastPlay = -Infinity;
    let playPending = false;
    let stallStartedAt = null;

    function sync(retry = false) {
      const el = video.current;
      if (!el || !active) return;
      const now = performance.now();
      const replay = freshReplay(store, cameraId, now);
      const canSync = !document.hidden && matchesSource(replay, sourceRef.current);
      const hold = () => {
        if (!el.paused) el.pause();
        el.playbackRate = 1;
      };

      // Keep the media element and the last frame instead of playing a
      // different timeline or reloading on every metadata interruption.
      if (!canSync) {
        hold();
        setMode('waiting');
        setSlow(false);
        stallStartedAt = null;
        return;
      }

      if (el.error) {
        hold();
        setError(true);
        setMode('aligning');
        return;
      }

      const alignment = el.readyState >= 1 && !el.seeking
        ? alignmentFor(replay, el.duration, el.currentTime, loopKey, lastSeek, now)
        : null;

      if (!alignment || alignment.needsSeek) {
        hold();
        setMode('aligning');
        if (alignment?.seek) {
          try {
            el.currentTime = alignment.target;
            lastSeek = now;
            loopKey = alignment.key;
          } catch {
            // The next fresh playhead will retry after metadata is ready.
          }
        }
      } else if (el.readyState < 2 || el.ended) {
        hold();
        setMode('aligning');
      } else {
        loopKey = alignment.key;
        el.playbackRate = alignment.rate;
        setHasFrame(true);
        setMode(el.paused ? 'aligning' : 'synced');

        // Start only once the correct recording and playhead are aligned.
        // The browser must not loop or autoplay independently.
        if (el.paused && !blockedRef.current && !playPending &&
            (retry || now - lastPlay >= 1500)) {
          lastPlay = now;
          playPending = true;
          Promise.resolve(el.play()).catch(reason => {
            if (active && reason?.name === 'NotAllowedError') {
              blockedRef.current = true;
              setBlocked(true);
            }
          }).finally(() => { playPending = false; });
        }
      }

      if (el.readyState >= 2 && !el.seeking && !el.ended) {
        stallStartedAt = null;
        setSlow(false);
      } else {
        if (stallStartedAt === null) stallStartedAt = now;
        if (now - stallStartedAt > 12000) setSlow(true);
      }
    }

    syncRef.current = sync;
    const interval = setInterval(sync, 250);
    const visibility = () => sync();
    document.addEventListener('visibilitychange', visibility);
    sync();
    return () => {
      active = false;
      syncRef.current = null;
      clearInterval(interval);
      document.removeEventListener('visibilitychange', visibility);
      video.current?.pause();
    };
  }, [cameraId, attempt]);

  const resume = () => {
    const el = video.current;
    if (!el || !matchesSource(freshReplay(store, cameraId), sourceRef.current)) return;
    blockedRef.current = false;
    setBlocked(false);
    setSlow(false);
    if (el.error || error || slow) {
      // Explicit recovery reloads only the same recording. Never seek to an
      // old saved position; wait for the authoritative playhead.
      el.pause();
      setError(false);
      setHasFrame(false);
      el.load();
      setAttempt(n => n + 1);
      return;
    }
    syncRef.current?.(true);
  };

  const label = mode === 'synced' ? 'Replay sinkron'
    : mode === 'aligning' ? 'Menyelaraskan replay' : 'Menunggu sinkronisasi';
  const statusText = mode === 'waiting'
    ? (!hasFrame ? 'Menunggu sinkronisasi dari backend…' : null)
    : error ? 'Rekaman CCTV tidak dapat dimuat.'
    : blocked ? 'Browser memblokir pemutaran otomatis.'
    : slow ? 'Rekaman belum selesai dimuat.'
    : !hasFrame ? 'Menyelaraskan rekaman CCTV…' : null;

  return <div className="delta-replay is-playing delta-stable-replay">
    <video ref={video} src={source.src} muted playsInline
      preload="auto" disablePictureInPicture disableRemotePlayback tabIndex={-1}
      aria-label={`Rekaman ${cameraId}`}
      onContextMenu={event => event.preventDefault()}
      onPlaying={() => syncRef.current?.()}
      onError={() => { setError(true); setMode('aligning'); }}/>
    {hasFrame && <span className="delta-replay-label">
      {cameraId.toUpperCase()} · {label}
    </span>}
    {statusText && <div className={`delta-recording-status${hasFrame ? ' delta-replay-retry' : ''}`} role="status">
      <span>{statusText}</span>
      {mode !== 'waiting' && (error || blocked || slow) && <button type="button" onClick={resume}>
        Coba lagi
      </button>}
    </div>}
  </div>;
}

function ReplaySession({ cameraId }) {
  const data = useSyncExternalStore(subscribe, getSnapshot, getSnapshot);
  const [source, setSource] = useState(() => {
    const replay = freshReplay(data, cameraId);
    return replay ? mergeSource(null, replay) : null;
  });

  useEffect(() => {
    const replay = freshReplay(data, cameraId);
    if (replay) setSource(previous => mergeSource(previous, replay));
  }, [data, cameraId]);

  if (source) {
    return <StablePlayer key={source.generation} cameraId={cameraId} source={source}/>;
  }
  return <div className="delta-replay is-playing delta-recording">
    <div className="delta-recording-status" role="status">
      <span>Menunggu sinkronisasi dari backend…</span>
    </div>
  </div>;
}

export default function DeltaReplay({ phase }) {
  const cameraId = `cctv-${phase}`;
  return <ReplaySession key={cameraId} cameraId={cameraId}/>;
}
