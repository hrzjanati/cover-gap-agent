from covergap.analysis.services.progress import Progress


def test_percent_never_moves_back_and_time_left_shrinks():
    now = [0.0]
    progress = Progress(workers=8, clock=lambda: now[0])
    assert progress.snapshot() == {"running": False, "error": None, "result": None}
    progress.start()
    progress.enter("reading", 20)
    seen = []
    for _ in range(20):
        now[0] += 3
        progress.step()
        seen.append(progress.snapshot())
    progress.enter("assessing")
    now[0] += 45
    seen.append(progress.snapshot())
    now[0] += 270
    seen.append(progress.snapshot())
    percents = [s["percent"] for s in seen]
    assert percents == sorted(percents)
    assert percents[-1] <= 99
    assert seen[20]["remaining"] < seen[5]["remaining"]
    assert seen[-1]["late"] and not seen[20]["late"]
    progress.finish("It broke")
    assert progress.snapshot() == {"running": False, "error": "It broke", "result": None}
