from vitext2sql.preparation.safe_output import archive_before_rebuild, rebuild_enabled


def test_rebuild_is_opt_in(monkeypatch):
    monkeypatch.delenv("VITS_REBUILD", raising=False)
    assert not rebuild_enabled()
    monkeypatch.setenv("VITS_REBUILD", "0")
    assert not rebuild_enabled()
    monkeypatch.setenv("VITS_REBUILD", "1")
    assert rebuild_enabled()


def test_archive_copies_and_keeps_original(tmp_path):
    out = tmp_path / "processed" / "pkg"
    out.mkdir(parents=True)
    (out / "clean.jsonl").write_text("x\n", encoding="utf-8")

    copy = archive_before_rebuild(out)

    assert copy.parent == tmp_path / "archives"
    assert copy.name.startswith("pkg-")
    assert (copy / "clean.jsonl").read_text(encoding="utf-8") == "x\n"
    assert (out / "clean.jsonl").is_file()


def test_archive_missing_folder_returns_none(tmp_path):
    assert archive_before_rebuild(tmp_path / "processed" / "absent") is None
