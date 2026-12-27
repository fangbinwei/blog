"""Publish one checked build. No bucket listing, deletion, ACL or website changes."""

import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

SITE = "sleepwalker-blog"
BUCKET = "solaz"
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json",
    ".xml": "application/xml; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".png": "image/png",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".mp3": "audio/mpeg",
    ".woff2": "font/woff2",
    ".ico": "image/x-icon",
}
# Publish entry points only after every asset, including the audio, is readable.
REQUIRED = {
    "index.html",
    "404.html",
    "guide/index.html",
    "listen/index.html",
    "hashmap.json",
    "feed.xml",
    "sitemap.xml",
    "robots.txt",
}
TRACKS = json.loads(Path(__file__).with_name("tracks.json").read_text(encoding="utf-8"))
REQUIRED_ASSETS = {f"music/{track['id']}.mp3" for track in TRACKS}


@dataclass(frozen=True)
class Blob:
    body: bytes
    content_type: str
    cache: str
    metadata: dict


def make_blob(key, body):
    cache = (
        "public, max-age=31536000, immutable"
        if key.startswith("assets/")
        else "no-cache"
    )
    return Blob(body, TYPES[Path(key).suffix], cache, {"site": SITE})


def read_build(root, legacy):
    files = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise RuntimeError(f"Refusing symlink: {path}")
        if not path.is_file():
            continue
        key = path.relative_to(root).as_posix()
        if path.suffix not in TYPES or any(p.startswith(".") for p in Path(key).parts):
            raise RuntimeError(f"Unexpected build file: {key}")
        files[key] = make_blob(key, path.read_bytes())
    missing = (REQUIRED | REQUIRED_ASSETS | legacy.keys()) - files.keys()
    if (
        missing
        or not files.get("index.html")
        or b'content="VitePress ' not in files["index.html"].body
    ):
        raise RuntimeError(f"Incomplete production build: {sorted(missing)}")
    return files


def publish(store, files, legacy, *, apply=False):
    # Complete the read-only pass before writing. Only claim backed-up VuePress
    # objects, or keys explicitly marked by one of our previous releases.
    with ThreadPoolExecutor(max_workers=6) as pool:
        before = dict(zip(files, pool.map(store.get, files)))
    changes = []
    for key, new in files.items():
        old = before[key]
        if old == new:
            continue
        if (
            old is not None
            and old.metadata.get("site") != SITE
            and hashlib.sha256(old.body).hexdigest() != legacy.get(key)
        ):
            raise RuntimeError(f"Unmanaged object at {key}, no files uploaded")
        changes.append(key)
    print(
        f"Inspected {len(files)} keys. {len(changes)} changes, "
        f"{sum(before[k] is not None for k in changes)} replacements. No deletes.",
        flush=True,
    )
    if not apply:
        return

    touched = []

    def write(key):
        if before[key] is not None:
            if store.get(key) != before[key]:
                raise RuntimeError(f"Object changed during publish: {key}")
            touched.append(key)
        store.put(key, files[key], create=before[key] is None)
        if store.get(key) != files[key]:
            raise RuntimeError(f"Read-back mismatch: {key}")

    # Wait for the entire asset set to be readable before switching any HTML.
    assets = [k for k in changes if not k.endswith(".html") and k not in REQUIRED]
    try:
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(write, assets))
        for key in sorted(
            set(changes) - set(assets), key=lambda k: (k == "index.html", k)
        ):
            write(key)
        print("Origin verified. All changed objects match the build.")
    except Exception:
        # Never remove new objects: clients might already have cached their URLs.
        # Restore only our own writes, including writes with a lost response.
        failed = []
        for key in reversed(touched):
            try:
                actual = store.get(key)
                if actual == before[key]:
                    continue
                if actual != files[key]:
                    raise RuntimeError("Concurrent modification")
                store.put(key, before[key], create=False)
                if store.get(key) != before[key]:
                    raise RuntimeError("Could not verify restoration")
            except Exception:  # noqa: BLE001 - try every restoration even if one fails
                failed.append(key)
        if failed:
            raise RuntimeError(
                f"Check these objects before retrying: {failed}"
            ) from None
        print("Prior objects restored. New files retained.", flush=True)
        raise


class OssStore:
    def __init__(self, anonymous):
        import alibabacloud_oss_v2 as oss

        self.oss = oss
        cfg = oss.config.load_default()
        cfg.region = "cn-hangzhou"
        cfg.endpoint = "https://oss-cn-hangzhou.aliyuncs.com"
        cfg.credentials_provider = (
            oss.credentials.AnonymousCredentialsProvider()
            if anonymous
            else oss.credentials.EnvironmentVariableCredentialsProvider()
        )
        self.client = oss.Client(cfg)

    def get(self, key):
        oss = self.oss
        try:
            obj = self.client.get_object(oss.GetObjectRequest(bucket=BUCKET, key=key))
        except oss.exceptions.OperationError as err:
            cause = err.unwrap()
            if getattr(cause, "status_code", None) == 404 and getattr(
                cause, "code", ""
            ) in ("NoSuchKey", "BadErrorResponse"):
                return None
            raise
        with obj.body as stream:
            data = stream.read()
        return Blob(data, obj.content_type, obj.cache_control, dict(obj.metadata or {}))

    def put(self, key, blob, *, create):
        self.client.put_object(
            self.oss.PutObjectRequest(
                bucket=BUCKET,
                key=key,
                body=blob.body,
                content_type=blob.content_type,
                cache_control=blob.cache,
                metadata=dict(blob.metadata),
                forbid_overwrite=create,
            )
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument(
        "--anonymous", action="store_true", help="Read-only check of public files"
    )
    args = parser.parse_args()
    if args.apply and (
        os.getenv("GITHUB_REPOSITORY") != "fangbinwei/blog"
        or os.getenv("GITHUB_REF") != "refs/heads/master"
        or os.getenv("GITHUB_EVENT_NAME") not in {"push", "workflow_dispatch"}
    ):
        raise RuntimeError("Only release from master in the blog workflow")
    legacy = json.loads(Path(__file__).with_name("vuepress-20260325.json").read_text())
    files = read_build(Path(".vitepress/dist"), legacy)
    publish(OssStore(args.anonymous), files, legacy, apply=args.apply)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        sys.exit(str(exc))
    except Exception as exc:  # noqa: BLE001 - never log raw SDK request details
        # SDK exception strings can contain request details. Report only status and code.
        cause = exc.unwrap() if hasattr(exc, "unwrap") else exc
        sys.exit(
            f"OSS: {type(cause).__name__} {getattr(cause, 'status_code', '')} "
            f"{getattr(cause, 'code', '')}"
        )
