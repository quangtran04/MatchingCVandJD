# Đối chiếu việc sửa theo chamlai.txt — 15/12/2026

Nhận xét gốc của thầy giữ nguyên trong `chamlai.txt`. Tệp này ghi trạng thái thực hiện, không phải đánh giá mới của thầy hoặc cam kết điểm số.

| Yêu cầu | Trạng thái hiện tại |
| --- | --- |
| 4 JD × 20 CV, đa ngôn ngữ | Dataset hiện có; manifest và hash trong evaluation_results/v2/development. |
| Xóa tự sinh nhãn người | Đã thay pipeline cũ; nhãn tự động không được nhận làm ground truth. |
| Hai người chấm độc lập 80 CV | Chưa có phiếu điền hợp lệ trong ZIP; đã tạo mẫu khớp dataset. |
| Kiểm tra 32 bằng chứng | Đã đóng băng, tạo hai phiếu và file nhận xét AI riêng; chưa có verdict người chấm hợp lệ. |
| Trích xuất trên ít nhất 50 CV | Đã có validator/metric, chưa có đáp án độc lập điền đủ. |
| Job Fit, phủ định, tiếng Việt | Đã sửa luật, giữ bằng chứng/mức độ; phạm vi xử lý hữu hạn. |
| 40 ca thử thách | Đã có 40 ca phát triển, đạt 40/40; không phải tập giữ riêng. |
| 3 baseline | Đã chạy điểm keyword/TF-IDF/SBERT cho cùng 80 CV. Chưa có nhãn để kết luận hệ thống nào tốt hơn. |
| Ablation/độ nhạy | Đã chạy nhiều cấu hình, có điểm từng CV và số ca hành vi đạt; thống kê so nhãn đang chờ. |
| CI, đồng thuận, phân tích lỗi | Đã triển khai, chặn khi thiếu nhãn; bootstrap theo JD, xử lý hòa điểm/metric không xác định. |
| Độ phủ taxonomy | Có phép đo trên kỹ năng gold; chưa có gold để xuất giá trị. |
| 20 CV giữ riêng | Đã tích hợp đủ 20 CV mới (4 JD × 5 CV, 0 trùng lặp) vào `CV_JD_Holdout/` và sinh đủ phiếu chấm trong `labeling_kit/holdout/`. |
| Dọn mã/dữ liệu cá nhân | Đã bỏ phụ thuộc và placeholder không dùng, ẩn danh fixture, chuyển kết quả cũ vào legacy; có bản sao lưu cục bộ các tệp đã bỏ. |
| Pytest/lint/tái lập | 114 test đạt, Ruff đạt; script reproduce_all chạy toàn bộ; đã thêm giao diện chấm nhãn cục bộ (`scripts/labeling_ui.py`). |
| DOCX: kết luận, tham khảo, phân công, văn phong | Đã rút gọn toàn bộ câu dài (>45 từ về 0 câu), cập nhật 114 test và bổ sung 17 tài liệu tham khảo (gồm CV IE & person-job fit tiếng Việt). Bảng số liệu Chương 5 chờ nhãn người thật rồi chạy `python -m scripts.update_report_v2`. |

Xem `evaluation_results/v2/run_status.json` để biết đầu ra nào đầy đủ. Hiện `official_results_complete=false`; không đủ căn cứ kết luận đạt 8,5–10 điểm. Điểm gợi ý tự động được ghi rõ nguồn, không gán cho Quang hoặc Lâm. Hướng dẫn: `docs/EVALUATION_PROTOCOL.md`.
