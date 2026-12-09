"""Small PostgreSQL access layer on the system libpq (no third-party driver needed).

All values are sent as bound parameters ($1, $2 ...) through PQexecParams, so user
input is never interpolated into SQL. Identifiers used by the admin CRUD engine come
only from static Python definitions.
"""
import ctypes
import ctypes.util
import datetime as dt
import json
import queue
from contextlib import contextmanager
from contextvars import ContextVar
from decimal import Decimal

_lib = ctypes.CDLL(ctypes.util.find_library("pq") or "libpq.so.5")
_P, _S, _I = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
for _name, _res, _args in [
    ("PQconnectdb", _P, [_S]), ("PQstatus", _I, [_P]), ("PQerrorMessage", _S, [_P]), ("PQfinish", None, [_P]),
    ("PQexec", _P, [_P, _S]), ("PQexecParams", _P, [_P, _S, _I, _P, ctypes.POINTER(_S), _P, _P, _I]),
    ("PQresultStatus", _I, [_P]), ("PQresultErrorMessage", _S, [_P]), ("PQresultErrorField", _S, [_P, _I]),
    ("PQntuples", _I, [_P]), ("PQnfields", _I, [_P]), ("PQfname", _S, [_P, _I]), ("PQftype", ctypes.c_uint, [_P, _I]),
    ("PQgetvalue", _S, [_P, _I, _I]), ("PQgetisnull", _I, [_P, _I, _I]), ("PQclear", None, [_P]),
    ("PQcmdTuples", _S, [_P]), ("PQtransactionStatus", _I, [_P]),
]:
    _fn = getattr(_lib, _name)
    _fn.restype, _fn.argtypes = _res, _args


class DBError(Exception):
    def __init__(self, message, sqlstate=""):
        super().__init__(message)
        self.sqlstate = sqlstate


class IntegrityError(DBError):
    """Constraint violation (unique, foreign key, check, not null)."""


def _array(text):
    """Parse a one-dimensional PostgreSQL text[] literal."""
    out, cur, quoted, was_quoted, i = [], "", False, False, 1
    if text == "{}":
        return out
    while i < len(text) - 1:
        c = text[i]
        if c == "\\":
            i += 1
            cur += text[i]
        elif c == '"':
            quoted, was_quoted = not quoted, True
        elif c == "," and not quoted:
            out.append(cur)
            cur, was_quoted = "", False
        else:
            cur += c
        i += 1
    if cur or was_quoted:
        out.append(cur)
    return out


def _ts(v):
    return dt.datetime.fromisoformat(v)


_CONVERT = {16: lambda v: v == "t", 20: int, 21: int, 23: int, 700: float, 701: float, 1700: Decimal,
            1082: dt.date.fromisoformat, 1114: _ts, 1184: _ts, 114: json.loads, 3802: json.loads, 1009: _array,
            17: lambda v: bytes.fromhex(v[2:])}


def _encode(v):
    if v is None:
        return None
    if isinstance(v, (bytes, bytearray)):
        return ("\\x" + bytes(v).hex()).encode()
    if isinstance(v, bool):
        v = "t" if v else "f"
    elif isinstance(v, dict):
        v = json.dumps(v, ensure_ascii=False, default=str)
    elif isinstance(v, (list, tuple)):
        v = "{" + ",".join('"' + str(x).replace("\\", "\\\\").replace('"', '\\"') + '"' for x in v) + "}"
    return str(v).replace("\x00", "").encode()


class Connection:
    def __init__(self, dsn):
        self.h = _lib.PQconnectdb(dsn.encode())
        if _lib.PQstatus(self.h) != 0:
            msg = _lib.PQerrorMessage(self.h).decode()
            _lib.PQfinish(self.h)
            self.h = None
            raise DBError(msg)
        # Timestamps are stored as timestamptz; show them (and evaluate current_date) in Egypt time.
        _lib.PQclear(_lib.PQexec(self.h, b"SET TIME ZONE 'Africa/Cairo'"))

    def _check(self, res):
        if _lib.PQresultStatus(res) not in (1, 2):
            msg = (_lib.PQresultErrorMessage(res) or _lib.PQerrorMessage(self.h) or b"").decode()
            state = (_lib.PQresultErrorField(res, ord("C")) or b"").decode()
            _lib.PQclear(res)
            raise (IntegrityError if state.startswith("23") else DBError)(msg, state)

    def script(self, sql):
        res = _lib.PQexec(self.h, sql.encode())
        self._check(res)
        _lib.PQclear(res)

    def run(self, sql, params=()):
        values = (_S * len(params))(*[_encode(p) for p in params])
        res = _lib.PQexecParams(self.h, sql.encode(), len(params), None, values, None, None, 0)
        self._check(res)
        try:
            cols = [(_lib.PQfname(res, c).decode(), _CONVERT.get(_lib.PQftype(res, c))) for c in range(_lib.PQnfields(res))]
            rows = []
            for r in range(_lib.PQntuples(res)):
                row = Row()
                for c, (name, conv) in enumerate(cols):
                    if _lib.PQgetisnull(res, r, c):
                        row[name] = None
                    else:
                        v = _lib.PQgetvalue(res, r, c).decode()
                        row[name] = conv(v) if conv else v
                rows.append(row)
            return rows, int(_lib.PQcmdTuples(res) or 0)
        finally:
            _lib.PQclear(res)

    def healthy(self):
        return self.h and _lib.PQstatus(self.h) == 0 and _lib.PQtransactionStatus(self.h) == 0

    def close(self):
        if self.h:
            _lib.PQfinish(self.h)
            self.h = None


class Row(dict):
    __getattr__ = dict.get


class Database:
    def __init__(self, dsn, size=5):
        self.dsn = dsn
        self._pool = queue.LifoQueue(maxsize=size)
        self._tx = ContextVar("tx", default=None)

    def close(self):
        """Close the idle pooled connections."""
        while not self._pool.empty():
            self._pool.get_nowait().close()

    @contextmanager
    def connection(self):
        current = self._tx.get()
        if current:
            yield current
            return
        try:
            conn = self._pool.get_nowait()
        except queue.Empty:
            conn = Connection(self.dsn)
        try:
            yield conn
        finally:
            if conn.healthy():
                try:
                    self._pool.put_nowait(conn)
                except queue.Full:
                    conn.close()
            else:
                conn.close()

    @contextmanager
    def transaction(self):
        if self._tx.get():
            yield
            return
        with self.connection() as conn:
            conn.run("BEGIN")
            token = self._tx.set(conn)
            try:
                yield
                conn.run("COMMIT")
            except BaseException:
                conn.run("ROLLBACK")
                raise
            finally:
                self._tx.reset(token)

    def all(self, sql, *params):
        with self.connection() as c:
            return c.run(sql, params)[0]

    def one(self, sql, *params):
        rows = self.all(sql, *params)
        return rows[0] if rows else None

    def val(self, sql, *params):
        row = self.one(sql, *params)
        return next(iter(row.values())) if row else None

    def execute(self, sql, *params):
        with self.connection() as c:
            return c.run(sql, params)[1]

    def script(self, sql):
        with self.connection() as c:
            c.script(sql)

    def insert(self, table, data, returning="id"):
        cols = ", ".join(data)
        marks = ", ".join(f"${i}" for i in range(1, len(data) + 1))
        return self.val(f"INSERT INTO {table} ({cols}) VALUES ({marks}) RETURNING {returning}", *data.values())

    def update(self, table, key, key_value, data):
        sets = ", ".join(f"{c} = ${i}" for i, c in enumerate(data, 1))
        return self.execute(f"UPDATE {table} SET {sets} WHERE {key} = ${len(data) + 1}", *data.values(), key_value)

    def migrate(self, directory):
        self.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, at timestamptz DEFAULT now())")
        done = {r["name"] for r in self.all("SELECT name FROM schema_migrations")}
        applied = []
        for path in sorted(directory.glob("*.sql")):
            if path.name not in done:
                with self.transaction():
                    self.script(path.read_text(encoding="utf-8"))
                    self.execute("INSERT INTO schema_migrations (name) VALUES ($1)", path.name)
                applied.append(path.name)
        return applied
