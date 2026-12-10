# Philips TV Power State for Home Assistant

A small, local sensor for Philips Titan OS TVs. It combines an ICMP ping and a TCP connection to the TV's built-in Cast receiver (TCP port 8009 by default, configurable). **It reports a state and never switches any devices.** No TV credentials, cloud account, router port forwarding or polling add-on required.

## Why two signals?

I use both checks because I don't want a brief network outage to turn my lights or receiver off. On my Philips 65PUS8550/12, with Wake-on-LAN enabled, the TV can still answer ping in standby, while its built-in Cast receiver normally answers only when the TV is on. Ping alone can't tell on from standby, and a missing Cast response alone can't tell standby from a network dropout. So I only count it as standby when the Philips still answers ping but Cast no longer responds. When both respond, I count it as on. The other two combinations leave the last confirmed state alone. This is the combination that worked on my setup without disabling Wake-on-LAN; it's not a claim that no other approach works.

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
3. Replace `192.0.2.10` in the package with your TV's IPv4 address, and change `--cast-port 8009` if your TV advertises a different Cast port (see below). The Python script runs where Home Assistant Core runs; if you use a nonstandard installation, the path and Linux `ping` executable must be available there, not only in a terminal add-on.
4. If packages are not already configured, add this under the existing `homeassistant:` key in `configuration.yaml` (don't duplicate that key):

   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```

5. In Home Assistant, check the configuration and restart to apply the YAML settings. Look for `sensor.philips_tv_power_state` (your confirmed state) and `sensor.philips_tv_network_observation` (raw reading, with `ping_ok` and `cast_ok` attributes). If Home Assistant assigned a different entity ID to the raw sensor, update its references in the YAML.
6. Before using the state in automations, check the raw and confirmed sensors with the TV on, in standby, and disconnected from the network. A ping value of `null` indicates an error running ping; check the Core environment.

## Finding your TV's IP address and Cast port

- **TV IP:** Check the network settings on the Philips or look for it in your router's device list. The Philips reachability check uses ICMP ping, so there is no Philips port to look up.
- **Cast TCP port:** With the TV on and Cast enabled, use a computer on the same local network to look up the TV's `_googlecast._tcp.local.` service. Match the discovered host/IP to the TV, not to an external Chromecast or another receiver. The port shown for that entry is the one to configure. On macOS, run `dns-sd -B _googlecast._tcp local.`, then in a second terminal run `dns-sd -L "YOUR INSTANCE NAME" _googlecast._tcp local.`. On Linux with avahi-utils installed, run `avahi-browse -rt _googlecast._tcp` and look for the entry's `port` field. [Google Cast discovery guide](https://developers.google.com/cast/docs/discovery).
- **Set it in the package:** Edit the `command:` line in `packages/philips_tv_power.yaml`, for example: `python3 /config/philips_tv_probe.py 192.0.2.10 --cast-port 8010`. Use the real TV IP; 8010 is only an example. Omitting `--cast-port` keeps 8009. This YAML package does not add a settings screen.

Confirm from Home Assistant that the port answers while the TV is on and stops answering in standby while ping still works. If no Cast service is available, or if Cast remains active in standby, this method cannot reliably distinguish the two states on that setup.

## Limitations

This is a network-based estimate, not a screen-power or HDMI sensor. A brief Cast wake in standby can still look like `on`; a working ping plus a persistent Cast failure can look like standby. The protections cover *ambiguous readings*, not every possible false positive. If no valid reading comes back, the reported state remains the last known one, possibly indefinitely. In my setup, allow roughly **10 seconds** for a TV state change to show up. That is a rule of thumb, not a fixed timer or a guarantee. A confirmed on reading is used on the next poll; standby adds a three-second delay. The standby delay uses the last available sample; it is not a second network test. It is measured from the first observed standby, not from when the TV physically switched off; polling adds up to about five seconds under normal conditions. Use the raw sensor to check freshness. The underlying approach was used on a Philips 65PUS8550/12; other models, firmware and network setups may behave differently. Reports with model and firmware are welcome (please omit IPs, credentials and other private details).

## Related work

The independent [Philips Titan OS TV integration](https://github.com/ksooo/ha-philips-titanos) also uses Cast reachability. This project focuses only on a reusable state signal and on preserving the last confirmed state during ambiguous network readings. It is not affiliated with Philips or Home Assistant.

Home Assistant documentation: [Packages](https://www.home-assistant.io/docs/configuration/packages/), [Command line](https://www.home-assistant.io/integrations/command_line/), [Template](https://www.home-assistant.io/integrations/template/).

Run the Python unit tests from the project root: `python3 -m unittest discover -s tests -v`.

