"""문제 3 재현 테스트: 휴무 요일 판단과 하루 한도 합계 — 지금은 틀려서 실패하는 것이 정상이다(고친 뒤 통과).

맞다고 볼 값은 업무 규칙(docs/rules-3.md RP1 · RP6, 결정 테이블 E2 · E3 · E8 · E9)으로 정한 값이다.
공통 조건: 지금 = 2026-12-01(화) 14:00 서울 시각. 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴 본점 하루 한도 12개.
시드의 다른 매장: 판교점 10:00~20:00 · 화요일 휴무(reservations/seeding.py 의 HOURS).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"

MSG_FULL_2_LEFT = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class Problem3Test(TestCase):
    def setUp(self):
        # Given: 본점(08:00~20:00, 월요일 휴무) · 호두 깜빠뉴(본점 하루 한도 12개)
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def existing(self, when, qty):
        Reservation.objects.create(
            store=self.store, product=self.product, quantity=qty, pickup_at=at(when), created_at=at(NOW)
        )

    def check_rows(self, store, rows):
        """정답 데이터셋 한 줄 = subTest 한 행. rows = (날짜, 시각, 수량, 정답 문구 또는 None=예약 완료)"""
        for date, time, qty, expected in rows:
            with self.subTest(store=store.name, date=date, time=time, qty=qty):
                before = saved_counts()
                with frozen_now(NOW):  # When
                    result = reserve(self.client, store, SLUG, qty, date, time)
                if expected is None:  # Then
                    self.assertTrue(result["ok"], f"{store.name} {date} {time} {qty}개는 예약 완료여야 한다: {result['message']}")
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved_counts(), before, "거절하면 아무것도 저장하지 않는다")

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_main_store_closed_monday_rejected_sunday_accepted(self):
        self.check_rows(self.store, [
            ("2026-12-07", "11:00", 2, "선택한 날(월요일)은 본점 휴무일입니다."),  # E2 월요일
            ("2026-12-06", "11:00", 2, None),  # E3 일요일은 휴무가 아니다
        ])

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-002
    def test_c1_other_store_uses_its_own_closed_weekday(self):
        # Given: 판교점(10:00~20:00, 화요일 휴무)
        pangyo = make_pickup_store("판교점", opens=10, closes=20, closed_weekday=1)
        self.check_rows(pangyo, [
            ("2026-12-08", "11:00", 2, "선택한 날(화요일)은 판교점 휴무일입니다."),  # 화요일 휴무
            ("2026-12-07", "11:00", 2, None),  # 월요일은 판교점 휴무가 아니다
        ])

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_same_day_other_time_is_summed(self):
        # Given: 한도 12, 12-02 11:00에 이미 10개 (E8 · E9)
        self.existing("2026-12-02 11:00", 10)
        self.check_rows(self.store, [
            ("2026-12-02", "12:00", 3, MSG_FULL_2_LEFT),  # 10 + 3 > 12
            ("2026-12-02", "12:00", 2, None),  # 10 + 2 = 12 딱 채움
        ])

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-002
    def test_c2_other_day_is_not_counted(self):
        # Given: 12-03 11:00에 이미 10개 — 다른 날이라 12-02에는 세지 않는다
        self.existing("2026-12-03 11:00", 10)
        self.check_rows(self.store, [("2026-12-02", "12:00", 10, None)])

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-003
    def test_c2_day_boundary_uses_seoul_date(self):
        # Given: 서울 08:00은 UTC로는 전날 23:00이다. 합계는 서울 날짜로 센다.
        self.existing("2026-12-02 08:00", 10)  # 서울 12-02 (UTC 12-01 23:00)
        self.existing("2026-12-03 08:00", 1)  # 서울 12-03 (UTC 12-02 23:00)
        self.check_rows(self.store, [
            ("2026-12-02", "12:00", 3, MSG_FULL_2_LEFT),  # 08:00의 10개가 12-02 합계에 들어간다(합계 10)
            ("2026-12-02", "12:00", 2, None),  # 12-03 08:00의 1개는 12-02 합계에 들어가지 않는다(10 + 2 = 12)
        ])
