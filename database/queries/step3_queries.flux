// FloatTwin 4.0 - Step 3 Flux Queries for InfluxDB 2.x
// Target Bucket: floattwin_telemetry
// Target Organization: floattwin

// 1. Latest AC Power Output (kW)
from(bucket: "floattwin_telemetry")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "electrical_data" and r._field == "ac_power")
  |> last()

// 2. Latest DC Power Output (kW)
from(bucket: "floattwin_telemetry")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "electrical_data" and r._field == "dc_power")
  |> last()

// 3. Accumulated Daily Energy Generation (kWh)
from(bucket: "floattwin_telemetry")
  |> range(start: -24h)
  |> filter(fn: (r) => r._measurement == "electrical_data" and r._field == "energy_kwh")
  |> last()

// 4. Average Solar Irradiance over Recent Hour (W/m²)
from(bucket: "floattwin_telemetry")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "environmental_data" and r._field == "solar_irradiance")
  |> mean()

// 5. Average Solar Panel Cell Temperature (°C)
from(bucket: "floattwin_telemetry")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "electrical_data" and r._field == "cell_temp")
  |> mean()

// 6. Platform-wise DC Power Generation (kW)
from(bucket: "floattwin_telemetry")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "platform_data" and r._field == "dc_power_kw")
  |> group(columns: ["platform_id"])
  |> last()

// 7. Fault Event History
from(bucket: "floattwin_telemetry")
  |> range(start: -24h)
  |> filter(fn: (r) => r._measurement == "fault_events")
  |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> sort(columns: ["_time"], desc: true)
  |> limit(n: 20)

// 8. Current Failed Panel Count
from(bucket: "floattwin_telemetry")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "panel_data" and r._field == "failed_panels")
  |> last()
