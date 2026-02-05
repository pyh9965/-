"""
네이버 블로그 자동 업로드 프로그램 테스트
"""
import json
import os
import sys
import tempfile
from unittest.mock import Mock, patch, MagicMock

# 테스트 결과
test_results = []


def test_passed(name):
    test_results.append((name, True, ""))
    print(f"  [PASS] {name}")


def test_failed(name, error):
    test_results.append((name, False, str(error)))
    print(f"  [FAIL] {name}: {error}")


def run_tests():
    print("\n" + "=" * 50)
    print("  네이버 블로그 자동 업로드 프로그램 테스트")
    print("=" * 50 + "\n")

    # 1. 모듈 임포트 테스트
    print("[1] 모듈 임포트 테스트")
    try:
        from config import Config
        from naver_login import NaverLogin
        from blog_uploader import NaverBlogUploader, create_post, BlogPost
        test_passed("모듈 임포트")
    except Exception as e:
        test_failed("모듈 임포트", e)
        return

    # 2. Config 클래스 테스트
    print("\n[2] Config 클래스 테스트")
    try:
        assert Config.NAVER_LOGIN_URL == "https://nid.naver.com/nidlogin.login"
        assert Config.IMPLICIT_WAIT == 10
        assert Config.MAX_RETRIES == 3
        test_passed("Config 기본값")
    except Exception as e:
        test_failed("Config 기본값", e)

    # 3. BlogPost 생성 테스트
    print("\n[3] BlogPost 데이터 클래스 테스트")
    try:
        post = BlogPost(
            title="테스트 제목",
            content="테스트 내용",
            category="카테고리",
            tags=["태그1", "태그2"],
            images=["/path/to/image.jpg"],
            is_public=True,
        )
        assert post.title == "테스트 제목"
        assert post.content == "테스트 내용"
        assert post.category == "카테고리"
        assert len(post.tags) == 2
        assert post.is_public is True
        test_passed("BlogPost 생성")
    except Exception as e:
        test_failed("BlogPost 생성", e)

    # 4. create_post 헬퍼 함수 테스트
    print("\n[4] create_post 헬퍼 함수 테스트")
    try:
        post = create_post(
            title="헬퍼 테스트",
            content="내용",
            tags=["태그"],
        )
        assert post.title == "헬퍼 테스트"
        assert post.tags == ["태그"]
        assert post.images == []  # 기본값
        assert post.is_public is True  # 기본값
        test_passed("create_post 함수")
    except Exception as e:
        test_failed("create_post 함수", e)

    # 5. JSON 파일 파싱 테스트
    print("\n[5] JSON 파일 파싱 테스트")
    try:
        with open("sample_post.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        assert "title" in data
        assert "content" in data
        test_passed("단일 포스트 JSON 파싱")
    except Exception as e:
        test_failed("단일 포스트 JSON 파싱", e)

    try:
        with open("sample_posts_batch.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        assert isinstance(data, list)
        assert len(data) == 3
        test_passed("일괄 포스트 JSON 파싱")
    except Exception as e:
        test_failed("일괄 포스트 JSON 파싱", e)

    # 6. NaverLogin 클래스 테스트 (Mock)
    print("\n[6] NaverLogin 클래스 테스트")
    try:
        login = NaverLogin()
        assert login.driver is None
        assert login.wait is None
        test_passed("NaverLogin 초기화")
    except Exception as e:
        test_failed("NaverLogin 초기화", e)

    # 7. NaverBlogUploader 클래스 테스트
    print("\n[7] NaverBlogUploader 클래스 테스트")
    try:
        uploader = NaverBlogUploader()
        assert uploader.driver is None
        assert uploader.blog_id is None
        test_passed("NaverBlogUploader 초기화")
    except Exception as e:
        test_failed("NaverBlogUploader 초기화", e)

    # 8. main.py 함수 테스트
    print("\n[8] main.py 함수 테스트")
    try:
        from main import upload_from_file, upload_from_markdown

        # 임시 JSON 파일 테스트
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump({"title": "임시", "content": "내용"}, f)
            temp_json = f.name

        # JSON 파일 읽기 테스트 (실제 업로드는 Mock 필요)
        assert os.path.exists(temp_json)
        os.unlink(temp_json)
        test_passed("main.py 함수 임포트")
    except Exception as e:
        test_failed("main.py 함수 임포트", e)

    # 9. 환경 변수 테스트
    print("\n[9] 환경 변수 처리 테스트")
    try:
        os.environ["TEST_NAVER_ID"] = "test_id"
        os.environ["TEST_NAVER_PW"] = "test_pw"

        # dotenv 로드 테스트
        from dotenv import load_dotenv
        load_dotenv()
        test_passed("환경 변수 처리")

        del os.environ["TEST_NAVER_ID"]
        del os.environ["TEST_NAVER_PW"]
    except Exception as e:
        test_failed("환경 변수 처리", e)

    # 결과 요약
    print("\n" + "=" * 50)
    passed = sum(1 for _, result, _ in test_results if result)
    failed = sum(1 for _, result, _ in test_results if not result)
    print(f"  테스트 결과: {passed} 통과, {failed} 실패")
    print("=" * 50)

    if failed > 0:
        print("\n실패한 테스트:")
        for name, result, error in test_results:
            if not result:
                print(f"  - {name}: {error}")

    return failed == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
