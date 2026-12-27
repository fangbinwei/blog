import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.publish_oss import (
    REQUIRED,
    REQUIRED_ASSETS,
    Blob,
    make_blob,
    publish,
    read_build,
)


class MemoryStore:
    def __init__(self, objects, fail_on=None):
        self.objects = objects.copy()
        self.fail_on = fail_on
        self.preflight = set()
        self.writes = []

    def get(self, key):
        if not self.writes:
            self.preflight.add(key)
        return self.objects.get(key)

    def put(self, key, blob, *, create):
        self.writes.append((key, create))
        if create and key in self.objects:
            raise FileExistsError(key)
        if key == self.fail_on:
            self.fail_on = None
            raise RuntimeError("simulated upload failure")
        self.objects[key] = blob


class PublishTests(unittest.TestCase):
    def setUp(self):
        # Deliberately put HTML first in the input to exercise publication order.
        self.files = {
            key: make_blob(key, body)
            for key, body in {
                "index.html": b"home",
                "guide/index.html": b"guide",
                "notes/sunset.html": b"note",
                "assets/app.abc.js": b"app",
                "day-air.webp": b"hero",
            }.items()
        }
        self.old = Blob(b"VuePress", "text/html", "max-age=3600", {"source": "old"})
        self.legacy = {"index.html": sha256(self.old.body).hexdigest()}

    def test_incomplete_build_and_pages_headers_are_rejected(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text('<meta content="VitePress 1.6.4">')
            with self.assertRaisesRegex(RuntimeError, "Incomplete production build"):
                read_build(root, {})
            (root / "_headers").write_text("/*\n  X-Robots-Tag: noindex\n")
            with self.assertRaisesRegex(RuntimeError, "_headers"):
                read_build(root, {})

    def test_default_dry_run_reads_without_writing(self):
        original = {"index.html": self.old}
        store = MemoryStore(original)
        publish(store, self.files, self.legacy)
        self.assertEqual(store.preflight, set(self.files))
        self.assertEqual(store.writes, [])
        self.assertEqual(store.objects, original)

    def test_music_is_required_and_readable_before_the_listening_page(self):
        self.assertTrue(
            {"music/coastal-dusk.mp3", "music/morning-light.mp3"} <= REQUIRED_ASSETS
        )
        player = "listen/index.html"
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for key in REQUIRED:
                path = root / key
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'<meta content="VitePress 1.6.4">')
            (root / "music").mkdir()
            for audio in REQUIRED_ASSETS:
                with self.assertRaisesRegex(RuntimeError, audio):
                    read_build(root, {})
                (root / audio).write_bytes(b"ID3" + audio.encode())
            files = read_build(root, {})
            (root / player).unlink()
            with self.assertRaisesRegex(RuntimeError, player):
                read_build(root, {})

        store = MemoryStore({})
        publish(store, files, {}, apply=True)
        for audio in REQUIRED_ASSETS:
            self.assertEqual(store.objects[audio].body, b"ID3" + audio.encode())
            self.assertEqual(store.objects[audio].content_type, "audio/mpeg")
            self.assertEqual(store.objects[audio].cache, "no-cache")
            self.assertLess(
                store.writes.index((audio, True)), store.writes.index((player, True))
            )

    def test_unrecognized_object_blocks_the_entire_release(self):
        for legacy in ({}, self.legacy):
            with self.subTest(legacy=legacy):
                # An approved digest for index.html cannot authorize another key.
                original = {"notes/sunset.html": self.old}
                store = MemoryStore(original)
                with self.assertRaises(RuntimeError):
                    publish(store, self.files, legacy, apply=True)
                self.assertEqual(store.writes, [])
                self.assertEqual(store.objects, original)

    def test_modified_legacy_page_blocks_the_entire_release(self):
        store = MemoryStore({"index.html": self.old})
        stale = {"index.html": sha256(b"older backup").hexdigest()}
        with self.assertRaises(RuntimeError):
            publish(store, self.files, stale, apply=True)
        self.assertEqual(store.writes, [])

    def test_preflight_then_assets_then_html_with_home_last(self):
        original = {
            "index.html": self.old,
            "guide/index.html": make_blob("guide/index.html", b"previous"),
            "other.html": self.old,
        }
        store = MemoryStore(original)
        publish(store, self.files, self.legacy, apply=True)
        self.assertEqual(store.preflight, set(self.files))
        self.assertEqual(store.objects, {**original, **self.files})
        self.assertCountEqual(
            store.writes, [(key, key not in original) for key in self.files]
        )
        self.assertCountEqual(
            store.writes[:2], [("assets/app.abc.js", True), ("day-air.webp", True)]
        )
        self.assertEqual(store.writes[-1], ("index.html", False))

    def test_unchanged_release_needs_no_writes(self):
        store = MemoryStore(self.files)
        publish(store, self.files, {}, apply=True)
        self.assertEqual(store.writes, [])

    def test_lost_reply_after_successful_write_also_restores_the_original(self):
        class LostReplyStore(MemoryStore):
            def put(self, key, blob, *, create):
                super().put(key, blob, create=create)
                if len(self.writes) == 1:
                    raise TimeoutError("lost reply")

        original = {"index.html": self.old}
        store = LostReplyStore(original)
        with self.assertRaises(TimeoutError):
            publish(
                store, {"index.html": self.files["index.html"]}, self.legacy, apply=True
            )
        self.assertEqual(store.objects, original)

    def test_failed_home_upload_restores_existing_pages_and_keeps_new_assets(self):
        original = {
            "index.html": self.old,
            "guide/index.html": make_blob("guide/index.html", b"previous"),
            "notes/sunset.html": self.old,
            "other.html": self.old,
        }
        legacy = {**self.legacy, "notes/sunset.html": sha256(self.old.body).hexdigest()}
        store = MemoryStore(original, fail_on="index.html")
        with self.assertRaises(RuntimeError):
            publish(store, self.files, legacy, apply=True)
        self.assertIn(("index.html", False), store.writes)
        for key, blob in original.items():
            self.assertEqual(store.objects[key], blob, key)
        for key in self.files.keys() - original.keys():
            self.assertEqual(store.objects[key], self.files[key], key)
