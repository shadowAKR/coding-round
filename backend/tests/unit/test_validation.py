from datetime import timedelta

import pytest
from pydantic import TypeAdapter, ValidationError

from app.core import validation as v

TYPES = {"name": v.Name, "email": v.EmailAddress, "password": v.Password, "login_password": v.LoginPassword,
         "team_code": v.TeamCode, "note": v.Note, "reply": v.Reply, "minutes": v.Minutes, "work_date": v.WorkDate}


# The screens run the same cases in frontend/src/lib/validation.test.ts
@pytest.mark.parametrize("case", v.VALIDATION["cases"], ids=str)
def test_shared_cases(case):
    if "repeat" in case:
        value = case["repeat"][0] * case["repeat"][1]
    elif "days" in case:
        value = str(v.team_today() + timedelta(days=case["days"]))
    else:
        value = case["value"]
    rule = v.VALIDATION["rules"].get(case["rule"]) or v.VALIDATION[case["rule"]]
    try:
        TypeAdapter(TYPES[case["rule"]]).validate_python(value)
        assert case["ok"]
    except ValidationError as error:
        assert not case["ok"] and rule["message"] in error.errors()[0]["msg"]
