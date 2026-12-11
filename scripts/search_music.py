"""인스타 음악 검색: 제목/키워드로 audio_id를 찾는다. 사용: python3 scripts/search_music.py 계정 검색어"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ig_common import graph, find_ig_account, load_accounts, token_for  # noqa: E402

key, query = sys.argv[1], " ".join(sys.argv[2:])
acc = load_accounts()[key]
token = token_for(acc)
ig_id, _ = find_ig_account(token, acc["instagram_username"])
params = {"audio_type": "music", "user_id": ig_id}
if query:
    params["search_query"] = query
res = graph("GET", "ig_audio", token, params)
print(f"결과 {len(res.get('data', []))}개")
if not res.get("data"):
    print(str(res)[:500])
for t in res.get("data", [])[:25]:
    sec = int(t.get("duration_in_ms", 0)) // 1000
    print(f"{t.get('audio_id')}\t{t.get('title')}\t{t.get('display_artist')}\t{sec}s\t{t.get('download_url', '')}")
