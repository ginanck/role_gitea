# role_gitea

Install and configure [Gitea](https://gitea.io/) — a self-hosted Git service.

## Features

- Binary installation from official Gitea releases with SHA256 + GPG signature verification
- Automatic secret generation (SECRET_KEY, INTERNAL_TOKEN, JWT secrets)
- Comprehensive `app.ini` configuration via Jinja2 template (30+ sections)
- **LDAP authentication** — supports bind DN search, LDAP-simple, Active Directory, OpenLDAP
- **Admin user creation** and **local user management** via Gitea CLI
- **Custom branding** — logos, favicons, footer templates, CSS themes, public assets, custom templates
- Systemd service with **comprehensive security hardening** (17+ directives) and optional **cgroup resource limits**
- Scheduled backup via systemd timer with configurable retention
- Safe version upgrade with a checked backup before the switch (SQLite)
- Direct TLS termination in Gitea (certificate deployment, optional HTTP redirect)
- Database-aware restore from a `gitea dump` archive
- Fail2ban integration for brute-force protection
- Multi-OS support: Ubuntu 22.04/24.04, Debian 11/12, AlmaLinux 9/10, RockyLinux 10
- Database support: SQLite3 (default), PostgreSQL, MySQL/MariaDB
- Full app.ini coverage: UI/themes, webhooks, CORS, metrics, API, OpenID, packages, federation, migrations, mirrors, proxy, cron, markup, SSH, git timeouts
- Extensible via `gitea_extra_config` dict for arbitrary app.ini sections

## Requirements

- Ansible >= 2.11
- `role_base` (applied before this role)
- Target OS: Debian/Ubuntu or RHEL/AlmaLinux/Rocky

### Optional

- PostgreSQL or MySQL/MariaDB (if not using SQLite3)
- fail2ban (if `gitea_fail2ban_enabled: true`)
- LDAP server (if `gitea_ldap_sources` is configured)

## Role Variables

### Required

| Variable | Type | Description |
|----------|------|-------------|
| `gitea_version` | str | Gitea version to install (e.g., `"1.23.4"`) |

### Core Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_user` | `gitea` | System user |
| `gitea_group` | `gitea` | System group |
| `gitea_dir` | `/opt/gitea` | Base installation directory |
| `gitea_config_dir` | `/etc/gitea` | Configuration directory |
| `gitea_data_dir` | `/var/lib/gitea` | Data directory |
| `gitea_log_dir` | `/var/log/gitea` | Log directory |

### Server

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_tls_enabled` | `false` | Terminate TLS in Gitea (`PROTOCOL = https`) |
| `gitea_server_protocol` | `https` when TLS is enabled, otherwise `http` | Protocol (http, https, fcgi, unix) |
| `gitea_server_domain` | `localhost` | Domain name |
| `gitea_server_http_addr` | `0.0.0.0` | Listen address |
| `gitea_server_http_port` | `3000` | Listener port (HTTPS port when TLS is enabled) |
| `gitea_server_cert_file` | `/etc/gitea/ssl/<domain>.crt` | TLS certificate path |
| `gitea_server_key_file` | `/etc/gitea/ssl/<domain>.key` | TLS private key path |
| `gitea_tls_certificate_src` | `""` | Controller-side certificate source (optional) |
| `gitea_tls_key_src` | `""` | Controller-side key source (optional) |
| `gitea_server_redirect_http` | `true` when TLS is enabled | Redirect plain HTTP to HTTPS |
| `gitea_server_redirect_http_port` | `80` | Redirect listener port |
| `gitea_server_ssh_port` | `22` | SSH port |
| `gitea_server_offline_mode` | `false` | Disable CDN/external resources |

### TLS

With `gitea_tls_enabled: true` Gitea serves HTTPS itself, so no reverse proxy is
required. The certificate pair comes from either `gitea_tls_certificate_src` /
`gitea_tls_key_src` (controller files, deployed as `0644` certificate and
`0640` key owned by `root:gitea`), or from an internal CA role that already
placed it at `gitea_server_cert_file` / `gitea_server_key_file`. The chain is
served as installed; intermediate certificates must be concatenated into the
certificate file.

Plain HTTP is redirected to HTTPS by default when TLS is enabled. Port `80`
needs `gitea_systemd_cap_net_bind_service: true`; set a different
`gitea_server_redirect_http_port` when running unprivileged.

```yaml
gitea_tls_enabled: true
gitea_server_domain: git.example.com
gitea_server_root_url: "https://git.example.com/"
gitea_tls_certificate_src: files/gitea/git.example.com.crt
gitea_tls_key_src: files/gitea/git.example.com.key
gitea_server_redirect_http: true
gitea_systemd_cap_net_bind_service: true
```

When TLS is disabled the instance serves plain HTTP on
`gitea_server_http_port`. In that mode **a TLS-terminating reverse proxy is
required** in front of Gitea (for example `role_nginx` or `role_haproxy`);
exposing this listener directly sends credentials and session cookies in clear
text.

### Database

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_db_type` | `sqlite3` | Database type (sqlite3, mysql, postgres) |
| `gitea_db_host` | `127.0.0.1:3306` | Database host:port |
| `gitea_db_name` | `gitea` | Database name |
| `gitea_db_user` | `gitea` | Database user |
| `gitea_db_password` | `""` | Database password |

### Backup and Restore

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_backup_enabled` | `false` | Enable the systemd backup timer |
| `gitea_backup_dir` | `/opt/gitea/backups` | Archive directory |
| `gitea_backup_type` | `zip` | Archive type |
| `gitea_backup_retention_days` | `30` | Delete archives older than this (minimum 1) |
| `gitea_restore_enabled` | `false` | Restore during the role run |
| `gitea_restore_archive` | `""` | Absolute path to a `gitea dump` archive |
| `gitea_restore_force` | `false` | Allow restoring over existing repositories |
| `gitea_restore_backup_current` | `true` | Keep a copy of the current SQLite database |

`gitea dump` always writes a database dump (`gitea-db.sql`) plus repositories,
data, custom files and `app.ini`; the restore path restores all of them, so
users, repositories and settings come back together. Restore refuses to run
over an existing instance unless `gitea_restore_force: true`; for PostgreSQL
and MySQL the matching client (`psql` / `mysql`) must be installed.

### Version Upgrade

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_version` | `1.27.3` | A newer release than the installed one starts an upgrade |
| `gitea_health_check_retries` | `60` | Health checks after a start, one every 5 seconds |
| `gitea_actions_run_retention_days` | `0` | Days to keep finished Actions runs (28 and later); `0` keeps them forever |

Set `gitea_version` to the new release and run the role. It then:

1. downloads the release and checks its checksum and signature while Gitea keeps running;
2. checks the free space in `gitea_backup_dir`, stops Gitea and writes
   `gitea-pre-upgrade-<old version>-<date>-<time>.tar`;
3. compares the archive with the files on disk; if anything fails, it starts the old release again;
4. switches to the new release, starts it once and waits until it is healthy.

Before you upgrade:

- Keep the new version in your inventory. A later run that asks for an older
  release is refused, because Gitea cannot open a newer database.
- The archive holds the data directory and `gitea_config_dir`, **including all
  secrets**. It is on the same host, so copy it to another machine or take a
  snapshot as well. The role never deletes it.
- The backup covers SQLite only. For MySQL and PostgreSQL, back up the
  database and the data yourself first.
- Release 28 needs Git 2.25 or newer.
- Release 28 changed the rules for outgoing connections. The role translates
  `gitea_webhook_allowed_host_list` and the `gitea_migrations_*` lists. If the
  webhook list has no `external`, its rules also apply to OAuth2. A host name
  no longer allows a private address; list the address range instead. IP
  addresses with wildcards (`10.0.*`) are no longer valid.

#### Going back

Everything written after the upgrade is lost. With the default service name
and the paths of your inventory (here `/opt/gitea/data` and `1.27.3`):

```bash
systemctl stop gitea
mv /opt/gitea/data /opt/gitea/data.failed
mv /etc/gitea /etc/gitea.failed
tar -C / -xpf /opt/gitea/backups/gitea-pre-upgrade-1.27.3-<date>-<time>.tar
ln -sfn /opt/gitea/1.27.3/gitea /usr/local/bin/gitea
systemctl start gitea
```

Then set `gitea_version` back to the old release. Do not use
`gitea_restore_enabled` for this archive; it reads `gitea dump` archives only.

### LDAP Authentication

Configure one or more LDAP sources via `gitea_ldap_sources` list. Each item supports:

| Key | Required | Description |
|-----|----------|-------------|
| `name` | yes | Display name for the auth source |
| `type` | no | `ldap` (default) or `ldap-simple` |
| `host` | yes | LDAP server hostname |
| `port` | no | Port (default: 636 for ldaps, 389 otherwise) |
| `encryption` | no | `disable`, `starttls`, or `ldaps` |
| `bind_dn` | yes (ldap) | Bind DN for search |
| `bind_password` | yes (ldap) | Bind password |
| `user_dn` | yes (ldap-simple) | DN template with `%s` for username |
| `user_search_base` | yes | Base DN for user search |
| `user_filter` | yes | LDAP filter (use `%s` for username) |
| `admin_filter` | no | Filter to grant admin privileges |
| `username_attribute` | no | Default: `uid` |
| `firstname_attribute` | no | Default: `givenName` |
| `surname_attribute` | no | Default: `sn` |
| `email_attribute` | no | Default: `mail` |
| `public_ssh_key_attribute` | no | Attribute for SSH public keys |
| `avatar_attribute` | no | Attribute for avatar images |
| `skip_tls_verify` | no | Skip TLS certificate verification |
| `sync_users` | no | Enable periodic user synchronization |
| `active` | no | Enable this source (default: true) |

### Admin & Local Users

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_admin_user` | `{}` | Admin user dict: `username`, `password`, `email` |
| `gitea_local_users` | `[]` | List of local users to create/remove |

### Customization

Every name is `gitea_custom_<kind>_<setting>`, so the name shows what a setting
changes. Paths of files and directories are on the Ansible controller.

#### General

Site name, first page and the directory for custom files.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_dir` | `{{ gitea_data_dir }}/custom` | Directory on the server that holds all custom files |
| `gitea_custom_app_name` | `Gitea: Git with a cup of tea` | Name of the site, shown in page titles |
| `gitea_custom_server_landing_page` | `home` | First page for visitors who are not signed in: `home`, `explore`, `organizations`, `login` or a path such as `/my-org` |

#### Explore pages

Public lists under /explore.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_explore_disable_users_page` | `false` | Hide the public list of users |
| `gitea_custom_explore_disable_organizations_page` | `false` | Hide the public list of organizations |
| `gitea_custom_explore_disable_code_page` | `false` | Hide the public code search |

#### Branding

Local image files on the Ansible controller. Empty keeps the image of Gitea.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_branding_logo_svg` | `""` | Logo in the menu and on the home page |
| `gitea_custom_branding_logo_png` | `""` | Logo for link previews and mails |
| `gitea_custom_branding_favicon_svg` | `""` | Browser tab icon |
| `gitea_custom_branding_favicon_png` | `""` | Browser tab icon for browsers without SVG support |
| `gitea_custom_branding_apple_touch_icon` | `""` | Icon for the home screen of Apple devices (PNG) |
| `gitea_custom_branding_avatar_default_png` | `""` | Picture of users who have no avatar |

#### Themes

Colours and styles.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_theme_files` | `[]` | Themes to install, see "Install a theme" |
| `gitea_custom_theme_css` | `""` | Extra style rules (CSS text) for every page |
| `gitea_custom_ui_themes` | `""` | Comma-separated themes that users may choose; empty allows every installed theme |
| `gitea_custom_ui_default_theme` | `gitea-auto` | Theme for visitors and for users who did not choose one |

#### Page parts

Links, notice and own page templates.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_template_nav_links` | `[]` | Links in the top menu: `[{name, url}]` |
| `gitea_custom_template_footer_links` | `[]` | Links in the footer: `[{name, url}]` |
| `gitea_custom_template_banner` | `""` | Notice on top of every page, plain text |
| `gitea_custom_template_home` | `""` | Local file that replaces the home page (`home.tmpl`) |
| `gitea_custom_template_footer` | `""` | Local template file with own footer links; not together with the list of footer links |
| `gitea_custom_template_src` | `""` | Local directory with own page templates, copied to `templates/` |

#### Footer

Texts that Gitea shows in the footer.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_footer_show_version` | `true` | Show the Gitea version |
| `gitea_custom_footer_show_load_time` | `true` | Show how long the page took |
| `gitea_custom_footer_show_powered_by` | `true` | Show "Powered by Gitea" |

#### Interface

Behaviour of lists, icons and reactions.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_ui_explore_paging_default_sort` | `recentupdate` | Sorting of the explore pages (`recentupdate`, `alphabetically`, `reverselastlogin`, `newest`, `oldest`) |
| `gitea_custom_ui_only_show_relevant_repos` | `false` | Leave forks and repositories without description, topic or icon out of the explore page |
| `gitea_custom_ui_file_icon_theme` | `material` | Icons of files (`material`, `basic`) |
| `gitea_custom_ui_folder_icon_theme` | `basic` | Icons of folders (`material`, `basic`) |
| `gitea_custom_ui_preferred_timestamp_tense` | `mixed` | `mixed` shows "3 days ago", `absolute` shows dates |
| `gitea_custom_ui_custom_emojis` | `gitea, codeberg, gitlab, git, github, gogs` | Extra emojis; put `<name>.png` under `img/emoji/` in the public directory |
| `gitea_custom_ui_show_user_email` | `true` | Show e-mail addresses on the list of users |
| `gitea_custom_ui_default_show_full_name` | `false` | Show full names instead of user names |
| `gitea_custom_ui_search_repo_description` | `true` | Search in descriptions of repositories too |
| `gitea_custom_ui_max_display_file_size` | `8388608` | Largest file, in bytes, that is shown in the browser |
| `gitea_custom_ui_reactions` | `+1, -1, laugh, hooray, confused, heart, rocket, eyes` | Reactions on issues and comments |
| `gitea_custom_ui_explore_paging_num` | `20` | Repositories on one explore page |
| `gitea_custom_ui_issue_paging_num` | `20` | Issues on one page |
| `gitea_custom_ui_members_paging_num` | `20` | Organization members on one page |
| `gitea_custom_ui_feed_max_commit_num` | `5` | Commits in one activity entry |
| `gitea_custom_ui_feed_paging_num` | `20` | Entries in the activity list |
| `gitea_custom_ui_graph_max_commit_num` | `100` | Commits in the commit graph |

#### Avatars

Where pictures of users come from.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_picture_gravatar_source` | `gravatar` | Avatar service: `gravatar`, `duoshuo` or an address |
| `gitea_custom_picture_disable_gravatar` | `false` | Use only avatars stored on this server |
| `gitea_custom_picture_enable_federated_avatar` | `true` | Look up avatars at the mail domain of the user (Libravatar) |

#### File rendering

Formulas and extra file types.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_markup_math_enabled` | `true` | Render mathematical formulas |
| `gitea_custom_markup_external_renderers` | `[]` | Programs that render more file types: `[{name, file_extensions, render_command, is_input_file, enabled}]` |

#### Page description

Meta tags for search engines and link previews.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_meta_author` | `Gitea - Git with a cup of tea` | Author of the site |
| `gitea_custom_meta_description` | `Gitea (Git with a cup of tea) is a painless self-hosted Git service written in Go` | Description of the site |
| `gitea_custom_meta_keywords` | `go,git,self-hosted,gitea` | Keywords of the site |

#### Languages, time and boards

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_i18n_langs` | `[]` | Languages in the menu, such as `[en-US, tr-TR]`; the first one is the fallback; empty means all |
| `gitea_custom_i18n_names` | `[]` | Names of these languages, in the same order |
| `gitea_custom_time_default_ui_location` | `""` | Time zone of the pages, such as `Europe/Berlin`; empty uses the zone of the server |
| `gitea_custom_project_kanban_columns` | `["To Do", "In Progress", "Done"]` | Columns of a new "Basic Kanban" board |
| `gitea_custom_project_bug_triage_columns` | `["Needs Triage", "High Priority", "Low Priority", "Closed"]` | Columns of a new "Bug Triage" board |

#### Public files

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_public_src` | `""` | Local directory with own files, copied to `public/assets/` |
| `gitea_custom_public_robots_txt` | `""` | Local file served as `/robots.txt` |
| `gitea_custom_public_enable_sitemap` | `true` | Offer a sitemap |
| `gitea_custom_public_enable_feed` | `true` | Offer RSS and Atom feeds |

#### Ready-made sets for new repositories

Each entry is `{name, src}` with a local file.

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_custom_options_labels` | `[]` | Label sets (YAML files): `[{name, src}]` |
| `gitea_custom_options_gitignores` | `[]` | Ignore files: `[{name, src}]` |
| `gitea_custom_options_licenses` | `[]` | Licences: `[{name, src}]` |
| `gitea_custom_options_readmes` | `[]` | Readme texts: `[{name, src}]` |

#### Example

```yaml
gitea_custom_app_name: ACME Git
gitea_custom_server_landing_page: explore
gitea_custom_branding_logo_svg: files/gitea/logo.svg
gitea_custom_template_banner: Maintenance on Friday at 18:00
gitea_custom_template_nav_links:
  - { name: Registry, url: "https://registry.example.com" }
gitea_custom_options_labels:
  - { name: ACME labels, src: files/gitea/labels.yaml }
```

#### Good to know

- **Names changed.** All customization settings follow the scheme above. A name
  from an earlier version is ignored without a message, so check your variables
  against these tables before you run the role.
- **Links, the notice and the extra style rules** are removed from the server
  when you empty the setting. A page part that you placed by hand is kept until
  you use the setting that writes the same file.
- **Copied files stay.** To remove a logo, theme, own template or ready-made
  set, take it out of the settings, delete it under `gitea_custom_dir` and
  restart Gitea.
- **Own page templates** can break with a new Gitea release. Compare them with
  the templates of that release before you upgrade.
- **The notice and the names of links** are plain text. HTML is shown as text.

#### Install a theme

A theme is a CSS file from the controller, or from an address together with a
checksum. `name` is without the `theme-` prefix. Users choose a theme under
Settings > Appearance.

```yaml
gitea_custom_theme_files:
  - name: acme
    src: files/gitea/theme-acme.css
  - name: acme-dark
    url: https://example.com/theme-acme-dark.css
    checksum: "sha256:<checksum of the file>"
gitea_custom_ui_default_theme: acme
```

### Features

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_mailer_enabled` | `false` | Enable email notifications |
| `gitea_actions_enabled` | `false` | Enable Gitea Actions (CI/CD) |
| `gitea_backup_enabled` | `false` | Enable scheduled backups |
| `gitea_fail2ban_enabled` | `false` | Enable fail2ban integration |
| `gitea_cors_enabled` | `false` | Enable CORS headers |
| `gitea_metrics_enabled` | `false` | Enable Prometheus metrics |
| `gitea_federation_enabled` | `false` | Enable ActivityPub federation |
| `gitea_packages_enabled` | `true` | Enable package registry |
| `gitea_openid_enable_openid_signin` | `false` | Enable OpenID sign-in |
| `gitea_proxy_enabled` | `false` | Enable outbound proxy |
| `gitea_cron_enabled` | `true` | Enable cron jobs |
| `gitea_extra_config` | `{}` | Extra app.ini sections (dict of dicts) |

### Systemd Hardening

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_systemd_hardening_enabled` | `true` | Enable security hardening directives |
| `gitea_systemd_cap_net_bind_service` | `false` | Allow binding to ports < 1024 |
| `gitea_systemd_cgroup_enabled` | `false` | Enable cgroup resource limits |
| `gitea_systemd_cpu_quota` | `80%` | CPU quota |
| `gitea_systemd_memory_max` | `4G` | Memory limit |
| `gitea_systemd_io_weight` | `80` | IO weight |

### Firewall

| Variable | Default | Description |
|----------|---------|-------------|
| `gitea_firewall_enabled` | `true` | Re-enable firewalld on the Gitea host |
| `gitea_allowed_source_ips` | `["127.0.0.1/32"]` | IPv4 CIDRs allowed to reach Gitea and the redirect port |

See [defaults/main.yml](defaults/main.yml) for the complete list of 100+ variables.

## Dependencies

- `role_base` — OS hardening, packages, hostname configuration

## Example Playbooks

### Basic (SQLite3, HTTP)

```yaml
---
- name: Install and Configure Gitea
  hosts: gitea
  become: true
  become_method: sudo
  gather_facts: true
  roles:
    - role: role_base
      tags: base
    - role: role_gitea
      tags: gitea
      vars:
        gitea_version: "1.23.4"
        gitea_server_domain: "git.example.com"
```

### Production with LDAP and Custom Branding

```yaml
---
- name: Install and Configure Gitea
  hosts: gitea
  become: true
  become_method: sudo
  gather_facts: true
  vars_files:
    - vault/gitea.yml
  roles:
    - role: role_base
      tags: base
    - role: role_gitea
      tags: gitea
      vars:
        gitea_version: "1.23.4"
        gitea_custom_app_name: "ACME Git Portal"
        gitea_server_domain: "git.acme.com"
        gitea_server_root_url: "https://git.acme.com/"

        # Database
        gitea_db_type: postgres
        gitea_db_host: "127.0.0.1:5432"
        gitea_db_name: gitea
        gitea_db_user: gitea
        gitea_db_password: "{{ vault_gitea_db_password }}"

        # Admin user
        gitea_admin_user:
          username: gitea_admin
          password: "{{ vault_gitea_admin_password }}"
          email: admin@acme.com

        # LDAP — Active Directory
        gitea_ldap_sources:
          - name: "ACME Active Directory"
            type: ldap
            host: "dc01.acme.com"
            port: 636
            encryption: ldaps
            bind_dn: "CN=Gitea Service,OU=Service Accounts,DC=acme,DC=com"
            bind_password: "{{ vault_gitea_ldap_bind_password }}"
            user_search_base: "DC=acme,DC=com"
            user_filter: "(&(objectCategory=Person)(sAMAccountName=%s)(!(UserAccountControl:1.2.840.113556.1.4.803:=2)))"
            admin_filter: "(memberOf=CN=Gitea Admins,OU=Groups,DC=acme,DC=com)"
            username_attribute: sAMAccountName
            firstname_attribute: givenName
            surname_attribute: sn
            email_attribute: mail
            sync_users: true
            active: true

        # Disable self-registration (LDAP only)
        gitea_service_disable_registration: true
        gitea_service_allow_only_external_registration: true

        # Custom branding
        gitea_custom_branding_logo_svg: "files/gitea/acme-logo.svg"
        gitea_custom_branding_favicon_png: "files/gitea/acme-favicon.png"
        gitea_custom_template_footer: "files/gitea/acme_footer.tmpl"
        gitea_custom_theme_files:
          - name: acme-dark
            url: "https://cdn.acme.com/gitea/acme-dark.css"
            checksum: "sha256:<checksum of the file>"
        gitea_custom_ui_default_theme: "acme-dark"

        # Features
        gitea_mailer_enabled: true
        gitea_mailer_smtp_addr: "smtp.acme.com"
        gitea_mailer_smtp_port: 587
        gitea_mailer_user: "gitea@acme.com"
        gitea_mailer_password: "{{ vault_gitea_mailer_password }}"
        gitea_mailer_from: "Gitea <gitea@acme.com>"
        gitea_backup_enabled: true
        gitea_fail2ban_enabled: true
        gitea_actions_enabled: true
        gitea_metrics_enabled: true
        gitea_cron_enabled: true

        # Systemd hardening with resource limits
        gitea_systemd_cgroup_enabled: true
        gitea_systemd_memory_max: "8G"
        gitea_systemd_cpu_quota: "200%"

        # Webhook and API tuning
        gitea_webhook_deliver_timeout: 30
        gitea_api_max_response_items: 100
```

### OpenLDAP Example

```yaml
gitea_ldap_sources:
  - name: "Corporate OpenLDAP"
    type: ldap
    host: "ldap.example.com"
    port: 389
    encryption: starttls
    bind_dn: "cn=readonly,dc=example,dc=com"
    bind_password: "{{ vault_gitea_ldap_bind_password }}"
    user_search_base: "ou=people,dc=example,dc=com"
    user_filter: "(&(objectClass=posixAccount)(uid=%s)(memberOf=cn=Gitea Users,ou=groups,dc=example,dc=com))"
    admin_filter: "(memberOf=cn=admins,ou=groups,dc=example,dc=com)"
    username_attribute: uid
    firstname_attribute: givenName
    surname_attribute: sn
    email_attribute: mail
    public_ssh_key_attribute: sshPublicKey
    sync_users: true
```

### LDAP Simple (Direct Bind)

```yaml
gitea_ldap_sources:
  - name: "Simple LDAP"
    type: ldap-simple
    host: "ldap.example.com"
    port: 389
    encryption: starttls
    user_dn: "uid=%s,ou=people,dc=example,dc=com"
    user_filter: "(objectClass=posixAccount)"
    user_search_base: "ou=people,dc=example,dc=com"
    username_attribute: uid
    email_attribute: mail
```

## Molecule Testing

```bash
cd roles/role_gitea
molecule test                        # Default scenario (RockyLinux 9)
molecule test -s almalinux-9         # Specific distro
molecule test -s ubuntu-2404         # Ubuntu 24.04
molecule converge                    # Run converge only
molecule verify                      # Run verify only
```

## License

MIT

## Author

gkorkmaz
