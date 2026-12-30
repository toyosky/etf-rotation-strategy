import unittest
from datetime import datetime, timezone
from data_infra.loader import DataLoader, dates, identifier, sql_date_filter
class Fake(DataLoader):
    def __init__(self):
        self.calls=[]
    def describe(self,d):
        return {"locator":"research.external_observations" if d=="oil_inventory" else "public.daily_bars","status":"active","primary_backend":"postgres"}
    def query(self,q,params=()):
        self.calls.append((q,params))
        return []
class TestLoader(unittest.TestCase):
    def test_date_order(self):
        with self.assertRaises(ValueError): dates("2026-01-02","2026-01-01")
    def test_identifier(self):
        self.assertEqual(identifier("trade_date"),'"trade_date"')
        with self.assertRaises(ValueError): identifier("x;drop table")
    def test_hot_explicit(self):
        f=Fake()
        with self.assertRaises(ValueError): f.read_hot("etf_daily_hfq","2020-01-01","2020-01-02")
        f.read_hot("etf_daily_hfq","2020-01-01","2020-01-02",["501018"],exploratory=True)
        self.assertIn("ANY(%s)",f.calls[0][0])
    def test_external_asof(self):
        f=Fake()
        with self.assertRaises(ValueError): f.read_external_asof("oil_inventory","2020-01-01","2020-01-02","2020-01-03")
        f.read_external_asof("oil_inventory","2020-01-01","2020-01-02",datetime(2020,1,3,tzinfo=timezone.utc))
        self.assertIn("available_at<=%s",f.calls[0][0])
        self.assertIn("official_release",f.calls[0][0])
    def test_archive_empty(self):
        with self.assertRaises(FileNotFoundError): Fake().partitions("archive","v1","2020-01-01","2020-01-02")
    def test_archive_no_version(self):
        with self.assertRaises(ValueError): Fake().partitions("archive","","2020-01-01","2020-01-02")
if __name__=="__main__": unittest.main()
