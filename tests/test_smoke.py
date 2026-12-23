from o2c import __version__
from o2c.cli import main


def test_version():
    assert __version__ == "0.1.0"


def test_demo_runs_offline():
    assert main(["demo"]) == 0
