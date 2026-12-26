"""WK-1: local reading checks, no reclassification or research-state writes.

Contract: https://github.com/esany/Zettelkasten/blob/768d1e872a758792ebcdae24538c26512749bb4b/PLAN.md#wk-1-gemeinsamer-wissensvertrag
Only this report is inspected. GitHub binds both checks to the consumer commit.
Any change to the source requires an independent review of the local expectations.
"""
import copy
import hashlib
import json
from pathlib import Path
import unittest

SOURCE = {
    "repo": "esany/pflege-arnshaugk-historie",
    "ref": "9551660f143f7215987d47d60aa9364c36aab6e1",
    "path": "docs/research/cases/u2-knau-orlagau-quellenbefunde.md",
    "blob": "4b00d9070721f9d7360ccbfed795697bd348214f",
}
REPORT = Path(__file__).resolve().parents[3] / SOURCE["path"]


def project(raw):
    """Report-local projection. The pinned revision denotes historical evidence."""
    blob = hashlib.sha1(b"blob %d\0" % len(raw) + raw, usedforsecurity=False).hexdigest()
    if blob != SOURCE["blob"]:
        raise ValueError("review changed evidence before refreshing the binding")
    lines = raw.decode("utf-8").splitlines()
    common = dict(version=1, source=SOURCE.copy(), instance=SOURCE["path"],
                  alternatives=[], supersedes=None)
    if "in Grune" not in lines[183] or "nicht inspiziert" not in lines[189]:
        raise ValueError("Lampe 420")
    edition = dict(common, id="HE", lines=[184, 194], status="reported",
                   claim={"wording": "in Grune", "editorial": "Mönchgrün",
                          "original_inspected": False}, scope="Lampe 420, EX-U2-0009",
                   limits=["A/B edition only", "copies not inspected"])
    if "Ranis" not in lines[216] or "Suchformen" not in lines[220]:
        raise ValueError("search boundary")
    search = dict(common, id="HN", lines=[215, 223], status="bounded-negative",
                  claim={"place": "Ranis", "secure_hit": False},
                  scope="DO-UB I, modern forms in text and index",
                  limits=["B", "historical variants and other corpora open", "period unspecified"])
    years = [y for y in ("1374", "1378") if y in lines[228]]
    conflict = dict(common, id="HD", lines=[227, 235], status="conflict",
                    claim={"name": "Knauwe villa", "foundation_established": False},
                    scope="modern accounts of Saalfeld monastic estate", alternatives=years,
                    limits=["D", "primary source unresolved"])
    return edition, search, conflict


# Independent acceptance table, maintained separately from the reader.
EXPECTED = (
    dict(id="HE", lines=[184, 194], status="reported",
         claim={"wording": "in Grune", "editorial": "Mönchgrün", "original_inspected": False},
         scope="Lampe 420, EX-U2-0009",
         limits=["A/B edition only", "copies not inspected"],
         alternatives=[], supersedes=None),
    dict(id="HN", lines=[215, 223], status="bounded-negative",
         claim={"place": "Ranis", "secure_hit": False},
         scope="DO-UB I, modern forms in text and index",
         limits=["B", "historical variants and other corpora open", "period unspecified"],
         alternatives=[], supersedes=None),
    dict(id="HD", lines=[227, 235], status="conflict",
         claim={"name": "Knauwe villa", "foundation_established": False},
         scope="modern accounts of Saalfeld monastic estate",
         limits=["D", "primary source unresolved"],
         alternatives=["1374", "1378"], supersedes=None),
)


def check_projection(records):
    source = {
        "repo": "esany/pflege-arnshaugk-historie",
        "ref": "9551660f143f7215987d47d60aa9364c36aab6e1",
        "path": "docs/research/cases/u2-knau-orlagau-quellenbefunde.md",
        "blob": "4b00d9070721f9d7360ccbfed795697bd348214f",
    }
    wanted = [dict(row, source=source, version=1, instance=source["path"]) for row in EXPECTED]
    def canonical(value):
        return json.dumps(value, sort_keys=True, allow_nan=False)
    if canonical(records) != canonical(wanted):
        raise ValueError("unapproved WK-1 projection")


class Positive(unittest.TestCase):
    def test_complete_local_contract(self):
        check_projection(project(REPORT.read_bytes()))

    def test_scoped_readings(self):
        a, b, c = project(REPORT.read_bytes())
        self.assertEqual(a["claim"]["wording"], "in Grune")
        self.assertEqual(a["claim"]["editorial"], "Mönchgrün")
        self.assertEqual(b["status"], "bounded-negative")
        self.assertFalse(b["claim"]["secure_hit"])
        self.assertEqual(c["status"], "conflict")
        self.assertEqual(c["alternatives"], ["1374", "1378"])

    def test_wk1_shape(self):
        for result in project(REPORT.read_bytes()):
            self.assertEqual(set(result), set("version id source lines instance status claim scope limits alternatives supersedes".split()))
            self.assertEqual(result["source"], SOURCE)
            self.assertTrue(result["limits"] and result["scope"])


class Negative(unittest.TestCase):
    def test_stale_report(self):
        with self.assertRaises(ValueError):
            project(REPORT.read_bytes() + b"\n")

    def test_no_promotion(self):
        records = project(REPORT.read_bytes())
        check_projection(records)
        changes = [
            (0, "claim.original_inspected", True),
            (0, "claim.wording", "Mönchgrün"),
            (1, "scope", "alle mittelalterlichen Quellen"),
            (1, "claim.secure_hit", 0),
            (2, "alternatives", ["1378"]),
            (2, "claim.foundation_established", True),
            (0, "limits", []),
            (1, "source.ref", "0" * 40),
            (2, "lines", [1, 2]),
        ]
        for number, path, value in changes:
            altered = copy.deepcopy(records)
            target = altered[number]
            *parts, key = path.split(".")
            for part in parts:
                target = target[part]
            target[key] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                check_projection(altered)
        with self.assertRaises(ValueError):
            check_projection(records[:-1])


if __name__ == "__main__":
    unittest.main()
