# net_config_pull

Pulls the configuration of network devices (OPNsense, MikroTik RouterOS)
over SSH every night and keeps a dated copy each time it changes. Point a
backup job at the copies directory: the copies hold password hashes and
keys, so they belong where backups go, not in a git repository.

What it installs:

- `/etc/net-config-pull/`: an ed25519 key generated on the host (the
  private key never leaves it), the pinned device host keys, and
  `config.json` (mode `0600`, holds the webhook).
- `/usr/local/sbin/net-config-pull`: the pull (Python 3, standard library
  only). Safe to run by hand.
- `net-config-pull.timer` (daily) and `net-config-pull-updates.timer`
  (weekly firmware check), plus `net-config-pull-failed@.service`, which
  posts to the webhook when either fails.

Each night, for each device:

1. Fetch over SSH, with the device's host key pinned (no trust on first
   use).
2. Check the result: OPNsense's `config.xml` must parse and end with
   `</opnsense>`; a RouterOS export must start with its `by RouterOS`
   header and contain configuration sections. A failed check fails the run
   and saves nothing.
3. Compare with the latest copy, ignoring what changes on its own: the
   export time on RouterOS, `<revision>` and `<last_rule_upd_time>` in
   OPNsense. Save a new copy (`<dir>/<name>/<time>.xml` or `.rsc`) only
   when something else differs, and post a message saying so. A change you
   didn't make shows up the next morning. All copies are kept.
4. Record the firmware version in `<dir>/<name>/version`.

The weekly check compares that version with the newest release: OPNsense's
from the release tags of `opnsense/core` on GitHub, RouterOS's from
`upgrade.mikrotik.com` (the stable channel, the source the device's own
update check uses). It posts when a newer one exists, including a new
OPNsense series.

## Requirements

- Debian-based host with `python3` and `openssh-client`.
- OPNsense with SSH enabled and root logins by key.
- RouterOS 7.12 or later (ed25519 user keys).

## Device setup

Run the role once (not in check mode): it generates the key and prints the
two key lines to install. Then:

**OPNsense.** System > Access > Users > root > Authorized keys, add the
printed line on its own line:

```
restrict,from="192.0.2.10",command="opnsense-version -v && cat /conf/config.xml" ssh-ed25519 AAAA... net-config-pull@host
```

`command=` makes the key run that one command whatever the client asks
for, `restrict` turns off forwarding, the agent and the terminal, and
`from=` limits it to this host. OPNsense copies the field into
`authorized_keys` as written, so the options apply. The pull asks for a
command that doesn't exist, so if the options were ever dropped, the pull
fails instead of working with a full root key.

The API is not used on purpose: OPNsense grants API access per page, and
the configuration history page that serves the download also reverts the
live config and deletes saved revisions.

**RouterOS.** A group without `write`, `policy` or `reboot`, and a user
limited to this host's address:

```
/user group add name=config-read policy=ssh,read,sensitive
/user add name=net-config-pull group=config-read address=192.0.2.10/32 password=<long random, discarded>
/user ssh-keys add user=net-config-pull key="ssh-ed25519 AAAA... net-config-pull@host"
```

`sensitive` lets `/export show-sensitive` include secrets (Wi-Fi keys,
PPP secrets). User passwords are never in an export.

**Host keys.** Read each device's key with `ssh-keyscan -t ed25519 <host>`
and check its fingerprint (`ssh-keygen -lf`) against the device before
pinning it.

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `net_config_pull_devices` | `[]`, required | List of `{name, type, host, user, host_key, port}`. `type` is `opnsense` or `routeros`; `host_key` is `"<type> <base64>"`; `port` defaults to 22 |
| `net_config_pull_dir` | `/var/lib/net-config` | Where the copies go, one folder per device |
| `net_config_pull_source_address` | `""` | This host's address, for `from=` in the printed OPNsense line |
| `net_config_pull_schedule` | `*-*-* 02:15:00` | systemd `OnCalendar` for the pull |
| `net_config_pull_update_check_schedule` | `Mon *-*-* 09:00:00` | systemd `OnCalendar` for the firmware check |
| `net_config_pull_before` | `[]` | Units to order the pull before, such as a backup job that picks up the copies |
| `net_config_pull_timeout` | `120` | Seconds allowed per device |
| `net_config_pull_webhook` | `""` | Discord-compatible webhook for failures, changes and updates. From the vault |

The role asserts every device's fields, unique names and the host key
format.

## Vault variables

`net_config_pull_webhook` should reference a vault variable, for example
`vault_net_config_pull_webhook`.

## Example

```yaml
- hosts: pve_nodes
  roles:
    - role: net_config_pull
      vars:
        net_config_pull_source_address: 192.0.2.10
        net_config_pull_before: [pbs-host-backup.service]
        net_config_pull_webhook: "{{ vault_net_config_pull_webhook }}"
        net_config_pull_devices:
          - name: firewall
            type: opnsense
            host: 192.0.2.1
            user: root
            host_key: "ssh-ed25519 AAAA..."
          - name: switch
            type: routeros
            host: 192.0.2.4
            user: net-config-pull
            host_key: "ssh-ed25519 AAAA..."
    - role: pbs_host_backup
```

To pull now: `systemctl start net-config-pull` and read the result with
`journalctl -u net-config-pull`.

## Restoring

- **OPNsense:** System > Configuration > Backups, restore the `.xml`. On a
  fresh install, the importer on the console (`opnsense-importer`) loads it
  from a USB stick.
- **RouterOS:** reset to no default configuration, then upload the `.rsc`
  and `/import` it. User passwords aren't in the export; set them again.
