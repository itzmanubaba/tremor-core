"""skeleton/bench/smoltalk.py and smoltalk_pybot.py: the scoring, the company-set check and the judge wire (offline)."""
import importlib.util
import json
import math
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"skeleton/bench/{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


st = _load("smoltalk")
pb = _load("smoltalk_pybot")


def _ids(first: bool):
    return next(f"id-{i}" for i in range(100) if st.reply_first(f"id-{i}") is first)


def test_order_is_fixed_per_prompt_and_both_orders_occur():
    assert st.reply_first("train-0001") == st.reply_first("train-0001")
    assert {st.reply_first(f"x{i}") for i in range(20)} == {True, False}
    a, b = _ids(True), _ids(False)
    pa, pb_ = st.judge_prompt(a, "q", "REPLY", "REF"), st.judge_prompt(b, "q", "REPLY", "REF")
    assert pa.index("REPLY") < pa.index("REF") and pb_.index("REF") < pb_.index("REPLY")
    assert pa.startswith(st.JUDGE_SYSTEM + st.SPLIT) and '"instruction": """q"""' in pa


def test_preference_reads_m_and_M_for_the_replys_slot():
    top = [{"token": "m", "logprob": math.log(0.8)}, {"token": "M", "logprob": math.log(0.2)}]
    p, how = st.pref_from_logprobs(top, "m", _ids(True))
    assert how == "logprobs" and p == pytest.approx(0.8)
    p, _ = st.pref_from_logprobs(top, "m", _ids(False))  # the reply is output_2 ("M")
    assert p == pytest.approx(0.2)
    assert st.pref_from_logprobs([], "M", _ids(True)) == (0.0, "text")
    assert st.pref_from_logprobs(None, "maybe", _ids(True)) == (None, "unparsed")


def test_wildbench_length_penalty_caps_a_long_reply_at_a_tie():
    ref = "x" * 100
    assert st.length_capped(0.9, "y" * 600, ref) == 0.9  # 500 over: no cap
    assert st.length_capped(0.9, "y" * 601, ref) == 0.5
    assert st.length_capped(0.3, "y" * 900, ref) == 0.3
    assert st.length_capped(None, "", ref) is None


def test_company_dev_split_passes_the_kb_check_and_a_bad_fact_fails():
    chats = json.loads(st.DEV_CHATS.read_text())["chats"]
    assert st.check_chats(chats) == []
    bad = [{"id": "b", "app": "store", "turns": [
        {"user": "price of oat milk?", "ref": "Oat milk is $9.99, or 8.88.", "facts": ["Oat milk|9.99", "8.88"]},
        {"user": "I'm Zed, remember me", "ref": "Hi Zed.", "facts": ["Zed"]}]}]
    # 9.99 is a KB price (chicken breast), but not on the oat milk line; 8.88 is nowhere; Zed was said by the customer
    assert st.check_chats(bad) == ["b turn 0: fact 'Oat milk|9.99' is not in the KB or the chat",
                                   "b turn 0: fact '8.88' is not in the KB or the chat"]
    assert st.check_chats([{**bad[0], "turns": bad[0]["turns"][:1]}])[0] == "b: 1 turns"


def test_history_is_every_earlier_turn_with_the_systems_own_answers():
    assert st.history_text([]) == ""
    h = st.history_text([{"user": "hi, I'm Ana", "answer": "Hello Ana!"}])
    assert h == "Conversation so far:\nCustomer: hi, I'm Ana\nAssistant: Hello Ana!"


def test_pybot_verbose_output_is_split_into_replies():
    out = "Nice to meet you.\n[module: chat | 1171 ms]\nLine one\nline two\n[module: answers | 486 ms]\n"
    assert pb.parse_verbose(out) == [{"answer": "Nice to meet you.", "module": "chat", "ms": 1171},
                                     {"answer": "Line one\nline two", "module": "answers", "ms": 486}]


def test_summary_and_agreement_come_from_the_rows():
    rows = [{"id": "a", "turn": 0, "dollars": 0.0, "ms": 10, "tokens": 0, "tier": "rules"},
            {"id": "b", "turn": 0, "dollars": 0.002, "ms": 30, "tokens": 100, "tier": "cloud-top"}]
    verdicts = [{"id": "a", "turn": 0, "score": 1.0, "pref_raw": 1.0, "fact": "OK"},
                {"id": "b", "turn": 0, "score": 0.5, "pref_raw": 0.9, "fact": "WRONG"}]
    s = st.summarize(rows, verdicts)
    assert (s["win"], s["wins"], s["wrong"], s["per_1k"], s["free"], s["tokens"]) == (75.0, 1, 1, 1.0, 50.0, 100)
    again = [{"id": "a", "turn": 0, "pref_raw": 0.2}, {"id": "b", "turn": 0, "pref_raw": 0.7}]
    assert st.agreement(verdicts, again) == {"n": 2, "same": 1, "pct": 50.0, "mad": 0.5}


def test_judge_wire_splits_system_sets_temperature_0_and_keeps_top_logprobs(monkeypatch):
    import skeleton.core  # noqa: F401  registers chimera_core
    from chimera_core.inference.cloud_verifier import CrusoeBackend
    from chimera_core.ladder import TopBackend
    sent = []

    def fake_post(self, path, payload):
        sent.append(payload)
        return {"choices": [{"message": {"content": "m"}, "logprobs": {"content": [
            {"token": "m", "logprob": -0.1, "top_logprobs": [{"token": "m", "logprob": -0.1}]}]}}], "usage": {}}

    monkeypatch.setattr(CrusoeBackend, "_smoltalk_wired", False, raising=False)
    monkeypatch.setattr(CrusoeBackend, "_post", fake_post)
    st._install_judge_wire()
    be = TopBackend("deepseek-ai/DeepSeek-V4.1-Flash", api_key="test", base_url="http://test")
    be.complete("plain call", 5)  # not a judge call: untouched (TopBackend's own default temperature 0, one message)
    assert sent[-1]["temperature"] == 0 and "logprobs" not in sent[-1] and len(sent[-1]["messages"]) == 1
    st._TL.judge = True
    try:
        assert be.complete(f"SYS{st.SPLIT}USER", 1) == "m"
    finally:
        st._TL.judge = False
    p = sent[-1]
    assert p["messages"] == [{"role": "system", "content": "SYS"}, {"role": "user", "content": "USER"}]
    assert (p["temperature"], p["logprobs"], p["top_logprobs"], p["max_tokens"]) == (0, True, 5, 1)
    assert st._TL.top == [{"token": "m", "logprob": -0.1}]
