# 기능–코드–테스트 매핑 (FEATURE_MAP)

고친 파일에서 돌릴 테스트를 찾는 표다. 한 행 = 기능 하나. 고칠 때마다 이 표를 읽고, 고친 뒤에는 바뀐 행만 갱신한다(CLAUDE.md 「공통 규칙」의 선별 규칙 · 매핑 유지 규칙).

- **공용** = 모든 화면이 실행하는 코드다. 공용 파일이 바뀌면 매핑을 찾지 않고 전부 돌린다. 공용 파일 목록은 맨 아래에 있다.
- 두 담당이 같은 표를 쓰므로 담당은 직접 쓰지 않는다. 담당이 보고한 행을 메인 대화가 한 번에 적는다.
- 기능 ID · 테스트 ID 규칙은 CLAUDE.md 「이름 규칙」에 있다. 지운 ID는 다시 쓰지 않는다. 테스트 칸이 비어 있으면 아직 테스트를 만들기 전인 기능이다.
- 테스트 칸의 `T-… → test_…`는 테스트 ID와 테스트 함수 이름이다. 여럿이면 `<br>`로 나눈다. ID 검사 테스트(`test_2_ids.py` · `test_3_ids.py`)가 이 표와 테스트 파일이 맞는지 본다.

## 문제 1 — 상품 목록 (CATALOG)

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_ingredients_boundary_and_order | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_sold_out_boundary<br>T-CATALOG-004-FUNC-002 → test_r4_closed_store_excluded | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다(목록 · 상세) | `catalog/models.py:Product.rating_summary` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` | T-CATALOG-005-FUNC-001 → test_r5_average_without_hidden<br>T-CATALOG-005-FUNC-002 → test_r5_no_reviews_and_single_review<br>T-CATALOG-005-FUNC-003 → test_r5_detail_matches_list | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` · `catalog/views.py:product_list` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request | R7 |
| F-CATALOG-008 | 종류를 고르면 그 종류의 상품만 보이고, 종류 칸이 맞게 나온다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-008-FUNC-001 → test_c1_category_filter_and_name | C1 |
| F-CATALOG-009 | (재현) 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:Product.ingredient_names` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` | T-CATALOG-009-REG-001 → test_g1_query_count_independent_of_product_count | G1 |

## 공통 (COMMON)

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-COMMON-001 | 홈 · 상품 목록 · 종류 선택 · 상품 상세 화면이 열린다 | `templates/base.html` (공용) | T-COMMON-001-FUNC-001 → test_pages_open | — |

## 문제 2 — 회원가 (PRICING)

2단계 분석(`notes/analysis-2.md`)에서 담당이 보고한 행이다. 테스트 칸은 3단계에 채운다. `catalog/pricing.py`는 4단계에 만들어지는 새 파일이다(없는 새 파일이 매핑에 없어 전체 테스트가 도는 일을 막으려고 미리 적었다).

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `catalog/pricing.py:member_price`(새) | T-PRICING-001-FUNC-001 → test_p1_basic_tier_shows_list_price | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `catalog/pricing.py:member_price`(새) · `bakery/settings.py:MEMBER_DISCOUNT_RATES` | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다(장바구니 · 주문 완료) | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete`(저장된 값 표시) · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → test_p3_line_total_and_order_total | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html` (공용) · `catalog/context_processors.py:member` (공용) | T-PRICING-004-FUNC-001 → test_p4_banner_rate_matches_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다(장바구니 합계 = 주문 금액) | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:product_detail` | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `templates/partials/header_extra.html` (공용) · `catalog/context_processors.py:member` (공용) · `catalog/pricing.py`(새) | T-PRICING-006-REG-001 → test_g1_all_screens_follow_setting | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` (공용) · `templates/partials/header_extra.html` (공용) · `catalog/pricing.py`(새) · `bakery/settings.py:MEMBER_DISCOUNT_RATES` | T-PRICING-007-REG-001 → test_g2_single_setting_read_no_hardcode | G2 |

- 문제 1의 목록 화면(F-CATALOG-…)도 `member.py:member_price`(목록의 회원가 칸)를 쓴다. 이 파일을 고치면 문제 1의 목록 테스트(F-CATALOG-001~009)도 함께 돌린다.

## 문제 3 — 픽업 예약 (PICKUP)

2단계 분석(`notes/analysis-3.md`)에서 담당이 보고한 행이다. 테스트 칸은 3단계에 채운다. 모든 화면이 실행하는 「공용」 파일은 없다(`reservations/views.py`는 `/reservations/new/` 한 화면에서만 실행된다).

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new`(저장 · 알림 77-84행) | T-PICKUP-001-FUNC-001 → test_ok_accepted_saves_one_reservation_one_notification<br>T-PICKUP-001-FUNC-002 → test_ok_rejected_saves_nothing | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new`(54-59행) | T-PICKUP-002-FUNC-001 → test_rp2_business_hours_boundary | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new`(60-61행) | T-PICKUP-003-FUNC-001 → test_rp3_two_hour_lead_boundary | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new`(49-50행) | T-PICKUP-004-FUNC-001 → test_rp4_seven_days_boundary | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new`(47-48행) | T-PICKUP-005-FUNC-001 → test_rp5_quantity_boundary | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new`(62-70행) | T-PICKUP-006-FUNC-001 → test_rp6_same_time_limit_boundary | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new`(47-70행 if-elif 사슬) | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new`(51-52행) | T-PICKUP-008-REG-001 → test_c1_main_store_closed_monday_rejected_sunday_accepted<br>T-PICKUP-008-REG-002 → test_c1_other_store_uses_its_own_closed_weekday | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new`(63-70행) | T-PICKUP-009-REG-001 → test_c2_same_day_other_time_is_summed<br>T-PICKUP-009-REG-002 → test_c2_other_day_is_not_counted<br>T-PICKUP-009-REG-003 → test_c2_day_boundary_uses_seoul_date | C2 |
| F-PICKUP-010 | 예약 현황 표에는 날짜별 합계가 보이고, 한도를 넘는 날에는 「한도 초과」가 보인다 | `reservations/status.py:daily_status` · `templates/reservations/_status.html` | T-PICKUP-010-FUNC-001 → test_st_status_table_daily_total_and_over_limit | ST |

- 「예약 현황」 표(`F-PICKUP-010`)는 코드가 안 바뀌지만 한도 판단이 바뀌면 보이는 값이 달라지는 기능이다. 3단계 끝에 지킬 기능으로 추가했다(검증 기준 번호 ST).

## 공용 파일 (바뀌면 전부 돌린다)

모든 화면이 실행하는 코드다. 이 가운데 하나라도 바뀌면 매핑을 찾지 않고 전체를 돌린다.

- `templates/base.html` · `templates/partials/header_extra.html` · `templates/partials/nav_extra.html` (모든 화면의 머리글 · 메뉴 · 헤더 배너)
- `catalog/context_processors.py` (모든 화면에 회원 등급을 넘긴다)
- `bakery/settings.py` · `bakery/urls.py` · `bakery/diagnostics.py`
- `catalog/models.py`의 모델 정의(`Category` · `Product` 등 — 속성 하나가 아니라 모델 구조가 바뀔 때)
- `catalog/migrations/` · `reservations/migrations/`
