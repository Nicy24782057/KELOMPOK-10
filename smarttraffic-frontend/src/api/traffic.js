import { useEffect, useState } from 'react';
import { usePolling } from './usePolling.js';

const colors = ['#ed681f', '#d7a33f', '#4b9c7e'];
const densities = { rendah: 'low', sedang: 'medium', tinggi: 'high' };
const maxAge = 180000;

export function buildLanes(cameras, signal, now, { wallTime = Date.now(), instansi = false } = {}) {
  let running = signal?.data?.aktif;
  const remainingMs = running?.lampu_berlaku_ms ?? (running?.lamp_state === 'all_red' ? 0 : running?.berlaku_ms);
  const left = signal ? signal.started + (remainingMs ?? 0) - now : 0;
  if (!(left > 0)) running = null;

  return ['A', 'B', 'C'].map((phase, index) => {
    const camera = cameras?.data?.kamera?.find(item => item.phase === phase);
    const direction = typeof camera?.arah === 'string' ? camera.arah.trim() || null : null;
    const data = camera?.pengukuran;
    const summary = camera?.ringkasan;
    const measuredAt = Date.parse(data?.measured_at ?? summary?.waktu_pengukuran);
    const age = wallTime - measuredAt;
    const fresh = Number.isFinite(age) && age >= -10000 && age <= maxAge;
    const valid = data?.measurement_valid === true && data?.preview_only !== true;
    const category = valid ? data.plan?.category : summary?.kategori;
    const tracksLane = running?.phase === phase || running?.lamp_state === 'all_red';
    // A public response can omit the active phase when its camera has no publication permission.
    const state = !running || (!camera && !instansi) ? null : !tracksLane || running.lamp_state === 'all_red' ? 'red' :
      ({ green: 'green', yellow: 'yellow', pre_green: 'yellow' })[running.lamp_state] ?? null;
    const remainingSeconds = state && tracksLane ? Math.ceil(left / 1000) : null;
    const snapshot = camera?.snapshot;
    const snapshotFresh = snapshot?.status_sumber === 'aktif' &&
      performanceAge(cameras, now) / 1000 + (snapshot.umur_detik ?? 0) <= (snapshot.segar_detik ?? 120);
    return {
      id: phase.toLowerCase(), phase, name: direction ?? phase, direction, cameraId: phase,
      label: camera?.nama, color: colors[index], state, remainingSeconds,
      phaseDurationSeconds: state === 'green' ? running.applied_green_s : null,
      density: fresh ? densities[category] ?? null : null,
      shortQueue: valid && fresh && category === 'singkat',
      measurementStatus: Number.isFinite(measuredAt) && !fresh ? 'Pengukuran terlambat' :
        data?.measurement_valid === false || summary?.kondisi === 'pengukuran_gagal' ? 'Pengukuran gagal' : 'Belum ada data',
      count: valid && fresh ? data.vehicle_count : null,
      densityK: valid && fresh ? data.density_k : null,
      greenSeconds: valid && fresh ? data.plan?.green_s : null,
      actualGreen: state === 'green' ? running.applied_green_s : null,
      mode: running?.mode,
      cameraOnline: Boolean(snapshotFresh),
      cameraStatus: snapshot?.sumber_tersedia === false ? 'Sumber tidak tersedia' : snapshotFresh ? 'Snapshot segar' : snapshot?.tersedia ? 'Snapshot terlambat' : 'Belum ada snapshot',
      snapshot, measuredAt: Number.isFinite(measuredAt) ? measuredAt : null,
      frame: data?.preview_only ? null : data?.frame,
      measurementId: data?.preview_only ? null : data?.measurement_id,
      frameId: data?.preview_only ? null : data?.frame_id,
    };
  });
}

function performanceAge(result, now) {
  return Math.max(0, now - (result?.started ?? now));
}

export function useTraffic(scope, enabled = true, onDenied) {
  const cameras = usePolling(enabled ? scope + '/kamera/' : null, 12000, onDenied);
  const signal = usePolling(enabled ? scope + '/status-lampu/' : null, 2000, onDenied);
  const [now, setNow] = useState(() => performance.now());
  useEffect(() => {
    if (!enabled) return;
    const timer = setInterval(() => {
      if (!document.hidden) setNow(performance.now());
    }, 250);
    return () => clearInterval(timer);
  }, [enabled]);

  return {
    cameras, signal,
    lanes: buildLanes(cameras, signal, Math.max(now, cameras?.started ?? 0, signal?.started ?? 0), { instansi: scope === 'instansi' }),
  };
}

export function feedStatus(result) {
  if (!result) return 'Memuat data';
  if (!result.error) return null;
  if (!navigator.onLine) return 'Koneksi offline';
  if (result.error.status === 404) return 'API belum tersedia';
  return 'Sumber tidak terjangkau';
}
