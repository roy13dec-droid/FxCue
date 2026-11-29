import json

from fxcue.cli import main


def test_cli_writes_json(cuts_video, tmp_path):
    out = tmp_path / "plan.json"
    assert main([str(cuts_video), "-o", str(out)]) == 0
    data = json.loads(out.read_text())
    assert data["schema_version"] == 1 and data["style"] == "energetic"
    assert any(c["effect"] == "transition" for c in data["cues"])


def test_cli_prints_table(cuts_video, capsys):
    assert main([str(cuts_video), "--style", "vlog"]) == 0
    out = capsys.readouterr().out
    assert "0:02.0" in out and "transition" in out and "scene change" in out


def test_cli_missing_file_exit_1(capsys):
    assert main(["nope.mp4"]) == 1
    assert "nope.mp4" in capsys.readouterr().err


def test_cli_bad_style_exit_2(cuts_video, capsys):
    try:
        code = main([str(cuts_video), "--style", "wild"])
    except SystemExit as exc:  # argparse rejects invalid choices
        code = exc.code
    assert code == 2


def test_cli_range_and_keep(cuts_video, tmp_path):
    first = tmp_path / "intro.json"
    assert main([str(cuts_video), "--end", "3", "-o", str(first)]) == 0
    out = tmp_path / "full.json"
    assert main([str(cuts_video), "--start", "3", "--keep", str(first), "-o", str(out)]) == 0
    times = sorted(c["time"] for c in json.loads(out.read_text())["cues"] if c["effect"] == "transition")
    assert [round(t, 1) for t in times] == [2.0, 4.0]
