# Quy trình đánh giá phiên bản 2

## 1. Đơn vị đánh giá và độc lập

Tập phát triển: 4 JD, mỗi JD 20 CV. Hai người đọc CV gốc và JD tương ứng, chấm độc lập trước khi xem điểm hệ thống, điểm người kia hoặc gợi ý tự động. Không tạo người chấm thứ hai bằng cách sao chép/sửa nhẹ điểm người thứ nhất. Nếu đã xem gợi ý, ghi rõ ảnh hưởng đó và không gọi thiết kế này là chấm mù.

Thang phù hợp 1–5 (áp dụng nhất quán cho cả hai người):

| Điểm | Căn cứ |
| --- | --- |
| 1 | Thiếu hầu hết yêu cầu bắt buộc và nhiệm vụ chính; ít bằng chứng liên quan. |
| 2 | Có ít kỹ năng nền, nhiều yêu cầu chính chưa được chứng minh. |
| 3 | Đáp ứng một phần đáng kể, còn khoảng trống quan trọng. |
| 4 | Đáp ứng phần lớn yêu cầu chính với bằng chứng cụ thể; còn thiếu nhỏ. |
| 5 | Đáp ứng đầy đủ hoặc gần đầy đủ yêu cầu chính, kinh nghiệm và nhiệm vụ có căn cứ rõ. |

Mỗi người ghi `reviewer` nhất quán trong file của mình và `source=human` chỉ cho dòng họ thực sự kiểm tra. Mã người chấm hai file phải khác nhau. Nhãn AI phải giữ nguồn tự động và không đưa vào phép so sánh với người.

Khóa nối là `(jd_id, cv_file)`, không phải vị trí dòng. Không sửa hash để hợp thức hóa nhãn cũ: nếu tài liệu đổi phải đọc lại và xác nhận lại nhãn. Hai điểm được lấy trung bình; chênh từ 2 điểm trở lên được đánh dấu cần đối soát. Giữ nguyên điểm gốc để tính đồng thuận; mọi quyết định thống nhất sau đó cần lưu riêng.

## 2. Trích xuất độc lập

Điền `extraction_ground_truth.jsonl` từ tài liệu gốc, tối thiểu 50 CV phát triển, đủ cả các nhóm ngôn ngữ/định dạng hiện có; tập giữ riêng cần đủ 20. Người nhập không dựa vào kết quả parser. Bộ mẫu ghi `expected=null` cho đến khi thực sự nhập. Mỗi đối tượng `expected` có đúng 8 trường:

```json
{
  "personal_info": {"name": "", "email": "", "phone": "", "location": ""},
  "summary": "",
  "skills": [],
  "experience": [],
  "education": [],
  "projects": [],
  "certificates": [],
  "languages": []
}
```

Đây chỉ là ví dụ schema trống, không phải đáp án đã chấm. Với các mục experience/education/projects, mỗi mục có chuỗi `title`, `date`, `details`. Giữ nguyên thông tin trong nguồn; thiếu thật mới dùng chuỗi rỗng/danh sách rỗng. Ghi các kỹ năng ngoài từ điển để đo độ phủ, tránh giới hạn đáp án trong khả năng parser.

Phép đo exact match chuẩn hóa chữ hoa/thường và khoảng trắng; thứ tự danh sách được bỏ qua, không bỏ dấu hoặc chuẩn hóa cách viết ngày/số điện thoại. Báo cáo độ chính xác từng trường, riêng từng thành phần thông tin cá nhân; kỹ năng đo micro precision/recall/F1 theo tên chuẩn hóa, không fuzzy. Phân tích từng CV, theo ngôn ngữ và định dạng. Độ phủ taxonomy là tỷ lệ số mục kỹ năng trong gold có canonical/alias trong từ điển; không phải độ bao phủ toàn thị trường. Đáp án trích xuất vẫn có sai số người chấm và cần được rà soát.

## 3. Kiểm tra bằng chứng

`evidence_snapshot.json` đóng băng 32 cặp (8/JD) lấy ngẫu nhiên seed 7 từ bằng chứng không rỗng do matcher tạo. Hai phiếu chứa cùng cặp nhưng đảo thứ tự. Không sửa câu nhiệm vụ hoặc bằng chứng trong phiếu; pipeline từ chối payload bị thay hoặc snapshot không còn xuất hiện trong kết quả matcher hiện tại.

- `dung`: bằng chứng trực tiếp chứng minh nhiệm vụ và mức kinh nghiệm được tuyên bố.
- `mot_phan`: chỉ chứng minh một phần nhiệm vụ/mức độ; ví dụ đã học công cụ nhưng chưa thực hiện.
- `sai`: không liên quan, phủ định, suy diễn hoặc không đủ chứng cứ.

Tính tỷ lệ đúng riêng mỗi người, tỷ lệ cả hai cùng đánh giá đúng và Cohen kappa. Mẫu 32 cặp chỉ kiểm tra chất lượng các bằng chứng đã sinh, không đo recall các nhiệm vụ bị bỏ sót; mẫu này cũng không bảo đảm đại diện mọi mức điểm.

## 4. Thực nghiệm xếp hạng

Keyword, TF-IDF toàn văn, SBERT và matcher dùng đúng cùng danh sách CV/JD. TF-IDF fit trên JD và tập ứng viên của JD đó (thiết lập xếp hạng theo tập); SBERT là encoder đa ngôn ngữ pretrained đọc cache cục bộ. Chỉ so sánh trên cùng nhãn người đã xác minh. Không dùng điểm gợi ý hệ thống làm ground truth.

Mỗi JD tính Spearman với hạng trung bình khi hòa điểm, Kendall tau-b, nDCG@5 (gain 2^relevance−1), Precision@5 (relevance >= 4); điểm người là trung bình hai người. nDCG/Precision dùng kỳ vọng trên các hoán vị trong khối hòa điểm. Macro-average cho mỗi JD trọng số bằng nhau. Tương quan hằng/không xác định ghi null, không đổi thành 0 hoặc 1. File lỗi ghi điểm và chênh so với phép đổi tuyến tính `1 + score/25`; đây là chẩn đoán chưa hiệu chỉnh, không coi là xác suất phù hợp.

Bootstrap 2.000 lần seed 7 lấy mẫu lại các JD nguyên vẹn, giữ tập ứng viên và ghép cặp các hệ thống. CI percentile 95%; so sánh paired delta và kiểm định đổi dấu chính xác trên JD. Chỉ có 4 JD thì p hai phía nhỏ nhất là 0,125, nên không thể tuyên bố có ý nghĩa ở mức 0,05 bằng kiểm định này. CI không phản ánh toàn bộ bất định do nhãn hay cách sinh dữ liệu. Đọc số lượng đơn vị và các giá trị null cùng kết quả.

Ablation bỏ từng thành phần; độ nhạy thay các trọng số/ngưỡng/độ tin cậy/điểm thưởng. Khi chưa có nhãn, chỉ xuất sự thay đổi điểm và hành vi; không tuyên bố cấu hình tốt hơn. 40 ca thử thách được dùng trong phát triển luật, phải báo cáo là tập phát triển.

## 5. Tập giữ riêng và tái lập

Bổ sung tổng 20 CV mới trong `CV_JD_Holdout/<jd_id>/CVs/`; mỗi `<jd_id>` có đúng một JD TXT/DOCX/PDF. Ví dụ dùng 4 JD hiện có, mỗi JD 5 CV mới. Kiểm tra không trùng nội dung chuẩn hóa, rà soát thêm mẫu sinh/gần trùng. Ghi nguồn dữ liệu, cách ẩn danh, thời điểm thu thập và cách tách tập trong báo cáo. Không điều chỉnh luật sau khi xem điểm giữ riêng rồi tiếp tục gọi tập đó là chưa dùng.

Lưu cấu hình mặc định và hash mã nguồn trong run_status trước khi nhập tập giữ riêng. Chạy `python -m scripts.reproduce_all`; kết quả chỉ đầy đủ khi `official_results_complete=true`. Không dùng `--allow-pending` để tuyên bố đã hoàn tất. Không chép các con số lịch sử vào báo cáo v2: cập nhật bảng từ đầu ra có nguồn nhãn hợp lệ, giải thích cả trường hợp matcher thua baseline.

Đối chiếu yêu cầu ban đầu trong `chamlai.txt`: phần văn phong, tài liệu tham khảo, bảng phân công và kết luận vẫn cần rà soát trong DOCX sau khi chốt thực nghiệm; pipeline không tự chứng minh những nội dung này đã đạt yêu cầu.
