# Phiếu chấm cho dữ liệu hiện tại

Dùng các file trong **current_dataset/**. File mẫu nguyên bản ở gốc thư mục và ZIP được giữ lại để đối chiếu; một số tên CV khác dataset hiện tại. Không dùng kết quả do hệ thống tự sinh làm nhãn người.

1. Quang mở `current_dataset/rater_1_labels.csv`, Lâm mở `current_dataset/rater_2_labels.csv` (hoặc phân công ngược lại nhưng nhất quán). Mỗi người tự đọc đúng CV và JD, điền điểm 1–5, mã mình vào `reviewer`, `human` vào `source`, ghi căn cứ. Không thay tên CV/hash và không ghép theo thứ tự dòng.
2. Hai người tự điền phiếu `evidence_rater_1.csv` / `evidence_rater_2.csv` tương ứng: `dung`, `mot_phan`, `sai`. Dùng cùng mã người và nguồn. Xem nhiệm vụ và bằng chứng trong từng dòng, kiểm tra lại tài liệu khi cần.
3. Nhập đáp án độc lập trong `extraction_ground_truth.jsonl` cho tối thiểu 50 CV theo schema trong `../docs/EVALUATION_PROTOCOL.md`. Không lấy JSON parser làm ground truth. Điền cả `reviewer`, `source=human`; không sửa hash.
4. Từ gốc dự án chạy `python -m scripts.analyze_labels`, rồi `python -m scripts.reproduce_all`. Validator chỉ tạo kết quả sau khi các phiếu đạt điều kiện. Bootstrap riêng: `python -m scripts.bootstrap_compare` (đọc lại nhãn gốc, không chỉ tin một CSV điểm trung bình).

Gợi ý tự động 80 CV ở `../evaluation_results/v2/development/automated_suggestions_NOT_HUMAN.csv`. Điểm đó chỉ chia nhóm từ matcher và có quan hệ trực tiếp với hệ thống đang đánh giá; không phải chấm độc lập, không dùng làm bằng chứng hệ thống đúng. Nếu đã xem trước, ghi rõ và tránh gọi quy trình là chấm mù.

Script tạo mẫu thiếu nhưng không ghi đè phiếu đã tồn tại. Sau khi sửa CV/JD phải chấm lại phiên bản mới; không thay hash để giữ điểm cũ. 20 CV giữ riêng sẽ có bộ phiếu riêng trong `holdout/` sau khi bổ sung dữ liệu.

AI đã nhận xét riêng 32 cặp trong `current_dataset/AI_evidence_review_NOT_HUMAN.csv`, dựa vào đoạn trích đóng băng. Đây là một nguồn AI duy nhất, không xác minh toàn văn; không sao chép thành hai phiếu người chấm.
