import unittest
from capturador import decode, relevant, name_of

class Tests(unittest.TestCase):
    def test_secret_redaction(self):
        obj, _ = decode('{"name":"auth","msg":{"ssid":"SECRET"}}')
        self.assertEqual(obj["msg"]["ssid"], "[REDACTED]")
    def test_active_id(self):
        obj, _ = decode('{"name":"update","msg":{"active_id":76}}')
        self.assertTrue(relevant(obj, "update"))
    def test_asset_name(self):
        obj, _ = decode('{"asset":"EURUSD-OTC"}')
        self.assertTrue(relevant(obj, "update"))
    def test_tick_name(self):
        self.assertTrue(relevant({}, "tick"))
    def test_name(self):
        obj, _ = decode('{"name":"timeSync"}')
        self.assertEqual(name_of(obj), "timeSync")

if __name__ == "__main__": unittest.main()
