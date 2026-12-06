# Reference

Living reference pages for the product as it is built. They describe current behaviour and carry no plan or task vocabulary. Project management files (research, plans, todo, ledger) live one level up in `docs/project/`.

## architecture/

- [Overview](architecture/overview.md): what the project is, goals and non-goals, reading order.
- [Architecture](architecture/architecture.md): processes, protocols and the security model.
- [Dependency surface](architecture/dependency-surface.md): what the kiosk depends on and where each dependency comes from.

## dev/

- [Current state](dev/development.md): what is implemented and running, and how it was verified.
- [Build and flash](dev/yocto-build-and-flash.md): building, customizing and flashing the yocto-superbird image.
- [Package manager](dev/pkg-manager.md): options evaluated for on-device packages.

## ops/

- [Users, passwords and remote access](ops/users.md): account model, first-boot password, the unlock and remote login.

## device/

- [Hardware](device/hardware.md): the device at a glance, USB modes and Device settings.
- [Terminal](device/terminal.md): the on-device terminal, its wire protocol and settings menu.
- [Wi-Fi](device/wifi.md): Wi-Fi support through a USB dock and the menu screens.

Screenshots and logos live outside `docs/` in the repo-root `design/` directory (`design/screenshots/`, `design/logo/`).
