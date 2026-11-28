import re
import json
from pathlib import Path
from indic_transliteration import sanscript

def parse_time(ts_str):
    parts = ts_str.strip().split(':')
    if len(parts) == 3:
        h, m, s = parts
        return float(h)*3600 + float(m)*60 + float(s)
    elif len(parts) == 2:
        m, s = parts
        return float(m)*60 + float(s)
    return float(ts_str)

vtt_path = Path("storage/cache/subs.hi-orig.vtt")
content = vtt_path.read_text(encoding="utf-8")
blocks = re.split(r'\n\s*\n', content)
all_words = []

for b in blocks:
    m = re.search(r'(\d+:\d+:\d+\.\d+) --> (\d+:\d+:\d+\.\d+)', b)
    if not m:
        continue
    start_sec = parse_time(m.group(1))
    lines = [l.strip() for l in b.splitlines() if l.strip() and '-->' not in l and not l.startswith('WEBVTT') and not l.startswith('Kind:') and not l.startswith('Language:')]
    if not lines:
        continue
    clean_text = re.sub(r'</?c>', '', lines[-1])
    matches = list(re.finditer(r'(?:<(\d+:\d+:\d+\.\d+)>)?([^<\s]+)', clean_text))
    cur_t = start_sec
    for match in matches:
        ts = match.group(1)
        w = match.group(2).strip()
        if ts:
            cur_t = parse_time(ts)
        try:
            roman = sanscript.transliterate(w, sanscript.DEVANAGARI, sanscript.ITRANS)
            roman = roman.replace('aM', 'an').replace('I', 'i').replace('U', 'u').replace('A', 'aa').replace('T', 't').replace('D', 'd').capitalize()
        except Exception:
            roman = w.capitalize()
        all_words.append({
            'word': roman,
            'start': round(cur_t, 3),
            'end': round(cur_t + 0.35, 3),
            'probability': 0.95
        })

# Search for high energy moments with minimum 60s separation
duration = 28.0
video_duration = 4464.0
step = 5.0

KEYWORDS = {
    "bhai": 4.0, "yaar": 3.0, "arre": 3.5, "wait": 3.0, "police": 4.0,
    "gaadi": 3.0, "oh": 3.0, "kya": 2.0, "bhaag": 4.0, "dekho": 2.5,
    "mar": 3.0, "bach": 3.5, "clutch": 5.0, "no": 2.5, "omg": 4.0,
    "jaldi": 3.0, "thuk": 4.0, "khatarnak": 4.0, "ruk": 2.5, "speed": 3.5,
    "race": 4.0, "supercar": 4.0
}

candidates = []
t = 10.0
while t + duration <= video_duration:
    t_end = t + duration
    words_in_window = [w for w in all_words if t <= w["start"] <= t_end]
    score = len(words_in_window) * 0.5
    for w in words_in_window:
        lw = w["word"].lower().strip("!?,.")
        for kw, kw_score in KEYWORDS.items():
            if kw in lw:
                score += kw_score
    candidates.append({
        "start": round(t, 2),
        "end": round(t_end, 2),
        "score": round(score, 2),
        "words": words_in_window
    })
    t += step

candidates.sort(key=lambda x: x["score"], reverse=True)

# Select 5 non-overlapping
selected = []
for c in candidates:
    if len(selected) >= 5:
        break
    overlap = False
    for s in selected:
        if not (c["end"] <= s["start"] or c["start"] >= s["end"]):
            overlap = True
            break
    if not overlap:
        selected.append(c)

selected.sort(key=lambda x: x["start"])

VIRAL_HOOKS = [
    "BHAI YE KYA THA!",
    "SUPERCAR TAKKAR CLUTCH",
    "KHATARNAK DRIFT SCENE",
    "POLICE WALE PEECHE PADE",
    "LAST SECOND CRAZY SURVIVAL"
]

final_moments = []
for idx, m in enumerate(selected, start=1):
    rel_words = []
    for w in m["words"]:
        rel_words.append({
            "word": w["word"],
            "start": max(0.0, round(w["start"] - m["start"], 3)),
            "end": max(0.1, round(w["end"] - m["start"], 3)),
            "probability": w.get("probability", 1.0)
        })
    # build 2-3 word chunks
    chunks = []
    i = 0
    chunk_size = 3
    while i < len(rel_words):
        grp = rel_words[i:i+chunk_size]
        txt = " ".join([w["word"] for w in grp])
        chunks.append({
            "text": txt,
            "start": grp[0]["start"],
            "end": grp[-1]["end"]
        })
        i += chunk_size
    
    hook = VIRAL_HOOKS[idx - 1]
    final_moments.append({
        "clip_id": idx,
        "start_time": m["start"],
        "end_time": m["end"],
        "duration_seconds": duration,
        "hook_heading": hook,
        "score": m["score"],
        "chunks_3s": chunks
    })

cache_dir = Path("storage/cache/SUPERCAR_RACING")
cache_dir.mkdir(parents=True, exist_ok=True)
moments_path = cache_dir / "moments.json"
with open(moments_path, "w", encoding="utf-8") as f:
    json.dump(final_moments, f, indent=2)

print(f"Exported {len(final_moments)} approved viral moments to {moments_path}")
for m in final_moments:
    print(f"Clip #{m['clip_id']}: {m['start_time']}s - {m['end_time']}s | Hook: {m['hook_heading']} | Score: {m['score']}")
