# authorized_keys

Installs a list of SSH public keys for one user (root by default), so a new
device is added in one place instead of host by host.

On a Proxmox node `/root/.ssh/authorized_keys` is a symlink into
`/etc/pve/priv/`, on the cluster filesystem. The `authorized_key` module
writes the file but then fails, because that filesystem refuses ownership and
mode changes. Set `authorized_keys_append_only: true` for those hosts: missing
keys are appended to the file in place, the symlink untouched. Exclusive
mode isn't available there; edit the file by hand to remove a key.

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `authorized_keys_keys` | `[]`, required | OpenSSH public keys, one string each |
| `authorized_keys_user` | `root` | Account the keys are installed for |
| `authorized_keys_exclusive` | `false` | Remove keys that aren't in the list |
| `authorized_keys_append_only` | `false` | Append missing keys with a plain shell append. Set it for Proxmox nodes |

The role asserts the list is non-empty and that each entry looks like a
public key.

### Exclusive mode

Off by default. Turn it on only once the list holds every key in use,
including the control node's own key, or the run locks those devices out.
A Proxmox node may also hold keys the cluster put there; read the file
before going exclusive on one.

## Example

```yaml
- hosts: all
  roles:
    - role: authorized_keys
      vars:
        authorized_keys_keys:
          - ssh-ed25519 AAAA... laptop
          - ssh-ed25519 AAAA... desktop
```
