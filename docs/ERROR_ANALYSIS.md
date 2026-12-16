# Phân tích lỗi và ghi chú minh bạch đánh giá (v2.0.0)

Tài liệu này tổng hợp các ghi chú minh bạch về quy trình đánh giá và phân tích lỗi thực tế từ `evaluation_results/v2/` (trạng thái `official_results_complete = true`).

## 1. Kết quả trích xuất chính: Tập giữ riêng (Holdout) so với Tập phát triển (Development)

- **Tập giữ riêng (`CV_JD_Holdout`, 20 CV mới hoàn toàn, 0 trùng lặp)** là phép đo khách quan chính cho khả năng trích xuất ngoài tập:
  - Kỹ năng: **Precision = 64,2%**, **Recall = 94,6%**, **F1 = 76,5%** (`TP=436, FP=243, FN=25`).
  - Độ phủ từ điển v1.3.0: **43,8%** (`202/461` lượt nhắc kỹ năng trong gold).
  - Exact-match theo trường: `name` **100%**, `email` **100%**, `phone` **95%**, `summary` **90%**, `certificates` **70%**, `experience` **60%**, `languages` **35%**, `education` **20%**, `location` **0%**.
- **Tập phát triển (`CV_JD_Dataset`, 80 CV)** đạt `Skill F1 = 100%` (`423/423`), độ phủ từ điển `100%` và `personal_info` (4 khóa chuẩn) `73,8%`. Con số này **có thiên lệch phát triển** vì từ điển v1.3.0 và luật phân vùng được hoàn thiện dựa trên tập này; không nên diễn giải là hiệu năng tổng quát ngoài thực tế.
- **Nguyên tắc chống rò rỉ dữ liệu:** Nhóm **không chỉnh sửa parser hay mở rộng từ điển sau khi xem kết quả Holdout** nhằm giữ nguyên tính độc lập của tập giữ riêng. Mọi cải tiến parser/từ điển ở giai đoạn sau sẽ phải kiểm chứng trên một tập kiểm tra mới hoàn toàn.

## 2. Minh bạch việc đối soát lại nhãn tập Holdout

- **Điểm lần đầu (chưa khớp thứ tự dòng):** Khi nhập thủ công hai file `labeling_kit/holdout/rater_1_labels.csv` và `rater_2_labels.csv`, do hai file được xáo trộn thứ tự CV khác nhau nên phát sinh lệch hàng nghiêm trọng: `weighted_kappa = -0,4194`, `spearman = -0,4889`, `13/20` cặp chênh ≥ 2 điểm (nhiều CV trái ngành như Robotics/Embedded bị gắn điểm 4–5). Bản điểm gốc bị lệch này được lưu đối chứng tại `evaluation_results/v2/holdout/holdout_initial_scores_misaligned.csv`.
- **Đối soát lại theo khóa `(jd_id, cv_file)`:** Hai thành viên `quang` và `lam` sử dụng công cụ đối soát cục bộ (`scripts/labeling_ui.py` — Tab 4) hiển thị đồng bộ đúng từng cặp `(JD, CV)` và chấm lại toàn bộ 20 CV Holdout.
- **Kết quả sau đối soát:** `cohen_kappa = weighted_kappa = spearman = 0,5960`, `exact_agreement = 80,0% (16/20)`, `0/20` cặp chênh ≥ 2 điểm. Xếp hạng trên Holdout chuyển sang dương ở hệ thống đề xuất (**Proposed Spearman = +0,2489**, **nDCG@5 = 0,9224**; Keyword `+0,1360 / 0,9536`; TF-IDF `+0,1930 / 0,8905`; SBERT `-0,2489 / 0,8872`).
- **Giới hạn phân bố cấp bậc của Holdout:** Cả 20 CV Holdout hiện tại đều ở mức intern/fresher nên không có CV nào đạt điểm người chấm ≥ 4, dẫn tới `P@1 = P@3 = P@5 = 0,00` cho cả 4 hệ thống. Để `Precision@K` có ý nghĩa phân tách, cần bổ sung thêm ứng viên mid/senior trong vòng kiểm chứng tiếp theo.

## 3. Phân tích lỗi trích xuất và bằng chứng Job Fit

### 3.1. Các lỗi trích xuất tiêu biểu
1. **Trường `location` (0% exact-match trên Holdout, 80% trên Development):** CV Holdout viết địa chỉ dạng đầy đủ có cấp hành chính (`Quận 7, TP. Hồ Chí Minh, Việt Nam`), trong khi parser cắt/chuẩn hóa ngắn hoặc giữ kèm ký tự phân cách nên không khớp tuyệt đối chuỗi exact-match.
2. **Kỹ năng ngoài từ điển & dương tính giả trên Holdout (`FP = 243`, độ phủ `43,8%`):** Các CV Holdout có nhiều công nghệ ngoài 5 mảng chính của từ điển v1.3.0 (như Embedded, Robotics, Network, Flutter, Electron, RAG/LLM), khiến độ phủ giảm và parser tách nhầm một số cụm mô tả dài trong mục Skills thành kỹ năng rời.
3. **Ranh giới mục `experience` / `education` / `projects`:** Các CV PDF/DOCX bố cục tự do gộp tiêu đề công ty, chức danh và mốc thời gian trên cùng dòng khiến cấu trúc `{title, date, details}` lệch so với ground truth khi chấm exact-match.

### 3.2. Các lỗi chọn bằng chứng Job Fit tiêu biểu
Trong kiểm định độc lập 32 cặp bằng chứng (Development: `53,1%` R1 đúng, `56,3%` R2 đúng, `37,5%` cả hai đúng; Holdout: `28,1%` R1 đúng, `12,5%` R2 đúng), có 3 nhóm lỗi lặp lại:
1. **Khớp nhầm ngữ cảnh vai trò (ví dụ `E01` Development — `JD01_CV18_bi.txt`, R1=`mot_phan`, R2=`sai`):** JD yêu cầu *"Tối ưu hiệu năng cơ sở dữ liệu và hệ thống"*, nhưng hệ thống kéo câu *"Truy vấn SQL cơ bản"* từ vị trí Manual QA chỉ vì có chung từ khóa SQL.
2. **Đáp ứng một phần nhiệm vụ ghép (ví dụ `E09` Development — `JD02_CV07_vi.pdf`; `E18` Development — `JD03_CV09_en.txt`):** Nhiệm vụ JD có 2 vế (*"Run Kubernetes clusters and Docker containers; monitor and handle incidents"*), câu CV chỉ chứng minh vế đầu (*"Operated Kubernetes clusters..."*) nhưng không chứng minh vế giám sát/xử lý sự cố.
3. **Mức độ/quy mô chưa tương xứng trên CV intern (ví dụ `E01`, `E02`, `E03` Holdout):** Câu mô tả đồ án sinh viên hoặc công việc intern có chứa kỹ năng liên quan nhưng chưa chứng minh được đầy đủ nhiệm vụ kỹ thuật ở mức sản phẩm (như review code, kiểm thử đơn vị, tối ưu chịu tải).

## 4. Thảo luận thẳng thắn về Baseline từ khóa thuần (Keyword Baseline)

Trên tập phát triển 80 CV, hệ thống đề xuất vượt rõ rệt TF-IDF toàn văn (`nDCG@5`: `0,7913` so với `0,5239`) và SBERT đa ngôn ngữ toàn văn (`0,7913` so với `0,2597`), đồng thời nhỉnh hơn baseline từ khóa thuần ở **Spearman** (`0,7028` so với `0,6773`), **Kendall** (`0,5276` so với `0,5236`) và **Precision@5** (`0,900` so với `0,883`). Tuy nhiên, **hệ thống đề xuất thấp hơn baseline từ khóa thuần ở nDCG@5** (`0,7913` so với `0,8616`, hiệu `-0,0703`, phép kiểm định đổi dấu `p = 0,125` trên 4 JD).

Điều này cho thấy trên các JD kỹ thuật có danh sách công nghệ tường minh, việc đếm độ phủ từ khóa thuần đã xếp hạng Top-5 rất mạnh. Giá trị thực tế của hệ thống đề xuất không nằm ở việc đánh bại từ khóa thuần trên mọi chỉ số xếp hạng, mà ở **khả năng giải thích và truy vết nguồn**: tách bạch tiêu chí bắt buộc/ưu tiên, cảnh báo kỹ năng thiếu, đối chiếu từng nhiệm vụ công việc với câu bằng chứng gốc trong Kinh nghiệm/Dự án, xử lý phủ định/học tập và tái phân bổ trọng số khi khuyết tiêu chí.

## 5. Giải thích các cấu hình có `changed_cv_count = 0` trong Ablation

Trong `evaluation_results/v2/development/ablation_and_sensitivity.json`, một số cấu hình tắt thành phần (`without_semantic`, `without_dynamic_weights`, `without_context`) hoặc đổi ngưỡng (`cosine_threshold`, `fuzzy_threshold`, `normalized_multiplier`) ghi nhận `changed_cv_count = 0` trên 80 CV phát triển. Điều này **không có nghĩa các thành phần đó vô dụng**, mà do đặc tính của 4 JD gốc:
- Cả 4 JD gốc đều nêu đủ cả 4 tiêu chí (nhiệm vụ, kỹ năng, kinh nghiệm, học vấn) nên cơ chế tái phân bổ trọng số động không bị kích hoạt; trong kịch bản có kiểm soát khi lược bỏ kinh nghiệm và học vấn (khuyết 25% trọng số), tắt `dynamic_weights` làm điểm trung bình tụt **13,71 điểm** (từ `55,61` xuống `41,90`).
- Các kỹ năng trong 4 JD gốc đa phần viết ở dạng cụ thể trùng khớp ở tầng 1–2 (`exact`/`alias`), ít trường hợp cần suy luận tầng 3 ngữ nghĩa hoặc lỗi chính tả sát ngưỡng fuzzy/cosine; trong kịch bản có kiểm soát dùng khái niệm rộng (`Relational Database`, `Cloud Computing`, `Automation Testing`), tắt `semantic` làm điểm kỹ năng trung bình giảm **21,25 điểm** (từ `50,02` xuống `28,78`).
- Với `without_context` (tắt xử lý phủ định/mức độ học tập), tuy `changed_cv_count = 0` trên 80 CV sạch nhưng số ca thử thách phát triển đạt tụt từ **40/40 xuống 20/40**, chứng minh rõ vai trò bảo vệ trên các câu phủ định và câu chỉ nêu "đã học/tìm hiểu".
