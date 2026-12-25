import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { buildLanes } from '../src/api/traffic.js';

const now = 10000;
const wallTime = Date.UTC(2026, 11, 25);
const config = JSON.parse(readFileSync(new URL('../../configs/dashboard.json', import.meta.url), 'utf8'));
const camera = (phase, fields) => ({ ...config.kamera.find(item => item.phase === phase), ...fields });
const cameras = { started: now, data: { kamera: [
  camera('B', { ringkasan: { kategori: 'tinggi', waktu_pengukuran: new Date(wallTime - 181000).toISOString() } }),
  camera('C', { ringkasan: { kondisi: 'pengukuran_gagal' } }),
  camera('A', { pengukuran: { measurement_valid: true, vehicle_count: 0, measured_at: new Date(wallTime).toISOString(), plan: { green_s: 40, category: 'rendah' } } }),
]} };
const result = active => ({ started: now, data: { aktif: active } });

test('maps configured directions and uses ESP32 remaining time, including valid zero vehicles', () => {
  const signal = result({ phase: 'A', lamp_state: 'green', lampu_berlaku_ms: 6100, applied_green_s: 18 });
  const lanes = buildLanes(cameras, signal, now + 1100, { wallTime });
  assert.deepEqual(lanes.map(lane => [lane.phase, lane.name]), [
    ['A', 'Barat Daya'], ['B', 'Utara'], ['C', 'Timur'],
  ]);
  assert.deepEqual(buildLanes(cameras, signal, now + 1100, { wallTime, instansi: true }).map(lane => lane.name),
    lanes.map(lane => lane.name));
  const [southwest, north, east] = lanes;
  assert.equal(southwest.count, 0);
  assert.equal(southwest.greenSeconds, 40);
  assert.equal(southwest.phaseDurationSeconds, 18);
  assert.equal(southwest.remainingSeconds, 5);
  assert.equal(north.state, 'red');
  assert.equal(north.remainingSeconds, null);
  assert.equal(north.density, null);
  assert.equal(east.measurementStatus, 'Pengukuran gagal');
  assert.equal(buildLanes(cameras, signal, now + 6100, { wallTime })[0].state, null);
});

test('ends all-red on the physical timer and discards contradictory or missing telemetry', () => {
  const signal = result({ phase: 'A', lamp_state: 'all_red', lampu_berlaku_ms: 500, berlaku_ms: 3500 });
  assert.ok(buildLanes(cameras, signal, now, { wallTime }).every(lane => lane.state === 'red'));
  assert.ok(buildLanes(cameras, signal, now + 500, { wallTime }).every(lane => lane.state === null));
  assert.ok(buildLanes(cameras, null, now, { wallTime }).every(lane => lane.remainingSeconds === null));
});

test('falls back to configured phase codes and retains private telemetry without camera data', () => {
  const signal = result({ phase: 'B', lamp_state: 'pre_green', lampu_berlaku_ms: 2000 });
  const lanes = buildLanes(null, signal, now, { instansi: true, wallTime });
  assert.deepEqual(lanes.map(lane => lane.name), ['A', 'B', 'C']);
  assert.equal(lanes[1].state, 'yellow');
  assert.equal(lanes[1].count, null);
  assert.ok(buildLanes(null, signal, now, { wallTime }).every(lane => lane.state === null));
});
