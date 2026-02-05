# 네이버 블로그 자동 업로드 프로그램

Selenium을 사용하여 네이버 블로그에 포스트를 자동으로 업로드하는 프로그램입니다.

## 기능

- 네이버 자동 로그인
- 블로그 포스트 자동 업로드
- 이미지 첨부
- 카테고리 설정
- 태그 추가
- 공개/비공개 설정
- JSON 파일에서 포스트 정보 읽기
- 마크다운 파일 업로드
- 여러 포스트 일괄 업로드
- 대화형 모드

## 설치

### 1. 필수 요구 사항

- Python 3.8 이상
- Chrome 브라우저

### 2. 패키지 설치

```bash
pip install -r requirements.txt
```

### 3. 환경 설정

`.env.example` 파일을 복사하여 `.env` 파일을 만들고 네이버 계정 정보를 입력합니다.

```bash
cp .env.example .env
```

`.env` 파일 내용:
```
NAVER_ID=your_naver_id
NAVER_PW=your_naver_password
HEADLESS=false
```

## 사용 방법

### 대화형 모드 (기본)

```bash
python main.py
```

프롬프트에 따라 제목, 내용, 카테고리, 태그 등을 입력합니다.

### 명령줄에서 직접 업로드

```bash
python main.py --title "포스트 제목" --content "포스트 내용입니다."
```

추가 옵션:
```bash
python main.py \
    --title "제목" \
    --content "내용" \
    --category "일상" \
    --tags 태그1 태그2 태그3 \
    --images ./image1.jpg ./image2.png \
    --private  # 비공개 설정
```

### JSON 파일에서 업로드

```bash
python main.py --file post.json
```

`post.json` 형식:
```json
{
    "title": "포스트 제목",
    "content": "포스트 내용입니다.\n줄바꿈도 가능합니다.",
    "category": "카테고리명",
    "tags": ["태그1", "태그2"],
    "images": ["./images/photo1.jpg"],
    "is_public": true
}
```

### 마크다운 파일 업로드

```bash
python main.py --markdown article.md
```

마크다운 파일의 첫 줄이 `# 제목` 형식이면 자동으로 제목으로 사용됩니다.

### 일괄 업로드

```bash
python main.py --batch posts.json
```

`posts.json` 형식:
```json
[
    {
        "title": "첫 번째 포스트",
        "content": "내용1",
        "tags": ["태그1"]
    },
    {
        "title": "두 번째 포스트",
        "content": "내용2",
        "tags": ["태그2"]
    }
]
```

## 명령줄 옵션

| 옵션 | 단축 | 설명 |
|------|------|------|
| `--title` | `-t` | 포스트 제목 |
| `--content` | `-c` | 포스트 내용 |
| `--category` | | 카테고리 이름 |
| `--tags` | | 태그 목록 (공백으로 구분) |
| `--images` | | 이미지 파일 경로 목록 |
| `--private` | | 비공개로 설정 |
| `--file` | `-f` | JSON 파일에서 포스트 정보 읽기 |
| `--markdown` | `-m` | 마크다운 파일에서 내용 읽기 |
| `--batch` | `-b` | 여러 포스트 일괄 업로드 |
| `--interactive` | `-i` | 대화형 모드 실행 |

## Python 코드에서 사용

```python
from blog_uploader import NaverBlogUploader, create_post

# 업로더 초기화
uploader = NaverBlogUploader()
uploader.init()  # .env에서 계정 정보 로드

# 포스트 생성
post = create_post(
    title="테스트 포스트",
    content="포스트 내용입니다.",
    category="일상",
    tags=["태그1", "태그2"],
    images=["./photo.jpg"],
    is_public=True
)

# 업로드
success = uploader.upload_post(post)

# 종료
uploader.close()
```

## 주의사항

1. **캡차 인증**: 네이버는 자동화 탐지 시 캡차를 요청할 수 있습니다. 이 경우 수동으로 캡차를 해결해야 합니다.

2. **2단계 인증**: 2단계 인증이 활성화된 계정은 추가 인증이 필요할 수 있습니다.

3. **API 제한**: 짧은 시간 내에 많은 요청을 보내면 일시적으로 차단될 수 있습니다.

4. **책임**: 이 프로그램의 사용으로 인한 계정 제한이나 기타 문제에 대해 개발자는 책임지지 않습니다.

5. **개인정보**: `.env` 파일에 저장된 계정 정보를 안전하게 관리하세요.

## 문제 해결

### 로그인 실패
- `.env` 파일의 계정 정보가 정확한지 확인
- 캡차나 2단계 인증 여부 확인
- `HEADLESS=false`로 설정하여 브라우저 동작 확인

### 요소를 찾을 수 없음
- 네이버 블로그 에디터 UI가 변경되었을 수 있습니다
- `screenshots` 폴더의 스크린샷 확인

### Chrome 드라이버 오류
- Chrome 브라우저가 최신 버전인지 확인
- `webdriver-manager`가 자동으로 드라이버를 관리합니다

## 파일 구조

```
├── main.py              # 메인 실행 스크립트
├── config.py            # 설정 파일
├── naver_login.py       # 네이버 로그인 모듈
├── blog_uploader.py     # 블로그 업로드 모듈
├── requirements.txt     # 의존성 패키지
├── .env.example         # 환경 변수 예시
├── .gitignore           # Git 제외 파일
├── sample_post.json     # 샘플 포스트 JSON
└── sample_posts_batch.json  # 일괄 업로드 샘플
```

## 라이선스

MIT License
