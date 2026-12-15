const test = require('node:test');
const assert = require('node:assert/strict');
const nodes = require('./flow.json');
function run(name, msg, flow) {
  const fn = nodes.find(n => n.type === 'function' && n.name.startsWith(name));
  return new Function('msg', 'flow', 'node', fn.func)(msg, flow, console);
}

test('ID frame kamera A sama pada detail Node-RED dan point InfluxDB', () => {
  const flow = new Map();
  const payload = {...require('../../configs/mqtt/measurement.example.json'),
    camera_id: 'cctv-A', phase: 'A', frame_id: 'frame-uji-A', measurement_id: 'ukur-uji-A'};
  const [valid] = run('Validasi Skema', {payload}, flow);
  assert.ok(valid);
  const [point] = run('Bentuk Point', valid, flow).payload;
  const req = {params: {measurement_id: payload.measurement_id}};
  const detail = run('Pasangkan Measurement', {req}, flow).payload;
  for (const key of ['measurement_id', 'frame_id']) {
    assert.equal(point.fields[key], payload[key]);
    assert.equal(detail[key], payload[key]);
  }
  assert.equal(point.tags.camera_id, detail.camera_id);
  const failed = run('Bentuk Point', {payload: {...payload, valid: false}}, flow);
  assert.equal(failed.payload[0].fields.frame_id, undefined);
});
