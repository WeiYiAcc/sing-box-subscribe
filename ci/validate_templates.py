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
