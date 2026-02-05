"""
네이버 블로그 포스트 업로드 모듈
"""
import os
import time
import logging
from typing import List, Optional
from dataclasses import dataclass, field
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
)
from selenium.webdriver.common.action_chains import ActionChains

from config import Config
from naver_login import NaverLogin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class BlogPost:
    """블로그 포스트 데이터 클래스"""

    title: str
    content: str
    category: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    is_public: bool = True
    allow_comment: bool = True
    allow_sympathy: bool = True  # 공감 허용


class NaverBlogUploader:
    """네이버 블로그 업로더 클래스"""

    def __init__(self, naver_login: NaverLogin = None):
        self.naver_login = naver_login or NaverLogin()
        self.driver = None
        self.wait = None
        self.blog_id = None

    def init(self, naver_id: str = None, naver_pw: str = None) -> bool:
        """
        업로더 초기화 및 로그인

        Args:
            naver_id: 네이버 아이디
            naver_pw: 네이버 비밀번호

        Returns:
            bool: 초기화 성공 여부
        """
        # 로그인 수행
        if not self.naver_login.login(naver_id, naver_pw):
            return False

        self.driver = self.naver_login.get_driver()
        self.wait = WebDriverWait(self.driver, Config.ELEMENT_WAIT_TIMEOUT)
        self.blog_id = naver_id or Config.NAVER_ID

        return True

    def upload_post(self, post: BlogPost) -> bool:
        """
        블로그 포스트 업로드

        Args:
            post: BlogPost 객체

        Returns:
            bool: 업로드 성공 여부
        """
        try:
            # 글쓰기 페이지로 이동
            if not self._navigate_to_write_page():
                return False

            time.sleep(2)

            # 제목 입력
            if not self._enter_title(post.title):
                return False

            # 본문 입력
            if not self._enter_content(post.content):
                return False

            # 이미지 업로드
            if post.images:
                for image_path in post.images:
                    self._upload_image(image_path)

            # 카테고리 설정
            if post.category:
                self._select_category(post.category)

            # 태그 입력
            if post.tags:
                self._enter_tags(post.tags)

            # 공개 설정
            self._set_visibility(post.is_public)

            # 발행
            if not self._publish_post():
                return False

            logger.info("포스트 업로드 완료!")
            return True

        except Exception as e:
            logger.error(f"포스트 업로드 중 오류 발생: {str(e)}")
            self._save_screenshot("error_upload")
            return False

    def _navigate_to_write_page(self) -> bool:
        """글쓰기 페이지로 이동"""
        try:
            write_url = f"https://blog.naver.com/{self.blog_id}/postwrite"
            logger.info(f"글쓰기 페이지로 이동: {write_url}")
            self.driver.get(write_url)
            time.sleep(3)

            # 에디터가 로드될 때까지 대기
            self.wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "iframe#mainFrame, .se-content, #post-editor")
                )
            )
            return True

        except TimeoutException:
            logger.error("글쓰기 페이지 로드 실패")
            return False

    def _switch_to_editor_frame(self) -> bool:
        """에디터 iframe으로 전환"""
        try:
            # 메인 프레임 전환
            self.driver.switch_to.default_content()

            # mainFrame이 있는 경우
            try:
                main_frame = self.wait.until(
                    EC.presence_of_element_located((By.ID, "mainFrame"))
                )
                self.driver.switch_to.frame(main_frame)
                logger.info("mainFrame으로 전환 완료")
            except TimeoutException:
                logger.info("mainFrame 없음, 기본 컨텍스트 사용")

            return True

        except Exception as e:
            logger.error(f"프레임 전환 실패: {str(e)}")
            return False

    def _enter_title(self, title: str) -> bool:
        """제목 입력"""
        try:
            self._switch_to_editor_frame()
            logger.info(f"제목 입력: {title}")

            # 다양한 제목 입력 필드 셀렉터 시도
            title_selectors = [
                ".se-title-text",
                "textarea.se-title-text",
                "#title",
                "input[name='title']",
                ".title textarea",
                "[placeholder*='제목']",
            ]

            title_input = None
            for selector in title_selectors:
                try:
                    title_input = self.wait.until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                    )
                    break
                except TimeoutException:
                    continue

            if not title_input:
                # 스마트 에디터 3.0의 경우
                try:
                    title_input = self.driver.find_element(
                        By.CSS_SELECTOR, ".se-component.se-documentTitle .se-text-paragraph"
                    )
                except NoSuchElementException:
                    logger.error("제목 입력 필드를 찾을 수 없습니다.")
                    return False

            title_input.click()
            time.sleep(0.5)
            title_input.clear()
            title_input.send_keys(title)
            time.sleep(0.5)

            return True

        except Exception as e:
            logger.error(f"제목 입력 실패: {str(e)}")
            return False

    def _enter_content(self, content: str) -> bool:
        """본문 입력"""
        try:
            logger.info("본문 입력 중...")

            # 본문 입력 필드 셀렉터
            content_selectors = [
                ".se-content .se-component.se-text .se-text-paragraph",
                ".se-main-container .se-component.se-text",
                "#content",
                "textarea[name='content']",
                ".content textarea",
                "[contenteditable='true']",
            ]

            content_input = None
            for selector in content_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        if elem.is_displayed():
                            content_input = elem
                            break
                    if content_input:
                        break
                except Exception:
                    continue

            if not content_input:
                # 스마트 에디터의 본문 영역 클릭
                try:
                    body_area = self.driver.find_element(
                        By.CSS_SELECTOR, ".se-main-container"
                    )
                    body_area.click()
                    time.sleep(0.5)

                    # 활성화된 텍스트 입력 영역 찾기
                    content_input = self.driver.find_element(
                        By.CSS_SELECTOR, ".se-text-paragraph.se-is-selected, .se-text-paragraph"
                    )
                except NoSuchElementException:
                    logger.error("본문 입력 필드를 찾을 수 없습니다.")
                    return False

            content_input.click()
            time.sleep(0.3)

            # 내용을 줄 단위로 입력
            lines = content.split("\n")
            for i, line in enumerate(lines):
                if line:
                    content_input.send_keys(line)
                if i < len(lines) - 1:
                    content_input.send_keys(Keys.ENTER)
                    time.sleep(0.1)

            time.sleep(0.5)
            return True

        except Exception as e:
            logger.error(f"본문 입력 실패: {str(e)}")
            return False

    def _upload_image(self, image_path: str) -> bool:
        """이미지 업로드"""
        try:
            if not os.path.exists(image_path):
                logger.error(f"이미지 파일이 존재하지 않습니다: {image_path}")
                return False

            abs_path = os.path.abspath(image_path)
            logger.info(f"이미지 업로드: {abs_path}")

            # 이미지 버튼 클릭
            image_btn_selectors = [
                "button.se-image-toolbar-button",
                "[data-name='image']",
                ".se-toolbar-item-image",
                "button[title*='사진']",
                "button[title*='이미지']",
            ]

            image_btn = None
            for selector in image_btn_selectors:
                try:
                    image_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if image_btn.is_displayed():
                        break
                except NoSuchElementException:
                    continue

            if image_btn:
                image_btn.click()
                time.sleep(1)

            # 파일 입력 필드 찾기
            file_input = self.wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "input[type='file']")
                )
            )
            file_input.send_keys(abs_path)
            time.sleep(3)  # 업로드 대기

            logger.info("이미지 업로드 완료")
            return True

        except Exception as e:
            logger.error(f"이미지 업로드 실패: {str(e)}")
            return False

    def _select_category(self, category_name: str) -> bool:
        """카테고리 선택"""
        try:
            logger.info(f"카테고리 선택: {category_name}")

            # 카테고리 드롭다운 열기
            category_btn_selectors = [
                ".se-category-button",
                "[data-name='category']",
                ".category-btn",
                "button[title*='카테고리']",
            ]

            for selector in category_btn_selectors:
                try:
                    category_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if category_btn.is_displayed():
                        category_btn.click()
                        time.sleep(1)
                        break
                except NoSuchElementException:
                    continue

            # 카테고리 목록에서 선택
            category_items = self.driver.find_elements(
                By.CSS_SELECTOR, ".se-category-item, .category-item, [role='option']"
            )

            for item in category_items:
                if category_name in item.text:
                    item.click()
                    logger.info(f"카테고리 '{category_name}' 선택 완료")
                    time.sleep(0.5)
                    return True

            logger.warning(f"카테고리 '{category_name}'를 찾을 수 없습니다.")
            return False

        except Exception as e:
            logger.error(f"카테고리 선택 실패: {str(e)}")
            return False

    def _enter_tags(self, tags: List[str]) -> bool:
        """태그 입력"""
        try:
            logger.info(f"태그 입력: {tags}")

            # 태그 입력 필드 찾기
            tag_input_selectors = [
                ".se-tag-input input",
                "input[placeholder*='태그']",
                ".tag-input",
                "#tag",
            ]

            tag_input = None
            for selector in tag_input_selectors:
                try:
                    tag_input = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if tag_input.is_displayed():
                        break
                except NoSuchElementException:
                    continue

            if not tag_input:
                logger.warning("태그 입력 필드를 찾을 수 없습니다.")
                return False

            for tag in tags:
                tag_input.click()
                tag_input.send_keys(tag)
                tag_input.send_keys(Keys.ENTER)
                time.sleep(0.3)

            logger.info("태그 입력 완료")
            return True

        except Exception as e:
            logger.error(f"태그 입력 실패: {str(e)}")
            return False

    def _set_visibility(self, is_public: bool) -> bool:
        """공개 설정"""
        try:
            logger.info(f"공개 설정: {'전체 공개' if is_public else '비공개'}")

            # 설정 버튼 또는 공개 설정 영역 찾기
            visibility_selectors = [
                ".se-publish-setting",
                "[data-name='visibility']",
                ".publish-option",
            ]

            for selector in visibility_selectors:
                try:
                    visibility_area = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if visibility_area.is_displayed():
                        visibility_area.click()
                        time.sleep(0.5)
                        break
                except NoSuchElementException:
                    continue

            # 공개/비공개 옵션 선택
            if is_public:
                option_text = "전체 공개"
            else:
                option_text = "비공개"

            options = self.driver.find_elements(
                By.CSS_SELECTOR, ".se-publish-option, .publish-option-item, [role='radio']"
            )

            for option in options:
                if option_text in option.text:
                    option.click()
                    time.sleep(0.3)
                    return True

            return True  # 기본 설정 사용

        except Exception as e:
            logger.error(f"공개 설정 실패: {str(e)}")
            return True  # 계속 진행

    def _publish_post(self) -> bool:
        """포스트 발행"""
        try:
            logger.info("포스트 발행 중...")

            # 발행 버튼 찾기
            publish_btn_selectors = [
                ".se-publish-btn",
                "button.publish",
                "[data-name='publish']",
                "button[title*='발행']",
                "#publish-btn",
                ".btn_submit",
                "button.btn_ok",
            ]

            publish_btn = None
            for selector in publish_btn_selectors:
                try:
                    publish_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if publish_btn.is_displayed() and publish_btn.is_enabled():
                        break
                    publish_btn = None
                except NoSuchElementException:
                    continue

            if not publish_btn:
                # 텍스트로 버튼 찾기
                buttons = self.driver.find_elements(By.TAG_NAME, "button")
                for btn in buttons:
                    if "발행" in btn.text or "등록" in btn.text or "완료" in btn.text:
                        publish_btn = btn
                        break

            if publish_btn:
                publish_btn.click()
                time.sleep(3)

                # 발행 확인 팝업 처리
                try:
                    confirm_btn = self.driver.find_element(
                        By.CSS_SELECTOR, ".se-popup-button-confirm, .btn_confirm, button.confirm"
                    )
                    confirm_btn.click()
                    time.sleep(2)
                except NoSuchElementException:
                    pass

                logger.info("포스트 발행 완료!")
                return True
            else:
                logger.error("발행 버튼을 찾을 수 없습니다.")
                return False

        except Exception as e:
            logger.error(f"포스트 발행 실패: {str(e)}")
            return False

    def _save_screenshot(self, name: str):
        """스크린샷 저장"""
        try:
            screenshot_dir = "screenshots"
            os.makedirs(screenshot_dir, exist_ok=True)
            filepath = os.path.join(screenshot_dir, f"{name}_{int(time.time())}.png")
            self.driver.save_screenshot(filepath)
            logger.info(f"스크린샷 저장: {filepath}")
        except Exception as e:
            logger.error(f"스크린샷 저장 실패: {str(e)}")

    def close(self):
        """업로더 종료"""
        if self.naver_login:
            self.naver_login.close()


def create_post(
    title: str,
    content: str,
    category: str = None,
    tags: List[str] = None,
    images: List[str] = None,
    is_public: bool = True,
) -> BlogPost:
    """
    BlogPost 객체 생성 헬퍼 함수

    Args:
        title: 포스트 제목
        content: 포스트 내용
        category: 카테고리 이름
        tags: 태그 리스트
        images: 이미지 파일 경로 리스트
        is_public: 공개 여부

    Returns:
        BlogPost 객체
    """
    return BlogPost(
        title=title,
        content=content,
        category=category,
        tags=tags or [],
        images=images or [],
        is_public=is_public,
    )
