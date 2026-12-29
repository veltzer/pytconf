"""
basic tests
"""

import unittest
from contextlib import redirect_stdout
from io import StringIO

import pytest

from pytconf import (
    Config,
    ParamCreator,
    config_arg_parse_and_launch,
    get_free_args,
)
from pytconf.config import FunctionData, PytconfConf, get_pytconf


class ConfigTotal(Config):
    """
    Parameters to select the total number of items to fetch
    """

    num = ParamCreator.create_int(default=10, help_string="help for num")


def raise_value_error() -> None:
    """function that raises an error"""
    raise ValueError("raised on purpose")


class TestBasic(unittest.TestCase):
    """all basic tests"""

    def test_config_type(self) -> None:
        """test that configurtion type is the right type"""
        assert type(ConfigTotal.num) is int

    def test_config_value(self) -> None:
        """test the value of the config option"""
        assert ConfigTotal.num == 10

    def test_parsing(self) -> None:
        """test command line parser"""
        save = ConfigTotal.num
        data = FunctionData(
            name="foo",
            description="foobar",
            function=raise_value_error,
        )
        get_pytconf().register_function(data)
        config_arg_parse_and_launch(
            args=["foo", "--num=30"],
            launch=False,
            do_exit=False,
        )
        assert ConfigTotal.num == 30
        ConfigTotal.num = save

    def test_command_running(self) -> None:
        """test that the right command is run"""
        data = FunctionData(
            name="foo",
            description="foobar",
            function=raise_value_error,
            allow_free_args=True,
        )
        get_pytconf().register_function(data)
        with pytest.raises(ValueError, match="raised on purpose"):
            config_arg_parse_and_launch(args=["foo"])

    def test_free_args(self) -> None:
        """test correct free argument parsing"""
        data = FunctionData(
            name="foo",
            description="foobar",
            function=raise_value_error,
            allow_free_args=True,
        )
        get_pytconf().register_function(data)
        config_arg_parse_and_launch(
            args=["foo", "--num=30", "zoo"],
            launch=False,
            do_exit=False,
        )
        assert get_free_args() == ["zoo"]

    def test_help_accepts_two_command_names(self) -> None:
        """The built-in help command can show both commands at its limit."""
        conf = PytconfConf()
        with redirect_stdout(StringIO()) as output:
            conf.config_arg_parse_and_launch(args=["help", "help", "complete"])
        assert f"Usage: {conf.app_name} help " in output.getvalue()
        assert f"Usage: {conf.app_name} complete " in output.getvalue()

    def test_help_rejects_too_many_command_names(self) -> None:
        """Report the upper bound when the caller exceeds it."""
        conf = PytconfConf()
        with redirect_stdout(StringIO()) as output, pytest.raises(SystemExit) as exc:
            conf.config_arg_parse_and_launch(args=["help", "help", "complete", "help"])
        assert exc.value.code == 1
        assert "too many free args - at most 2 allowed" in output.getvalue()

    def test_zero_max_free_args(self) -> None:
        """A zero limit allows a call without free arguments."""
        conf = PytconfConf()
        conf.register_function(
            FunctionData(name="foo", description="foobar", function=raise_value_error, allow_free_args=True, max_free_args=0)
        )
        with pytest.raises(ValueError, match="raised on purpose"):
            conf.config_arg_parse_and_launch(args=["foo"])
        with pytest.raises(SystemExit):
            conf.config_arg_parse_and_launch(args=["foo", "extra"])
