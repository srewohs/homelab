# opnsense_wan_usage

This month's WAN usage from the OPNsense vnStat plugin (`os-vnstat`), written
as JSON by a systemd timer, for a dashboard to read. Python 3 standard
library only.

The script calls `/api/vnstat/service/monthly` (the plugin's `vnstat -m`
table), takes the current month and vnStat's own end-of-month estimate, and
writes them with a share of the data cap. The file is replaced atomically;
when a run fails, the old file stays and its `updated` time shows its age.

## OPNsense

An API key whose user has the vnStat privilege (filter Effective Privileges
for "vnstat"), with a scrambled password. The key and secret are read from
an env file already on the host (by default Homepage's), so they are not
stored twice.

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `opnsense_wan_usage_url` | `https://opnsense.home.arpa` | OPNsense base URL |
| `opnsense_wan_usage_validate_certs` | `false` | Check its certificate |
| `opnsense_wan_usage_env_file` | `/opt/homepage/homepage.env` | File with the key and secret |
| `opnsense_wan_usage_key_var` / `_secret_var` | `HOMEPAGE_VAR_OPNSENSE_KEY` / `_SECRET` | Their variable names |
| `opnsense_wan_usage_cap_tb` | `0` | Data cap in decimal TB; `0` for none |
| `opnsense_wan_usage_output` | `/opt/homepage/public/wan-usage.json` | Output file |
| `opnsense_wan_usage_schedule` | `*:0/15` | systemd `OnCalendar` |

## Output

```json
{
  "month": "Nov '26",
  "rx_bytes": 2671771505295, "tx_bytes": 751095676846, "total_bytes": 3419454538302,
  "total": "3.11 TiB",
  "estimated_bytes": 3859345383178, "estimated": "3.51 TiB",
  "updated": "2026-11-27T16:30:00+00:00",
  "cap_bytes": 7000000000000, "cap": "6.37 TiB",
  "used_pct": "49%", "estimated_pct": "55%"
}
```

The cap fields appear only when a cap is set. Sizes are binary (TiB), as
vnStat prints them; the cap is converted from decimal TB.

## Homepage

With the default output path, Homepage serves the file at
`/images/local/wan-usage.json`. Homepage (Next.js) serves only files that
existed when it started, so run this role before `homepage` (or restart
Homepage once after the first run); later rewrites are picked up. A `customapi` widget reads it from inside the
container:

```yaml
widget:
  type: customapi
  url: http://localhost:3000/images/local/wan-usage.json
  mappings:
    - {field: total, label: This month}
    - {field: used_pct, label: Of cap}
```
