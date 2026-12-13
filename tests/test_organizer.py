import json

import pytest

from organizer.config import ConfigError, load_rules
from organizer.core import DUPLICATE, ERROR, MOVED, SKIPPED, Organizer


@pytest.fixture
def rules(tmp_path):
    path = tmp_path / "rules.json"
    path.write_text(
        json.dumps(
            {
                "categories": {"Images": [".jpg", "png"], "Documents": [".pdf"]},
                "ignore": ["thumbs.db"],
            }
        )
    )
    return load_rules(path)


@pytest.fixture
def messy(tmp_path):
    folder = tmp_path / "Downloads"
    folder.mkdir()
    (folder / "photo.JPG").write_bytes(b"image-1")
    (folder / "resume.pdf").write_bytes(b"pdf-1")
    (folder / "notes.xyz").write_bytes(b"unknown")
    (folder / "thumbs.db").write_bytes(b"junk")
    return folder


def test_sorts_by_extension(messy, rules):
    Organizer(messy, rules).run()
    assert (messy / "Images" / "photo.JPG").exists()
    assert (messy / "Documents" / "resume.pdf").exists()
    assert (messy / "Others" / "notes.xyz").exists()
    assert (messy / "thumbs.db").exists()  # ignored, left in place


def test_dry_run_changes_nothing(messy, rules):
    before = sorted(p.name for p in messy.iterdir())
    results = Organizer(messy, rules, dry_run=True).run()
    after = sorted(p.name for p in messy.iterdir())
    assert before == after
    assert sum(r.action == MOVED for r in results) == 3


def test_duplicate_content_goes_to_duplicates(messy, rules):
    (messy / "photo copy.jpg").write_bytes(b"image-1")  # same bytes as photo.JPG
    results = Organizer(messy, rules).run()
    dupes = [r for r in results if r.action == DUPLICATE]
    assert len(dupes) == 1
    assert (messy / "Duplicates").is_dir()
    assert len(list((messy / "Images").iterdir())) == 1


def test_duplicate_of_already_sorted_file(messy, rules):
    Organizer(messy, rules).run()
    (messy / "resume (final).pdf").write_bytes(b"pdf-1")
    results = Organizer(messy, rules).run()
    assert [r.action for r in results if r.name == "resume (final).pdf"] == [DUPLICATE]


def test_same_name_different_content_is_renamed(messy, rules):
    Organizer(messy, rules).run()
    (messy / "resume.pdf").write_bytes(b"pdf-2-different")
    Organizer(messy, rules).run()
    assert (messy / "Documents" / "resume.pdf").read_bytes() == b"pdf-1"
    assert (messy / "Documents" / "resume (1).pdf").read_bytes() == b"pdf-2-different"


def test_error_on_one_file_does_not_stop_run(messy, rules, monkeypatch):
    import organizer.core as core

    real_move = core.shutil.move

    def flaky_move(src, dst):
        if src.endswith("resume.pdf"):
            raise PermissionError("locked")
        return real_move(src, dst)

    monkeypatch.setattr(core.shutil, "move", flaky_move)
    results = Organizer(messy, rules).run()
    assert [r.action for r in results if r.name == "resume.pdf"] == [ERROR]
    assert (messy / "Images" / "photo.JPG").exists()


def test_bad_config_is_reported(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{ not json")
    with pytest.raises(ConfigError):
        load_rules(bad)

    clash = tmp_path / "clash.json"
    clash.write_text(json.dumps({"categories": {"A": [".txt"], "B": [".txt"]}}))
    with pytest.raises(ConfigError):
        load_rules(clash)


def test_hidden_files_are_skipped(messy, rules):
    (messy / ".hidden").write_bytes(b"x")
    results = Organizer(messy, rules).run()
    assert [r.action for r in results if r.name == ".hidden"] == [SKIPPED]
