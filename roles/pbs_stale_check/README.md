# pbs_stale_check

Alerts when a backup group on Proxmox Backup Server stops getting new
snapshots. PBS reports jobs that fail, but not jobs that never run: a
disabled job, a timer that stopped, a client that was never told to run.
This catches those, from the server side, for every group on the
datastores it is given.

What it installs:

- `/usr/local/sbin/pbs-stale-check` (Python 3, standard library only).
  Safe to run by hand.
- `pbs-stale-check.timer` (hourly) and `pbs-stale-check-summary.timer`
  (weekly), plus `pbs-stale-check-failed@.service`, which posts to the
  webhook when either fails.
- `/etc/pbs-stale-check/config.json` (mode `0600`, holds the webhook).

How it works:

- It reads the datastore directories directly (`<type>/<id>/<time>/`, and
  `ns/<namespace>/...` for namespaces), so it needs no API token. A
  snapshot counts once its manifest exists, so a backup still running
  doesn't count.
- A group is stale when its newest snapshot is older than
  `pbs_stale_check_max_age_hours`. Each group alerts once when it goes
  stale and once when it recovers, not every hour.
- A missing or empty datastore fails the run (an unmounted disk, for
  example), which posts a failure.
- The weekly summary lists how many groups are fresh, stale and ignored.
  It's the heartbeat: if it stops arriving, the check itself has stopped.

Checking a datastore that is filled by a sync job also catches the sync
stopping. The check can't see a server that is down; the clients' own
failure alerts cover that.

## Requirements

- A Proxmox Backup Server (Debian-based, with `python3`), run as root.

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `pbs_stale_check_datastores` | `[]`, required | List of `{name, path}`, as in `/etc/proxmox-backup/datastore.cfg` |
| `pbs_stale_check_max_age_hours` | `50` | Age at which a group is stale. 50 lets one missed nightly run pass |
| `pbs_stale_check_ignore` | `[]` | Shell-style patterns matched against `<datastore>/<group>` (the form the alerts print), for removed guests whose backups are kept |
| `pbs_stale_check_schedule` | `*-*-* *:20:00` | systemd `OnCalendar` for the check |
| `pbs_stale_check_summary_schedule` | `Mon *-*-* 09:05:00` | systemd `OnCalendar` for the summary |
| `pbs_stale_check_webhook` | `""` | Discord-compatible webhook. From the vault |

The role asserts the datastore list and the age.

### Removed guests

A guest that no longer exists leaves its group behind as long as its
snapshots are kept, and the check flags it once. Either remove the group
in PBS, or keep its backups and add it to the ignore list:

```yaml
pbs_stale_check_ignore:
  - "*/ct/999"
```

## Vault variables

`pbs_stale_check_webhook` should reference a vault variable, for example
`vault_pbs_stale_check_webhook`.

## Example

```yaml
- hosts: pbs_servers
  roles:
    - role: pbs_stale_check
      vars:
        pbs_stale_check_datastores:
          - name: main
            path: /mnt/datastore/main
        pbs_stale_check_webhook: "{{ vault_pbs_stale_check_webhook }}"
```

To run it now: `pbs-stale-check` (prints each stale group) or
`pbs-stale-check summary` (also posts the summary).
