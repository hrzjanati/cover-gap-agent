from covergap.analysis.infrastructure.stub import ASSESSMENT
from covergap.analysis.models.schemas import Finding
from covergap.cases.models.risk import profile


def finding(**changes):
    return Finding(id="R1", **{**ASSESSMENT["findings"][0], **changes})


def test_worst_findings_set_the_index_and_rejected_ones_leave_it():
    high = finding(severity="high", likelihood="high", job_group="Drivers")
    low = finding(severity="low", likelihood="low", job_group="Office staff")
    result = profile([high, low])
    assert [(g.name, g.index) for g in result.job_groups] == [
        ("Drivers", 100),
        ("Office staff", 11),
    ]
    assert result.job_groups[0].caution == "high caution"
    high = finding(severity="high", likelihood="high", decision="rejected")
    assert profile([high, low]).overall.index == 11
    assert profile([high]).overall.index is None


def test_unknown_levels_are_counted_but_not_scored():
    result = profile([finding(likelihood="unknown")])
    assert (result.unscored, result.overall.index, result.overall.findings) == (1, None, 1)


def test_goods_and_operations_are_split_by_cover():
    goods = finding(module="operations", cover="stock_deterioration")
    other = finding(module="operations", cover="cyber")
    assert [g.findings for g in profile([goods, other]).areas] == [0, 1, 1]
