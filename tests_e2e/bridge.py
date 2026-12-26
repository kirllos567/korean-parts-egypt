"""Test-only HTTP bridge: executes the subset of PostgREST calls the site uses against local Postgres, as the real anon/authenticated roles."""
import json, os, re, sys, pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, "/home/claude/korean-parts-egypt/legacy-flask")
from app.db import Database, DBError
DB = Database("postgresql://kp:kp_local_pw@127.0.0.1:5432/kp_e2e", size=2)
ID = re.compile(r"^[a-z_][a-z0-9_]*$")
OPS = {"=", "<>", ">", ">=", "<", "<=", "like", "ilike", "is", "in"}

def role_prelude(conn_run, token):
    if token:
        conn_run("SET LOCAL ROLE authenticated"); conn_run("SELECT set_config('request.jwt.claim.sub', $1, true)", (token,))
    else:
        conn_run("SET LOCAL ROLE anon")

def where(s, params):
    parts = []
    for col, op, v in s["f"]:
        assert ID.match(col) and op in OPS
        if op == "is": parts.append(f"{col} is null" if v is None else f"{col} is {'true' if v else 'false'}")
        elif op == "in": params.extend(v); parts.append(f"{col}::text = any(array[{','.join('$%d' % (len(params) - len(v) + i + 1) for i in range(len(v)))}])" if v else "false")
        else: params.append(v); parts.append(f"{col} {op} ${len(params)}")
    for o in s["ors"]:
        alts = []
        for term in o.split(","):
            col, op, val = term.split(".", 2); assert ID.match(col) and op in ("ilike", "like", "eq")
            params.append(val); alts.append(f"{col} {'=' if op == 'eq' else op} ${len(params)}")
        parts.append("(" + " or ".join(alts) + ")")
    return (" where " + " and ".join(parts)) if parts else ""

def table_call(s):
    t = s["table"]; assert ID.match(t)
    params = []; op = s["op"]
    cols = s.get("cols", "*"); assert re.match(r"^[a-z_,\* ]+$", cols)
    ret = s.get("ret") or "*"
    if op == "select":
        w = where(s, params); sql = f"select {cols} from {t}{w}"
        if s["order"]: sql += " order by " + ", ".join(f"{c} {d}" for c, d in s["order"] if ID.match(c))
        if s.get("limit") is not None: sql += f" limit {int(s['limit'])}"
        if s.get("offset"): sql += f" offset {int(s['offset'])}"
        count = None
        if s["count"]: count = DB.val(f"select count(*) from {t}{where(s, [])}" if not s["f"] and not s["ors"] else f"select count(*) from {t}{w}", *params)
        rows = [] if s["head"] else json_rows(sql, params)
        return rows, count
    vals = s.get("values"); many = vals if isinstance(vals, list) else [vals] if vals is not None else []
    if op in ("insert", "upsert"):
        out = []
        for v in many:
            keys = list(v); p = [json.dumps(x) if isinstance(x, (list, dict)) and not isinstance(x, list) else x for x in v.values()]
            ph = ", ".join(f"${i+1}" for i in range(len(keys)))
            conflict = "" if op == "insert" else " on conflict (key) do update set " + ", ".join(f"{k}=excluded.{k}" for k in keys if k != "key")
            sql = f"insert into {t} ({', '.join(keys)}) values ({ph}){conflict} returning {ret}"
            out += json_rows(sql, p, listify=True)
        return out, None
    if op == "update":
        keys = list(vals); params.extend(vals.values()); sets = ", ".join(f"{k} = ${i+1}" for i, k in enumerate(keys)); assert all(ID.match(k) for k in keys)
        return json_rows(f"update {t} set {sets}{where(s, params)} returning {ret}", params), None
    if op == "delete":
        return json_rows(f"delete from {t}{where(s, params)} returning {ret}", params), None

def json_rows(sql, params, listify=False):
    ps = [("{" + ",".join('"' + str(x).replace('"', '\\"') + '"' for x in p) + "}") if isinstance(p, list) else p for p in params]
    return DB.val(f"with t as ({sql}) select coalesce(json_agg(t), '[]'::json) from t", *ps)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, obj):
        b = json.dumps(obj, default=str).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("access-control-allow-origin", "*"); self.send_header("access-control-allow-headers", "*"); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self): self._send({})
    def do_GET(self):
        import mimetypes
        rel = self.path.split("?")[0].lstrip("/") or "index.html"
        if rel.endswith("/"): rel += "index.html"
        f = (pathlib.Path(__file__).resolve().parent.parent / "docs" / rel).resolve()
        if not str(f).startswith(str(pathlib.Path(__file__).resolve().parent.parent / "docs")) or not f.is_file():
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("content-type", mimetypes.guess_type(str(f))[0] or "application/octet-stream"); self.end_headers(); self.wfile.write(f.read_bytes())
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        token = body.get("token"); k = body["kind"]
        try:
            if k == "login":
                row = DB.one("select id from auth.users where email=$1 and password=$2", body["email"], body["password"])
                return self._send({"token": str(row["id"]), "user": {"id": str(row["id"]), "email": body["email"]}} if row else {"error": "bad"})
            if k == "session":
                row = DB.one("select id,email from auth.users where id::text=$1", token) if token else None
                return self._send({"user": {"id": str(row["id"]), "email": row["email"]} if row else None})
            with DB.transaction():
                with DB.connection() as c:
                    role_prelude(c.run, token)
                    c.run("SELECT set_config('request.headers', $1, true)", (json.dumps({"user-agent": self.headers.get("user-agent"), "x-forwarded-for": "41.32.5.6, 1.1.1.1"}),))
                    if k == "rpc":
                        args = body.get("args") or {}
                        names = list(args); ps = [json.dumps(a) if isinstance(a, (dict, list)) else a for a in args.values()]
                        types = {"p": "::jsonb", "rows": "::jsonb"}
                        sql = f"select {body['fn']}({', '.join(f'{n} => ${i+1}{types.get(n, chr(0)).replace(chr(0), '')}' for i, n in enumerate(names))}) as r"
                        assert ID.match(body["fn"])
                        r = DB.val(sql, *ps); return self._send({"data": r, "error": None})
                    s = body["s"]; rows, count = table_call(s)
                    if s["single"]:
                        if len(rows) != 1 and s["single"] == "one": return self._send({"data": None, "error": {"message": "no rows"}})
                        return self._send({"data": rows[0] if rows else None, "error": None})
                    return self._send({"data": rows, "error": None, "count": count})
        except DBError as e:
            return self._send({"data": None, "error": {"message": str(e)}})
        except Exception as e:
            return self._send({"data": None, "error": {"message": "bridge: " + repr(e)}})

ThreadingHTTPServer(("127.0.0.1", 8099), H).serve_forever()
