#!/usr/bin/env python3
"""Render custom Toperlock templates with sample nodes for CI validation."""
import argparse
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import main  # noqa: E402

main.providers = {"auto_set_outbounds_dns": None}


def trojan(tag):
    return {
        "type": "trojan",
        "tag": tag,
        "server": "127.0.0.1",
        "server_port": 443,
        "password": "dummy",
        "tls": {"enabled": True, "server_name": "example.com", "insecure": True},
    }


def anytls(tag):
    return {
        "type": "anytls",
        "tag": tag,
        "server": "127.0.0.1",
        "server_port": 443,
        "password": "dummy",
        "tls": {"enabled": True, "server_name": "example.com", "insecure": True},
    }


def sample_nodes():
    # Tags cover every region filter and the common airport hint nodes that must be filtered out.
    return {
        "taishan": [
            anytls("🇭🇰[HK]HongKong01a-GPT优化"),
            anytls("🇸🇬[SG]Singapore01-a"),
            anytls("🇯🇵[JP]Tokyo01-a"),
            anytls("🇺🇸[US]Santa Clara 01a-GPT优化"),
            anytls("🇹🇼[TW]TaiPei01a-GPT优化"),
            anytls("剩余流量：0"),
            anytls("距离下次重置剩余：1 天"),
            anytls("套餐到期：2027-02-21"),
        ],
        "cute": [
            trojan("🇯🇵日本.H1 | 直连 | Trojan"),
            trojan("🇯🇵日本.H5 | 直连 | Trojan"),
            trojan("🇰🇷韩国.H2 | 直连 | Trojan"),
            trojan("🇺🇸美国.H4 | 直连 | Trojan"),
            trojan("🇸🇬新加坡.H6 | 直连 | Trojan"),
            trojan("🇭🇰 香港 A1 | 中转"),
            trojan("🇨🇳 请使用最新代理工具 | re.dc.cyou"),
            trojan("🇨🇳 倍率提示|直连x1|中转x1|专线x2"),
        ],
    }



TAILNET_EXCLUDE = ["100.64.0.0/10", "10.144.144.0/24", "fd7a:115c:a1e0::/48"]
TAILNET_HOST = "vps-cloudcone-1.taila715da.ts.net"
TAILNET_IP = "100.94.47.120"


def assert_invariants(name, config):
    """The templates must keep the tailnet / DNS fixes (see sing-box-config repo)."""
    rules = config["dns"]["rules"]
    aaaa = [i for i, r in enumerate(rules) if r.get("query_type") == ["AAAA"] and r.get("action") == "reject"]
    https = [i for i, r in enumerate(rules) if r.get("query_type") == "HTTPS" and r.get("action") == "reject"]
    assert aaaa and https and aaaa[0] < https[0], f"{name}: AAAA reject missing or after HTTPS reject"
    ts = next((s for s in config["dns"]["servers"] if s.get("tag") == "ts-dns"), None)
    assert ts is not None, f"{name}: ts-dns dns server missing"
    ts_rules = [
        i for i, r in enumerate(rules)
        if r.get("domain_suffix") == ["taila715da.ts.net"] and r.get("server") == "ts-dns"
    ]
    fakeip = [
        i for i, r in enumerate(rules)
        if r.get("query_type") == ["A", "AAAA"] and r.get("server") == "remote"
    ]
    assert ts_rules and fakeip and ts_rules[0] < fakeip[0], (
        f"{name}: ts.net dns rule missing or after the fakeip rule"
    )
    if "windows" in name:
        assert ts.get("type") == "udp" and ts.get("server") == "100.100.100.100", (
            f"{name}: ts-dns must be udp 100.100.100.100 (OS Tailscale MagicDNS)"
        )
        tun = next(i for i in config["inbounds"] if i.get("type") == "tun")
        assert tun.get("route_exclude_address") == TAILNET_EXCLUDE, f"{name}: tun.route_exclude_address missing"
        assert tun["platform"]["http_proxy"]["enabled"] is False, f"{name}: tun.platform.http_proxy must be off"
        hosts = next(s for s in config["dns"]["servers"] if s.get("tag") == "hosts_fix")
        assert hosts["predefined"].get(TAILNET_HOST) == [TAILNET_IP], f"{name}: ts.net hosts entry missing"
        assert any(TAILNET_HOST in json.dumps(r) for r in rules), f"{name}: ts.net dns rule missing"
        custom = [r for r in config["route"]["rules"] if "gxzf.gov.cn" in json.dumps(r)]
        assert custom and custom[0]["outbound"] == "🔧自定义默认直连", f"{name}: custom direct rule missing"
        assert any(o.get("tag") == "🔧自定义默认直连" for o in config["outbounds"]), f"{name}: custom direct selector missing"
        assert all(":" not in a for a in tun["address"]), f"{name}: tun.address must be IPv4 only (IPv6 ULA makes tailscaled DERP dials hang)"
        proc = [r for r in config["route"]["rules"] if r.get("process_name")]
        assert proc and proc[0].get("outbound") == "Direct" and "tailscaled.exe" in proc[0]["process_name"], f"{name}: tailscaled direct process rule missing"
    else:
        assert ts.get("type") == "tailscale" and ts.get("endpoint") == "tailscale", (
            f"{name}: ts-dns must be a tailscale dns server bound to the tailscale endpoint"
        )

def validate(out_dir):
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    templates = sorted(ROOT.glob("config_template/sb-config-1.14-sukka-*.json"))
    assert templates, "no sb-config-1.14-sukka-*.json templates found"
    for template_path in templates:
        template = json.loads(template_path.read_text(encoding="utf-8"))
        config = main.combin_to_config(copy.deepcopy(template), copy.deepcopy(sample_nodes()))
        by_tag = {o["tag"]: o for o in config["outbounds"] if "tag" in o}
        for group in ("🎯节点选择", "手动选择", "智能选择", "🐳漏网之鱼", "全部节点"):
            assert group in by_tag, f"{template_path.name}: missing group {group}"
        all_nodes = by_tag["全部节点"]["outbounds"]
        for hint in ("剩余流量", "距离下次重置", "套餐到期", "请使用最新代理工具", "倍率提示"):
            assert not any(hint in tag for tag in all_nodes), (
                f"{template_path.name}: hint node not excluded: {hint}"
            )
        for group in config["outbounds"]:
            for item in group.get("outbounds", []) or []:
                assert not (isinstance(item, str) and item.startswith("{") and item.endswith("}")), (
                    f"{template_path.name}: unresolved placeholder {item}"
                )
        assert_invariants(template_path.name, config)
        result_path = out_path / f"{template_path.stem}.json"
        result_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"rendered {template_path.name} -> {result_path}")


def cli():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="build")
    args = parser.parse_args()
    validate(args.out_dir)


if __name__ == "__main__":
    cli()
