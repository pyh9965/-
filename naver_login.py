"""
네이버 로그인 모듈
"""
import time
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NaverLogin:
    """네이버 로그인 클래스"""

    def __init__(self):
        self.driver = None
        self.wait = None

    def init_driver(self):
        """웹드라이버 초기화"""
        chrome_options = Options()

        if Config.HEADLESS:
            chrome_options.add_argument("--headless=new")

        # 기본 옵션 설정
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--start-maximized")

        # 자동화 탐지 우회 설정
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        # User-Agent 설정
        chrome_options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)

        # 자동화 탐지 우회를 위한 추가 설정
        self.driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                })
                """
            },
        )

        self.driver.implicitly_wait(Config.IMPLICIT_WAIT)
        self.driver.set_page_load_timeout(Config.PAGE_LOAD_TIMEOUT)
        self.wait = WebDriverWait(self.driver, Config.ELEMENT_WAIT_TIMEOUT)

        logger.info("웹드라이버 초기화 완료")
        return self.driver

    def login(self, naver_id: str = None, naver_pw: str = None) -> bool:
        """
        네이버 로그인 수행

        Args:
            naver_id: 네이버 아이디 (기본값: Config에서 가져옴)
            naver_pw: 네이버 비밀번호 (기본값: Config에서 가져옴)

        Returns:
            bool: 로그인 성공 여부
        """
        naver_id = naver_id or Config.NAVER_ID
        naver_pw = naver_pw or Config.NAVER_PW

        if not naver_id or not naver_pw:
            logger.error("네이버 ID 또는 비밀번호가 설정되지 않았습니다.")
            return False

        if not self.driver:
            self.init_driver()

        try:
            logger.info("네이버 로그인 페이지로 이동 중...")
            self.driver.get(Config.NAVER_LOGIN_URL)
            time.sleep(2)

            # ID 입력
            logger.info("아이디 입력 중...")
            id_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "id"))
            )

            # JavaScript를 사용하여 입력 (자동화 탐지 우회)
            self.driver.execute_script(
                f"arguments[0].value = '{naver_id}'", id_input
            )
            time.sleep(0.5)

            # 비밀번호 입력
            logger.info("비밀번호 입력 중...")
            pw_input = self.driver.find_element(By.ID, "pw")
            self.driver.execute_script(
                f"arguments[0].value = '{naver_pw}'", pw_input
            )
            time.sleep(0.5)

            # 로그인 버튼 클릭
            logger.info("로그인 버튼 클릭 중...")
            login_btn = self.driver.find_element(By.ID, "log.login")
            login_btn.click()
            time.sleep(3)

            # 로그인 성공 확인
            if self._check_login_success():
                logger.info("로그인 성공!")
                return True
            else:
                # 캡차나 추가 인증이 필요한 경우
                if self._check_captcha():
                    logger.warning("캡차 인증이 필요합니다. 수동으로 해결해 주세요.")
                    self._wait_for_manual_captcha()
                    return self._check_login_success()

                logger.error("로그인 실패")
                return False

        except TimeoutException:
            logger.error("로그인 시간 초과")
            return False
        except Exception as e:
            logger.error(f"로그인 중 오류 발생: {str(e)}")
            return False

    def _check_login_success(self) -> bool:
        """로그인 성공 여부 확인"""
        try:
            # 로그인 후 메인 페이지나 블로그 페이지에서 확인
            current_url = self.driver.current_url

            # 로그인 페이지에 여전히 있으면 실패
            if "nidlogin" in current_url:
                return False

            # 네이버 메인이나 다른 페이지로 이동했으면 성공
            return True

        except Exception:
            return False

    def _check_captcha(self) -> bool:
        """캡차 존재 여부 확인"""
        try:
            # 캡차 관련 요소 확인
            captcha_elements = self.driver.find_elements(
                By.CSS_SELECTOR, "#captcha, .captcha, [class*='captcha']"
            )
            return len(captcha_elements) > 0
        except Exception:
            return False

    def _wait_for_manual_captcha(self, timeout: int = 120):
        """수동 캡차 해결 대기"""
        logger.info(f"캡차 해결을 위해 최대 {timeout}초 대기합니다...")
        start_time = time.time()

        while time.time() - start_time < timeout:
            if self._check_login_success():
                return True
            time.sleep(2)

        return False

    def get_driver(self):
        """웹드라이버 인스턴스 반환"""
        return self.driver

    def close(self):
        """웹드라이버 종료"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            logger.info("웹드라이버 종료")
