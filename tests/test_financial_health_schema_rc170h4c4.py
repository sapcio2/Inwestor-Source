import unittest
from pydantic import ValidationError
from app.backend.schemas import FinancialHealthSnapshotResponse

class FinancialHealthSchemaRC170h4c4Tests(unittest.TestCase):
    def payload(self):
        return {"market":"GPW","ticker":"AAA","score":80.0,"rating":"GOOD","confidence_pct":95.0,"complete":True,"highest_severity":"WARNING","risk_flag_count":1,"risk_flags":[{"code":"BANKRUPTCY_WATCH","severity":"WARNING","title":"Watch","explanation":"Grey zone","source":"ALTMAN","value":2.1}],"drivers":[{"model":"PIOTROSKI","normalized_score":88.9,"weight":0.4,"weighted_contribution":35.6}],"positive_drivers":[],"negative_drivers":[],"strongest_driver":None,"weakest_driver":None,"summary":"OK"}

    def test_accepts_contract(self):
        value=FinancialHealthSnapshotResponse.model_validate(self.payload())
        self.assertEqual(value.rating,"GOOD")

    def test_rejects_unknown_rating(self):
        p=self.payload(); p["rating"]="UNKNOWN"
        with self.assertRaises(ValidationError):
            FinancialHealthSnapshotResponse.model_validate(p)

if __name__=="__main__": unittest.main()
