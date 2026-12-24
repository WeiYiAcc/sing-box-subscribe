#!/usr/bin/env python3
"""Sync the node-independent sections of the generator templates from the
canonical configs archived in the sing-box-config repo.

Single source of truth:
  <config-dir>/configs/windows-sfw-sukka.json   -> config_template/sb-config-1.14-sukka-windows.json
  <config-dir>/configs/ios-sing-box-mt-sukka.json -> config_template/sb-config-1.14-sukka-ios.json

The templates keep their own outbounds placeholders ({all}, region filters);
these sections are copied verbatim from the canonical config:
  inbounds (tun route_exclude_address / platform.http_proxy, mixed port)
  dns.servers[hosts_fix].predefined
  dns.rules
  route.rules (+ any selector outbound those rules reference)

Usage:
  python3 scripts/sync_templates_from_config.py [--config-dir DIR] [--check]
Exit code 1 in --check mode when a template is out of sync.
"""
import argparse
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS = [
    ("windows-sfw-sukka.json", "sb-config-1.14-sukka-windows.json"),
    ("ios-sing-box-mt-sukka.json", "sb-config-1.14-sukka-ios.json"),
]


def sync_one(template, config):
    out = copy.deepcopy(template)
    out["inbounds"] = copy.deepcopy(config["inbounds"])
    t_dns, c_dns = out["dns"], config["dns"]
    c_hosts = {s["tag"]: s for s in c_dns["servers"]}.get("hosts_fix")
    if c_hosts is not None:
        for i, s in enumerate(t_dns["servers"]):
            if s.get("tag") == "hosts_fix":
                t_dns["servers"][i] = copy.deepcopy(c_hosts)
    t_dns["rules"] = copy.deepcopy(c_dns["rules"])
    out["route"]["rules"] = copy.deepcopy(config["route"]["rules"])
    # Bring over outbounds the copied rules reference (e.g. 🔧自定义默认直连)
    # that the template does not define yet. Insert right after
    # 🔧自定义域名 when present so group order stays stable.
    have = {o.get("tag") for o in out["outbounds"]}
    src = {o.get("tag"): o for o in config["outbounds"]}
    referenced = [r.get("outbound") for r in out["route"]["rules"] if r.get("outbound")]
    for tag in referenced:
        if tag in have or tag not in src:
            continue
        if src[tag].get("type") not in ("selector", "urltest", "direct", "block"):
            continue
        anchor = next(
            (i for i, o in enumerate(out["outbounds"]) if o.get("tag") == "🔧自定义域名"),
            None,
        )
        item = copy.deepcopy(src[tag])
        missing = [x for x in item.get("outbounds", []) or [] if x not in have]
        if missing:
            raise SystemExit(f"{tag}: referenced child outbounds missing from template: {missing}")
        out["outbounds"].insert(anchor + 1 if anchor is not None else len(out["outbounds"]), item)
        have.add(tag)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config-dir", default=str(Path.home() / "repos/sing-box-config"))
    parser.add_argument("--template-dir", default=str(ROOT / "config_template"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    config_dir = Path(args.config_dir)
    template_dir = Path(args.template_dir)
    stale = []
    for cfg_name, tpl_name in PAIRS:
        cfg = json.loads((config_dir / "configs" / cfg_name).read_text(encoding="utf-8"))
        tpl_path = template_dir / tpl_name
        tpl = json.loads(tpl_path.read_text(encoding="utf-8"))
        merged = sync_one(tpl, cfg)
        if merged == tpl:
            print(f"{tpl_name}: in sync")
        elif args.check:
            print(f"{tpl_name}: OUT OF SYNC with configs/{cfg_name}")
            stale.append(tpl_name)
        else:
            tpl_path.write_text(
                json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            print(f"{tpl_name}: synced from configs/{cfg_name}")
    raise SystemExit(1 if stale else 0)


if __name__ == "__main__":
    main()
