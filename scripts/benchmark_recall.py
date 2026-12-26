"""Measure in-memory recall only, on generated facts and receipts. No saves or network."""
from statistics import median
from time import perf_counter

from dm_engine.campaign_recall import recall


def history(count):
    beats = [dict(beat_id=f"b{i}",
                  description=f"Market porter counts {i} baskets of grain near the west quay.",
                  party_fact=dict(kind="testimony", source="Porter", terms=["porter", "market", "grain"]))
             for i in range(count)]
    beats[0]["description"] = "The lapis is missing."
    receipts = {str(i): dict(revision=i, operations=[dict(method="record_narrative_beat", args=[beat])],
                             results=[beat]) for i, beat in enumerate(beats, 1)}
    return dict(campaign_id="campaign_bench", revision=count, narrative_beats=beats,
                turn_receipts=receipts)


def benchmark(count, query, repetitions=7):
    state = history(count)
    samples = []
    for _ in range(repetitions):
        start = perf_counter()
        page = recall(state, query)
        samples.append(1000 * (perf_counter() - start))
        expected = 1 if query == "lapis" else count
        if page["facts"][0]["committed_revision"] != expected:
            raise ValueError("Benchmark retrieved the wrong account")
    return median(samples)


if __name__ == "__main__":
    print("Facts | Query | Median ms")
    for n in (100, 1000, 10000):
        for term in ("lapis", "porter"):
            print(f"{n} | {term} | {benchmark(n, term):.2f}")
