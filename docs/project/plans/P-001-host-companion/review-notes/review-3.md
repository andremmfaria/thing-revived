# Host companion plan: review round 3 (technical soundness and device capabilities)

Scope: device capability, protocol soundness, security design, plan feasibility. Only `docs/host-companion-plan.md` and this file were edited; nothing committed, no device command run. Owner decisions D1 to D10 were not reversed. New sources are in plan section 18 (BlueZ `device.c` and `main.conf` read from master, bluer issues, kernel gadget note); other facts come from repo files.

## Verdict: GO WITH REQUIRED CHANGES

The architecture holds. Nothing found makes a decision infeasible, but three things were wrong or missing and are now fixed or gated:

1. The controller's pairing agent has an existing exposure that is worse than the plan said (see Changes, item 1). It must be fixed before the device advertises anything connectable, and it can ship on its own.
2. The admin-unlock proof for the pairing window had no workable design (the unlock is per WebSocket connection). It now has one that needs no token.
3. The wire design mixed per-channel session sequence numbers with per-link Noise nonces, and had no flow control for the console. Both are now defined.

Phase 1 was estimated at 4 to 6 weeks; for one maintainer across three OSes, a Noise layer, a spec pipeline, a BLE central per OS and a controller change, 8 to 12 weeks is the honest range (inferred). Residual unknowns are device-only (BT chip LE states, bluez#914 behaviour, `dwc2` endpoints, USB composite on three hosts) and are all inside S0, S1, S1b, S3a, S7 before design freeze, so the plan is gated correctly.

## Changes (before, after)

1. Agent defects, severity and order (4.8, new P1-F0, S3a, R13, 5.1).
   - Before: only `auto_confirm_hid` stale after `pair()` was called out, fixed inside P1-F behind gates.
   - Found: BlueZ `device_confirm_passkey` (master) calls `agent_request_authorization` for a peer-initiated Just Works pairing and auto-accepts only when a local client started the bonding. The controller auto-accepts `RequestAuthorization` and `AuthorizeService`, and `start_scan` sets `Pairable` true forever (`PairableTimeout = 0`). So a stranger may bond silently even without the stale flag, and an attacker bonding as a HID keyboard may type into the kiosk terminal (`kiosk` shell, sudo). The stale flag additionally silences numeric comparison. The device's BlueZ version and whether a stranger can page the adapter are unknown, so the severity is high but inferred.
   - After: P1-F0 hotfix, no gate dependency, ships before any advertising: address-keyed `initiated` guard replacing the global bool, cleared on every `pair()` return, rejection of `RequestAuthorization` and `AuthorizeService` for unknown devices, `Pairable` false by default. S3a (hours, owner go-ahead, creates a bond) reproduces it before and after. P1-F now builds the window on top and depends on P1-F0; P1-D depends on both.
2. Admin unlock proof (2.2, 4.8 steps 1 to 3, 5.1).
   - Before: `hostlink` asked the controller to open a window; proof left to round 3.
   - After: the frontend sends `bt_host_pair_window_open{seconds, transports}` on its own unlocked controller connection; the controller checks the unlock (new gate in `services/bluetooth.rs`) and broadcasts `bt_host_pair_window`; `hostlink` only follows events and may close a window, never open one. Windows are per transport.
3. Noise pattern (2.2, 4.5, T1, P1-B, O1).
   - Before: XX to pair, IK to reconnect.
   - After: XX everywhere, host always initiator, host aborts after message 2 on a pinned-key mismatch (so a fake device learns nothing), device checks the registry after message 3, unknown key only inside a window, no automatic downgrade, prologue `thing-revived-hostlink/1`. IK dropped: second pattern, replayable first message, downgrade path, to save half a round trip.
4. SAS (4.5): taken from the final hash after message 3 so a man in the middle cannot grind a 6 digit match offline; each guess is a full visible attempt; window closes after 3 failed handshakes.
5. Header as associated data and sequence numbers across failover (4.4, 4.5 frame table).
   - Before: seq per channel and session, a gap tears the link down, with "channel state belongs to the session".
   - Fact: snow's `TransportState` has `write_message_with_additional_data` and the nonce is an unsent per-link counter, so any lost, duplicated or reordered frame already fails AEAD. A session-level seq would have produced an expected gap at every failover.
   - After: header is AD on every message; seq is per link, channel and direction and resets on a new link (an assert, not recovery); requests ids and subscriptions are session state; `set_receiving_nonce` is forbidden.
6. Flow control and starvation (4.5, P1-B, P3-B): `console_credit` byte window (4 KB initial), control-first scheduler, 512 byte console frames on BLE, any frame counts as liveness. Before, only "bounded buffer" with no protocol; at 3 to 20 KB/s a bulk `cat` could have delayed `ping` past the 15 s dead timer.
7. Link arbitration (4.4): device authoritative via `link_primary` (was "independent election, mismatch resolved"), 10 s fail-back hysteresis, `link_lost` means unknown outcome, USB serial and NCM share fate.
8. TOFU identity (4.8 step 5, 11.1): identity is the Noise key; the window authorizes the Device1 that completed pairing (BLE random and resolvable addresses, macOS UUIDs, IRK identity swap); addresses are a cache and informational.
9. Time (4.6, section 3): no RTC; `superbird-clock` plus NTP; the monotonic clock for windows and timeouts, nothing security-relevant depends on device wall time.
10. USB gadget (new 4.9, S7, G2, 9.1, 11.1, O15, R14).
    - Windows 10: no inbox NCM driver (Windows 11 only), `Usbser.sys` inbox on both. Decision: no RNDIS function (needs a second configuration; Windows reads only the first, macOS has no RNDIS, and it would perturb the dev link). Windows 10 uses BLE plus serial; TCP needs Windows 11, macOS or Linux. O6 default stated.
    - Added: device class EF/02/01 requirement, `dwc2` endpoint budget (NCM 3 + adb 2 + ACM 3), `ttyGS0` raw mode and reopen-on-hangup, ModemManager exclusion udev property, boot partition headroom, modules versus `=y` correction (modules can be named in `IMAGE_INSTALL`).
11. systemd unit (9.2): dropped `AF_BLUETOOTH` (bluer GATT is D-Bus only, S1 proves it), dropped the duplicate `ReadWritePaths`, added `StateDirectoryMode`, `ProtectHome`, `PrivateTmp`, kernel and cgroup protections, `RestrictNamespaces`, `DevicePolicy` with `DeviceAllow` for `ttyGS0`, `MemoryMax`, `OOMScoreAdjust`, `StartLimit`. Non-loopback bind uses `IP_FREEBIND` plus retry (no netlink). Directive support on this kernel is unknown until `systemd-analyze security` on the device.
12. Build and sizing (9.3, T1, 12.1): pure-Rust `snow` resolver, no hostname resolution in static glibc, planning RSS 5 to 12 MB and CPU negligible (inferred, S1 measures), vendored libdbus confirmed workable by bluer discussion 130, `libxdo-dev` for `enigo`, a build-only aarch64 static CI job for `hostlink`.
13. Feasibility (8.1, 8.2, 8.6, S0, S1, S1b, S3a, P1-C, P1-D): estimates re-based; new 8.6 testing-without-hardware and critical-path paragraph; in-memory fake link with loss, reorder and disconnect injection; S0 also reads LE states (`le_states` debugfs), `/var` noexec and idle `Pairable`; S1 tests restart of `bluetoothd` and adapter power toggle (the controller's Bluetooth power switch kills the advertisement), CPU, runs from `/var` over NCM; S1b states Classic versus LE keyboard expectations; P1-D re-registers after those events and advertises only per policy.
14. Security table (5.1, 5.4): added rows for the existing agent defect, device key copied by root, window race and advertisement presence; audit log is not tamper-evident; credentials note (passwords in transit only, agent keys usable by a live console).
15. P3-E: PowerShell `Get-Credential` can open a GUI on the host; document Kerberos or key sign-in.

## New or changed open questions for the owner

- O1 reworded (XX only). O6 now carries the round 3 finding and a default (Windows 10 over BLE and serial, best effort).
- O14 (new): which test machines exist (Windows 11, Windows 10, Apple Silicon Mac, Linux desktop). G4 and S2 to S4 need them.
- O15 (new): if `dwc2` cannot carry NCM, ACM and `ffs.adb` together, ACM only when adb is off (plan) or adb wins.
- O16 (new): may P1-F0 ship alone once S3a confirms the exposure.
- Still open from before: O2 (SAS on top of BLE comparison; the SAS-after-message-3 rule above applies either way), O4, O5, O8, O12.

## Unknown, only a spike can answer

- Chip identity, BlueZ version, LE supported states and whether a central and a peripheral role can coexist (S0, S1, S1b).
- Whether a stranger can actually pair with the unmodified device and reach HID (S3a).
- `dwc2` endpoint and FIFO budget, upstream gadget descriptor class, ACM plus NCM plus adb enumeration on three hosts, toggle ordering (S7).
- `ttyGS0` owner and group, `/var` noexec, boot partition headroom (S0, S7).
- `bluer` and vendored libdbus and `snow` static aarch64 build, RSS and CPU (S1, T1).
- Real BLE throughput, notification loss, per-OS MTU and pairing and reconnect behaviour (S2 to S4).
- Which sandbox directives this systemd and kernel honour; whether a non-root user can reach `org.bluez` (S1, P1-G).
- TypeSpec union emission and `typify` handling (T1).

## Top 5 risks as ranked now

1. R13: existing agent defects (silent bonding, stale flag) with a connectable GATT service about to make the device more discoverable. Cheap to fix, severe if real; fix first.
2. R1: multi-role BLE on this chip with a keyboard (bluez#914 class). Could remove BLE, one of three transports.
3. R2/R14: USB serial composite (endpoint budget, descriptors, three hosts, toggle ordering). It is also the only USB path on Windows 10.
4. R3: compromised device drives host shells. The design limits it (host opt-in, confirm, rate limits, audit) but cannot remove it, and the device's static key is copyable by anyone with device root.
5. R12 with R4: one maintainer, three OS BLE stacks and no confirmed test machines (O14); schedule and G4 are the weakest part.

Round 3 changed R5 (bluer static build) from a medium blocker to a low risk: vendored libdbus is a documented working route and GATT needs no extra sockets.
