import re
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


class VaultwardenConfigTests(unittest.TestCase):
    def test_required_files_exist(self):
        required_paths = [
            "docker-compose.yml",
            ".env.example",
            ".gitignore",
            "README.md",
            "data/.gitkeep",
            "backups/.gitkeep",
            "rclone/.gitkeep",
            "rclone/rclone.conf.example",
        ]
        for rel in required_paths:
            self.assertTrue((REPO_ROOT / rel).exists(), f"Missing required file: {rel}")

    def test_docker_compose_structure_and_ds718_limits(self):
        compose_text = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        compose = yaml.safe_load(compose_text)
        services = compose["services"]

        self.assertIn("vaultwarden", services)
        self.assertIn("backup", services)

        vw = services["vaultwarden"]
        self.assertEqual(vw["image"], "${VAULTWARDEN_IMAGE:-ghcr.io/dani-garcia/vaultwarden:latest}")
        self.assertEqual(vw["container_name"], "vaultwarden")
        self.assertEqual(vw["mem_limit"], "256m")
        self.assertEqual(vw["memswap_limit"], "384m")
        self.assertEqual(vw["logging"]["driver"], "json-file")
        self.assertIn("./data:/data", vw["volumes"])
        self.assertIn("${VAULTWARDEN_BIND_IP:-127.0.0.1}:${VAULTWARDEN_PORT:-8200}:80", vw["ports"])
        self.assertIn("SIGNUPS_ALLOWED=${SIGNUPS_ALLOWED:-false}", vw["environment"])
        self.assertIn("INVITATIONS_ALLOWED=${INVITATIONS_ALLOWED:-false}", vw["environment"])
        self.assertIn("no-new-privileges:true", vw.get("security_opt", []))
        self.assertEqual(vw["healthcheck"]["test"], ["CMD", "/healthcheck.sh"])

        bk = services["backup"]
        self.assertEqual(bk["image"], "${BACKUP_IMAGE:-ghcr.io/ttionya/vaultwarden-backup:latest}")
        self.assertEqual(bk["container_name"], "vaultwarden-backup")
        self.assertIn("no-new-privileges:true", bk.get("security_opt", []))
        self.assertEqual(bk["mem_limit"], "384m")
        self.assertEqual(bk["memswap_limit"], "512m")
        self.assertEqual(bk["logging"]["driver"], "json-file")
        self.assertEqual(bk["depends_on"]["vaultwarden"]["condition"], "service_healthy")
        self.assertIn("host.docker.internal:host-gateway", bk["extra_hosts"])
        self.assertIn("./data:/bitwarden/data", bk["volumes"])
        self.assertIn("./backups:/backups", bk["volumes"])
        self.assertIn("./rclone:/config/rclone", bk["volumes"])

    def test_github_actions_pinned_to_sha(self):
        ci_text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        uses_entries = re.findall(r"uses:\s*(\S+)", ci_text)
        self.assertGreater(len(uses_entries), 0)
        for entry in uses_entries:
            self.assertRegex(entry, r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")

    def test_compose_env_variables_documented_in_env_example(self):
        compose_text = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        env_text = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")

        compose_vars = set(re.findall(r"\$\{([A-Z0-9_]+):[-?]", compose_text))
        env_vars = set(re.findall(r"^#?\s*([A-Z0-9_]+)=", env_text, re.MULTILINE))
        self.assertEqual(
            compose_vars - env_vars,
            set(),
            f"Missing vars in .env.example: {compose_vars - env_vars}",
        )

    def test_gitignore_protects_secrets_and_runtime_data(self):
        ignore_lines = {
            line.strip()
            for line in (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        for pattern in [
            ".env",
            "data/*",
            "!data/.gitkeep",
            "backups/*",
            "!backups/.gitkeep",
            "rclone/*",
            "!rclone/.gitkeep",
            "!rclone/rclone.conf.example",
        ]:
            self.assertIn(pattern, ignore_lines)

    def test_rclone_example_has_local_remote(self):
        rclone_text = (REPO_ROOT / "rclone" / "rclone.conf.example").read_text(encoding="utf-8")
        self.assertIn("[BitwardenBackup]", rclone_text)
        self.assertIn("type = local", rclone_text)

    def test_readme_uses_vaultwarden_repo_url(self):
        readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://github.com/Johntsai0320/vaultwarden.git", readme_text)
        self.assertNotIn("vaultwarden-backup-.git", readme_text)


if __name__ == "__main__":
    unittest.main()
