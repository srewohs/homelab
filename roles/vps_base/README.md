# vps_base

Base setup for an internet-facing Debian host, such as a VPS. Run it before
`baseline` and `docker` (see `playbooks/provision-vps.yml`). Lab containers
don't need it: they sit behind the router and are managed as root over the
LAN.

What it does:

- **One admin user**, key-only, with passwordless sudo. Ansible connects as
  this user after the first run.
- **sshd**: only the admin user may log in, by key only; no root, no
  passwords. Every other drop-in in `/etc/ssh/sshd_config.d/` is removed,
  because sshd keeps the first value it reads and a provider's `00-*` file
  would win.
- **nftables**: inbound default drop. SSH (rate limited per source address),
  ICMP and ICMPv6, plus any extra ports you list. Its own table only, never
  `flush ruleset`, so Docker's rules survive a reload.
- **Security updates** daily via unattended-upgrades, with a reboot at a set
  time when one is needed.
- **apt** from `deb.debian.org` instead of the provider's mirror (optional).
- **cloud-init** turned off after the first boot (optional).
- **Swap file** (optional).

## Lockout safety

The first run connects as root, because the admin user doesn't exist yet:

```sh
ansible-playbook playbooks/provision-vps.yml -l <host> -e ansible_user=root
```

Use `-e`, not `-u`: an inventory or group variable beats `-u`. Before sshd
stops accepting root, the role logs in as the admin user from the controller
and runs `sudo -n true`. If that fails, the run stops with root login
unchanged. sshd's config is checked with `sshd -t` before every reload, and
the nftables ruleset with `nft -c` before it is written. Keep the provider's
web console as the way back in.

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `vps_base_admin_user` | `deploy` | The only login user. Must not be `root` |
| `vps_base_admin_keys` | `[]` | Public keys for it. Required (asserted) |
| `vps_base_ssh_port` | `22` | sshd port |
| `vps_base_ssh_rate_per_minute` / `_burst` | `10` / `20` | New SSH connections per source before it's dropped |
| `vps_base_extra_tcp_ports` | `[]` | Other inbound TCP ports. A Cloudflare Tunnel needs none |
| `vps_base_manage_apt_sources` | `true` | Write `debian.sources` and remove `sources.list` |
| `vps_base_apt_mirror` | `http://deb.debian.org/debian` | Mirror for the main suites |
| `vps_base_auto_reboot` / `_time` | `true` / `"04:00"` | Reboot after updates that need it, at this time |
| `vps_base_disable_cloud_init` | `true` | Create `/etc/cloud/cloud-init.disabled` |
| `vps_base_swap_mb` | `2048` | Swap file size; `0` for none |
| `vps_base_swappiness` | `10` | `vm.swappiness` when swap is on |

Tested on Debian 13.

## Example

```yaml
# group_vars/vps/vars.yml
ansible_user: deploy
vps_base_admin_keys:
  - ssh-ed25519 AAAA... you@laptop
```
