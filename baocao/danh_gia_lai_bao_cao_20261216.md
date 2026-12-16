# Đánh giá lại báo cáo sau cập nhật ngày 16/12/2026

Đây là ước lượng của trợ lý theo ba bộ tiêu chí giả định, không phải điểm của thầy. Không thể suy ngược chính xác prompt đầu vào chỉ từ câu trả lời trong chamlai.txt. Ba trường hợp dưới đây dùng cùng bằng chứng và cùng điểm thành phần; chỉ thay đổi mức ưu tiên tiêu chí.

## Bằng chứng đã kiểm tra

- 80 CV phát triển và 20 CV giữ riêng, 4 JD; mỗi JD có 20 CV phát triển và 5 CV giữ riêng. Không trùng nội dung chuẩn hóa chính xác giữa hai tập; chưa loại trừ hồ sơ gần trùng hoặc cùng mẫu sinh.
- Chạy lại reproduce_all: 114 kiểm thử đạt, Ruff đạt, SBERT đọc cache thành công; 30 cấu hình thực nghiệm và 40/40 ca thử thách phát triển.
- Giữ riêng: hai bộ điểm đủ 20 CV và hợp lệ về khóa/hash/nguồn khai báo. Tuy nhiên chỉ trùng 5/20 điểm, 13/20 lệch từ 2 điểm trở lên; kappa −0,0909 và Spearman liên người −0,5339.
- Matcher trên nhãn trung bình giữ riêng: Spearman macro −0,4883; nDCG@5 0,8054. Keyword 0,7891, TF-IDF 0,8373 và SBERT 0,8439 về nDCG@5. Chưa có bằng chứng matcher vượt cả ba baseline.
- Mỗi JD giữ riêng chỉ có 5 CV, nên P@5 lấy toàn bộ ứng viên và không phân biệt thứ tự giữa các hệ thống. Với 4 JD, kiểm định đổi dấu hai phía có p nhỏ nhất 0,125.
- Phát triển: phiếu 1 có 11/80 điểm, phiếu 2 chưa điền. Sáu expected của gold đều rỗng toàn bộ nội dung; chưa có gold độc lập có nội dung hoàn chỉnh. Hai phiếu bằng chứng ở mỗi tập đều chưa có verdict.
- Bản cập nhật đã thay kết quả lịch sử chưa hợp lệ cho v2, cập nhật Chương 5, thuật toán Job Fit, kết luận, mục lục, danh mục bảng/hình và một số thông tin tham khảo.

## Thang chấm thành phần

| Tiêu chí | Điểm /10 | Căn cứ |
| --- | ---: | --- |
| Lý thuyết và liên hệ tài liệu | 8,0 | Có nền tảng, so sánh hướng tiếp cận và tài liệu tiếng Việt; phần lớn đóng góp là tích hợp luật. |
| Phân tích, thiết kế, giải thích thuật toán | 8,5 | Có cấu trúc, sơ đồ, mô-đun, nguồn bằng chứng và phân biệt mức độ đáp ứng. |
| Cài đặt và kiểm chứng kỹ thuật | 8,5 | Sản phẩm chạy, 114 test, pipeline tái lập và thử phủ định/ngữ cảnh; chưa có đánh giá vận hành thực tế. |
| Thực nghiệm và độ tin cậy | 4,5 | Đã có dữ liệu/baseline/ablation/CI nhưng thiếu nhãn phát triển, gold, kiểm tra bằng chứng; bất đồng giữ riêng lớn, kết quả xếp hạng còn yếu. |
| Trình bày, nguồn số liệu và mức kết luận | 8,0 | Bản mới minh bạch về giới hạn và dẫn nguồn thực nghiệm; độ dài và bố cục kỹ thuật còn nhiều bảng. |

## Ba trường hợp prompt giả định

1. **Chấm nhẹ, ưu tiên sản phẩm:** “Đánh giá BTL NLP theo lý thuyết 15%, thiết kế 25%, cài đặt 25%, thực nghiệm 20%, trình bày 15%. Ghi rõ phần còn thiếu nhưng chấm cả những phần đã hoàn tất.”
2. **Bám chamlai.txt:** “Đối chiếu từng góp ý trong chamlai.txt với báo cáo và bằng chứng mã nguồn. Ưu tiên đánh giá trích xuất độc lập, hai người chấm, ba baseline và ablation. Trọng số: 15/20/20/35/10.”
3. **Nghiêm ngặt về thực nghiệm:** “Kiểm tra nguồn nhãn, khả năng tái lập và tính hợp lệ của kết luận. Không tính kiểm thử đơn vị hoặc nhãn tự sinh là độ chính xác thực tế. Phạt các thiếu hụt bằng chứng theo tiêu chí, không tự đặt giới hạn điểm ngoài rubric. Trọng số: 10/15/20/45/10.”

| Trường hợp | Điểm ước lượng /10 |
| --- | ---: |
| Ưu tiên sản phẩm | 7.55 |
| Bám nhận xét gốc | 6.98 |
| Nghiêm ngặt thực nghiệm | 6.60 |

Biên dao động hợp lý khoảng ±0,5 điểm tùy yêu cầu môn học và cách thầy đánh giá. Đây là mô phỏng rubric do trợ lý thực hiện, không phải ba mô hình độc lập đã chạy và cũng không bảo đảm điểm thật. Với bằng chứng hiện tại, chưa có cơ sở dự đoán ổn định 8,5–10/10.

## Các việc có tác động lớn nhất đến điểm

1. Đối soát 13 bất đồng lớn trên tập giữ riêng: ghi căn cứ từ CV/JD và rubric; giữ nguyên điểm ban đầu, lưu quyết định sau đối soát riêng. Không đổi điểm chỉ để tương quan tăng.
2. Hoàn tất hai bộ điểm của 80 CV; nhập gold trích xuất có nội dung cho ít nhất 50 CV phát triển và 20 CV giữ riêng.
3. Hai người thực sự kiểm tra 32 bằng chứng; báo cáo đúng/partial/sai và mức đồng thuận.
4. Chạy lại metric. Nếu sửa luật dựa trên kết quả giữ riêng vừa xem, cần một tập kiểm tra mới để đánh giá khái quát.
5. Nếu báo cáo P@5, tăng số ứng viên mỗi JD hoặc dùng thêm P@1/P@3 cho bộ hiện tại; không diễn giải P@5 bằng nhau là các phương pháp tốt ngang nhau.

Nguồn thực nghiệm: evaluation_results/v2/run_status.json; development/summary.json; holdout/summary.json; holdout/verified_human_ratings.csv. Nguyên bản PDF và DOCX được giữ lại; báo cáo cập nhật có hậu tố da_cap_nhat.
