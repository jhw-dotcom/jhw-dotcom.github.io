# 한 봉지 다 먹으면? (bongcal.com)

식약처 공공데이터로 간식·다이어트 식품의 칼로리와 탄수화물·단백질·지방을 비교하는 사이트.

- `scripts/fetch.py`: 공공데이터 API에서 전체 데이터 받기 → `data/foods.json`
- `scripts/build.py`: `data/foods.json` → `site/` (정적 페이지 생성)
- `.github/workflows/update.yml`: 매달 3일 자동 실행 + 배포 (Actions 탭에서 수동 실행도 가능)

## 설정 (GitHub 저장소 Settings)
- Secrets: `DATA_GO_KR_KEY` = 공공데이터포털 인증키 (절대 파일에 적지 말 것)
- Variables: `BASE_URL` (사이트 주소, 현재 https://bongcal.com), `COUPANG` (쿠팡 파트너스 가입 후 `1`), `CONTACT_EMAIL` (오류 신고 메일)
- Pages: Source를 "GitHub Actions"로

데이터 출처: 식품의약품안전처, 「전국통합식품영양성분정보(가공식품) 표준데이터」, 공공데이터포털 (CC BY)
