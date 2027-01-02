# NAS 維運 Feature Map — Vaultwarden + Vaultwarden-Backup

本文件以維運者視角定義本堆疊之關鍵服務行為、不變量與 `tests/test_configs.py` 自動驗收判準。

## 1. 核心服務與不變量對照

| 服務 / 檢核項 | 檔案 / 欄位（SSOT） | 預期行為與安全不變量 | 對應驗證方式 |
| --- | --- | --- | --- |
| Vaultwarden 主服務 | `docker-compose.yml` → `services.vaultwarden` | 預設 `127.0.0.1:8200:80`、`mem_limit: 256m`、`memswap_limit: 384m`、`no-new-privileges:true`、`/healthcheck.sh`、`SIGNUPS_ALLOWED=false`、`INVITATIONS_ALLOWED=false` | `test_docker_compose_structure_and_ds718_limits` |
| Backup Sidecar | `docker-compose.yml` → `services.backup` | `mem_limit: 384m`、`memswap_limit: 512m`、`no-new-privileges:true`、依賴 `vaultwarden` `service_healthy`、`host.docker.internal:host-gateway` | `test_docker_compose_structure_and_ds718_limits` |
| 變數文件一致性 | `docker-compose.yml` ↔ `.env.example` | 所有 `${VAR:-...}` / `${VAR:?...}` 均須於 `.env.example` 記錄 | `test_compose_env_variables_documented_in_env_example` |
| Action SHA 鎖定 | `.github/workflows/ci.yml` | 全部 `uses:` Action 必須為 40-char 小寫 commit SHA | `test_github_actions_pinned_to_sha` |
| 敏感檔與執行期隔離 | `.gitignore` + `rclone/rclone.conf.example` | `.env`、`rclone/rclone.conf`、`rclone/*`（非範本）、`data/*`、`backups/*`（非 `.gitkeep`）、`*.pem`、`*.key`、SQLite 檔絕不入庫 | `test_gitignore_protects_secrets_and_runtime_data` + CI `Check for sensitive files` |
| Repo 網址正確性 | `README.md` | 指向 `Johntsai0320/vaultwarden.git` | `test_readme_uses_vaultwarden_repo_url` |

## 2. 端口規劃

- `8200`（預設 `127.0.0.1`）：`vaultwarden`（避開 `novel:3000`、`uptime-kuma:3001`、`homepage:3010`、`LibreTV:8080`、`nginx:8088/8443`）

## 3. 完成判準（Definition of Done）

- `Check for sensitive files` 通過（0 個敏感檔被 Git 追蹤）。
- `python -m compileall -q tests` 與 `python -m unittest discover -s tests -v` 全數通過。
- GitHub Actions `verify` 綠燈且所有 Action 鎖定 40-char SHA。
