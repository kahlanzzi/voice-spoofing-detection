"""Production host, repo side (D70 (2); D71 (2), (3), (5); ADR 0020): docker-compose.prod.yml, the Tailscale serve
config, the GHCR publish job in ci.yml and the release workflow.

Compose's !reset tag is not plain YAML, so the prod file is read with a loader that keeps it as a Reset marker; CI's
e2e job runs `docker compose ... config --quiet` on the real Compose to prove it accepts the file.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from api.config import ENV_VAR

REPO = Path(__file__).resolve().parents[2]
PROD_TEXT = (REPO / "docker-compose.prod.yml").read_text(encoding="utf-8")
BASE = yaml.safe_load((REPO / "docker-compose.yml").read_text(encoding="utf-8"))
SERVE = json.loads((REPO / "deploy" / "tailscale" / "serve.json").read_text(encoding="utf-8"))
CI = yaml.safe_load((REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
RELEASE_TEXT = (REPO / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
RELEASE = yaml.safe_load(RELEASE_TEXT)
FULL_SHA = re.compile(r"[0-9a-f]{40}")


class Reset:
    """Compose's !reset: the value of the base file is dropped (null or an empty sequence)."""

    def __init__(self, value):
        self.value = value


class ComposeLoader(yaml.SafeLoader):
    pass


def _reset(loader: ComposeLoader, node: yaml.Node) -> Reset:
    if isinstance(node, yaml.SequenceNode):
        return Reset(loader.construct_sequence(node))
    if isinstance(node, yaml.MappingNode):
        return Reset(loader.construct_mapping(node))
    return Reset(loader.construct_scalar(node))


ComposeLoader.add_constructor("!reset", _reset)
PROD = yaml.load(PROD_TEXT, Loader=ComposeLoader)  # noqa: S506 - a SafeLoader subclass with one extra tag
SERVICES = PROD["services"]


def triggers(workflow: dict) -> dict:
    """PyYAML reads the key `on` as True (YAML 1.1)."""
    return workflow.get("on", workflow.get(True))


def all_steps(workflow: dict) -> list[dict]:
    return [s for job in workflow["jobs"].values() for s in job.get("steps", [])]


def step(job: dict, name_start: str) -> dict:
    (found,) = [s for s in job["steps"] if s.get("name", "").startswith(name_start)]
    return found


# --- docker-compose.prod.yml -------------------------------------------------------------------------------------


def test_prod_file_is_strict_yaml_with_only_the_reset_tag():
    assert "!reset" in PROD_TEXT
    assert "!override" not in PROD_TEXT
    assert set(SERVICES) == {"api", "web", "ts-vsd"}


def test_api_and_web_run_ghcr_images_instead_of_building():
    for name in ("api", "web"):
        service = SERVICES[name]
        assert isinstance(service["build"], Reset) and service["build"].value in ("", "null")
        image = service["image"]
        assert image.startswith("${VSD_IMAGE_PREFIX:?")
        assert f"}}/vsd-{name}:" in image
        assert re.search(r":\$\{VSD_IMAGE_TAG:\?[^}]+\}$", image), image
        assert "latest" not in image


def test_web_publishes_no_host_port_and_nothing_else_does():
    ports = SERVICES["web"]["ports"]
    assert isinstance(ports, Reset) and ports.value == []
    assert "8001:80" in BASE["services"]["web"]["ports"][0]  # the dev port the reset removes
    assert "ports" not in SERVICES["api"] and "ports" not in SERVICES["ts-vsd"]
    assert "expose" not in SERVICES["ts-vsd"]


def test_api_reads_its_config_from_the_prod_config_volume():
    api = SERVICES["api"]
    config_path = api["environment"][ENV_VAR]
    assert config_path == "/etc/vsd/api.yaml"
    assert api["volumes"] == ["vsd-prod-config:/etc/vsd:ro", "vsd-bundle:/app/bundle/bundle-v2:ro"]
    assert set(api["environment"]) == {ENV_VAR}  # secrets stay in the base file, from .env


def test_no_service_in_the_prod_file_uses_a_bind_mount():
    declared = PROD["volumes"]
    for name, service in SERVICES.items():
        for entry in service.get("volumes", []):
            if isinstance(entry, dict):
                assert entry.get("type") == "volume", (name, entry)
                source = entry["source"]
            else:
                source = entry.split(":", 1)[0]
            assert not source.startswith((".", "/", "~", "$")), (name, entry)
            assert source in declared, (name, entry)


def test_the_merged_prod_stack_has_one_bind_mount_the_db_init_folder():
    """docker-compose.yml + docker-compose.prod.yml: the only bind mount is the read-only db init folder (header of
    the prod file); Compose merges volumes by target, so the prod file's entries replace or add per target."""
    base = yaml.load((REPO / "docker-compose.yml").read_text(encoding="utf-8"), Loader=ComposeLoader)  # noqa: S506
    declared = set(base.get("volumes", {})) | set(PROD["volumes"])
    binds = []
    for name in set(base["services"]) | set(SERVICES):
        merged: dict[str, str] = {}
        for layer in (base["services"].get(name, {}), SERVICES.get(name, {})):
            volumes = layer.get("volumes", [])
            if isinstance(volumes, Reset):
                merged, volumes = {}, volumes.value
            for entry in volumes:
                if isinstance(entry, dict):
                    source, target = entry.get("source", ""), entry["target"]
                    kind = entry.get("type", "volume")
                    read_only = bool(entry.get("read_only"))
                else:
                    source, target, *mode = entry.split(":")
                    kind = "volume" if source in declared else "bind"
                    read_only = mode == ["ro"]
                merged[target] = (kind, source, read_only)
        binds += [(name, source, target, read_only)
                  for target, (kind, source, read_only) in merged.items() if kind == "bind"]
    assert binds == [("db", "./deploy/postgres-init", "/docker-entrypoint-initdb.d", True)]


def test_named_volumes_have_a_fixed_name():
    assert set(PROD["volumes"]) == {"vsd-prod-config", "vsd-ts-state", "vsd-ts-config", "vsd-bundle"}
    for key, volume in PROD["volumes"].items():
        if key == "vsd-bundle":
            assert volume == {"name": "vsd-bundle", "external": True}
        else:
            assert volume == {"name": key}


def test_the_bundle_volume_is_external_read_only_at_the_config_bundle_dir():
    api = SERVICES["api"]
    bundle_dir = yaml.safe_load((REPO / "configs" / "api.yaml").read_text(encoding="utf-8"))["bundle_dir"]
    (mount,) = [v for v in api["volumes"] if v.split(":", 1)[0] == "vsd-bundle"]
    source, target, mode = mount.split(":")
    assert (source, target, mode) == ("vsd-bundle", bundle_dir, "ro")
    assert PROD["volumes"]["vsd-bundle"]["external"] is True
    assert "bundle" not in str(api["environment"])


def test_sidecar_is_pinned_userspace_tagged_and_restarts():
    ts = SERVICES["ts-vsd"]
    assert re.fullmatch(r"tailscale/tailscale:v\d+\.\d+\.\d+@sha256:[0-9a-f]{64}", ts["image"])
    env = ts["environment"]
    assert env["TS_AUTHKEY"] == "${TS_AUTHKEY:-}"  # empty unless given in the shell for the first start
    assert re.fullmatch(r"\$\{VSD_TS_HOSTNAME:\?[^}]+\}", env["TS_HOSTNAME"])
    assert env["TS_STATE_DIR"] == "/var/lib/tailscale"
    assert env["TS_SERVE_CONFIG"] == "/config/serve.json"
    assert env["TS_EXTRA_ARGS"] == "--advertise-tags=tag:vsd"
    assert env["TS_USERSPACE"] == "true"
    assert ts["volumes"] == ["vsd-ts-state:/var/lib/tailscale", "vsd-ts-config:/config:ro"]
    assert ts["depends_on"] == ["web"]
    assert ts["restart"] == "unless-stopped"
    assert "no-new-privileges:true" in ts["security_opt"]
    assert "cap_add" not in ts and "devices" not in ts and "privileged" not in ts


def test_d71_5_restart_on_db_api_and_web_is_kept_from_the_base():
    for name in ("db", "api", "web"):
        assert BASE["services"][name]["restart"] == "unless-stopped"
        assert "restart" not in SERVICES.get(name, {})


def test_no_tailnet_name_and_no_auth_key_in_the_repo_files():
    env_example = (REPO / ".env.example").read_text(encoding="utf-8")
    for text in (PROD_TEXT, json.dumps(SERVE), env_example, RELEASE_TEXT):
        assert not re.search(r"[a-z0-9-]+\.ts\.net", text)
        assert "tskey-" not in text
    names = set(re.findall(r"^([A-Z0-9_]+)=", env_example, flags=re.M))
    assert {"VSD_IMAGE_PREFIX", "VSD_IMAGE_TAG", "VSD_TS_HOSTNAME"} <= names
    assert "TS_AUTHKEY" not in names  # never stored in a file
    for name in ("VSD_IMAGE_PREFIX", "VSD_IMAGE_TAG", "VSD_TS_HOSTNAME"):
        assert re.search(rf"^{name}=$", env_example, flags=re.M)  # name only, no value


# --- deploy/tailscale/serve.json -------------------------------------------------------------------------------


def test_serve_config_funnels_443_to_web():
    host = "${TS_CERT_DOMAIN}:443"
    assert SERVE["TCP"] == {"443": {"HTTPS": True}}
    assert SERVE["Web"] == {host: {"Handlers": {"/": {"Proxy": "http://web:80"}}}}
    assert SERVE["AllowFunnel"] == {host: True}


# --- workflows ---------------------------------------------------------------------------------------------------


def test_ci_token_is_read_only_by_default():
    assert CI["permissions"] == {"contents": "read"}


def test_publish_runs_only_on_push_to_main_after_every_check():
    publish = CI["jobs"]["publish"]
    assert publish["if"] == "github.event_name == 'push' && github.ref == 'refs/heads/main'"
    assert set(publish["needs"]) == {"checks", "web", "e2e"}
    assert publish["permissions"] == {"contents": "read", "packages": "write"}


def test_publish_pushes_both_images_tagged_with_the_full_sha_only():
    publish = CI["jobs"]["publish"]
    builds = [s for s in publish["steps"] if s.get("uses", "").startswith("docker/build-push-action@")]
    assert {b["with"]["file"] for b in builds} == {"deploy/api.Dockerfile", "deploy/web.Dockerfile"}
    for build in builds:
        name = "vsd-api" if "api" in build["with"]["file"] else "vsd-web"
        assert build["with"]["context"] == "."
        assert build["with"]["push"] is True
        assert build["with"]["tags"] == f"${{{{ steps.names.outputs.prefix }}}}/{name}:${{{{ github.sha }}}}"
        assert "provenance" not in build["with"]
        # the source label links the package to the repository, so GITHUB_TOKEN can retag it in release.yml
        assert build["with"]["labels"] == "org.opencontainers.image.source=https://github.com/${{ github.repository }}"
    prefix = step(publish, "Image prefix")
    assert prefix["run"].strip() == 'echo "prefix=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}" >> "$GITHUB_OUTPUT"'
    login = step(publish, "Log in to GHCR")["with"]
    assert login == {"registry": "ghcr.io", "username": "${{ github.actor }}",
                     "password": "${{ secrets.GITHUB_TOKEN }}"}


def test_publish_checkout_is_sha_pinned_and_keeps_no_token():
    checkout = step(CI["jobs"]["publish"], "Check out code")
    action, ref = checkout["uses"].split("@", 1)
    assert action == "actions/checkout"
    assert FULL_SHA.fullmatch(ref), checkout["uses"]
    assert checkout["with"]["persist-credentials"] is False


def test_e2e_checks_that_compose_accepts_the_prod_override_before_the_stack_starts():
    e2e = CI["jobs"]["e2e"]
    names = [s.get("name", "") for s in e2e["steps"]]
    check = step(e2e, "Check the production override")
    assert check["run"] == "docker compose -f docker-compose.yml -f docker-compose.prod.yml config --quiet"
    assert check["env"] == {"VSD_IMAGE_PREFIX": "ghcr.io/example", "VSD_IMAGE_TAG": "0000000",
                            "VSD_TS_HOSTNAME": "ci-dummy"}
    assert names.index("Make a per-run sign-in key and database passwords") < names.index(check["name"])
    assert names.index(check["name"]) < names.index("Start the stack")


def test_release_runs_only_on_version_tags_one_at_a_time():
    assert triggers(RELEASE) == {"push": {"tags": ["v*.*.*"]}}
    assert RELEASE["permissions"] == {"contents": "read"}
    assert RELEASE["concurrency"] == {"group": "release", "cancel-in-progress": False}


def test_release_verify_checks_tag_main_and_both_images():
    verify = RELEASE["jobs"]["verify"]
    assert verify["permissions"] == {"contents": "read", "packages": "read"}
    assert step(verify, "Check out code")["with"]["fetch-depth"] == 0
    assert r"^v[0-9]+\.[0-9]+\.[0-9]+$" in step(verify, "Tag is vX.Y.Z")["run"]
    commit = step(verify, "Tagged commit is on main")["run"]
    assert 'git merge-base --is-ancestor "$sha" origin/main' in commit
    images = step(verify, "Both images exist")["run"]
    assert "docker buildx imagetools inspect" in images and "vsd-api vsd-web" in images


def test_release_promote_is_gated_by_production_and_only_retags():
    promote = RELEASE["jobs"]["promote"]
    assert promote["needs"] == "verify"
    assert promote["environment"] == "production"
    assert promote["permissions"] == {"contents": "read", "packages": "write"}
    retag = step(promote, "Add the release tag")["run"]
    assert "docker buildx imagetools create" in retag
    summary = step(promote, "Summary")["run"]
    assert "Host deploy is manual until the tag:vsd-host SSH path is verified" in summary
    assert "GITHUB_STEP_SUMMARY" in summary


def test_release_has_no_deploy_ssh_or_build_step():
    for s in all_steps(RELEASE):
        uses = s.get("uses", "")
        assert not uses.startswith(("docker/build-push-action", "tailscale/")), uses
        run = s.get("run", "")
        assert not re.search(r"(^|\s)(ssh|scp|docker build|docker compose)\s", run), run


def test_no_expression_inside_a_shell_script():
    for workflow in (RELEASE, {"jobs": {"publish": CI["jobs"]["publish"]}}):
        for s in all_steps(workflow):
            assert "${{" not in s.get("run", ""), s.get("name")


def test_every_docker_action_is_pinned_to_a_full_commit_sha():
    uses = [s["uses"] for wf in (CI, RELEASE) for s in all_steps(wf) if s.get("uses", "").startswith("docker/")]
    assert {u.split("@")[0] for u in uses} == {"docker/login-action", "docker/setup-buildx-action",
                                                "docker/build-push-action"}
    for u in uses:
        assert FULL_SHA.fullmatch(u.split("@", 1)[1]), u
    # one pin per action across both workflows
    pins = {}
    for u in uses:
        action, ref = u.split("@", 1)
        assert pins.setdefault(action, ref) == ref, u
