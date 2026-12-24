#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rebuild kali-tools.json, the Kali Linux part of the cybersecurity catalog.

    python3 gen-kali-tools.py CACHE_DIR     # downloads about 100 MB there once

Everything comes from public package indexes, nothing is typed by hand: the
tools are the packages of Kali's own menu (kali-menu) and of its kali-tools-*
and kali-linux-everything metapackages, minus the general system packages in
GENERIC. A tool is installed from the Ubuntu 26.04 archive when it is there
too, else from Kali's repository inside the Kali container (see
raye-security-tools). Tools without any command are left out.
"""
import collections
import gzip
import json
import lzma
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
KALI = "https://http.kali.org/kali/dists/kali-rolling"
UBUNTU = "http://archive.ubuntu.com/ubuntu/dists/resolute"
MENU = "https://gitlab.com/api/v4/projects/kalilinux%2Fpackages%2Fkali-menu/repository/archive.tar.gz"

# In Kali's metapackages, but not security tools (or only a part of one that
# is listed already).
GENERIC = set("""
7zip android-sdk apache2 axel bpf-linker calicoctl cgpt cifs-utils cilium-cli
colly cri-tools cryptsetup cryptsetup-bin dbeaver default-mysql-server dos2unix eksctl
ettercap-text-only expect gemini-cli git google-nexus-tools hubble ifenslave
impacket-scripts joplin kali-menu kali-tweaks kismet-core kismet-logtools koi
kubernetes-helm kustomize libsmali-java lvm2 mc mercurial mongo-tools
ncat-w32 parted php pipx plocate python3-pip python3-virtualenv
python3-wsgidav rake samba samba-common-bin screen shell-gpt slimtoolkit
snapper-gui spire stunnel subversion telnet terraform tetragon
vboot-kernel-utils vboot-utils vim vim-gtk3 vlan wgetpaste xclip xxd zeditor
zim
""".split())
# Useful tools of the Kali archive that no Kali metapackage names. (Not zeek:
# its Kali package needs an older libc and cannot be installed.)
EXTRA = {"cyberchef"}
# Same package name in Ubuntu, but another program there.
NOT_THE_SAME = {"hurl", "sbd", "spike"}
# Tools of the original catalog, whose ids and texts stay as they are.
PACK = {
    "theharvester": "theharvester", "maltego": "maltego", "owasp-zap": "zaproxy",
    "burp-suite": "burpsuite", "kismet": "kismet",
    "ghidra": "ghidra", "cutter": "rizin-cutter", "jadx": "jadx",
    "nuclei": "nuclei", "bloodhound": "bloodhound", "dradis": "dradis",
    "faraday": "faraday", "cyberchef": "cyberchef",
}
# Already in the original catalog under these packages.
PACK_ARCHIVE = set("""
nmap netdiscover arp-scan recon-ng nikto whatweb wireshark tcpdump aircrack-ng
john hashcat autopsy sleuthkit foremost radare2 yara gvm afl++ clang
python3-impacket binwalk steghide netcat-traditional socat
""".split())
# Kali's menu starts these through scripts of its own.
START = {
    "armitage": "armitage", "havoc": "havoc -h", "hydra": "hydra -h",
    "metasploit-framework": "msfconsole", "maltego": "maltego",
    "passing-the-hash": "", "readpe": "readpe --help", "uniscan": "uniscan",
}
# The main command, where neither the menu nor the package name gives it.
COMMAND = {
    "bluez": "bluetoothctl", "cupid-wpasupplicant": "cupid-wpa_supplicant",
    "hcxtools": "hcxpcapngtool", "ipv6toolkit": "scan6",
    "libhivex-bin": "hivexsh", "poshc2": "posh",
    "python3-ldapdomaindump": "ldapdomaindump",
    "qemu-system-x86": "qemu-system-x86_64", "qemu-user": "qemu-x86_64",
    "winregfs": "mount.winregfs",
}
# The first group that has the tool gives its category.
GROUPS = (
    ("voip", "VoIP"), ("database", "Databases"),
    ("social-engineering", "Social Engineering"), ("exploitation", "Exploitation"),
    ("802-11", "Wireless"),
    ("bluetooth", "Wireless"), ("rfid", "Wireless"), ("sdr", "Wireless"),
    ("wireless", "Wireless"), ("fuzzing", "Fuzzing"),
    ("reverse-engineering", "Reverse Engineering"),
    ("passwords", "Password Auditing"), ("web", "Web Security"),
    ("forensics", "Forensics"), ("recover", "Forensics"),
    ("crypto-stego", "Forensics"), ("respond", "Forensics"),
    ("sniffing-spoofing", "Network Analysis"), ("reporting", "Reporting"),
    ("post-exploitation", "Post-Exploitation"),
    ("windows-resources", "Post-Exploitation"),
    ("information-gathering", "Reconnaissance"),
    ("vulnerability", "Vulnerability Assessment"), ("hardware", "Hardware"),
    ("detect", "Network Analysis"), ("protect", "Utilities"),
    ("identify", "Vulnerability Assessment"),
)
# Else the first menu category that is known here.
MENU_CATEGORIES = (
    ("voip", "VoIP"), ("databases", "Databases"), ("wifi", "Wireless"),
    ("bluetooth", "Wireless"), ("nfc", "Wireless"), ("radio", "Wireless"),
    ("web-", "Web Security"), ("password", "Password Auditing"),
    ("brute", "Password Auditing"), ("hash", "Password Auditing"),
    ("forensic", "Forensics"), ("active-directory", "Active Directory Auditing"),
    ("kerberoasting", "Active Directory Auditing"),
    ("identity", "OSINT"), ("host-information", "OSINT"),
    ("sniffing", "Network Analysis"), ("vulnerability", "Vulnerability Assessment"),
    ("reporting", "Reporting"), ("credential", "Password Auditing"),
    ("initial-access", "Exploitation"), ("execution", "Exploitation"),
    ("resource-development", "Exploitation"),
    ("network-information", "Reconnaissance"), ("discovery", "Reconnaissance"),
    ("reconnaissance", "Reconnaissance"), ("snmp", "Reconnaissance"),
    ("smtp", "Reconnaissance"), ("ssl", "Reconnaissance"), ("cisco", "Reconnaissance"),
    ("command-and-control", "Post-Exploitation"), ("tunneling", "Post-Exploitation"),
    ("layer-protocol", "Post-Exploitation"), ("persistence", "Post-Exploitation"),
    ("privilege", "Post-Exploitation"), ("lateral", "Post-Exploitation"),
    ("evasion", "Post-Exploitation"), ("exfiltration", "Post-Exploitation"),
    ("impact", "Exploitation"),
)
# Tools that are in no menu: what their name and description say.
WORDS = (
    (r"wi-?fi|wireless|802\.11|hostapd|wpa|\bble|bluetooth|access point|pskracker|routerkey", "Wireless"),
    (r"active directory|ldap|kerberos|laps\b|ntlm|dpapi|ad cs|domain controller", "Active Directory Auditing"),
    (r"password|brute|hash|crack|wordlist|credential", "Password Auditing"),
    (r"osint|e-?mail|breach|google", "OSINT"),
    (r"https?\b|web|url|xss|xsrf|cms|jsp|php|robots", "Web Security"),
    (r"mssql|oracle|database", "Databases"),
    (r"forensic|recover|memory|volume|extract|metadata|hidden", "Forensics"),
    (r"command.and.control|\bc2\b|post.exploitation|implant|agent|backdoor|tunnel|shell", "Post-Exploitation"),
    (r"exploit|payload", "Exploitation"),
    (r"traffic|sniff|proxy|firewall|intrusion|monitor|pcap", "Network Analysis"),
    (r"secrets|vulnerabilit|audit|bucket|cloud", "Vulnerability Assessment"),
    (r"dns|domain|subdomain|port|scan|snmp|host|enumerat", "Reconnaissance"),
    (r"binary|malware|disassembl|reverse|hex editor|elf|\bpe\b", "Reverse Engineering"),
)


def fetch(cache, name, url):
    path = cache / name
    if not path.is_file():
        part = path.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=120) as src, open(part, "wb") as dst:
            while chunk := src.read(1 << 20):
                dst.write(chunk)
        part.replace(path)
    return path


def stanzas(path, opener):
    with opener(path, "rt", encoding="utf-8", errors="replace") as stream:
        for block in stream.read().split("\n\n"):
            fields = dict(re.findall(r"^([A-Za-z-]+): (.*)$", block, re.M))
            if fields:
                yield fields


def names(depends):
    return {re.split(r"[ (:|]", part.strip())[0] for part in depends.split(",") if part.strip()}


def menu_apps(path):
    """The menu entries of kali-menu by package, in file name order."""
    apps = collections.defaultdict(list)
    with tarfile.open(path) as tar:
        for member in sorted(tar.getmembers(), key=lambda m: m.name):
            if "/desktop-files/" not in member.name or not member.name.endswith(".desktop"):
                continue
            text = tar.extractfile(member).read().decode("utf-8")
            entry = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
            start = re.sub(r"\s+%\w", "", entry.get("Exec", ""))
            terminal = entry.get("Terminal") == "true"
            wrapped = re.match(r'\S*/exec-in-shell "?(.*?)"?$', start)
            if wrapped:
                start = wrapped[1]
            # everything already runs with the rights it needs
            start = re.sub(r"^pkexec ", "sudo ", start)
            if "/usr/share/kali-menu/" in start:
                start = ""
            apps[entry.get("X-Kali-Package", "")].append(
                (entry.get("Name", ""), start, terminal, entry.get("Categories", "")))
    return apps


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    cache = Path(sys.argv[1])
    cache.mkdir(parents=True, exist_ok=True)
    kali, bins, ubuntu = {}, collections.defaultdict(set), {}
    for area in ("main", "contrib", "non-free"):
        for f in stanzas(fetch(cache, f"kali-{area}.gz", f"{KALI}/{area}/binary-amd64/Packages.gz"), gzip.open):
            kali.setdefault(f["Package"], f)
        with gzip.open(fetch(cache, f"kali-contents-{area}.gz", f"{KALI}/{area}/Contents-amd64.gz"),
                       "rt", encoding="utf-8", errors="replace") as stream:
            for line in stream:
                m = re.match(r"(?:usr/)?(?:local/)?(?:s?bin|games)/(\S+)\s+(\S+)$", line)
                if m:
                    for package in m[2].split(","):
                        bins[package.split("/")[-1]].add(m[1])
    for area in ("main", "universe", "multiverse"):
        for f in stanzas(fetch(cache, f"ubuntu-{area}.xz", f"{UBUNTU}/{area}/cnf/Commands-amd64.xz"), lzma.open):
            if "commands" in f:
                ubuntu.setdefault(f["name"], (area, set(f["commands"].split(","))))
    apps = menu_apps(fetch(cache, "kali-menu.tgz", MENU))

    group = {name: names(kali.get(f"kali-tools-{name}", {}).get("Depends", "")) for name, _ in GROUPS}
    wanted = set(apps) | EXTRA
    for package, fields in kali.items():
        if package.startswith("kali-tools-") or package == "kali-linux-everything":
            wanted |= {n for n in names(fields.get("Depends", "")) if not n.startswith("kali-")}
    # a metapackage has no command of its own: kismet
    bins["kismet"] = {"kismet"}

    by_package = {package: tid for tid, package in PACK.items()}
    tools, skipped = [], []
    for package in sorted(wanted - GENERIC - PACK_ARCHIVE):
        tid = by_package.get(package, re.sub(r"[^a-z0-9]+", "-", package.lower()).strip("-"))
        native = package in ubuntu and package not in NOT_THE_SAME and tid not in PACK
        commands = ubuntu[package][1] if native else bins.get(package, set())
        if not commands or not (native or package in kali):
            skipped.append(package)
            continue
        entries = apps.get(package, [])
        # the entry that is named like the package comes first
        entries.sort(key=lambda e: e[0].lower() != package.lower())
        start, terminal = "", True
        for _, text, in_terminal, _ in entries:
            words = text.replace("sudo ", "", 1).split()
            if words and words[0] in commands:
                start, terminal = text, in_terminal
                break
        if package in START:
            start, terminal = START[package], START[package] not in ("armitage", "maltego")
        words = start.replace("sudo ", "", 1).split()
        first = words[0] if words else COMMAND[package] if package in COMMAND else package if package in commands else min(commands, key=lambda c: (len(c), c))
        category = next((label for name, label in GROUPS if package in group[name]), None)
        if category is None:
            have = ";".join(e[3] for e in entries)
            category = next((label for word, label in MENU_CATEGORIES if word in have), None)
        text = kali.get(package, {}).get("Description", "")
        text = re.sub(r"\s*\((program|programs)\)$", "", re.sub(r"[^\x20-\u2fff]+", "", text)).strip()
        if category is None:
            category = next((label for pattern, label in WORDS
                             if re.search(pattern, f"{package} {text}".lower())), "Utilities")
        if not words and first not in commands:
            sys.exit(f"{package}: {first} is not one of its commands")
        tools.append({
            "id": tid,
            "name": entries[0][0].removesuffix("-pkexec") if len(entries) == 1 else re.sub(r"^python3-", "", package),
            "category": category,
            "description": text[:1].upper() + text[1:],
            "commands": [first] + sorted(commands - {first})[:11],
            "launch": "terminal" if terminal else "gui",
            "source": ("ubuntu-multiverse" if ubuntu[package][0] == "multiverse" else "ubuntu") if native else "kali",
            "packages": [package],
            "start": start,
            # these start scripts need systemd, which the container has not
            **({"service": True} if first.endswith("-start") and not native else {}),
        })
    ids = [t["id"] for t in tools]
    if len(set(ids)) != len(ids):
        sys.exit("duplicate ids: " + ", ".join(i for i, n in collections.Counter(ids).items() if n > 1))
    if set(PACK) - set(ids):
        sys.exit("missing tools of the original catalog: " + ", ".join(set(PACK) - set(ids)))
    # one tool per line: a refresh gives a readable diff
    lines = ",\n".join(json.dumps(t, ensure_ascii=False) for t in tools)
    (HERE / "kali-tools.json").write_text('{"schema": 1, "tools": [\n' + lines + "\n]}\n", encoding="utf-8", newline="\n")
    print(f"{len(tools)} tools, {sum(t['source'] == 'kali' for t in tools)} from Kali; no command, left out: {' '.join(skipped)}")


if __name__ == "__main__":
    main()
