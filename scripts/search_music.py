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
items = res.get("audio") or res.get("data") or []
print(f"결과 {len(items)}개")
if not items:
    print(str(res)[:500])
os.makedirs("previews", exist_ok=True)
want = set(filter(None, os.environ.get("DOWNLOAD_IDS", "").split(",")))
for t in items[:25]:
    sec = int(t.get("duration_in_ms", 0)) // 1000
    print(f"{t.get('audio_id')}\t{t.get('title')}\t{t.get('display_artist')}\t{sec}s\t{t.get('download_url', '')}")
    if str(t.get("audio_id")) in want and t.get("download_url"):
        import urllib.request
        dst = f"previews/{t.get('audio_id')}.src"
        urllib.request.urlretrieve(t["download_url"], dst)
        os.system(f"ffmpeg -loglevel error -y -i {dst} -t 60 -c:a libmp3lame -b:a 128k previews/{t.get('audio_id')}.mp3 && rm {dst}")
import urllib.request as _u
for aid in want:
    if os.path.exists(f"previews/{aid}.mp3"):
        continue
    try:
        meta = graph("GET", aid, token, {"user_id": ig_id})
        url = meta.get("download_url") or (meta.get("audio") or [{}])[0].get("download_url")
        if not url:
            print(f"{aid}: 미리 듣기 주소 없음 {str(meta)[:200]}")
            continue
        _u.urlretrieve(url, f"previews/{aid}.src")
        os.system(f"ffmpeg -loglevel error -y -i previews/{aid}.src -t 60 -c:a libmp3lame -b:a 128k previews/{aid}.mp3 && rm previews/{aid}.src")
        print(f"{aid}: 미리 듣기 받음")
    except Exception as e:
        print(f"{aid}: 실패 {e}")
