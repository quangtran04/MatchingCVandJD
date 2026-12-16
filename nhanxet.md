# Đối chiếu việc sửa theo chamlai.txt — 16/12/2026

Nhận xét gốc giữ nguyên trong chamlai.txt. Trạng thái dưới đây dựa trên lần kiểm tra và tái chạy hiện tại.

| Yêu cầu | Trạng thái đã kiểm tra |
| --- | --- |
| 4 JD × 20 CV, đa ngôn ngữ | Đủ 80 CV phát triển; có manifest/hash. |
| Loại nhãn tự động khỏi đánh giá người | Pipeline chặn nguồn tự động và phiếu thiếu; kết quả lịch sử không dùng làm nhãn v2. |
| Hai người chấm độc lập 80 CV | Phiếu 1 có 11/80 điểm; phiếu 2 chưa có điểm. Chưa đo xếp hạng phát triển. |
| 20 CV giữ riêng | Đủ 4 JD × 5 CV mới; không trùng nội dung chuẩn hóa chính xác với phát triển. |
| Điểm người cho giữ riêng | Đủ hai phiếu 20 CV; đồng thuận thấp: kappa −0,0909, 13/20 lệch ít nhất 2 điểm. Cần đối soát. |
| Gold trích xuất độc lập | Phát triển có 6 đối tượng expected nhưng toàn bộ nội dung rỗng; giữ riêng chưa có. Chưa đạt yêu cầu. |
| 32 bằng chứng bằng người | Hai phiếu ở mỗi tập đều chưa có verdict; chưa có tỷ lệ đúng hợp lệ. |
| Job Fit / ngữ cảnh / tiếng Việt | Đã kiểm tra luật v2; ca thử thách phát triển đạt 40/40, phạm vi xử lý hữu hạn. |
| Ba baseline | Chạy lại keyword/TF-IDF/SBERT thành công trên cả hai tập. |
| Xếp hạng giữ riêng | Đề xuất: rho −0,4883, nDCG@5 0,8054; SBERT nDCG@5 0,8439. Kết quả thăm dò do nhãn bất đồng. |
| Ablation / độ nhạy | Đủ 30 cấu hình; thống kê hành vi/đổi điểm, chưa có nhãn phát triển để kết luận chất lượng. |
| CI / kiểm định | Đã có bootstrap theo JD, xử lý hòa điểm. Chỉ 4 JD, không đủ tuyên bố ưu thế ở p<0,05 bằng đổi dấu chính xác. |
| Kiểm thử / lint | 114 test đạt trong 0,93 giây; Ruff đạt. |
| Báo cáo | Đã tạo DOCX/PDF cập nhật từ bản đã rà soát; thay Chương 5, sửa kết luận và thông tin lệch với mã. Giữ nguyên bản gốc. |

Xem evaluation_results/v2/run_status.json: official_results_complete=false. Điểm ước lượng theo rubric trong baocao/danh_gia_lai_bao_cao_20261216.md, chưa đạt kỳ vọng ổn định 8,5–10/10.
