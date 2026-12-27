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

  try {
    const response = await fetch('/api/instansi/replay/', {
      credentials: 'same-origin',
      cache: 'no-store',
      signal: controller.signal
    });

    if (!response.ok) return;

    const data = await response.json();

    if (!data.ok || !data.kamera) return;

    store = {
      kamera: data.kamera,
      receivedAt: performance.now()
    };

    listeners.forEach(fn => fn());
  } catch {
    // Snapshot tetap tersedia sebagai fallback.
  } finally {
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
    <div className={`delta-replay${ready ? ' is-playing' : ''}`}>
      <video
        ref={video}
        src={src}
        muted
        playsInline
        preload="auto"
        disablePictureInPicture
        aria-label={`Replay ${cameraId}`}
        onError={() => setReady(false)}
      />
      {ready && (
        <span className="delta-replay-label">
          {cameraId.toUpperCase()} · Replay sinkron
        </span>
      )}
    </div>
  );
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

  if (!src || replay?.status !== 'tersedia') {
    return null;
  }

  return (
    <Player
      key={src}
      src={src}
      cameraId={cameraId}
    />
  );
}
