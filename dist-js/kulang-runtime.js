/* ============================================================
 * kulang-runtime.js  --  KULANG runtime (JS port, ESM module).
 * Extracted from the canonical REPL. Tokenizer + parser + evaluator.
 * Public API:
 *     import { run, Interp } from './kulang-runtime.js';
 *     const out = run('core.observe("hello")');
 * --
 * Anchor: https://github.com/janus893/OhMyG0D
 * Charter: razor.cut needs a reason, ritual.seal needs a proof.
 * Noise is external. Action is kernel.
 * ============================================================ */

/* =============================================================
   KÛLANG — JS port (subset of canonical Python interpreter)
   ============================================================= */

// ---------- Tokenizer ----------
const KEYWORDS = new Set(["spell","cut","seal","summon","ritual","if","then","else","when","not","true","false","nil","invoke"]);
function tokenize(src){
  const toks = []; let i=0, line=1, col=1;
  const push = (type, value) => toks.push({type, value, line, col});
  while (i < src.length){
    const c = src[i];
    if (c === '\n'){ line++; col=1; i++; continue; }
    if (c === ' ' || c === '\t' || c === '\r'){ i++; col++; continue; }
    if (c === '#'){ while (i<src.length && src[i] !== '\n') i++; continue; }
    if (c === '"' || c === "'"){
      const q = c; let s=""; i++; col++;
      while (i<src.length && src[i] !== q){
        if (src[i] === '\\' && i+1 < src.length){
          const n = src[i+1];
          const esc = { n:"\n", t:"\t", r:"\r", "\\":"\\", "'":"'", '"':'"' };
          s += esc[n] || n; i+=2; col+=2;
        } else { s += src[i]; i++; col++; }
      }
      if (src[i] !== q) throw new Error(`unterminated string @${line}:${col}`);
      i++; col++; push("STR", s); continue;
    }
    if (/[0-9]/.test(c)){
      let j=i; while (j<src.length && /[0-9.]/.test(src[j])) j++;
      const num = src.slice(i,j); push("NUM", num.includes(".")?parseFloat(num):parseInt(num,10));
      col += (j-i); i=j; continue;
    }
    // pipe
    if (c === '|' && src[i+1] === '>'){ push("PIPE", "|>"); i+=2; col+=2; continue; }
    // compare two-char
    const two = src.slice(i,i+2);
    if (["<=",">=","==","!="].includes(two)){ push("CMP", two); i+=2; col+=2; continue; }
    if ("+-*/%".includes(c)){ push("OP", c); i++; col++; continue; }
    if ("<>".includes(c)){ push("CMP", c); i++; col++; continue; }
    if ("(){}[],".includes(c)){ push("PUNCT", c); i++; col++; continue; }
    if (c === ':'){ push("PUNCT", c); i++; col++; continue; }
    if (c === '='){ push("EQ", "="); i++; col++; continue; }
    // sigil-prefixed or identifier
    if (/[@$~&_a-zA-Z]/.test(c)){
      let j=i; while (j<src.length && /[@$~&_a-zA-Z0-9.]/.test(src[j])) j++;
      const id = src.slice(i,j);
      if (id.startsWith("&")) push("SYM", id.slice(1));
      else if (KEYWORDS.has(id)) push("KW", id);
      else if (id === "true") push("BOOL", true);
      else if (id === "false") push("BOOL", false);
      else if (id === "nil") push("NIL", null);
      else push("IDENT", id);
      col += (j-i); i=j; continue;
    }
    throw new Error(`unexpected char '${c}' @${line}:${col}`);
  }
  push("EOF", null);
  return toks;
}

// ---------- Parser ----------
function parse(tokens){
  let p = 0;
  const peek = (k=0) => tokens[p+k];
  const eat = (type, value) => {
    const t = peek();
    if (t.type !== type || (value !== undefined && t.value !== value))
      throw new Error(`parse: expected ${type}${value!==undefined?"="+value:""}, got ${t.type}=${JSON.stringify(t.value)} @${t.line}:${t.col}`);
    p++; return t;
  };
  const match = (type, value) => {
    const t = peek();
    if (t.type === type && (value === undefined || t.value === value)){ p++; return t; }
    return null;
  };

  function program(){
    const stmts = [];
    while (peek().type !== "EOF") stmts.push(statement());
    return { type:"Program", body: stmts };
  }
  function statement(){
    // spell name(params) { body }
    if (peek().type === "KW" && peek().value === "spell") return spellDecl();
    if (peek().type === "KW" && peek().value === "seal") return sealDecl();
    if (peek().type === "KW" && peek().value === "summon") { eat("KW","summon"); return assignment(); }
    if (peek().type === "KW" && peek().value === "cut") return cutStmt();
    // assignment: IDENT = expr
    if (peek().type === "IDENT" && peek(1).type === "EQ") return assignment();
    return { type:"ExprStmt", expr: expression() };
  }
  function sealDecl(){
    eat("KW","seal");
    const name = eat("IDENT").value;
    eat("EQ");
    const value = expression();
    return { type:"Seal", name, value };
  }
  function assignment(){
    const name = eat("IDENT").value;
    eat("EQ");
    const value = expression();
    return { type:"Assign", name, value };
  }
  function spellDecl(){
    eat("KW","spell");
    let name = null;
    if (peek().type === "IDENT"){ name = eat("IDENT").value; }
    eat("PUNCT","(");
    const params = [];
    if (peek().type !== "PUNCT" || peek().value !== ")"){
      params.push(eat("IDENT").value);
      while (match("PUNCT",",")) params.push(eat("IDENT").value);
    }
    eat("PUNCT",")");
    // optional cooldown decorator @cd(seconds)
    let cd = null;
    if (peek().type === "IDENT" && peek().value === "@cd"){
      eat("IDENT");
      eat("PUNCT","(");
      cd = expression();
      eat("PUNCT",")");
    }
    eat("PUNCT","{");
    const body = [];
    while (!(peek().type === "PUNCT" && peek().value === "}")){
      body.push(statement());
    }
    eat("PUNCT","}");
    return { type:"Spell", name, params, body, cooldown: cd };
  }
  function cutStmt(){
    eat("KW","cut");
    const value = expression();
    return { type:"Cut", value };
  }
  function expression(){ return pipe(); }
  function pipe(){
    let left = compare();
    while (peek().type === "PIPE"){
      eat("PIPE");
      const right = compare();
      // x |> f       => call(f, [x])
      // x |> f(a,b)  => call(f, [x, a, b])
      if (right.type === "Call"){
        left = { type:"Call", callee: right.callee, args: [left, ...right.args] };
      } else {
        left = { type:"Call", callee: right, args: [left] };
      }
    }
    return left;
  }
  function compare(){
    let left = add();
    while (peek().type === "CMP"){
      const op = eat("CMP").value;
      const right = add();
      left = { type:"Bin", op, left, right };
    }
    return left;
  }
  function add(){
    let left = mul();
    while (peek().type === "OP" && (peek().value === "+" || peek().value === "-")){
      const op = eat("OP").value;
      const right = mul();
      left = { type:"Bin", op, left, right };
    }
    return left;
  }
  function mul(){
    let left = unary();
    while (peek().type === "OP" && (peek().value === "*" || peek().value === "/" || peek().value === "%")){
      const op = eat("OP").value;
      const right = unary();
      left = { type:"Bin", op, left, right };
    }
    return left;
  }
  function unary(){
    if (peek().type === "OP" && peek().value === "-"){ eat("OP"); return { type:"Unary", op:"-", expr: unary() }; }
    if (peek().type === "KW" && peek().value === "not"){ eat("KW"); return { type:"Unary", op:"not", expr: unary() }; }
    return call();
  }
  function call(){
    let node = primary();
    while (peek().type === "PUNCT" && peek().value === "("){
      eat("PUNCT","(");
      const args = [];
      if (!(peek().type === "PUNCT" && peek().value === ")")){
        args.push(expression());
        while (match("PUNCT",",")) args.push(expression());
      }
      eat("PUNCT",")");
      node = { type:"Call", callee: node, args };
    }
    // index access node[expr]
    while (peek().type === "PUNCT" && peek().value === "["){
      eat("PUNCT","[");
      const key = expression();
      eat("PUNCT","]");
      node = { type:"Index", target: node, key };
    }
    return node;
  }
  function primary(){
    const t = peek();
    if (t.type === "NUM"){ p++; return { type:"Num", value: t.value }; }
    if (t.type === "STR"){ p++; return { type:"Str", value: t.value }; }
    if (t.type === "BOOL"){ p++; return { type:"Bool", value: t.value }; }
    if (t.type === "NIL"){ p++; return { type:"Nil" }; }
    if (t.type === "SYM"){ p++; return { type:"Sym", value: t.value }; }
    if (t.type === "IDENT"){ p++; return { type:"Ident", name: t.value }; }
    if (t.type === "PUNCT" && t.value === "("){ eat("PUNCT","("); const e = expression(); eat("PUNCT",")"); return e; }
    if (t.type === "PUNCT" && t.value === "["){
      eat("PUNCT","[");
      const items = [];
      if (!(peek().type === "PUNCT" && peek().value === "]")){
        items.push(expression());
        while (match("PUNCT",",")) items.push(expression());
      }
      eat("PUNCT","]");
      return { type:"List", items };
    }
    if (t.type === "PUNCT" && t.value === "{"){
      eat("PUNCT","{");
      const pairs = [];
      if (!(peek().type === "PUNCT" && peek().value === "}")){
        pairs.push(pair());
        while (match("PUNCT",",")) pairs.push(pair());
      }
      eat("PUNCT","}");
      return { type:"Dict", pairs };
    }
    if (t.type === "KW" && t.value === "if"){
      eat("KW","if");
      const cond = expression();
      eat("KW","then");
      eat("PUNCT","{");
      const thenBody = [];
      while (!(peek().type === "PUNCT" && peek().value === "}")) thenBody.push(statement());
      eat("PUNCT","}");
      let elseBody = null;
      if (peek().type === "KW" && peek().value === "else"){
        eat("KW","else");
        eat("PUNCT","{");
        elseBody = [];
        while (!(peek().type === "PUNCT" && peek().value === "}")) elseBody.push(statement());
        eat("PUNCT","}");
      }
      return { type:"If", cond, thenBody, elseBody };
    }
    if (t.type === "KW" && t.value === "spell"){
      // anonymous spell
      return spellDecl();
    }
    throw new Error(`parse: unexpected ${t.type}=${JSON.stringify(t.value)} @${t.line}:${t.col}`);
  }
  function pair(){
    const k = eat("STR").value;
    eat("PUNCT",":");
    const v = expression();
    return [k,v];
  }
  return program();
}

// ---------- Evaluator ----------
class Env {
  constructor(parent=null){ this.vars = new Map(); this.sealed = new Set(); this.parent = parent; }
  get(name){
    if (this.vars.has(name)) return this.vars.get(name);
    if (this.parent) return this.parent.get(name);
    throw new Error(`undefined: ${name}`);
  }
  set(name, value, opts={}){
    // sealed bindings cannot be reassigned
    let e = this;
    while (e){
      if (e.sealed.has(name)) throw new Error(`seal violated: ${name} is final`);
      e = e.parent;
    }
    if (opts.seal) this.sealed.add(name);
    this.vars.set(name, value);
  }
  has(name){ return this.vars.has(name) || (this.parent && this.parent.has(name)); }
}

class CutSignal { constructor(value){ this.value = value; } }

class Interp {
  constructor(){
    this.out = "";
    this.glyphs = [];
    this.cooldowns = {};   // name -> nextAllowedMs
    this.now = () => new Date();
    this.env = this.makeGlobal();
  }
  print(s, cls=""){ this.out += (cls ? `[[${cls}]]` : "") + s + "\n"; }
  printRaw(s){ this.out += s + "\n"; }

  makeGlobal(){
    const g = new Env();
    const I = this;
    // core.*
    g.set("core.observe", (x) => { I.printRaw(I.repr(x)); return x; }, {});
    g.set("core.discern", (list, pred) => list.filter(item => I.callFn(pred, [item])), {});
    g.set("core.map",     (list, fn)   => list.map(item => I.callFn(fn, [item])), {});
    g.set("core.fold",    (list, init, fn) => list.reduce((acc, item) => I.callFn(fn, [acc, item]), init), {});
    g.set("len",          (x) => Array.isArray(x) ? x.length : (typeof x === "string" ? x.length : Object.keys(x).length), {});
    g.set("range",        (a,b) => { const start = b===undefined?0:a; const end = b===undefined?a:b; const r=[]; for(let i=start;i<end;i++) r.push(i); return r; }, {});
    g.set("str",          (x) => String(x), {});
    g.set("num",          (x) => Number(x), {});
    g.set("bool",         (x) => Boolean(x), {});
    // razor.*
    g.set("razor.arm",    (target) => ({ armed:true, target }), {});
    g.set("razor.test",   (x) => !!(x && typeof x === "object" && x.armed === true), {});
    g.set("razor.cut",    (target, reason) => {
      if (reason === undefined) throw new Error("razor.cut: 'reason' is required (charter rule #3)");
      return { cut:true, target, reason };
    }, {});
    // ritual.*
    g.set("ritual.boot",  (name) => ({ name, started_at: I.now().toISOString() }), {});
    g.set("ritual.seal",  (r, proof) => {
      if (proof === undefined) throw new Error("ritual.seal: 'proof' is required");
      return { ...r, sealed:true, proof, ended_at: I.now().toISOString() };
    }, {});
    // lore.*
    g.set("lore.fork",    (faction) => ({ faction, branch: `${faction}/main` }), {});
    // crew.*
    g.set("crew.call",    (name) => `crew member ${name} is on standby`, {});
    g.set("crew.combo",   (members) => members.join(" + ") + " = COMBO", {});
    // glyph.*
    g.set("glyph.draw",   (shape, color="cyan") => { I.glyphs.push({ shape, color }); I.printRaw(`{"glyph":"${shape}","color":"${color}"}`); return { shape, color }; }, {});
    return g;
  }
  repr(x){
    if (x === null || x === undefined) return "nil";
    if (typeof x === "string") return x;
    if (typeof x === "number" || typeof x === "boolean") return String(x);
    if (Array.isArray(x)) return "[" + x.map(v => this.repr(v)).join(", ") + "]";
    if (typeof x === "function") return "<spell>";
    if (typeof x === "object") return JSON.stringify(x);
    return String(x);
  }

  callFn(fn, args){
    if (typeof fn === "function") return fn(...args);
    if (fn && fn.__spell){
      const childEnv = new Env(fn.env);
      fn.params.forEach((p,i) => childEnv.set(p, args[i]));
      try {
        for (const stmt of fn.body){ this.exec(stmt, childEnv); }
        return null;
      } catch (e) {
        if (e instanceof CutSignal) return e.value;
        throw e;
      }
    }
    throw new Error("not callable");
  }

  run(src){
    const tokens = tokenize(src);
    const ast = parse(tokens);
    for (const stmt of ast.body){
      this.exec(stmt, this.env);
    }
  }

  exec(node, env){
    switch (node.type){
      case "Program": for (const s of node.body) this.exec(s, env); return null;
      case "Seal": { const v = this.eval(node.value, env); env.set(node.name, v, { seal:true }); return v; }
      case "Assign": { const v = this.eval(node.value, env); env.set(node.name, v); return v; }
      case "Cut": { throw new CutSignal(this.eval(node.value, env)); }
      case "ExprStmt": return this.eval(node.expr, env);
      case "Spell": {
        const spell = { __spell:true, name:node.name, params:node.params, body:node.body, env, cooldown:node.cooldown ? this.eval(node.cooldown, env) : null };
        if (node.name) env.set(node.name, spell);
        return spell;
      }
      default: return this.eval(node, env);
    }
  }
  eval(node, env){
    switch (node.type){
      case "Num": return node.value;
      case "Str": return node.value;
      case "Bool": return node.value;
      case "Nil": return null;
      case "Sym": return node.value;
      case "Ident": return env.get(node.name);
      case "List": return node.items.map(it => this.eval(it, env));
      case "Dict": { const o = {}; for (const [k,v] of node.pairs) o[k] = this.eval(v, env); return o; }
      case "Index": { const t = this.eval(node.target, env); const k = this.eval(node.key, env); return t[k]; }
      case "Bin": {
        const a = this.eval(node.left, env);
        const b = this.eval(node.right, env);
        switch (node.op){
          case "+": return (typeof a === "string" || typeof b === "string") ? String(a)+String(b) : a + b;
          case "-": return a - b; case "*": return a * b; case "/": return a / b; case "%": return a % b;
          case "<": return a < b; case ">": return a > b; case "<=": return a <= b; case ">=": return a >= b;
          case "==": return a === b; case "!=": return a !== b;
        }
      }
      case "Unary": { const v = this.eval(node.expr, env); return node.op === "-" ? -v : !v; }
      case "If": {
        const cond = this.eval(node.cond, env);
        if (cond){ const inner = new Env(env); for (const s of node.thenBody) this.exec(s, inner); return null; }
        else if (node.elseBody){ const inner = new Env(env); for (const s of node.elseBody) this.exec(s, inner); return null; }
        return null;
      }
      case "Call": {
        const callee = this.eval(node.callee, env);
        // cooldown
        if (callee && callee.__spell && callee.cooldown != null){
          const key = "spell:" + (callee.name || "anon");
          const now = Date.now();
          if (this.cooldowns[key] && now < this.cooldowns[key]){
            const remaining = Math.ceil((this.cooldowns[key] - now)/1000);
            this.printRaw(`[[warn]]// cooldown · ${callee.name||"anon"} (${remaining}s remaining)`);
            return null;
          }
          this.cooldowns[key] = now + callee.cooldown * 1000;
        }
        const args = node.args.map(a => this.eval(a, env));
        return this.callFn(callee, args);
      }
      case "Spell": return this.exec(node, env);
    }
    throw new Error("eval: unknown node " + node.type);
  }
}

// ---------- Grimoire samples ----------

/* ---------- module entry helpers ---------- */
export { tokenize, parse, Env, CutSignal, Interp };

/**
 * run(src, opts?) -> string
 * Execute a KULANG source string and return captured stdout.
 * opts.onGlyph(shape, color) -- optional callback fired by glyph.draw().
 */
export function run(src, opts = {}) {
  const interp = new Interp();
  if (opts.onGlyph && typeof opts.onGlyph === 'function') {
    interp.onGlyph = opts.onGlyph;
  }
  try {
    interp.run(src);
  } catch (e) {
    interp.out += '// razor.cut(' + (e && e.message ? e.message : e) + ')\n';
  }
  // Strip CSS-style class tags like [[warn]] -- callers can post-process.
  return interp.out;
}

export default { run, Interp, tokenize, parse, Env, CutSignal };
