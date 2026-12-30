# Self-hosted NaiveProxy node (`naive-vps`)

The `sb-config-1.14-sukka-ios` and `sb-config-1.14-sukka-windows` templates each
include a self-hosted **NaiveProxy** outbound plus a one-node URL-test group.
It is injected at template-render time so the repository stays secret-free.

## What is added

| item | value |
| --- | --- |
| outbound `naive-vps` | `type: naive`, `server: feishu-hc.wyrunning.de5.net:443`, `tls.server_name: feishu-hc.wyrunning.de5.net`, basic-auth username `pi` |
| urltest `naive-vps-Auto` | `outbounds: ["naive-vps"]`, `url: http://www.gstatic.com/generate_204`, `interval: 10m`, `tolerance: 50` |
| selectors | `🎯节点选择` → `naive-vps-Auto`; `智能选择` → `naive-vps-Auto`; `全部节点` → `naive-vps` |

The server side is Caddy with klzgrad's `forwardproxy@naive` plugin
(`https://feishu-hc.wyrunning.de5.net`, unauthenticated visits redirect to the
Feishu help center). The node only works with sing-box builds that have
`with_naive_outbound` (1.14.x: Windows zip includes `libcronet.dll`; iOS 1.14+).

## Credentials (not committed)

Templates use placeholders:

```
"username": "__NAIVE_VPS_USER__",
"password": "__NAIVE_VPS_PASS__"
```

`main.py` replaces them from environment variables before the config is written:

```sh
export NAIVE_VPS_USER=pi
export NAIVE_VPS_PASS='<naive-proxy-password>'
```

For the gist refresh script on rn-vps, `scripts/refresh_gists.py` loads the
password from `~/.config/naive-vps/pass` (mode 600) if the environment variable
is not set, and exports both variables before rendering.

## Notes

- Direct (non-proxy) traffic to the naive domain gets a `302` to
  `https://www.feishu.cn/hc/zh-CN/`; probing does not see a proxy.
- Caddy must keep `servers { timeouts { read_body_idle -1s; write_idle -1s } }`
  or idle SSH/remote-desktop tunnels get closed after about a minute
  (klzgrad/naiveproxy#839).
- On iPhone, replace the iOS gist with a profile built from this template and
  choose `naive-vps-Auto` (or `naive-vps` under `全部节点`).

## Direct group for self-hosted domains (self-host group)

The wyrunning.de5.net / wyrunning.dpdns.org domain suffix rule now points to
its own selector '自建域名' (with house emoji), which defaults to Direct (so
cc-vps, feishu-hc.*, Pi, orbit, etc. connect directly without touching the
airport proxy). Switch it to 节点选择 / a regional Auto if direct access is
blocked.
