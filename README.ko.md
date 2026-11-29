![Ravifold 종이 접기 이미지](docs/ravifold-cover.webp)

# Ravifold Research Audit Skills · 라피폴드

[English](README.md) · [v0.2.0 다운로드](https://github.com/shinkim99/ravifold-research-skills/releases/tag/v0.2.0) · [라피폴드 도구 모음](https://github.com/shinkim99/ravifold-workflow-skills/blob/main/README.ko.md)

**라피폴드(Ravifold) 제작** · Codex + Claude Code

배터리 율특성 보고서와 CNT 전도도 측정값을 독립 검수하는 Python 기반 Agent Skill입니다. 각 ZIP에 실행 절차, 검수기, 바로 실행할 수 있는 합성 예제가 들어 있습니다.

| 스킬 | 확인하는 항목 | 다운로드 |
| --- | --- | --- |
| [사이클·율특성 검수](skills/cycle-rate-audit/SKILL.md) | 마지막 완료 사이클, 방전 방향, 활물질 질량, 기준 C-rate와 복귀율 | [ZIP](https://github.com/shinkim99/ravifold-research-skills/releases/latest/download/cycle-rate-audit.zip) |
| [CNT 퍼콜레이션 검수](skills/cnt-percolation-audit/SKILL.md) | 측정 방향, 농도 분모, 독립 시편 수, 기준 전도도에 도달하는 농도 구간 | [ZIP](https://github.com/shinkim99/ravifold-research-skills/releases/latest/download/cnt-percolation-audit.zip) |

## 설치와 실행

압축을 풀고 `SKILL.md`가 들어 있는 폴더를 Codex의 `~/.agents/skills/` 또는 Claude Code의 `~/.claude/skills/`에 옮깁니다. Python 3.10 이상이 필요합니다. Codex의 `$cycle-rate-audit`·`$cnt-percolation-audit`, 또는 Claude Code의 같은 이름 슬래시 명령으로 호출합니다.

각 스킬 폴더에서 해당 예제를 실행할 수 있습니다.

```bash
python scripts/audit_cycle_rate.py references/sample.json
python scripts/audit_percolation.py references/sample.json
```

### 방전량(mAh)에서 복귀율 구하기

같은 셀에서 기준과 복귀 구간의 평균 방전량을 나누면 활물질 질량이 약분됩니다. 개별 질량이나 대조할 보고값이 없을 때 다음 명령으로 원자료 복귀율을 계산하세요.

```sh
python scripts/audit_cycle_rate.py references/sample.json --calculate-recovery
```

결과에는 각 구간의 평균 mAh와 사이클 번호가 함께 나옵니다. Cambridge 전전지 3615는 0.5C 복귀율이 98.34235%, 반전지 2365는 99.65738%였습니다. 방향과 구간을 동일하게 매핑한 뒤 cellpy-core 0.2.6 사이클 요약에서 구한 비율과의 차이는 0.0000000001%p 이내였습니다. 두 값은 원자료에서 재계산한 결과이며, 대조할 독립 보고값은 미확인입니다. [Cambridge](https://doi.org/10.17863/CAM.95738) · [cellpy-core](https://github.com/cellpy/cellpy-core)

## 검증 근거

- 공개 장비 원본에서 Cambridge의 동일 C-rate 복귀율 두 건을 재현했습니다. Warwick DD001 원본 방전값은 성적표와 대조했습니다. 각 사례의 전체 검수 입력에는 개별 질량이나 동률 복귀 구간이 빠져 있었습니다. [Cambridge 데이터](https://doi.org/10.17863/CAM.95738) · [Warwick 데이터](https://doi.org/10.17632/wwhm2frfmy.1)
- PC/MWCNT 공개 자료에서는 방향별 개별 저항 읽기값을 확인했습니다. 독립 시편 ID와 두께 방향의 기준 이상 데이터가 없어 검수기는 미확정으로 반환했습니다. [공개 저항 원본](https://doi.org/10.5281/zenodo.13309199)

배터리 검수에는 방향이 확인된 정규화 입력을 사용합니다. CNT 검수는 지정 전도도에서 관측 농도 구간을 구합니다. 퍼콜레이션 모형의 임계 농도 추정은 별도 작업입니다.

저장소 루트에서 `python -m unittest discover -s tests`로 회귀 검사를 실행합니다. [릴리스와 ZIP 체크섬](https://github.com/shinkim99/ravifold-research-skills/releases/latest) · [MIT 라이선스](LICENSE).
