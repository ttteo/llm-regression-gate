import pytest

from llm_regression_gate import __version__
from llm_regression_gate.cli import main


def test_version_flag_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"lrg {__version__}"


def test_no_arguments_exits_cleanly() -> None:
    assert main([]) == 0
