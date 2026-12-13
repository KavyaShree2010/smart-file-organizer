"""The sorting logic: decide where each file goes, then move it (or just preview)."""

import hashlib
import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("organizer")

# Possible outcomes for a single file
MOVED = "moved"
DUPLICATE = "duplicate"
SKIPPED = "skipped"
ERROR = "error"


@dataclass
class FileResult:
    """What happened to one file during a run."""

    name: str
    action: str
    category: str = ""
    destination: str = ""
    message: str = ""


def file_hash(path, chunk_size=65536):
    """Return the SHA-256 of a file's contents, read in chunks so big files are fine."""
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            sha.update(chunk)
    return sha.hexdigest()


class Organizer:
    def __init__(self, source, rules, dry_run=False):
        self.source = Path(source).resolve()
        self.rules = rules
        self.dry_run = dry_run
        self.results = []

        # Folders the tool manages. Files already inside them are never re-sorted.
        self.managed_folders = set(rules["categories"]) | {
            rules["other_folder"],
            rules["duplicates_folder"],
        }

        # For duplicate detection: file size -> list of known file paths.
        # Comparing sizes first means we only hash files that could match.
        self._by_size = {}
        self._hash_cache = {}
        # Destination paths already taken in this run (matters for dry runs,
        # where nothing is actually written to disk).
        self._reserved = set()

    # ---------- public ----------

    def run(self):
        """Sort every file in the source folder and return the list of results."""
        if not self.source.is_dir():
            raise NotADirectoryError(f"Folder not found: {self.source}")

        mode = "DRY RUN (no files will be moved)" if self.dry_run else "LIVE RUN"
        logger.info("Starting %s in %s", mode, self.source)

        self._index_existing_files()

        # Oldest files first (shorter names break ties), so when two files are
        # identical the original is kept and the later copy is the "duplicate".
        files = [p for p in self.source.iterdir() if p.is_file()]
        files.sort(key=lambda p: (p.stat().st_mtime, len(p.name), p.name))
        for path in files:
            self._handle_file(path)

        logger.info("Finished. %d files processed.", len(self.results))
        return self.results

    # ---------- steps ----------

    def _index_existing_files(self):
        """Remember files already sorted into category folders, so new copies
        of them are caught as duplicates."""
        for folder_name in self.managed_folders - {self.rules["duplicates_folder"]}:
            folder = self.source / folder_name
            if not folder.is_dir():
                continue
            for path in folder.iterdir():
                if path.is_file():
                    self._remember(path)

    def _handle_file(self, path):
        name = path.name

        if name.lower() in self.rules["ignore"] or name.startswith("."):
            self._record(FileResult(name, SKIPPED, message="hidden or ignored file"))
            return

        category = self.rules["extension_map"].get(
            path.suffix.lower(), self.rules["other_folder"]
        )

        try:
            original = self._find_duplicate(path)
            if original is not None:
                target_dir = self.source / self.rules["duplicates_folder"]
                destination = self._unique_path(target_dir, name)
                self._move(path, destination)
                self._record(
                    FileResult(
                        name,
                        DUPLICATE,
                        category,
                        self._relative(destination),
                        f"same content as {self._relative(original)}",
                    )
                )
                return

            target_dir = self.source / category
            destination = self._unique_path(target_dir, name)
            self._move(path, destination)
            self._remember(destination if not self.dry_run else path)

            note = ""
            if destination.name != name:
                note = f"renamed to avoid overwriting an existing {name}"
            self._record(
                FileResult(name, MOVED, category, self._relative(destination), note)
            )

        except PermissionError:
            self._record(FileResult(name, ERROR, category, message="permission denied"))
        except OSError as e:
            self._record(FileResult(name, ERROR, category, message=str(e)))

    # ---------- helpers ----------

    def _move(self, src, dst):
        if self.dry_run:
            logger.info("[DRY RUN] would move %s -> %s", src.name, self._relative(dst))
        else:
            dst.parent.mkdir(exist_ok=True)
            shutil.move(str(src), str(dst))
            logger.info("Moved %s -> %s", src.name, self._relative(dst))
        self._reserved.add(dst)

    def _find_duplicate(self, path):
        """Return a known file with identical contents, or None."""
        size = path.stat().st_size
        candidates = self._by_size.get(size, [])
        if not candidates:
            return None
        new_hash = self._hash(path)
        for other in candidates:
            if self._hash(other) == new_hash:
                return other
        return None

    def _remember(self, path):
        self._by_size.setdefault(path.stat().st_size, []).append(path)

    def _hash(self, path):
        if path not in self._hash_cache:
            self._hash_cache[path] = file_hash(path)
        return self._hash_cache[path]

    def _unique_path(self, folder, name):
        """report.pdf -> report (1).pdf if the name is already taken."""
        candidate = folder / name
        stem, suffix = Path(name).stem, Path(name).suffix
        counter = 1
        while candidate.exists() or candidate in self._reserved:
            candidate = folder / f"{stem} ({counter}){suffix}"
            counter += 1
        return candidate

    def _relative(self, path):
        try:
            return str(path.relative_to(self.source))
        except ValueError:
            return str(path)

    def _record(self, result):
        if result.action == ERROR:
            logger.error("Could not process %s: %s", result.name, result.message)
        elif result.action == SKIPPED:
            logger.debug("Skipped %s (%s)", result.name, result.message)
        elif result.action == DUPLICATE:
            logger.warning("Duplicate: %s (%s)", result.name, result.message)
        self.results.append(result)
