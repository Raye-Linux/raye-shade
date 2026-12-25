#!/usr/bin/env python3
"""Keep the Start menu's cybersecurity catalog in step with the pack.

The catalog is the 42-tool list of the Raye Shade cybersecurity pack
(security-catalog/tools.json, copied verbatim from the pack). Start reads
it through the committed QML library plasmoids/org.rift.start/contents/ui/
securitycatalog.js, which this script writes:

    python3 shell/menus/gen-security-catalog.py            # rewrite the library
    python3 shell/menus/gen-security-catalog.py --check    # exit 1 when stale
    python3 shell/menus/gen-security-catalog.py --probe ROOT

A tool is only marked as included when its executable is confirmed in the
image and it has a local launcher in shell/menus; ENABLED is the only place
that grants that. security-catalog/packages.json maps archive-verified
tools to their Ubuntu 26.04 (resolute) packages for the optional add-on
install offered by raye-security-tools. The Kali Linux tools come after the
pack, from packages/raye-security-tools/kali-tools.json; that file also gives
most of the pack's other 17 tools a source (Kali's repository). None of them
is in the image: raye-security-tools writes their launchers when it installs
them. --probe scans a root
filesystem (an unpacked image or the package build chroot) and reports what
is really there, without changing anything.
"""
import argparse
import json
import os
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATALOG = HERE / "security-catalog" / "tools.json"
PACKAGES = HERE / "security-catalog" / "packages.json"
KALI_TOOLS = HERE.parents[2] / "packages" / "raye-security-tools" / "kali-tools.json"
OUTPUT = HERE.parent / "plasmoids" / "org.rift.start" / "contents" / "ui" / "securitycatalog.js"

# Existing icons only (Raye Shade's own icon theme, then Breeze). Every category
# gets a fitting one; tools do not carry artwork of their own.
CATEGORY_ICONS = {
    "Reconnaissance": "system-search",
    "OSINT": "applications-internet",
    "Web Security": "security-high",
    "Network Analysis": "utilities-system-monitor",
    "Wireless": "preferences-system-network",
    "Password Auditing": "lock",
    "Forensics": "utilities-log-viewer",
    "Reverse Engineering": "applications-engineering",
    "Malware Analysis": "tools-report-bug",
    "Vulnerability Assessment": "security-medium",
    "Fuzzing": "applications-development",
    "Active Directory Auditing": "preferences-system",
    "Reporting": "view-list-details",
    "Utilities": "utilities-terminal",
    "Exploitation": "security-low",
    "Post-Exploitation": "network-server",
    "Social Engineering": "system-users",
    "Databases": "server-database",
    "VoIP": "call-start",
    "Hardware": "cpu",
}
DEFAULT_ICON = "applications-other"

# The families Start shows: every category is in exactly one of them.
# Their words are in start/SecurityNames.qml, where they are translated.
GROUPS = [
    ("scan", "crosshairs", ["Reconnaissance", "OSINT", "Vulnerability Assessment"]),
    ("web", "globe", ["Web Security", "Databases"]),
    ("network", "network-wireless", ["Network Analysis", "Wireless", "VoIP"]),
    ("passwords", "lock", ["Password Auditing"]),
    ("attack", "flag", ["Exploitation", "Post-Exploitation", "Active Directory Auditing", "Social Engineering"]),
    ("forensics", "fingerprint", ["Forensics"]),
    ("malware", "format-text-code", ["Malware Analysis", "Reverse Engineering", "Fuzzing", "Hardware"]),
    ("utilities", "configure", ["Utilities", "Reporting"]),
]

# Tools verified present in the image and given a clickable launcher there.
# Everything else in the pack is catalog-only: shown as "Not included in
# this ISO", with no launcher. Never add an entry here without the local
# executable in the image and the matching shell/menus desktop file.
ENABLED = {
    "nmap": "org.rift.cybersecurity.nmap.desktop",
    "netdiscover": "org.rift.cybersecurity.netdiscover.desktop",
    "arp-scan": "org.rift.cybersecurity.arp-scan.desktop",
    "recon-ng": "org.rift.cybersecurity.recon-ng.desktop",
    "nikto": "org.rift.cybersecurity.nikto.desktop",
    "whatweb": "org.rift.cybersecurity.whatweb.desktop",
    "wireshark": "org.rift.cybersecurity.wireshark.desktop",
    "tcpdump": "org.rift.cybersecurity.tcpdump.desktop",
    "tshark": "org.rift.cybersecurity.tshark.desktop",
    "aircrack-ng": "org.rift.cybersecurity.aircrack-ng.desktop",
    "john": "org.rift.cybersecurity.john.desktop",
    "hashcat": "org.rift.cybersecurity.hashcat.desktop",
    "autopsy": "org.rift.cybersecurity.autopsy.desktop",
    "sleuthkit": "org.rift.cybersecurity.sleuthkit.desktop",
    "foremost": "org.rift.cybersecurity.foremost.desktop",
    "radare2": "org.rift.cybersecurity.radare2.desktop",
    "yara": "org.rift.cybersecurity.yara.desktop",
    "greenbone": "org.rift.cybersecurity.greenbone.desktop",
    "aflpp": "org.rift.cybersecurity.aflpp.desktop",
    "libfuzzer": "org.rift.cybersecurity.libfuzzer.desktop",
    "impacket": "org.rift.cybersecurity.impacket.desktop",
    "binwalk": "org.rift.cybersecurity.binwalk.desktop",
    "steghide": "org.rift.cybersecurity.steghide.desktop",
    "netcat": "org.rift.cybersecurity.netcat.desktop",
    "socat": "org.rift.cybersecurity.socat.desktop",
}

# The wrapper installed by rift-shell for every terminal launcher and Autopsy.
WRAPPER = "raye-security-tool"

# Where an image keeps executables. Probe looks at the same places a login
# shell would, under the given root.
BIN_DIRS = ("usr/bin", "usr/sbin", "bin", "sbin", "usr/local/bin", "usr/local/sbin")


def fail(message):
    print(f"gen-security-catalog.py: {message}", file=sys.stderr)
    return 1


def load_catalog():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    tools = data.get("tools")
    if not isinstance(tools, list):
        raise ValueError("tools must be a list")
    if data.get("tool_count") != len(tools):
        raise ValueError("tool_count does not match the number of tools")
    seen = set()
    categories = []
    for tool in tools:
        for key in ("id", "name", "category", "description"):
            if not isinstance(tool.get(key), str) or not tool[key]:
                raise ValueError(f"tool {tool.get('id', '?')}: missing {key}")
        if not isinstance(tool.get("commands"), list) or not tool["commands"]:
            raise ValueError(f"tool {tool['id']}: missing commands")
        if not all(isinstance(c, str) and c for c in tool["commands"]):
            raise ValueError(f"tool {tool['id']}: bad command")
        if tool.get("launch") not in ("terminal", "gui"):
            raise ValueError(f"tool {tool['id']}: launch must be terminal or gui")
        if tool["id"] in seen:
            raise ValueError(f"duplicate tool id: {tool['id']}")
        seen.add(tool["id"])
        if tool["category"] not in categories:
            categories.append(tool["category"])
    wrapper = HERE / WRAPPER
    if not wrapper.is_file() or not os.access(wrapper, os.X_OK):
        raise ValueError(f"{WRAPPER}: launcher wrapper is missing or not executable")
    for tid, desktop in ENABLED.items():
        if tid not in seen:
            raise ValueError(f"ENABLED names unknown tool: {tid}")
        entry = HERE / desktop
        if not entry.is_file():
            raise ValueError(f"ENABLED launcher is missing: shell/menus/{desktop}")
        text = entry.read_text(encoding="utf-8")
        m = re.search(r"^Exec=(.+)$", text, re.M)
        if not m:
            raise ValueError(f"{desktop}: no Exec=")
        try:
            parts = shlex.split(m.group(1))
        except ValueError as exc:
            raise ValueError(f"{desktop}: bad Exec=: {exc}") from exc
        if not parts:
            raise ValueError(f"{desktop}: empty Exec=")
        exe = parts[0]
        tool = next(t for t in tools if t["id"] == tid)
        wrapped = tid == "autopsy" or tool["launch"] == "terminal"
        if wrapped:
            if len(parts) != 2 or os.path.basename(exe) != WRAPPER or parts[1] != tid:
                raise ValueError(
                    f"{desktop}: Exec must be {WRAPPER} {tid!r}, got {m.group(1)!r}")
        elif exe not in tool["commands"]:
            raise ValueError(f"{desktop}: Exec {exe!r} is not a command of {tid}")
        if "Terminal=true" not in text and tool["launch"] == "terminal":
            raise ValueError(f"{desktop}: terminal tool must use Terminal=true")
        if "Terminal=true" in text and tool["launch"] != "terminal":
            raise ValueError(f"{desktop}: GUI tool must not use Terminal=true")
    return data, tools, categories


def load_packages(tools):
    """Read and validate the archive package map for optional installs.

    Only tools verified in the Ubuntu 26.04 (resolute) archive have a
    package; the rest carry a truthful note and are never installable.
    """
    data = json.loads(PACKAGES.read_text(encoding="utf-8"))
    if data.get("schema") != 1:
        raise ValueError("packages.json: schema must be 1")
    entries = data.get("tools")
    if not isinstance(entries, dict):
        raise ValueError("packages.json: tools must be an object")
    ids = {tool["id"] for tool in tools}
    unknown = sorted(set(entries) - ids)
    if unknown:
        raise ValueError("packages.json: unknown tool ids: " + ", ".join(unknown))
    missing = sorted(ids - set(entries))
    if missing:
        raise ValueError("packages.json: missing tool ids: " + ", ".join(missing))
    for tid, entry in entries.items():
        if not isinstance(entry, dict):
            raise ValueError(f"packages.json: {tid}: entry must be an object")
        if not isinstance(entry.get("installable"), bool):
            raise ValueError(f"packages.json: {tid}: installable must be a boolean")
        pkgs = entry.get("packages")
        if not isinstance(pkgs, list) or not all(isinstance(p, str) and p for p in pkgs):
            raise ValueError(f"packages.json: {tid}: packages must be a list of names")
        if entry["installable"]:
            if not pkgs:
                raise ValueError(f"packages.json: {tid}: installable without a package")
            if entry.get("package") not in pkgs:
                raise ValueError(f"packages.json: {tid}: package must be in packages")
            if not isinstance(entry.get("source"), str) or not entry["source"]:
                raise ValueError(f"packages.json: {tid}: missing source")
        else:
            if pkgs or entry.get("package") or entry.get("source"):
                raise ValueError(f"packages.json: {tid}: unsupported tool must not map a package")
            if not isinstance(entry.get("note"), str) or not entry["note"]:
                raise ValueError(f"packages.json: {tid}: unsupported tool needs a note")
    installable = {tid for tid, entry in entries.items() if entry["installable"]}
    if installable != set(ENABLED):
        raise ValueError("packages.json: installable tools must match the enabled launchers")
    return entries


def load_kali_tools():
    entries = json.loads(KALI_TOOLS.read_text(encoding="utf-8"))["tools"]
    for entry in entries:
        if not re.fullmatch(r"[a-z0-9-]+", entry["id"]):
            raise ValueError(f"kali-tools.json: bad tool id: {entry['id']}")
        if entry["id"] in ENABLED:
            raise ValueError(f"kali-tools.json: {entry['id']} is already in the image")
    return entries


def kali_record(entry):
    return {
        "id": entry["id"],
        "name": entry["name"],
        "category": entry["category"],
        "description": entry["description"],
        "commands": entry["commands"],
        "launch": entry["launch"],
        "icon": CATEGORY_ICONS.get(entry["category"], DEFAULT_ICON),
        "available": False,
        "launcherId": f"org.rift.cybersecurity.{entry['id']}.desktop",
        "installable": True,
        "package": entry["packages"][0],
        "packages": entry["packages"],
        "installSource": entry["source"],
        "note": "",
    }


def render(data, tools, categories, packages, kali):
    records = []
    sources = {entry["id"]: kali_record(entry) for entry in kali}
    for tool in tools:
        desktop = ENABLED.get(tool["id"], "")
        pkg = packages[tool["id"]]
        records.append({
            "id": tool["id"],
            "name": tool["name"],
            "category": tool["category"],
            "description": tool["description"],
            "commands": tool["commands"],
            "launch": tool["launch"],
            "icon": CATEGORY_ICONS.get(tool["category"], DEFAULT_ICON),
            "available": bool(desktop),
            "launcherId": desktop,
            "installable": pkg["installable"],
            "package": pkg["package"],
            "packages": pkg["packages"],
            "installSource": pkg["source"],
            "note": pkg["note"],
        })
        source = sources.pop(tool["id"], None)
        if source:
            records[-1].update({key: source[key] for key in (
                "launcherId", "installable", "package", "packages", "installSource", "note")})
    extra = sorted(sources.values(), key=lambda r: r["name"].lower())
    categories = categories + sorted({r["category"] for r in extra} - set(categories))
    grouped = [c for _, _, members in GROUPS for c in members]
    if sorted(grouped) != sorted(categories):
        raise ValueError("GROUPS must hold every category exactly once: "
                         + ", ".join(sorted(set(grouped) ^ set(categories))))
    groups = [{"id": gid, "icon": icon, "categories": members} for gid, icon, members in GROUPS]
    # one line per Kali tool, so the file stays readable
    pack = json.dumps(records, ensure_ascii=False, indent=4)
    everything = pack[:-2] + "".join(
        ",\n    " + json.dumps(r, ensure_ascii=False) for r in extra) + "\n]"
    records += extra
    lines = [
        "// Generated by shell/menus/gen-security-catalog.py from",
        "// shell/menus/security-catalog/tools.json. Do not edit: change the",
        "// catalog or the generator and run it again.",
        ".pragma library",
        "",
        "var catalogVersion = " + json.dumps(data.get("catalog_version", ""), ensure_ascii=False),
        "var osTarget = " + json.dumps(data.get("os_target", ""), ensure_ascii=False),
        "var toolCount = " + json.dumps(len(records)),
        "",
        "// The categories in catalog order.",
        "var categories = " + json.dumps(categories, ensure_ascii=False, indent=4),
        "",
        "// The families Start shows, each with its categories.",
        "var groups = " + json.dumps(groups, ensure_ascii=False, indent=4),
        "",
        "// Every tool of the pack, with its catalog fields verbatim, then the",
        "// Kali Linux tools. Only available tools are in the image; installable",
        "// tools have a verified Ubuntu or Kali package, the others never do.",
        "var tools = " + everything,
        "",
        "function normalize(value) {",
        "    return String(value === undefined || value === null ? \"\" : value).toLowerCase()",
        "}",
        "",
        "function matches(tool, query, category) {",
        "    if (category && tool.category !== category)",
        "        return false",
        "    var q = normalize(query).trim()",
        "    if (q === \"\")",
        "        return true",
        "    var haystack = normalize([tool.name, tool.category, tool.description, tool.id, tool.commands.join(\" \")].join(\" \"))",
        "    var words = q.split(/\\s+/)",
        "    for (var i = 0; i < words.length; ++i) {",
        "        if (haystack.indexOf(words[i]) < 0)",
        "            return false",
        "    }",
        "    return true",
        "}",
        "",
        "// Tools matching a free-text query and an optional exact category, in catalog order.",
        "function filter(query, category) {",
        "    var out = []",
        "    for (var i = 0; i < tools.length; ++i) {",
        "        if (matches(tools[i], query, category))",
        "            out.push(tools[i])",
        "    }",
        "    return out",
        "}",
        "",
        "// The family of a category.",
        "function groupOf(category) {",
        "    for (var i = 0; i < groups.length; ++i) {",
        "        if (groups[i].categories.indexOf(category) >= 0)",
        "            return groups[i]",
        "    }",
        "    return null",
        "}",
        "",
        "function groupById(id) {",
        "    for (var i = 0; i < groups.length; ++i) {",
        "        if (groups[i].id === id)",
        "            return groups[i]",
        "    }",
        "    return null",
        "}",
        "",
        "function toolById(id) {",
        "    for (var i = 0; i < tools.length; ++i) {",
        "        if (tools[i].id === id)",
        "            return tools[i]",
        "    }",
        "    return null",
        "}",
        "",
        "function availableTools() {",
        "    return tools.filter(function (tool) { return tool.available })",
        "}",
        "",
    ]
    return "\n".join(lines), records


def resolve_in_root(root, relative):
    """Follow a path and its symlinks inside root, never against the host.

    Image symlinks such as /usr/bin/nc -> /etc/alternatives/nc -> /bin/nc.openbsd
    are absolute inside the image; resolving them from the build host would
    look at the host's /etc and /bin instead of the root being probed.
    Returns None for a symlink loop.
    """
    parts = [p for p in Path(relative).parts if p not in ("", "/", ".")]
    resolved = []
    hops = 0
    while parts:
        part = parts.pop(0)
        if part == "..":
            if resolved:
                resolved.pop()
            continue
        candidate = root.joinpath(*resolved, part)
        if candidate.is_symlink():
            hops += 1
            if hops > 40:
                return None
            target = os.readlink(candidate)
            target_parts = [p for p in Path(target).parts if p not in ("", "/", ".")]
            if target.startswith("/"):
                resolved = []
            parts = target_parts + parts
        else:
            resolved.append(part)
    return root.joinpath(*resolved)


def probe(root):
    root = Path(root)
    if not root.is_dir():
        return fail(f"probe root is not a directory: {root}")
    present = {}
    for tool in json.loads(CATALOG.read_text(encoding="utf-8"))["tools"]:
        found = []
        for command in tool["commands"]:
            for rel in BIN_DIRS:
                path = resolve_in_root(root, f"{rel}/{command}")
                if path is not None and path.is_file() and path.stat().st_mode & 0o111:
                    found.append("/" + rel + "/" + command)
                    break
            if found:
                break
        if found:
            present[tool["id"]] = found[0]
    print(f"probed {root}:")
    for tool_id in present:
        desktop = ENABLED.get(tool_id, "")
        print(f"  present  {tool_id}: {present[tool_id]}  launcher={desktop or 'NONE'}")
    missing_launchers = [tid for tid in ENABLED if tid not in present]
    unlisted = [tid for tid in present if tid not in ENABLED]
    absent = len(json.loads(CATALOG.read_text(encoding="utf-8"))["tools"]) - len(present)
    print(f"  absent   {absent}")
    if missing_launchers:
        print("enabled tools without an executable in the root: " + ", ".join(missing_launchers), file=sys.stderr)
    if unlisted:
        print("executables present but not enabled (no launcher yet): " + ", ".join(unlisted), file=sys.stderr)
    return 1 if (missing_launchers or unlisted) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="exit 1 when the committed library is stale")
    parser.add_argument("--probe", metavar="ROOT", help="scan a root filesystem for the catalog's commands")
    args = parser.parse_args()
    if args.probe:
        return probe(args.probe)
    try:
        data, tools, categories = load_catalog()
        packages = load_packages(tools)
        kali = load_kali_tools()
    except (OSError, ValueError) as exc:
        return fail(str(exc))
    content, records = render(data, tools, categories, packages, kali)
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != content:
            return fail(f"{OUTPUT.relative_to(HERE.parent.parent)} is stale: run shell/menus/gen-security-catalog.py")
        print(f"security catalog is current: {len(records)} tools, {len(ENABLED)} enabled")
        return 0
    OUTPUT.write_text(content, encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT}: {len(records)} tools, {len(ENABLED)} enabled")
    return 0


if __name__ == "__main__":
    sys.exit(main())
