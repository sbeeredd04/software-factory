"""Secret file names kept out of checkpoints and remote lands (secret_paths)."""

from __future__ import annotations

import pytest

from factory_cli import secret_paths


@pytest.mark.parametrize("name", [".env", ".envrc", "config/prod.env", "deploy/app.env", "keys/server.pem", "a.key",
                                  "id_ed25519", ".aws/credentials", "credentials.json", ".git-credentials", ".pypirc",
                                  "service-account.json", "secrets.yaml", "secrets.yml", ".netrc"])
def test_a_secret_name_is_caught(name):
    assert secret_paths.is_secret(name)


@pytest.mark.parametrize("name", [".env.example", ".env.sample", ".env.template", "id_rsa.pub", "README.md",
                                  "src/environment.py"])
def test_an_ordinary_name_is_not(name):
    assert not secret_paths.is_secret(name)
