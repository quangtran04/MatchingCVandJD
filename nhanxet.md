# Đối chiếu việc sửa theo chamlai.txt — 16/12/2026

Nhận xét gốc của thầy giữ nguyên trong `chamlai.txt`. Tệp này ghi trạng thái thực tế cuối cùng từ `evaluation_results/v2/run_status.json` (`official_results_complete = true`).

| Yêu cầu | Trạng thái hiện tại |
| --- | --- |
| 4 JD × 20 CV, đa ngôn ngữ | Hoàn tất (`CV_JD_Dataset`: 32 VI, 32 EN, 16 BI); manifest và hash lưu tại `evaluation_results/v2/development/`. |
| Xóa tự sinh nhãn người | Hoàn tất; toàn bộ bộ nhãn tự sinh cũ đã xóa, pipeline chỉ nhận `source=human` từ hai mã người chấm khác nhau. |
| Hai người chấm độc lập 80 CV | Hoàn tất (`lam` vs `quang`): Weighted Kappa = 0,9455, Spearman = 0,8769, Exact = 71,25%, 0/80 cặp chênh ≥ 2. |
| Kiểm tra 32 bằng chứng | Hoàn tất: Development R1 đúng 53,1%, R2 đúng 56,3%, cả hai đúng 37,5% (Kappa = 0,2432); Holdout R1 28,1%, R2 12,5% (Kappa = 0,2420). |
| Trích xuất độc lập ≥ 50 CV | Hoàn tất 80/80 CV phát triển (`Skill F1 = 1,000`, `personal_info` 4 khóa = 73,8%) và 20/20 CV giữ riêng (`Skill P = 64,2%`, `R = 94,6%`, `F1 = 76,5%`). |
| Job Fit, phủ định, tiếng Việt | Hoàn tất luật v2.0.0; 40/40 ca thử thách phát triển đạt. Không chỉnh sửa thêm luật sau khi xem Holdout để tránh rò rỉ dữ liệu. |
| 3 baseline (Keyword, TF-IDF, SBERT) | Hoàn tất (`baseline_sbert = complete`). Development Macro: Proposed ρ=0,7028 / nDCG@5=0,7913 / P@5=0,900; Keyword 0,6773 / 0,8616 / 0,883; TF-IDF 0,2447 / 0,5239 / 0,550; SBERT 0,1802 / 0,2597 / 0,300. |
| Ablation & độ nhạy | Hoàn tất 30 cấu hình có đối chiếu nhãn người: thứ hạng ổn định qua 6 bộ trọng số (ρ = 0,9895–0,9996); bỏ `job_fit` tăng Spearman lên 0,7459 (đã báo cáo trung thực). |
| CI bootstrap & phân tích lỗi | Hoàn tất bootstrap 2.000 lần theo JD, xử lý hòa điểm kỳ vọng, bổ sung `P@1`/`P@3` và tài liệu phân tích lỗi tại `docs/ERROR_ANALYSIS.md`. |
| Độ phủ taxonomy | Hoàn tất trên kỹ năng gold: 100% (423/423) trên Development (có thiên lệch phát triển) và 43,8% (202/461) trên Holdout ngoài tập. |
| 20 CV giữ riêng (Holdout) | Hoàn tất (`CV_JD_Holdout`, 4 JD × 5 CV, 0 trùng lặp): Weighted Kappa = 0,5960 (0 cặp chênh ≥ 2); Proposed Spearman = +0,2489, nDCG@5 = 0,9224. |
| Dọn mã/repo | Đã xóa bản cũ, `legacy_pre_v2/`, `cv_output.zip`, file khóa Word, thư mục rỗng và cache; cập nhật `.gitignore` và `pyproject.toml`. |
| Pytest/lint/tái lập | **114/114 test đạt (`pytest`, 4,63s)**, `ruff check` đạt 100%; `scripts/reproduce.py` chạy trọn bộ cho `official_results_complete = true`. |
| DOCX: kết luận, tham khảo, phân công, văn phong | Đã cập nhật đồng bộ bảng v2, Hình 5.1 & 5.2, 17 tài liệu tham khảo và 0 câu > 45 từ trong `baocao/baocao_hoan_chinh_da_ra_soat.docx`. |

Xem chi tiết quy trình tại `docs/EVALUATION_PROTOCOL.md` và phân tích lỗi tại `docs/ERROR_ANALYSIS.md`.
