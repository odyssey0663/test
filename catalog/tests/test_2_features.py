"""문제 2 회귀 테스트: 회원가 화면은 고치기 전후에 그대로여야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
장바구니 단가 3,920원은 알려진 버그(재현 C1)라서 골드 4,350원 줄의 장바구니 칸은 여기서 확인하지 않는다.
각 테스트 위 주석은 그 테스트가 지키는 기능 이름과 ID다(harness/CONTRACT-2.md 「지킬 기능」 표).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class Features2Test(TestCase):
    def setUp(self):
        self.category = make_category("식빵", "bread")

    def product(self, price, name=None):
        return make_product(name or f"빵{price}", self.category, price=price)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_shows_list_price(self):
        # Given: 정가 4,350원 상품 · 정가 2,995원 상품(정답 데이터셋 한 줄 = 한 행)
        slug_4350 = self.product(4350).slug
        slug_2995 = self.product(2995).slug

        # 정가 4,350원 상품을 일반 등급으로 → 4,350원 (2개: 합계 8,700원)
        with self.subTest(case="일반 등급 4,350원"):
            seen = screen_prices(self.client, slug_4350, quantity=2, tier="basic")  # When
            for screen in ("list", "detail", "cart_unit", "order_unit"):  # Then
                self.assertEqual(seen[screen], "4,350원", f"일반 등급 {screen}")
            self.assertEqual(seen["cart_total"], "8,700원")
            self.assertEqual(seen["order_total"], "8,700원")

        # 같은 상품을 골드 등급으로 → 3,910원 (장바구니 칸은 재현 C1이 맡는다)
        with self.subTest(case="같은 상품 골드 등급"):
            seen = screen_prices(self.client, slug_4350, quantity=2, tier="gold")
            for screen in ("list", "detail", "order_unit"):
                self.assertEqual(seen[screen], "3,910원", f"골드 등급 {screen}")

        # 일반 등급, 정가 2,995원 상품 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음
        with self.subTest(case="일반 등급 2,995원 3개"):
            seen = screen_prices(self.client, slug_2995, quantity=3, tier="basic")
            self.assertEqual(seen["cart_unit"], "2,995원")
            self.assertEqual(seen["order_unit"], "2,995원")
            self.assertEqual(seen["cart_line"], "8,985원")
            self.assertEqual(seen["cart_total"], "8,985원")
            self.assertEqual(seen["order_total"], "8,985원")
            self.assertEqual(seen["banner"], "")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        # Given: 정답 데이터셋 — (정가, 회원가)
        # 4,350 × 90 ÷ 100 = 3,915 → 3,910원 / 5,000 × 90 ÷ 100 = 4,500원
        for price, expected in [(4350, "3,910원"), (5000, "4,500원")]:
            with self.subTest(price=price):
                slug = self.product(price).slug
                seen = screen_prices(self.client, slug, quantity=2, tier="gold")  # When
                # Then: 목록 · 상세 · 주문 단가(장바구니 단가는 재현 C1이 맡는다)
                self.assertEqual(seen["list"], expected, "목록")
                self.assertEqual(seen["detail"], expected, "상세")
                self.assertEqual(seen["order_unit"], expected, "주문")
                if price == 5000:  # 버릴 끝자리가 없으면 장바구니도 지금 규칙과 같다
                    self.assertEqual(seen["cart_unit"], expected, "장바구니")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_total_and_order_total(self):
        # Given: 회원가 3,910원 상품(정가 4,350원)과 4,500원 상품(정가 5,000원)
        slug_3910 = self.product(4350).slug
        slug_4500 = self.product(5000).slug

        # 골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원 (3,910 × 2)
        with self.subTest(case="3,910원 2개"):
            seen = screen_prices(self.client, slug_3910, quantity=2, tier="gold")  # When
            self.assertEqual(seen["order_total"], "7,820원")  # Then: 한 줄이라 주문 금액 = 줄 금액
            self.assertEqual(seen["order_unit"], "3,910원")

        # 골드 주문, 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원 (7,820 + 4,500)
        with self.subTest(case="3,910원 2개 + 4,500원 1개"):
            set_tier(self.client, "gold")  # Given: 장바구니를 비우고 두 상품을 담는다
            self.client.post("/cart/clear/")
            self.client.post(f"/cart/add/{slug_4500}/", {"quantity": 1})
            self.client.post(f"/cart/add/{slug_3910}/", {"quantity": 2})
            page = self.client.post("/order/", follow=True).content.decode("utf-8")  # When
            lines = {row["slug"]: row["line_total"] for row in _rows(page, "data-line")}
            self.assertEqual(lines[slug_3910], "7,820원")  # Then
            self.assertEqual(lines[slug_4500], "4,500원")
            self.assertEqual(_text(page, "order-total"), "12,320원")

        # 장바구니 화면: 줄 금액 = 그 줄의 단가 × 수량, 합계 = 줄 금액의 합 (단가 값 자체는 C1이 맡아 확인하지 않는다)
        with self.subTest(case="장바구니 줄 금액 = 단가 × 수량 · 합계 = 줄 금액의 합"):
            slug_2995 = self.product(2995).slug
            set_tier(self.client, "gold")  # Given: 상품 셋(수량 2 · 1 · 3)을 담은 장바구니
            self.client.post("/cart/clear/")
            self.client.post(f"/cart/add/{slug_3910}/", {"quantity": 2})
            self.client.post(f"/cart/add/{slug_4500}/", {"quantity": 1})
            self.client.post(f"/cart/add/{slug_2995}/", {"quantity": 3})
            cart = self.client.get("/cart/").content.decode("utf-8")  # When
            cart_rows = _rows(cart, "data-line")
            money = lambda text: int("".join(ch for ch in text if ch.isdigit()))
            self.assertEqual(len(cart_rows), 3)  # Then
            for row in cart_rows:
                self.assertEqual(money(row["line_total"]), money(row["unit_price"]) * int(row["quantity"]), row["slug"])
            self.assertEqual(money(_text(cart, "cart-total")), sum(money(row["line_total"]) for row in cart_rows))

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        # Given: 할인율 10%인 골드 등급(운영 설정 그대로), 상품 하나
        slug = self.product(4350).slug
        set_tier(self.client, "gold")

        # 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」 (상세 · 목록 · 장바구니 화면)
        for url in (f"/products/{slug}/", "/products/", "/cart/"):
            with self.subTest(url=url):
                page = self.client.get(url).content.decode("utf-8")  # When
                self.assertEqual(_text(page, "member-banner"), "골드 회원 10% 할인")  # Then

        # 실제 적용 할인율과 같다: 4,350원이 10% 할인(3,910원)으로 보인다
        with self.subTest(case="적용 할인율"):
            seen = screen_prices(self.client, slug, quantity=1, tier="gold")
            self.assertEqual(seen["banner"], "골드 회원 10% 할인")
            self.assertEqual(seen["detail"], "3,910원")
