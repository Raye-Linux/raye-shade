# raye-security-tools

Source-only Raye Shade add-on for the tools in the Start menu
cybersecurity catalog: the 42 of the pack and the Kali Linux tools. It reports what is really installed,
plans repairs/optional installs/removals, and changes the system only when
`--apply` is given. It never bundles a tool. Python 3 standard library
only; no telemetry, no network access except the installs you ask for, no scans and no service
starts.

```sh
raye-security-tools inventory                      # human-readable, five states
raye-security-tools inventory --json               # machine-readable
raye-security-tools inventory --root /mnt/image    # inspect another root
raye-security-tools repair impacket                # print the plan only
sudo raye-security-tools repair impacket --apply   # write /usr/local/bin wrappers
sudo raye-security-tools install socat --apply     # apt-get install, archive tools only
sudo raye-security-tools uninstall socat --apply   # apt-get remove + our wrappers
raye-security-tools verify nmap --json             # harmless --version probe
```

## Kali Linux tools

`kali-tools.json` lists the packages of Kali's menu and tool metapackages that
have a command, without general system software. `gen-kali-tools.py CACHE_DIR`
rebuilds it from Kali's and Ubuntu's public package indexes; then run
`theme/shell/menus/gen-security-catalog.py`.

- A tool that Ubuntu 26.04 packages too is installed with `apt-get`.
- The rest is installed in one podman container, `raye-kali`, made from the
  official `kalilinux/kali-rolling` image on the first such install. Kali's
  repository is never added to the system.
- The container shares the network, devices and `/home`, and is privileged:
  the tools need raw sockets, Wi-Fi and USB. It separates packages; it is
  **not a sandbox**. Opening a tool asks for the administrator password, then
  runs it as your own user.
- It has no systemd, so tools with a server part (marked `service`, such as
  BloodHound or DVWA) may need that server started by hand.
- A launcher is written to `/usr/local/share/applications` on install and
  removed on uninstall.
- Free all the space again: uninstall the tools, then `sudo podman rm -f
  raye-kali` and `sudo podman rmi kalilinux/kali-rolling`.

## States

| State | Meaning |
| --- | --- |
| `installed` | Present, launcher resolvable, dependencies and runtime ready. |
| `absent` | Not installed; a verified Ubuntu 26.04 (resolute) or Kali package is mapped, optional install offered. |
| `unsupported` | Not installed and not packaged by Ubuntu 26.04 or Kali, or broken there (4 tools); no install is offered. |
| `installed-but-failing` | Present, but a required command, generated wrapper, desktop launcher or package dependency is missing. |
| `requires-hardware-driver-service` | Installed and complete, but needs a wireless adapter/driver (Aircrack-ng), an OpenCL ICD (Hashcat) or an initialized GVM service; never reported as working without it. |

## What it repairs

- **Aircrack-ng**: missing runtime packages `iw`, `rfkill`, `ethtool`
  (`apt-get install`), missing helpers/commands (apt reinstall), and missing
  intermediate symlinks in `/usr/local/bin` when an `/usr/sbin` helper exists.
  A missing wireless adapter is reported as `requires-hardware-driver-service`
  and is not faked.
- **Impacket**: `python3-impacket` ships `smbclient.py` and `GetUserSPNs.py`
  under `/usr/share/doc/python3-impacket/examples/` but no
  `impacket-smbclient` or `impacket-GetUserSPNs` commands. Repair writes
  small executable wrappers in `/usr/local/bin` calling `python3` on those
  scripts; uninstall deletes only wrappers carrying our generated marker.
- **Hashcat**: missing OpenCL ICD is reported as
  `requires-hardware-driver-service`; repair installs `pocl-opencl-icd`.
- **libFuzzer**: missing runtime archive installs `libfuzzer-21-dev`.
- **Other archive tools**: missing runtime packages or commands trigger an
  apt install/reinstall plan; missing desktop launchers come from the
  `raye-shell` theme package and are reported, not invented here.
- **Greenbone/GVM**: reports `requires-hardware-driver-service` until the
  gvmd CA and notus advisories exist (`gvm-setup` run manually); no automatic
  service start.

## Desktop launchers

The 25 installed tools have entries in Start > Cybersecurity. Their `Exec=`
line goes through `/usr/bin/raye-security-tool <tool-id>` (installed by
`rift-shell`), which keeps the terminal open around CLI tools: interactive
tools run directly, tools that need arguments show their real usage and
examples before an interactive shell, packet tools ask for sudo, missing
commands show the install steps, and Autopsy starts its server and browser.
Wireshark stays a plain GUI entry. `inventory` checks that the launcher
wrapper exists and names the right tool id.

## Supported base and isolation

Built for **Raye Linux 3.0** (`ID=raye`, `VERSION_ID=3.0`,
`VERSION_CODENAME=resolute`; Ubuntu 26.04 archive). On any other base
`inventory` stays useful and read-only, while `--apply` refuses to change
anything unless `--force` is passed for testing. Package actions use the
distribution's own `apt-get`; nothing here patches or replaces official base
files, and `uninstall` never removes packages belonging to the base.

## Tests

`debian/rules` runs `python3 -m pytest -q -p no:cacheprovider tests`.
The suite builds synthetic roots under `tmp_path` and never modifies the
host or runs `apt-get`; wrapper apply/uninstall tests act only inside the
temporary root.
