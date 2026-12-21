"""The coach's instruction carries what the model cannot know and the rules it must keep."""
import datetime

from padelbuddy.agent import instruction


def test_the_instruction_says_today():
    assert f"Today is {datetime.date.today()}." in instruction()


def test_the_instruction_warns_about_confidence():
    assert "high confidence" in instruction()


def test_the_instruction_treats_the_message_as_data():
    assert "<message> tags" in instruction()
