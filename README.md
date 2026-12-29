# Community Fedora RPM Repository

A community-maintained RPM repository for Fedora. Packages are collected from upstream GitHub Releases, indexed with `createrepo_c`, and published as a static DNF repository through GitHub Pages.

This repository is **not affiliated with, endorsed by, or operated by the upstream software projects**. It republishes selected assets from their public GitHub Releases. See [Security and trust](#security-and-trust) and [Redistribution and trademarks](#redistribution-and-trademarks) before using it.

## Available packages

The repository currently tracks:

| Project | Upstream repository | Release channel | Architectures |
| --- | --- | --- | --- |
| SolidCraft | [`tangency-labs/solidcraft`](https://github.com/tangency-labs/solidcraft) | Latest stable release | `x86_64`, `aarch64` |
| PCBCraft | [`tangency-labs/pcbcraft`](https://github.com/tangency-labs/pcbcraft) | Latest stable release | `x86_64` |
| FieldCraft | [`tangency-labs/fieldcraft`](https://github.com/tangency-labs/fieldcraft) | Latest stable release | `x86_64` |

Only RPM assets matching the expression configured for a source are imported. The actual installable package name is the RPM's package name; it may differ from the GitHub project name. Architectures shown above describe the upstream RPM assets currently targeted by this repository and may change as upstream releases evolve.

## Install on Fedora

A single generic DNF configuration provides access to all packages in this repository:

`https://tommot67.github.io/fedora-rpm-repo/fedora-rpm-repo.repo`

Install it with:

```bash
sudo curl -fsSL \
  https://tommot67.github.io/fedora-rpm-repo/fedora-rpm-repo.repo \
  -o /etc/yum.repos.d/fedora-rpm-repo.repo

sudo dnf5 clean all
sudo dnf5 makecache --refresh
```

Install SolidCraft or PCBCraft:

```bash
sudo dnf5 install solidcraft
sudo dnf5 install pcbcraft
sudo dnf5 install fieldcraft
```

Search for packages provided by this repository:

```bash
dnf5 --repo=fedora-rpm-repo repoquery
```

Update installed packages:

```bash
sudo dnf5 upgrade --refresh
```

Remove the repository configuration to stop using this repository:

```bash
sudo rm /etc/yum.repos.d/fedora-rpm-repo.repo
sudo dnf5 clean all
```

Removing the repository configuration does not uninstall packages already installed from it.

## Add another upstream project

Sources are configured in [`sources.json`](sources.json). Add an object to the `sources` array for each upstream GitHub repository.

Example:

```json
{
  "sources": [
    {
      "name": "solidcraft",
      "repo": "tangency-labs/solidcraft",
      "include_prereleases": false,
      "asset_regex": "^solidcraft.*linux.*(?P<arch>x86_64|aarch64).*\\.rpm$"
    },
    {
      "name": "pcbcraft",
      "repo": "tangency-labs/pcbcraft",
      "include_prereleases": false,
      "asset_regex": "^pcbcraft-.*-linux-(?P<arch>x86_64)\\.rpm$"
    },
    {
      "name": "fieldcraft",
      "repo": "tangency-labs/fieldcraft",
      "include_prereleases": false,
      "asset_regex": "^fieldcraft-.*\\.(?P<arch>x86_64)\\.rpm$"
    },
    {
      "name": "example-app",
      "repo": "OWNER/REPOSITORY",
      "include_prereleases": false,
      "asset_regex": "^example-app.*(?P<arch>x86_64|aarch64).*\\.rpm$"
    }
  ]
}
```

The PCBCraft expression above targets Linux RPM assets whose filenames follow the `pcbcraft-<version>-linux-x86_64.rpm` pattern. The FieldCraft expression targets assets such as `fieldcraft-0.11.0.x86_64.rpm`. FieldCraft currently publishes its RPM for `x86_64` only. Always check the exact filenames attached to the upstream project's Releases before adding or changing a filter.

Configuration fields:

| Field | Description |
| --- | --- |
| `name` | Short identifier used in workflow logs. It does not set the RPM package name. |
| `repo` | Upstream GitHub repository in `OWNER/REPOSITORY` format. |
| `include_prereleases` | `false` selects GitHub's latest stable release. `true` selects the most recent non-draft release returned by the GitHub API, which may be a prerelease. |
| `asset_regex` | Python regular expression matched against each release asset filename. |

**Important:** the regular expression must contain a named capture group called `arch`, and that group must match `x86_64` or `aarch64`. The asset filename must end in `.rpm` if the expression is intended to select RPM files. Check the upstream release's exact asset filenames before adding the expression.

After editing `sources.json`, commit and push the change:

```bash
git add sources.json
git commit -m "Add or update RPM source"
git push
```

A push that changes `sources.json` automatically starts the workflow. You can also start it manually from **Actions → Sync RPM repository → Run workflow**.

If a configured source has no matching RPM assets in the selected release, the synchronization job reports an error. Check the asset names and adjust `asset_regex` before rerunning it.

## How synchronization works

The GitHub Actions workflow in [`.github/workflows/publish.yml`](.github/workflows/publish.yml):

1. Checks the configured upstream repositories through the GitHub Releases API.
2. Selects the latest stable release by default, or the latest non-draft release when prereleases are enabled.
3. Downloads matching RPM assets for `x86_64` and `aarch64` when available and configured.
4. Checks the SHA-256 digest when GitHub provides an asset digest.
5. Reads the RPM metadata and checks that the RPM architecture matches the architecture selected from its filename.
6. Replaces the previously mirrored build of the same RPM package and architecture.
7. Generates DNF repository metadata and deploys the `public/` directory to GitHub Pages.

Upstream projects cannot trigger this repository's workflow directly. GitHub Actions therefore checks for new releases on a six-hour schedule. Updates are not necessarily published immediately after an upstream release. Changes to `sources.json`, the sync script, or the workflow also trigger a run when pushed to `main`.

The published repository paths are:

- `fedora/x86_64/`
- `fedora/aarch64/`

DNF uses `$basearch` in the repository configuration to select the matching path.

## Repository maintenance

- Keep `sources.json` valid JSON.
- Use a narrow asset expression so unrelated files are not selected.
- Confirm that the upstream project permits redistribution of its RPM assets.
- Review workflow failures in the GitHub **Actions** tab.
- The workflow retains the latest mirrored build for each RPM package name and architecture; it is not a historical package archive.

## Security and trust

This repository is provided on an **as-is** basis. Installing third-party RPMs gives those packages the privileges of software installed on your system. Review upstream projects and their release practices before installing packages.

The generated DNF configuration currently uses `gpgcheck=0` and `repo_gpgcheck=0` because the mirrored RPM builds are not signed with a repository key trusted by this project. The workflow checks GitHub's SHA-256 asset digest when available, but a checksum is an integrity check, **not a publisher signature**. It does not independently prove who built or authorized a package.

Do not treat this repository as a cryptographically authenticated software supply chain. A future signing setup should sign both RPM packages and repository metadata, publish the public key, and enable the corresponding DNF checks before `gpgcheck` is turned on.

## Redistribution and trademarks

RPM files are obtained from the upstream projects' public GitHub Releases. Each project and package remains the property of its respective authors and contributors. No ownership of upstream names, logos, trademarks, or software is claimed.

Before adding a project, verify its license and any separate binary redistribution terms. If you are an upstream maintainer and believe an asset should not be mirrored, open an issue in this repository with the relevant details.

## Hosting

The repository is published using GitHub Pages and GitHub Actions. GitHub Pages has published-site size and bandwidth limits; this project is intended for a modest collection of packages and retains only the latest mirrored build per RPM package and architecture. If the repository grows substantially, package binaries may need to move to a dedicated object store or release-asset host while keeping repository metadata available over HTTPS.

## License

The synchronization scripts and repository configuration in this repository are provided under the license in [`LICENSE`](LICENSE), if present. This does not change the licenses or redistribution terms of third-party packages mirrored here.
