"""문제 3 회귀 테스트: 픽업 예약이 받고 거절하는 결과는 고치기 전후에 그대로여야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 정한 값이다. 지금 화면 값을 베끼지 않았다.
공통 조건: 본점 08:00~20:00 · 월요일 휴무, 상품 호두 깜빠뉴(본점 하루 한도 12개), 지금 = 2026-12-01(화) 14:00 서울 시각.
날짜는 화~토만 쓴다(월 · 일은 재현 테스트 test_3_problem.py 의 몫).
각 테스트 위 주석 한 줄은 그 테스트가 지키는 기능 이름 · 기능 ID · 테스트 ID다(harness/CONTRACT-3.md · notes/FEATURE_MAP.md).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"

MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_FULL_2_LEFT = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class Features3Test(TestCase):
    def setUp(self):
        # Given: 본점(08:00~20:00, 월요일 휴무) · 호두 깜빠뉴(본점 하루 한도 12개)
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def check_rows(self, rows):
        """정답 데이터셋 한 줄 = subTest 한 행. rows = (날짜, 시각, 수량, 정답 문구 또는 None=예약 완료)"""
        for date, time, qty, expected in rows:
            with self.subTest(date=date, time=time, qty=qty):
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, qty, date, time)
                if expected is None:  # Then
                    self.assertTrue(result["ok"], f"{date} {time} {qty}개는 예약 완료여야 한다: {result['message']}")
                else:
                    self.assertEqual(result["message"], expected)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepted_saves_one_reservation_one_notification(self):
        # Given: 수요일 11:00, 2개 (setUp 데이터)
        with frozen_now(NOW):
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")  # When
        # Then
        self.assertTrue(result["ok"], result["message"])
        self.assertTrue(result["message"].startswith("예약 완료"))
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-002
    def test_ok_rejected_saves_nothing(self):
        # Given: 거절되는 예약 11개
        with frozen_now(NOW):
            result = reserve(self.client, self.store, SLUG, 11, "2026-12-02", "11:00")  # When
        # Then
        self.assertEqual(result["message"], MSG_QUANTITY)
        self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_business_hours_boundary(self):
        self.check_rows([
            ("2026-12-02", "19:30", 1, None),
            ("2026-12-02", "19:31", 1, MSG_HOURS),
            ("2026-12-02", "08:00", 1, None),
            ("2026-12-02", "07:59", 1, MSG_HOURS),
        ])

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_two_hour_lead_boundary(self):
        self.check_rows([
            ("2026-12-01", "16:00", 1, None),
            ("2026-12-01", "15:59", 1, MSG_LEAD),
        ])

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_seven_days_boundary(self):
        self.check_rows([
            ("2026-12-08", "11:00", 1, None),
            ("2026-12-09", "11:00", 1, MSG_DAYS),
        ])

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_boundary(self):
        self.check_rows([
            ("2026-12-02", "11:00", 10, None),
            ("2026-12-02", "11:00", 11, MSG_QUANTITY),
            ("2026-12-03", "11:00", 1, None),
            ("2026-12-03", "11:00", 0, MSG_QUANTITY),
        ])

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_limit_boundary(self):
        # Given: 한도 12, 12-02 11:00에 이미 10개
        Reservation.objects.create(
            store=self.store, product=self.product, quantity=10, pickup_at=at("2026-12-02 11:00"), created_at=at(NOW)
        )
        # 같은 11:00에 3개는 거절, 2개는 딱 채워 받는다(거절한 뒤에 받아야 앞 행이 뒤 행을 바꾸지 않는다)
        self.check_rows([
            ("2026-12-02", "11:00", 3, MSG_FULL_2_LEFT),
            ("2026-12-02", "11:00", 2, None),
        ])

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # Given: 마지막 행용 — 12-01 15:30에 이미 10개(한도 12)
        Reservation.objects.create(
            store=self.store, product=self.product, quantity=10, pickup_at=at("2026-12-01 15:30"), created_at=at(NOW)
        )
        self.check_rows([
            ("2026-12-09", "11:00", 11, MSG_QUANTITY),  # 수량 + 날짜 → 수량
            ("2026-12-09", "20:00", 1, MSG_DAYS),  # 날짜 + 영업시간 → 날짜
            ("2026-12-02", "07:00", 1, MSG_HOURS),  # 영업시간만(2시간 규칙은 걸리지 않음)
            ("2026-12-01", "15:30", 3, MSG_LEAD),  # 2시간 + 한도 → 2시간
        ])
        self.assertEqual(saved_counts()["reservations"], 1)  # 거절한 예약은 저장되지 않았다(미리 넣은 1건뿐)

    # 기능: 예약 현황 표에는 날짜별 합계가 보이고, 한도를 넘는 날에는 「한도 초과」가 보인다 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_st_status_table_daily_total_and_over_limit(self):
        # Given: 한도 12. 날짜마다 시각이 다른 예약 둘씩 — 합계 = 수량의 합(12-02는 7+5=12, 12-03은 10+3=13)
        for when, qty in [("2026-12-02 11:00", 7), ("2026-12-02 12:00", 5), ("2026-12-03 11:00", 10), ("2026-12-03 12:00", 3)]:
            Reservation.objects.create(store=self.store, product=self.product, quantity=qty, pickup_at=at(when), created_at=at(NOW))
        with frozen_now(NOW):
            html = self.client.get("/reservations/new/").content.decode("utf-8")  # When: 예약 화면을 연다
        # Then: 날짜 · 정답 합계 · 정답 상태 한 줄 = subTest 한 행(합계 = 한도는 정상, 한 칸 넘으면 한도 초과)
        for date_label, total, state in [("12-02(수)", "12개", "정상"), ("12-03(목)", "13개", "한도 초과")]:
            with self.subTest(date=date_label):
                row = re.search(r"<tr>\s*<td data-col=\"date\">" + re.escape(date_label) + r"</td>(.*?)</tr>", html, flags=re.S)
                self.assertIsNotNone(row, f"{date_label} 행이 표에 보여야 한다")
                text = " ".join(re.sub(r"<[^>]+>", " ", row.group(1)).split())
                self.assertIn(f"{total} 12개 {state}", text)
