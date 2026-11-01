// FloatTwin 4.0 - Analytical Flux Queries for Grafana & Industrial Monitoring

// 1. Current AC & DC Power Generation (5-minute aggregate)
from(bucket: "floattwin_telemetry")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r["_measurement"] == "electrical_telemetry")
  |> filter(fn: (r) => r["_field"] == "ac_power" or r["_field"] == "dc_power")
  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
  |> yield(name: "power_curves")

// 2. Solar Irradiance vs. Ambient and Water Temperature
from(bucket: "floattwin_telemetry")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r["_measurement"] == "environmental_telemetry")
  |> filter(fn: (r) => r["_field"] == "solar_irradiance" or r["_field"] == "ambient_temp" or r["_field"] == "water_temp")
  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
  |> yield(name: "microclimate")

// 3. Floating Cell Temperature vs Cooling Offset (Heat Sink Analysis)
from(bucket: "floattwin_telemetry")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r["_measurement"] == "electrical_telemetry")
  |> filter(fn: (r) => r["_field"] == "cell_temp" or r["_field"] == "cooling_offset")
  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
  |> yield(name: "thermal_cooling")

// 4. Performance Ratio (PR) Tracking Over Time
from(bucket: "floattwin_telemetry")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r["_measurement"] == "electrical_telemetry")
  |> filter(fn: (r) => r["_field"] == "pr")
  |> yield(name: "performance_ratio")

// 5. Inverter Clipping and Power Deficit
from(bucket: "floattwin_telemetry")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r["_measurement"] == "electrical_telemetry")
  |> filter(fn: (r) => r["_field"] == "power_deficit")
  |> yield(name: "power_deficit")
