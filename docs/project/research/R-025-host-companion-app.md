# Host companion app over Bluetooth: design and feasibility

Research date: 2026-11-29. Status: research only, nothing built, nothing run on a device or on the devel host. Every claim is labelled **verified** (with source), **inferred** (reasoned, not observed) or **unknown** (searched, not found). Repo facts come from reading files in this repo; web facts come from pages fetched on 2026-11-29 (dates noted where the page gave one). Source text was treated as data only.

## 1. Executive summary

**Recommendation:** use one BLE GATT link with the Car Thing as the **peripheral/GATT server** and the desktop app as the **central/GATT client** on all three OSes. Carry a single framed message channel (a Nordic-UART-like RX/TX pair plus a small read-only info characteristic), not one characteristic per metric. Build the host app in **Rust** (btleplug + sysinfo + tray-icon, Tauri only if a settings window is wanted), and the on-device side as a **new Rust agent** (`hostlink-agent`, GATT server over zbus, loopback WebSocket to the kiosk), leaving `controller/` as the sole owner of the BlueZ pairing agent.

- A 1 Hz dashboard is about 0.3 KB/s. BLE handles it with two orders of magnitude to spare, even at the default 23 byte MTU (inferred from the MTU arithmetic in section 3).
- Only BLE has a first-party central API on Windows, macOS and Linux that needs no admin rights, no driver and no host-side server role. PAN fails because Windows cannot be a NAP server. RFCOMM needs Classic bonding and macOS support is IOBluetooth client only. L2CAP CoC has no Windows API (see section 3 for sources and confidence).
- **Reduced terminal** should mean: the on-device local shells stay exactly as they are (zero Bluetooth cost), and the host link adds an output-mostly "host console" view of allow-listed host commands. A full host shell over the link is not recommended: it makes a lost device equal to remote code execution on the host (section 7).
- **Security core:** LE Secure Connections bonding with numeric comparison on the device screen, characteristics that require an authenticated encrypted link, and a host allow-list in which the device only ever sends opaque action IDs, never commands, paths or arguments.
- **Biggest unknown:** whether this Car Thing's BT chip and the BlueZ build can advertise and act as a GATT peripheral while the same radio is a central or HID host for a keyboard. Repo docs give two conflicting chip identities (BCM20703A2 vs CYW20706), and a BlueZ issue on a CY20704-based controller shows central plus peripheral concurrency failing (section 4). This is spike S1.
- **Scope conflict to resolve first:** `docs/project/reference/architecture/overview.md` lists "no smart-home or Bluetooth-peripheral control" as a non-goal and `competitor-features.md` calls "no PC dependency" a non-negotiable constraint. A desktop companion is optional-add-on, not a dependency, but the owner should confirm it fits (section 11).
- **Effort:** phase 0 spikes S, MVP dashboard L, actions M, reduced terminal M. Total about 6 to 9 focused weeks for one maintainer (inferred).
- **Main alternative:** BT Classic RFCOMM for everything. Higher throughput and simpler byte-stream semantics, but worse macOS and Windows UX and a Classic bonding model (section 3 and section 10).

## 2. What already exists in the repo (verified against files)

| Fact | Source |
|---|---|
| SoC Amlogic S905D2, 800x480 touch, 7 gpio keycodes, knob on `REL_HWHEEL`, ~488 MB RAM | `docs/project/reference/device/hardware.md` |
| BSP is yocto-superbird, mainline-style kernel `7.0.2-superbird`, u-boot 2026.07; README names a "small patch stack for panel, BT, touchscreen, rotary encoder" | `docs/project/reference/device/hardware.md`, `build/overlay/.../thing-revived-uhid.cfg` comment, https://github.com/JoeyEamigh/yocto-superbird (fetched 2026-11-29) |
| BT chip identity is **unresolved**: BSP README says BCM20703A2, a community teardown photo says Infineon CYW20706UA2KFFB4G (Broadcom BCM20706); both are Classic+LE combo, no Wi-Fi silicon | `docs/project/research/R-004-control-surface-research.md` section 1.1 |
| bluez5 bbappend: patch making GATT LE-only (drops BR/EDR ATT PSM 31 and GATT SDP records, an iOS AMS/ANCS fix); `main.conf` gets `Class = 0x7c0000`, `Experimental = true`, `KernelExperimental = true`. This implies the BSP author already ran GATT services toward a phone | `docs/project/research/R-008-bt-hid-terminal-feasibility.md` section 1, `bt-peripheral-pairing-workflow.md` |
| bluez5 PACKAGECONFIG includes `hid-profiles`, `hog-profiles`, `network-profiles`, no `--plugin` restriction in the built unit | `bt-peripheral-pairing-workflow.md` (read from a real build tree) |
| BlueZ version on the device image: not recorded in the repo | **unknown**; read it from the recipe or `bluetoothd -v` in spike S0 |
| Controller is layered Rust, `zbus = "4"` blocking, no tokio, sync `tungstenite` WebSocket on 127.0.0.1:8765, registers `org.bluez.Agent1` with capability `KeyboardDisplay`, forwards `bt_pairing_confirm_request` (with passkey) to the UI | `controller/Cargo.toml`, `controller/src/adapters/bluez.rs`, `config/protocol/controller/event.bt_pairing_confirm_request.json` |
| Agent **auto-accepts** `RequestAuthorization` and `AuthorizeService` (comments say so) | `controller/src/adapters/bluez.rs` lines 140 to 160 |
| Terminal agent: PTY relay on 127.0.0.1:8766, runs as `kiosk` (sudo, adm), no auth, loopback is the access control | `docs/project/reference/architecture/architecture.md` |
| Wire contract is golden JSON fixtures in `config/protocol/{controller,terminal}/`, read by Rust and JS tests. TypeSpec was only **proposed** in `docs/project/research/R-014-architecture-proposal-controller.md` to `R-016-architecture-proposal-frontend.md`; no TypeSpec files exist in the repo (grep found only prose) | `config/protocol/README.md`, `R-014-architecture-proposal-controller.md` |
| Kernel fragments in this repo: only `CONFIG_UHID=y` (and a wifi fragment). All other CONFIG_BT_* values come from upstream defconfig and are not recorded | `build/overlay/recipes-kernel/linux/`; BNEP, RFCOMM, LE L2CAP ECRED state is **unknown** |
| Image: root slots 770 MiB; first build measured 571.7 MiB root content at 650 MiB slots; checker budget is 640 MiB used; projected headroom to the slot 198 MiB (projection, 770 layout not yet built). Release binaries on the host build dir: controller-agent 2.0 MB, terminal-agent 0.9 MB (host-arch `release/`, aarch64 size not checked) | `docs/project/reference/dev/development.md`, `ls controller/target` |
| Frontend: classic scripts, no modules. Docs disagree on the browser: `architecture.md`/`hardware.md` say Chromium 147 verified on the device 2026-11-22; a correction note in `research.md` section 2.2 still says Chromium 68. Syntax guard keeps a Chromium 68/69 baseline either way | `docs/project/reference/architecture/architecture.md`, `docs/project/research/R-004-control-surface-research.md`, `frontend/tests/syntax-guard.test.js` |
| USB: boots in device mode with CDC-NCM (`10.42.1.x`), SSH as `kiosk`; link drops about 19 s when switching host/device | `docs/project/reference/device/hardware.md` |
| Account model: root locked, `kiosk` admin, `pam_faillock` 5 tries / 600 s, 30 min Device-settings unlock, hold-to-confirm destructive actions, loopback-only agents | `docs/project/reference/ops/users.md`, `docs/project/reference/device/hardware.md` |
| Non-goal: "No smart-home or Bluetooth-peripheral control" | `docs/project/reference/architecture/overview.md` |
| Existing prior art notes on Nocturne and DeskThing | `docs/project/research/R-006-competitor-features.md` |

The task brief says Chromium 69. The repo says 147 verified, with a conservative 68/69 syntax baseline. This document assumes the frontend keeps the conservative baseline.

## 3. Transport options (question 1)

### 3.1 Roles per OS

| OS | Device role | Host role | Notes |
|---|---|---|---|
| Windows 10 1709+/11 | GATT server + LE advertiser | GATT client (central) via WinRT | Verified central works with btleplug (https://github.com/deviceplug/btleplug, README table) |
| macOS 10.15+ | GATT server + LE advertiser | GATT client via CoreBluetooth | Verified; macOS cannot use Classic RFCOMM through CoreBluetooth (see below) |
| Linux (BlueZ) | GATT server + LE advertiser | GATT client via BlueZ D-Bus | Verified via btleplug `bluez-async` backend |

The reverse (host peripheral, device central) is technically possible: Windows has `GattServiceProvider` (https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/gatt-server, verified, requires the `bluetooth` capability and blocks DIS/GATT/GAP/SCP services), macOS has `CBPeripheralManager` and Linux has BlueZ. It is a worse fit: it needs the host to advertise (foreground and adapter-capability caveats, not researched), and it puts the central role on the device, which already acts as a HID host to a keyboard, the exact multi-role case flagged in section 4. Not recommended.

### 3.2 Comparison

Throughput numbers below are **inferred** from the MTU/PDU arithmetic in https://docs.simpleble.org/learn/mtu-and-throughput (verified rules: default ATT MTU 23, 3 byte ATT header, 251 byte PDU with Data Length Extension, writes with response cost one round trip each) combined with assumed connection intervals of 15 to 50 ms and 1 to 2 packets per event. They are not measurements. Spike S2 replaces them.

| Transport | Throughput / latency (inferred) | 1 Hz dashboard | Terminal stream | Pairing and security | Windows | macOS | Linux |
|---|---|---|---|---|---|---|---|
| **BLE GATT custom service** (notify + write-without-response) | MTU 247: 244 B payload; about 3 to 20 KB/s sustained, 15 to 100 ms latency. At default MTU 23: 20 B per packet, about 0.7 KB/s | Trivial (about 0.3 KB/s) | Workable for text (keystrokes tiny, output bursts of 2 to 5 KB per screen redraw take 0.2 to 1 s) | LESC, numeric comparison possible, per-characteristic encrypt/authenticated flags (BlueZ GattCharacteristic flags) | Central works; pairing via Settings UI or app custom pairing; Windows 11 adds preferred connection parameters (verified class exists, 22000+, https://learn.microsoft.com/en-us/uwp/api/windows.devices.bluetooth.bluetoothlepreferredconnectionparameters) | Central works; no pairing API, OS prompts on first protected access (https://bleak.readthedocs.io/en/latest/backends/macos.html); needs `NSBluetoothAlwaysUsageDescription` | Central works |
| **BLE HID over GATT (HOGP)** as media/consumer-control device | Tiny reports, low latency | n/a (no data channel) | n/a | Standard HoG pairing; OS treats device as a keyboard/remote | Windows 11 lists HID 1.1.1 (https://learn.microsoft.com/en-us/windows-hardware/drivers/bluetooth/general-bluetooth-support-in-windows) | Inferred works | Inferred works |
| **Classic RFCOMM / SPP** | Inferred 100 to 200 KB/s class, low latency | Trivial | Best of all options | Classic SSP bonding, separate from LE bonds | Windows 11 lists RFCOMM and SPP (same MS page); app client API not read in detail | CoreBluetooth is LE only; client channels only through legacy IOBluetooth (https://github.com/eugenehp/webbluetooth/blob/main/PLATFORMS.md, third-party, medium confidence; Apple archive doc confirms IOBluetooth has user-level RFCOMM objects) | Fine (BlueZ ProfileManager1) |
| **BT PAN (BNEP)** | IP speeds, inferred 50 to 200 KB/s | Trivial | Full ssh/WebSocket | Classic bonding plus IP exposure | **Fails**: Windows is PANU only (client); Microsoft's own page only describes joining a hotspot as a client (https://support.microsoft.com/en-us/windows/hardware/bluetooth/connect-to-a-bluetooth-network-in-windows); an old SO thread says no NAP on Microsoft/Widcomm/Toshiba stacks (https://stackoverflow.com/questions/25875409, 2014, weak) | **Unknown** (not found) | NAP works but drags in NetworkManager sharing or `bt-network`; BlueZ issue 297 documents NAP reconnect problems (cited in `research.md`) |
| **L2CAP CoC** | Similar to GATT but fewer headers, inferred 10 to 40 KB/s | Fine | Good | Same LE bond | **No API** per third-party table (webbluetooth PLATFORMS.md, medium) | CBL2CAPChannel exists (https://developer.apple.com/documentation/corebluetooth/cbperipheralmanager/publishl2capchannel(withencryption:)); client side verified by the same table | Works |
| **USB CDC-NCM (existing)** | Ethernet class, ms latency | Trivial | Full ssh/WebSocket | Link-local, `kiosk` SSH, no radio pairing | Host needs an NCM driver (Windows 10 1903+ ships one, inferred, unverified) | Inferred works (CDC-NCM class driver); not verified | Works (`cdc_ncm`) |

**Verdict:** BLE GATT is the only radio option with a first-party central API on all three hosts and no Classic bonding. L2CAP CoC loses on Windows. PAN loses on Windows (and unknown on macOS). RFCOMM is the throughput winner but is the weakest on macOS and adds a second bond type. USB CDC-NCM is already built and is the right **complement** for a desk setup (cable present, power present): the same protocol can run over a loopback-style TCP socket on the NCM link, which also gives a high-bandwidth path for the terminal (phase 3b).

### 3.3 Chip and stack: can the device be a GATT peripheral while doing other BT roles?

- **BlueZ side, verified:** GATT servers are registered through `GattManager1.RegisterApplication` and advertisements through `LEAdvertisingManager1.RegisterAdvertisement` (https://bluez.readthedocs.io/en/latest/gatt-api/, https://github.com/bluez/bluez/blob/master/doc/org.bluez.GattManager.rst, https://bluez.readthedocs.io/en/latest/advertising-api/). The adapter exposes `SupportedInstances`, `SupportedSecondaryChannels` (1M/2M/Coded) and `SupportedCapabilities`, so the real limits are readable at runtime (https://raw.githubusercontent.com/bluez/bluez/master/doc/org.bluez.LEAdvertisingManager.rst).
- **GATT as peripheral on this BSP:** **inferred yes**. The BSP's own bbappend patches GATT for an iOS AMS/ANCS issue, which only makes sense if the BSP author ran this device as a GATT peripheral toward a phone (Nocturne's iAP2/ANCS features say the same, `competitor-features.md`). Not observed by us on this image: **unknown** until spike S1.
- **Concurrent roles, risk:** bluez/bluez#914 (opened 2024-07-29, closed stale 2025-07-21) reports a **CY20704-based** controller (same Cypress/Infineon 2070x family as the two candidate chips) that could not be central and peripheral at once on BlueZ 5.64 and 5.66. A commenter traced it to BlueZ requiring both the controller's `LE Read Supported States` answer and the kernel quirk `HCI_QUIRK_VALID_LE_STATES` before it enables multi-role (https://github.com/bluez/bluez/issues/914, verified, but a different board and kernel). Whether the Car Thing's kernel sets that quirk is **unknown**. Impact: if the user's keyboard is an LE HOGP device (device = central) while the host link is up (device = peripheral), one of them may fail. A Classic (BR/EDR) keyboard plus an LE peripheral link is a different transport pair and is **inferred** to be fine, but also needs S1.
- **Two connections at once as peripheral (two hosts):** not verified; treat as one active host at a time in v1.

### 3.4 Per-OS pitfalls

| OS | Pitfall | Status |
|---|---|---|
| macOS | No explicit pairing API; the OS prompts the first time a characteristic needing authentication is accessed, and the call can block until the user answers (set generous timeouts) | Verified, bleak docs |
| macOS | Devices are addressed by a per-host UUID, not a MAC, valid only on the Mac that scanned it | Verified, bleak docs and webbluetooth |
| macOS | Missing `NSBluetoothAlwaysUsageDescription` makes the process abort (SIGABRT) on first BLE use; CLI helpers need an embedded Info.plist | Verified from btleplug issue 106 and two fetched PR titles (warp, TwinDesk); mechanism is standard TCC |
| macOS | Apple publishes accessory advertising/connection guidelines; QA1931 says advertise at 20 ms for at least 30 s, then only at listed intervals (152.5, 211.25, 318.75, 417.5, 546.25, 760, 852.5, 1022.5, 1285 ms) or discovery gets slow (https://developer.apple.com/library/archive/qa/qa1931/_index.html, verified). Connection interval limits live in the linked design guidelines, not fetched | Advertising verified; connection numbers **unknown** |
| macOS | btleplug CoreBluetooth reconnect bugs: "peripheral can't be used after reconnect" (issue 413, open, 2024-12) | Verified issue exists; fixed or not in 0.13.5 **unknown** (changelog 0.13.3 fixes concurrent connect/disconnect hangs) |
| macOS | Reading "now playing" through private MediaRemote is blocked for ordinary apps since 15.4 (needs `com.apple.` bundle id); play/pause/skip commands still work. Workaround runs a helper inside `/usr/bin/perl` (mediaremote-adapter, BSD-3-Clause), explicitly fragile | Verified (https://egemertbalcik.com/notes/now-playing-apps-macos-15-4/, updated 2026-11-03; https://github.com/ungive/mediaremote-adapter) |
| Windows | Windows reports MTU through `GattSession.MaxPduSize` and fragments larger writes automatically (https://learn.microsoft.com/en-us/uwp/api/windows.devices.bluetooth.genericattributeprofile.gattsession.maxpdusize) | Verified |
| Windows | Windows 11 can request throughput-optimised connection parameters; Windows 10 cannot (class introduced in 10.0.22000.0) | Verified |
| Windows | Custom pairing lets an app take part in pairing and choose supported kinds (`DevicePairingKinds`) | Verified existence (https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/pair-devices, https://learn.microsoft.com/en-us/uwp/api/windows.devices.enumeration.devicepairingkinds); numeric-comparison support per kind **inferred** |
| Windows | Keeping a GATT connection open without an app-held session can drop it; hold the session | **Inferred** (standard WinRT behaviour, not re-verified here) |
| Windows | PAN NAP not available | Verified (Microsoft page) + weak SO |
| Linux | BlueZ is the central too; btleplug links `libdbus` through the `dbus` crate (verified in the crates.io dependency list: `bluez-async`, `dbus`), so a Linux package needs libdbus | Verified |
| Linux | Tray icon needs AppIndicator or KSNI (tray-icon README); some desktops (GNOME) need an extension | README verified; GNOME specifics **inferred** |
| Linux | Wayland blocks synthetic input without libei or portal | enigo marks Wayland/libei as experimental (https://github.com/enigo-rs/enigo, verified); media keys are better done via MPRIS |
| All | Multi-role BLE on the device side (section 3.3) | Risk |

## 4. Terminal over the link (question 2)

Bandwidth reality (inferred, section 3.2): realistic BLE terminal throughput is 3 to 20 KB/s with MTU 247 and about 0.7 KB/s if the MTU exchange fails. xterm.js screens redraw in 1 to 5 KB, so full-screen TUIs (htop, vim) are laggy but usable, `cat bigfile` is not.

| Option | Pros | Cons | Fit |
|---|---|---|---|
| A. NUS-style BLE characteristic pair (device RX write, TX notify), host PTY in the companion | One link, one bond, no IP | Host shell exposure (section 7), 3 to 20 KB/s, MTU dependent | Only as an opt-in, see below |
| B. BT PAN + ssh/WebSocket | Reuses existing protocols | Windows cannot be NAP, macOS unknown, Linux NetworkManager setup, NAP reconnect bug (bluez 297) | Rejected |
| C. Keep the on-device terminal as is, add dashboard only | Zero new risk, zero bandwidth, already shipped | No host terminal | Baseline |
| D. Hybrid: C plus read-mostly "host console" over BLE, optional full host shell over USB CDC-NCM ssh | Safe default, fast path when cabled, no new exposure on radio | Two mechanisms | **Recommended** |

**What "reduced" should mean:** (1) local shells unchanged; (2) a host console pane that streams the output of host commands the user has pre-declared in the host's action config (build status, `journalctl -f`, `docker ps`), refreshed on demand or at 1 Hz, input limited to action IDs and a few control keys (scroll, clear, cancel); (3) free-form host shell only through the existing USB NCM ssh path, which is already authenticated by `kiosk` keys or password and does not widen the radio attack surface. A device-initiated free-form shell on the host over BLE is explicitly out of the recommended scope, and if wanted later must require a per-session approval on the host (section 7).

## 5. Host app architecture (question 3)

| Option | BLE central on 3 OSes | Tray/background | Auto-reconnect | Signing/installers | Permissions | Rust-first / no Python | Verdict |
|---|---|---|---|---|---|---|---|
| **Rust + btleplug (0.13.5, 2026-10-10, MIT/Apache-2.0/BSD-3, central-only by design)** + `tray-icon` + `sysinfo` | Yes (README table: Windows, macOS >= 10.15, Linux) | `tray-icon` 0.25.1 (Windows, macOS, Linux AppIndicator/KSNI) | You write it; btleplug has open reconnect bugs on CoreBluetooth | You do MSI/MSIX, notarized .app/.dmg, deb/rpm/AppImage yourself (cargo-dist or similar, not researched) | You embed Info.plist on macOS | Yes | **Recommended core** |
| **Tauri 2 + `tauri-plugin-blec` (0.20.0, wraps btleplug on desktop)** | Same as above | Built-in tray and autostart plugin (https://v2.tauri.app/plugin/autostart/, https://v2.tauri.app/learn/system-tray/) | Same | Tauri has documented macOS signing and notarization (https://v2.tauri.app/distribute/sign/macos/); sidecar signing issue 11992 open | Bundle gets Info.plist | Rust backend, web UI (JS) | Good if a settings window is wanted; adds a WebView and Node toolchain |
| Flutter + `flutter_blue_plus` | Android, iOS, macOS, Web, Linux, Windows | Needs extra plugins | Plugin-level | Standard | Standard | Dart | **License risk**: FlutterBluePlus License is free for nonprofit use but requires a commercial licence for for-profit use (https://github.com/chipweinberger/flutter_blue_plus, verified). Not recommended |
| Electron (Node BLE libs) | Not researched | Yes | Not researched | Mature tooling | Not researched | JS | Heavy runtime, **unknown** BLE library health |
| Go (tinygo bluetooth etc.) | Not researched | Not researched | Not researched | Not researched | Not researched | No Rust | **Unknown** |
| .NET | Windows best (WinRT); macOS/Linux BLE not researched | Windows good | Not researched | Windows good | Not researched | No Rust | Windows-only practical |

**Recommended structure (inferred, matches repo layering):** a `host-companion/` Cargo workspace with `hostlink-proto` (types, framing, no I/O, shared with the device agent), `core` (pairing state, allow-list, rate limiting, no I/O), `ble` (btleplug adapter), `metrics` (sysinfo), `actions` (trait + per-OS backends), `app` (tray first, optional Tauri window). The existing `controller/tests/layering.rs` pattern can be copied to enforce the inward-only rule.

### Metrics and actions

| Need | Library / API | Notes |
|---|---|---|
| CPU, memory, disks, networks, components (temps) | `sysinfo` 0.40.4, MIT, updated 2026-11-16 (https://crates.io/crates/sysinfo) | Temperature and GPU coverage per OS **unknown**; plan for "not available" fields |
| Launch app | `std::process::Command` with fixed argv from host config, never a shell string | Plain; see allow-list |
| Media control, Linux | MPRIS `org.mpris.MediaPlayer2.Player` over D-Bus; `mpris` crate 2.1.0 or direct `zbus` | Verified crate exists (https://crates.io/crates/mpris); using `zbus` matches the repo |
| Media control, Windows | `GlobalSystemMediaTransportControlsSession` (SMTC) via the `windows` crate: `TryTogglePlayPauseAsync` etc. | Verified API (https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssession.trytoggleplaypauseasync) |
| Media control, macOS | Send commands through MediaRemote (still works post 15.4), or synthesize media keys with enigo (MIT, macOS media keys PR 256 merged), or AppleScript for Music/Spotify (only scriptable apps) | Now-playing read needs the perl helper (BSD-3-Clause) and is fragile (section 3.4) |
| Media keys generic | enigo (MIT) | Wayland and libei are experimental; prefer MPRIS on Linux |
| Volume | Per OS: Windows Core Audio endpoint volume, macOS `osascript`/CoreAudio, Linux PipeWire/PulseAudio CLI or D-Bus | **Inferred**, not researched |

**Plugin model:** do not load third-party code in v1. An action is a record in a host-local TOML file: `id`, `label`, `kind` (`launch`, `media`, `volume`, `key`, `exec`), fixed parameters, `confirm` (`never` | `on_host` | `always`), `rate` (calls per minute). The device lists action IDs and labels (host sends the list); the device may only send `{action_id, optional small numeric arg for volume}`. A Rust trait `ActionBackend { fn run(&self, spec: &ActionSpec, arg: Option<i16>) -> Result<()> }` gives the extension point; external plugins later as separate processes speaking the same JSON over stdio, still gated by the same allow-list.

## 6. Protocol and contract

- **GATT layout (proposed, inferred):** one primary service with a 128-bit UUID (to be generated), characteristics `info` (read: protocol version, device name, capabilities), `rx` (write without response; host to device frames), `tx` (notify; device to host frames). Reasons for one framed pair over per-metric characteristics: fewer GATT discoveries (macOS and Windows both cache), one place for versioning, and the same pair can carry a future console stream.
- **Framing:** length-prefixed frames with a 1 byte channel id (dashboard, actions, console, control) fragmented to the negotiated payload (MTU minus 3). Use compact JSON for symmetry with the repo's existing fixtures in v1 (about 300 B per dashboard frame); CBOR is an easy later swap if bandwidth matters. Sequence numbers and a heartbeat every 5 s let both sides declare the link dead.
- **Contract source of truth:** the owner prefers spec-first TypeSpec; the repo has none today (only a proposal that rated Rust emitters and WebSocket modelling as immature, `architecture-proposals/daemon.md` section 5.1, itself marked unverified). Proposal: a new `config/protocol/host/` fixture set in the existing golden-fixture style (so the repo's test harness idiom is reused), plus a TypeSpec model that emits JSON Schema used as a test oracle. Same fixtures consumed by the device agent, the host app and the frontend. Keep generated code out of the shipped aarch64 path, as the existing proposals suggest.
- **MTU handling:** treat the negotiated MTU as unknown at connect; the host reads it (`MaxPduSize` on Windows, `maximumWriteValueLength(for:)` on macOS, verified API per Apple doc) and tells the device in the first control frame; the device never assumes more than 20 payload bytes until told.

## 7. Security model (question 4)

### 7.1 Threat model

| Asset | Threat | Mitigation |
|---|---|---|
| Host (RCE) | Lost or stolen device, or compromised device image (Chromium runs as root with `--no-sandbox`, `--single-process`, loopback debug port; see `docs/project/reference/device/hardware.md`), sends crafted frames | Device sends action IDs only; host executes only locally defined actions with fixed argv; no free-form shell over radio; allow-list on host |
| Host | Attacker device impersonates the Car Thing and pairs | LESC numeric comparison with user confirmation on both screens; app-level key pinning after first pair (below); host refuses unknown devices unless in explicit "pairing mode" |
| Host | Eavesdropping or injection by a nearby radio | LE Secure Connections (ECDH, FIPS-style key generation; https://www.bluetooth.com/blog/bluetooth-pairing-part-4/, published 2017-01-19, verified); characteristics with encrypt/authenticated flags (BlueZ GattCharacteristic docs) |
| Host | Action flooding | Per-action and global rate limits on the host (token bucket); lockout after N rejected IDs |
| Device | Rogue host reads/pushes data | Bonded-only characteristics; device accepts frames only from the bonded address; host-pushed text is rendered as text, never as HTML |
| Device | Malicious host frames exploiting the kiosk UI | Frontend treats all host data as untrusted strings; JSON schema validation in the agent before the WebSocket |
| Both | Stale bond after loss | Revocation (7.3) |

**HID warning (inferred):** if the device is made a BLE HID peripheral to give native media keys, a compromised device can type arbitrary keystrokes, which is equivalent to remote code execution. If HOGP is ever used, the report map must expose Consumer Control only (no keyboard usage page). Keep it out of v1.

**Just Works is not acceptable:** numeric comparison needs both sides to show a 6 digit value and confirm it. The device's `Agent1` has capability `KeyboardDisplay` (verified), which pairs with numeric comparison when the host can confirm, and the UI already renders `bt_pairing_confirm_request` with a passkey (verified fixture). Whether each OS offers numeric comparison to an LE device and whether macOS will always prompt is **unknown** for macOS (OS-driven prompt) and **inferred** for Windows (custom pairing kinds).

### 7.2 Layered authentication

1. Link layer: LE Secure Connections bond, MITM-protected, created through the on-device pairing menu that already exists (device must be in explicit "pair a host" mode, mirroring the keyboard pairing workflow).
2. Characteristic permissions: `encrypt-authenticated-read/write` style flags so BlueZ refuses unbonded access.
3. Application layer: on first connection the host generates a 32 byte secret shown as a short code on the host, confirmed on the device (hold the knob push, like the repo's hold-to-confirm pattern); later sessions use an HMAC challenge. Protects against a user-approved bad bond and against another host on the same bond table.
4. Host side: action allow-list file edited only on the host (never over the link), per-action `confirm` policy, rate limits, an audit log.

**Existing agent weakness to fix before any host link ships:** the controller agent auto-accepts `RequestAuthorization` and `AuthorizeService` (verified in code comments). For LE GATT with characteristic-level permissions this is not the defence, but auto-accept must not apply to unknown devices that appear in "host pairing" state. Add an explicit pairing-mode window in the controller (inferred change).

### 7.3 Revocation

Device: "Forget host" removes the BlueZ bond (controller already has `bt_forget`) and the app-level entry. Host: "Forget device" removes the OS bond and the pinned key; the app also supports a one-click "revoke all". Persistent state lives in `/var/lib/thing-revived/hosts.json` (0600) on the device, mirroring `device-settings.json`.

### 7.4 Relation to the repo's hardened-account model

Companion pairing and action editing on the device should sit behind the same 30 minute admin unlock as Device settings (verified model: `docs/project/reference/ops/users.md`). The BLE agent runs as an unprivileged systemd service (not root), with `NoNewPrivileges`, and never exposes a shell. A compromised kiosk Chromium can already reach the `kiosk` shell through 8766 (verified, `docs/project/reference/architecture/architecture.md`), so the device is a high-trust-on-host component only for what the allow-list permits; this is the argument for keeping the allow-list on the host.

## 8. On-device design (question 5)

- **Where:** a new Rust crate `hostlink/` producing `hostlink-agent`, a third systemd service beside the controller and terminal agent. Reasons: the controller is already large (378 tests), owns evdev grab and the only `Agent1` (BlueZ allows one default agent), and the repo values component separation. The controller keeps pairing UX; `hostlink-agent` registers its own GATT application and advertisement and watches `Device1` signals for the bonded host. A new loopback WebSocket (default `127.0.0.1:8767`, the port is **unverified free**) follows the existing per-agent pattern and the frontend's `channel.js` reconnecting client.
- **BlueZ API:** `GattManager1.RegisterApplication` for the service tree, `LEAdvertisingManager1.RegisterAdvertisement` for advertising, `Experimental = true` is already in `main.conf` (verified), `AcquireNotify`/`AcquireWrite` can reduce D-Bus overhead (BlueZ GattCharacteristic docs; exact flag availability per BlueZ version **unknown** until S0). Characteristic callbacks provide `mtu` and `device` options (verified in the GattCharacteristic doc: `mtu (server only)`), so the agent can read the negotiated MTU per read.
- **Library choice:** `zbus` 4 (already in the controller, no tokio) can export the ObjectManager and GattService1/GattCharacteristic1 interfaces (**inferred**, not prototyped). The official `bluer` crate (v0.17.4, BSD-2-Clause, https://github.com/bluez/bluer) already implements GATT server and advertising but uses tokio and `dbus-rs`, which would add a second D-Bus stack and an async runtime to the image (**inferred** size cost). Decide in spike S1: if zbus GATT takes more than about 1 to 2 days, use `bluer` in the new agent only.
- **Frontend data path:** `hostlink-agent` normalizes frames to small JSON events on its WebSocket (`host_state`, `host_metrics`, `host_actions`, `host_action_result`, `host_link`), plus commands (`host_action_invoke`, `host_pair_mode`, `host_forget`). The frontend adds `transport/hostlink-client.js` (same `channel.js`), a `state/` reducer, and screens as data in `menu/screens/` plus a new top-level Dashboard view.
- **UI at 800x480 (inferred design):** one Dashboard view with tiles (CPU %, memory %, disk %, network up/down, temperature if available, now playing), an Actions strip of up to 4 big buttons mapped to hardware buttons 1 to 4 on this view, knob rotate = volume, knob push = play/pause, M = existing menu. In the Terminal view the existing mapping (buttons 1 to 4 switch sessions, knob scrolls) is unchanged. The per-view button mapping belongs in `frontend.toml`.
- **Disconnected states:** `searching` (advertising, no host), `connected`, `stale` (no frame for 3 s: grey tiles, show age), `pairing` (numeric comparison dialog), `error` (adapter missing). Actions are disabled while not `connected`. The terminal and keyboard never depend on the link.
- **Multiple hosts:** bond list in BlueZ plus a `hosts.json` registry with a `last_active` and optional label; one active connection in v1, the user chooses the host from a menu screen. Two simultaneous centrals connecting to one peripheral: **unknown**.
- **Persistence:** `/var` is persistent (verified). BlueZ's bond storage location under `/var/lib/bluetooth` is the BlueZ default but **unconfirmed on this image**; `research.md` section 6 also lists pairing persistence across reboots as unconfirmed. Verify in S0.
- **Kernel config:** Peripheral GATT and advertising need `CONFIG_BT`, `CONFIG_BT_LE` and the HCI UART driver, all already required for the working keyboard pairing (inferred; LE specifically is unverified). Nothing new is expected for GATT. RFCOMM or PAN would need `CONFIG_BT_RFCOMM` or `CONFIG_BT_BNEP`; current values **unknown**. `CONFIG_UHID` is already added (verified); HOGP peripheral does not use UHID. Check with `zcat /proc/config.gz` if IKCONFIG exists (unknown) or inspect the kernel recipe (the fragments in this repo do not list BT symbols).
- **Image size:** a static aarch64 Rust agent of this kind is inferred at 1 to 3 MB (the existing host-arch release builds are 2.0 MB controller and 0.9 MB terminal agent; aarch64 sizes not measured). Against the 770 MiB slot, first-build content 571.7 MiB and the 640 MiB checker budget, this is negligible (verified numbers in section 2). A tokio plus `bluer` stack would grow it somewhat, but not near the tens-of-MiB range (inferred).
- **Browser baseline:** keep the conservative syntax guard; the frontend work uses classic scripts.

## 9. Prior art (question 6)

| Project | What it is | License (verified) | Reuse / avoid |
|---|---|---|---|
| DeskThing (https://github.com/ItsRiprod/DeskThing) | Desktop companion (Windows/Mac/Linux), serves a web UI to the Car Thing, marketplace of apps (Local Audio, System Monitor, Discord, ActionThing) | MIT (GitHub page fetched 2026-11-29) | Reuse ideas: action grid, local audio control, system monitor. Avoid: its device link is not BLE and its plugin marketplace model (sandbox, SDK, distribution) is explicitly not recommended in `competitor-features.md` |
| Nocturne (https://github.com/usenocturne/nocturne) | Custom firmware, Rust daemon, companion app, Nocturne Connector for Wi-Fi bridge (Raspberry Pi, Windows, Mac); iAP2/ANCS phone features, paid tier | Apache-2.0 (LICENSE page) | Idea reuse; Apache-2.0 is compatible with this repo's MIT license (inferred, not legal advice). Avoid iAP2 and paid-tier coupling |
| superbird-tool (bishopdynamics, ThingLabsOSS fork) | Flashing/hacking toolkit, Python | Not extracted in this pass | **Unknown**; not a runtime dependency here anyway (no Python rule) |
| superbird-debian-kiosk "Wall Thing" | Two-box design needing a Pi Zero 2 W over USB RNDIS | Not extracted | Idea only (button mapping), per `research.md` |
| KDE Connect (https://github.com/KDE/kdeconnect-kde) | Phone/desktop sync, TCP/TLS pairing model | Not extracted in this pass (commonly GPL, **unverified**) | Reuse concepts (device pairing by key, per-feature permissions), not code, until licence is checked |
| bluer, btleplug, sysinfo, enigo, tray-icon | Libraries | bluer BSD-2-Clause; btleplug MIT/Apache-2.0/BSD-3; sysinfo MIT; enigo MIT | All compatible with MIT |
| mediaremote-adapter | macOS now-playing helper | BSD-3-Clause | Optional, fragile |
| Stream Deck style companions, BLE stat displays, HASS companion apps | Not researched. Home Assistant is out of scope in this repo | n/a | Not covered |

## 10. Phased plan (question 7)

### Phase 0: spikes (S, about 1 to 2 weeks total)

| ID | Goal | Exact steps (run only on a device you own; none were run in this research) | Pass criteria |
|---|---|---|---|
| S0 | Inventory | On the device: `bluetoothd -v`; `btmgmt info`; `btmgmt` features (supported states); `cat /etc/bluetooth/main.conf`; `ls /var/lib/bluetooth`; `zcat /proc/config.gz | grep -E 'BT|UHID'` if present; `dbus-send --system --print-reply --dest=org.bluez /org/bluez/hci0 org.freedesktop.DBus.Properties.GetAll string:org.bluez.LEAdvertisingManager1` | Record BlueZ version, chip name from HCI (`hciconfig -a` or `btmgmt info`), `SupportedInstances`, 2M PHY support |
| S1 | GATT peripheral + advertising | Use BlueZ's `test/example-gatt-server` and `test/example-advertisement` from the BlueZ source tree (they are Python examples: run them on a **dev machine** against a USB adapter to learn the shape, not on the device, to honour the no-Python rule; on the device use `bluetoothctl` menu `gatt` with `advertise on` and a tiny Rust test). Alternative: a 100 line Rust test binary using `bluer` built for aarch64 | Device advertises, a phone app (nRF Connect) or Linux `bluetoothctl connect` sees and reads the service |
| S1b | Multi-role | With the keyboard connected (Classic and then an LE HOGP one if available), connect a central to the GATT service, keep both for 10 min | Both stay up; record `bluez#914`-style failures |
| S2 | Throughput and MTU | Rust test writes 244 B notifications continuously for 60 s; central side: Linux `bluetoothctl` + `btmon` for MTU and interval, then a btleplug test binary on Windows 11, macOS and Linux that counts bytes/s and logs MTU | Replace the inferred 3 to 20 KB/s with measured numbers per OS |
| S3 | Pairing UX per OS | Pair from Windows 11 Settings, macOS (system prompt on first encrypted characteristic write), Linux `bluetoothctl`/GNOME with characteristic flags requiring authenticated encryption | Numeric comparison visible on device screen; record what each OS shows |
| S4 | Reconnect | Power-cycle device, host sleep/wake, 20 cycles per OS | Auto-reconnect rate and time-to-reconnect, especially macOS (btleplug issue 413) |
| S5 | Optional HOGP | Register a HID service with a Consumer Control report map; see whether BlueZ accepts it and what each OS does | Decide go/no-go for native media keys |
| S6 | NCM path | Same framed protocol over TCP on the NCM link (`10.42.1.x`), measure RTT and throughput | Confirms the cabled complement |

### Phase 1: MVP dashboard (L, 3 to 4 weeks)

`hostlink-proto` + fixtures (and TypeSpec model if approved), `hostlink-agent` (GATT + WebSocket), frontend Dashboard view and states, host app with tray, `sysinfo` metrics at 1 Hz, pairing flow with numeric comparison, hosts.json.

### Phase 2: actions (M, 2 weeks)

Allow-list config, action list sync to the device, buttons/knob mapping, media control per OS (MPRIS, SMTC, macOS media keys or MediaRemote command), launch app, confirm policies, rate limits, audit log, revocation UI.

### Phase 3: reduced terminal (M, 2 weeks)

3a: host console view streaming allow-listed command output (protocol channel + frontend pane). 3b (optional): full host shell only over the USB NCM link using the existing `kiosk` ssh path; no new radio exposure.

### Risks, ranked

1. **Multi-role BLE on this chip/BlueZ build** (peripheral + keyboard): unknown, evidence of failure on a sibling chip (bluez#914). Mitigation: S1b early; fall back to Classic keyboards only or pausing the link.
2. **macOS pairing and reconnect behaviour** (no pairing API, btleplug reconnect bugs, TCC prompt): UX roughness. Mitigation: S3, S4, own reconnect loop with fresh scans.
3. **Real throughput below estimate** (default MTU, Windows 10 without connection-parameter control): dashboard still fine, console degraded. Mitigation: S2, console rate cap, USB path.
4. **Security regressions**: auto-accept agent, HID or shell exposure widening the attack surface. Mitigation: allow-list on host, pairing-mode window, no free-form shell on radio.
5. **Scope and maintenance load** for three OS installers, signing and notarization; plus macOS private MediaRemote fragility. Mitigation: ship Linux and Windows first, macOS after S3/S4, treat now-playing on macOS as best effort.

### Open questions for the owner

1. Does an optional desktop companion fit the "no PC dependency / no Bluetooth-peripheral control" non-goals in `docs/project/reference/architecture/overview.md`, or should the overview be amended?
2. Is a TypeSpec toolchain acceptable now (none exists in the repo today), or do you want fixtures plus hand-written JSON Schema first?
3. New `hostlink-agent` (recommended) or extend `controller/`? And is a new loopback port (8767) acceptable?
4. Is `bluer` (tokio, `dbus-rs`) acceptable in the new agent if zbus GATT proves too costly?
5. Which hosts matter first (Windows, macOS, Linux)? Is Windows 10 required, given connection-parameter control is Windows 11 only?
6. Are free-form host shells over any link desired at all, or is the output-mostly console enough?
7. Is a native media-key HID profile (S5) wanted, accepting its keystroke-injection risk if the report map is not restricted?
8. Is a paid or Apple Developer ID account available for macOS signing and notarization, and a Windows signing certificate?
9. Which chip is really on the board (BCM20703A2 or CYW20706)? S0 can answer.

### Recommendation and honest alternatives

Recommended: BLE GATT, device peripheral, host central, framed channel, new device agent, Rust host app with tray, host-side allow-list, reduced terminal = local shells plus output-mostly host console, optional USB-NCM for heavy use.

Alternatives, honestly: (a) **RFCOMM everything**: best throughput and simplest streams, but Classic bonding, IOBluetooth-only on macOS (client only) and a second bond type; choose it only if S2 shows BLE console is unacceptable and macOS is dropped. (b) **USB-only** companion over the existing CDC-NCM link: zero radio risk and already shipped, but loses the wireless point; it is the cheapest MVP and shares the same protocol, so it is a sensible parallel track. (c) **Device as central** to a host-advertised GATT server: avoids the device-side peripheral question but moves risk onto host advertising behaviour and onto the keyboard multi-role case.

## 11. What I could not verify

- Which BT chip is physically on the board (repo has two conflicting sources).
- BlueZ version and exact BlueZ plugin build on the image; kernel BT config symbols beyond `CONFIG_UHID`; whether `HCI_QUIRK_VALID_LE_STATES` is set; whether LE advertising and GATT peripheral work on this image (not observed).
- Real BLE throughput, negotiated MTU and connection interval for this radio on any OS.
- macOS PAN support; macOS connection interval limits (Apple's design guideline numbers were not fetched); Windows numeric comparison on LE pairing in practice.
- Licenses of superbird-tool, Wall Thing and KDE Connect; Electron, Go and .NET BLE library health.
- BlueZ HoG peripheral support in `GattManager1` for the HID service UUID.
- Whether two centrals can connect concurrently to the BlueZ peripheral.
- Whether port 8767 is free in the final image.
- Stream Deck style companions and BLE stat display projects (not searched).

## 12. Sources

Repo (read 2026-11-29): `README.md`, `docs/project/reference/architecture/architecture.md`, `docs/project/reference/device/hardware.md`, `docs/project/reference/dev/development.md`, `docs/project/reference/architecture/overview.md`, `docs/project/reference/ops/users.md`, `docs/project/research/R-004`, `R-008`, `R-010` and `R-006`, `docs/project/research/R-014-architecture-proposal-controller.md` to `R-016-architecture-proposal-frontend.md`, `config/controller.toml`, `config/protocol/README.md`, `config/protocol/controller/*`, `controller/Cargo.toml`, `controller/src/adapters/bluez.rs`, `build/overlay/recipes-kernel/linux/*`.

Web (all fetched 2026-11-29 unless noted):
- https://bluez.readthedocs.io/en/latest/gatt-api/ and https://github.com/bluez/bluez/blob/master/doc/org.bluez.GattManager.rst: GATT application registration.
- https://raw.githubusercontent.com/bluez/bluez/master/doc/org.bluez.GattCharacteristic.rst: `mtu` and `device` options (server only).
- https://bluez.readthedocs.io/en/latest/advertising-api/ and https://raw.githubusercontent.com/bluez/bluez/master/doc/org.bluez.LEAdvertisingManager.rst: advertising API, `SupportedInstances`, secondary channels.
- https://github.com/bluez/bluez/issues/914 (2024-07-29, closed stale 2025-07-21): concurrent central and peripheral on a CY20704 controller.
- https://github.com/deviceplug/btleplug and https://crates.io/crates/btleplug (0.13.5, 2026-10-10): central only, Windows/macOS/Linux, licenses, dependencies; https://github.com/deviceplug/btleplug/issues/413 (open) and issues/106.
- https://github.com/eugenehp/webbluetooth/blob/main/PLATFORMS.md: per-platform central/peripheral/L2CAP/RFCOMM table (third-party, medium confidence).
- https://bleak.readthedocs.io/en/latest/backends/macos.html: macOS has no pairing API, prompt on first protected access, UUID addressing.
- https://developer.apple.com/documentation/corebluetooth/cbperipheral/maximumwritevaluelength(for:), https://developer.apple.com/documentation/corebluetooth/cbperipheralmanager/publishl2capchannel(withencryption:), https://developer.apple.com/library/archive/qa/qa1931/_index.html, https://developer.apple.com/library/archive/documentation/DeviceDrivers/Conceptual/Bluetooth/BT_Bluetooth_On_MOSX/BT_Bluetooth_On_MOSX.html.
- https://learn.microsoft.com/en-us/windows-hardware/drivers/bluetooth/general-bluetooth-support-in-windows; https://support.microsoft.com/en-us/windows/hardware/bluetooth/connect-to-a-bluetooth-network-in-windows; https://stackoverflow.com/questions/25875409 (2014, weak); https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/gatt-server; https://learn.microsoft.com/en-us/uwp/api/windows.devices.bluetooth.genericattributeprofile.gattsession.maxpdusize; https://learn.microsoft.com/en-us/uwp/api/windows.devices.bluetooth.bluetoothlepreferredconnectionparameters; https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/pair-devices; https://learn.microsoft.com/en-us/uwp/api/windows.devices.enumeration.devicepairingkinds.
- https://docs.simpleble.org/learn/mtu-and-throughput: MTU, PDU, DLE arithmetic.
- https://www.bluetooth.com/blog/bluetooth-pairing-part-4/ (2017-01-19): LE Secure Connections models.
- https://egemertbalcik.com/notes/now-playing-apps-macos-15-4/ (updated 2026-11-03), https://github.com/ungive/mediaremote-adapter (BSD-3-Clause): MediaRemote after 15.4.
- https://crates.io/crates/sysinfo (0.40.4, MIT), https://crates.io/crates/mpris (2.1.0), https://github.com/enigo-rs/enigo (MIT), https://github.com/tauri-apps/tray-icon, https://crates.io/crates/tray-icon (0.25.1), https://crates.io/crates/tauri-plugin-blec (0.20.0), https://v2.tauri.app/plugin/autostart/, https://v2.tauri.app/learn/system-tray/, https://v2.tauri.app/distribute/sign/macos/, https://github.com/tauri-apps/tauri/issues/11992.
- https://github.com/chipweinberger/flutter_blue_plus: FlutterBluePlus License terms.
- https://crates.io/crates/bluer and https://github.com/bluez/bluer: BlueZ Rust bindings, BSD-2-Clause, v0.17.4.
- https://github.com/ItsRiprod/DeskThing (MIT), https://github.com/usenocturne/nocturne (Apache-2.0), https://github.com/JoeyEamigh/yocto-superbird, https://github.com/KDE/kdeconnect-kde, https://github.com/bishopdynamics/superbird-tool.
