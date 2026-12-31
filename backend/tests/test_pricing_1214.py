"""12/14 정오님 가격 결정: 1복채≈10원 기준으로 올리고, 첫 가입 선물은 250(테마운 하나는 열리고 평생운세는 결제해야 열림)."""
import unittest

import report_access
import wallet_store


class Pricing1214Tests(unittest.TestCase):
    def test_report_prices(self):
        p = report_access.REPORT_PRICES
        self.assertEqual((p["daewoon"], p["sinnian"], p["gunghap"]), (990, 590, 490))
        for key in ("wealth", "business", "venture", "love", "health", "study", "family"):
            self.assertEqual(p[key], 390, key)

    def test_signup_gift_opens_one_theme_but_not_lifetime_or_year(self):
        gift = wallet_store.SIGNUP_GIFT_COINS
        p = report_access.REPORT_PRICES
        self.assertEqual(gift, 250)
        self.assertLess(gift, p["love"] * 2)   # 테마운은 하나까지
        self.assertLess(gift, p["daewoon"])    # 평생운세는 결제해야
        self.assertLess(gift, p["sinnian"])    # 올해운세도


if __name__ == "__main__":
    unittest.main()
