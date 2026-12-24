# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic-root tests for raye-security-tools.

Nothing here reads or changes the host: every probe and every applied
action works on a temporary root, and apt-get is skipped for alternate
roots.
"""
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1]
SCRIPT = PKG / "raye-security-tools"

TOOL_IDS = (
    "nmap", "netdiscover", "arp-scan", "theharvester", "recon-ng", "maltego",
    "owasp-zap", "burp-suite", "nikto", "whatweb",
    "wireshark", "tcpdump", "tshark", "zeek", "kismet", "aircrack-ng",
    "john", "hashcat", "autopsy", "sleuthkit", "volatility3", "foremost",
    "ghidra", "radare2", "cutter", "jadx", "yara", "capa", "floss",
    "greenbone", "nuclei", "aflpp", "libfuzzer",
    "bloodhound", "impacket", "dradis", "faraday",
    "cyberchef", "binwalk", "steghide", "netcat", "socat",
)
ARCHIVE_IDS = (
    "nmap", "netdiscover", "arp-scan", "recon-ng", "nikto", "whatweb",
    "wireshark", "tcpdump", "tshark", "aircrack-ng", "john", "hashcat",
    "autopsy", "sleuthkit", "foremost", "radare2", "yara", "greenbone",
    "aflpp", "libfuzzer", "impacket", "binwalk", "steghide", "netcat",
    "socat",
)


UNSUPPORTED_IDS = ("zeek", "volatility3", "capa", "floss")


def load_module():
    loader = importlib.machinery.SourceFileLoader("raye_security_tools", str(SCRIPT))
    spec = importlib.util.spec_from_loader("raye_security_tools", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


mod = load_module()


def write_file(root, rel, text=""):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def add_exec(root, rel, body="#!/bin/sh\necho ok\n"):
    path = write_file(root, rel, body)
    path.chmod(0o755)
    return path


def add_base(root):
    write_file(root, "etc/os-release",
               'ID=raye\nVERSION_ID="3.0"\nVERSION_CODENAME=resolute\n')


def set_dpkg(root, packages):
    blocks = [
        f"Package: {name}\nStatus: install ok installed\nVersion: {version}"
        for name, version in packages.items()
    ]
    write_file(root, "var/lib/dpkg/status", "\n\n".join(blocks) + "\n")


def add_launcher(root, tid, exec_cmd=None):
    tool = mod.BY_ID[tid]
    command = exec_cmd or tool["commands"][0]
    write_file(root, f"usr/share/applications/org.rift.cybersecurity.{tid}.desktop",
               "[Desktop Entry]\nType=Application\n"
               f"Name={tool['name']}\nExec={command}\nTerminal=true\n")


def run_cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, timeout=60)


def inventory(root, *extra):
    result = run_cli("inventory", "--root", str(root), "--json", *extra)
    assert result.returncode == 0, result.stderr or result.stdout
    return json.loads(result.stdout)


def by_id(data):
    return {tool["id"]: tool for tool in data["tools"]}


def installed_tool(root, tid, version="1.0-1", command=None, pkg=None):
    tool = mod.BY_ID[tid]
    command = command or tool["commands"][0]
    pkg = pkg or (tool.get("pkgs") or [tid])[0]
    set_dpkg(root, {**(mod.read_dpkg_status(root)), pkg: version})
    add_exec(root, f"usr/bin/{command}")
    add_launcher(root, tid, command)


def test_metadata_covers_the_catalog():
    # the 42 tools of the pack first, then the Kali Linux tools
    assert [tool["id"] for tool in mod.TOOLS[:42]] == list(TOOL_IDS)
    assert [tool["id"] for tool in mod.TOOLS[:42] if not tool.get("extra")
            and tool.get("pkgs")] == list(ARCHIVE_IDS)
    assert [tool["id"] for tool in mod.TOOLS if not tool.get("pkgs")] == list(UNSUPPORTED_IDS)
    assert len(mod.TOOLS) == len(mod.BY_ID) > 600
    for tool in mod.TOOLS:
        assert tool["launch"] in ("terminal", "gui"), tool["id"]
        assert tool["commands"], tool["id"]
        if not tool.get("pkgs"):
            assert tool.get("note"), tool["id"]


def test_empty_supported_root_reports_absent_and_unsupported(tmp_path):
    add_base(tmp_path)
    data = inventory(tmp_path)
    assert data["schema"] == 1
    assert data["os_target"] == "Raye Shade"
    assert data["base"]["supported"] is True
    assert data["base"]["codename"] == "resolute"
    records = by_id(data)
    assert list(records)[:42] == list(TOOL_IDS)
    assert data["summary"] == {
        "total": len(mod.TOOLS), "installed": 0, "absent": len(mod.TOOLS) - 4, "unsupported": 4,
        "requires-hardware-driver-service": 0, "installed-but-failing": 0,
    }
    required_fields = {
        "id", "name", "category", "state", "reason", "detail", "version",
        "package", "packages", "commands", "command_paths", "found_path",
        "install_source", "source_note", "launcher_id", "launcher",
        "launcher_exists", "launcher_ok", "missing_commands",
        "missing_packages", "deps_ok", "runtime_ok", "launch_check",
        "can_install", "can_repair", "can_uninstall",
    }
    for rec in records.values():
        assert required_fields <= set(rec), rec["id"]
        assert rec["launch_check"] == "not-run"
        assert rec["found_path"] == ""
    for tid in ARCHIVE_IDS:
        rec = records[tid]
        assert rec["state"] == "absent", tid
        assert rec["can_install"] is True and rec["can_repair"] is False
        assert rec["package"] in rec["packages"]
        assert "resolute" in rec["install_source"]
    for tid in UNSUPPORTED_IDS:
        rec = records[tid]
        assert rec["state"] == "unsupported", tid
        assert rec["can_install"] is False and rec["can_repair"] is False
        assert rec["can_uninstall"] is False
        assert rec["install_source"] == ""
        assert "no install" in rec["detail"].lower() or "no automatic install" in rec["detail"].lower()
    # nikto is in multiverse, recorded in the source note
    assert "multiverse" in records["nikto"]["install_source"]


def test_text_inventory_and_single_tool(tmp_path):
    add_base(tmp_path)
    result = run_cli("inventory", "--root", str(tmp_path))
    assert result.returncode == 0, result.stderr
    assert "Raye Shade cybersecurity tools" in result.stdout
    assert f"absent {len(mod.TOOLS) - 4}" in result.stdout and "unsupported 4" in result.stdout
    single = inventory(tmp_path, "nmap")
    assert single["tools"][0]["id"] == "nmap"
    unknown = run_cli("inventory", "--root", str(tmp_path), "nosuchtool")
    assert unknown.returncode == 2


def test_installed_tool_with_launcher_and_clean_uninstall_plan(tmp_path):
    add_base(tmp_path)
    installed_tool(tmp_path, "socat", version="1.8.1.1-1ubuntu0.1")
    rec = by_id(inventory(tmp_path))["socat"]
    assert rec["state"] == "installed"
    assert rec["found_path"] == "/usr/bin/socat"
    assert rec["version"] == "1.8.1.1-1ubuntu0.1"
    assert rec["launcher_exists"] is True and rec["launcher_ok"] is True
    assert rec["deps_ok"] is True and rec["runtime_ok"] is True
    assert rec["can_install"] is False
    assert rec["can_repair"] is False
    assert rec["can_uninstall"] is True
    plan = run_cli("uninstall", "socat", "--root", str(tmp_path), "--json")
    assert plan.returncode == 0, plan.stderr
    payload = json.loads(plan.stdout)
    assert payload["applied"] is False
    assert payload["plan"] == ["apt-get remove -y socat"]
    # dry run changed nothing
    assert by_id(inventory(tmp_path))["socat"]["state"] == "installed"


def test_wrapper_launcher_must_resolve_and_name_the_tool(tmp_path):
    add_base(tmp_path)
    set_dpkg(tmp_path, {"nmap": "7.98+dfsg-1"})
    add_exec(tmp_path, "usr/bin/nmap")
    add_launcher(tmp_path, "nmap", "/usr/bin/raye-security-tool nmap")
    rec = by_id(inventory(tmp_path))["nmap"]
    assert rec["state"] == "installed-but-failing"
    assert rec["reason"] == "launcher-exec-missing"
    assert rec["launcher_exists"] is True and rec["launcher_ok"] is False

    add_exec(tmp_path, "usr/bin/raye-security-tool",
             "#!/bin/sh\n# generated by raye-security-tools\n")
    rec = by_id(inventory(tmp_path))["nmap"]
    assert rec["state"] == "installed"
    assert rec["launcher_ok"] is True

    # A wrapper without the tool id (or for another tool) is not a valid launcher.
    add_launcher(tmp_path, "nmap", "/usr/bin/raye-security-tool socat")
    rec = by_id(inventory(tmp_path))["nmap"]
    assert rec["state"] == "installed-but-failing"
    assert rec["reason"] == "launcher-exec-missing"
    add_launcher(tmp_path, "nmap", "/usr/bin/raye-security-tool")
    assert by_id(inventory(tmp_path))["nmap"]["launcher_ok"] is False


def test_absolute_symlinks_resolve_inside_the_root(tmp_path):
    add_base(tmp_path)
    installed_tool(tmp_path, "netcat", command="nc", pkg="netcat-openbsd")
    # replace the regular file with the Debian alternatives chain
    (tmp_path / "usr/bin/nc").unlink()
    add_exec(tmp_path, "usr/bin/nc.openbsd")
    write_file(tmp_path, "etc/alternatives/nc", "")
    (tmp_path / "etc/alternatives/nc").unlink()
    os.symlink("/bin/nc.openbsd", tmp_path / "etc/alternatives/nc")
    os.symlink("/etc/alternatives/nc", tmp_path / "usr/bin/nc")
    os.symlink("usr/bin", tmp_path / "bin")
    rec = by_id(inventory(tmp_path))["netcat"]
    assert rec["state"] == "installed"
    assert rec["found_path"] == "/usr/bin/nc"


def test_missing_launcher_is_reported_and_not_invented(tmp_path):
    add_base(tmp_path)
    set_dpkg(tmp_path, {"nmap": "7.98+dfsg-1"})
    add_exec(tmp_path, "usr/bin/nmap")
    rec = by_id(inventory(tmp_path))["nmap"]
    assert rec["state"] == "installed-but-failing"
    assert rec["reason"] == "launcher-missing"
    assert rec["can_repair"] is False
    assert rec["can_uninstall"] is True
    plan = run_cli("repair", "nmap", "--root", str(tmp_path), "--json")
    assert plan.returncode == 1
    payload = json.loads(plan.stdout)
    assert payload["ok"] is False and "no automatic repair" in payload["message"]


def test_missing_runtime_command_is_failing_and_repairable(tmp_path):
    add_base(tmp_path)
    installed_tool(tmp_path, "wireshark", command="wireshark", pkg="wireshark")
    rec = by_id(inventory(tmp_path))["wireshark"]
    assert rec["state"] == "installed-but-failing"
    assert rec["reason"] == "dependency-missing"
    assert rec["can_repair"] is True
    assert "dumpcap" in rec["detail"]
    plan = run_cli("repair", "wireshark", "--root", str(tmp_path), "--json")
    assert plan.returncode == 0
    payload = json.loads(plan.stdout)
    assert payload["applied"] is False
    assert payload["plan"] == ["apt-get install --reinstall -y --no-install-recommends wireshark"]
    # adding dumpcap fixes the installed state
    add_exec(tmp_path, "usr/bin/dumpcap")
    assert by_id(inventory(tmp_path))["wireshark"]["state"] == "installed"


def test_aircrack_ng_dependencies_adapter_and_reinstall_plan(tmp_path):
    root = tmp_path
    add_base(root)
    installed_tool(root, "aircrack-ng", version="1:1.7-2")
    for helper in ("airmon-ng", "airodump-ng", "aireplay-ng", "airbase-ng"):
        add_exec(root, f"usr/sbin/{helper}")
    data = inventory(root)
    rec = by_id(data)["aircrack-ng"]
    assert rec["state"] == "installed-but-failing"
    assert rec["reason"] == "dependency-missing"
    assert rec["missing_packages"] == ["iw", "rfkill", "ethtool"]
    assert rec["can_repair"] is True
    plan = run_cli("repair", "aircrack-ng", "--root", str(root), "--json")
    assert plan.returncode == 0, plan.stderr
    assert json.loads(plan.stdout)["plan"] == [
        "apt-get install -y --no-install-recommends iw rfkill ethtool"
    ]
    assert by_id(inventory(root))["aircrack-ng"]["state"] == "installed-but-failing"

    # dependencies installed, but no compatible wireless adapter/driver
    set_dpkg(root, {"aircrack-ng": "1:1.7-2", "iw": "6.17-1",
                    "rfkill": "2.41.3-3ubuntu2.4", "ethtool": "1:6.19-1"})
    rec = by_id(inventory(root))["aircrack-ng"]
    assert rec["state"] == "requires-hardware-driver-service"
    assert rec["reason"] == "wireless-adapter-missing"
    assert rec["can_repair"] is False and rec["can_uninstall"] is True
    nofix = run_cli("repair", "aircrack-ng", "--root", str(root), "--json")
    assert nofix.returncode == 1
    assert json.loads(nofix.stdout)["ok"] is False

    (root / "sys/class/net/wlan0/phy80211").mkdir(parents=True)
    assert by_id(inventory(root))["aircrack-ng"]["state"] == "installed"

    # a package helper file gone is an incomplete install -> apt reinstall
    (root / "usr/sbin/airmon-ng").unlink()
    rec = by_id(inventory(root))["aircrack-ng"]
    assert rec["state"] == "installed-but-failing"
    assert rec["reason"] == "incomplete-install"
    plan = run_cli("repair", "aircrack-ng", "--root", str(root), "--json")
    assert json.loads(plan.stdout)["plan"] == [
        "apt-get install --reinstall -y --no-install-recommends aircrack-ng"
    ]


def test_hashcat_needs_opencl_driver_and_can_plan_pocl(tmp_path):
    add_base(tmp_path)
    installed_tool(tmp_path, "hashcat", version="7.1.2+ds1-3")
    rec = by_id(inventory(tmp_path))["hashcat"]
    assert rec["state"] == "requires-hardware-driver-service"
    assert rec["reason"] == "opencl-missing"
    assert rec["can_repair"] is True
    plan = run_cli("repair", "hashcat", "--root", str(tmp_path), "--json")
    assert plan.returncode == 0
    assert json.loads(plan.stdout)["plan"] == [
        "apt-get install -y --no-install-recommends pocl-opencl-icd"
    ]
    write_file(tmp_path, "etc/OpenCL/vendors/pocl.icd", "libpocl.so\n")
    assert by_id(inventory(tmp_path))["hashcat"]["state"] == "installed"


def test_greenbone_reports_uninitialized_service_without_faking_it(tmp_path):
    add_base(tmp_path)
    installed_tool(tmp_path, "greenbone", version="25.04.3", command="gvm-start", pkg="gvm")
    rec = by_id(inventory(tmp_path))["greenbone"]
    assert rec["state"] == "requires-hardware-driver-service"
    assert rec["reason"] == "gvm-not-initialized"
    assert rec["can_repair"] is False
    write_file(tmp_path, "var/lib/gvm/private/CA/serverkey.pem", "dummy\n")
    assert by_id(inventory(tmp_path))["greenbone"]["state"] == "requires-hardware-driver-service"
    (tmp_path / "var/lib/notus/products").mkdir(parents=True)
    assert by_id(inventory(tmp_path))["greenbone"]["state"] == "installed"


def test_libfuzzer_runtime_archive_check(tmp_path):
    add_base(tmp_path)
    installed_tool(tmp_path, "libfuzzer", version="1:21.1.6-71",
                   command="clang", pkg="clang")
    rec = by_id(inventory(tmp_path))["libfuzzer"]
    assert rec["state"] == "installed-but-failing"
    assert rec["reason"] == "libfuzzer-runtime-missing"
    plan = run_cli("repair", "libfuzzer", "--root", str(tmp_path), "--json")
    assert json.loads(plan.stdout)["plan"] == [
        "apt-get install -y --no-install-recommends libfuzzer-21-dev"
    ]
    runtime = tmp_path / "usr/lib/llvm-21/lib/clang/21/lib/linux/libclang_rt.fuzzer-x86_64.a"
    write_file(tmp_path, str(runtime.relative_to(tmp_path)), "archive\n")
    assert by_id(inventory(tmp_path))["libfuzzer"]["state"] == "installed"


def test_impacket_wrapper_repair_apply_and_clean_uninstall(tmp_path):
    root = tmp_path
    add_base(root)
    set_dpkg(root, {"python3-impacket": "0.13.0-2"})
    write_file(root, "usr/share/doc/python3-impacket/examples/smbclient.py", "print('smb')\n")
    write_file(root, "usr/share/doc/python3-impacket/examples/GetUserSPNs.py", "print('spn')\n")
    add_launcher(root, "impacket", "impacket-smbclient")

    rec = by_id(inventory(root))["impacket"]
    assert rec["state"] == "installed-but-failing"
    assert rec["reason"] == "executable-missing"
    assert rec["missing_commands"] == ["impacket-smbclient", "impacket-GetUserSPNs"]
    assert rec["launcher_exists"] is True and rec["launcher_ok"] is False
    assert rec["can_repair"] is True and rec["can_uninstall"] is True

    dry = run_cli("repair", "impacket", "--root", str(root), "--json")
    assert dry.returncode == 0, dry.stderr
    payload = json.loads(dry.stdout)
    assert payload["applied"] is False
    assert payload["plan"] == [
        "write launcher /usr/local/bin/impacket-smbclient",
        "write launcher /usr/local/bin/impacket-GetUserSPNs",
    ]
    assert not (root / "usr/local/bin/impacket-smbclient").exists()

    applied = run_cli("repair", "impacket", "--root", str(root), "--json", "--apply")
    assert applied.returncode == 0, applied.stdout + applied.stderr
    payload = json.loads(applied.stdout)
    assert payload["ok"] is True and payload["applied"] is True
    assert payload["state_after"] == "installed"
    wrapper = root / "usr/local/bin/impacket-smbclient"
    assert wrapper.is_file() and os.access(wrapper, os.X_OK)
    text = wrapper.read_text(encoding="utf-8")
    assert "generated by raye-security-tools" in text
    assert 'exec python3 "/usr/share/doc/python3-impacket/examples/smbclient.py" "$@"' in text
    assert (root / "usr/local/bin/impacket-GetUserSPNs").is_file()

    rec = by_id(inventory(root))["impacket"]
    assert rec["state"] == "installed"
    assert rec["command_paths"]["impacket-smbclient"] == "/usr/local/bin/impacket-smbclient"

    uninstall_dry = run_cli("uninstall", "impacket", "--root", str(root), "--json")
    assert uninstall_dry.returncode == 0
    plan = json.loads(uninstall_dry.stdout)["plan"]
    assert "apt-get remove -y python3-impacket" in plan
    assert "remove generated file /usr/local/bin/impacket-smbclient" in plan
    assert wrapper.exists()

    removed = run_cli("uninstall", "impacket", "--root", str(root), "--json", "--apply")
    assert removed.returncode == 0, removed.stdout + removed.stderr
    payload = json.loads(removed.stdout)
    assert payload["ok"] is True
    assert not wrapper.exists()
    assert not (root / "usr/local/bin/impacket-GetUserSPNs").exists()
    # apt-get is skipped for an alternate root, so the package stays behind
    assert any("apt-get step not run for an alternate root" in line for line in payload["output"])
    assert payload["state_after"] == "installed-but-failing"


def test_impacket_falls_back_to_reinstall_when_examples_are_missing(tmp_path):
    add_base(tmp_path)
    installed_tool(tmp_path, "impacket", pkg="python3-impacket")
    add_launcher(tmp_path, "impacket", "impacket-smbclient")
    plan = run_cli("repair", "impacket", "--root", str(tmp_path), "--json")
    assert plan.returncode == 0
    assert json.loads(plan.stdout)["plan"] == [
        "apt-get install --reinstall -y --no-install-recommends python3-impacket"
    ]


def test_optional_install_plan_only_for_archive_tools(tmp_path):
    add_base(tmp_path)
    plan = run_cli("install", "nmap", "--root", str(tmp_path), "--json")
    assert plan.returncode == 0, plan.stderr
    payload = json.loads(plan.stdout)
    assert payload["ok"] is True and payload["applied"] is False
    assert payload["plan"] == ["apt-get install -y --no-install-recommends nmap"]
    # synthetic root: --apply must not run apt-get against the host
    fake_apply = run_cli("install", "nmap", "--root", str(tmp_path), "--json", "--apply")
    assert fake_apply.returncode == 0, fake_apply.stdout + fake_apply.stderr
    payload = json.loads(fake_apply.stdout)
    assert payload["applied"] is True
    assert any("not run for an alternate root" in line for line in payload["output"])
    assert by_id(inventory(tmp_path))["nmap"]["state"] == "absent"

    unsupported = run_cli("install", "capa", "--root", str(tmp_path), "--json")
    assert unsupported.returncode == 1
    payload = json.loads(unsupported.stdout)
    assert payload["ok"] is False
    assert "no automatic install is offered" in payload["message"]


def test_kali_tools_file_is_well_formed():
    entries = json.loads((PKG / "kali-tools.json").read_text(encoding="utf-8"))["tools"]
    ids = [entry["id"] for entry in entries]
    assert len(set(ids)) == len(ids)
    assert not set(ids) & set(ARCHIVE_IDS)
    for entry in entries:
        # the Start menu bridge only accepts these ids
        assert mod.re.fullmatch(r"[a-z0-9-]+", entry["id"]), entry["id"]
        assert entry["source"] in ("kali", "ubuntu", "ubuntu-multiverse"), entry["id"]
        assert entry["launch"] in ("terminal", "gui"), entry["id"]
        assert entry["commands"] and entry["description"] and entry["name"], entry["id"]
        for package in entry["packages"]:
            assert mod.re.fullmatch(r"[a-z0-9][a-z0-9+.-]+", package), entry["id"]
        assert "\n" not in entry["name"] + entry["start"] and "/usr/share/kali-menu" not in entry["start"]
    # other programs have these package names in Ubuntu
    for tid in ("hurl", "sbd", "spike"):
        assert mod.BY_ID[tid]["source"] == "kali"


def test_kali_only_tool_is_installed_in_the_container(tmp_path):
    add_base(tmp_path)
    plan = json.loads(run_cli("install", "metasploit-framework", "--root", str(tmp_path), "--json").stdout)
    launcher = "usr/local/share/applications/org.rift.cybersecurity.metasploit-framework.desktop"
    assert plan["plan"] == [
        "apt-get install -y --no-install-recommends podman catatonit",
        "create the container raye-kali from docker.io/kalilinux/kali-rolling:latest",
        "in raye-kali: apt-get install -y --no-install-recommends metasploit-framework",
        f"write launcher /{launcher}",
    ]
    for command in ("podman", "catatonit"):
        add_exec(tmp_path, f"usr/bin/{command}")
    add_exec(tmp_path, "usr/bin/raye-security-tools")
    # alternate root: no container is touched, only the launcher is written
    applied = run_cli("install", "metasploit-framework", "--root", str(tmp_path), "--json", "--apply")
    assert applied.returncode == 0, applied.stdout
    assert "Exec=/usr/bin/raye-security-tools open metasploit-framework" in (tmp_path / launcher).read_text()
    rec = by_id(inventory(tmp_path))["metasploit-framework"]
    assert (rec["state"], rec["can_uninstall"], rec["can_install"]) == ("installed", True, False)
    removed = run_cli("uninstall", "metasploit-framework", "--root", str(tmp_path), "--json", "--apply")
    assert removed.returncode == 0, removed.stdout
    assert not (tmp_path / launcher).exists()
    assert by_id(inventory(tmp_path))["metasploit-framework"]["state"] == "absent"


def test_failed_container_step_writes_no_launcher(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "container_exists", lambda: False)
    actions = [{"kind": "container"}, mod.launcher_action(mod.BY_ID["nuclei"])]
    ok, msgs, code = mod.execute_actions(actions, tmp_path, True, apt_runner=lambda argv: (125, "no network"))
    assert (ok, code) == (False, 125) and "no network" in msgs[-1]
    assert not (tmp_path / "usr/local").exists()


def test_ubuntu_packaged_kali_tool_gets_a_launcher_by_sync(tmp_path):
    add_base(tmp_path)
    add_exec(tmp_path, "usr/bin/raye-security-tools")
    add_exec(tmp_path, "usr/bin/hydra")
    # the command alone is not the package
    assert by_id(inventory(tmp_path))["hydra"]["state"] == "absent"
    set_dpkg(tmp_path, {"hydra": "9.6-1"})
    rec = by_id(inventory(tmp_path))["hydra"]
    assert (rec["state"], rec["reason"], rec["can_repair"]) == ("installed-but-failing", "launcher-missing", True)
    assert run_cli("sync-launchers", "--root", str(tmp_path), "--apply").returncode == 0
    assert by_id(inventory(tmp_path))["hydra"]["state"] == "installed"
    set_dpkg(tmp_path, {"other": "1"})
    assert run_cli("sync-launchers", "--root", str(tmp_path), "--apply").returncode == 0
    assert not list((tmp_path / "usr/local/share/applications").iterdir())


def test_session_script_quotes_and_elevates():
    script = mod.session_script(mod.BY_ID["set"], "sudo -E")
    assert "\nsudo -E setoolkit\n" in script and script.endswith("exec bash -i")
    assert mod.session_script(mod.BY_ID["burp-suite"], "sudo -E") == "exec burpsuite"
    for tool in mod.TOOLS:
        if tool.get("extra"):
            check = subprocess.run(["bash", "-n", "-c", mod.session_script(tool, "sudo")],
                                   capture_output=True, text=True)
            assert check.returncode == 0, (tool["id"], check.stderr)


def test_base_compatibility_blocks_mutation_unless_forced(tmp_path):
    # no os-release at all -> unsupported base, inventory still works
    data = inventory(tmp_path)
    assert data["base"]["supported"] is False
    refused = run_cli("install", "nmap", "--root", str(tmp_path), "--json", "--apply")
    assert refused.returncode == 1
    payload = json.loads(refused.stdout)
    assert payload["ok"] is False and "Unsupported base" in payload["message"]
    forced = run_cli("install", "nmap", "--root", str(tmp_path), "--json",
                     "--apply", "--force")
    assert forced.returncode == 0, forced.stdout + forced.stderr
    assert any("not run for an alternate root" in line
               for line in json.loads(forced.stdout)["output"])
    write_file(tmp_path, "etc/os-release",
               'ID=ubuntu\nVERSION_ID="26.04"\nVERSION_CODENAME=resolute\n')
    assert inventory(tmp_path)["base"]["supported"] is False
    write_file(tmp_path, "etc/os-release",
               'ID=raye\nVERSION_ID="3.0"\nVERSION_CODENAME=resolute\n')
    assert inventory(tmp_path)["base"]["supported"] is True


def test_verify_runs_only_a_harmless_probe_from_the_root(tmp_path):
    add_base(tmp_path)
    installed_tool(tmp_path, "socat", command="socat", pkg="socat")
    (tmp_path / "usr/bin/socat").write_text("#!/bin/sh\necho \"socat 1.8.1\"\n", encoding="utf-8")
    (tmp_path / "usr/bin/socat").chmod(0o755)
    result = run_cli("verify", "socat", "--root", str(tmp_path), "--json")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ok"] is True and payload["launch_check"] == "ok"
    assert payload["argv"] == [str(tmp_path / "usr/bin/socat"), "-V"]
    assert "socat 1.8.1" in payload["output"]
    # GUI and service tools have no automatic probe
    installed_tool(tmp_path, "greenbone", command="gvm-start", pkg="gvm")
    gui = run_cli("verify", "greenbone", "--root", str(tmp_path), "--json")
    assert gui.returncode == 1
    assert json.loads(gui.stdout)["launch_check"] == "not-run"
    # running verify never changes the inventory
    inventory(tmp_path)


def test_cli_version_and_packaging_metadata():
    result = run_cli("--version")
    assert result.returncode == 0
    assert "raye-security-tools 1.1" in result.stdout
    control = (PKG / "debian" / "control").read_text(encoding="utf-8")
    assert "Source: raye-security-tools" in control
    assert "Package: raye-security-tools" in control
    assert "Depends: python3," in control
    assert "Rules-Requires-Root: no" in control
    assert "Standards-Version: 4.7.0" in control
    assert (PKG / "debian" / "install").read_text(encoding="utf-8").splitlines() == [
        "raye-security-tools usr/bin", "kali-tools.json usr/share/raye-security-tools"]
    rules = (PKG / "debian" / "rules").read_text(encoding="utf-8")
    assert "python3 -m pytest -q -p no:cacheprovider tests" in rules
    assert (PKG / "debian" / "source" / "format").read_text(encoding="utf-8").strip() == "3.0 (native)"
    readme = (PKG / "README.md").read_text(encoding="utf-8")
    for word in ("installed-but-failing", "requires-hardware-driver-service",
                 "unsupported", "absent", "--apply", "Raye Linux 3.0",
                 "never bundles a tool", "Impacket", "Aircrack-ng"):
        assert word in readme, word
