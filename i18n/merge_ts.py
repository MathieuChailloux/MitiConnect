#!/usr/bin/env python3
"""
Usage: python merge_ts.py A.ts B.ts [sortie.ts] [--any-context]

Copie dans A les traductions de B pour les entrées dont la source est
identique et dont la traduction est absente/vide/"unfinished" dans A.
Par défaut, la correspondance se fait sur (contexte, source[, commentaire]).
Avec --any-context, on se rabat sur la source seule si le contexte ne matche pas.
"""
import sys
import copy
from lxml import etree

def is_translated(msg):
    tr = msg.find("translation")
    if tr is None:
        return False
    if tr.get("type") in ("unfinished", "vanished", "obsolete"):
        return False
    if tr.findall("numerusform"):
        return all((n.text or "").strip() for n in tr.findall("numerusform"))
    return bool((tr.text or "").strip())

def text(el, tag):
    e = el.find(tag)
    return (e.text or "") if e is not None else ""

def key(ctx_name, msg):
    return (ctx_name, text(msg, "source"), text(msg, "comment"))

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    any_ctx = "--any-context" in sys.argv
    path_a, path_b = args[0], args[1]
    out = args[2] if len(args) > 2 else path_a

    parser = etree.XMLParser(remove_blank_text=False)
    tree_a = etree.parse(path_a, parser)
    tree_b = etree.parse(path_b, parser)

    # Index des traductions valides de B
    by_key, by_source = {}, {}
    for ctx in tree_b.getroot().iter("context"):
        cname = text(ctx, "name")
        for msg in ctx.findall("message"):
            if not is_translated(msg):
                continue
            tr = msg.find("translation")
            by_key.setdefault(key(cname, msg), tr)
            by_source.setdefault(text(msg, "source"), tr)

    copied = 0
    for ctx in tree_a.getroot().iter("context"):
        cname = text(ctx, "name")
        for msg in ctx.findall("message"):
            if is_translated(msg):
                continue
            tr_b = by_key.get(key(cname, msg))
            if tr_b is None and any_ctx:
                tr_b = by_source.get(text(msg, "source"))
            if tr_b is None:
                continue
            old = msg.find("translation")
            new = copy.deepcopy(tr_b)
            new.tail = old.tail if old is not None else None
            if old is not None:
                msg.replace(old, new)
            else:
                msg.append(new)
            copied += 1

    tree_a.write(out, encoding="utf-8", xml_declaration=True)
    print(f"{copied} traduction(s) copiée(s) -> {out}")

if __name__ == "__main__":
    main()