# TODO

Updated: 2026-12-03 23:29 UTC by Craftsman (docs migration assembler). Last handover: [2026-12-03-2329](handovers/2026-12-03-2329.md).

Functional means: the image boots into the Chromium kiosk, gives a usable terminal over a Bluetooth keyboard, and the Wi-Fi, Bluetooth, Device settings and account menus work on a real device. A tick means verified live, with evidence in a handover.

The done versus open reconciliation for the whole project (what is built, what is proven on hardware, CI and test counts) lives in the baseline [handover](handovers/2026-12-03-2329.md) and in [ledger.md](ledger.md), not here. Open work only below; task detail is in the linked plan files, lasting choices in [decisions.md](decisions.md).

## Now (max 5, in order)

- [ ] P-001-T19a Controller pairing hotfix, offline part: address guard replaces `auto_confirm_hid`, reject unknown peers. [none] [order-path] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-001-T41 DOC-1: amend the `overview.md` non-goal and the matching `development.md` scope line for the companion identity. [none] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-001-T4 Toolchain spike: TypeSpec unions, `typify`, `snow`, static aarch64 build, `serialport`, ajv. [host-only] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-001-T5a GATT spike offline part: cross-build the `bluer` test binary static for aarch64. [host-only] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-001-T7a USB serial spike offline part: `serialport` echo and throughput test binary. [host-only] [plan](plans/P-001-host-companion/remaining-tasks.md)

## Next (ordered)

- [ ] P-001-T8a TCP spike offline part: framed protocol test pair over loopback. [host-only] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-001-T9a Throughput spike offline part: BLE, serial, TCP test binaries. [host-only] [blocked by P-001-T5a] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-001-T20a Controller host pairing window, offline part. [none] [blocked by P-001-T19a] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-002-T23 Correct stale doc statements (controller test count 378 vs 520). [none] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T16 Vendor fetch script for xterm.js and FitAddon, cover vendored builds in the syntax guard. [none] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T17 Decide to vendor or pin acorn so the syntax guard layer is not skipped. [none] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T5 Per tab activity indicator for background sessions. [image-rebuild] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T7 Colour theme options in the Terminal menu. [image-rebuild] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T12 On-device health check (agent alive, sessions up, clock synced). [image-rebuild] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T14 Idle screen clock or status overlay. [image-rebuild] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T1 Wedged PTY detection: design note, then daemon tests. [image-rebuild] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T3 Copy and paste without a mouse: design first. [image-rebuild] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T4 Session persistence across an agent restart: design note. [image-rebuild] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T6 Terminal input without a Bluetooth keyboard: design first. [image-rebuild] [device] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T13 Settings backup for `settings.json` and `device-settings.json`: design note. [image-rebuild] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T2 Scrollback search: vendor the xterm.js search addon. [image-rebuild] [device] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T11 OTA updates: research note on the stock `swupdate` path. [image-rebuild] [owner-gate] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-002-T18 First image build of the current tree and checker run. [image-rebuild] [owner-gate] [plan](plans/P-002-backlog/implementation.md)
- [ ] P-001-T1 Device provisioning gate: device on the bench, recovery path, second access path, test machine inventory. [owner-gate] [device] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-001-T14 TypeSpec model, generated schema, fixtures, CI entries. [none] [blocked by P-001-T13 and Q-019] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-001-T15 `hostlink-proto` crate: codec, Noise wrapper, scheduler. [host-only] [blocked by P-001-T14] [plan](plans/P-001-host-companion/remaining-tasks.md)
- [ ] P-001-T16 `hostlink` core: config, WebSocket 8767, session table, link mux, TCP adapter. [host-only] [blocked by P-001-T15] [plan](plans/P-001-host-companion/remaining-tasks.md)

## Waiting on owner

- Q-014 Which test machines exist (Windows 11, Windows 10, Apple Silicon Mac, Linux desktop)? Default if no answer: No default; the end of phase 1 gate allows an OS exception. [P-001](plans/P-001-host-companion/plan.md)
- Q-012 Which Bluetooth keyboard type, Classic or LE HOGP? Decides how much the multi-role gate matters. Default if no answer: No default; Classic is expected to coexist (inferred). [P-001](plans/P-001-host-companion/plan.md)
- Q-016 May the controller hotfix P-001-T19a ship alone once the exposure is confirmed, even if the companion is cancelled? Default if no answer: Yes. [P-001](plans/P-001-host-companion/plan.md)
- Q-019 May offline contract work (P-001-T14 to T16, T22a, T23) start before the design freeze, accepting rework? Default if no answer: No, the plan orders it behind the freeze. [P-001](plans/P-001-host-companion/plan.md)
- Q-001 Is a new crypto dependency (`snow`, Noise XX on every link) acceptable, or BLE bond plus HMAC only? Needed at P-001-T13. Default if no answer: Noise XX as planned. [P-001](plans/P-001-host-companion/plan.md)
- Q-002 After the OS numeric comparison, is trust on first use for the in-band key exchange acceptable, or show the SAS on every BLE pairing too? Default if no answer: Trust on first use; S3 evidence decides. [P-001](plans/P-001-host-companion/plan.md)
- Q-003 Console opt-in granularity: per device, per target or both, and the default confirm policy? Default if no answer: Both, default `always`. [P-001](plans/P-001-host-companion/plan.md)
- Q-004 If USB serial fails its gate, is "USB means TCP over NCM only" acceptable? Default if no answer: Yes. [P-001](plans/P-001-host-companion/plan.md)
- Q-005 Is a non-loopback bind on the NCM address acceptable as the first such agent bind? Default if no answer: Yes, interface-bound with handshake first. [P-001](plans/P-001-host-companion/plan.md)
- Q-006 Windows 10 required or Windows 11 only? Minimum macOS and Linux versions? Default if no answer: Windows 10 over BLE and serial, best effort; TCP needs Windows 11, macOS or Linux; no distro minimums. [P-001](plans/P-001-host-companion/plan.md)
- Q-007 How does the owner move between Terminal and the Dashboard (touch tab bar, hardware button, menu row)? Default if no answer: No plan default; P-001-T22a reads the code first (suggestion: a menu row). [P-001](plans/P-001-host-companion/plan.md)
- Q-008 May `hostlink` run as a new unprivileged system user, or as root with unit hardening? Default if no answer: Unprivileged if the accounts recipe allows, else root with hardening and a note in `users.md`. [P-001](plans/P-001-host-companion/plan.md)
- Q-009 Host key storage: restricted file or OS keychain? Default if no answer: Restricted file. [P-001](plans/P-001-host-companion/plan.md)
- Q-010 Is a `local` gateway target (shell on the host itself) in scope? Default if no answer: No. [P-001](plans/P-001-host-companion/plan.md)
- Q-011 Does "no Python in applications" cover only shipped apps, or also build tooling and baked `python3` packages? Default if no answer: Only shipped apps, no new Python for this feature. [P-001](plans/P-001-host-companion/plan.md)
- Q-013 Apple Silicon only or Intel macOS too; Windows arm64 needed? Default if no answer: arm64 and x86_64 macOS (lipo); Windows arm64 deferred. [P-001](plans/P-001-host-companion/plan.md)
- Q-015 If `dwc2` cannot expose NCM, ACM and adb together, ACM only while adb is off, or adb wins? Default if no answer: ACM only when adb is off. [P-001](plans/P-001-host-companion/plan.md)
- Q-017 Package manager direction (nothing, Entware on `/opt`, micromamba, self-hosted signed feed); decide before the next partition change. Default if no answer: Nothing, baked tools only. [P-002](plans/P-002-backlog/plan.md)
- Q-018 Sign-off for a self-hosted CI runner that builds the Yocto image? Default if no answer: No, until the owner signs off. [P-002](plans/P-002-backlog/plan.md)

## Parked (each has a revive condition)

- P-001-T2 S0 inventory (BlueZ, chip, gadget symbols, endpoints). [device] Revive when: P-001-T1 is met. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T3 S3a exposure test of the unmodified pairing agent. [device] [owner-gate] Revive when: P-001-T1 is met. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T5b GATT spike live part. [device] [owner-gate] Revive when: P-001-T5a and P-001-T2 are done and P-001-T1 is met. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T6 Multi-role gate G1: keyboard plus GATT for 10 minutes. [device] Revive when: P-001-T5b is done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T7b USB serial live part (gate G2), ACM next to NCM and adb. [device] [owner-gate] Revive when: P-001-T7a and P-001-T2 are done and P-001-T1 is met. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T8b TCP spike over the NCM link. [device] [machines] Revive when: P-001-T8a is done and P-001-T1 is met. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T9b Measured throughput per OS and transport. [device] [machines] Revive when: P-001-T9a and P-001-T5b are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T10 Pairing UX per OS with numeric comparison. [device] [machines] Revive when: P-001-T5b and P-001-T19a are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T11 Reconnect spike, 20 cycles per OS and transport. [device] [machines] Revive when: P-001-T5b is done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T12 HID consumer control go or no-go. [device] [machines] Revive when: P-001-T5b is done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T13 Design freeze: resolve gates G1 to G3, update the plan. [owner-gate] Revive when: P-001-T2, T4, T6, T7b, T8b and T9b are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T17a `hostlink` BLE adapter offline part. [host-only] Revive when: P-001-T16 and P-001-T19a are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T17b `hostlink` BLE adapter live part. [device] Revive when: P-001-T17a, T13, T10 and T20b are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T18a `hostlink` serial adapter offline part. [host-only] Revive when: P-001-T16 is done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T18b `hostlink` serial adapter live part on three OSes. [device] [machines] Revive when: P-001-T18a, T13 and T24b are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T19b Controller hotfix live part: keyboard regression and stranger test. [device] [owner-gate] Revive when: P-001-T19a, P-001-T3 and P-001-T21b are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T20b Controller pairing window live part. [device] Revive when: P-001-T20a, T10 and T21b are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T21a Yocto recipe, unit and config for `hostlink`. [image-rebuild] Revive when: P-001-T16 and P-001-T13 are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T21b Build the image with `hostlink` and flash. [device] [owner-gate] Revive when: P-001-T21a is done and P-001-T1 is met. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T22a Frontend Dashboard and Hosts menu offline part. [image-rebuild] Revive when: P-001-T14 is done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T22b Frontend visual check at 800x480. [device] Revive when: P-001-T22a and P-001-T21b are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T23 Host `core` and `metrics` crates. [host-only] Revive when: P-001-T15 is done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T24a Host `tcp` and `serial` links offline part. [host-only] Revive when: P-001-T15 and P-001-T8a are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T24b Host `tcp` and `serial` links live part. [device] [machines] Revive when: P-001-T24a, T7b and T8b are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T25a Host `ble` central offline part. [host-only] Revive when: P-001-T15 is done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T25b Host `ble` central live part. [device] [machines] Revive when: P-001-T25a, T10 and T11 are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-001-T28 End of phase 1 gate G4 against a real device. [device] [machines] Revive when: P-001-T14 to T27 are done. [plan](plans/P-001-host-companion/remaining-tasks.md)
- P-002-T8 Verify USB Wi-Fi adapters other than the DWA-171 rev C1. [device] Revive when: P-001-T1 is met. [plan](plans/P-002-backlog/implementation.md)
- P-002-T9 Verify WPA3-SAE, open networks, 5 GHz, failure events. [device] Revive when: P-001-T1 is met. [plan](plans/P-002-backlog/implementation.md)
- P-002-T19 On-device verification of account work and Device settings. [device] [owner-gate] Revive when: P-002-T18 is done and P-001-T1 is met. [plan](plans/P-002-backlog/implementation.md)
- P-002-T20 On-device verification of image layout items. [device] Revive when: P-002-T18 is done and P-001-T1 is met. [plan](plans/P-002-backlog/implementation.md)
- P-002-T21 On-device verification of USB items. [device] Revive when: P-001-T1 is met. [plan](plans/P-002-backlog/implementation.md)
- P-002-T10 Bluetooth PAN as a network link (optional, not a gap). [image-rebuild] Revive when: the owner asks for it. [plan](plans/P-002-backlog/implementation.md)
- P-002-T15 Self-hosted CI runner for the image build. [owner-gate] Revive when: Q-018 is answered yes. [plan](plans/P-002-backlog/implementation.md)
- P-002-T22 Package manager decision recorded. [owner-gate] Revive when: Q-017 is answered. [plan](plans/P-002-backlog/implementation.md)

## Open incidents and anomalies

- P-001-T19a The controller pairing agent accepts any peer silently (confirmed in code at HEAD, exploitability unverified until P-001-T3). See the Correction lines in the baseline [handover](handovers/2026-12-03-2329.md).

---
Rules: one or two lines per item. No commit shas, no narrative, no done items, no superseded text. Every item has an ID that resolves to a plan task or an incident. Detail lives in the linked plan.
