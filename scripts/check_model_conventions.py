#!/usr/bin/env python3
"""
Check that every model in this repository follows the shared layout conventions.

The conventions are documented in the "Adding or updating a model" section of the
root README.md. Each rule has an ID (MC001, MC002, ...) so a failure can be traced
back to the README.

A "model" is any top-level directory tracked by git that is not listed in
NON_MODEL_DIRS. Only files tracked by git are considered, so local run output and
untracked scratch directories do not affect the result (falls back to the
filesystem when not run inside a git checkout).

Usage:
    python scripts/check_model_conventions.py [--root PATH] [--model NAME ...]
                                              [--warnings-as-errors]

Exit status is 1 if any error is found (or any warning, with --warnings-as-errors).
When run under GitHub Actions, findings are also emitted as workflow annotations.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: pip install pyyaml")


# Top-level directories that are not models
NON_MODEL_DIRS = {"docs", "scripts", "tests"}

# Known, accepted deviations from the conventions: {(model, rule_id): reason}.
# Prefer fixing the model over adding an entry here. Remove entries once fixed;
# an entry that no longer matches any finding is reported as a warning.
KNOWN_EXCEPTIONS = {
    ("PiCyber", "MC003"): "no model_settings.json written yet for the cyber model",
    ("PiWindPreAnalysis", "MC007"): (
        "tests/test_1 location file is not committed; the test is skipped "
        "(needs an external geocoding API)"
    ),
    ("UKWind", "MC007"): (
        "tests/test_1/location_full.parquet is too large to commit; "
        "downloaded by get_large_data.sh"
    ),
}

REQUIRED_MODEL_FILES = [
    ".env",
    "docker-compose.yml",
    "docker/oasislmf.json",
    "docker/worker-container.yml",
]
REQUIRED_MODEL_DIRS = ["keys_data", "model_data"]
MODEL_SETTINGS = "meta_data/model_settings.json"
MODEL_SETTINGS_KEYS = ["model_settings", "lookup_settings"]

PLATFORM_COMPOSE = "../tests/compose/docker-compose.platform.yml"
WORKER_COMPOSE = "docker/worker-container.yml"
VOLUME_ROOT = "${OASIS_MODELS_ROOT:-../..}/"
CONTAINER_MODEL_ROOT = "/home/worker/model"

TEST_DIR_RE = re.compile(r"^test_\d+$")
JUNK_RE = re.compile(r"(^|/)(\.DS_Store|Thumbs\.db|__pycache__/.*|.*\.py[co])$")

# oasislmf.json keys whose (string) values are paths relative to the config file
PATH_KEY_RE = re.compile(r"(_csv|_json|_dir|_path|_module|_file)$")


@dataclass
class Finding:
    level: str  # "error" | "warning"
    rule: str
    model: str
    path: str
    message: str


class Checker:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.findings: list[Finding] = []
        self.tracked = self._tracked_files()
        self.tracked_dirs = {str(PurePosixPath(f).parent) for f in self.tracked}
        # every ancestor directory of a tracked file
        for f in list(self.tracked):
            for p in PurePosixPath(f).parents:
                self.tracked_dirs.add(str(p))

    # ------------------------------------------------------------------ helpers

    def _tracked_files(self) -> set[str]:
        try:
            out = subprocess.run(
                ["git", "ls-files", "-z"], cwd=self.root, check=True,
                capture_output=True, text=True,
            ).stdout
            return {f for f in out.split("\0") if f}
        except (subprocess.CalledProcessError, FileNotFoundError):
            return {
                str(p.relative_to(self.root).as_posix())
                for p in self.root.rglob("*")
                if p.is_file() and ".git" not in p.parts
            }

    def is_file(self, rel: str) -> bool:
        return rel in self.tracked

    def is_dir(self, rel: str) -> bool:
        return rel in self.tracked_dirs

    def exists(self, rel: str) -> bool:
        return self.is_file(rel) or self.is_dir(rel)

    def report(self, level, rule, model, path, message):
        if level == "error" and (model, rule) in KNOWN_EXCEPTIONS:
            self._used_exceptions.add((model, rule))
            level = "warning"
            message += f" [known exception: {KNOWN_EXCEPTIONS[(model, rule)]}]"
        self.findings.append(Finding(level, rule, model, path, message))

    def error(self, *a):
        self.report("error", *a)

    def warn(self, *a):
        self.report("warning", *a)

    def load_json(self, rule, model, rel):
        try:
            with open(self.root / rel) as fh:
                return json.load(fh)
        except (OSError, json.JSONDecodeError) as e:
            self.error(rule, model, rel, f"invalid JSON: {e}")
            return None

    def load_yaml(self, rule, model, rel):
        try:
            with open(self.root / rel) as fh:
                return yaml.safe_load(fh)
        except (OSError, yaml.YAMLError) as e:
            self.error(rule, model, rel, f"invalid YAML: {e}")
            return None

    # ------------------------------------------------------------------- models

    def models(self) -> list[str]:
        tops = {f.split("/", 1)[0] for f in self.tracked if "/" in f}
        return sorted(
            d for d in tops
            if not d.startswith(".") and d not in NON_MODEL_DIRS
        )

    def run(self, only=None):
        self._used_exceptions = set()
        models = self.models()
        if only:
            unknown = set(only) - set(models)
            if unknown:
                sys.exit(f"unknown model(s): {', '.join(sorted(unknown))}")
            models = [m for m in models if m in only]

        readme = self.root / "README.md"
        root_readme = readme.read_text() if readme.is_file() else ""

        for model in models:
            self.check_model(model, root_readme)

        if not only:
            for key, reason in KNOWN_EXCEPTIONS.items():
                if key not in self._used_exceptions:
                    self.warn("MC000", key[0], "scripts/check_model_conventions.py",
                              f"stale KNOWN_EXCEPTIONS entry for {key[1]} "
                              f"(no longer needed, remove it): {reason}")
        return models

    def check_model(self, m, root_readme):
        # MC001 README.md (exact name)
        if not self.is_file(f"{m}/README.md"):
            alt = [f for f in self.tracked
                   if f.lower() == f"{m}/readme.md".lower()]
            hint = f" (found {alt[0]}, rename to README.md)" if alt else ""
            self.error("MC001", m, f"{m}/README.md", "missing README.md" + hint)

        # MC002 required files
        for f in REQUIRED_MODEL_FILES:
            if not self.is_file(f"{m}/{f}"):
                self.error("MC002", m, f"{m}/{f}", f"missing required file {f}")

        # MC003 model settings
        ms = f"{m}/{MODEL_SETTINGS}"
        if not self.is_file(ms):
            alt = [f for f in self.tracked
                   if f.startswith(f"{m}/") and f.endswith("/model_settings.json")]
            hint = f" (found {alt[0]})" if alt else ""
            self.error("MC003", m, ms, f"missing {MODEL_SETTINGS}{hint}")
        else:
            data = self.load_json("MC003", m, ms)
            if isinstance(data, dict):
                for k in MODEL_SETTINGS_KEYS:
                    if k not in data:
                        self.error("MC003", m, ms, f"missing top-level key '{k}'")

        # MC004 data dirs
        for d in REQUIRED_MODEL_DIRS:
            if not self.is_dir(f"{m}/{d}"):
                self.error("MC004", m, f"{m}/{d}",
                           f"missing {d}/ directory (it must contain at least one tracked file)")

        self.check_tests(m)
        self.check_compose(m)
        self.check_docker_config(m)

        # MC011 listed in root README
        if f"`{m}`" not in root_readme:
            self.error("MC011", m, "README.md",
                       f"model is not described in the root README.md "
                       f"(add a '## <Title> (`{m}`)' section)")

        # MC012 junk files
        for f in sorted(self.tracked):
            if f.startswith(f"{m}/") and JUNK_RE.search(f):
                self.error("MC012", m, f, "OS/editor/build artefact committed; remove it")

        # MC014 every tracked JSON file parses
        for f in sorted(self.tracked):
            if f.startswith(f"{m}/") and f.endswith(".json"):
                self.load_json("MC014", m, f)

    # -------------------------------------------------------------------- tests

    def check_tests(self, m):
        tests = f"{m}/tests"
        if not self.is_dir(tests):
            self.error("MC005", m, tests, "missing tests/ directory")
            return

        subdirs = sorted({
            f[len(tests) + 1:].split("/", 1)[0]
            for f in self.tracked
            if f.startswith(tests + "/") and "/" in f[len(tests) + 1:]
        })
        test_dirs = [d for d in subdirs if TEST_DIR_RE.match(d)]
        for d in subdirs:
            if not TEST_DIR_RE.match(d):
                self.error("MC005", m, f"{tests}/{d}",
                           "directories under tests/ must be named test_<N>")
        if not test_dirs:
            self.error("MC005", m, tests, "no test cases (tests/test_<N>/) found")

        for t in test_dirs:
            tdir = f"{tests}/{t}"
            for f in ("oasislmf.json", "analysis_settings.json"):
                if not self.is_file(f"{tdir}/{f}"):
                    self.error("MC006", m, f"{tdir}/{f}", f"test case missing {f}")

            cfg_path = f"{tdir}/oasislmf.json"
            if self.is_file(cfg_path):
                cfg = self.load_json("MC006", m, cfg_path)
                if isinstance(cfg, dict):
                    self.check_test_paths(m, tdir, cfg_path, cfg)

            if not self.is_dir(f"{tdir}/expected_results/output"):
                self.warn("MC013", m, tdir,
                          "no expected_results/output/; results of this test are not checked")

    def check_test_paths(self, m, tdir, cfg_path, cfg):
        for key, val in cfg.items():
            if not (isinstance(val, str) and PATH_KEY_RE.search(key)):
                continue
            if "://" in val or val.startswith("/"):
                continue
            target = os.path.normpath(f"{tdir}/{val}")
            if target.startswith(".."):
                self.error("MC007", m, cfg_path, f"'{key}' points outside the repository: {val}")
            elif not self.exists(target):
                self.error("MC007", m, cfg_path, f"'{key}' path does not exist: {val}")
            elif not (target == m or target.startswith(m + "/")):
                self.warn("MC007", m, cfg_path,
                          f"'{key}' points into another model: {val}")

    # ------------------------------------------------------------------- docker

    def check_compose(self, m):
        self.mounts = {}
        path = f"{m}/docker-compose.yml"
        if self.is_file(path):
            data = self.load_yaml("MC008", m, path) or {}
            includes = []
            for inc in data.get("include", []) or []:
                if isinstance(inc, str):
                    includes.append(inc)
                elif isinstance(inc, dict):
                    p = inc.get("path", [])
                    includes.extend([p] if isinstance(p, str) else p)
            if includes[:2] != [PLATFORM_COMPOSE, WORKER_COMPOSE]:
                self.error("MC008", m, path,
                           f"must include [{PLATFORM_COMPOSE}, {WORKER_COMPOSE}] "
                           f"(in that order), found {includes}")

        path = f"{m}/{WORKER_COMPOSE}"
        if not self.is_file(path):
            return
        data = self.load_yaml("MC009", m, path) or {}
        services = data.get("services") or {}
        expected = f"worker-{m.lower()}"
        if list(services) != [expected]:
            self.error("MC009", m, path,
                       f"must define exactly one service named '{expected}', found {list(services)}")
        svc = services.get(expected) or (next(iter(services.values()), {}) or {})

        ext = svc.get("extends") or {}
        if ext.get("file") != "docker-compose.platform.yml" or ext.get("service") != "worker":
            self.error("MC009", m, path,
                       "service must extend 'worker' from docker-compose.platform.yml")

        env = svc.get("environment") or {}
        if isinstance(env, list):
            env = dict(e.split("=", 1) for e in env if "=" in e)
        if env.get("OASIS_MODEL_ID") != m:
            self.error("MC009", m, path,
                       f"OASIS_MODEL_ID must be '{m}', found {env.get('OASIS_MODEL_ID')!r}")
        settings_file = env.get("OASIS_MODEL_SETTINGS_FILE")
        want_settings = f"{CONTAINER_MODEL_ROOT}/{MODEL_SETTINGS}"
        if settings_file is None:
            if self.is_file(f"{m}/{MODEL_SETTINGS}"):
                self.error("MC009", m, path, f"OASIS_MODEL_SETTINGS_FILE must be set to {want_settings}")
        elif settings_file != want_settings:
            self.error("MC009", m, path,
                       f"OASIS_MODEL_SETTINGS_FILE must be {want_settings}, found {settings_file}")

        # volumes: container path -> host path (relative to the repo root)
        for vol in svc.get("volumes") or []:
            if not isinstance(vol, str):
                continue
            parts = vol.split(":")
            # ${OASIS_MODELS_ROOT:-../..} contains a ':'; rejoin it
            if vol.startswith("${") and len(parts) >= 3:
                parts = [parts[0] + ":" + parts[1]] + parts[2:]
            host, container = parts[0], parts[1] if len(parts) > 1 else ""
            if not host.startswith(VOLUME_ROOT):
                self.error("MC009", m, path,
                           f"volume host path must start with {VOLUME_ROOT}: {host}")
                continue
            rel = host[len(VOLUME_ROOT):]
            if not self.exists(rel):
                self.error("MC009", m, path, f"volume host path does not exist: {rel}")
            if rel.startswith(m + "/"):
                want = f"{CONTAINER_MODEL_ROOT}/{rel[len(m) + 1:]}"
                if rel == f"{m}/docker/oasislmf.json":
                    want = f"{CONTAINER_MODEL_ROOT}/oasislmf.json"
                if container != want:
                    self.error("MC009", m, path,
                               f"{rel} must be mounted at {want}, found {container}")
            self.mounts[container] = rel

        if f"{CONTAINER_MODEL_ROOT}/oasislmf.json" not in self.mounts:
            self.error("MC009", m, path,
                       f"docker/oasislmf.json must be mounted at {CONTAINER_MODEL_ROOT}/oasislmf.json")

    def check_docker_config(self, m):
        path = f"{m}/docker/oasislmf.json"
        if not self.is_file(path):
            return
        cfg = self.load_json("MC010", m, path)
        if not isinstance(cfg, dict):
            return
        if "model_data_dir" not in cfg:
            self.error("MC010", m, path, "missing 'model_data_dir'")
        mounts = self.mounts
        for key, val in cfg.items():
            if not (isinstance(val, str) and PATH_KEY_RE.search(key)):
                continue
            if not val.startswith("/"):
                continue
            if not val.startswith(CONTAINER_MODEL_ROOT + "/"):
                self.error("MC010", m, path,
                           f"'{key}' must be under {CONTAINER_MODEL_ROOT}/: {val}")
                continue
            # find the volume that provides this path and check the file exists on the host
            match = max((c for c in mounts if val == c or val.startswith(c.rstrip("/") + "/")),
                        key=len, default=None)
            if match is None:
                self.error("MC010", m, path,
                           f"'{key}' ({val}) is not provided by any volume in {WORKER_COMPOSE}")
                continue
            host = os.path.normpath(mounts[match] + val[len(match):])
            if not self.exists(host):
                self.error("MC010", m, path, f"'{key}' resolves to {host}, which does not exist")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=Path(__file__).resolve().parent.parent, type=Path)
    ap.add_argument("--model", action="append", help="only check this model (repeatable)")
    ap.add_argument("--warnings-as-errors", action="store_true")
    args = ap.parse_args()

    checker = Checker(args.root)
    models = checker.run(args.model)
    gha = os.environ.get("GITHUB_ACTIONS") == "true"

    by_model = {}
    for f in checker.findings:
        by_model.setdefault(f.model, []).append(f)

    for model in sorted(by_model):
        print(f"\n{model}")
        for f in sorted(by_model[model], key=lambda f: (f.level != "error", f.rule, f.path)):
            print(f"  {f.level.upper():7} {f.rule}  {f.path}: {f.message}")
            if gha:
                print(f"::{f.level} file={f.path},title={f.rule} {f.model}::{f.message}")

    errors = sum(f.level == "error" for f in checker.findings)
    warnings = sum(f.level == "warning" for f in checker.findings)
    print(f"\nChecked {len(models)} models: {errors} error(s), {warnings} warning(s)")
    if errors or (args.warnings_as_errors and warnings):
        sys.exit(1)


if __name__ == "__main__":
    main()
