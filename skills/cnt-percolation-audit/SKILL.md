---
name: cnt-percolation-audit
description: Audit CNT conductivity by specimen, loading basis, direction and declared conductivity criterion. CNT 농도별 전도도 결과를 측정 방향과 독립 시편 증거에 따라 검수한다. 전이 양쪽이 측정 범위에 들어오는지, 검출한계와 시편 편차가 판단에 어떤 영향을 주는지 확인할 때 사용한다.
---

Keep in-plane and through-plane measurements distinct. Use one row per independently identified specimen within a direction. Repeated readings do not create extra specimens. Declare the CNT loading denominator and keep censored values as numeric upper bounds.

Run `python scripts/audit_percolation.py references/sample.json` from this skill folder. The sample is synthetic.


# CNT 퍼콜레이션 검수

하나의 소재 계열과 동일한 측정 프로토콜을 기준으로 입력을 만든다. 농도 분모가 고형분 기준인지 등 조성 기준을 확인하고, 질량분율과 부피분율이 섞이지 않게 한다. 면내와 두께 방향을 구분한다. 저항에서 전도도로 환산한 경우 방향과 전극 형상을 확인한다. 한 시편을 여러 번 읽은 값은 장비 반복성으로 기록하고 시편 개수는 한 개로 센다.

사전에 정의한 전도도 기준과 농도별 최소 독립 시편 수를 입력한다. 검출한계 미만 값에는 상한을 넣는다. 아래 스크립트는 각 방향에서 기준 이하·이상 양쪽 근거를 확인해 관측 농도 사이의 전이 구간을 보고하고, 혼재·부족·역전 상태도 남긴다. 이 구간은 지정한 전도도 기준과 측정 간격에 따른 결과다. 퍼콜레이션 모형의 임계 농도·지수 또는 추정 신뢰구간은 모형 적합과 재현 실험에서 구한다.

Python 3.10 이상으로 `scripts/audit_percolation.py`를 실행한다. [입력 예제](references/sample.json)에는 방향별 농도, 독립 시편 ID, 양적 측정값과 검출한계 미만 값을 기록하는 형식이 있다.

```sh
python /path/to/audit_percolation.py /path/to/measurements.json
```

종료 코드 `0`은 입력된 모든 방향에서 양쪽 전이 근거 확인, `1`은 범위 한쪽 근거 부족·반복 부족·역전 등으로 일부 판단 미확정, `2`는 입력 형식 오류다. 실데이터를 비교할 때는 농도 수준별 반복 수와 측정 구간을 그대로 보고한다.
