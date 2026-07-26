import pytest

from feeder_flow_controller.__main__ import build_parser


def test_version_uses_stable_program_name(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        build_parser().parse_args(["--version"])

    assert exc_info.value.code == 0
    assert capsys.readouterr().out == "feeder-flow-controller 1.0.0\n"
