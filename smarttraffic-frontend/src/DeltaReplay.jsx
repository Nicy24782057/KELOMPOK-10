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
    // If synchronization is unavailable, use the existing recorded MP4 instead.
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

function Player({ cameraId, src }) {
  const video = useRef(null);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    let loopKey = '';
    let lastSeek = -Infinity;
    let lastPlay = -Infinity;
    let playing = false;

    function sync() {
      const el = video.current;
      if (!el || !active) return;

      const replay = store.kamera[cameraId];
      const p = replay?.playhead;

      const age = p
        ? p.age_ms + performance.now() - store.receivedAt
        : Infinity;

      if (
        replay?.status !== 'tersedia' ||
        !Number.isFinite(age) ||
        age > 2500 ||
        el.error
      ) {
        el.pause();
        setReady(false);
        loopKey = '';
        return;
      }

      if (
        el.readyState < 1 ||
        !Number.isFinite(el.duration) ||
        el.duration <= 0 ||
        el.seeking
      ) return;

      const target = Math.max(
        0,
        Math.min(
          el.duration - 0.05,
          (p.offset_ms + Math.max(0, age)) / 1000
        )
      );

      const key = `${replay.run_id}/${p.loop}`;
      const diff = target - el.currentTime;
      const now = performance.now();

      if (
        key !== loopKey ||
        (Math.abs(diff) > 1.2 && now - lastSeek > 1000)
      ) {
        loopKey = key;
        lastSeek = now;
        el.currentTime = target;
        el.playbackRate = 1;
        return;
      }

      // Koreksi halus agar video tidak sering melompat.
      el.playbackRate =
        Math.abs(diff) < 0.25
          ? 1
          : diff > 0 ? 1.05 : 0.95;

      if (
        el.paused &&
        !el.ended &&
        !playing &&
        now - lastPlay > 1500
      ) {
        playing = true;
        lastPlay = now;

        el.play()
          .catch(() => {
            if (active) setReady(false);
          })
          .finally(() => {
            playing = false;
          });
      }

      setReady(!el.paused && el.readyState >= 2);
    }

    const interval = setInterval(sync, 250);
    sync();

    return () => {
      active = false;
      clearInterval(interval);
      video.current?.pause();
    };
  }, [cameraId, src]);

  return (
    <div className={`delta-replay${ready || failed ? ' is-playing' : ''}`}>
      <video
        ref={video}
        src={src}
        muted
        playsInline
        preload="auto"
        disablePictureInPicture
        aria-label={`Replay ${cameraId}`}
        onError={() => { setReady(false); setFailed(true); }}
      />
      {failed && <div className="delta-recording-status" role="status">Rekaman CCTV tidak dapat diputar.</div>}
      {ready && (
        <span className="delta-replay-label">
          {cameraId.toUpperCase()} · Replay sinkron
        </span>
      )}
    </div>
  );
}

function recordingFromCatalog(items, cameraId) {
  const base = `/api/instansi/rekaman/${cameraId}/`;
  const candidates = (Array.isArray(items) ? items : []).flatMap(item => {
    if (item?.camera_id !== cameraId || typeof item.nama !== 'string' ||
        !/^[A-Za-z0-9][A-Za-z0-9._-]*\.mp4$/i.test(item.nama) ||
        typeof item.url !== 'string') return [];
    try {
      const url = new URL(item.url, window.location.origin);
      if (url.origin !== window.location.origin ||
          url.pathname !== base + encodeURIComponent(item.nama)) return [];
      return [{ name:item.nama, src:url.pathname + url.search,
        modified:Date.parse(item.diubah) || 0 }];
    } catch {
      return [];
    }
  });
  return candidates.find(item => item.name === `${cameraId}.mp4`) ??
    candidates.sort((a,b) => b.modified - a.modified)[0] ?? null;
}

function RecordingFallback({ cameraId }) {
  const [media, setMedia] = useState({ status:'loading', src:null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    let active = true;
    async function load() {
      try {
        const response = await fetch('/api/instansi/rekaman/', {
          credentials:'same-origin', cache:'no-store', signal:controller.signal
        });
        if (!response.ok) throw new Error('Rekaman belum tersedia');
        const data = await response.json();
        const item = data.ok ? recordingFromCatalog(data.rekaman, cameraId) : null;
        if (active) setMedia(item ? {status:'ready',src:item.src} : {status:'missing',src:null});
      } catch {
        if (active) setMedia({status:'error',src:null});
      } finally {
        clearTimeout(timeout);
      }
    }
    load();
    return () => { active = false; clearTimeout(timeout); controller.abort(); };
  }, [cameraId, attempt]);

  const retry = () => {
    setMedia({status:'loading',src:null});
    setAttempt(n => n + 1);
  };
  return <div className="delta-replay is-playing delta-recording">
    {media.status === 'ready' ? <>
      <video key={media.src} src={media.src} autoPlay muted loop playsInline controls preload="metadata"
        aria-label={`Rekaman ${cameraId}`}
        onError={() => setMedia({status:'error',src:null})}/>
      <span className="delta-replay-label">{cameraId.toUpperCase()} · Rekaman (tidak sinkron)</span>
    </> : <div className="delta-recording-status" role="status">
      <span>{media.status === 'loading' ? 'Memuat rekaman CCTV…' : media.status === 'missing' ?
        'Rekaman CCTV belum tersedia.' : 'Rekaman CCTV tidak dapat diputar.'}</span>
      {media.status !== 'loading' && <button type="button" onClick={retry}>Coba lagi</button>}
    </div>}
  </div>;
}

export default function DeltaReplay({ phase }) {
  const data = useSyncExternalStore(
    subscribe,
    getSnapshot,
    getSnapshot
  );

  const cameraId = `cctv-${phase}`;
  const replay = data.kamera[cameraId];
  const src = validUrl(replay?.url, cameraId);

  // Prioritize the teammate's original synchronized replay whenever it is fresh.
  const age = replay?.playhead
    ? replay.playhead.age_ms + performance.now() - data.receivedAt
    : Infinity;
  if (!src || replay?.status !== 'tersedia' || !Number.isFinite(age) || age > 2500) {
    return <RecordingFallback key={cameraId} cameraId={cameraId}/>;
  }

  return (
    <Player
      key={src}
      src={src}
      cameraId={cameraId}
    />
  );
}
