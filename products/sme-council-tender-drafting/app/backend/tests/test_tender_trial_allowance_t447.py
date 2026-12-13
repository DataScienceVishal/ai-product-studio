"""T-447: the trial AI allowance is an operator setting. Defaults equal the approved figures; an override is applied and bounded."""
import pytest
from pydantic import ValidationError

from app.billing import PLANS
from app.config import Settings, log_startup_warnings
from app.models import AIUsage, Tenant
from app.tender.llm import AppBudget
from app.errors import AppError

BASE = dict(env="test", app_base_url="https://app.test", cookie_secure=True, log_level="WARNING")
TRIAL_SUB = type("S", (), {"status": "trialing", "provider": None, "plan": "trial"})()
MOCK_PAID_SUB = type("S", (), {"status": "active", "provider": "mock", "plan": "pro"})()
PAID_SUB = type("S", (), {"status": "active", "provider": "other", "plan": "starter"})()


def test_defaults_are_the_approved_allowance():
    s = Settings(**BASE)
    assert (s.trial_ai_daily_tokens, s.trial_ai_monthly_tokens) == (30_000, 100_000)
    assert (PLANS["trial"].ai_daily_tokens, PLANS["trial"].ai_monthly_tokens) == (30_000, 100_000)
    assert (s.ai_global_daily_tokens, s.ai_trial_share) == (98_000, 0.5)


def test_default_budget_uses_the_defaults():
    b = AppBudget.for_subscription(None, None, TRIAL_SUB, Settings(**BASE), "draft")
    assert (b.kw["daily_cap"], b.monthly_cap, b.kw["trial_pool_cap"]) == (30_000, 100_000, 49_000)


def test_override_is_applied_to_trials_and_to_mock_checkout_but_not_to_a_real_plan():
    s = Settings(**BASE, trial_ai_daily_tokens=45_000, trial_ai_monthly_tokens=200_000)
    for sub in (TRIAL_SUB, MOCK_PAID_SUB):
        b = AppBudget.for_subscription(None, None, sub, s, "draft")
        assert (b.kw["daily_cap"], b.monthly_cap, b.kw["trial"]) == (45_000, 200_000, True)
    b = AppBudget.for_subscription(None, None, PAID_SUB, s, "draft")
    assert (b.kw["daily_cap"], b.monthly_cap, b.kw["trial"]) == (None, PLANS["starter"].ai_monthly_tokens, False)


def test_override_is_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("TRIAL_AI_DAILY_TOKENS", "40000")
    monkeypatch.setenv("TRIAL_AI_MONTHLY_TOKENS", "150000")
    s = Settings(**BASE)
    assert (s.trial_ai_daily_tokens, s.trial_ai_monthly_tokens) == (40_000, 150_000)


@pytest.mark.parametrize("kw", [
    dict(trial_ai_daily_tokens=0), dict(trial_ai_monthly_tokens=0), dict(trial_ai_daily_tokens=-5),
    dict(trial_ai_daily_tokens=50_000, trial_ai_monthly_tokens=40_000),   # daily above monthly
    dict(trial_ai_daily_tokens=49_001),                                    # above the trial pool 98_000 x 0.5
    dict(trial_ai_daily_tokens=30_000, ai_global_daily_tokens=50_000),     # pool 25_000
    dict(ai_trial_share=0), dict(ai_trial_share=1.5),
])
def test_invalid_values_are_refused_at_start(kw):
    with pytest.raises(ValidationError):
        Settings(**BASE, **kw)


def test_the_pool_bound_is_inclusive_and_a_bigger_global_cap_lifts_it():
    Settings(**BASE, trial_ai_daily_tokens=49_000)
    Settings(**BASE, ai_global_daily_tokens=1_000)  # the unset default is not held to a tiny pool (cost-guard tests)
    Settings(**BASE, trial_ai_daily_tokens=80_000, trial_ai_monthly_tokens=300_000, ai_global_daily_tokens=200_000)


def test_the_raised_daily_cap_is_what_reserve_enforces(database):
    with database.sessions() as db:
        t = Tenant(name="T"); db.add(t); db.commit(); tid = t.id
    s = Settings(**BASE, trial_ai_daily_tokens=40_000, trial_ai_monthly_tokens=100_000)
    b = AppBudget.for_subscription(database.sessions, tid, TRIAL_SUB, s, "draft")
    h = b.hold(35_000)               # would be refused at the 30_000 default
    b.settle(h, 20_000, 5_000, "fake")
    with pytest.raises(AppError) as e:
        b.hold(20_000)               # 25_000 used + 20_000 > 40_000
    assert e.value.code == "ai_daily_cap_reached"
    default = AppBudget.for_subscription(database.sessions, tid, TRIAL_SUB, Settings(**BASE), "draft")
    with pytest.raises(AppError) as e:
        default.hold(10_000)         # 25_000 + 10_000 > 30_000
    assert e.value.code == "ai_daily_cap_reached"


def test_an_over_pool_override_from_the_environment_is_refused(monkeypatch):
    monkeypatch.setenv("TRIAL_AI_DAILY_TOKENS", "60000")  # pool is 98_000 x 0.5 = 49_000
    with pytest.raises(ValidationError, match="trial pool"):
        Settings(**BASE)
    monkeypatch.setenv("TRIAL_AI_DAILY_TOKENS", "30000")
    monkeypatch.setenv("AI_GLOBAL_DAILY_TOKENS", "50000")  # pool 25_000
    with pytest.raises(ValidationError, match="trial pool"):
        Settings(**BASE)


def test_default_above_the_pool_logs_one_warning_but_is_accepted(caplog):
    with caplog.at_level("WARNING", logger="app.config"):
        s = Settings(**BASE, ai_global_daily_tokens=50_000)  # pool 25_000 < default 30_000
        assert [r for r in caplog.records if r.name == "app.config"] == []  # T-454: nothing before setup_logging
        log_startup_warnings(s)
    msgs = [r.getMessage() for r in caplog.records if r.name == "app.config"]
    assert len(msgs) == 1 and "30000" in msgs[0] and "25000" in msgs[0] and "pool" in msgs[0]


def test_no_warning_when_the_default_or_an_explicit_value_fits_the_pool(caplog):
    # an explicit value above the pool never gets here: it is refused (test_an_over_pool_override_from_the_environment_is_refused)
    with caplog.at_level("WARNING", logger="app.config"):
        log_startup_warnings(Settings(**BASE))
        log_startup_warnings(Settings(**BASE, trial_ai_daily_tokens=40_000))
    assert [r for r in caplog.records if r.name == "app.config"] == []


def test_plans_endpoint_allowance_reflects_an_override(new_client, app):
    app.state.settings = Settings(**BASE, trial_ai_daily_tokens=40_000, trial_ai_monthly_tokens=150_000)
    body = new_client().get("/api/billing/plans").json()
    assert body["ai_allowance"]["daily_tokens"] == 40_000 and body["ai_allowance"]["monthly_tokens"] == 150_000


def test_t454_create_app_logs_startup_warnings_through_the_json_formatter(capfd):
    # T-454/T-455: behaviour, not source order. The warning must come out of create_app as one JSON line from logger app.config.
    import json
    import logging
    from app.main import create_app
    root = logging.getLogger()
    saved, level = list(root.handlers), root.level
    try:
        application = create_app(Settings(**{**BASE, "log_level": "INFO"}, ai_global_daily_tokens=50_000))
        application.state.db.dispose()
        lines = [json.loads(line) for line in capfd.readouterr().out.splitlines() if line.startswith("{")]
    finally:
        root.handlers[:] = saved
        root.setLevel(level)
    warned = [entry for entry in lines if entry["logger"] == "app.config" and entry["level"] == "WARNING"]
    assert len(warned) == 1 and "trial pool" in warned[0]["msg"] and "request_id" in warned[0]
