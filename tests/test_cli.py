from comps_agent.cli import main


def test_version_command_prints_version(capsys):
    main(["version"])
    assert capsys.readouterr().out.strip() == "0.1.0"
