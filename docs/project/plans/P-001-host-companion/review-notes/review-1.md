# Host companion plan: review round 1 (conciseness and cohesion)

Scope: conciseness and cohesion only. Facts and technical claims were not checked; suspects are listed under "Handed to round 2/3". Original saved outside the repo at `~/.hermes/cache/scratch/plan.orig.md`.

## Size

Words (`wc -w`): 12724 before, 11536 after (about 9% shorter). The 30% target was not met. The plan is mostly decisions, task rows, acceptance criteria and inline unknown/inferred markers, so deeper cuts would drop information. Remaining bulk: section 8 (about 2900 words of task tables), section 4 (about 2000), section 2 (about 900). Round 2 or 3 could cut further only by dropping proposal detail (config samples, per-row prose), which needs an owner call.

## Structural changes

- Section 2.2 and 3 tables merged and tightened (rows combined, sources deduplicated).
- 4.3 rewritten as three bullets; 4.4 rule 5 no longer restates the heartbeat numbers (they live in 4.5 only).
- Old 5.5 (device hardening) folded into 9.2, old 5.6 renumbered 5.5 (steelman); references updated (4.8, O2).
- Section 9: 9.3 and 9.4 merged into "Size, memory and build risks".
- Section 11: 11.2 merged with config files; 11.4 and 11.5 merged into "Tray, dialogs, autostart".
- Section 13: dropped the Rank column (the ID order is the rank); mitigations point to sections instead of restating them.
- Section 16 reduced to a grouped index of the inline labels.
- Phase 0 table reordered to match gate dependencies (S0, S1, S1b, S7, T1, S6, S2, S3, S4, S5).
- G4 moved into the gate table (it was defined only in prose under 8.2).
- Intro to section 8 states path-ownership rule per phase and who owns `hostlink-spikes.md`.

## Contradictions and cohesion fixes

- G4 was referenced by P2-A and P4-A but not in the gate table: added.
- P1-D needs a working pairing window but did not depend on P1-F: dependency added.
- P1-E, P1-G depended on G2 but P1-I2 depended on S7 only: now G2 (S7 gating via G2).
- P1-I4 verification uses the packaged artifact from P1-J but did not depend on it: added.
- "S3 before P1-D acceptance" in prose versus P1-F and P1-I3 also depending on S3: prose now lists P1-D, P1-F, P1-I3 (S4 before P1-I3).
- Exclusive-path conflicts: P2-B/P2-C/P2-D/P3-B/P3-C/P3-D take over trees inside paths owned by P1-I1/P1-C/P1-H (`hostlink/**`, `frontend/**`); resolved by the per-phase ownership rule in the section 8 intro.
- P4-C owned `docs/**` only, but section 15 also lists `README.md`, `build/README.md`, `frontend/tests/README.md`, `config/README.md`, `config/protocol/README.md`: P4-C paths extended; the two config READMEs assigned to P1-G and P1-A (already their paths). `docs/research/hostlink-spikes.md` was owned by S0 yet appended to by P1-D, P4-B and the DF record: stated as per-section appends.
- T1 fail consequence cited fallbacks in 7.2 that omit the HMAC fallback: now also cites G3.
- S7 mixed read-only steps with state-changing ones under a "read-only unless stated" header: marked "(changes state)".
- 5.6 said S3 "decides" the UX while O2 asks the owner: now S3 supplies evidence, the owner decides (O2).
- 4.7 said "Owner note in section 14": now cites O5. Other O-refs added where a question applies (O1 at G3, O4 at G2, O6 at S2, O8 at 9.2, O11 at 7.4, O12 at S1b, O13 at 12.2).
- Message naming: bridge command `host_action_invoke` versus wire `action_invoke` made explicit in 4.3; event `bt_host_pair_window` (fixture prefix `event.` dropped from prose).
- Section 3 labelled "verified" the Agent1 capability KeyboardDisplay but its source is the research doc: row now says inferred for that part.
- "378 tests" appears in 2.2, P1-F and R7 with no source in section 3: marked as a count from earlier docs, not re-counted (see handoff).
- Unlabelled "2 concurrent sessions" in 11.3 (was "N, proposed 2"): stated as a proposal.

## Handed to round 2/3

Facts and technical suspects, not fixed here:

- "378 tests" in the controller: no source in the plan; verify the count.
- Frame header authenticated as AEAD associated data: the `snow` transport API may not accept AD per message; check. Also seq is 16-bit per channel and session-level while Noise nonces are per link: check interaction with failover and gap detection across links.
- XX-then-IK flow after BLE bond: identity of the "bonded address" (BLE random/resolvable private addresses, macOS has no MAC) for the trust-on-first-use window in 4.8 step 5.
- Windows NCM: Windows 10 inbox support for USB NCM is doubtful (RNDIS is the Windows-native option); also Windows IAD/composite handling of NCM plus ACM plus FFS.
- `Controller registers Agent1 (KeyboardDisplay)`: confirm capability in `bluez.rs`; numeric comparison needs a display-capable agent.
- `RestrictAddressFamilies=AF_UNIX AF_INET AF_BLUETOOTH` with `CapabilityBoundingSet=` empty: check bluer sockets, D-Bus, AF_NETLINK needs, serial node access, listening on a non-loopback NCM address.
- `ProtectSystem=strict` plus `StateDirectory=` and `ReadWritePaths` duplicate each other; check intent.
- Chromium "147 verified" versus syntax baseline "68/69": confirm wording in the docs.
- `bluer` server-side MTU, GATT flags `encrypt-authenticated-*`, `bluer` static link story, `dbus` `vendored` feature existence.
- SMTC via the `windows` crate for controlling other apps' media sessions; `enigo` media keys on macOS; `tray-icon` event-loop claims; `rfd`, `portable-pty` ConPTY behaviour for `ssh`/`pwsh`.
- TypeSpec `@typespec/json-schema` discriminated-union support and `typify` handling.
- macOS Gatekeeper "Open Anyway" and ad-hoc signing statements; `SMAppService` signature requirement.
- Metrics sample `t` value and 300 B size estimate; 3 to 20 KB/s BLE range; "windows 11 only connection-parameter control".
- `docs/research/research.md` line 49 and the `build-image.sh` line range 74 to 257: re-verify line references.
