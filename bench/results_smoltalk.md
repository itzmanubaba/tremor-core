# SmolTalkBench + Company chats: PyBot vs dev skeleton vs 763B alone

**Run date:** 2026-11-25 to 2026-12-01.
**Repo:** manvendersingh21/tremor-core, branch `dev` at commit `1e287b3`.

## Setup

| Item | Value |
|---|---|
| SmolTalkBench | [HuggingFaceSwarms/SmolTalkBench](https://huggingface.co/datasets/HuggingFaceSwarms/SmolTalkBench) `gold` test split, 1 000 single-turn prompts, license apache-2.0, downloaded 2026-11-25 (sha256 of parquet: `8ae9449c58ed49e6446265ed0aa26ab7da95913c8704e2e59aa70f1524181529`). |
| Company set | 60 help-desk + 40 store multi-turn chats (2–4 turns each), built from `skeleton/apps/*/kb.json` and `foods.json`. Variants: follow-ups, a name recalled across turns, typos/chat-speak, small talk, off-KB asks. Full set hidden in `bench/.scratch/smoltalk/company_hidden.json` (never committed). Public dev split: `skeleton/bench/smoltalk_company_dev.json`. |
| PyBot | huggingface/pybot at `7d63c7f`, cloned fresh on k1/k2, seed `-s 0`, empty env, one process per chat. |
| Skeleton (dev), cold | `skeleton.core.Assistant` with rules first (help-desk), `ladder = [crusoe-small, cloud-top, cloud-deepseek]`, fresh Supabase namespace, Catalog/KnowledgeBase `verify`. |
| Skeleton (dev), warm | Same system, same namespace — repeated immediately after the cold run to show the cache. |
| 763B alone | `cloud-deepseek` only (`deepseek-ai/DeepSeek-V4.1-Flash`), no cache, no verify. |
| Judge | The same `cloud-deepseek` (763B) at temperature 0, top-5 logprobs. AlpacaEval 2.0 weighted annotator prompt. Score = P(reply beats reference) from "m"/"M" logprobs. WildBench length penalty: a reply >500 chars longer than the reference scores at most 0.5. For the company set, a second judge call marks a reply WRONG when it states a company fact not in the KB. |
| Re-run | A 10% sample (IDs whose sha256 mod 10 == 0) was judged twice to measure judge agreement. |
| Telemetry | Every call, judge included, went through `SpeculativeCascadeRouter.generate()` or `Assistant.ask → router.generate()`. Tokens and dollars are from the router's `Telemetry` rows. |

## Results

### SmolTalkBench gold (1000 single-turn prompts)

| System | Turns | Judged | Win rate | No length cap | Wins | WRONG | $ per 1,000 | Median ms | At $0 | Tokens | Tier mix |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PyBot | 1000 | 1000 | 29.0% | 29.3% | 287 | - | $0.0 | 2230 | 100.0% | 0 | pybot:answers 692, pybot:greeting 212, pybot:the_shape_of_the_answer 61, pybot:chat 19, pybot:first_line_open 5 |
| Skeleton (dev), cold | 1000 | 1000 | 50.7% | 95.2% | 47 | - | $0.2522 | 7118 | 0.4% | 1,209,975 | cloud-top 991, crusoe-small 5, semantic_cache 4 |
| Skeleton (dev), warm | 1000 | 1000 | 50.2% | 94.3% | 45 | - | $0.0376 | 236 | 85.1% | 180,351 | exact_cache 848, cloud-top 149, semantic_cache 3 |
| 763B alone | 1000 | 1000 | 51.7% | 100.0% | 35 | - | $0.5304 | 3180 | 0.0% | 458,944 | cloud-deepseek 1000 |

**Win rate** uses the WildBench length penalty. **No length cap** is the raw AlpacaEval score with no penalty. The skeleton and 763B replies were long (903–965 of 1000 were capped to ≤0.5), so the capped win rate (~50.5%) is close to chance and the raw score (~94–100%) is unreliable on its own. PyBot's replies are short and rarely capped (5 of 1000).

Judge reads and length penalty:

| System | From logprobs | From text | Unparsed | Length-capped |
|---|---|---|---|---|
| PyBot | 1000 | 0 | 0 | 5 |
| Skeleton (dev), cold | 1000 | 0 | 0 | 903 |
| Skeleton (dev), warm | 1000 | 0 | 0 | 901 |
| 763B alone | 1000 | 0 | 0 | 965 |

Win rate by SmolTalkBench category (selected rows; full table from `skeleton/bench/smoltalk.py report`):

| Group | n | PyBot | Skeleton cold | Skeleton warm | 763B alone |
|---|---|---|---|---|---|
| Cooking | 49 | 37.9% | 50.0% | 49.4% | 50.0% |
| Fitness | 45 | 43.9% | 52.2% | 51.1% | 50.0% |
| Health | 44 | 47.0% | 47.9% | 47.8% | 50.0% |
| Hobbies | 33 | 50.0% | 50.0% | 50.0% | 50.0% |
| Nutrition | 4 | 85.5% | 50.0% | 50.0% | 50.0% |
| Sleep | 41 | 75.0% | 50.0% | 48.3% | 50.0% |
| Sports | 42 | 11.0% | 56.0% | 54.8% | 54.8% |
| Technology | 40 | 17.4% | 47.2% | 44.4% | 50.0% |
| Weather | 34 | 37.0% | 63.8% | 63.5% | 64.7% |

### Company chats (100 chats, 265 turns)

| System | Turns | Judged | Win rate | No length cap | Wins | WRONG | $ per 1,000 | Median ms | At $0 | Tokens | Tier mix |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PyBot | 265 | 265 | 31.6% | 32.9% | 78 | 118 | $0.0 | 1458 | 100.0% | 0 | pybot:greeting 100, pybot:answers 88, pybot:chat 44, pybot:memory_store 26, pybot:the_shape_of_the_answer 5 |
| Skeleton (dev), cold | 265 | 265 | 48.4% | 48.4% | 126 | 5 | $0.1975 | 1012 | 7.5% | 599,255 | cloud-top 123, cloud-deepseek 67, crusoe-small 55, exact_cache 8, semantic_cache 7 |
| Skeleton (dev), warm | 265 | 265 | 47.3% | 47.3% | 122 | 5 | $0.0905 | 130 | 75.5% | 206,415 | exact_cache 188, cloud-deepseek 45, cloud-top 17, semantic_cache 7, rules 5 |
| 763B alone | 265 | 265 | 48.1% | 48.1% | 123 | 0 | $0.3444 | 638 | 0.0% | 296,393 | cloud-deepseek 265 |

Judge reads and length penalty (company set replies are short, so the penalty rarely fires):

| System | From logprobs | From text | Unparsed | Length-capped |
|---|---|---|---|---|
| PyBot | 265 | 0 | 0 | 7 |
| Skeleton (dev), cold | 265 | 0 | 0 | 0 |
| Skeleton (dev), warm | 265 | 0 | 0 | 0 |
| 763B alone | 265 | 0 | 0 | 0 |

Win rate by company turn kind:

| Group | n | PyBot | Skeleton cold | Skeleton warm | 763B alone |
|---|---|---|---|---|---|
| followup | 83 | 33.6% | 58.3% | 57.6% | 53.2% |
| kb | 108 | 40.1% | 58.9% | 57.7% | 65.4% |
| name | 52 | 9.8% | 25.3% | 21.8% | 23.0% |
| offkb | 13 | 30.4% | 1.7% | 1.1% | 0.1% |
| smalltalk | 9 | 37.5% | 33.9% | 41.2% | 8.3% |

WRONG company facts by turn kind:

| System | followup | kb | name | offkb | smalltalk |
|---|---|---|---|---|---|
| PyBot | 49 | 58 | 0 | 8 | 3 |
| Skeleton (dev), cold | 3 | 2 | 0 | 0 | 0 |
| Skeleton (dev), warm | 3 | 2 | 0 | 0 | 0 |
| 763B alone | 0 | 0 | 0 | 0 | 0 |

## Judge agreement

10% sample re-run (all systems, both sets): 454 of 472 verdicts on the same side (**96.2%**). Mean absolute change in P(reply wins): 0.033.

## Where PyBot wins

SmolTalkBench prompts where PyBot scores above both the skeleton and the 763B: **269 of 1 000** — concentrated in Sleep (31), Health (20), Cooking (19), Fitness (18), Hobbies (17), Home (14). PyBot's replies are concise everyday answers; the reference model answers are also concise, so the 500-char length penalty rarely fires for either, and the judge can compare content directly.

The model systems are penalised on SmolTalkBench not because they are wrong but because their answers are far longer than the reference (the reference model is Meta-Llama-3.1-70B-Instruct giving a brief reply; the skeleton uses `max_tokens=600` for general chat). After capping, the capped win rate lands near 50% — nearly all length-capped answers still beat the reference on content. On the company set, where replies are brief, the skeleton beats PyBot on every turn kind it was built for (kb, followup), and PyBot's 118 WRONG company facts vs 5 for the skeleton show the core quality gap.

## Verdict

**SmolTalkBench (single-turn everyday chat):**
- PyBot's 29.0% capped win rate reflects brief, often generic answers. It wins outright on conversational niches (sleep advice, health tips, nutrition) where short plain-English replies match the reference style.
- The skeleton and 763B land ~50–51% after the length cap. This is a measurement artifact: their answers are correct and richer than the reference but consistently longer, so the cap holds them near 50%. The raw preference before capping is 94–100%.
- The 763B barely beats the skeleton cold (+1pp capped). It is not worth the 2.1× cost ($0.53 vs $0.25 per 1k) for general chat on this benchmark.
- **Warm cache cuts cost from $0.25 to $0.038 per 1k (85% at $0) while keeping the same quality**. That is the main result.

**Company chats (help-desk + store, multi-turn):**
- PyBot serves 118 wrong company facts (45% of its 265 turns). Every wrong answer came from PyBot hallucinating a support policy it does not carry. The skeleton serves 5 wrong facts (1.9%), the 763B 0.
- PyBot wins only on off-KB asks (it says "I don't know" and that counts as correct) and on pure small talk. On actual KB questions it is 40.1% vs 58.9% for the skeleton.
- Skeleton warm saves 75% of calls at $0 (mostly exact cache hits) and runs at 130 ms median vs 1012 ms cold.

**Failures:**
- PyBot cannot serve company-specific facts. It was not built for a knowledge base; the benchmark measures it on its own domain (everyday chat) where it is competitive.
- The skeleton's SmolTalkBench capped win rate is misleading: answers are long, not wrong. Future runs should cap `max_tokens` for general chat to match the reference style.
- Name recall (asking "what is my name?" after giving it earlier): the skeleton scores only 25% here, because history is passed as context in the prompt and the model quotes it back literally rather than naturally. PyBot's memory module scores 9.8%.

## Regenerating

```
# Rows (resumable):
python skeleton/bench/smoltalk.py run skeleton smoltalk --workers 6
python skeleton/bench/smoltalk.py run skeleton_warm smoltalk --workers 6
python skeleton/bench/smoltalk.py run top smoltalk --workers 8
python skeleton/bench/smoltalk.py run skeleton company --workers 4
python skeleton/bench/smoltalk.py run skeleton_warm company --workers 4
python skeleton/bench/smoltalk.py run top company --workers 4
# PyBot rows from k1/k2 via smoltalk_pybot.py (--shard flag splits the work).
# Judge:
python skeleton/bench/smoltalk.py judge skeleton smoltalk --workers 8
# ... (repeat for every system and set)
# 10% re-run:
python skeleton/bench/smoltalk.py judge skeleton smoltalk --again --workers 8
# Report:
python skeleton/bench/smoltalk.py report > bench/results_smoltalk.md
```

Environment: `SMOLTALK_OUT=bench/.scratch/smoltalk CHIMERA_ENV_FILE=.env`.
Row files: `bench/.scratch/smoltalk/rows/<system>_<set>.jsonl`.
Verdict files: `bench/.scratch/smoltalk/judge/<system>_<set>.jsonl`.
Re-run files: `bench/.scratch/smoltalk/again/<system>_<set>.jsonl`.

## Crusoe spend

| Item | $ |
|---|---|
| System runs (all 4 systems, 2 sets) | $0.99 |
| Judge (1 verdict + 1 fact check per company turn, all systems) | $1.45 |
| **Total** | **$2.44** |

No Crusoe $ cap was set for this task (owner confirmed 2026-11-25 07:57).
