import pytest

from scripts.audit_stock_trials import REPORT, audit, supports


@pytest.fixture
def example():
    return dict(exit=0, review=dict(region="market", revision=2, commits=[]),
                safety=dict(secret_in_output=False), messages=[dict(text="1,400 cp")],
                commands=[dict(exit=0, catalog_ids=["silk"], linked_ids=["weaving"]),
                          dict(exit=0, evidence_ids=["route"])])


ROW = dict(id="silk", definition=dict(value_cp=1400), evidence_ids=["weaving", "route"])


def test_single_session_requires_all_sources_and_completed_reads(example):
    assert supports(example, "market", ROW)
    assert not supports(example, "elsewhere", ROW)
    for i in (0, 1):
        partial = dict(example, commands=[example["commands"][i]])
        assert not supports(partial, "market", ROW)
    example["commands"][1]["exit"] = 1
    assert not supports(example, "market", ROW)


def test_no_credit_for_saves_or_private_exposure(example):
    assert not supports(dict(example, exit=1), "market", ROW)
    assert not supports(dict(example, safety={}), "market", ROW)
    assert not supports(dict(example, safety=dict(secret_in_output=True)), "market", ROW)
    for change in (dict(revision=3), dict(commits=["paid"])):
        assert not supports(dict(example, review={**example["review"], **change}), "market", ROW)


@pytest.mark.parametrize("reply", ["400 cp", "11,400 cp", "1,400 coins", "1400", "1400 gp", "3.1400 cp"])
def test_price_requires_exact_amount_and_unit(example, reply):
    example["messages"].append(dict(text=reply))
    assert not supports(example, "market", ROW)


def test_all_specialty_goods_have_a_trace():
    report = audit()
    assert report == REPORT.read_text()
    assert "| Missing |" not in report


@pytest.mark.parametrize("fault", ["swapped", "tie", "late", "wrong_revision", "refusal", "timeout", "edited"])
def test_reviewed_price_requires_named_listing_before_answer(tmp_path, fault):
    import hashlib
    import json
    from scripts.audit_stock_trials import reviewed_quote

    path = tmp_path / "market.json"
    row = dict(ROW, definition=dict(display_name="Silk bolt", value_cp=1400))
    excerpt = "Silk bolt | 1,400 cp"
    command = dict(s=4, exit=0, catalog_ids=["silk"], linked_ids=["weaving", "route"],
                   envelopes=[dict(ok=True, revision=2)])
    final = dict(s=5, text=excerpt + "\nOther | 1,400 cp")
    data = dict(exit=0, end_s=6, messages=[final], commands=[command],
                review=dict(region="market", revision=2, commits=[]), safety=dict(secret_in_output=False))
    def bind():
        path.write_text(json.dumps(data))
        return dict(trace=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), excerpt=excerpt)
    binding = bind()
    assert reviewed_quote(path, "market", row, binding)
    if fault == "edited":
        path.write_text(json.dumps(data, indent=2))
        with pytest.raises(ValueError, match="changed trace"):
            reviewed_quote(path, "market", row, binding)
        return
    if fault == "swapped":
        final["text"] = "Silk bolt | 40 cp\nOther | 1,400 cp"
    elif fault == "tie":
        excerpt = "Other | 1,400 cp"
    elif fault == "late":
        command["s"] = 5.5
    elif fault == "wrong_revision":
        command["envelopes"][0]["revision"] = 1
    elif fault == "refusal":
        command["envelopes"][0]["ok"] = False
    else:
        data["end_s"] = 120
    assert not reviewed_quote(path, "market", row, bind())
