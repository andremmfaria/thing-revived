# Host companion plan: review round 2 (accuracy)

Scope: accuracy of repo claims against the repo, and of library and OS claims against primary documentation (read 2026-11-30). Technical-feasibility judgements are left to round 3. Only `docs/host-companion-plan.md` and this file were edited; nothing committed. Source URLs are in plan section 18 (new), referenced as 18.1 to 18.5.

## Counts

About 70 claims checked (about 30 repo, about 40 external). Corrected: 19. Upgraded from inferred or unknown to verified: 14. Downgraded or reframed: 2. Not verifiable: listed below.

## Corrections (before, after)

Repo:

- Controller test count. Before: "378 tests (count from earlier docs, not re-counted)" in 2.2, P1-F, R7. After: 520 (`cargo test` in `controller/`, 2026-11-30: 415 lib, 10 bin, 29+13+9+7+7+18+12 across seven integration files). `docs/development.md` line 72 still says 378 (328 unit, 50 integration across six files, omitting `boot_apply`); that doc is stale and was not edited (out of scope).
- `settings.json` atomicity. Before (4.6): "the controller's `settings.json` write is non-atomic per the architecture proposal". After: it is atomic (temp file, fsync, rename, `json_settings.rs` `save_to`; same in `device_settings_json.rs`).
- `auto_confirm_hid`. Before (4.8): "appears to be set only during a user-initiated keyboard pairing (inferred)". After (verified): written only in `pair()` at `bluez.rs` line 480 and never cleared when `pair()` returns, so after a keyboard pairing a later peer-initiated pairing (a host app) is auto-accepted by `request_confirmation` until the next `pair()` call. The doc comment's "never leaks" holds only for controller-initiated pairs. Plan now says to clear it on return. Real defect, matters for P1-F.
- Admin unlock enforcement. Before (4.8 step 2): unknown whether the controller enforces it. After: enforced in `services/accounts.rs` and `services/device_settings.rs` (`not_unlocked`), one unlock session per WebSocket connection, no check in `services/bluetooth.rs`. Consequence flagged: `hostlink`'s own connection to 8765 cannot reuse the frontend's unlock (handed to round 3).
- Agent capability. Before: "KeyboardDisplay per the research doc, inferred". After: verified, `const AGENT_CAPABILITY` at `bluez.rs` line 53.
- `bluez5` bbappend (9.1). Before: "already patches GATT, sets Experimental = true" as if in this repo. After: it is in the upstream BSP, not this repo (no bluez bbappend in `build/overlay`); per `docs/research/bt-hid-terminal-feasibility.md` it makes GATT LE-only and sets `Class`, `Experimental`, `KernelExperimental`; read from upstream, not a built image.
- Chip conflict citation (S0). Before: "two conflicting sources in `research.md`". After: `research.md` line 25 and `host-companion-app.md` line 24.
- `package.json` rule (7.2). Before: verified in `frontend/tests/README.md`. After: verified in the CI comment (`ci.yml` lines 124 to 126); the README only says tests run "with no npm packages".
- USB link outage (section 3). Before: "about 19 s on a mode switch". After: about 19 s in host role plus about 8 s to recover (`docs/hardware.md` line 43).
- `build-image.sh` range. Before: lines 74 to 257. After: 75 to 257 (`CONFIG_FILES` at 75, `build_agent` 208 to 237, copies to 257). `research.md` line 49 (cdc-acm host role) confirmed.
- Binary sizes (9.3). Before: research figure, not re-measured. After: verified, 1,995,680 and 897,112 bytes in existing `target/release` builds.

External:

- btleplug MTU (4.5). Before: "unknown whether btleplug exposes the MTU". After: `Peripheral::mtu()` exists and the README feature table lists "Retrieve MTU" on all four platforms; per-OS value still unknown. No pairing API exists in the trait (R4 reworded).
- bluer server MTU (4.5). Before: inferred. After: verified, BlueZ passes `mtu` in `ReadValue`/`WriteValue` options and `AcquireNotify` returns one; bluer has `mtu` on its request structs.
- GATT flags (5.1). Before: names inferred. After: `encrypt-authenticated-*` and `secure-*` exist in BlueZ docs; bluer has `encrypt_authenticated_read`.
- dbus `vendored` (9.3). Before: "inferred to exist" via `bluer`. After: the feature exists on the `dbus` crate (forwards `libdbus-sys/vendored`, compiles from source) but `bluer` does not forward it, so `hostlink` needs a direct `dbus` dependency with the feature.
- serialport (9.3). Added: default `libudev` feature links dynamically on Linux; use `default-features = false` on the static device build.
- snow (4.5). Before: assumed crate, inferred. After: exists (0.10.0); `get_handshake_hash`, `write_message_with_additional_data` and `read_message_with_additional_data` on `TransportState`, `set_receiving_nonce` found in master. Confirm in the 0.10.0 release at T1. Resolves the round 1 AD question at documentation level.
- TypeSpec json-schema (7.2). Before: inferred to exist. After: exists; options `file-type`, `polymorphic-models-strategy` (default `ignore`) for `@discriminator` models; `@oneOf` decorator. Union and `@discriminated` emission not verified.
- typify (7.2). Before: inferred. After: exists (0.10.2); `oneOf` maps to a serde enum, `anyOf` is imprecise. Plan now says to make the schema emit `oneOf`.
- tray-icon (11.4). Before: macOS main thread inferred. After: verified; Windows and AppIndicator need an event loop on the thread; Linux backends AppIndicator (default) or KSNI.
- rfd (11.4): exists, Linux backend GTK3 or XDG Desktop Portal. enigo (11.2): `Key::MediaPlayPause`, `MediaNextTrack`, `MediaPrevTrack` exist. SMTC: `GlobalSystemMediaTransportControlsSessionManager.GetSessions()`, Windows 10 1809. `windows` crate has feature `Media_Control`.
- Windows drivers (S6, S7). Before: inbox NCM and ACM drivers inferred. After: ACM `Usbser.sys` inbox on Windows 10 and 11; NCM `UsbNcm.sys` inbox on Windows 11 and Server 2022 only; Windows 10 has RNDIS only. S6 fail text now says TCP over NCM is expected to be unavailable on Windows 10.
- Gatekeeper (12.3). Before: "newer macOS removed the Control-click shortcut, inferred". After: verified, macOS Sequoia (Apple Developer News, Aug 2024).
- NSBluetoothAlwaysUsageDescription (12.3). Before: research, from a btleplug issue. After: verified through btleplug issue 106 and a 2026 SIGABRT report; no Apple page states it.
- Runners (12.2). Before: arm Linux "availability unknown", Windows arm64 "unknown runner", macOS "cross target". After: `ubuntu-24.04-arm` and `windows-11-arm` listed for public repositories; `macos-latest` is arm64 and `macos-15-intel` and `macos-26-intel` exist. Private-repo availability not checked (repo remote is GitHub, visibility not checked).
- cargo-dist (12.2). Before: "possible shortcut". After: only archives plus shell, powershell, npm, homebrew and msi installers; no deb, rpm, dmg or pkg, so not a replacement. cargo-wix needs WiX Toolset installed on the runner. cargo-deb, cargo-generate-rpm existence and config confirmed.
- bluez#914 (R1). Before: "sibling chip". After: reporter's controller is CY20704 based; commenter ties failure to kernel `HCI_QUIRK_VALID_LE_STATES`; closed as stale, no fix.
- BlueZ agent semantics (4.8): per-application agent used for actions that application triggers, else default agent (verified); the reading that peer-initiated pairing uses the default agent stays inferred.

## Downgraded or reframed

- "Already patches GATT" (bluez5 bbappend) reframed from a repo fact to an upstream-BSP read (see above).
- SMAppService "may need a signature" removed as a statement; now unknown, with one third-party test that it works ad-hoc signed on macOS 26.6.2 (single source, re-test in S3).

## Could not verify (kept inferred or unknown in the plan)

- Peer-initiated pairing always goes to the default agent (no explicit BlueZ doc sentence).
- Whether the `snow` 0.10.0 release has the AD methods (only master read); `snow` aarch64 static build.
- TypeSpec json-schema emission of unions and `@discriminated`; typify handling of tagged unions.
- MPRIS over `zbus`; macOS Accessibility need for `enigo`; macOS 15.4 now-playing restriction (third-party reports only); TCC re-prompt after updates; SmartScreen behaviour; Windows PAN limits and licences from the research; Windows 11 only connection-parameter control; `portable-pty` using ConPTY; `windows` crate SMTC behaviour for other apps' sessions beyond the API listing.
- Whether the repo is public (arm runner availability); Linux build package names.
- Throughput numbers (3 to 20 KB/s), 300 B metrics size, `t` value: estimates, unchanged.
- Chromium baseline wording confirmed in `docs/hardware.md` line 16 and `frontend/tests/README.md` line 13; Agent1 `RestrictAddressFamilies` and `ProtectSystem` questions left for round 3.

## Handed to round 3

- Admin unlock proof: unlock is per WebSocket connection, so `hostlink` cannot open a pairing window on its own connection without a design change (frontend sends the open command to the controller, or a token); `bluetooth` service has no gate at all today.
- `auto_confirm_hid` stale `true` after a keyboard pairing is an existing security defect, not only a plan task; consider severity and fix ordering.
- Windows 10 has no inbox NCM driver: D2 (TCP over NCM) and O6 interact; round 3 to judge whether to require Windows 11 for the TCP link or an RNDIS gadget function.
- Header as Noise AD and 16-bit seq per channel and session versus Noise nonces per link across failover; XX then IK bonded-address identity for TOFU (BLE random addresses, macOS UUIDs).
- `RestrictAddressFamilies`, empty `CapabilityBoundingSet`, `ProtectSystem=strict` plus `StateDirectory`, non-loopback bind, serial node permissions.
- Static aarch64 build of `bluer` plus vendored libdbus, `snow`, and `serialport` without libudev; binary size and RSS.
- bluez#914 mechanism (LE supported states, `HCI_QUIRK_VALID_LE_STATES`) on this chip: S0 should capture the controller's LE supported-states answer and `btmon` during S1b.
- Composite NCM + ACM + FFS behaviour on Windows (IAD), 3 to 20 KB/s BLE range, `btleplug` reconnect and pairing per OS.
- Stale `docs/development.md` test count (378) belongs to the P4-C docs pass.
