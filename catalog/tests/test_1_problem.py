"""문제 1 재현 테스트: 목록을 여는 쿼리 수가 상품 수와 무관해야 한다(고치기 전에는 실패하는 것이 맞다)."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products

LIMIT = 8  # 검증 기준 G1: 쿼리 수 상한


class Problem1Test(TestCase):
    def queries_for_list(self):
        with CaptureQueriesContext(connection) as captured:
            self.client.get("/products/")
        return len(captured)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        make_products(5)
        few = self.queries_for_list()
        make_products(20)
        many = self.queries_for_list()
        self.assertEqual(
            few, many, f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)"
        )
        self.assertLessEqual(many, LIMIT, f"상품 25개 → 쿼리 {many}개(상한 {LIMIT}개)")
