import data from './simulation.json';

export const simulation = data;
// 70% playback: vehicles, signals, detection and CCTV share one clock.
export const PLAYBACK_SPEED = 0.7;
export const advanceTime = (time, delta) => (time + Math.min(delta, 1) * PLAYBACK_SPEED) % data.duration;
export const formatTime = (seconds) => String(Math.max(0, seconds)).padStart(2, '0');
export const density = (count) => count >= 3 ? 'Padat' : count === 2 ? 'Sedang' : count === 1 ? 'Rendah' : 'Kosong';

export function getTraffic(time) {
  const t = ((time % data.duration) + data.duration) % data.duration;
  const frame = Math.min(data.boxes.length - 1, Math.floor(t * data.fps + 1e-5));
  const phase = data.phases.find((item) => t >= item.begin && t < item.end) || data.phases[0];
  const state = t < phase.amber ? 'green' : t < phase.red ? 'yellow' : 'red';
  const until = state === 'green' ? phase.amber : state === 'yellow' ? phase.red : phase.end;
  const lanes = data.signals.map((signal, index) => ({
    ...signal,
    count: data.counts[frame][index],
    state: phase.b === signal.key ? state : 'red',
    seconds: phase.b === signal.key && state !== 'red' ? Math.ceil((until - t) / PLAYBACK_SPEED) : null,
  }));
  return { t, frame, phase, state, seconds: Math.ceil((until - t) / PLAYBACK_SPEED), lanes,
    total: lanes.reduce((sum,lane) => sum + lane.count, 0), active: lanes.find((lane) => lane.key === phase.b) };
}

export const initialTraffic = getTraffic(0);
