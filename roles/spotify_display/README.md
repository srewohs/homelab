# spotify_display

Installs the spotify-display helper server (FastAPI, run by uvicorn) as a
systemd service. The server talks to Spotify and serves album art, a gallery
and firmware updates to an ESP32 LED panel.

The code is deployed from a pinned commit of a clone on the controller. The
role runs `git archive` there and copies the tarball over, so only tracked
files reach the host and the host holds no credentials for the repo. Each
commit unpacks into its own directory under `releases/`, with its own
virtualenv built by a pinned uv from `uv.lock`, and `current` points at the
one in use. To deploy a new version, change `spotify_display_version` and run
the playbook again. To roll back, set it back.

Put a reverse proxy in front for TLS. The service listens on plain HTTP.

Tested on Debian 13 LXC containers.

## Layout on the host

| Path | Owner | Contents |
| --- | --- | --- |
| `/opt/spotify-display/releases/<commit>` | root | Code and virtualenv, one per deployed commit |
| `/opt/spotify-display/current` | root | Link to the release in use |
| `/var/lib/spotify-display/data` | service user | Spotify token, art and gallery caches |
| `/var/lib/spotify-display/gallery` | service user | Images and GIFs for the gallery |
| `/var/lib/spotify-display/firmware` | service user | Firmware builds offered to the device |
| `/etc/spotify-display/env` | root, `0600` | Settings and secrets, read by systemd |

Old releases are not removed. Delete unused ones by hand when disk gets
tight; never the one `current` points at.

## Variables

| Variable | Default | Description |
| --- | --- | --- |
| `spotify_display_source_repo` | none, required | Path to a clone of the app's repo on the controller |
| `spotify_display_version` | none, required | Full 40-character commit to deploy |
| `spotify_display_client_id` | none, required | Spotify app client ID. Not a secret |
| `spotify_display_client_secret` | `vault_spotify_display_client_secret` | Spotify app client secret |
| `spotify_display_device_token` | `vault_spotify_display_device_token` | Bearer token the device sends |
| `spotify_display_sim_token` | `vault_spotify_display_sim_token` | Bearer token for the browser simulator |
| `spotify_display_tz` | `EST5EDT,M3.2.0,M11.1.0` | POSIX TZ rule sent to the device |
| `spotify_display_listen_host` | `0.0.0.0` | Address uvicorn binds |
| `spotify_display_port` | `8000` | Port uvicorn binds |
| `spotify_display_user` | `spotify-display` | Service user |
| `spotify_display_install_dir` | `/opt/spotify-display` | Code and releases |
| `spotify_display_state_dir` | `/var/lib/spotify-display` | Runtime state |
| `spotify_display_config_dir` | `/etc/spotify-display` | Environment file |
| `spotify_display_uv_version` | pinned in `defaults/main.yml` | uv release used to build virtualenvs |
| `spotify_display_uv_sha256` | pinned in `defaults/main.yml` | Checksum of that release's tarball |
| `spotify_display_archive_cache` | `~/.cache/spotify-display-releases` | Where the controller keeps built tarballs |

The role asserts the required variables and the three secrets are set, and that no Spotify or token value contains whitespace or starts with `NAME=`, which catches a whole env file line pasted into the vault. Wrap vault values in single quotes.

## Vault variables

| Variable | Required |
| --- | --- |
| `vault_spotify_display_client_secret` | yes. From the Spotify developer dashboard |
| `vault_spotify_display_device_token` | yes. Generate with `openssl rand -hex 32` |
| `vault_spotify_display_sim_token` | yes. Generate with `openssl rand -hex 32` |

## Spotify login

After the first deploy, sign in once as root on the host:

```bash
spotify-display-login
```

Open the printed URL, approve, then paste the redirect URL from the address
bar into the terminal. The callback on `127.0.0.1:8888` can't reach the host
from your browser, so the paste is the normal path here. Spotify refresh
tokens expire 6 months after the login.

## Example

```yaml
- hosts: spotify_display
  roles:
    - role: spotify_display
      vars:
        spotify_display_source_repo: /home/me/src/spotify-display
        spotify_display_version: 0123456789abcdef0123456789abcdef01234567
        spotify_display_client_id: your-client-id
```
