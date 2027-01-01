"""What is a cut made from? A fingerprint of the program text behind its drawings, or behind its frames, so that a run makes again only what has changed.
It follows names from the method of the cut through the files of the studio, as text: comments, docstrings and line breaks do not count."""

import ast, functools, glob, hashlib, os
from comp import HERE, PAINT


def made(n):
    """names that a statement makes or changes: NAME = .., NAME[..] = .., NAME.update(..)"""
    out, inner = set(), {id(w) for t in ast.walk(n) for g in getattr(t, "generators", ()) for w in ast.walk(g.target)}
    for t in ast.walk(n):
        t = t.value.func if isinstance(t, ast.Expr) and isinstance(t.value, ast.Call) else t if isinstance(getattr(t, "ctx", None), ast.Store) else None
        while isinstance(t, (ast.Subscript, ast.Attribute)):
            t = t.value
        if isinstance(t, ast.Name) and id(t) not in inner:
            out.add(t.id)
    return out


@functools.lru_cache(None)
def read(m):
    """a file of the studio: its top names -> the statements that make them, its imports, the files it takes everything from"""
    p = f"{HERE}/{m}.py"
    if not os.path.exists(p):
        return None
    tree, D, I, S = ast.parse(open(p, encoding="utf-8").read()), {}, {}, []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and len(n.body) > 1 and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant):
            n.body.pop(0)
    for n in tree.body:
        if isinstance(n, ast.ImportFrom):
            for q in n.names:
                S.append(n.module) if q.name == "*" else I.update({q.asname or q.name: (n.module, q.name)})
        elif isinstance(n, ast.Import):
            I.update({q.asname or q.name: (q.name, None) for q in n.names})
        else:
            for q in [n.name] if hasattr(n, "name") else sorted(made(n)):
                D.setdefault(q, []).append(n)
    return D, I, S


@functools.lru_cache(None)
def find(m, name, deep=0):
    """where a name used in file m is made: (file, name); (file, None) for a file itself"""
    f = read(m)
    if not f or deep > 9:
        return None
    if name in f[0]:
        return m, name
    if name in f[1]:
        q, n = f[1][name]
        return find(q, n, deep + 1) if n else read(q) and (q, None)
    return next((r for q in f[2] if (r := find(q, name, deep + 1))), None)


@functools.lru_cache(None)
def members(m, k):
    """what a class has, with what it inherits: name -> (file, statement). Empty for anything else"""
    q = {}
    for n in read(m)[0][k]:
        if isinstance(n, ast.ClassDef):
            for b in reversed(n.bases):
                r = isinstance(b, ast.Name) and find(m, b.id)
                r and r[1] and q.update(members(*r))
            own = {v: (m, t) for t in n.body for v in ([t.name] if hasattr(t, "name") else sorted(made(t)))}
            q.update({"super." + v: [*q.get("super." + v, ()), q[v]] for v in own if v in q})  # what it overrides, for super().cels(h)
            q.update(own)
    return q


def fingerprint(cut, part):
    """part cels: that method, the functions it leads to in cuts*.py, cast*.py, animals, birds, plants and motion, and values of any file.
    part shoot: that method, everything it leads to, and the paintings it names"""
    seen, out, words = set(), [str(cut.n)], set()
    own = lambda m: part == "shoot" or m.startswith(("cuts", "cast", "animals", "birds", "plants", "motion"))

    def walk(m, node, has):
        if id(node) in seen:
            return
        seen.add(id(node))
        out.append(ast.dump(node))
        done = set()
        for n in ast.walk(node):
            if isinstance(n, ast.Attribute):
                if n.attr in has:  # s.leaf
                    walk(*has[n.attr], has)
                if isinstance(n.value, ast.Call) and getattr(n.value.func, "id", "") == "super":
                    [walk(*x, has) for x in has.get("super." + n.attr, ())]
                r = isinstance(n.value, ast.Name) and find(m, n.value.id)
                if r and r[1] is None:  # fx.water
                    done.add(id(n.value))
                    go(r[0], n.attr, has)
                elif r and n.attr in (q := members(*r)):  # C01.CREST
                    done.add(id(n.value))
                    walk(*q[n.attr], q)
            elif isinstance(n, ast.Constant) and isinstance(n.value, str):
                words.add(n.value)
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and id(n) not in done:
                go(m, n.id, has)

    def go(m, name, has):
        r = find(m, name)
        for n in read(r[0])[0][r[1]] if r and r[1] else ():
            if own(r[0]) or not hasattr(n, "body"):
                walk(r[0], n, members(*r) or has)

    m, k = cut.__module__, cut.__name__
    if k in read(m)[0]:
        has = members(m, k)
        part in has and walk(*has[part], has)
        for q, n in (v for w, v in has.items() if w[:6] != "super.") if part == "shoot" else ():
            isinstance(n, ast.FunctionDef) or walk(q, n, has)
    else:  # made in a loop or a function: then everything counts
        out += [open(p, encoding="utf-8").read() for p in sorted(glob.glob(f"{HERE}/*.py")) if own(os.path.basename(p))]
    for p in sorted(glob.glob(f"{PAINT}/*.*")) if part == "shoot" else ():
        n = os.path.splitext(os.path.basename(p))[0]
        if k not in read(m)[0] or any(w == n or (len(w) > 2 and w in n) for w in words):
            out.append(n + hashlib.sha1(open(p, "rb").read()).hexdigest())
    return hashlib.sha1("\n".join(out).encode()).hexdigest()
