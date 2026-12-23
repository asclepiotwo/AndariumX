# AndariumX

**AndariumX** is an independent, unofficial fork of [Kernarium / Andarium](https://github.com/imxieyi/Kernarium) focused on running **Android 17** locally on iOS without a jailbreak, built on the User-Mode Linux (UML) and Kernarium runtime.

> **Disclaimer:** AndariumX is not affiliated with, endorsed by, or maintained by `imxieyi` or Google. It is an independent downstream project derived from GPL-2.0-or-later open-source software.

## Three-System Architecture & Independent Profiles

AndariumX extends the original app with a multi-system catalog and isolated per-profile storage (one guest runs at a time; profiles keep their own data, apps, settings, snapshots, and development policies):

- **Andarium Original** — Preserves the original LineageOS 24 / Android 17 experience and features (buttons, gestures, APK/XAPK/APKM installation, file browser, snapshots, root/Magisk, ADB, JIT, AOT, GPU acceleration, audio, camera, sensors, PiP, Siri/Shortcuts).
- **Pixel Edition** — Progressive Pixel-inspired experience using **Google Pixel 10 Pro** as a *reference* software profile, keeping reference hardware clearly separated from the host's effective resources (Apple Silicon, assigned RAM, vCPUs, JIT/AOT state). Built incrementally via systemless Magisk overlays without breaking `Andarium Original`.
- **Custom System** *(planned)* — Reserved slot for future user-provided compatible Android images.

AndariumX also prepares `Library/Systems/` for versioned external system images (manifest validation, SHA-256 verification, atomic staging, rollback, and safe fallback to the bundled system).

## Current Status

- **Phase 4 implemented (CI green on `xcode-27`):**
  - Independent iOS identity (`com.andariumx.app`, display name `AndariumX`), allowing coexistence with upstream Andarium.
  - Physical fixes from Phase 3 integrated: removed the floating `ADB LAN` pill overlapping stats (status remains exclusively in in-session Settings), added clean peer teardown/rebind across warm guest reboots in `AdbNetworkBridge`, and fixed Windows path handling in `localization.py`.
  - Upstream author credit (`imxieyi` / `imxieyi/Kernarium`) added to **Info → Acknowledgements**.
  - Stage 1 GApps builder (`build-gapps-module`) implemented in [`tools/pixel-dev/andariumx_dev.py`](tools/pixel-dev/andariumx_dev.py) with strict `privapp-permissions` validation, Android 17 GMS APEX extraction, and an independent 3-attempt anti-bootloop guard.
- **In progress:** Physical on-device validation of Stage 1 GApps (GSF, GMS, Play Store) and Google sign-in on iPhone.
- **Honest limitations:**
  - AndariumX does **not** physically emulate a Google Tensor G5 SoC or Titan M2 security chip; the iPhone's Apple Silicon executes all workloads.
  - AndariumX does **not** spoof hardware attestation, keyboxes, or **Play Integrity** certifications.
  - Hardware absent from the upstream guest (cellular radio, NFC, UWB, hardware biometrics, StrongBox) remains unavailable.

## How to Try It

1. Open the latest successful run of the [`Build AndariumX iOS (Manual)`](https://github.com/asclepiotwo/AndariumX/actions/workflows/build-andariumx-ios.yml) workflow on the `develop` branch.
2. Download the unsigned `.ipa` artifact (7-day retention) from the run summary.
3. Sideload the `.ipa` on iOS using **SideStore** (or AltStore). A free Apple ID works (7-day refresh required).
4. **JIT (optional):** Enable JIT using an external activator (such as **BariStore** or **StikDebug**) for significantly higher frame rates.
5. **Development CLI (Windows / WSL2):** Use [`tools/pixel-dev/andariumx_dev.py`](tools/pixel-dev/andariumx_dev.py) (Python 3 standard library) to build Pixel Edition / Stage 1 GApps Magisk modules, deploy over local ADB, run anonymized diagnostics (`doctor`), inspect GApps packages offline (`inspect-gapps`), capture filtered `logcat`, and perform instant rollbacks.

> **SideStore / AltStore source:** No public sideload source URL is linked yet to avoid accidentally installing upstream Andarium instead of AndariumX. A dedicated AndariumX source will be published once stable GitHub Releases are available.

## Documentation

- **AndariumX documentation (Spanish):** [`docs/andariumx/README.md`](docs/andariumx/README.md) — Project status, architecture audits, ADRs, roadmap, test strategy, and known issues.
- **Upstream technical documentation (English):**
  - [`Andarium/README.md`](Andarium/README.md) — iOS app architecture and build notes.
  - [`android/lineage-24/README.md`](android/lineage-24/README.md) — LineageOS 24 / Android 17 guest image tooling.
  - [`docs/README.md`](docs/README.md) — Runtime, kernel, and repository documentation index.
  - [`AGENTS.md`](AGENTS.md) — Repository guide for coding agents.

## Underlying Runtime Overview

AndariumX inherits the Kernarium runtime architecture:

- **Kernel:** Mainline 6.18 LTS User-Mode Linux kernel compiled natively for `arm64`, linked into an iOS runtime framework.
- **CPU execution:** Threaded interpreter and optional JIT for guest userspace (`arm64`, `arm32`, and supported workloads).
- **Graphics:** Vulkan 1.4 via [KosmicKrisp](https://docs.mesa3d.org/drivers/kosmickrisp.html) (Metal translation), OpenGL 4.6 / GLES 3.2 via [Zink](https://docs.mesa3d.org/drivers/zink.html), and hardware video encode/decode via VideoToolbox.
- **Storage & Network:** UBD virtual disks (`ext4`, `erofs`, FUSE) and userspace networking via [libslirp](https://gitlab.freedesktop.org/slirp/libslirp).

## Credits & License

- **Original project:** Huge thanks to **[imxieyi](https://github.com/imxieyi)**, creator of **[Kernarium / Andarium](https://github.com/imxieyi/Kernarium)**, which makes running real Linux and Android systems natively on iOS possible.
- **License:** This project is licensed under **GPL-2.0-or-later**, except where a file's own SPDX header states otherwise; see [`LICENSE`](LICENSE) and [`LICENSES/`](LICENSES/).
