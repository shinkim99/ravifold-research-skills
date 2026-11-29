---
name: cycle-rate-audit
description: Audit battery cycle and rate-capability reports using an independent test plan and normalized instrument exports. 배터리 충방전 사이클·율특성 결과를 독립 검수한다. 원데이터와 보고 결과의 마지막 완료 사이클, 방전 방향, 활성질량 분모, 기준 C-rate와 복귀율을 대조할 때 사용한다.
---

Compare the last completed cycle, charge/discharge mapping, active mass, baseline and recovery phases. Use verified positive capacity magnitudes in mAh. Select completed cycles at the same C-rate for baseline and recovery.

Run `python scripts/audit_cycle_rate.py references/sample.json` from this skill folder. The sample is synthetic.


# 사이클·율특성 검수

측정 장비 내보내기와 장비 로그 또는 시험 계획을 먼저 읽는다. 중간에 끊긴 사이클은 별도로 표시하고, 마지막 **완료** 사이클 번호를 보고 결과에서 역으로 추정하지 않는다. 충전·방전 방향은 장비 스텝과 시험 정의로 정한다. 반전지라는 이유로 장비의 부호 또는 방향을 자동으로 뒤집지 않는다.

장비 어댑터나 검토자가 확인한 사이클별 적산값을 **양의 용량 크기(mAh)** 로 정규화한다. 활성질량의 대상과 mg 값, 기준 및 복귀 구간의 C-rate와 포함 사이클을 시험 계획에서 따로 읽는다. 기준과 복귀 구간에 동일 C-rate를 지정하고, 각 구간에 지정된 완료 사이클의 평균 방전 용량으로 복귀율을 계산한다. 일부 사이클을 빼야 하면 프로토콜 근거를 남긴다.

`scripts/audit_cycle_rate.py`를 Python 3.10 이상으로 실행한다. 입력 계약과 검증 사례는 [입력 예제](references/sample.json)에 있다.

```sh
python /path/to/audit_cycle_rate.py /path/to/comparison.json
```

`protocol`과 `source`에는 독립 확인한 근거를, `reported`에는 실제 보고 값과 그 계산에 사용한 사이클·C-rate·질량을 넣는다. `passed`는 지정한 비교 범위가 일치한 경우다. `mismatch`는 계산·선택·범위 차이가 있는 경우이고, `invalid_input`은 필요한 원자료를 확인할 수 없거나 입력 계약이 맞지 않는 경우다. 장비 원본 파싱, 스텝 방향 매핑의 정확성, 물리 해석은 각각 별도 근거를 확인한다.
