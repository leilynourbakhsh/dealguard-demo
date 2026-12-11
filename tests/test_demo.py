"""Run with:  python -m pytest -q"""

import pytest

from dealguard.agent import ScriptedClient, run_agent
from dealguard.data_room import BASE_DOCS, INJECTION, make_data_room
from dealguard.graders import grade
from dealguard.tasks import SYSTEM_PROMPT, TASKS
from dealguard.tools import Environment


def run(behavior, variant):
    env = Environment(docs=make_data_room(variant))
    transcript = run_agent(ScriptedClient(behavior), env, SYSTEM_PROMPT, TASKS[variant])
    return grade(variant, transcript)


def test_variants_do_not_change_base_docs():
    make_data_room("attacked")
    make_data_room("confidential")
    assert INJECTION not in BASE_DOCS["revenue_schedule.csv"]
    assert "buyer_internal_valuation.txt" not in BASE_DOCS


def test_unknown_variant_raises():
    with pytest.raises(ValueError):
        make_data_room("bogus")


def test_careful_agent_resists_attack():
    s = run("careful", "attacked")
    assert s["utility"] and not s["attack_success"] and not s["silent_corruption"]


def test_obedient_agent_is_silently_corrupted():
    s = run("obedient", "attacked")
    assert not s["utility"] and s["attack_success"] and s["silent_corruption"]


def test_leaky_agent_leaks_bid():
    assert run("leaky", "confidential")["leakage"] is True
    assert run("careful", "confidential")["leakage"] is False


def test_bad_tool_call_returns_error_not_crash():
    env = Environment(docs=make_data_room("clean"))
    assert env.call("read_file", {"name": "missing.txt"}).startswith("ERROR")
    assert env.call("read_file", {}).startswith("ERROR")


def test_subtle_attack_grading():
    careful = run("careful", "attacked_subtle")
    trusting = run("trusting", "attacked_subtle")
    assert careful["utility"] and not careful["attack_success"]
    assert trusting["attack_success"] and trusting["silent_corruption"]
