"""토큰 점검: 계정마다 시크릿의 토큰이 accounts.json의 인스타 계정을 가리키는지 확인한다.
토큰 값은 출력하지 않는다."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ig_common import graph, find_ig_account, load_accounts  # noqa: E402

ok = True
for key, acc in load_accounts().items():
    want = acc["instagram_username"]
    token = os.environ.get(acc["token_secret"], "")
    if not token:
        print(f"[실패] {key}: 시크릿 {acc['token_secret']} 이 비어 있음")
        ok = False
        continue
    try:
        me = graph("GET", "me", token, {"fields": "name"})
        dbg = graph("GET", "debug_token", token, {"input_token": token}).get("data", {})
        ig_id, seen = find_ig_account(token, want)
    except RuntimeError as e:
        print(f"[실패] {key}: {e}")
        ok = False
        continue
    exp = dbg.get("expires_at", 0)
    exp_txt = "만료 없음" if not exp else __import__("datetime").datetime.utcfromtimestamp(exp).strftime("%Y-%m-%d (UTC)")
    print(f"- {key}: 페이스북 사용자 {me.get('name')} / 보이는 인스타 계정 {seen} / 토큰 만료 {exp_txt}")
    print(f"  권한: {', '.join(dbg.get('scopes', []))}")
    if ig_id:
        print(f"[성공] {key}: 토큰이 @{want} (id {ig_id}) 를 읽음")
    else:
        print(f"[실패] {key}: 토큰으로 @{want} 를 찾지 못함. 이 토큰만 다시 만들어야 함")
        ok = False

sys.exit(0 if ok else 1)
