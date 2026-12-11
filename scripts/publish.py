"""인스타 릴스 게시: queue.json에서 시각이 지난 scheduled 항목을 올리고 결과를 적는다.
사용: python3 scripts/publish.py [--id 항목id] [--dry-run]"""
import argparse
import datetime as dt
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ig_common import ROOT, graph, find_ig_account, load_accounts, raw_url, token_for  # noqa: E402

QUEUE = os.path.join(ROOT, "queue.json")


def now():
    return dt.datetime.now(dt.timezone.utc)


def publish_one(post, accounts, dry):
    acc = accounts.get(post["account"])
    if not acc:
        raise RuntimeError(f"accounts.json에 없는 계정: {post['account']}")
    token = token_for(acc)
    if not token:
        raise RuntimeError(f"시크릿 {acc['token_secret']} 이 비어 있음")
    ig_id, seen = find_ig_account(token, acc["instagram_username"])
    if not ig_id:
        raise RuntimeError(f"토큰의 계정이 @{acc['instagram_username']} 가 아님. 보이는 계정: {seen}")

    params = {
        "media_type": "REELS",
        "video_url": raw_url(post["video"]),
        "caption": post.get("caption", ""),
        "share_to_feed": "true" if post.get("share_to_feed", True) else "false",
    }
    if post.get("thumb"):
        params["cover_url"] = raw_url(post["thumb"])
    m = post.get("music") or {}
    if m.get("audio_id"):
        params["audio_configuration"] = json.dumps({
            "audio_id": str(m["audio_id"]),
            "audio_volume": int(m.get("audio_volume", 100)),
            "video_volume": int(m.get("video_volume", 100)),
        })
    if dry:
        print("[시험] 보낼 값:", {k: v for k, v in params.items() if k != "caption"})
        return None

    cid = graph("POST", f"{ig_id}/media", token, params)["id"]
    for _ in range(60):  # 최대 약 10분
        st = graph("GET", cid, token, {"fields": "status_code,status"})
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"영상 처리 실패: {st.get('status')}")
        time.sleep(10)
    else:
        raise RuntimeError("영상 처리가 10분 안에 끝나지 않음")
    mid = graph("POST", f"{ig_id}/media_publish", token, {"creation_id": cid})["id"]
    link = graph("GET", mid, token, {"fields": "permalink"}).get("permalink", "")
    return mid, link


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    with open(QUEUE, encoding="utf-8") as f:
        q = json.load(f)
    accounts = load_accounts()
    changed, failed = False, False
    for post in q["posts"]:
        if post.get("status") != "scheduled":
            continue
        if a.id and post.get("id") != a.id:
            continue
        due = dt.datetime.fromisoformat(post["publish_at"])
        if due.tzinfo is None:
            raise SystemExit(f"{post['id']}: publish_at에 시간대가 없음")
        if due > now() and not a.id:
            continue
        print(f"== {post['id']} (@{post['account']}, 예정 {post['publish_at']})")
        try:
            res = publish_one(post, accounts, a.dry_run)
            if res:
                post["status"], post["media_id"], post["permalink"] = "published", res[0], res[1]
                post["published_at"] = now().isoformat(timespec="seconds")
                post.pop("error", None)
                print(f"[성공] {res[1]}")
                changed = True
        except Exception as e:  # noqa: BLE001
            post["status"], post["error"] = "failed", str(e)
            post["failed_at"] = now().isoformat(timespec="seconds")
            print(f"[실패] {e}")
            changed = failed = True
    if changed and not a.dry_run:
        with open(QUEUE, "w", encoding="utf-8") as f:
            json.dump(q, f, ensure_ascii=False, indent=2)
            f.write("\n")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
