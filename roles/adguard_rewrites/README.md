# adguard_rewrites

Keeps AdGuard Home's DNS rewrites in sync with a list, through AdGuard's API.
Every task runs on the controller, so AdGuard's host needs no SSH access;
target an inventory host for AdGuard with `gather_facts: false` (see
`playbooks/deploy-adguard-rewrites.yml`).

Each run prints the plan (deletes, adds, and rewrites under the domain that
aren't listed). A name whose address changed is deleted and re-added, never
added twice. Unlisted names are only reported unless pruning is on. Check
mode shows the plan without changing anything.

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `adguard_rewrites_url` | `""`, required | AdGuard's web address, e.g. `http://192.0.2.53` |
| `adguard_rewrites_username` / `_password` | `""`, required | An AdGuard login; keep the password in the vault |
| `adguard_rewrites` | `[]`, required | `{name, ip}` or `{dns, ip}` (`dns` wins). Other keys are ignored, so a list of services can be passed as is |
| `adguard_rewrites_domain` | `home.arpa` | Appended to each name |
| `adguard_rewrites_prune` | `false` | Delete unlisted rewrites under the domain |

The role asserts the connection settings, that every entry has an `ip`, and
that names are unique.

## Vault variables

The password, for example `vault_adguard_password`, referenced from
`adguard_rewrites_password`.

## Example

```yaml
adguard_rewrites_url: http://192.0.2.53
adguard_rewrites_username: "{{ vault_adguard_username }}"
adguard_rewrites_password: "{{ vault_adguard_password }}"
adguard_rewrites_domain: home.arpa
adguard_rewrites:
  - {name: jellyfin, ip: 192.0.2.31}
  - {name: Jellyseerr, dns: requests, ip: 192.0.2.32}
```
