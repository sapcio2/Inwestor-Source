import unittest
from app.backend.composite_data_quality import composite_data_quality
from app.backend.composite_rating_prioritization import classify_composite_priority

class CompositeDataQualityRC180PTests(unittest.TestCase):
    def test_insufficient_is_not_negative_company_judgement(self):
        row={"score":90,"coverage_pct":40,"confidence_pct":40,"quality_score":90}
        q=composite_data_quality(row)
        self.assertEqual(q["data_quality_status"],"INSUFFICIENT")
        self.assertFalse(q["decision_ready"])
        self.assertEqual(classify_composite_priority(row)[0],"WAIT")

    def test_medium_and_high_are_decision_ready(self):
        self.assertTrue(composite_data_quality({"coverage_pct":80,"confidence_pct":60})["decision_ready"])
        self.assertEqual(composite_data_quality({"coverage_pct":95,"confidence_pct":80})["data_quality_status"],"HIGH")

    def test_low_is_preliminary(self):
        q=composite_data_quality({"coverage_pct":70,"confidence_pct":60})
        self.assertEqual(q["data_quality_status"],"LOW")
        self.assertFalse(q["decision_ready"])

if __name__=='__main__': unittest.main()
