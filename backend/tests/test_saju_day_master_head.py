"""2027-01-01 정오님(docs/design/2027-ui Saju-Mine): '나의 사주' 머리 "곧게 뻗은 큰 나무로 태어났어요".

그림 이름은 평생운세 첫 줄과 같은 now_me_copy.DAY_MASTER_ROWS[일간].label 이어야 한다(두 화면이 다른 말을 하지 않게).
"""
import unittest

import main
from app.engine.services.now_me_copy import DAY_MASTER_ROWS


class DayMasterHeadTest(unittest.TestCase):
    def test_saju_data_carries_day_master_label(self):
        data = main.get_saju_pillars_and_analysis('가상', 'male', 1978, 3, 13, 'solar', 5)['saju_data']
        self.assertEqual(data['day_stem'], '甲')
        self.assertEqual(data['day_stem_ko'], '갑')
        self.assertEqual(data['day_stem_elem'], 'wood')
        self.assertEqual(data['day_master_label'], DAY_MASTER_ROWS['甲']['label'])
        self.assertEqual(data['pillars_detail']['day']['cg'], '갑')   # 기존 값은 그대로(추가만)

    def test_label_matches_lifetime_first_line(self):
        user = dict(name='가상', gender='female', birth_year=1983, birth_month=12, birth_day=1, sijin_index=8,
                    calendar_type='solar', profile_complete=True)
        saju = main.get_saju_pillars_and_analysis('가상', 'female', 1983, 12, 1, 'solar', 8)['saju_data']
        report = main.generate_detailed_report('daewoon', '기본', '', '', '가상', user=user, is_unlocked=True)
        self.assertIn(f"<strong>{saju['day_master_label']}</strong>", report['content'])


if __name__ == '__main__':
    unittest.main()
