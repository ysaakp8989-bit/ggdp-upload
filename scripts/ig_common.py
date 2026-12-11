"""메타 그래프 API 공통 함수 (표준 라이브러리만 사용)."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

GRAPH = "https://graph.facebook.com/v23.0"
REPO = os.environ.get("GITHUB_REPOSITORY", "ysaakp8989-bit/ggdp-upload")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")


def raw_url(path):
    if path.startswith("http"):
        return path
    return f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{urllib.parse.quote(path)}"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def token_for(acc):
    """계정의 토큰을 시크릿에서 읽는다. 워크플로가 SECRETS_JSON(전체 시크릿)을 넘기므로
    계정을 늘릴 때 워크플로 파일을 고칠 필요가 없다."""
    name = acc["token_secret"]
    if os.environ.get(name):
        return os.environ[name]
    try:
        return json.loads(os.environ.get("SECRETS_JSON", "{}")).get(name, "")
    except ValueError:
        return ""


def load_accounts():
    with open(os.path.join(ROOT, "accounts.json"), encoding="utf-8") as f:
        return json.load(f)["accounts"]


def graph(method, path, token, params=None):
    params = dict(params or {})
    params["access_token"] = token
    data = None
    url = f"{GRAPH}/{path.lstrip('/')}"
    if method == "GET":
        url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            msg = json.loads(body).get("error", {}).get("message", body)
        except ValueError:
            msg = body
        raise RuntimeError(f"Graph API {e.code}: {msg}") from None


def find_ig_account(token, username):
    """토큰으로 볼 수 있는 페이지들에서 username과 같은 인스타 계정을 찾는다.
    반환: (ig_user_id, 찾은 계정 이름 목록)"""
    res = graph("GET", "me/accounts", token,
                {"fields": "name,instagram_business_account{id,username}", "limit": 100})
    seen = []
    for page in res.get("data", []):
        ig = page.get("instagram_business_account")
        if not ig:
            seen.append(f"(페이지 '{page.get('name')}': 연결된 인스타 비즈니스 계정 없음)")
            continue
        seen.append(f"페이지 '{page.get('name')}' → @{ig.get('username')}")
        if ig.get("username", "").lower() == username.lower():
            return ig["id"], seen
    if not res.get("data"):
        seen.append("(토큰으로 보이는 페이스북 페이지가 없음)")
    return None, seen
