from click.testing import CliRunner

from logfuse.cli import main


class TestCli:
    def test_tail_help(self):
        runner = CliRunner()
        result = runner.invoke(main, ["tail", "--help"])
        assert result.exit_code == 0
        assert "--filter" in result.output
        assert "--format" in result.output
        assert "--no-follow" in result.output
        assert "--lines" in result.output

    def test_main_help(self):
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "logfuse" in result.output
