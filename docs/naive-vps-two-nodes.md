# Self-hosted NaiveProxy nodes — two endpoints (2026-12-31)

Both endpoints use `basic_auth` user `pi` and the same password
(`NAIVE_VPS_PASS`):

| outbound tag | server | host |
| --- | --- | --- |
| `naive-vps-cc-vps` | `feishu-hc.wyrunning.de5.net` | cc-vps (Caddy + forwardproxy@naive) |
| `naive-vps-rn-vps` | `feishu-hc.wyrunning.dpdns.org` | rn-vps (Caddy + forwardproxy@naive) |

Server side: both run Caddy v2.11.7 with klzgrad's `forwardproxy@naive` plugin.
`forward_proxy` has `basic_auth pi <pass>`, `hide_ip`, `hide_via`,
`probe_resistance`; unauthenticated visits get `302` to
`https://www.feishu.cn/hc/zh-CN/`. Global Caddy config sets
`servers { timeouts { read_body_idle -1s; write_idle -1s } }` (klzgrad/naiveproxy#839)
and `order forward_proxy before handle`; the proxy site address is
`:443, feishu-hc...` so HTTP/2 CONNECT for any target matches it.

Client routing:

- `naive-vps-Auto` — urltest over both nodes (`gstatic.generate_204`, 10m, tolerance 50);
  listed in `🎯节点选择` and `智能选择` (only the test group, not bare nodes).
- `naive-vps-手动选择` — selector with the two nodes (default `naive-vps-cc-vps`);
  listed in `手动选择` as a sub-group.
- `全部节点` — also lists both bare nodes.

Credentials are injected from `NAIVE_VPS_USER` / `NAIVE_VPS_PASS` (env) by
`main.py`; the placeholders in the templates are `__NAIVE_VPS_USER__` /
`__NAIVE_VPS_PASS__`. On rn-vps `scripts/refresh_gists.py` reads
`~/.config/naive-vps/pass` when the env var is absent.
