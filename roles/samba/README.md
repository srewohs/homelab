# samba

A single SMB share for a fixed set of users, locked down: SMB 3.1.1 minimum,
encryption required, no guest access, no NetBIOS (port 445 only), and an
explicit list of allowed clients. Optionally a second share as a Time Machine
destination for one user.

The `hosts allow` list is meant to be redundant with a firewall rule, so two
independent things have to be wrong before the share is reachable from
somewhere it shouldn't be.

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `samba_share_name` | `shared` | Share name |
| `samba_share_path` | `/srv/share` | Directory shared. Group-owned by `samba_share_group`, mode `2770` |
| `samba_share_group` | `smbshare` | Group every share user belongs to |
| `samba_share_gid` | `3000` | Its gid |
| `samba_users` | `[]`, required | List of `{name, uid, password}`. Created as system users with no shell |
| `samba_hosts_allow` | `[]`, required | Addresses or CIDRs allowed to connect |
| `samba_macos` | `true` | Apple SMB extensions (`vfs_fruit`) on every share: Finder metadata and resource forks in xattrs, no `._` files |
| `samba_timemachine_path` | `""` | Time Machine share directory. Empty means no share |
| `samba_timemachine_share_name` | `timemachine` | Its share name |
| `samba_timemachine_user` | `""` | The one user allowed on it; must be in `samba_users`. Owns the directory, mode `0700` |
| `samba_timemachine_max_size` | `1T` | Size macOS is told it may use. Keep it at or below the dataset's quota |

The role asserts `samba_users` and `samba_hosts_allow` are non-empty, and
that a Time Machine share has `samba_macos` on and a user from `samba_users`.

### Time Machine

Give the share its own dataset with a quota (Time Machine fills whatever it
is offered, then prunes), mount it into the container, and set
`samba_timemachine_path`. On ZFS, `xattr=sa` keeps the many small
xattrs `vfs_fruit` writes fast. In macOS: System Settings, General, Time
Machine, Add Backup Disk.

Switching `samba_macos` on for a share that already has data is safe, but
switching it off later strands any metadata stored as streams.

### Passwords

Accounts are created with `smbpasswd` only when they don't exist yet. A
password changed in the vault does **not** propagate on a re-run, because
there is no way to test an existing hash against a new plaintext. Rotate with
`smbpasswd` on the host.

## Vault variables

One per user, referenced from `samba_users`, for example
`vault_samba_password_alice`.

## Example

```yaml
- hosts: fileshare
  roles:
    - role: samba
      vars:
        samba_users:
          - name: alice
            uid: 3000
            password: "{{ vault_samba_password_alice }}"
        samba_hosts_allow:
          - 127.0.0.1
          - 192.0.2.0/24
```
