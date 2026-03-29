#!/usr/bin/env python3
"""Simple query engine with scan, filter, project, join, aggregate."""
import sys, csv, os
from collections import defaultdict

class Row(dict): pass

class Table:
    def __init__(self, name, columns, rows=None):
        self.name = name; self.columns = columns; self.rows = [Row(zip(columns, r)) for r in (rows or [])]

    @classmethod
    def from_csv(cls, path):
        with open(path) as f:
            reader = csv.reader(f); headers = [h.strip() for h in next(reader)]
            return cls(os.path.splitext(os.path.basename(path))[0], headers, list(reader))

    def scan(self): return iter(self.rows)
    def __len__(self): return len(self.rows)
    def __repr__(self): return f"Table({self.name}, {len(self.rows)} rows)"

def where(rows, predicate): return (r for r in rows if predicate(r))
def select(rows, columns): return (Row((c, r.get(c)) for c in columns) for r in rows)
def limit(rows, n):
    count = 0
    for r in rows:
        if count >= n: break
        yield r; count += 1

def order_by(rows, key, desc=False):
    rows = list(rows)
    def sort_key(r):
        v = r.get(key, "")
        try: return float(v)
        except: return v
    return sorted(rows, key=sort_key, reverse=desc)

def group_by(rows, key, aggs):
    groups = defaultdict(list)
    for r in rows: groups[r.get(key, "")].append(r)
    result = []
    for gk, members in groups.items():
        row = Row({key: gk})
        for agg_name, agg_col, agg_fn in aggs:
            vals = [float(m.get(agg_col, 0)) for m in members if m.get(agg_col)]
            if agg_fn == "count": row[agg_name] = len(members)
            elif agg_fn == "sum": row[agg_name] = sum(vals)
            elif agg_fn == "avg": row[agg_name] = sum(vals)/len(vals) if vals else 0
            elif agg_fn == "min": row[agg_name] = min(vals) if vals else 0
            elif agg_fn == "max": row[agg_name] = max(vals) if vals else 0
        result.append(row)
    return result

def hash_join(left, right, left_key, right_key):
    index = defaultdict(list)
    for r in right: index[r.get(right_key, "")].append(r)
    for l in left:
        for r in index.get(l.get(left_key, ""), []):
            merged = Row(l); merged.update({f"r.{k}": v for k, v in r.items()}); yield merged

def format_table(rows, columns=None):
    rows = list(rows)
    if not rows: return "(empty)"
    columns = columns or list(rows[0].keys())
    widths = {c: max(len(str(c)), max((len(str(r.get(c, ""))) for r in rows), default=0)) for c in columns}
    header = " | ".join(str(c).ljust(widths[c]) for c in columns)
    sep = "-+-".join("-" * widths[c] for c in columns)
    lines = [header, sep]
    for r in rows: lines.append(" | ".join(str(r.get(c, "")).ljust(widths[c]) for c in columns))
    return "\n".join(lines)

def main():
    print("=== Query Engine ===\n")
    users = Table("users", ["id","name","age","dept"], [
        ["1","Alice","30","eng"],["2","Bob","25","eng"],["3","Charlie","35","sales"],
        ["4","Diana","28","eng"],["5","Eve","32","sales"],["6","Frank","45","mgmt"]])
    print(f"Table: {users}\n{format_table(users.scan())}\n")
    print("WHERE age > 30:")
    print(format_table(where(users.scan(), lambda r: int(r.get("age",0)) > 30)))
    print("\nGROUP BY dept (count, avg_age):")
    result = group_by(users.scan(), "dept", [("count","id","count"), ("avg_age","age","avg")])
    print(format_table(result, ["dept","count","avg_age"]))
    print("\nORDER BY age DESC LIMIT 3:")
    print(format_table(limit(order_by(users.scan(), "age", desc=True), 3)))

if __name__ == "__main__": main()
