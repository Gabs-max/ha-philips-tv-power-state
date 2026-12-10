# Philips TV Power State for Home Assistant

A small, local sensor for Philips Titan OS TVs. It combines an ICMP ping and a TCP connection to the TV's built-in Cast receiver (port 8009). **It reports a state and never switches any devices.** No TV credentials, cloud account, router port forwarding or polling add-on required.

## Why two signals?

On my Philips 65PUS8550/12, the TV can still answer ping while in standby. A missing ping or Cast response, on its own, is not a good power-off trigger. I wanted my automations to react once there is a meaningful new observation, not every time the TV disappears from the network.

| Ping | Cast TCP 8009 | Confirmed sensor |
| --- | --- | --- |
| Yes | Yes | `on` on the next poll |
| Yes | No | `standby` after 3 seconds |
| No | Yes | Keep the last confirmed state |
| No | No | Keep the last confirmed state |

An unavailable or unconfirmed reading does not overwrite the last confirmed state. `on → indeterminate → on` does not produce an off/on cycle. `on → indeterminate → standby` updates to standby. Before the first confirmed result the state is unknown; Home Assistant restores the last state of the trigger-based template sensor across restarts.

## Installation

1. Enable the TV's built-in Cast functionality and reserve its **IPv4** address in your router. Home Assistant must be able to reach that address over the local network.
2. Copy `philips_tv_probe.py` into the Home Assistant configuration directory (normally `/config`). Copy `packages/philips_tv_power.yaml` into its `packages/` subdirectory.
3. Replace `192.0.2.10` in the package with your TV's IPv4 address. The Python script runs where Home Assistant Core runs; if you use a nonstandard installation, the path and Linux `ping` executable must be available there, not only in a terminal add-on.
4. If packages are not already configured, add this under the existing `homeassistant:` key in `configuration.yaml` (don't duplicate that key):

   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```

5. Check configuration and restart Home Assistant. Look for `sensor.philips_tv_power_state` (your confirmed state) and `sensor.philips_tv_network_observation` (raw reading, with `ping_ok` and `cast_ok` attributes). If Home Assistant assigned a different entity ID to the raw sensor, update its references in the YAML.
6. Before using the state in automations, check the raw and confirmed sensors with the TV on, in standby, and disconnected from the network. A ping value of `null` indicates an error running ping; check the Core environment.

## Limitations

This is a network-based estimate, not a screen-power or HDMI sensor. A brief Cast wake in standby can still look like `on`; a working ping plus a persistent Cast failure can look like standby. The protections cover *ambiguous readings*, not every possible false positive. If no valid reading comes back, the reported state remains the last known one, possibly indefinitely. The three-second standby delay uses the last available sample; it is not a second network test. It is measured from the first observed standby, not from when the TV physically switched off; polling adds up to about five seconds under normal conditions. Use the raw sensor to check freshness. The underlying approach was used on a Philips 65PUS8550/12; other models, firmware and network setups may behave differently. Reports with model and firmware are welcome (please omit IPs, credentials and other private details).

## Related work

The independent [Philips Titan OS TV integration](https://github.com/ksooo/ha-philips-titanos) also uses Cast reachability. This project focuses only on a reusable state signal and on preserving the last confirmed state during ambiguous network readings. It is not affiliated with Philips or Home Assistant.

Home Assistant documentation: [Packages](https://www.home-assistant.io/docs/configuration/packages/), [Command line](https://www.home-assistant.io/integrations/command_line/), [Template](https://www.home-assistant.io/integrations/template/).

Run the Python unit tests from the project root: `python3 -m unittest discover -s tests -v`.
