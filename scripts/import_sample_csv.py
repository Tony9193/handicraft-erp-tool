"""读取 sample_orders.csv 并通过后端 API 批量导入。"""

import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

# 默认 API 地址，可通过环境变量 API_URL 覆盖
DEFAULT_API_URL = "http://localhost:8848/api/orders/import-csv"
API_URL = os.environ.get("API_URL", DEFAULT_API_URL)

CSV_PATH = Path(__file__).with_name("sample_orders.csv")


def _upload_with_requests(filepath: Path, url: str) -> dict:
    """使用 requests 库上传 CSV 文件。"""
    import requests

    with open(filepath, "rb") as f:
        response = requests.post(url, files={"file": (filepath.name, f, "text/csv")})
    response.raise_for_status()
    return response.json()


def _build_multipart_body(filepath: Path, boundary: str) -> bytes:
    """使用标准库构造 multipart/form-data 请求体。"""
    filename = filepath.name
    mime_type = "text/csv"

    with open(filepath, "rb") as f:
        file_data = f.read()

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {mime_type}\r\n\r\n".encode("utf-8")
        + file_data
        + f"\r\n--{boundary}--\r\n".encode("utf-8")
    )
    return body


def _upload_with_urllib(filepath: Path, url: str) -> dict:
    """使用 urllib 上传 CSV 文件（requests 未安装时的回退方案）。"""
    boundary = "----CrafterERPBoundary"
    body = _build_multipart_body(filepath, boundary)

    request = Request(
        url,
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )

    with urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def _upload(filepath: Path, url: str) -> dict:
    """尝试使用 requests，否则回退到 urllib。"""
    try:
        return _upload_with_requests(filepath, url)
    except ImportError:
        return _upload_with_urllib(filepath, url)


def print_result(result: dict) -> None:
    """打印导入结果。"""
    success_count = result.get("success_count", 0)
    failed = result.get("failures", [])
    failed_count = result.get("failed_count", len(failed))
    warnings = result.get("warnings", [])

    print(f"导入完成：成功 {success_count} 条，失败 {failed_count} 条")

    if failed:
        print("\n失败明细：")
        for item in failed:
            print(f"  - 行 {item.get('row', '?')}: {item.get('reason', '未知错误')}")

    if warnings:
        print("\n预警：")
        for warning in warnings:
            print(f"  - {warning}")


def main() -> int:
    """主入口。"""
    if not CSV_PATH.exists():
        print(f"错误：未找到 CSV 文件 {CSV_PATH}")
        print("请先运行：python scripts/generate_sample_orders.py")
        return 1

    print(f"正在导入：{CSV_PATH}")
    print(f"API 地址：{API_URL}")

    try:
        result = _upload(CSV_PATH, API_URL)
    except HTTPError as e:
        print(f"HTTP 错误：{e.code} {e.reason}")
        try:
            error_body = e.read().decode("utf-8")
            print(f"响应内容：{error_body}")
        except Exception:
            pass
        return 1
    except URLError as e:
        print(f"连接失败：{e.reason}")
        print("请确认后端服务已启动（默认 http://localhost:8848）")
        return 1
    except Exception as e:
        print(f"导入异常：{e}")
        return 1

    print_result(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
