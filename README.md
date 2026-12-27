# 라이프토픽 (lifetopicblog)

생활·경제·문화 알짜 정보 매거진 **라이프토픽**의 정적 사이트 본체입니다.
난방비·세탁·보관·건강·연말정산처럼 매일 쓰는 생활 정보를 정리해 발행합니다.

- 사이트: https://lifetopicblog.com/ (`CNAME` 파일로 연결)
- 형태: 빌드 도구 없이 HTML 파일을 그대로 서빙하는 정적 사이트 (`.nojekyll` 있음)

## 구조

```
index.html          메인 페이지
404.html            오류 페이지
posts/              글 목록 페이지
2026/               연도별 글 폴더
category/ tag/      카테고리·태그별 목록
author/             작성자 페이지
about/ contact/     소개·연락처 (라이프토픽-소개/ 연락처/ 한글 폴더도 함께 있음)
privacy-policy/     개인정보처리방침 (개인정보처리방침/ 한글 폴더도 함께 있음)
hubs/               주제 허브 모음 (정부지원금·세금·건강·주거·차량 등)
tools/              웹 도구 모음 (계산기·압축·QR 등, tools/README.md 참고)
assets/             CSS·이미지 등 정적 자산
feed.xml feed/      RSS 피드
sitemap.xml         사이트맵
robots.txt ads.txt  크롤러·광고 설정
```

## 배포

- 이 저장소의 파일이 곧 사이트 파일입니다. 루트 `index.html`이 메인입니다.
- GitHub Pages가 켜진 저장소입니다(저장소 메타데이터 `has_pages=true`, 2026-12-27 확인). `CNAME`으로 lifetopicblog.com 도메인이 연결돼 있습니다. Pages 배포 소스 브랜치·폴더 설정값은 [미확인]입니다.
- 글 발행 절차·원고 작성 도구는 [미확인]입니다.

## 주의

- `feed.xml`과 `sitemap.xml`은 생성물로 보입니다. 직접 고치기 전에 생성 방식을 먼저 확인하세요. [미확인]
