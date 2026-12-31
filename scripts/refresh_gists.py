#!/usr/bin/env python3
"""Fetch both airport subscriptions, render Sukka templates, validate and update gists.

Designed for rn-vps: requests go through cc-vps split proxy (tailnet tailscale serve),
where cute is routed to the CN egress and taishan goes out via the overseas egress.
"""
import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

DEFAULT_INSTALL = Path.home() / ".local/share/sing-box-subscribe"
DEFAULT_PROXY = "http://100.94.47.120:17891"
DEFAULT_SING_BOX = Path.home() / ".local/share/sing-box-myclash/sing-box"
GISTS = [
    ("ios", "709a3f898615d9371de26562eaf17226", "myclash-singbox-ios.json"),
    ("windows", "a0df5f2af089d3ec0527b897117936ad", "myclash-singbox-windows.json"),
]
TEMPLATES = {
    "ios": "sb-config-1.14-sukka-ios",
    "windows": "sb-config-1.14-sukka-windows",
}


def fetch_subscription(session, provider, proxy):
    headers = {"User-Agent": provider.get("User-Agent", "")}
    proxies = {"http": proxy, "https": proxy} if proxy else {}
    last_error = "unknown"
    for attempt in range(1, 13):
        try:
            response = session.get(
                provider["url"], headers=headers, proxies=proxies, timeout=30
            )
            if (
                response.status_code == 200
                and len(response.content) > 1000
                and "proxies" in response.text
            ):
                print(f"fetch {provider['tag']}: attempt {attempt}, {len(response.content)} bytes")
                return response.content
            last_error = f"status={response.status_code} bytes={len(response.content)}"
        except requests.RequestException as error:
            last_error = f"{type(error).__name__}: {str(error)[:120]}"
        print(f"fetch {provider['tag']}: attempt {attempt} failed ({last_error}), retrying")
        time.sleep(1.5)
    raise RuntimeError(f"failed to fetch {provider['tag']}: {last_error}")


def template_indices(install_dir):
    names = sorted(
        path.stem for path in (install_dir / "config_template").glob("*.json")
    )
    missing = [name for name in TEMPLATES.values() if name not in names]
    if missing:
        raise RuntimeError(f"missing templates in {install_dir}/config_template: {missing}")
    return {name: names.index(name) for name in TEMPLATES.values()}


def render_template(install_dir, python_bin, provider_data, template_index, out_path):
    env = os.environ.copy()
    env.pop("GH_TOKEN", None)
    env.pop("GITHUB_TOKEN", None)
    command = [
        str(python_bin),
        "main.py",
        f"--template_index={template_index}",
        "--temp_json_data",
        json.dumps(json.dumps(provider_data, ensure_ascii=False), ensure_ascii=False),
    ]
    result = subprocess.run(
        command, cwd=str(install_dir), capture_output=True, text=True, env=env
    )
    if result.returncode != 0 or not out_path.exists():
        raise RuntimeError(
            f"render failed: rc={result.returncode} stderr={result.stderr[-500:]} stdout={result.stdout[-500:]}"
        )


def check_config(sing_box, config_path):
    result = subprocess.run(
        [str(sing_box), "check", "-c", str(config_path)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"sing-box check failed for {config_path}: {result.stderr[-500:]} {result.stdout[-500:]}"
        )


def update_gist(gh_bin, gist_id, filename, content):
    env = os.environ.copy()
    env.pop("GH_TOKEN", None)
    env.pop("GITHUB_TOKEN", None)
    env["PATH"] = str(Path.home() / ".local/share/mise/shims") + os.pathsep + env.get("PATH", "")
    payload = json.dumps({"files": {filename: {"content": content}}}, ensure_ascii=False)
    result = subprocess.run(
        [str(gh_bin), "api", "-X", "PATCH", f"/gists/{gist_id}", "--input", "-"],
        input=payload,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(f"gist update failed: {result.stderr[-500:]}")


TAILNET_EXCLUDE = ["100.64.0.0/10", "10.144.144.0/24", "fd7a:115c:a1e0::/48"]
TAILNET_HOST = "vps-cloudcone-1.taila715da.ts.net"
TAILNET_IP = "100.94.47.120"


def assert_invariants(label, config):
    """Refuse to publish a gist that lost the hand-tuned tailnet/DNS fixes."""
    problems = []
    rules = config["dns"]["rules"]
    aaaa = [i for i, r in enumerate(rules) if r.get("query_type") == ["AAAA"] and r.get("action") == "reject"]
    https = [i for i, r in enumerate(rules) if r.get("query_type") == "HTTPS" and r.get("action") == "reject"]
    if not aaaa or not https or aaaa[0] > https[0]:
        problems.append("dns: AAAA reject missing or after HTTPS reject")
    ts = next((s for s in config["dns"]["servers"] if s.get("tag") == "ts-dns"), None)
    if ts is None:
        problems.append("dns: ts-dns server missing")
    ts_rules = [
        i for i, r in enumerate(rules)
        if r.get("domain_suffix") == ["taila715da.ts.net"] and r.get("server") == "ts-dns"
    ]
    fakeip = [
        i for i, r in enumerate(rules)
        if r.get("query_type") == ["A", "AAAA"] and r.get("server") == "remote"
    ]
    if not ts_rules or not fakeip or ts_rules[0] > fakeip[0]:
        problems.append("dns: ts.net dns rule missing or after fakeip rule")
    if label == "windows":
        if ts is not None and (ts.get("type") != "udp" or ts.get("server") != "100.100.100.100"):
            problems.append("windows: ts-dns must be udp 100.100.100.100")
        tun = next((i for i in config.get("inbounds", []) if i.get("type") == "tun"), None)
        if tun is None:
            problems.append("windows: no tun inbound")
        else:
            if tun.get("route_exclude_address") != TAILNET_EXCLUDE:
                problems.append("windows: tun.route_exclude_address missing")
            if (tun.get("platform", {}).get("http_proxy", {}) or {}).get("enabled") is not False:
                problems.append("windows: tun.platform.http_proxy.enabled must be false")
        hosts = next((s for s in config["dns"]["servers"] if s.get("tag") == "hosts_fix"), {})
        if (hosts.get("predefined") or {}).get(TAILNET_HOST) != [TAILNET_IP]:
            problems.append("windows: ts.net hosts entry missing")
        if not any(TAILNET_HOST in json.dumps(r) for r in rules):
            problems.append("windows: ts.net dns rule missing")
    else:
        if ts is not None and (ts.get("type") != "tailscale" or ts.get("endpoint") != "tailscale"):
            problems.append(f"{label}: ts-dns must be a tailscale dns server bound to the tailscale endpoint")
    if problems:
        raise RuntimeError(f"{label}: refusing to publish gist: " + "; ".join(problems))


def load_naive_secret():
    """Load self-hosted naive-vps credentials (env wins; else ~/.config/naive-vps)."""
    os.environ.setdefault("NAIVE_VPS_USER", "pi")
    if os.environ.get("NAIVE_VPS_PASS"):
        return
    secret = Path.home() / ".config/naive-vps/pass"
    if secret.exists():
        os.environ["NAIVE_VPS_PASS"] = secret.read_text(encoding="utf-8").strip()
    else:
        raise RuntimeError(
            "missing NAIVE_VPS_PASS (set env or ~/.config/naive-vps/pass) for the naive-vps outbound"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--install-dir", default=str(DEFAULT_INSTALL))
    parser.add_argument("--proxy", default=os.environ.get("SUB_PROXY", DEFAULT_PROXY))
    parser.add_argument("--sing-box", default=str(DEFAULT_SING_BOX))
    parser.add_argument("--gh", default=shutil.which("gh") or "gh")
    parser.add_argument("--no-gist", action="store_true")
    parser.add_argument("--keep-temp", action="store_true")
    args = parser.parse_args()
    load_naive_secret()

    install_dir = Path(args.install_dir)
    python_bin = install_dir / ".venv/bin/python"
    if not python_bin.exists():
        python_bin = Path(sys.executable)
    providers = json.loads((install_dir / "providers.json").read_text(encoding="utf-8"))
    if not providers.get("subscribes"):
        raise RuntimeError("providers.json has no subscribes")

    indices = template_indices(install_dir)
    temp_dir = Path(tempfile.mkdtemp(prefix="singbox-gist-refresh-", dir="/tmp"))
    os.chmod(temp_dir, 0o700)
    session = requests.Session()
    try:
        temp_providers = copy.deepcopy(providers)
        for provider in temp_providers["subscribes"]:
            content = fetch_subscription(session, provider, None if provider.get("proxy") == "direct" else args.proxy)
            yaml_path = temp_dir / f"{provider['tag']}.yaml"
            yaml_path.write_bytes(content)
            os.chmod(yaml_path, 0o600)
            provider["url"] = str(yaml_path)

        # Keep cute nodes first (matches the working gist order; taishan may be exhausted).
        temp_providers["subscribes"] = sorted(
            temp_providers["subscribes"],
            key=lambda p: 0 if p.get("tag") == "cute" else 1,
        )
        for label, _gist_id, _filename in GISTS:
            template_name = TEMPLATES[label]
            out_path = temp_dir / f"{label}.json"
            run_providers = copy.deepcopy(temp_providers)
            run_providers["save_config_path"] = str(out_path)
            render_template(
                install_dir, python_bin, run_providers, indices[template_name], out_path
            )
            check_config(Path(args.sing_box), out_path)
            content = out_path.read_text(encoding="utf-8")
            config = json.loads(content)
            nodes = [
                o for o in config.get("outbounds", [])
                if o.get("type") not in ("selector", "urltest", "direct", "block")
            ]
            print(f"{label}: check ok, nodes={len(nodes)}, bytes={len(content)}")
            assert_invariants(label, config)
            if not args.no_gist:
                for g_label, gist_id, filename in GISTS:
                    if g_label == label:
                        update_gist(args.gh, gist_id, filename, content)
                        print(f"{label}: gist updated ({gist_id}/{filename})")
        print("done")
    finally:
        if not args.keep_temp:
            shutil.rmtree(temp_dir, ignore_errors=True)
        else:
            print(f"temp kept: {temp_dir}")


if __name__ == "__main__":
    main()
