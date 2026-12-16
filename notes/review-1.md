# 문제 1 상품 목록 — 코드 리뷰 (review-diff 본문을 이 대화를 모르는 Explore 서브에이전트에 준 결과)

리뷰어는 `git diff baseline-1` · `git status`로 바뀐 줄을 직접 읽고 `check.py 1`을 한 번 돌렸다. 파일은 고치지 않았다. 아래는 리뷰어 보고를 옮긴 것이다.

## 확인한 결과

| 확인 | 결과 | 근거 |
|---|---|---|
| 약속한 범위 | 통과 | 추적 파일 중 바뀐 것은 `catalog/models.py` · `catalog/views.py` 둘뿐(「수정 파일」과 같다). `git diff baseline-1 --stat -- harness catalog/tests catalog/seeding.py bakery` 출력이 비었다. 템플릿은 그대로다. |
| 기능이 그대로인가 | 통과 | `[회귀 테스트] 8개 중 8개 통과`, `[영향 범위] … 테스트가 없는 기능 0개`, ★ 8개 중 8개 통과(R5는 상세 별점 포함 테스트 3개) |
| 요청을 끝냈나 | 통과 | `[재현 테스트] 1개 중 1개 통과`. 제약 1: `Paginator`·slice 없음. 제약 2: `cache_page`나 저장 코드 없음, 요청마다 새로 조회. 테스트 값에 맞춘 분기·상수 없음. |

## 뮤테이션 두 건의 판단 (코드를 읽고 판단했다. 리뷰어는 `mutate.py`를 돌리지 않았다)

- **`extra-query-per-row`를 G1이 놓친 것 — 수정 뒤에는 N+1이 아니게 된 정상 결과다. 테스트 구멍이 아니다.** 이 뮤테이션은 템플릿에 `product.reviews.count`를 더한다. 이제 `reviews`를 `prefetch_related`로 미리 읽어서, Django의 `QuerySet.count()`는 결과 캐시가 차 있으면 쿼리를 내지 않는다(`.venv/Lib/site-packages/django/db/models/query.py:599-610`). 그래서 이 뮤테이션은 쿼리를 늘리지 못한다. prefetch하지 않은 관계를 줄마다 건드리면 G1(`catalog/tests/test_1_problem.py:19-27`)이 실패한다.
- **`closed-store-stock`이 「적용할 수 없음」 — 정상이다.** 이 뮤테이션은 `models.py`에서 `store__is_open=True`를 찾는데, 수정으로 그 줄이 `if stock.store.is_open`(`catalog/models.py:62`)이 되어 find가 안 맞는다. R4는 지켜진다: `stock_total`은 영업 중인 매장의 수량만 더하고(`Prefetch("stocks", queryset=Stock.objects.select_related("store"))`로 매장까지 한 번에 읽는다), R4 테스트 둘(휴업 제외 · 품절 경계)이 통과했다.

## 세 속성이 prefetch 없이 불릴 때

호출처는 `product_list.html:23,24,27`과 `product_detail.html:21`뿐이다. 상세 뷰(`shop_views.py:14-28`)는 prefetch 없이 불러 온다. 그때 `.all()`은 그 호출에서 DB를 조회하므로 값은 같고 쿼리만 하나 더 나간다. `test_r5_detail_matches_list`가 통과한다.

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `harness/problems/p1_product_list.py:152-166` (`extra-query-per-row`) | 방법 B가 reviews를 prefetch해서 `product.reviews.count`는 추가 쿼리를 내지 않는다. 뮤테이션이 뜻을 잃었다. | 참여자가 정의를 prefetch하지 않은 관계를 줄마다 쿼리하는 식으로 바꾼다(예: `product.ingredients.filter(name__gt="").count`). 검증 도구라 수정 스킬은 고치지 않는다. |
| 참고 | `harness/problems/p1_product_list.py:104-108` (`closed-store-stock`) | find `store__is_open=True`가 수정 뒤 코드에 없어 적용할 수 없다. 수정이 R4를 어긴 것은 아니다. | find를 `if stock.store.is_open`, replace를 `if True`로 바꾸면 휴업 재고까지 더하는 뮤테이션이 된다. R4 테스트가 잡는지 다시 돌려 본다. |
| 참고 | `catalog/models.py:53-54` | 정렬이 DB에서 파이썬으로 옮겨졌다. DB collation이 파이썬 순서와 다르면 가나다순이 달라질 수 있다(추측). | R3 테스트가 통과하므로 조치는 필요 없다. 알아 두기만 한다. |
