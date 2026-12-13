#!/usr/bin/env python3
"""Reads the fixtures with a reader that is not Basemate and compares them with expected/.

  python3 check.py                      uses mdbtools (mdb-export on the PATH)
  JACKCESS_DIR=<checkout> python3 check.py --reader jackcess
                                        uses Jackcess (Java 17); also checks relationships, queries' SQL and attachments
Also works out every expected query result again in SQLite from the expected rows. Exit status 1 on any difference.
"""
import argparse, csv, datetime, os, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# file -> folder of expected tables
FILES = {
    "traders.accdb": "traders",
    "traders-2003.mdb": "traders",
    "traders-after-edits.accdb": "after-edits",
    "traders-2003-after-edits.mdb": "after-edits",
    "attachments.accdb": "attachments",
}
QUERIES = {
    "qselOrderTotals": "SELECT o.OrderID, c.CompanyName, SUM(d.Quantity * d.UnitPrice) FROM Customers c JOIN Orders o USING (CustomerID) "
                       "JOIN OrderDetails d USING (OrderID) GROUP BY o.OrderID, c.CompanyName",
    "qprmProductsOver-7": "SELECT ProductID, ProductName, UnitPrice FROM Products WHERE UnitPrice >= 7",
    "quniPlaces": "SELECT City, Country FROM Customers WHERE Country='UK' UNION SELECT City, Country FROM Customers WHERE Country='France'",
    "qsubUnsold": "SELECT ProductID, ProductName FROM Products WHERE ProductID NOT IN (SELECT ProductID FROM OrderDetails)",
    "rptStockByCategory-totals": "SELECT Category, SUM(UnitsInStock) FROM Products GROUP BY Category",
}
failed = 0


def report(ok, what, detail=""):
    global failed
    failed += not ok
    print(("ok    " if ok else "DIFF  ") + what + ("" if ok else f"\n      {detail}"))


def same_form(v):
    """One spelling for a value: readers differ in trailing zeros, float digits and midnight."""
    v = {"True": "1", "False": "0"}.get(v, v).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(v, fmt).isoformat()
        except ValueError:
            pass
    # A phone number such as "0117" or "000" is text, not a number.
    if v and not (v.lstrip("-").startswith("0") and v.lstrip("-")[1:2].isdigit()):
        try:
            return repr(round(float(v), 4) + 0.0)
        except ValueError:
            pass
    return v


def rows(text):
    head, *body = csv.reader(text.splitlines())
    return [dict(zip(head, map(same_form, r))) for r in body]


def in_any_order(table):
    return sorted(tuple(r.items()) for r in table)


def compare(got, want, what):
    cols = list(want[0])
    missing = [c for c in cols if got and c not in got[0]]
    if missing:
        return report(False, what, f"no column {missing}")
    a, b = in_any_order([{c: r[c] for c in cols} for r in got]), in_any_order(want)
    bad = [f"got {x}\n      want {y}" for x, y in zip(a, b) if x != y]
    report(len(a) == len(b) and not bad, f"{what}: {len(b)} rows", f"{len(a)} rows; " + "".join(bad[:1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reader", choices=["mdbtools", "jackcess"], default="mdbtools")
    reader = ap.parse_args().reader
    tmp = Path(tempfile.mkdtemp())
    if reader == "mdbtools" and not shutil.which("mdb-export"):
        sys.exit("mdb-export not found: install mdbtools (macOS: brew install mdbtools; Debian: apt install mdbtools)")
    if reader == "jackcess":
        src = Path(os.environ.get("JACKCESS_DIR") or sys.exit("set JACKCESS_DIR to a Jackcess source checkout")) / "src/main"
        subprocess.run(["javac", "-nowarn", "-encoding", "UTF-8", "-d", tmp / "classes", "-sourcepath", src / "java", HERE / "jackcess/Dump.java"],
                       check=True, stderr=subprocess.DEVNULL)
    for name, folder in FILES.items():
        db, expected = HERE / "fixtures" / name, HERE / "expected" / folder
        if reader == "jackcess":
            subprocess.run(["java", "-cp", f"{tmp / 'classes'}{os.pathsep}{src / 'resources'}", "Dump", db, tmp / name], check=True)
        for want in sorted(expected.glob("*.csv")):
            if reader == "jackcess":
                got = (tmp / name / want.name).read_text("utf-8")
            else:
                got = subprocess.run(["mdb-export", "-D", "%Y-%m-%d %H:%M:%S", "-T", "%Y-%m-%d %H:%M:%S", db, want.stem],
                                     check=True, capture_output=True).stdout.decode("utf-8")
            compare(rows(got), rows(want.read_text("utf-8")), f"{name} {want.stem}")
        if reader == "jackcess":
            for want in sorted(expected.glob("*.txt")):
                got = (tmp / name / want.name).read_text("utf-8")
                report(got == want.read_text("utf-8"), f"{name} {want.name}", got)
    con = sqlite3.connect(":memory:")
    for f in (HERE / "expected/traders").glob("*.csv"):
        head, *body = csv.reader(f.read_text("utf-8").splitlines())
        con.execute(f"CREATE TABLE {f.stem} ({', '.join(c + ' NUMERIC' for c in head)})")
        con.executemany(f"INSERT INTO {f.stem} VALUES ({', '.join('?' * len(head))})", body)
    for q, sql in QUERIES.items():
        want = rows((HERE / f"expected/queries/{q}.csv").read_text("utf-8"))
        got = [dict(zip(want[0], (same_form(str(v)) for v in r))) for r in con.execute(sql)]
        compare(got, want, f"query {q}")
    # The crosstab: one column a country, empty where nothing was sold.
    want = rows((HERE / "expected/queries/qxtbUnitsByCountry.csv").read_text("utf-8"))
    cells = {(r["Category"], c): v for r in want for c, v in r.items() if c != "Category" and v}
    got = {(a, b): same_form(str(n)) for a, b, n in con.execute(
        "SELECT p.Category, c.Country, SUM(d.Quantity) FROM Products p JOIN OrderDetails d USING (ProductID) JOIN Orders o USING (OrderID) "
        "JOIN Customers c USING (CustomerID) GROUP BY 1, 2")}
    report(got == cells, "query qxtbUnitsByCountry", set(got.items()) ^ set(cells.items()))
    shutil.rmtree(tmp)
    print(f"\n{reader}: " + (f"{failed} difference(s)" if failed else "everything matches"))
    sys.exit(bool(failed))


main()
