// TEST DOUBLE for @supabase/supabase-js: speaks to bridge.py, which runs the real schema on a local Postgres
// under the real anon/authenticated roles. Only used by the end-to-end test, never shipped.
const BRIDGE = "/q";
let token = localStorage.getItem("fake_token") || null;
async function call(body) {
  const r = await fetch(BRIDGE, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ ...body, token }) });
  return await r.json();
}
class Q {
  constructor(table) { this.s = { table, op: "select", cols: "*", f: [], ors: [], order: [], single: null, count: false, head: false }; }
  select(cols = "*", o = {}) { if (this.s.op === "select") this.s.cols = cols; else this.s.ret = cols; this.s.count = !!o.count; this.s.head = !!o.head; return this; }
  insert(v) { this.s.op = "insert"; this.s.values = v; return this; }
  update(v) { this.s.op = "update"; this.s.values = v; return this; }
  upsert(v) { this.s.op = "upsert"; this.s.values = v; return this; }
  delete() { this.s.op = "delete"; return this; }
  _f(c, op, v) { this.s.f.push([c, op, v]); return this; }
  eq(c, v) { return this._f(c, "=", v); } neq(c, v) { return this._f(c, "<>", v); } gt(c, v) { return this._f(c, ">", v); } gte(c, v) { return this._f(c, ">=", v); }
  lt(c, v) { return this._f(c, "<", v); } lte(c, v) { return this._f(c, "<=", v); } like(c, v) { return this._f(c, "like", v); } ilike(c, v) { return this._f(c, "ilike", v); }
  is(c, v) { return this._f(c, "is", v); } in(c, v) { return this._f(c, "in", v); }
  or(s) { this.s.ors.push(s); return this; }
  order(c, o = {}) { this.s.order.push([c, o.ascending === false ? "desc" : "asc"]); return this; }
  limit(n) { this.s.limit = n; return this; } range(a, b) { this.s.offset = a; this.s.limit = b - a + 1; return this; }
  single() { this.s.single = "one"; return this; } maybeSingle() { this.s.single = "maybe"; return this; }
  then(res, rej) { return call({ kind: "table", s: this.s }).then((r) => res(r), rej); }
}
export function createClient() {
  return {
    from: (t) => new Q(t),
    rpc: (fn, args) => call({ kind: "rpc", fn, args }),
    auth: {
      async getSession() { const r = await call({ kind: "session" }); return { data: { session: r.user ? { user: r.user } : null } }; },
      async signInWithPassword({ email, password }) { const r = await call({ kind: "login", email, password }); if (r.token) { token = r.token; localStorage.setItem("fake_token", token); } return r.token ? { data: r, error: null } : { data: null, error: { message: "bad" } }; },
      async signOut() { token = null; localStorage.removeItem("fake_token"); return {}; },
    },
    storage: { from: () => ({ upload: async () => ({ error: null }), getPublicUrl: (n) => ({ data: { publicUrl: "https://example.test/" + n } }) }) },
  };
}
