# homepage

[Homepage](https://gethomepage.dev) under Docker Compose, configured entirely
from variables: services, sections and tabs, settings, info widgets and
bookmarks. The image is pinned by tag and digest. Secrets go in an env file
on the host, written from `homepage_secrets` or put there by hand.

Pairs with `baseline` and `docker` (see `playbooks/deploy-homepage.yml`).

## Services

`homepage_services` is a list of tiles. A natural source is one list of every
service in the lab, which can also feed other roles (for example
`adguard_rewrites`), filtered to the entries that have a `group`.

| Field | Required | Meaning |
| --- | --- | --- |
| `name` | yes | Tile title |
| `group` | yes | Section, from `homepage_groups` |
| `href` | one of these | Link, used as is |
| `dns` (+ `port`, `scheme`, `path`) | | Builds `scheme://dns.<homepage_domain>:port/path` (`scheme` defaults to `http`) |
| `web` | no | `false` for services without a web UI: no link |
| `description`, `icon` | no | As in Homepage |
| `monitor` | no | `true`: HTTP status check of the link |
| `ping` | no | `true`: ping `dns.<homepage_domain>` |
| `widget` | no | Homepage widget settings; `url` defaults to the tile's link |
| `widget_secrets` | no | `field: SUFFIX` pairs, rendered as `field: "{{HOMEPAGE_VAR_SUFFIX}}"` |
| `widget_secret_headers` | no | `Header-Name: SUFFIX` pairs, rendered as request `headers` (for `customapi`) |
| `proxmox_vmid` | no | Guest ID: CPU and memory on the tile (needs `homepage_proxmox_nodes`) |
| `proxmox_type` | no | `lxc` for containers; default `qemu` |
| `proxmox_node` | no | Node name; defaults to the first of `homepage_proxmox_nodes` |

A tile can also be just a widget, with no link (for example a `calendar`
fed by the Sonarr and Radarr tiles).

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `homepage_version` / `homepage_digest` | pinned in `defaults/main.yml` | Image tag and its manifest digest |
| `homepage_dir` | `/opt/homepage` | Compose project and `config/` |
| `homepage_port` | `3000` | Published port |
| `homepage_uid` / `homepage_gid` | `1000` | `PUID`/`PGID`; owner of `config/` |
| `homepage_allowed_hosts` | `[]`, required | `HOMEPAGE_ALLOWED_HOSTS`, as `host:port` where a port is used |
| `homepage_env_file` | `<dir>/homepage.env` | `HOMEPAGE_VAR_*` secrets, root, mode 600 |
| `homepage_secrets` | `{}` | `{NAME: value}` (from a vault), written to the env file as `HOMEPAGE_VAR_NAME`. Empty: the role leaves the env file alone and asserts it exists |
| `homepage_domain` | `home.arpa` | Domain for `dns` names |
| `homepage_groups` | `[]`, required | Sections in order: `name` plus layout options (`tab`, `style`, `columns`, `icon`, `header`). `parent: <name>` nests a section inside a top-level one (one level), laid out by the parent's `columns` |
| `homepage_services` | `[]`, required | Tiles, see above |
| `homepage_settings` | `{}` | `settings.yaml`; `layout` is built from `homepage_groups` |
| `homepage_widgets` / `homepage_bookmarks` | `[]` | In Homepage's own format |
| `homepage_custom_css` | `""` | `custom.css` |
| `homepage_extra_files` | `{}` | `{name: content}`, served by Homepage at `/images/local/<name>` (for example an HTML wrapper for an `iframe` widget) |
| `homepage_proxmox_nodes` | `[]` | `{name, url, token, secret_env}` per node, for `proxmox.yaml`. The token needs `VM.Audit` and `Sys.Audit` |

The role asserts the required lists, that every service's group exists and
that it has a link source, the digest format, and, unless `homepage_secrets`
is set, that the env file exists with mode 600.

`HOMEPAGE_ALLOWED_HOSTS` is set in the compose file and overrides any value
in the env file.

## Upgrading

Read the release notes, then set `homepage_version` and `homepage_digest`.
The digest is the `docker-content-digest` header of the tag's manifest:

```bash
T=$(curl -s "https://ghcr.io/token?scope=repository:gethomepage/homepage:pull" | jq -r .token)
curl -sI -H "Authorization: Bearer $T" \
  -H "Accept: application/vnd.oci.image.index.v1+json" \
  https://ghcr.io/v2/gethomepage/homepage/manifests/<tag> | grep -i docker-content-digest
```

## Example

```yaml
homepage_allowed_hosts: [homepage.home.arpa:3000]
homepage_domain: home.arpa
homepage_groups:
  - {name: Media, tab: Media, style: row, columns: 3}
homepage_services:
  - name: Jellyfin
    group: Media
    dns: jellyfin
    port: 8096
    icon: jellyfin.svg
    monitor: true
    widget: {type: jellyfin, enableBlocks: true}
    widget_secrets: {key: JELLYFIN_KEY}
```
