"""Constants for the GitHub API.

This module contains constants used for interacting with the GitHub API and DNS-over-HTTPS APIs.

Constants:
    DNS_API_CLOUDFLARE (str): URL for Cloudflare DNS-over-HTTPS API.
    DNS_API_GOOGLE (str): URL for Google DNS-over-HTTPS API.
    MIN_SUCCESS_RATE (float): Minimum required ratio of domains with reachable TLS-verified IPs.
    GITHUB_URLS (List[str]): List of GitHub-related URLs.
    PROJECT_ROOT (Path): Project root directory.

Note:
    File   : constants.py
    Author : ittuann <ittuann@outlook.com> (https://github.com/ittuann)
    License: Apache-2.0 License.
"""

from pathlib import Path

# 项目根目录 (scripts 的上一级)
# 不依赖运行时所在的工作目录
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

# Cloudflare DNS-over-HTTPS API
DNS_API_CLOUDFLARE: str = "https://cloudflare-dns.com/dns-query"

# Google DNS-over-HTTPS API
DNS_API_GOOGLE: str = "https://dns.google/resolve"

# 最低有效域名解析率阈值 (低于该比例时终止更新 hosts)
MIN_SUCCESS_RATE: float = 0.8

GITHUB_URLS: list[str] = [
    "alive.github.com",
    "api.github.com",
    # "actions.githubusercontent.com",
    "api.individual.githubcopilot.com",
    "api.mcp.github.com",
    "avatars.githubusercontent.com",
    "avatars0.githubusercontent.com",
    "avatars1.githubusercontent.com",
    "avatars2.githubusercontent.com",
    "broker.actions.githubusercontent.com",
    "camo.githubusercontent.com",
    "central.github.com",
    "cloud.githubusercontent.com",
    "codeload.github.com",
    "collector.github.com",
    "containers.pkg.github.com",
    "copilot-proxy.githubusercontent.com",
    "copilot-reports.github.com",
    "desktop.githubusercontent.com",
    "dependabot-actions.githubapp.com",
    "default.exp-tas.com",
    "docker.pkg.github.com",
    "docker-proxy.pkg.github.com",
    "education.github.com",
    "favicons.githubusercontent.com",
    "fulcio.githubapp.com",
    "ghcr.io",
    "gist.github.com",
    "github-com.s3.amazonaws.com",
    "github.blog",
    "github.com",
    "github.community",
    "github.dev",
    "github.global.ssl.fastly.net",
    "github.io",
    "github.map.fastly.net",
    "githubapp.com",
    # "githubassets.com",
    "githubcopilot.com",
    # "githubusercontent.com",
    "githubstatus.com",
    "github.githubassets.com",
    "github-cloud.githubusercontent.com",
    "github-cloud.s3.amazonaws.com",
    "github-releases.githubusercontent.com",
    "github-registry-files.githubusercontent.com",
    "gcr.io",
    "launch.actions.githubusercontent.com",
    "live.github.com",
    "lfs.github.com",
    "maven.pkg.github.com",
    "media.githubusercontent.com",
    # "msecnd.net",
    "mpsghub.actions.githubusercontent.com",
    "npm.pkg.github.com",
    "npm-proxy.pkg.github.com",
    "npm-beta-proxy.pkg.github.com",
    "npm-beta.pkg.github.com",
    "npmregistryv2prod.blob.core.windows.net",
    "nuget.pkg.github.com",
    "objects.githubusercontent.com",
    "objects-origin.githubusercontent.com",
    "origin-tracker.githubusercontent.com",
    "pipelines.actions.githubusercontent.com",
    "pipelinesghubeus1.actions.githubusercontent.com",
    "pkg.github.com",
    "pkg.actions.githubusercontent.com",
    "pkg-containers.githubusercontent.com",
    "productionresultssa1.blob.core.windows.net",
    "pypi.pkg.github.com",
    "raw.githubusercontent.com",
    "raw.github.com",
    "release-assets.githubusercontent.com",
    "results-receiver.actions.githubusercontent.com",
    "rubygems.pkg.github.com",
    "runnerghubeus1.actions.githubusercontent.com",
    "run-actions-1-azure-eastus.actions.githubusercontent.com",
    "runner-auth.actions.githubusercontent.com",
    "scanning-api.github.com",
    "setup-tools.actions.githubusercontent.com",
    "swift.pkg.github.com",
    "timestamp.githubapp.com",
    "tokenghub.actions.githubusercontent.com",
    "tuf-repo.github.com",
    "user-images.githubusercontent.com",
    "uploads.github.com",
    "visualstudio.com",
    "vscode.dev",
    # "vscode-webview.net",
    "vstoken.actions.githubusercontent.com",
]
