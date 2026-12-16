"""ID 검사(문제 2 담당 쪽): 매핑 표의 형식 · 중복 · 번호 어긋남과, catalog 쪽 테스트(CATALOG · PRICING · COMMON 영역)의 연결.

공통 로직은 catalog/tests/ids.py. 기능 · 테스트 ID 규칙은 CLAUDE.md 「이름 규칙」, 표는 notes/FEATURE_MAP.md.
"""

from django.test import SimpleTestCase

from catalog.tests import ids


class IdsCatalogSideTest(SimpleTestCase):
    def setUp(self):
        self.rows = ids.load_rows()

    def test_ids_map_has_rows(self):
        self.assertTrue(self.rows, "notes/FEATURE_MAP.md 에서 기능 행을 하나도 읽지 못했다")

    def test_ids_map_format_unique_and_numbered(self):
        errors = ids.map_errors(self.rows)
        self.assertEqual(errors, [], "ID 형식 · 중복 · 번호 어긋남:\n  " + "\n  ".join(errors))

    def test_ids_catalog_links_match_test_files(self):
        errors = ids.link_errors(self.rows, {"CATALOG", "PRICING", "COMMON"}, ["catalog"])
        self.assertEqual(errors, [], "매핑 표와 catalog 테스트 파일이 어긋난다:\n  " + "\n  ".join(errors))
