# 操作说明去看[英文文档](https://github.com/Toperlock/sing-box-subscribe/blob/main/instructions/README.md)，中文文档操作说明不再提供

# 免责声明：sing-box-subscribe.vercel.app域名目前已被其他人占用，与本项目无关。后果自负
![image](https://github.com/Toperlock/sing-box-subscribe/assets/86833913/f9af80bc-f1b7-45dd-a2eb-e26910069f21)

### 使用 `/config/URL` 添加参数符号已修改，从原来的 `/&` 改为 `&`。有问题请提issue，不要打扰 `sing-box`

```
https://xxxxxxx.vercel.app/config/https://xxxxxxsubscribe?token=123456&file=https://github.com/Toperlock/sing-box-subscribe/raw/main/config_template/config_template_groups_rule_set_tun.json
```

```
https://xxxxxxx.vercel.app/config/https://xxxxxxsubscribe?token=123456&file=2
```

本地python执行脚本命令：

```
python main.py
```

或者你可以直接带template_index参数选定模板，0表示第一个模板(no flask不支持此参数)

```
python main.py --template_index=0
```

支持Docker

```
docker build --tag 'sing-box' .
docker run -p 5000:5000 sing-box:latest
```

支持自定义GitHub加速链接（使用参数&gh=1 数字代表使用第一个github加速），默认不加此参数。只有原始GitHub文件链接或者已经使用以下GitHub加速链接才能替换

```
1. "https://gh-proxy.com/",
2. "https://gh.sageer.me/",
3. "https://ghproxy.com/",
4. "https://mirror.ghproxy.com/",
5. "https://cdn.jsdelivr.net",
6. "https://testingcf.jsdelivr.net"
```

### 根据已有的qx，surge，loon，clash规则列表自定义规则集[https://github.com/Toperlock/sing-box-geosite](https://github.com/Toperlock/sing-box-geosite)

### wechat规则集源文件写法：
```json
{
  "version": 1,
  "rules": [
    {
      "domain": [
        "dl.wechat.com",
        "sgfindershort.wechat.com",
        "sgilinkshort.wechat.com",
        "sglong.wechat.com",
        "sgminorshort.wechat.com",
        "sgquic.wechat.com",
        "sgshort.wechat.com",
        "tencentmap.wechat.com.com",
        "qlogo.cn",
        "qpic.cn",
        "servicewechat.com",
        "tenpay.com",
        "wechat.com",
        "wechatlegal.net",
        "wechatpay.com",
        "weixin.com",
        "weixin.qq.com",
        "weixinbridge.com",
        "weixinsxy.com",
        "wxapp.tc.qq.com"
      ]
    },
    {
      "domain_suffix": [
        ".qlogo.cn",
        ".qpic.cn",
        ".servicewechat.com",
        ".tenpay.com",
        ".wechat.com",
        ".wechatlegal.net",
        ".wechatpay.com",
        ".weixin.com",
        ".weixin.qq.com",
        ".weixinbridge.com",
        ".weixinsxy.com",
        ".wxapp.tc.qq.com"
      ]
    },
    {
      "ip_cidr": [
        "101.32.104.4/32",
        "101.32.104.41/32",
        "101.32.104.56/32",
        "101.32.118.25/32",
        "101.32.133.16/32",
        "101.32.133.209/32",
        "101.32.133.53/32",
        "129.226.107.244/32",
        "129.226.3.47/32",
        "162.62.163.63/32"
      ]
    }
  ]
}
```
配置文件添加源文件规则集：
```
{
  "tag": "geosite-wechat",
  "type": "remote",
  "format": "source",
  "url": "https://raw.githubusercontent.com/Toperlock/sing-box-geosite/main/wechat.json",
  "download_detour": "auto"
}
```



---

## 自定义 Sukka 模板（本 fork）

本 fork 在 `config_template/` 中新增两份模板：

- `sb-config-1.14-sukka-windows.json`：Windows SFW；23 个远程 Sukka rule_set；TUN + mixed 7890 / Clash API 9090；`find_process: true`
- `sb-config-1.14-sukka-ios.json`：iOS `sing-box MT`；22 个远程 Sukka rule_set（去掉 4.9MB 的 `sukka-reject-domain`）；TUN + mixed 17894 / Clash API 19094；`find_process: false`；带 Tailscale endpoint（无 auth_key，交互式登录）

模板特性：

- 节点由 `main.py` 从 `providers.json` 的订阅自动生成
- 地区组使用 `{all}` + filter 自动筛选 HK/TW/JP/SG/US
- `全部节点` 自动排除机场提示伪节点（`剩余流量|距离下次重置|套餐到期|请使用最新代理工具|倍率提示`）
- 策略组沿用 my-sukka-config：`🎯节点选择 → 手动选择 → 智能选择 → 功能组 → 🐳漏网之鱼 → 🔧自定义域名 → 地区 Auto → 地区手动 → 全部节点`
- 规则集使用 `https://ruleset.skk.moe/sing-box/...` 远程 URL，通过 `http_clients` 的 `ruleset-client`（detour `🎯节点选择`）下载
- Windows 模板默认 `智能选择` = `🇸🇬-Auto`，`🐳漏网之鱼` 默认 `🎯节点选择`

使用（本 fork 模板列表中显示为第 6、7 项，命令行的 `--template_index` 是 0-based）：

```bash
python main.py --template_index=5   # sb-config-1.14-sukka-ios.json
python main.py --template_index=6   # sb-config-1.14-sukka-windows.json
```

CI：`.github/workflows/templates-ci.yml` 用假节点渲染模板并下载 sing-box 1.14.10 执行 `sing-box check`。本地可运行：

```bash
python3 ci/validate_templates.py --out-dir build
```


### 自动刷新 gist（rn-vps）

`scripts/refresh_gists.py` 用于在 rn-vps 上刷新两个 gist：

- 从 `providers.json` 读取订阅（现有两条 taishan：`taishan`、`new`；cute 已移除）
- 通过 cc-vps 的分流代理 `http://100.94.47.120:17891`（Tailscale serve -> cc-vps sing-box mixed 7891）拉取（两条 taishan 均走海外出口）
- 用自定义 Sukka 模板展开（节点顺序按 `providers.json`）
- 用 `sing-box` 1.14.10 做 `check`
- 更新 Windows / iOS 两个 gist

在 rn-vps 上运行：

```bash
~/.local/bin/singbox-gist-refresh.sh
```

或：

```bash
cd ~/.local/share/sing-box-subscribe
.venv/bin/python scripts/refresh_gists.py
```

可选参数：`--no-gist` 只本地生成并校验；`--proxy URL` 覆盖代理地址。
