"""ID 검사(문제 3 담당 쪽): reservations 쪽 테스트(PICKUP 영역)와 매핑 표의 연결.

표 자체의 형식 · 중복 검사는 catalog/tests/test_2_ids.py 가 한 번 한다. 공통 로직은 catalog/tests/ids.py.
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids


class IdsPickupSideTest(SimpleTestCase):
    def test_ids_pickup_links_match_test_files(self):
        errors = ids.link_errors(ids.load_rows(), {"PICKUP"}, ["reservations"])
        self.assertEqual(errors, [], "매핑 표와 reservations 테스트 파일이 어긋난다:\n  " + "\n  ".join(errors))
