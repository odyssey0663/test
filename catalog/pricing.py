"""회원 등급별 할인율과 회원가 계산 — 화면(뷰 · 템플릿)이 모두 여기를 부른다.

할인율은 운영 설정의 할인율 표(MEMBER_DISCOUNT_RATES)에서 이 파일만 읽는다. 화면 코드에는 할인 숫자를 적지 않는다.
"""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(단위: %)."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가에서 할인율만큼 깎고 10원 미만을 버린 회원가(원)."""
    discounted = price * (100 - discount_rate(tier)) // 100
    return discounted - discounted % 10


def unit_price(price, tier):
    """화면에 보이는 단가: 일반 등급은 정가, 그 밖의 등급은 회원가."""
    return price if tier == "basic" else member_price(price, tier)
