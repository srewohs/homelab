# compose_app

Runs apps as Docker Compose projects, each built on the host from a pinned
commit of its own repository. Generic: the app repository owns its
Dockerfile and compose file; this role ships them, writes the settings, and
runs them. Pairs with `vps_base` and `docker` (see `playbooks/deploy-vps-apps.yml`).

For each app in `compose_app_apps`:

1. On the controller, `git archive` of the pinned commit (tracked files only,
   so nothing gitignored reaches the host; the host needs no credentials
   for the repository).
2. On the host, unpack it to `/opt/apps/<name>/releases/<commit>`, and point
   `/opt/apps/<name>/current` at it.
3. Write `/opt/apps/<name>/app.env` (root, mode 600) from `env`.
4. `docker compose up` with project name `<name>`, building when the release
   changed. The fixed project name keeps volume names, so data survives a
   new release.
5. Fail if any container publishes a port on anything but loopback.
   Docker's published ports bypass the host firewall; apps are reached
   through their own tunnel, and loopback ports are for `ssh -L`.
6. Keep the newest `compose_app_keep_releases` release directories.

## What an app repository provides

- A compose file that takes its settings by interpolation, `${NAME}`, the
  way it would from a `.env` next to it. The role passes `app.env` with
  `--env-file`. Don't reference a gitignored `env_file:` (it won't exist on
  the host), and avoid `$` in values (Compose interpolates them).
- Named volumes for state.
- No `ports:`, or loopback only (`127.0.0.1:8000:8000`).
- If it's public, its own `cloudflared` service with `${TUNNEL_TOKEN}`.

In a check run (`--check`) for a new commit, the release isn't on the host
yet, so unpacking and the compose build/start are skipped (a debug line says
so). Everything else, including the env file, is checked as usual.

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `compose_app_apps` | `[]` | Apps on this host: `name`, `source_repo`, `version` (full commit hash), `compose_file`, optional `paths` and `env` |
| `compose_app_only` | `[]` | Deploy only these names; empty for all |
| `compose_app_base_dir` | `/opt/apps` | Where apps live on the host |
| `compose_app_archive_cache` | `~/.cache/compose-app-releases` | Release archives on the controller |
| `compose_app_keep_releases` | `3` | Release directories kept per app |

The role asserts each app's fields, that the commit and the compose file
exist, and that env names are upper case and values bare (no `NAME=`, no
whitespace, no newlines).

## Example

```yaml
# host_vars/vps1/apps.yml
compose_app_apps:
  - name: example
    source_repo: /home/me/projects/example
    version: 0123456789abcdef0123456789abcdef01234567
    compose_file: deploy/compose.yaml
    env:
      API_TOKEN: "{{ vault_example_api_token }}"
      TUNNEL_TOKEN: "{{ vault_example_tunnel_token }}"
```
