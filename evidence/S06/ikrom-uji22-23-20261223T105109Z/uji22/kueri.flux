from(bucket: "traffic")
  |> range(start: time(v: "2026-12-21T10:50:55.059903Z"), stop: time(v: "2026-12-23T10:50:55.059903Z"))
  |> filter(fn: (r) => r._measurement == "traffic_events" and
     r.controller_id == "esp32-01" and r._field == "event_id")
  |> group(columns: ["message_type"])
  |> sort(columns: ["_time", "_value"], desc: true)
  |> limit(n: 10)
  |> keep(columns: ["_time", "controller_id", "session_id", "message_type", "phase", "_value"])
