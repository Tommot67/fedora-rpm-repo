#!/usr/bin/env python3
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

def request_json(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "fedora-rpm-repository-sync"
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.load(response)

def download(url, destination):
    headers = {"User-Agent": "fedora-rpm-repository-sync",
               "Accept": "application/octet-stream"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=180) as response, open(destination, "wb") as out:
        while True:
            block = response.read(1024 * 1024)
            if not block:
                break
            out.write(block)

def release_for(source):
    repo = source["repo"]
    if source.get("include_prereleases", False):
        releases = request_json(f"{API}/repos/{repo}/releases?per_page=30")
        return next((r for r in releases if not r.get("draft")), None)
    return request_json(f"{API}/repos/{repo}/releases/latest")

def rpm_info(path):
    result = subprocess.run(
        ["rpm", "-qp", "--qf", "%{NAME}\t%{ARCH}\t%{EVR}", str(path)],
        check=True, text=True, capture_output=True
    )
    parts = result.stdout.strip().split("\t")
    if len(parts) != 3:
        raise RuntimeError(f"Impossible de lire les informations RPM : {path}")
    return parts

def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def main():
    config = json.loads((ROOT / "sources.json").read_text())
    for source in config["sources"]:
        name = source["name"]
        repo = source["repo"]
        pattern = re.compile(source["asset_regex"])
        print(f"==> {name}: vérification de {repo}", flush=True)

        release = release_for(source)
        if not release:
            print(f"AVERTISSEMENT: aucune Release trouvée pour {repo}")
            continue

        matched = []
        for asset in release.get("assets", []):
            match = pattern.match(asset["name"])
            if match:
                arch = match.groupdict().get("arch")
                if arch in ("x86_64", "aarch64"):
                    matched.append((asset, arch))

        if not matched:
            raise RuntimeError(
                f"Aucun RPM correspondant à asset_regex dans {repo} "
                f"(Release {release.get('tag_name')}). Vérifie les noms d'assets."
            )

        for asset, expected_arch in matched:
            target_dir = PUBLIC / "fedora" / expected_arch
            target_dir.mkdir(parents=True, exist_ok=True)

            with tempfile.TemporaryDirectory() as tmp:
                temp_rpm = Path(tmp) / asset["name"]
                download(asset["browser_download_url"], temp_rpm)

                expected_digest = asset.get("digest")
                actual_digest = "sha256:" + sha256(temp_rpm)
                if expected_digest and expected_digest.lower() != actual_digest.lower():
                    raise RuntimeError(
                        f"SHA-256 incorrect pour {asset['name']}: "
                        f"{actual_digest} != {expected_digest}"
                    )

                pkg_name, pkg_arch, evr = rpm_info(temp_rpm)
                if pkg_arch != expected_arch:
                    raise RuntimeError(
                        f"Architecture incohérente pour {asset['name']}: "
                        f"nom={expected_arch}, RPM={pkg_arch}"
                    )

                # Ne remplacer l'ancien paquet qu'après téléchargement et validation.
                for old in target_dir.glob("*.rpm"):
                    try:
                        old_name, old_arch, _ = rpm_info(old)
                    except Exception:
                        continue
                    if old_name == pkg_name and old_arch == pkg_arch:
                        old.unlink()

                destination = target_dir / asset["name"]
                shutil.copy2(temp_rpm, destination)
                print(
                    f"Publié {pkg_name} {evr} ({pkg_arch}) depuis "
                    f"{repo}@{release.get('tag_name')}: {destination}",
                    flush=True
                )

    # Supprimer les anciens fichiers de métadonnées ; createrepo_c les régénère.
    for arch_dir in (PUBLIC / "fedora").glob("*"):
        if arch_dir.is_dir() and any(arch_dir.glob("*.rpm")):
            print(f"RPM présents dans {arch_dir}", flush=True)

if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as exc:
        print(f"Erreur HTTP GitHub: {exc.code} {exc.reason}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"ERREUR: {exc}", file=sys.stderr)
        sys.exit(1)
