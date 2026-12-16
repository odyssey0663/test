"""문제 1 회귀 테스트: 상품 목록이 보여 주는 값은 고치기 전후에 그대로여야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
각 테스트 위 주석 한 줄은 그 테스트가 지키는 기능 이름이다(harness/CONTRACT-1.md 「지킬 기능」 표의 말).
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class Features1Test(TestCase):
    def rows(self, url="/products/"):
        return read_rows(self.client.get(url).content)

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        return " ".join(RATING_HEAD.search(html).group(1).split())

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        cake = make_category("케이크", "cake", 1)
        for i in range(5):
            make_product(f"판매 상품 {i}", cake)
        make_product("중지 상품", cake, is_active=False)
        rows = self.rows()
        self.assertEqual(len(rows), 5, f"판매 중 5개 + 판매 중지 1개 → 목록 {len(rows)}줄(5줄이어야 한다)")
        self.assertNotIn("중지 상품", names(rows))

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("우유 식빵", bread)  # 식빵(2)을 먼저, 케이크(1)를 이름순과 다르게 등록한다
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_boundary_and_order(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 셋", cake, ingredients=["호두", "버터", "밀가루"])
        make_product("재료 넷", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        rows = by_name(self.rows())
        self.assertEqual(rows["재료 셋"]["ingredients"], "밀가루, 버터, 호두")
        self.assertEqual(rows["재료 넷"]["ingredients"], "밀가루, 버터, 설탕 외 1개")
        self.assertEqual(rows["재료 다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sold_out_boundary(self):
        cake = make_category("케이크", "cake", 1)
        open1 = make_store("본점")
        make_product("재고 영", cake, stocks=[(open1, 0)], reviews=[4, 5])
        make_product("재고 하나", cake, stocks=[(open1, 1)], reviews=[4, 5])
        rows = by_name(self.rows())
        self.assertEqual(rows["재고 영"]["stock"], "품절")
        self.assertEqual(rows["재고 하나"]["stock"], "1개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_excluded(self):
        cake = make_category("케이크", "cake", 1)
        open1, open2, closed = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        # 리뷰가 둘 있는 상품: 재고와 리뷰를 한꺼번에 합치다 합계가 부풀려지는 실수도 잡는다
        make_product("합산 상품", cake, stocks=[(open1, 3), (open2, 4), (closed, 10)], reviews=[4, 5])
        make_product("휴업만 상품", cake, stocks=[(closed, 5)], reviews=[4, 5])
        rows = by_name(self.rows())
        self.assertEqual(rows["합산 상품"]["stock"], "7개")
        self.assertEqual(rows["휴업만 상품"]["stock"], "품절")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_without_hidden(self):
        cake = make_category("케이크", "cake", 1)
        make_product("별점 상품", cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(by_name(self.rows())["별점 상품"]["rating"], "4.3 (4)")  # 평균 4.25 → 4.3

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_reviews_and_single_review(self):
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰 없음 상품", cake)
        make_product("리뷰 하나 상품", cake, reviews=[5])
        rows = by_name(self.rows())
        self.assertEqual(rows["리뷰 없음 상품"]["rating"], "리뷰 없음")
        self.assertEqual(rows["리뷰 하나 상품"]["rating"], "5.0 (1)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_detail_matches_list(self):
        cake = make_category("케이크", "cake", 1)
        rated = make_product("별점 상품", cake, reviews=[4, 4, 5, 4, (1, True)])
        unrated = make_product("리뷰 없음 상품", cake)
        rows = by_name(self.rows())
        self.assertEqual(self.detail_rating(rated), "4.3 (4)")
        self.assertEqual(self.detail_rating(rated), rows["별점 상품"]["rating"])
        self.assertEqual(self.detail_rating(unrated), "리뷰 없음")
        self.assertEqual(self.detail_rating(unrated), rows["리뷰 없음 상품"]["rating"])

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        make_product("링크 상품", cake, slug="cake-001")
        self.assertEqual(self.rows()[0]["href"], "/products/cake-001/")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("바뀌는 상품", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4])
        first = by_name(self.rows())["바뀌는 상품"]
        self.assertEqual((first["stock"], first["rating"]), ("7개", "4.0 (1)"))
        Stock.objects.filter(store=main, product=product).update(quantity=8)
        Review.objects.create(product=product, rating=2)
        second = by_name(self.rows())["바뀌는 상품"]
        self.assertEqual((second["stock"], second["rating"]), ("12개", "3.0 (2)"))

    # 종류를 고르면 그 종류의 상품만 보이고, 종류 칸이 맞게 나온다
    def test_c1_category_filter_and_name(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("케이크 상품", cake)
        make_product("식빵 상품", bread)
        self.assertEqual(len(self.rows()), 2)
        only_cake = self.rows("/products/?category=cake")
        self.assertEqual([(r["name"], r["category"]) for r in only_cake], [("케이크 상품", "케이크")])
