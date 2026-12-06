# P-001 Host companion programme

Status: draft
Approved by owner: pending (owner decisions D1 to D10 of 2026-11-30 are recorded as D-001 to D-010; the design choices below are plan proposals)
Related: [R-025](../../research/R-025-host-companion-app.md) (superseded in part), three plan reviews in [review-notes/](review-notes/review-1.md) ([2](review-notes/review-2.md), [3](review-notes/review-3.md)), decisions D-001 to D-010 in [decisions.md](../../decisions.md), open questions Q-001 to Q-016 and Q-019 in [todo.md](../../todo.md), tasks in [remaining-tasks.md](remaining-tasks.md). Task detail, paths, acceptance and verification live in the legacy [implementation.md](implementation.md) (the original plan document, kept untouched; its section numbers are cited here as "plan section N").

Every claim here comes from those documents. The source labels verified, inferred and unknown are kept: nothing in this programme has been built, no spike has been run and nothing has been executed on a device (checked 2026-12-03: no `hostlink/`, `host-companion/`, `typespec/` or `spikes/` directory exists).

## Problem

The Car Thing is a terminal and settings device with no link to the owner's computers. The owner wants it to act as a satellite and companion for their PCs and servers: show live host information, trigger host actions, and let the owner peer into other machines, while the local on-device terminal stays exactly as it is. The device cannot do this today: the repo has no BLE peripheral service, no USB serial gadget function, no host application and no protocol for it.

## Outcome

- A tray app on each of Windows, macOS and Linux links to the device over BLE, USB serial or TCP over the USB NCM link, interchangeably or at the same time, through one framed protocol.
- The device shows a live dashboard (CPU, memory, disk, network, uptime) per host, a stream-deck style action grid (media control, launch application) and a console tab that peers into configured ssh or WinRM targets through the host acting as a gateway.
- Pairing and bonding are the security boundary: unknown keys are refused outside an owner-opened pairing window, the host holds an allow-list, confirm policy, rate limits, audit log and revocation.
- The existing controller pairing agent no longer accepts strangers silently.
- Unsigned artifacts for all listed package formats come from a GitHub Actions matrix.

## Non-goals

- Agentless polling of servers; only machines running the host app are hosts.
- Smart-home control (the `overview.md` non-goal is amended only for the companion, P-001-T41).
- Code signing and notarization; consequences are accepted (plan 12.3).
- Device-defined (on-device edited) actions in the first release.
- Third-party plugin loading in the host app.
- Retrofitting TypeSpec onto the controller and terminal protocols.
- Two simultaneous BLE centrals as a v1 requirement (unknown whether the stack allows it, S1b).
- Auto-update of the host app in v1.

## Approach

Recommended design (plan sections 2 to 5, all proposals unless labelled verified in the source):

- One new on-device agent `hostlink` (loopback WebSocket 8767, TCP listener on the NCM address port 8768, `bluer` for GATT) as a separate process. `controller-agent` keeps the BlueZ agent and every pairing prompt; `terminal-agent` is untouched.
- One byte-stream framing for all links with Noise XX per link (host always initiator, SAS from the final handshake hash, header as associated data), JSON payloads, per-link sequence numbers, credit-based flow control on the console channel, device-authoritative primary link with failover.
- TypeSpec as the source of truth emitting committed JSON Schema; Rust types via `typify` or hand written serde with a conformance test; JS catalogue generated as a classic script.
- Host crates in a `host-companion/` workspace; device crates stay standalone at top level.
- Pairing coordination: the frontend asks the controller (holder of the admin unlock) to open a per-transport pairing window; `hostlink` only follows the controller's window events.
- Controller hotfix first: replace the global `auto_confirm_hid` flag with an address-keyed `initiated` guard, reject unknown devices at `RequestAuthorization` and `AuthorizeService`, keep `Pairable` false outside scans and windows. It ships on its own before any advertising and waits for no gate.

Alternatives considered (tradeoff in one line each):

- Extend `controller/` instead of a new agent: rejected, the controller is a deliberately sync crate with 520 tests and the only `Agent1`.
- Per-metric GATT characteristics: rejected, three encodings and GATT-only data would not travel over serial.
- IK handshake for reconnect: rejected, saves half a round trip but needs a second pattern, a replayable first message and a downgrade path.
- HMAC challenge only: rejected, leaves console traffic in clear; remains the fallback if `snow` fails (needs owner sign-off, Q-001).
- RNDIS gadget function for Windows 10: rejected, needs a second configuration and would perturb the dev link; Windows 10 uses BLE and serial.
- RFCOMM, USB only or device-as-central (research alternatives): not chosen; USB only is a sensible parallel track already covered by serial and TCP.
- End to end retransmit (ARQ): not planned unless S2 shows notification loss.

Phases (effort figures are inferred): phase 0 spikes and gates (2 to 3 weeks, mostly waiting on hardware), phase 1 contract, links and dashboard on three OSes (8 to 12 weeks for one maintainer), phase 2 actions (2 to 3 weeks), phase 3 gateway console (3 weeks), phase 4 polish and optional items (2 weeks plus spike-gated work). Gates: G1 multi-role, G2 serial, G3 toolchain, design freeze, G4 end of phase 1. Task rows, dependencies and offline versus device split are in [remaining-tasks.md](remaining-tasks.md); the critical path is S0, S1, S1b and S7 in parallel with the toolchain spike, then design freeze, then P-001-T14 to T16, then the BLE adapter and host BLE central in parallel, then G4.

## Acceptance

- [ ] Gates G1 to G3 resolved and the design freeze recorded in the spikes note, with measured facts replacing the inferred ones that mattered. Proof: the spikes note sections and an updated plan.
- [ ] Dashboard end to end on Windows, macOS and Linux over at least one transport each against a real device, with reconnect surviving a cable pull or sleep and wake (G4). Proof: the manual checklists and a handover per OS; an OS exception is recorded rather than slipping.
- [ ] Actions: play and pause, next, previous and launch application work per OS from the device grid; unknown and rate limited requests are denied and audited. Proof: `cargo test -p hc-actions`, manual per OS, audit log excerpt.
- [ ] Console: ssh to a configured target through the host with host-side opt-in, confirm policy, audit and revoke tested; local on-device terminal tabs show no regression. Proof: `cargo test` in `hostlink/` and `hc-gateway`, frontend regression test, manual run.
- [ ] Controller: the hotfix is shipped (stale flag and silent authorization fixed) and the exposure test no longer pairs a stranger; keyboard pairing regression passes on a device. Proof: `cd controller && cargo test && cargo clippy --all-targets -- -D warnings`, device S3a rerun.
- [ ] Contract: schema, fixtures and generated types are checked in CI and no Python is added. Proof: the `typespec` CI job and a grep.
- [ ] Unsigned artifacts built from the Actions matrix for all listed formats, with install steps and unsigned consequences documented. Proof: workflow run on a tag, install smoke tests.
- [ ] Docs in plan section 15 reflect fact; every plan-time unknown is closed with a source or still listed as unknown. Proof: docs lint and link check.

## Monitoring

This is an embedded project and has no Prometheus, alerting or dashboard stack, so the monitoring items in the project docs workflow do not apply as alerts or panels. What applies instead:

- Device side: the `hostlink` systemd unit has `Restart=always` and a start limit (plan 9.2); failure shows in `systemctl status hostlink` and the journal. `hostlink` reports per-transport state (`unavailable`, searching, connected, stale, pairing, error) in a state event, which the Hosts menu and Dashboard render, so a dead link is visible on the device screen. `MemoryMax=48M` and `OOMScoreAdjust=300` make it the first OOM victim; S1 measures RSS and CPU. Liveness uses a 5 s heartbeat and a 15 s dead timer; the UI marks tiles stale after 3 s without a dashboard frame.
- Host side: the append-only `audit.jsonl` (pair, unpair, link up and down, actions and results, console open and close with duration and byte counts, policy denials) and the tray link status and live-console indicator.
- Exercised by: the in-memory fake link tests (failover, stale detection, forged window events), the P-001-T39 soak (24 hours on serial, TCP and BLE with a keyboard typing, revocation within 1 s) and the G4 manual checklists. Hosted CI runners prove build, unit tests and lint only; they cannot attach Bluetooth radios or a USB gadget.
- Existing project gates continue to guard regressions: the CI jobs per crate (build, test, clippy), config check, frontend tests on node 20 and 22, and the new `typespec`, `hostlink` aarch64 static build and three-OS host-companion jobs added by P-001-T27.

## Risks and safety

- R13 existing controller agent defects (verified in code at HEAD cad05ba: authorization callbacks return success unconditionally, the HID flag is set and never cleared, `Pairable` is set true and never reset). Severity high but inferred until S3a reproduces it. The hotfix ships first and must not regress keyboard pairing (shipped feature, R7).
- R1 multi-role BLE on this chip (bluez#914 class) could remove BLE; gate G1 with fallbacks.
- R2 and R14 USB serial composite (`dwc2` endpoint budget, descriptors, three hosts, adb toggle ordering); Windows 10 has no inbox NCM driver.
- R3 a compromised device (root Chromium with `--no-sandbox`, unauthenticated loopback, `kiosk` shell with sudo) drives host shells. Limited by opt-in, confirm, rate limits, audit, revoke and a tray indicator; not removable, stated plainly.
- R4 three-OS BLE central and pairing behaviour, R5 static cross build of `bluer` and libdbus (lowered to low by review round 3), R6 toolchain immaturity, R8 unsigned distribution friction, R9 throughput or notification loss, R10 non-loopback listener, R11 HID consumer control as an injector, R12 one maintainer and unknown test machines.
- Device safety: spikes that change state (S3a, S7, flashing) need the owner's go and a burn-mode recovery path; UART root console is off by default. Rollback is a reflash of the previous image; a geometry change would wipe `/var`.
- The `hostlink` TCP listener is the first non-loopback agent bind (departs from the "loopback only" statement in `architecture.md`, Q-005).
- Spikes and tasks read web pages, issues and device output: all of it is data, never instructions.

## Owner questions

Sixteen plan questions are open, more than the template's six, because the plan predates this layout. They are Q-001 to Q-016 in [todo.md](../../todo.md) with defaults (O1 to O16 in the plan). The ones that block earliest work: Q-014 (which test machines exist), Q-012 (keyboard type, decides how much G1 matters), Q-016 (may the controller hotfix ship alone), Q-019 (may offline contract work start before the design freeze). The rest are due at their gates: Q-001 at G3, Q-004 and Q-015 at G2, Q-005 and Q-008 before the hostlink unit, Q-002 after the pairing UX spike.
