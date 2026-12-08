import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_evidence as ve  # noqa: E402

FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "synthetic_ledger.json").read_text())


def errs(d):
    return ve.validate(d)[0]


def warns(d):
    return ve.validate(d)[1]


def has(msgs, text):
    return any(text in m for m in msgs)


class StructureTests(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(FIXTURE)

    def test_fixture_passes(self):
        self.assertEqual(ve.validate(self.d), ([], []))

    def test_invalid_category(self):
        self.d["candidates"][0]["category"] = "adjust"
        self.assertTrue(errs(self.d))

    def test_source_scope_required(self):
        del self.d["question"]["source_scope"]
        self.assertTrue(has(errs(self.d), "source_scope"))

    def test_invalid_doi(self):
        self.d["papers"][1]["doi"] = "made-up"
        self.assertTrue(has(errs(self.d), "doi"))

    def test_mini_validator_agrees(self):
        schema = json.loads(ve.SCHEMA_PATH.read_text())
        self.assertEqual(ve._mini_validate(self.d, schema), [])
        self.d["candidates"][0]["category"] = "maybe"
        self.assertTrue(ve._mini_validate(self.d, schema))


class CategoryTests(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(FIXTURE)

    def cand(self, name):
        return next(c for c in self.d["candidates"] if c["variable"] == name)

    def test_variable_without_source_fails(self):
        self.cand("Age")["evidence"] = []
        self.assertTrue(has(errs(self.d), "has no source"))

    def test_further_consideration_needs_reason(self):
        del self.cand("BMI at follow-up")["reason"]
        self.assertTrue(has(errs(self.d), "needs a reason label"))

    def test_other_reason_needs_note(self):
        self.cand("BMI at follow-up")["reason"] = "other"
        self.assertTrue(has(errs(self.d), "reason_note"))
        self.cand("BMI at follow-up")["reason_note"] = "measured inconsistently"
        self.assertEqual(errs(self.d), [])

    def test_must_include_post_exposure_fails(self):
        c = self.cand("BMI at follow-up")
        c["category"] = "must_include"
        del c["reason"]
        c["evidence"].append({"paper_id": "R1", "support_type": "associated_with_outcome", "location": "Abstract"})
        self.assertTrue(has(errs(self.d), "pre-exposure"))

    def test_must_include_preprint_only_fails(self):
        c = self.cand("Sleep duration")
        c["category"] = "must_include"
        del c["reason"]
        self.assertTrue(has(errs(self.d), "non-peer-reviewed"))

    def test_must_include_adjustment_practice_only(self):
        self.cand("Age")["evidence"] = [{"paper_id": "U1", "support_type": "adjusted_in_model", "location": "Table 2"}]
        self.assertTrue(has(errs(self.d), "adjustment practice only"))
        self.cand("Age")["evidence"].append({"paper_id": "R1", "support_type": "adjusted_in_model", "location": "Methods"})
        self.assertEqual(errs(self.d), [])

    def test_unverified_only_fails(self):
        self.d["papers"][1]["verification_status"] = "unverified"
        self.cand("Age")["evidence"] = [{"paper_id": "R1", "support_type": "associated_with_exposure", "location": "Abstract"}]
        self.d["papers"][0]["required_note"] = "n/a"
        self.assertTrue(has(errs(self.d), "none of its sources is uploaded or verified"))

    def test_mismatch_paper_cannot_be_cited(self):
        self.d["papers"][1]["verification_status"] = "mismatch"
        self.assertTrue(has(errs(self.d), "failed verification"))

    def test_researcher_proposed(self):
        self.d["candidates"].append({"variable": "Income", "category": "further_consideration", "reason": "researcher-proposed, no literature",
                                     "measurement_timing": "pre_exposure", "researcher_proposed": True, "evidence": []})
        self.assertEqual(errs(self.d), [])
        self.d["candidates"][-1].update(category="must_include")
        self.assertTrue(has(errs(self.d), "researcher-proposed variables without literature"))

    def test_required_paper_must_be_cited(self):
        self.cand("Age")["evidence"] = [{"paper_id": "R1", "support_type": "associated_with_exposure", "location": "Abstract"}]
        self.assertTrue(has(errs(self.d), "required paper 'U1'"))
        self.d["papers"][0]["required_note"] = "Reports crude estimates only"
        self.assertEqual(errs(self.d), [])

    def test_duplicate_variable(self):
        dup = copy.deepcopy(self.cand("Age"))
        dup["variable"] = "age"
        self.d["candidates"].append(dup)
        self.assertTrue(has(errs(self.d), "more than once"))

    def test_long_quote_warns_and_strict(self):
        self.cand("Age")["evidence"][0]["quote"] = "word " * 60
        self.assertTrue(has(warns(self.d), "quote exceeds"))
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(self.d, f)
        self.assertEqual(ve.main([f.name]), 0)
        self.assertEqual(ve.main([f.name, "--strict"]), 1)


class SourceScopeTests(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(FIXTURE)

    def test_pubmed_only_rejects_preprints(self):
        self.d["question"]["source_scope"] = "pubmed_only"
        e = errs(self.d)
        self.assertTrue(has(e, "PubMed only, but this paper comes from medrxiv"))
        self.assertTrue(has(e, "PubMed only, but it searched medrxiv"))

    def test_pubmed_only_clean(self):
        self.d["question"]["source_scope"] = "pubmed_only"
        self.d["papers"] = self.d["papers"][:2]
        self.d["search_log"] = self.d["search_log"][:1]
        self.d["candidates"] = self.d["candidates"][:2]
        self.assertEqual(errs(self.d), [])

    def test_preprint_cannot_claim_peer_review(self):
        self.d["papers"][2]["peer_reviewed"] = True
        self.assertTrue(has(errs(self.d), "preprints"))

    def test_verified_needs_identifier(self):
        del self.d["papers"][2]["doi"]
        self.assertTrue(has(errs(self.d), "no PMID, DOI or arXiv ID"))

    def test_arxiv_id_pattern(self):
        self.d["papers"][2].update(source_db="arxiv", arxiv_id="2401.01234v2")
        del self.d["papers"][2]["doi"]
        self.assertEqual(errs(self.d), [])
        self.d["papers"][2]["arxiv_id"] = "not-an-id"
        self.assertTrue(errs(self.d))


if __name__ == "__main__":
    unittest.main()
