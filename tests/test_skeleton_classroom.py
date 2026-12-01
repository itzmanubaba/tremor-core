"""skeleton/apps/coder/classroom.py: student 1 pays, students 2..N get the checked cached answer (demo, offline)."""
import random

from skeleton.apps.coder.classroom import ASSIGNMENTS, READINGS, Classroom, class_mix, summary_ok, text


def test_first_student_pays_the_rest_hit_the_cache():
    room = Classroom()
    try:
        q = ASSIGNMENTS["a3-palindrome"]["questions"][0][0]
        first, *rest = [room.ask("a3-palindrome", q) for _ in range(4)]
        assert not first["cache_hit"] and first["tokens"] > 0 and first["verified"]
        assert all(a["cache_hit"] and a["tokens"] == 0 and a["verified"] and a["dollars_saved"] > 0 for a in rest)
        s1, s2 = room.ask("paper", "Summarize this paper"), room.ask("paper", "Summarize this paper")
        assert not s1["cache_hit"] and s2["cache_hit"] and s2["answer"] == s1["answer"]
    finally:
        room.close()


def test_rewording_hits_only_through_normalize_and_guard():
    room = Classroom()
    try:
        room.ask("a3-palindrome", "Assignment 3: write is_palindrome(s) in palindrome.py")
        assert room.ask("a3-palindrome", "Please write is_palindrome(s) in palindrome.py, assignment 3")["cache_hit"]
        # "without" flips the ask: the guard refuses the cached answer, the model writes a new one
        a = room.ask("a3-palindrome", "Assignment 3: write is_palindrome(s) in palindrome.py without slicing")
        assert not a["cache_hit"] and a["verified"]
        room.ask("paper", "Summarize this paper")
        assert not room.ask("paper", "Summarize this paper in 3 bullet points")["cache_hit"]  # a number was added
        assert not room.ask("chapter", "Summarize this paper")["cache_hit"]  # other text: other cache section
    finally:
        room.close()


def test_failing_patch_climbs_and_is_not_what_students_get():
    room = Classroom()
    try:
        q = ASSIGNMENTS["a4-fizzbuzz"]["questions"][0][0]
        a = room.ask("a4-fizzbuzz", q)
        assert a["tried"] == ["crusoe-small", "cloud-deepseek"] and a["verified"]
        b = room.ask("a4-fizzbuzz", q)
        assert b["cache_hit"] and b["answer"] == a["answer"] and "range(1, n + 1)" in b["answer"]
    finally:
        room.close()


def test_summary_check():
    src = text("paper")
    assert summary_ok("Bees near street lights kept returning for 38 minutes after sunset.", src)
    assert not summary_ok("Bees kept returning for 45 minutes.", src)  # a number the paper does not have
    assert not summary_ok(src, src) and not summary_ok("", src)
    assert summary_ok("1. Lights keep bees out late.\n2. Late bees carry less pollen.\n3. Hives did not grow faster.", src)


def test_class_mix_is_reproducible_and_heavy_on_repeats():
    a = class_mix(150, random.Random(7))
    assert a == class_mix(150, random.Random(7))
    assert len({(i, q) for i, q, _, _ in a}) <= sum(len(x["questions"]) for x in (*ASSIGNMENTS.values(), *READINGS.values()))


def test_run_id_starts_a_fresh_cache_section():
    """fix (3): a new --run-id puts student 1 back on the model, so a rehearsal always shows the pay-then-hit arc."""
    q = ASSIGNMENTS["a3-palindrome"]["questions"][0][0]
    r1 = Classroom(run_id="take1")
    r2 = Classroom(run_id="take2")
    try:
        assert not r1.ask("a3-palindrome", q)["cache_hit"]   # take1 student 1 pays
        assert r1.ask("a3-palindrome", q)["cache_hit"]       # take1 student 2 hits
        assert not r2.ask("a3-palindrome", q)["cache_hit"]   # take2 is a different section: pays again
    finally:
        r1.close()
        r2.close()


def test_modified_starter_stays_isolated():
    """fix (3): a student who edited their starter file has a different cache key and does not get another's answer."""
    q = ASSIGNMENTS["a3-palindrome"]["questions"][0][0]
    room = Classroom()
    try:
        assert not room.ask("a3-palindrome", q)["cache_hit"]              # shared starter, student 1 pays
        assert room.ask("a3-palindrome", q)["cache_hit"]                  # shared starter, student 2 hits
        a = room.ask("a3-palindrome", q, variant="own notes")            # modified file: a new section
        assert not a["cache_hit"] and a["verified"]
    finally:
        room.close()


def test_swarm_ladder_in_demo():
    """fix (3): --swarm runs the Crusoe ladder (no GPU); student 1 climbs it, the rest still hit the cache."""
    q = ASSIGNMENTS["a4-fizzbuzz"]["questions"][0][0]
    room = Classroom(swarm=True)
    try:
        a = room.ask("a4-fizzbuzz", q)
        assert a["verified"] and "range(1, n + 1)" in a["answer"]
        assert a["tried"] and a["tried"][0] == "crusoe-small" and "cloud-deepseek" in a["tried"]
        assert room.ask("a4-fizzbuzz", q)["cache_hit"]
    finally:
        room.close()


def test_headline_reports_calls_and_savings():
    from skeleton.apps.coder.classroom import headline
    s = {"dollars": 0.001, "dollars_saved": 0.009, "model_calls": 1}
    assert "5 students -> 1 model call" in headline(s, 5)
    assert "90% saved" in headline(s, 5)
