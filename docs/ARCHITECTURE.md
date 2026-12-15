# Kiến trúc hiện tại

FastAPI trong `app/main.py` phục vụ giao diện tĩnh `app/static/` và các endpoint trích xuất, matching, xếp hạng batch, bộ dữ liệu mẫu, dịch. Xử lý theo request, không có database/queue trong triển khai hiện tại.

`application/text_extraction.py` đọc TXT, DOCX, PDF có text. `profile_extraction.py` và `job_extraction.py` tạo profile cấu trúc. `skill_matching.py` nhận dạng alias và ghép kỹ năng một-một, dùng taxonomy trong `app/data/`. `evidence_context.py` xử lý mức độ bằng chứng theo mệnh đề; `job_alignment.py` đối chiếu nhiệm vụ và nhiệm vụ con; `requirement_evidence.py` xử lý yêu cầu khác. `matching.py` tổng hợp tiêu chí, trọng số và điểm thưởng. `scoring_config.py` khai báo tham số kiểm chứng được.

Tầng semantic của matcher là luật/taxonomy/fuzzy/TF-IDF, không phải SBERT. `baselines.py` cung cấp keyword, TF-IDF và encoder SBERT tùy chọn để so sánh. Dịch là tính năng giao diện riêng, không nằm trong pipeline thực nghiệm mặc định.

`scripts/evaluation_data.py` đọc manifest và kiểm tra nhãn; `evaluation_metrics.py` tính metric có xử lý hòa điểm và bất định theo JD; `reproduce.py` chạy thí nghiệm và ghi provenance. `reproduce_all.py` chạy kiểm thử, lint rồi thí nghiệm. Kết quả chỉ chính thức đầy đủ khi đủ nhãn thật, gold độc lập, baseline và tập giữ riêng.

Giới hạn: parser/negation/Vietnamese theo luật, PDF scan chưa được hỗ trợ, chưa có đánh giá thực địa tuyển dụng. Các thư mục domain/infrastructure còn lại có thể là bộ khung ban đầu; không suy ra tính năng đã triển khai từ tên thư mục. Xem README và mã nguồn để xác định phạm vi đang chạy.
