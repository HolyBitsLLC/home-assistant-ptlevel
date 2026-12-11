# PTLevel Home Assistant Integration

Custom integration for [PTLevel](https://paremtech.com/wireless-ptlevel/) wireless liquid level monitors by ParemTech.

> **Status:** The PTDevices cloud API is reverse-engineered for login, device
> listing, and live readings. Tank volume can be derived locally when the
> vendor does not compute it.

## Features

- Monitor tank level percentage and tank depth
- Tank volume, either as reported by PTLevel or derived from tank geometry
- Battery voltage, battery status, temperature, and online state
- Configurable polling interval
- Config Flow (UI-based setup) and an Options Flow for tank geometry

## Installation

### HACS (Recommended)

1. Open HACS in Home Assistant.
2. Go to **Integrations** > **Custom repositories**.
3. Add `https://github.com/HolyBitsLLC/home-assistant-ptlevel` as an **Integration**.
4. Install **PTLevel**.
5. Restart Home Assistant.
6. Go to **Settings** > **Devices & Services** > **Add Integration** and search for **PTLevel**.

### Manual

1. Copy the `custom_components/ptlevel` folder into your Home Assistant `config/custom_components` directory.
2. Restart Home Assistant.
3. Add the integration via the UI.

## Configuration

You will need your **PTDevices account username and password** (same as the mobile app / https://ptdevices.com).

### Tank volume and tank geometry

The PTDevices API reports `volumeLevel` only when tank geometry is configured
for the tank in the PTLevel app / [ptdevices.com](https://ptdevices.com)
portal. When it is not configured, `volumeLevel` is `0` and the
`Tank Volume` sensor reads `0.0 gal`.

The integration can derive the volume itself. Open
**Settings > Devices & Services > PTLevel > Configure** and fill in the tank
geometry in the options flow:

| Option key | Meaning | Unit |
| --- | --- | --- |
| `update_interval` | Polling interval | seconds (60-3600) |
| `tank_shape` | `cylinder` or `rectangle` | - |
| `tank_diameter_in` | Diameter, for a cylinder | inches |
| `tank_length_in` | Length, for a rectangle | inches |
| `tank_width_in` | Width, for a rectangle | inches |
| `tank_full_height_in` | Height of a full tank | inches |
| `tank_capacity_gal` | Capacity of a full tank | US gallons |

Every geometry field defaults to `0`, which disables derivation. Options are
stored on the config entry and applied with an automatic reload.

`Last Update` is a `timestamp` sensor. The PTLevel API returns a zone-less
local-time string (for example `Jul 14th 2026, 12:13 PM`), so it is parsed in
the Home Assistant instance time zone. Values that already carry a zone are
converted to UTC.

**Derivation order.** The sensor prefers the vendor-reported volume whenever it
is greater than zero. Only when the vendor value is zero does it fall back to
`depth x cross-section`, where the cross-section is:

- `pi * (diameter / 2)^2` for a cylinder,
- `length * width` for a rectangle,
- `capacity * 231 / full_height` when only capacity and height are known.

The depth is clamped to `tank_full_height_in`, and the result is capped at
`tank_capacity_gal`. One US gallon is 231 cubic inches.

**Caveats.** A derived volume is only as good as the geometry you enter. The
calculation assumes a straight-walled cylinder or rectangular tank; tapered,
irregular, or partially buried tanks will not match. The `Tank Volume` sensor
reports which source was used in its `volume_source` attribute (`vendor`,
`computed`, or `unavailable`) and keeps the raw value in `vendor_volume`.

The options are per config entry. If one account has several tanks with
different geometry, derivation uses the same geometry for all of them.

## Home Energy Management

A tank **level** is a state measurement, not a consumption measurement, so it
does not belong in the Energy dashboard's water section.

- `Tank Level` is a percentage. It deliberately has **no device class**: Home
  Assistant's `water` device class is for *cumulative water consumption* and
  only accepts volume units (gal, L, m³, ft³, CCF, MCF) with the `total` or
  `total_increasing` state class. Setting `device_class: water` on a `%` sensor
  is an invalid unit/device-class combination and would only produce a warning.
- `Tank Volume` uses `device_class: volume_storage` - the class for a stored
  volume such as a tank - with `gal` and `state_class: measurement`.
- The Energy dashboard water section needs an *accumulating* statistic
  (`total`/`total_increasing`, i.e. a statistic with `has_sum`). A level gauge
  records mean-only statistics, so it cannot be summed there.

The PTLevel API exposes no cumulative gallons-used or flow-rate reading, so this
integration does not declare a `water` consumption sensor. To feed a real water
consumption dashboard, add a flow meter or another cumulative usage source.

## Reverse Engineering the API

The PTDevices cloud API is not publicly documented. To make this integration functional, you need to capture the actual API endpoints:

1. Log into [https://ptdevices.com](https://ptdevices.com) using a desktop browser (Chrome/Edge/Firefox).
2. Open **Developer Tools** (F12) and switch to the **Network** tab.
3. Look for **XHR/Fetch** requests that return JSON data.
4. Common patterns to look for:
   - `POST /api/login` or `POST /api/auth`
   - `GET /api/devices`
   - `GET /api/tanks`
   - `GET /dashboard/data`
5. Note the request URL, headers (especially `Authorization` or session cookies), and response JSON structure.
6. Update `custom_components/ptlevel/api.py` with the real endpoints and authentication flow.
7. Open a PR or issue to share your findings!

## Missing Energy Dashboard?

If your Home Assistant **Energy** panel is missing:

1. Ensure you are logged in as an **Owner/Admin** user.
2. Check that `default_config:` is present in your `configuration.yaml`.
3. Add `energy:` to your `configuration.yaml` if missing:
   ```yaml
   energy:
   ```
4. Restart Home Assistant.
5. Clear your browser cache or try a different browser.
6. Navigate directly to `http://YOUR_HA_IP:8123/config/energy`.
7. If using a non-admin account, create a new admin user to verify.

## Integrating Enphase, Lumin, Moen, and Rheem

### Enphase (Solar)
- Home Assistant has an official **Enphase Envoy** integration.
- Go to **Settings > Devices & Services > Add Integration** and search for **Enphase Envoy**.
- It will automatically discover your Envoy gateway on the local network.
- Once added, go to **Settings > Dashboards > Energy** and add your solar production under **Solar Panels**.

### Lumin Smart Panel
- Lumin does not have an official HA integration.
- Options:
  - Use the unofficial [lumin-home-assistant](https://github.com/) integration if available, or build one using their API.
  - Use MQTT or local polling if the Lumin panel exposes data locally.
- Add individual device sensors under **Energy > Individual Devices**.

### Moen Smart Water (Flo by Moen)
- Home Assistant has a **Flo** integration for Moen smart water valves.
- Go to **Settings > Devices & Services > Add Integration** and search for **Flo**.
- This provides flow rate and water consumption.
- In the Energy dashboard, add a **Water Source** and select the Flo consumption sensor.

### Rheem/EcoNet Smart Water Heater
- Home Assistant has an **EcoNet** integration.
- Go to **Settings > Devices & Services > Add Integration** and search for **EcoNet**.
- It exposes energy usage sensors that can be added to the Energy dashboard under **Individual Devices**.

## Contributing

1. Fork the repository.
2. Create a feature branch.
3. Update `api.py` once the real PTDevices API is known.
4. Submit a PR.

## License

MIT
