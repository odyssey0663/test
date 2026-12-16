# 문제 2 회원가 — 코드 리뷰 (review-diff 본문을 이 대화를 모르는 Explore 서브에이전트에 준 결과)

리뷰어는 `git diff baseline-2` · `git status`로 바뀐 줄을 직접 읽고 `check.py 2`를 한 번 돌렸다. 파일은 고치지 않았다. 아래는 리뷰어 보고를 옮긴 것이다.

## 확인한 결과

| 확인 | 결과 | 근거 |
|---|---|---|
| 약속한 범위 | 통과 | 바뀐 파일 4개(`catalog/context_processors.py` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`) + 새 파일 `catalog/pricing.py` = CONTRACT-2 「수정 파일」 5개와 같다. `harness/` · `catalog/tests/` · `reservations/` · seed · `bakery/`는 그대로이고 `bakery/settings.py:69`의 설정값 10도 그대로다(제약 3). |
| 기능이 그대로인가 | 통과 | `[회귀 테스트] 4개 중 4개 통과`(P1~P4 ★), `[재현 테스트] 3개 중 3개 통과`(C1 · G1 · G2), `[영향 범위] … 테스트가 없는 기능 0개`, `test_2_ids.py` 3개 중 3개 통과. 목록의 회원가 칸(`product_list.html:22`)은 `member.py`의 필터가 `pricing.member_price`를 부르며 식은 이전과 같다. |
| 요청을 끝냈나 | 통과 | 다섯 화면이 모두 `catalog/pricing.py`를 거친다. 설정을 읽는 곳은 `catalog/pricing.py:11` 하나(제약 1), 화면 코드에 할인 숫자 · 버림 규칙이 없다(제약 2), 금액 표시는 `won` 필터 그대로(제약 4). |

## 살펴보라고 한 항목에 대한 답

- 일반 등급 정가: `unit_price`는 `tier == "basic"`이면 `member_price`를 거치지 않고 정가를 돌려준다(rate 0이어도 10원 단위로 깎이지 않는다).
- 옛 주문: 주문 완료 화면은 저장된 `OrderLine.unit_price`를 보여 주며 이번 변경은 새 주문의 저장값만 바꾼다. 기존 행과 충돌하지 않는다.
- 배너 문구 형식 「골드 회원 N% 할인」은 그대로다(`header_extra.html:11`, P4 테스트 통과).
- 예약 화면(`templates/reservations/new.html` · `done.html`)도 `base.html`을 쓰므로 context processor가 함께 돈다. 세션 기본값 `basic`이라 `discount_rate("basic")` = 0이다. 문제 2 범위 검사는 예약 화면을 돌리지 않으므로 끝의 `check.py all`로 확인한다(메인 대화가 돌려서 통과).

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/context_processors.py:13` | 세션 `member_tier`가 `basic`/`gold` 밖의 값이면 이제 모든 화면이 500이 된다(이전에는 상세 화면에서만 KeyError). 정상 경로에서는 `TIERS` 안의 값만 저장되어 발생하지 않는다(`shop_views.py:30`). | 지금 고칠 필요는 없다. 방어하려면 `pricing.discount_rate`가 `.get(tier, 0)`을 쓰게 하거나 알 수 없는 등급을 `basic`으로 처리한다. 요청 범위 밖일 수 있다. |
| 참고 | `catalog/pricing.py:14-17` | `member_price(price, "basic")`을 직접 부르면 정가가 10원 단위가 아닐 때 정가와 달라질 수 있다. `unit_price`는 일반 등급을 따로 처리해 안전하다. 현재 seed 가격에서는 발생하지 않는다(추측). | 조치 불필요. |

---

# 두 번째 리뷰 — code-review 절차 (Standards · Spec 두 축, 범위 `baseline-2` ~ `fixed-2`)

두 번째 리뷰어가 `.claude/skills/code-review/SKILL.md`의 절차를 직접 따라 두 축을 차례로 봤다(커밋 `6f1b7a6` 하나, 앱 코드 5개). 이슈 트래커 · `GLOSSARY.md` · ADR은 없어서 건너뛰고 명세는 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`를 썼다. 파일은 고치지 않았다. 지적은 가설이므로 메인 대화가 확인한 뒤 받는다.

## Standards — 필수 수정: 없음 · 참고 3

| 참고 | 내용 | 확인 후 판단 |
|---|---|---|
| possible Middle Man | `catalog/templatetags/member.py:14-17`의 `member_price` 필터는 `pricing.member_price`로 넘기기만 한다. 다만 템플릿이 필터로 부르는 진입점이라 필요하다. | 받지 않는다(템플릿이 부르는 자리라 없앨 수 없다). |
| possible Repeated Switches / Primitive Obsession | 등급 문자열이 `TIERS`(`shop_views.py:9`) · `TIER_LABELS`(`context_processors.py:5`) · `pricing.unit_price`의 `tier == "basic"`(`pricing.py:21`) · 설정 표의 키에 따로 있다. `pricing.py:21`의 분기는 설정의 basic이 0이면 중복이지만, 설정이 0이 아닌 값으로 바뀌어도 일반 등급은 정가여야 하므로(P1) 방어로 의미가 있다(추측). 이번 변경이 만든 것이 아니라 기존 구조와 같은 모양이다. | 받지 않는다(기존 구조, 요청 범위 밖). |
| 알아 둘 것 | `context_processors.member`가 이제 모든 요청에서 `pricing.discount_rate(tier)`를 부른다. 세션의 등급은 `TIERS` 안의 값만 저장되어 KeyError는 나지 않는다. 설정 표에서 등급 키를 빼면 모든 화면이 깨진다. | 앞선 리뷰의 참고 1과 같다. 지금 고치지 않는다. |

- 절대 import(`from catalog import pricing`)와 상대 import(`from . import pricing`)가 파일마다 갈린다. 어느 쪽이 관례인지 확정할 근거가 없다(지적 아님).

## Spec — 필수 수정: 없음 · 참고 1

- P1: `unit_price`가 일반 등급이면 정가를 그대로 돌려준다. P2: 상세 · 장바구니 · 주문 · 목록이 모두 `pricing.member_price`를 거친다(4,350 → 3,910원, 5,000 → 4,500원, 장바구니의 반올림 3,920원은 사라짐). P3: 장바구니와 주문 모두 `unit_price * quantity`로 식을 바꾸지 않았다. P4: 배너가 `{{ member_discount_rate }}`를 출력하고 10%일 때 문구는 「골드 회원 10% 할인」 그대로다.
- 제약 1 · 2: 설정을 읽는 곳은 `pricing.py:11` 한 곳이고 화면 코드의 `0.9` · 「10%」는 없어졌다(G1 5/5, G2 통과). `pricing.py` 안의 `100 − rate`, `// 100`, `% 10`은 규칙 자체이고 계산 모듈 안이라 「화면 코드」가 아니다. 제약 3: `bakery/settings.py`는 그대로(값 10). 제약 4: 금액 형식과 화면 구성은 그대로, 배너 문구의 숫자 자리만 변수로 바꿨다.
- 참고: 15%일 때 주문 완료는 저장된 `unit_price`를 그대로 보여 주므로 새 계산을 따르고, 이미 저장된 과거 주문은 바뀌지 않는다(정상). 브라우저에서 15%로 덮어쓴 실제 화면은 직접 보지 못했고 G1 테스트(5/5)로 갈음했다(추측).

**결론: 두 축 모두 필수 수정 없음.**
