# P-002 Backlog and verification debt

Status: draft
Approved by owner: pending
Related: [P-001](../P-001-host-companion/plan.md) (P-001-T1 is the device provisioning gate for every `[device]` task here), [ledger.md](../../ledger.md), decisions D-013, D-014, D-016 in [decisions.md](../../decisions.md), the legacy todo in [archive/todo-legacy-2026-12-03.md](../../archive/todo-legacy-2026-12-03.md), reference pages [users.md](../../reference/ops/users.md), [hardware.md](../../reference/device/hardware.md), [wifi.md](../../reference/device/wifi.md), [development.md](../../reference/dev/development.md), [pkg-manager.md](../../reference/dev/pkg-manager.md).

## Problem

The old todo carried a flat backlog (terminal UX, settings, operability, build housekeeping) and the reference docs list many on-device checks as not yet run: the account work, the Device settings rework, the 770 MiB image layout, baked tools, data guard and the USB role default have never been built into an image or run on a device. Nothing tracks them as tasks with dependencies and gates, and none of it belongs to the host companion programme.

## Outcome

- Every item of the old backlog and every "Not verified" line in the reference docs is a P-002 task with a gate, or has been dropped on purpose.
- The first image of the current tree is built, passes the image checkers and is flashed, and the on-device checklists are ticked with evidence, which moves the matching ledger rows to `proven live`.
- Terminal UX, settings and operability items that survive design review are implemented with offline tests.

## Non-goals

- The host companion (P-001) and its controller hotfix (P-001-T19a).
- HDMI (decision D-015).
- Bluetooth PAN beyond a design pass, and anything that needs an owner decision first (Q-017, Q-018).

## Approach

Tasks are split by what they need. Offline items (design notes, frontend and daemon tests, doc corrections, vendoring scripts) run now. Items that need an image go through one first build (P-002-T18), then one flash and one pass through the on-device checklists (P-002-T19, T20, T21). Items that need the device wait for P-001-T1.

Alternatives considered: folding these into P-001 (rejected, one owner plan per outcome and P-001 is a separate programme with its own gates); one task per reference doc (rejected, the checklists cut across docs and share one flash).

## Acceptance

- [ ] The current tree builds into an image and the image checkers pass on the built wic. Proof: build log and `check_image_accounts.py` output in a handover (P-002-T18).
- [ ] The on-device checklists for accounts, Device settings, image layout and USB items are ticked with evidence and the ledger rows are re-dated. Proof: handover per flash and updated ledger (P-002-T19, T20, T21).
- [ ] Each surviving terminal UX, settings and operability item ships with passing tests. Proof: `cargo test` in `daemon/` or `node --test frontend/tests/*.test.js` plus the CI jobs, per task Gate.
- [ ] The vendored xterm.js build has a documented refresh path and the syntax guard acorn layer is not silently skipped. Proof: the test named in P-002-T16 and P-002-T17.
- [ ] Stale reference doc statements found by the audit are corrected. Proof: docs lint and link check (P-002-T23).

## Monitoring

None needed as alerts or panels: this is an embedded kiosk project with no Prometheus or dashboard stack. What shows health instead is the CI job set (terminal agent, controller agent, clippy, config, frontend tests on node 20 and 22, frontend syntax check), the docs lint, and the on-device checklists recorded in handovers. The wedge detection and health check tasks (P-002-T1, P-002-T12) would add on-device status that the UI can show.

## Risks and safety

- A geometry change to the image wipes `/var`; decide the package manager direction (Q-017) before the next partition change.
- Flashing and any state-changing device command needs the owner's go and the burn-mode recovery path from P-001-T1.
- A self-hosted CI runner for the image build touches the build host's persistent setup and needs sign-off first (Q-018).
- OTA via the stock `swupdate` path is research only until the owner picks it up.

## Owner questions

- Q-017 Package manager direction (nothing, Entware on a `/opt` bind mount, micromamba, or a self-hosted signed feed). Default: nothing, baked tools only.
- Q-018 Sign-off for a self-hosted CI runner that builds the Yocto image. Default: no, until the owner signs off.
