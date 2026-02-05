#!/usr/bin/env python3
"""
네이버 블로그 자동 업로드 프로그램
메인 실행 스크립트
"""
import argparse
import sys
import json
import logging
from pathlib import Path

from config import Config
from blog_uploader import NaverBlogUploader, create_post, BlogPost

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def upload_single_post(
    title: str,
    content: str,
    category: str = None,
    tags: list = None,
    images: list = None,
    is_public: bool = True,
) -> bool:
    """
    단일 포스트 업로드

    Args:
        title: 포스트 제목
        content: 포스트 내용
        category: 카테고리
        tags: 태그 리스트
        images: 이미지 경로 리스트
        is_public: 공개 여부

    Returns:
        bool: 업로드 성공 여부
    """
    uploader = NaverBlogUploader()

    try:
        # 설정 검증
        Config.validate()

        # 초기화 및 로그인
        if not uploader.init():
            logger.error("업로더 초기화 실패")
            return False

        # 포스트 생성
        post = create_post(
            title=title,
            content=content,
            category=category,
            tags=tags or [],
            images=images or [],
            is_public=is_public,
        )

        # 업로드
        result = uploader.upload_post(post)
        return result

    except Exception as e:
        logger.error(f"업로드 중 오류 발생: {str(e)}")
        return False

    finally:
        uploader.close()


def upload_from_file(file_path: str) -> bool:
    """
    파일에서 포스트 정보를 읽어 업로드

    Args:
        file_path: JSON 파일 경로

    Returns:
        bool: 업로드 성공 여부
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return upload_single_post(
            title=data.get("title", ""),
            content=data.get("content", ""),
            category=data.get("category"),
            tags=data.get("tags", []),
            images=data.get("images", []),
            is_public=data.get("is_public", True),
        )

    except FileNotFoundError:
        logger.error(f"파일을 찾을 수 없습니다: {file_path}")
        return False
    except json.JSONDecodeError:
        logger.error(f"JSON 파일 파싱 오류: {file_path}")
        return False


def upload_from_markdown(md_path: str, title: str = None) -> bool:
    """
    마크다운 파일에서 내용을 읽어 업로드

    Args:
        md_path: 마크다운 파일 경로
        title: 포스트 제목 (지정하지 않으면 파일명 사용)

    Returns:
        bool: 업로드 성공 여부
    """
    try:
        with open(md_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 제목이 지정되지 않은 경우 파일명 사용
        if not title:
            title = Path(md_path).stem

        # 마크다운 첫 줄이 #으로 시작하면 제목으로 사용
        lines = content.split("\n")
        if lines and lines[0].startswith("# "):
            title = lines[0][2:].strip()
            content = "\n".join(lines[1:]).strip()

        return upload_single_post(
            title=title,
            content=content,
        )

    except FileNotFoundError:
        logger.error(f"파일을 찾을 수 없습니다: {md_path}")
        return False


def batch_upload(json_file: str) -> dict:
    """
    여러 포스트 일괄 업로드

    Args:
        json_file: 포스트 목록이 담긴 JSON 파일 경로

    Returns:
        dict: 업로드 결과 {"success": int, "failed": int, "results": list}
    """
    results = {"success": 0, "failed": 0, "results": []}

    try:
        with open(json_file, "r", encoding="utf-8") as f:
            posts_data = json.load(f)

        if not isinstance(posts_data, list):
            posts_data = [posts_data]

        for i, data in enumerate(posts_data, 1):
            logger.info(f"포스트 {i}/{len(posts_data)} 업로드 중...")

            success = upload_single_post(
                title=data.get("title", ""),
                content=data.get("content", ""),
                category=data.get("category"),
                tags=data.get("tags", []),
                images=data.get("images", []),
                is_public=data.get("is_public", True),
            )

            if success:
                results["success"] += 1
                results["results"].append({"title": data.get("title"), "status": "success"})
            else:
                results["failed"] += 1
                results["results"].append({"title": data.get("title"), "status": "failed"})

        logger.info(
            f"일괄 업로드 완료: 성공 {results['success']}, 실패 {results['failed']}"
        )

    except Exception as e:
        logger.error(f"일괄 업로드 중 오류 발생: {str(e)}")

    return results


def interactive_mode():
    """대화형 모드"""
    print("\n" + "=" * 50)
    print("  네이버 블로그 자동 업로드 프로그램")
    print("=" * 50 + "\n")

    try:
        Config.validate()
    except ValueError as e:
        print(f"오류: {e}")
        print("먼저 .env 파일을 설정해 주세요.")
        return

    print("포스트 정보를 입력해 주세요.\n")

    title = input("제목: ").strip()
    if not title:
        print("제목을 입력해 주세요.")
        return

    print("내용을 입력하세요 (입력 완료: 빈 줄에서 Ctrl+D 또는 'END' 입력):")
    content_lines = []
    while True:
        try:
            line = input()
            if line.strip().upper() == "END":
                break
            content_lines.append(line)
        except EOFError:
            break

    content = "\n".join(content_lines)
    if not content:
        print("내용을 입력해 주세요.")
        return

    category = input("카테고리 (선택사항, 엔터로 건너뛰기): ").strip() or None

    tags_input = input("태그 (쉼표로 구분, 선택사항): ").strip()
    tags = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []

    images_input = input("이미지 경로 (쉼표로 구분, 선택사항): ").strip()
    images = [i.strip() for i in images_input.split(",") if i.strip()] if images_input else []

    is_public_input = input("공개 설정 (Y/n): ").strip().lower()
    is_public = is_public_input != "n"

    print("\n" + "-" * 30)
    print(f"제목: {title}")
    print(f"내용: {content[:50]}...")
    print(f"카테고리: {category or '없음'}")
    print(f"태그: {', '.join(tags) if tags else '없음'}")
    print(f"이미지: {len(images)}개")
    print(f"공개: {'예' if is_public else '아니오'}")
    print("-" * 30 + "\n")

    confirm = input("업로드하시겠습니까? (Y/n): ").strip().lower()
    if confirm == "n":
        print("취소되었습니다.")
        return

    print("\n업로드 중...")
    success = upload_single_post(
        title=title,
        content=content,
        category=category,
        tags=tags,
        images=images,
        is_public=is_public,
    )

    if success:
        print("\n✓ 업로드 성공!")
    else:
        print("\n✗ 업로드 실패. 로그를 확인해 주세요.")


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description="네이버 블로그 자동 업로드 프로그램",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예제:
  # 대화형 모드
  python main.py

  # 직접 업로드
  python main.py --title "제목" --content "내용"

  # 파일에서 업로드
  python main.py --file post.json

  # 마크다운 파일 업로드
  python main.py --markdown article.md

  # 일괄 업로드
  python main.py --batch posts.json
        """,
    )

    parser.add_argument("--title", "-t", help="포스트 제목")
    parser.add_argument("--content", "-c", help="포스트 내용")
    parser.add_argument("--category", help="카테고리")
    parser.add_argument("--tags", nargs="+", help="태그 (공백으로 구분)")
    parser.add_argument("--images", nargs="+", help="이미지 파일 경로")
    parser.add_argument("--private", action="store_true", help="비공개로 설정")
    parser.add_argument("--file", "-f", help="JSON 파일에서 포스트 정보 읽기")
    parser.add_argument("--markdown", "-m", help="마크다운 파일에서 내용 읽기")
    parser.add_argument("--batch", "-b", help="여러 포스트 일괄 업로드 (JSON 파일)")
    parser.add_argument("--interactive", "-i", action="store_true", help="대화형 모드")

    args = parser.parse_args()

    # 일괄 업로드
    if args.batch:
        results = batch_upload(args.batch)
        sys.exit(0 if results["failed"] == 0 else 1)

    # 파일에서 업로드
    if args.file:
        success = upload_from_file(args.file)
        sys.exit(0 if success else 1)

    # 마크다운에서 업로드
    if args.markdown:
        success = upload_from_markdown(args.markdown, args.title)
        sys.exit(0 if success else 1)

    # 직접 업로드
    if args.title and args.content:
        success = upload_single_post(
            title=args.title,
            content=args.content,
            category=args.category,
            tags=args.tags,
            images=args.images,
            is_public=not args.private,
        )
        sys.exit(0 if success else 1)

    # 대화형 모드 (기본)
    interactive_mode()


if __name__ == "__main__":
    main()
