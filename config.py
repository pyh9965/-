"""
네이버 블로그 자동 업로드 설정 파일
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """설정 클래스"""

    # 네이버 계정 정보
    NAVER_ID = os.getenv("NAVER_ID", "")
    NAVER_PW = os.getenv("NAVER_PW", "")

    # 브라우저 설정
    HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"

    # URL 설정
    NAVER_LOGIN_URL = "https://nid.naver.com/nidlogin.login"
    NAVER_BLOG_WRITE_URL = "https://blog.naver.com/{blog_id}/postwrite"
    NAVER_BLOG_HOME_URL = "https://blog.naver.com/{blog_id}"

    # 대기 시간 설정 (초)
    IMPLICIT_WAIT = 10
    PAGE_LOAD_TIMEOUT = 30
    ELEMENT_WAIT_TIMEOUT = 20

    # 재시도 설정
    MAX_RETRIES = 3
    RETRY_DELAY = 2

    @classmethod
    def validate(cls):
        """설정 유효성 검사"""
        if not cls.NAVER_ID:
            raise ValueError("NAVER_ID가 설정되지 않았습니다. .env 파일을 확인하세요.")
        if not cls.NAVER_PW:
            raise ValueError("NAVER_PW가 설정되지 않았습니다. .env 파일을 확인하세요.")
        return True
