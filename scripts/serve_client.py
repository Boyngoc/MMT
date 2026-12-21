"""
Máy chủ tĩnh phục vụ thư mục client/ cho lúc demo.

Vì sao không dùng thẳng `python -m http.server`:
SimpleHTTPRequestHandler chỉ gửi `Last-Modified` mà không gửi `Cache-Control`.
Thiếu chỉ dẫn, trình duyệt tự suy đoán thời gian lưu đệm (Chrome thường lấy
10% khoảng thời gian kể từ Last-Modified) rồi dùng lại bản cũ mà KHÔNG hỏi lại
máy chủ. Hậu quả: sửa index.html xong, nạp lại trang vẫn thấy giao diện cũ,
phải Ctrl+Shift+R mới ra — đúng kiểu lỗi làm hỏng buổi demo vì tưởng mã nguồn
chưa được sửa.

Ở đây ép `Cache-Control: no-store` cho mọi phản hồi, nên F5 bình thường là đủ.
Chỉ dùng cho môi trường phát triển và demo, không dùng để chạy thật.

Chạy:  python scripts/serve_client.py [cong]   (mặc định 5500)
"""

from __future__ import annotations

import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

CLIENT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "client")


class NoCacheHandler(SimpleHTTPRequestHandler):
    """Phục vụ file tĩnh nhưng cấm trình duyệt lưu đệm."""

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def log_message(self, fmt: str, *args) -> None:
        # Giữ nguyên dạng log một dòng của http.server, chỉ bỏ phần timestamp dài.
        sys.stderr.write("[client] %s\n" % (fmt % args))


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5500
    handler = partial(NoCacheHandler, directory=CLIENT_DIR)
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"Giao dien: http://localhost:{port}  (thu muc: {CLIENT_DIR})")
        print("Cache-Control: no-store -> F5 la thay ngay ban moi nhat")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nDa dung may chu giao dien.")


if __name__ == "__main__":
    main()
