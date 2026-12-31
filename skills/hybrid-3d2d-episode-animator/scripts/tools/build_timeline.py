#!/usr/bin/env python3
"""
build_timeline.py — merge a SCENE PLAN with WORD TIMINGS into timeline.json.

  python3 tools/build_timeline.py plan.json words.json --out public/timeline.json

plan.json (written by the agent):
{
  "meta": {"title":"...","episode":1,"lang":"ar","orientation":"16:9","fps":30,"captionMode":"phrase",
           "speakerColors":{"سامي":"#FFD84D"}},
  "pacing": "episode",                       # "episode" (slow) | "short" (reference-fast)
  "scenes": [
     {"id":"s01","template":"establishing-push","text":"first words of the scene ...",
      "shot": { ...partial Shot fields: kind,cam,characters,props,ui,grade,transitionIn... },
      "speaker": "سامي"}                      # optional, for dialogue captions
  ]
}

Rules implemented (see references/storytelling.md):
 - A scene STARTS at the start time of its first spoken word (minus lead_in) and ENDS at the
   start of the next scene's first word (+ hold) -> every visual change lands on a word boundary.
 - Min/max shot length are enforced from PACING; too-long scenes get an auto "re-frame" split
   (same template, camera pushes further) so something changes at least every `maxShot` s.
 - Caption cues are built from sentence/word timings and keep per-word timing for word mode.
"""
import argparse, json, re, copy

PACING = {
    "short":   dict(lead_in=0.00, hold=0.10, min_shot=0.8, max_shot=4.0),
    "episode": dict(lead_in=0.25, hold=0.45, min_shot=2.0, max_shot=12.0),
}
NORM = re.compile(r"[^\w\u0600-\u06FF]+", re.UNICODE)


def norm(s):
    return NORM.sub("", s).lower()


def find_start(words, text, cursor):
    """index of the first word of `text` at/after cursor (fuzzy: first 2 normalised words)."""
    toks = [norm(t) for t in text.split() if norm(t)][:2]
    for i in range(cursor, len(words)):
        if norm(words[i]["w"]) == toks[0] and (len(toks) < 2 or (i + 1 < len(words) and norm(words[i + 1]["w"]) == toks[1])):
            return i
    return cursor  # fallback: continue from cursor


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"); ap.add_argument("words")
    ap.add_argument("--out", default="timeline.json")
    a = ap.parse_args()
    plan = json.load(open(a.plan, encoding="utf-8"))
    W = json.load(open(a.words, encoding="utf-8"))
    words, total = W["words"], W["duration"]
    P = PACING[plan.get("pacing", "episode")]

    starts, cur = [], 0
    for sc in plan["scenes"]:
        i = find_start(words, sc["text"], cur)
        starts.append(i)
        cur = i + 1

    shots, cues = [], []
    for k, sc in enumerate(plan["scenes"]):
        s = max(0.0, words[starts[k]]["s"] - (P["lead_in"] if k else 0))
        e = (words[starts[k + 1]]["s"] - P["lead_in"] + P["hold"]) if k + 1 < len(starts) else total + 0.8
        e = max(e, s + P["min_shot"])
        base = {"id": sc["id"], "template": sc["template"], "kind": "room"}
        base.update(sc.get("shot", {}))
        # split overlong scenes
        n = max(1, int((e - s) // P["max_shot"] + (1 if (e - s) % P["max_shot"] > P["min_shot"] else 0)))
        for j in range(n):
            sh = copy.deepcopy(base)
            sh["id"] = f'{sc["id"]}{"" if n == 1 else "." + str(j + 1)}'
            sh["start"] = round(s + (e - s) * j / n, 3)
            sh["end"] = round(s + (e - s) * (j + 1) / n, 3)
            if j > 0:
                sh["transitionIn"] = {"type": "cut", "dur": 0}
            shots.append(sh)

        # cues: group this scene's words into sentences
        j0, j1 = starts[k], (starts[k + 1] if k + 1 < len(starts) else len(words))
        chunk = []
        for wd in words[j0:j1]:
            chunk.append(wd)
            if re.search(r"[.!?؟…]$", wd["w"]) or len(chunk) >= 9:
                cues.append({"start": chunk[0]["s"], "end": chunk[-1]["e"] + 0.25, "text": " ".join(x["w"] for x in chunk),
                             "speaker": sc.get("speaker"), "words": chunk})
                chunk = []
        if chunk:
            cues.append({"start": chunk[0]["s"], "end": chunk[-1]["e"] + 0.25, "text": " ".join(x["w"] for x in chunk),
                         "speaker": sc.get("speaker"), "words": chunk})

    meta = dict(plan["meta"]); meta["duration"] = round(shots[-1]["end"], 3)
    json.dump({"meta": meta, "shots": shots, "cues": cues, "audio": plan.get("audio", {})},
              open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(shots)} shots, {len(cues)} cues, {meta['duration']}s -> {a.out}")


if __name__ == "__main__":
    main()
