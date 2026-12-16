"""문제 2 재현 테스트: 골드 회원 금액이 화면마다 다르다. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 장바구니 단가 3,920원을 정답으로 옮기지 않았다.
각 테스트 위 주석은 그 테스트가 지키는 기능 이름과 ID다(harness/CONTRACT-2.md 「재현 테스트」 표).
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class Problem2Test(TestCase):
    def setUp(self):
        category = make_category("식빵", "bread")
        # 호두 깜빠뉴: 정가 4,350원 (1단계 재현과 같은 조건)
        self.slug = make_product("호두 깜빠뉴", category, price=4350, slug="walnut-campagne").slug

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        # Given: 골드 등급, 호두 깜빠뉴(4,350원) 2개 — 규칙: 4,350 × 90 ÷ 100 = 3,915 → 3,910원, 3,910 × 2 = 7,820원
        # When: 목록 → 상세 → 장바구니 → 주문을 따라 한다
        seen = screen_prices(self.client, self.slug, quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액
        self.assertEqual(
            (seen["detail"], seen["cart_unit"], seen["cart_total"], seen["order_total"]),
            ("3,910원", "3,910원", "7,820원", "7,820원"),
        )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_screens_follow_setting(self):
        # Given: 할인율을 15%로 덮어쓴다 — 규칙: 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 배너 「골드 회원 15% 할인」
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드 등급으로 다섯 화면을 본다
            report = follow_report(screen_prices(self.client, self.slug, quantity=2, tier="gold"))
        # Then: 다섯 곳 모두 따른다(5/5)
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, 5, describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_single_setting_read_no_hardcode(self):
        # Given: 앱 코드(catalog/*.py · templates/*.html)
        # When: 설정 접근 위치와 하드코딩 위치를 찾는다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(
            (len(found["setting_reads"]), len(found["literals"])),
            (1, 0),
            f"설정 참조 {found['setting_reads']} · 하드코딩 {found['literals']}",
        )
