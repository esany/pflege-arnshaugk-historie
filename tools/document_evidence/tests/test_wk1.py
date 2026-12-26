"""WK-1: local reading checks, no reclassification or research-state writes.

Contract: https://github.com/esany/Zettelkasten/blob/768d1e872a758792ebcdae24538c26512749bb4b/PLAN.md#wk-1-gemeinsamer-wissensvertrag
Only this report is inspected. GitHub binds both checks to the consumer commit.
Any change to the source requires an independent review of the local expectations.
"""
import hashlib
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


class Positive(unittest.TestCase):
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
        a, b, c = project(REPORT.read_bytes())
        self.assertIs(a["claim"]["original_inspected"], False)
        self.assertNotEqual(b["scope"], "all sources")
        self.assertEqual(len(set(c["alternatives"])), 2)
        self.assertIs(c["claim"]["foundation_established"], False)


if __name__ == "__main__":
    unittest.main()
