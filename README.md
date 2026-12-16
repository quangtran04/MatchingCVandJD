# CV–JD Matching

Ứng dụng FastAPI trích xuất CV/JD và tính điểm phù hợp có kèm bằng chứng. Nhận TXT, DOCX và PDF có lớp văn bản; chưa có OCR. Matcher hiện tại: **2.0.0**. Dữ liệu và kết quả đánh giá cũ nằm trong `evaluation_results/legacy_pre_v2/`, không dùng làm ground truth cho phiên bản mới.

## Cài và chạy

Python 3.11 trở lên. Từ thư mục gốc:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e ".[dev,semantic]"
.venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

Mở http://127.0.0.1:8000 để dùng giao diện; `/docs` để xem hợp đồng API. Nếu chỉ chạy matcher theo luật, có thể cài `.[dev]`; SBERT là baseline tùy chọn, khác với tầng semantic theo từ điển/TF-IDF của matcher.

SBERT dùng `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Cần tải model một lần trên máy có mạng; khi đánh giá chỉ đọc cache cục bộ:

```powershell
.venv/Scripts/python.exe -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')"
```

Các endpoint chính: `/health`, `/api/extract-text`, `/api/extract-information`, `/api/match`, `/api/match-batch`, `/api/dataset-presets`, `/api/translate-texts`. Giới hạn upload 10 MiB/tệp, batch tối đa 100 CV. Chức năng dịch có thể gửi văn bản đến dịch vụ dịch bên ngoài; quá trình tái lập thực nghiệm không gọi chức năng này. Ứng dụng hiện không có tầng lưu cơ sở dữ liệu hay hàng đợi tác vụ.

## Kiểm tra và tái lập

```powershell
.venv/Scripts/python.exe -m scripts.reproduce_all
```

Lệnh trên chạy pytest, Ruff, rồi toàn bộ thực nghiệm. Hoặc chỉ chạy thực nghiệm:

```powershell
.venv/Scripts/python.exe -m scripts.reproduce
```

Đầu ra: `evaluation_results/v2/run_status.json` và các thư mục `development/`, `holdout/`. Seed mặc định 7; 2.000 lần bootstrap; ngày quy chiếu kinh nghiệm cố định **2026-11-22** để so sánh lặp lại được. JSON ghi cấu hình, SHA-256 mã nguồn/dữ liệu/nhãn và phiên bản thư viện chính.

**Mã thoát 2 nghĩa là đánh giá chưa đầy đủ** (ví dụ thiếu nhãn thật hoặc 20 CV giữ riêng). Dùng `--allow-pending` khi chỉ cần chạy chẩn đoán: mã thoát 0 nhưng `official_results_complete` vẫn là `false`. `--skip-sbert` cũng làm kết quả chính thức chưa đầy đủ. Không suy luận chất lượng xếp hạng từ điểm hệ thống tự cho.

## Dữ liệu và nhãn

Tập phát triển hiện có 4 JD × 20 CV. Các mẫu khớp đúng tên và hash dữ liệu hiện tại được tạo trong `labeling_kit/current_dataset/`; mẫu cũ ở gốc ZIP có một số tên khác dữ liệu hiện tại, nên không nhập trực tiếp theo thứ tự dòng.

- `rater_1_labels.csv`, `rater_2_labels.csv`: hai người chấm độc lập 80 CV, điền `score_1_5`, `reviewer`, `source=human` và ghi chú căn cứ.
- `evidence_rater_1.csv`, `evidence_rater_2.csv`: kiểm tra cùng 32 bằng chứng đã đóng băng, điền `verdict=dung|mot_phan|sai`, người chấm và nguồn.
- `extraction_ground_truth.jsonl`: nhập đáp án trích xuất độc lập từ CV gốc cho tối thiểu 50 CV. Không sao chép đầu ra parser làm đáp án.
- `labeling_kit/current_dataset/AI_evidence_review_NOT_HUMAN.csv`: nhận xét AI cho 32 đoạn trích, có nhãn gợi ý và lý do; chưa xác minh lại CV gốc và không phải hai người chấm độc lập.
- `evaluation_results/v2/development/automated_suggestions_NOT_HUMAN.csv`: gợi ý tự động 80 điểm theo nhóm điểm matcher. Đây là đầu ra của hệ thống, chưa phải nhãn kiểm chứng hoặc chấm độc lập bằng AI.

Không ghi AI thành người chấm. Script không tự điền các cột nhãn người và không ghi đè mẫu đã có. Các nhãn trống, sai hash, trùng khóa, hai mã người chấm giống nhau hoặc nguồn tự động đều bị chặn. Xem [quy trình đánh giá](docs/EVALUATION_PROTOCOL.md) và [hướng dẫn phiếu](labeling_kit/HUONG_DAN.md).

## Tập giữ riêng bổ sung sau

Tạo `CV_JD_Holdout/` với tổng đúng 20 CV mới. Mỗi thư mục JD có đúng một tệp JD và thư mục `CVs/`, cùng cấu trúc tập phát triển. Có thể dùng lại 4 JD và thêm 5 CV mới cho mỗi JD. Các CV trùng nội dung chuẩn hóa với tập phát triển bị từ chối dù đổi tên. Bộ nhãn riêng được tạo trong `labeling_kit/holdout/`; không trộn hai tập. Khóa cấu hình trước khi xem kết quả giữ riêng; thay đổi sau đó phải báo cáo là thí nghiệm mới. Kiểm tra trùng lặp theo hash không thay thế rà soát CV gần trùng hoặc cùng mẫu sinh.

## Thay đổi thuật toán và thực nghiệm

Matcher xét phủ định theo mệnh đề, hạ mức bằng chứng chỉ học/tiếp xúc, nhận dạng một số cách viết tiếng Việt không dấu và tách một số nhiệm vụ ghép. Đây là luật có phạm vi hữu hạn, chưa phải bộ phân tích ngữ nghĩa tiếng Việt tổng quát. Điểm mạnh yêu cầu đủ các nhiệm vụ con. Mỗi kết quả giữ nguyên câu bằng chứng để kiểm tra.

Cấu hình mặc định: trọng số Job Fit/kỹ năng/kinh nghiệm/học vấn 40/35/15/10, ngưỡng nhiệm vụ 30/80, điểm thưởng dự án tối đa 10; các giá trị khác trong `scoring_config.py`. Các giá trị này là giả thuyết thiết kế, chưa được chứng minh tối ưu. Pipeline chạy ablation 7 thành phần và nhiều cấu hình độ nhạy: ngưỡng cosine/fuzzy, độ tin cậy alias/semantic/chuẩn hóa, trọng số, ngưỡng nhiệm vụ và điểm thưởng.

Ba baseline keyword, TF-IDF toàn văn và SBERT dùng cùng tập CV/JD. Spearman, Kendall, nDCG@5, Precision@5, đồng thuận, khoảng tin cậy và sai số chỉ sinh khi có nhãn hợp lệ. Bootstrap lấy mẫu theo JD, xử lý hòa điểm để tránh ưu tiên tên tệp. Với 4 JD, suy rộng và kiểm định có giới hạn lớn.

Bộ `tests/data/challenge_cases.json` gồm 40 ca phát triển được viết để kiểm tra hành vi và dùng khi sửa luật. Kết quả 40/40 không phải độ chính xác tuyển dụng và không thay thế tập giữ riêng.

## Nguồn dữ liệu, ẩn danh và tách tập

- **Tập phát triển (`CV_JD_Dataset/`, 4 JD × 20 CV = 80 CV):** Toàn bộ 4 JD và 80 CV (32 tiếng Việt, 32 tiếng Anh, 16 song ngữ; 28 `.txt`, 24 `.docx`, 28 `.pdf`) do hai thành viên Nhóm 06 tự biên soạn tổng hợp cho mục đích nghiên cứu/kiểm thử học phần. Mọi họ tên, địa chỉ, số điện thoại, email và tên doanh nghiệp đều là dữ liệu giả lập, không chứa thông tin cá nhân (PII) của người thật.
- **Tập giữ riêng (`CV_JD_Holdout/`, 4 JD × 5 CV = 20 CV):** Gồm 20 hồ sơ intern/fresher mới hoàn toàn (đa định dạng `.txt`/`.docx`/`.pdf`, đa ngôn ngữ) được biên soạn/ẩn danh riêng biệt, thay toàn bộ họ tên, số điện thoại và email dạng Gmail giả lập. Khi nạp dữ liệu, `scripts/evaluation_data.py` kiểm tra mã băm SHA-256 văn bản chuẩn hóa để bảo đảm **0/20 CV trùng lặp** với 80 CV phát triển.
- **Tách tập và chống rò rỉ:** Hai tập dùng hai bộ nhãn hoàn toàn độc lập (`labeling_kit/current_dataset/` và `labeling_kit/holdout/`). Từ điển v1.3.0 và luật so khớp v2.0.0 được khóa cấu hình trước khi đánh giá Holdout và không điều chỉnh lại sau khi xem kết quả giữ riêng.

## Trạng thái

- **Đánh giá v2 chính thức:** `official_results_complete = true` (`evaluation_results/v2/run_status.json`) cho cả Development (80 CV) và Holdout (20 CV), đầy đủ 3 baseline (Keyword, TF-IDF toàn văn, SBERT đa ngôn ngữ), 30 cấu hình ablation/độ nhạy, 32 bằng chứng kiểm định bởi 2 người chấm và kiểm định bootstrap 2.000 lần.
- **Kiểm thử & chất lượng mã:** **114/114 kiểm thử đạt (`pytest`)**, `ruff check` đạt 100%; xem chi tiết đối chiếu từng yêu cầu tại `nhanxet.md` và phân tích lỗi/minh bạch đánh giá tại `docs/ERROR_ANALYSIS.md`.
