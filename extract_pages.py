#!/usr/bin/env python3
"""
PDF에서 지정한 페이지 범위만 추출해, 원본 파일명에 날짜를 붙여 저장합니다.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader, PdfWriter


def parse_page_range(s: str, total_pages: int) -> tuple[int, int]:
    """
    '시작-끝' 형식(1-based, 양 끝 포함)을 파싱합니다.
    예: "3-10" -> PDF 내부 인덱스 (2, 9)
    """
    s = s.strip()
    m = re.match(r"^\s*(\d+)\s*-\s*(\d+)\s*$", s)
    if not m:
        raise ValueError(
            "페이지 범위는 '시작-끝' 형식이어야 합니다. 예: 1-5 또는 3-10"
        )
    start_user, end_user = int(m.group(1)), int(m.group(2))
    if start_user < 1 or end_user < 1:
        raise ValueError("페이지 번호는 1 이상이어야 합니다.")
    if start_user > end_user:
        raise ValueError("시작 페이지가 끝 페이지보다 클 수 없습니다.")
    if end_user > total_pages:
        raise ValueError(
            f"끝 페이지({end_user})가 문서 페이지 수({total_pages})를 초과합니다."
        )
    # 1-based inclusive -> 0-based indices for pypdf
    return start_user - 1, end_user - 1


def build_output_path(pdf_path: Path, date_str: str | None = None) -> Path:
    if date_str is None:
        date_str = datetime.now().strftime("%Y%m%d")
    stem = pdf_path.stem
    suffix = pdf_path.suffix or ".pdf"
    return pdf_path.with_name(f"{stem}_{date_str}{suffix}")


def extract_pages(
    input_path: Path,
    start_idx: int,
    end_idx: int,
    output_path: Path | None = None,
    date_str: str | None = None,
) -> Path:
    reader = PdfReader(str(input_path))
    total = len(reader.pages)
    if total == 0:
        raise ValueError("PDF에 페이지가 없습니다.")

    if start_idx < 0 or end_idx >= total or start_idx > end_idx:
        raise ValueError("유효하지 않은 페이지 범위입니다.")

    writer = PdfWriter()
    for i in range(start_idx, end_idx + 1):
        writer.add_page(reader.pages[i])

    out = output_path or build_output_path(input_path, date_str)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f:
        writer.write(f)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="PDF에서 페이지 범위를 추출해 파일명_날짜.pdf 로 저장합니다."
    )
    parser.add_argument(
        "pdf",
        nargs="?",
        help="입력 PDF 파일 경로 (생략 시 대화형 입력)",
    )
    parser.add_argument(
        "-r",
        "--range",
        dest="page_range",
        metavar="START-END",
        help="페이지 범위 (1부터, 양 끝 포함). 예: 3-10",
    )
    parser.add_argument(
        "-d",
        "--date",
        metavar="YYYYMMDD",
        help="파일명에 붙일 날짜 (기본: 오늘 날짜)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="출력 파일 경로 (지정하지 않으면 원본명_날짜.pdf)",
    )
    args = parser.parse_args()

    pdf_arg = args.pdf
    if not pdf_arg:
        pdf_arg = input("PDF 파일 경로: ").strip().strip('"')
    input_path = Path(pdf_arg).expanduser().resolve()
    if not input_path.is_file():
        print(f"오류: 파일을 찾을 수 없습니다: {input_path}", file=sys.stderr)
        sys.exit(1)

    page_range_str = args.page_range
    if not page_range_str:
        page_range_str = input("페이지 범위 (예: 1-5): ").strip()

    reader = PdfReader(str(input_path))
    total_pages = len(reader.pages)
    try:
        start_idx, end_idx = parse_page_range(page_range_str, total_pages)
    except ValueError as e:
        print(f"오류: {e}", file=sys.stderr)
        sys.exit(1)

    date_str = args.date
    if date_str:
        if not re.fullmatch(r"\d{8}", date_str):
            print(
                "오류: --date 는 YYYYMMDD 형식이어야 합니다.",
                file=sys.stderr,
            )
            sys.exit(1)

    try:
        out = extract_pages(
            input_path,
            start_idx,
            end_idx,
            output_path=args.output,
            date_str=date_str,
        )
    except Exception as e:
        print(f"오류: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"저장 완료: {out}")
    print(f"  (페이지 {start_idx + 1}–{end_idx + 1}, 원본 총 {total_pages}페이지)")


if __name__ == "__main__":
    main()
