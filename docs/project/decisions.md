# Decisions

Lasting decisions, one entry per D-NNN, never reused. Dates are the dates the source documents record (UTC). D-011 and D-012 carry honest caveats about who decided and when; they are kept as recorded. Answered owner questions are copied here and removed from `todo.md`.

Drawn only from decisions the baseline docs record as owner decisions or as established design facts. the parent assigns final numbers. Dates are the dates the source documents record (UTC). Entries marked "plan proposal" in the Source line are not owner approved and are listed in the last section instead, not here.

## D-001 Host companion identity

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D1.

Decision: the Car Thing is a satellite and companion for the owner's PCs and servers, shows host info, can peer into hosts over ssh or WinRM, and the local on-device terminal stays unchanged.

Why: the original non-goal ("no smart-home or Bluetooth-peripheral control") predates the companion idea. Alternative: leave the device a standalone terminal, rejected by the owner.

Revisit when: the companion is cancelled. The `overview.md` non-goal must be amended (P-001-T41).

## D-002 Transports are BLE, USB serial and USB NCM/TCP, interchangeable or simultaneous

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D2.

Decision: the device is the BLE GATT peripheral and the host app is the central; USB serial and TCP over the USB NCM link are the other two transports, usable interchangeably or at the same time.

Why: one transport-agnostic framed protocol and a link multiplexer on both sides. Alternative: BLE only, the research's first recommendation, rejected by the owner.

Revisit when: a gate fails. Plan outcomes are G1 (BLE dropped from v1), G2 (serial dropped, USB means TCP over NCM, Q-004) and Q-015.

## D-003 TypeSpec is the source of truth for the host protocol

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D3.

Decision: TypeSpec emits JSON Schema; golden fixtures in `config/protocol/host/` stay shared tests; Rust and JS types derive from the schema, not from TypeSpec emitters. Only the new host protocol is spec first; the controller and terminal protocols are not retrofitted.

Why: one model for two languages and a CI diff check. Alternative: fixtures and hand written JSON Schema first (the research's cheaper option); it remains the fallback if the toolchain spike fails.

Revisit when: the toolchain spike (P-001-T4) fails.

## D-004 New on-device agent named `hostlink`

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D4.

Decision: a new crate and agent named exactly `hostlink` (directory `hostlink/`, binary `hostlink`, own systemd service, own loopback WebSocket on 8767), using the `bluer` crate with tokio and dbus-rs accepted. It replaces the research name `hostlink-agent` and the option of extending `controller/`.

Why: the controller is a deliberately synchronous crate with no tokio and owns the evdev grab and the only `Agent1`. Alternative: extend `controller/`, rejected.

Revisit when: the `bluer` static cross-build fails (fallback `zbus` GATT or dynamic link).

## D-005 The controller keeps the BlueZ pairing agent and its auto-accept is fixed

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D5.

Decision: `controller/` keeps the `org.bluez.Agent1` pairing agent (BlueZ allows one default agent); its auto-accept of `RequestAuthorization` and `AuthorizeService` is fixed.

Why: a second agent cannot be the default. The fix also closes an existing exposure, see `corrections.md`.

Revisit when: never.

## D-006 Host app is a Rust tray app on Windows, macOS and Linux with unsigned packaging

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D6.

Decision: Rust host app for all three OSes from the start, tray app, `btleplug` central, `sysinfo` metrics, serial and TCP links too, unsigned packages (deb, rpm, tar, exe, msi, pkg, dmg) from a GitHub Actions matrix. Code signing and notarization are a non-goal.

Why: avoids signing accounts and cost; consequences (SmartScreen, Gatekeeper, TCC re-prompts) are accepted and documented in plan 12.3. Alternative: sign and notarize, deferred.

Revisit when: the owner obtains Apple Developer ID or a Windows signing certificate.

## D-007 Hosts are only machines running the host app; the host app is the gateway

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D7.

Decision: no agentless polling. Peer-in works by the host app relaying an ssh, WinRM or ConPTY session to a configured target; free-form shell is wanted; pairing and bonding are the security boundary.

Why: servers need nothing installed. Residual risk (a compromised device drives host shells) is accepted and limited by opt-in, confirm policy, rate limits, audit and revocation (plan section 5).

Revisit when: the threat model changes.

## D-008 Actions: stream-deck style buttons, PC-defined first, device-defined later

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D8 and the old todo backlog note.

Decision: touchscreen buttons for media control and launch application; a HID consumer-control profile for native media keys is wanted but spike-gated (S5). PC-defined actions (host config file synced to the device) ship first; device-defined actions come later and must still resolve to a host-side allow-listed template or need host approval, never carry argv from the device.

Why: keeps the host's allow-list authoritative.

Revisit when: P-001-T29 to T32 ship (device-defined actions), or S5 outcome.

## D-009 Multi-role BLE is an early go or no-go gate

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D9.

Decision: S1b (BT keyboard stays connected while a central uses GATT, bluez#914 risk) runs early with the S0 inventory and the serial spike before design freeze.

Why: if multi-role fails, BLE is the transport that slips and the product stays useful over serial and TCP.

Revisit when: after G1.

## D-010 No Python in the project's applications

Date: 2026-11-30 (UTC). Decided by: owner. Source: P-001, plan decision D10 and O11.

Decision: no Python in shipped applications. TypeSpec and node tooling are acceptable as build-time tooling. The plan reads this as no new Python for the companion; existing Python build and test tooling stays unless Q-011 is answered otherwise.

Why: Python already exists in `build/tools`, `build/checks`, CI and the baked `python3` packages.

Revisit when: Q-011 is answered.

## D-011 UI process model: Chromium kiosk with a loopback WebSocket bridge

Date: 2026-11-14 (UTC, revision date in the ADR). Decided by: recorded in the ADR revision, which flips an earlier Qt/QML recommendation; explicit owner approval is not stated, confirm before accepting. Source: `research/R-001-architecture-decision.md`.

Decision: the device UI is a Chromium kiosk rendering a local web app, with separate agents (controller, terminal) reached over loopback WebSockets, mirroring the stock reference implementation. Native Qt/QML and QtWebEngine are not used.

Why: a live `free -m` on the stock stack showed 152 MB used and 323 MB available with the whole Chromium stack running, which removed the RAM objection to a browser UI. Alternative: Qt/QML, rejected after the measurement.

Revisit when: RAM measurements on the real image contradict the stock figure.

## D-012 Build the OS with yocto-superbird using kas-container

Date: not recorded (earliest dated line in the note is a 2026-11-22 correction). Decided by: owner (implied by the project, not stated). Source: `research/R-013-yocto-build-decisions.md`.

Decision: replace the stock firmware with a from-scratch `yocto-superbird` Yocto build (64-bit `aarch64-unknown-linux-gnu` userspace), built with `kas-container`, never bare `kas`. No prebuilt images exist, so every customization needs a real build.

Why: stock firmware has no real init, package manager or SSH. Pitfall recorded: shipping an armv7 binary builds but fails at `do_package_qa`.

Revisit when: never.

## D-013 Account lockdown model

Date: 2026-11-22 (UTC). Decided by: owner. Source: `archive/plans/user-management-plan.md` (Owner decisions, final).

Decision: sshd enabled; root locked (no ssh, console or autologin); `kiosk` is in `sudo` and `adm` with full sudo asking for its own password; terminal sessions run as `kiosk`; password minimum 12 characters with a generated password offered by default; the kiosk password is 16 random characters generated on the first physical M press, shown once and stored only as a hash. The password-auth delta (`archive/plans/user-management-plan-delta-password-auth.md`) changed the original key-only rule: `kiosk` signs in with its password or an SSH key, every other user is key-only, and no SSH key is baked into the image (read from `reference/ops/users.md` on 2026-12-03). The decision is implemented and host tested but not yet run on a device.

Why: safe to put on a network without a PC to manage accounts.

Revisit when: the on-device verification (P-002-T19) finds a flaw.

## D-014 adb and UART root access are off by default and persisted behind a 30 minute admin unlock

Date: 2026-11-24 (UTC). Decided by: owner. Source: `archive/plans/debug-toggles-plan.md` section 12 (superseded in part), `archive/plans/device-settings-plan.md` section 13.

Decision: adb and UART root autologin are build-flag seeded off; the Device settings menu holds persisted Mode, SSH, ADB and UART rows behind a fixed 30 minute admin unlock (not idle based). adb and uart reseed from the build flags whenever the image id changes; a legacy `boot-role` host is honoured on first boot unless the ADB seed is 1; two boot units plus an sshd.socket gate; ssh off gives a warning note, not a refusal; the Users idle lock is removed; only `Lock now` is added; `usb_role_*` and `debug_*` have no external clients and are deleted without aliases; a generic DEBUG badge shows while live adb or uart is on.

Why: the earlier volatile auto-disable design was superseded by the persisted design. Alternative: auto-disable on session end, replaced.

Revisit when: the device checklist (P-002-T19) fails.

## D-015 HDMI work is not planned

Date: 2026-11-22 (UTC). Decided by: owner. Source: `archive/plans/user-management-plan.md` owner decisions, `research/R-020-hdmi-feasibility.md`.

Decision: HDMI is infeasible and there is no HDMI work.

Why: hardware finding in the feasibility note.

Revisit when: new hardware evidence appears.

## D-016 Package manager decision is deliberately open

Date: 2026-11-27 (UTC). Decided by: owner (deferral). Source: `pkg-manager.md`.

Decision: no updatable package manager is adopted; the image ships a fixed tool set and gets software only through a new image. Options evaluated and parked: Entware on a `/opt` bind mount, micromamba, a self-hosted signed feed. See Q-017.

Why: the trust model of an unsigned feed and the location of `/opt` are unresolved; a path in the root image should be chosen before the next partition change because a geometry change wipes `/var`.

Revisit when: Q-017 is answered.

## Plan proposals awaiting owner approval (not decisions)

The following sit in plan section 2.2 and elsewhere as "design choices made by this plan", not owner decisions. They become D entries only after the owner approves the P-001 plan: one byte stream framing for all links; Noise XX per link with SAS from the final handshake hash; no end to end retransmit; console data as base64 JSON; gateway spawning the host's own `ssh` or `pwsh` under a PTY; `hostlink` as a separate process; pairing coordination through a controller-owned window; separate workspaces for host crates and device crates; no RNDIS function (Windows 10 uses BLE and serial); compact JSON v1 with a binary flag for a later CBOR switch.
