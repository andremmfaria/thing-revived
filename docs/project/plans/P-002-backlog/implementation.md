# P-002 Implementation

Status: draft
Plan: [plan.md](plan.md)
Review: none yet (no independent review has been run; a draft plan is not ready until one has passed)

## Tasks

Deploy classes: `none`, `image-rebuild` (needs a bitbake build), `device-flash` (needs a burn-mode flash). `[device]` tasks stay parked behind P-001-T1, the device provisioning gate.

| ID | Task | Depends on | Deploy class | Gate | Who |
|---|---|---|---|---|---|
| P-002-T1 | Wedge detection: detect a PTY that hangs without exiting and offer recovery (respawn after exit already exists, 3 in 30 s) | none | image-rebuild | Design note, then daemon tests | agent |
| P-002-T2 | Scrollback search: vendor the xterm.js search addon (only fit addon is vendored) and wire a menu action | P-002-T16 helpful | image-rebuild | Syntax guard and frontend tests; vendored builds are not scanned by the guard so test on device | agent |
| P-002-T3 | Copy and paste without a mouse: design first (touch select plus menu action) | none | image-rebuild | Design pass, then tests | agent |
| P-002-T4 | Session persistence across an agent restart: `tmux` or `abduco` as session command, or a small session-host process (daemon proposal says it cannot live in the agent) | none | image-rebuild | Design note citing `research/R-015-architecture-proposal-daemon.md` | agent |
| P-002-T5 | Per-tab activity indicator for background sessions | none | image-rebuild | Frontend tests | agent |
| P-002-T6 | Terminal input without a Bluetooth keyboard (on-screen keyboard feeding PTY input; the Chromium OSK is used only for the Wi-Fi password) | none | image-rebuild | Design then frontend tests | agent |
| P-002-T7 | Colour theme options in the Terminal menu (colours come only from `theme_*` keys in `config/frontend.toml`) | none | image-rebuild | Frontend tests, syntax guard | agent |
| P-002-T8 | Verify USB Wi-Fi adapters other than the DWA-171 rev C1 (A1, B1, other drivers in the image) | P-001-T1 | none [device] | Scan, connect, ping per adapter, recorded in `wifi.md` | agent, device |
| P-002-T9 | Verify WPA3-SAE, open networks, 5 GHz without country code, failure events, on-screen keyboard in the kiosk, saved network persistence and auto-reconnect, unplug and re-plug | P-001-T1 | none [device] | Results recorded in `wifi.md` | agent, device |
| P-002-T10 | Bluetooth PAN as an alternative network link (optional, not a gap) | none | image-rebuild | Design pass only if wanted | agent |
| P-002-T11 | OTA updates: evaluate the stock `swupdate` path (`meta-swupdate` is checked out under the build tree) for this project's images | none | image-rebuild, device-flash [owner-gate] | Research note then plan | agent, owner go |
| P-002-T12 | On-device health check: agent alive, sessions up, clock synced; no health endpoint exists and `offset_ms` is always 0 | none | image-rebuild | Daemon tests | agent |
| P-002-T13 | Settings backup: `/var/lib/thing-revived/settings.json` and `device-settings.json` have no durable copy | none | image-rebuild | Design note, tests | agent |
| P-002-T14 | Idle screen clock or status overlay when no session has recent activity | none | image-rebuild | Frontend tests, visual check [device] | agent |
| P-002-T15 | Self-hosted CI runner for the image build (CI never builds the Yocto image) | Q-018 | none [owner-gate] | Owner sign-off before touching the build host's persistent setup | owner |
| P-002-T16 | Vendor fetch script for xterm.js and FitAddon (manual refresh from pinned npm releases with the trailing sourceMappingURL stripped) and cover vendored builds by the syntax guard | none | none | `--check` mode style test | agent |
| P-002-T17 | Syntax guard acorn layer is skipped when acorn is not resolvable offline; decide to vendor or pin it | none | none | CI shows the acorn layer running | agent |
| P-002-T18 | First image build of the current tree (accounts, device settings, 770 MiB layout, data guard, `TERM` fix): recipe parse and QA, package name `pam-plugin-faillock`, checker on a real wic | none | image-rebuild [owner-gate] | bitbake build green; `check_image_accounts.py` and image checker pass on the built wic | agent, owner go |
| P-002-T19 | On-device verification of the account work and device settings rework: faillock ordering, `/etc` overlay ordering and power cut, M button interception and arrow position, key and password login as `kiosk`, armed factory reset, three boot units, persisted-file edge cases, live UART login, plan checklist in `archive/plans/device-settings-plan.md` section 12 | P-002-T18, P-001-T1 | device-flash [device] [owner-gate] | Checklists ticked with evidence | agent, owner go |
| P-002-T20 | On-device verification of image layout items: 770 MiB wic and headroom, data guard ordering on first boot and after re-flash from the old layout, bandaid filesystem wiped, fstab, CJK tofu, `clear` and `htop` with the new `TERM` | P-002-T18, P-001-T1 | device-flash [device] | Evidence recorded | agent, device |
| P-002-T21 | On-device verification of USB items: CDC-NCM dev link with adb off (`thing-revived-usb-bind`), usb-bind behaviour in host role, dock functions other than Ethernet and Wi-Fi, PD wattage behind a dock | P-001-T1 | none [device] | Evidence recorded in `hardware.md` | agent, device |
| P-002-T22 | Package manager decision (nothing, Entware on a `/opt` bind mount, micromamba, or a self-hosted signed feed); decide before the next partition change because a geometry change wipes `/var` | Q-017 | none [owner-gate] | Decision recorded | owner |
| P-002-T23 | Correct stale doc statements found by this audit (controller test count 378 vs 520; overview non-goals vs companion identity is covered by P-001-T41) | none | none | Docs lint | agent |

## Task detail

Rollback, source and the offline split per task. Files touched and the test to write first are decided when a task moves to Now.

- P-002-T1: rollback revert commit. Source: old todo Terminal UX. Offline now: yes (design and tests).
- P-002-T2: rollback revert commit. Source: old todo Terminal UX. Offline now: partly, [device] check.
- P-002-T3: rollback revert commit. Source: old todo Terminal UX. Offline now: design offline.
- P-002-T4: rollback revert commit. Source: old todo Terminal UX. Offline now: design offline.
- P-002-T5: rollback revert commit. Source: old todo Terminal UX. Offline now: yes.
- P-002-T6: rollback revert commit. Source: old todo Terminal UX. Offline now: design offline, check [device].
- P-002-T7: rollback revert commit. Source: old todo Settings menu. Offline now: yes.
- P-002-T8: rollback n/a. Source: old todo Hardware; `wifi.md` Not verified. Offline now: no, [device].
- P-002-T9: rollback n/a. Source: old todo Hardware; `wifi.md` Not verified. Offline now: no, [device].
- P-002-T10: rollback n/a. Source: old todo Hardware. Offline now: parked.
- P-002-T11: rollback n/a. Source: old todo Operability; `research/R-003-hardware-verification.md`. Offline now: design offline.
- P-002-T12: rollback revert commit. Source: old todo Operability. Offline now: yes.
- P-002-T13: rollback revert commit. Source: old todo Operability. Offline now: design offline.
- P-002-T14: rollback revert commit. Source: old todo Operability. Offline now: yes (logic).
- P-002-T15: rollback remove runner. Source: old todo Operability. Offline now: no, owner gate.
- P-002-T16: rollback revert commit. Source: old todo Build housekeeping. Offline now: yes.
- P-002-T17: rollback revert commit. Source: old todo Build housekeeping. Offline now: yes.
- P-002-T18: rollback rebuild from the previous commit. Source: `development.md` Not yet verified; `users.md` Not verified. Offline now: no, needs build host.
- P-002-T19: rollback reflash previous image. Source: `users.md`, `hardware.md`, `development.md` Not verified. Offline now: no, [device].
- P-002-T20: rollback reflash previous image. Source: `development.md` Not yet verified. Offline now: no, [device].
- P-002-T21: rollback n/a. Source: `hardware.md` Not verified. Offline now: no, [device].
- P-002-T22: rollback n/a. Source: `pkg-manager.md` Open decision. Offline now: no, owner.
- P-002-T23: rollback revert commit. Source: plan review r2. Offline now: yes.

## Deploy sequence

Offline tasks ship as ordinary commits gated by the CI jobs. Tasks marked image-rebuild share one image build (P-002-T18 first), so batch their code changes before it. Device flashes follow the burn-mode recovery path agreed in P-001-T1.

## Verification

Each task's Gate column is its proof; the plan acceptance lines map to the task groups listed in plan.md.

## Monitoring tasks

None: the project has no alerts or dashboards (see the Monitoring section of plan.md).
