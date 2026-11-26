# Architecture

## Actors

| Actor | Role |
| --- | --- |
| Vacuum | Stock-firmware robot. Speaks a local V1 TCP protocol on the LAN and, in cloud mode, maintains HTTPS + MQTT sessions to the vendor cloud. |
| Vendor cloud | Supplies account data, room names, routines, map MQTT channel, and remote control. This is what a local-first setup tries to reduce or eliminate. |
| Phone app | Official app used for onboarding and map viewing. It normally uses the cloud MQTT map channel. |
| Home Assistant (HA) | Owns device state, entities, automations, and schedules. The Roborock integration is the only supported HA path used here. |
| Localhost bridge | Optional small app bound to `127.0.0.1` by default that exposes safe status/map endpoints and implements no device-changing commands. |
| Local server | Optional full replacement for the vendor HTTPS/MQTT stack. After onboarding, the vacuum talks only to a LAN host. |

## Trust boundaries

```text
Phone app ──(vendor cloud)── Vacuum
     │                         │
     │                         └── local V1 TCP / LAN
     │
     └── local capture proxy (read-only) ── decrypted in-memory values

HA ── Roborock integration ── either vendor cloud or local server

Localhost bridge ── LAN V1 RPC ── Vacuum
       └── private files (saved maps, room labels)
```

The capture proxy and standalone bridge never need to expose a LAN listener.
The standalone bridge binds to loopback; the add-on form binds only inside the
Home Assistant Supervisor network and publishes no host port. The local server
is the only component intentionally reachable by the vacuum, and even then it
should be reachable only on the LAN.

## Two meanings of “local”

1. **Local monitoring/control bridge**: HA still owns schedules and state; the
   bridge reads status and maps from the vacuum over LAN RPC. Cloud use is
   reduced but not necessarily eliminated.
2. **Full local cloud replacement**: `local_roborock_server` provides the HTTPS
   API and MQTT broker the vacuum expects. The cloud is touched one last time
   for a data import, then the vacuum is onboarded to the local stack.

These are complementary. The bridge is low-risk and reversible; the local
server is a device/network configuration change.

## Home Assistant ownership model

- HA owns the daily schedule and the source of truth for state.
- A browser or voice front end is a thin control surface, not a scheduler.
- Only one automation path may trigger a routine. If another voice assistant is
  present, disable its trigger for the same routine rather than letting both
  fire.

## Why not root or Valetudo

The stock firmware path is sufficient for the read-only bridge and is supported
by the local server project for many recent models. Rooting or replacing
firmware is out of scope and can break warranty, updates, and safety behavior.
