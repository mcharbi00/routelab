import unittest

from mesurer import plus_long_silence


class TestPlusLongSilence(unittest.TestCase):
    def test_trouve_le_plus_grand_trou(self):
        sortie = """PING 10.2.0.10 (10.2.0.10) 56(84) bytes of data.
[100.00] 64 bytes from 10.2.0.10: icmp_seq=1 ttl=62 time=0.2 ms
[100.02] 64 bytes from 10.2.0.10: icmp_seq=2 ttl=62 time=0.2 ms
[101.50] From 10.1.0.2 icmp_seq=3 Destination Net Unreachable
[103.02] 64 bytes from 10.2.0.10: icmp_seq=150 ttl=61 time=0.3 ms
"""
        self.assertAlmostEqual(plus_long_silence(sortie), 3.0)


if __name__ == "__main__":
    unittest.main()
