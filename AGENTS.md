# AGENTS.md — Vaultwarden + Vaultwarden-Backup（Synology DS718+）

## 1. 專案範圍與目錄邊界
- **專案類型**：Synology DS718+（2GB RAM、純 HDD）Docker Compose 私人密碼庫與加密熱備份堆疊（含自動化設定回歸測試 `tests/test_configs.py`，預設監聽 `127.0.0.1:8200`）
- **核心檔案與單一真相來源（SSOT）**：
  - `docker-compose.yml`：`vaultwarden` 與 `backup` 雙容器定義、記憶體上限、健康檢查與掛載點
  - `.env.example`：所有環境變數範本與預設值說明（與 `docker-compose.yml` 的 `${VAR:-...}` / `${VAR:?...}` 必須保持對齊）
  - `rclone/rclone.conf.example`：Rclone 本機與 Google Drive 遠端設定範本
  - `tests/test_configs.py`：設定檔結構、DS718+ 資源上限、40-char Action SHA、`.gitignore` 與 README 網址一致性回歸測試
- **嚴禁提交檔案**：`.env`（排除 `.env.example` / `.env.sample` / `.env.template`）、`rclone/rclone.conf` 及 `rclone/*`（僅保留 `.gitkeep` 與 `rclone.conf.example`）、`data/*`（僅保留 `data/.gitkeep`）、`backups/*`（僅保留 `backups/.gitkeep`）、`*.pem`、`*.key`、`*.db`／`*.sqlite\d*`（含 `-shm`／`-wal`／`-journal`）、`cookies.txt`、`allcookie.txt`

## 2. 架構與安全不變量
- `vaultwarden` 預設綁定 `127.0.0.1:8200`，維持 `SIGNUPS_ALLOWED=false`、`INVITATIONS_ALLOWED=false`、`no-new-privileges:true`、`mem_limit: 256m`、`memswap_limit: 384m`。
- `backup` 維持 `mem_limit: 384m`、`memswap_limit: 512m`、`no-new-privileges:true`、依賴 `vaultwarden` `service_healthy`，且 `ZIP_PASSWORD` 強制 fail-closed。
- `.github/workflows/ci.yml` 內所有 `uses:` Action 必須鎖定 40-char 小寫 SHA（`tests/test_configs.py` 會強制驗證）。
- 任何服務結構、環境變數或測試規則異動，須同步更新 [docs/feature-map/nas-ops.md](docs/feature-map/nas-ops.md)。

## 3. 跨平台一鍵驗收指令
- **敏感檔檢查（零憑證入庫）**：
  ```bash
  python3 - <<'PY'
  import os, re, subprocess, sys
  raw = subprocess.check_output(["git", "ls-files", "-z"]).decode("utf-8", errors="surrogateescape")
  files = [f for f in raw.split("\0") if f]
  allow_env_re = re.compile(r"(^|/)\.env\.(example|sample|template)$")
  deny_env_re = re.compile(r"(^|/)\.env(\.|$)")
  deny_ext_re = re.compile(r"\.(pem|key|db|sqlite\d*)(-(shm|wal|journal))?$")
  allowed_runtime = {"data/.gitkeep", "backups/.gitkeep", "rclone/.gitkeep", "rclone/rclone.conf.example"}
  bad = [f for f in files if (fn := f.replace("\\", "/").lower()) and ((deny_env_re.search(fn) and not allow_env_re.search(fn)) or os.path.basename(fn) in {"cookies.txt", "allcookie.txt", "rclone.conf"} or deny_ext_re.search(fn) or (fn.startswith(("data/", "backups/", "rclone/")) and fn not in allowed_runtime))]
  sys.exit(f"Sensitive files: {sorted(bad)}") if bad else print("OK: 0 sensitive files")
  PY
  ```
- **語法與設定單元測試**（與 `.github/workflows/ci.yml` 相同）：
  `python3 -m compileall -q tests && python3 -m unittest discover -s tests -v`
- **Docker Compose 語法驗證**（若本機已安裝 Docker Compose）：
  `ZIP_PASSWORD=dummy docker compose config --quiet`

## 4. 已知踩坑與回歸清單
- `ADMIN_TOKEN` 與 `ZIP_PASSWORD` 若含 `$`（如 Argon2id 雜湊），`.env` 內必須以單引號包覆。
- `README.md` 須使用 `https://github.com/Johntsai0320/vaultwarden.git`，不得出現舊 Repo 網址 `vaultwarden-backup-.git`（已由 `test_readme_uses_vaultwarden_repo_url` 守衛）。

## 5. 人機權責邊界
- **Agent 可自主執行**：維護 Compose／範本／測試／CI／文件，執行敏感檔檢查與 `unittest`，於 feature 分支 commit 並追綠 CI、產出 30 秒證據卡。
- **必須由老闆決策**：合併 PR 至 `main`、管理 NAS 實機 `.env` 與 `rclone/rclone.conf`、Google Drive OAuth 授權與生產部署／還原。
