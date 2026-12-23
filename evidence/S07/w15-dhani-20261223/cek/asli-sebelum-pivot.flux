from(bucket: "traffic")
  |> range(start: 2026-12-23T15:07:15Z, stop: 2026-12-23T15:09:25Z)
  |> filter(fn: (r) => r._measurement == "traffic_events" and
      r.controller_id == "esp32-01" and r.session_id == "boot-3f6e39076a77" and
      r.phase == "A" and r.message_type == "status")
  |> filter(fn: (r) => contains(value: r._field, set: ["event_id", "event", "turn_id", "mode",
      "plan_id", "measurement_id", "remaining_s", "applied_green_s", "esp_monotonic_ms"]))
  |> keep(columns: ["_time", "_field", "_value", "session_id", "phase", "controller_id", "message_type"])
  |> sort(columns: ["_time"])
