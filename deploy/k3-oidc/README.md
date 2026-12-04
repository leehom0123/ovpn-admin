# OpenVPN status dashboard with OIDC

This deployment uses OAuth2 Proxy to authenticate administrators against an existing OIDC provider. It displays certificates and active sessions from an existing OpenVPN server. The public reverse proxy allows only the status and user-list API endpoints. Issuing, exporting and revoking certificates require a separate integration with the OpenVPN server's PKI.

1. Copy this directory to `/opt/ovpn-admin`. Set `OVPN_SERVER` to the VPN endpoint in `HOST:PORT:PROTOCOL` form. Adapt the TLS vhost and publish only its HTTPS listener.
2. Configure an OIDC application with the public dashboard origin plus `/oauth2/callback` as its callback. Configure OAuth2 Proxy in `oidc/oauth2-proxy.cfg` with its listener on `127.0.0.1:18890`, upstream `http://127.0.0.1:18889/`, S256 PKCE, secure cookies and an explicit administrator email allowlist. Give the container's service user read access to the configuration and allowlist.
3. Synchronize the local OpenVPN status report to `status/status.txt`, the certificate index to `status/index.txt`, and the public CA certificate to `status/pki/ca.crt`. Pipe a `status-version 2` report through `python3 status_bridge.py status-v1` and the original certificate index through `python3 status_bridge.py normalize-index`. Replace the snapshots atomically. Start `status_bridge.py` under a service supervisor, then run `docker compose up -d`.

The status listener supports the read operations used by ovpn-admin and rejects other management commands. It listens on loopback. Keep the dashboard's backend port on loopback as well.
