# Chấm thử báo cáo theo nhận xét cũ

Bản được đọc: `baocao_bo_sung_thuc_nghiem.docx`.
Chuẩn đối chiếu: `chamlai.txt` và kết quả trong `evaluation_results/supplementary/`.

Đây là các lần tự chấm của cùng một trợ lý theo những rubric giả định, không phải kết quả gọi nhiều mô hình độc lập. Không thể khôi phục duy nhất prompt gốc từ một câu trả lời. Nhận xét cũ không cung cấp trọng số hoặc thang chấm chính thức; các điểm dưới đây không phải dự báo được hiệu chuẩn.

## Prompt gần với kiểu nhận xét trong chamlai.txt

> Bạn là giảng viên học phần Xử lý ngôn ngữ tự nhiên, đánh giá báo cáo bài tập lớn về trích xuất thông tin và so khớp CV–JD. Chấm thang 10 và nêu rõ trọng số. Đánh giá cơ sở lý thuyết, phương pháp, triển khai, dữ liệu, quy trình gán nhãn, chất lượng thực nghiệm và hình thức. Phân biệt kiểm thử đơn vị với bằng chứng về độ chính xác và mức phù hợp thực tế. Kiểm tra số lượng, ngôn ngữ dữ liệu; đánh giá trích xuất theo trường; tương quan và chất lượng xếp hạng so với người; baseline cùng dữ liệu; ablation, độ nhạy tham số; tính đúng của câu bằng chứng; mức độ phù hợp giữa kết luận và số liệu. Nêu điểm yếu có dẫn chứng theo mục, rồi đề xuất việc sửa cụ thể, khả thi với phạm vi bài tập lớn. Không đòi hỏi phương pháp đề xuất phải vượt mọi baseline hoặc đạt kết quả mới ở cấp nghiên cứu để được điểm cao.

Prompt này tái hiện các chủ đề được nhận xét, không được khẳng định là prompt thật của giảng viên.

## Bốn kịch bản tự chấm

| Kịch bản | Điểm tự chấm / 10 | Giải thích |
|---|---:|---|
| Bài tập lớn cân đối | 8,8 | Ghi nhận hệ thống, lý thuyết và triển khai; thực nghiệm có dữ liệu, baseline, chỉ số, ablation và khả năng tái lập. |
| Đối chiếu yêu cầu sửa cũ | 8,4 | Phần lớn yêu cầu đã có minh chứng. Kiểm tra câu bằng chứng bằng người còn thiếu; đánh giá trích xuất vẫn dùng tham chiếu tự động trên dữ liệu đã dùng để phát triển. |
| Phản biện phương pháp thực nghiệm nghiêm | 7,9 | Tập phát triển và đánh giá chưa tách; nhãn phù hợp với quy tắc tham chiếu; chưa đánh giá độc lập bằng chứng; chưa có kiểm chứng độ dài đầu vào SBERT. |
| Ưu tiên sản phẩm và kỹ thuật | 9,0 | Điểm mạnh ở khả năng triển khai, truy vết và kiểm chứng chạy lại được; không đặt trọng tâm lớn vào suy luận thống kê. |

Các điểm trên là mốc của rubric giả định, không có nghĩa sai số dự đoán chỉ 0,1 điểm. Mốc tham khảo phù hợp nhất với nội dung nhận xét cũ là kịch bản đối chiếu yêu cầu sửa.

### Prompt 1: bài tập lớn cân đối

> Chấm báo cáo bài tập lớn NLP theo rubric: cơ sở lý thuyết 2 điểm; phương pháp và thiết kế 2 điểm; triển khai hệ thống 2 điểm; thực nghiệm 3 điểm; trình bày và tài liệu tham khảo 1 điểm. Đọc cả phụ lục. Công nhận dữ liệu tổng hợp nếu được công khai và phù hợp phạm vi môn học. Không coi mọi hạn chế được tác giả nêu là một lỗi phải trừ điểm riêng. Trừ điểm khi thiếu một yêu cầu, phương pháp đo không đủ hỗ trợ kết luận, hoặc mô tả không nhất quán. Cho điểm từng mục, dẫn chứng và tổng điểm.

Tự chấm: 1,8 + 1,8 + 1,9 + 2,4 + 0,9 = **8,8/10**.

### Prompt 2: bám từng yêu cầu sửa

> Đọc chamlai.txt trước, sau đó đánh giá bản báo cáo sửa, gồm toàn bộ phụ lục. Với từng yêu cầu cũ, phân loại Đã đáp ứng, Đáp ứng một phần, Chưa đáp ứng và dẫn vị trí minh chứng. Phân biệt việc báo cáo có một bảng với việc bảng đó sử dụng một phép đo hợp lệ. Chấp nhận xác nhận của nhóm về việc hai thành viên chấm mức phù hợp, đồng thời đánh giá giới hạn của điểm tham chiếu theo luật. Không đánh đồng kiểm tra bằng chứng tự động với kiểm tra bằng người. Dùng rubric 10 điểm gồm: dữ liệu 1,5; nhãn phù hợp và đồng thuận 1; trích xuất 1,5; xếp hạng và baseline 1,5; ablation và độ nhạy 1,5; tính giải thích 1; diễn giải và kết luận 1; tiếng Việt, tài liệu và trình bày 1. Không tự thêm điều kiện bắt buộc ngoài yêu cầu cũ rồi trừ điểm như thể nhóm đã được yêu cầu từ trước.

| Tiêu chí | Tối đa | Tự chấm | Minh chứng và phần chưa đủ |
|---|---:|---:|---|
| Dữ liệu | 1,50 | 1,50 | 4 JD × 20 CV; ba ngôn ngữ và ba định dạng. Dữ liệu tự tạo được nhận xét cũ cho phép. |
| Nhãn phù hợp và đồng thuận | 1,00 | 0,85 | Mục 5.1–5.2; hai thành viên được nhóm xác nhận đã chấm và kiểm tra. Quy tắc tham chiếu có thể ảnh hưởng đến đánh giá; cần mô tả hướng dẫn mức 1–5 rõ hơn. |
| Trích xuất | 1,50 | 1,25 | Mục 5.3 và A.1; nội dung sáu trường và đối chứng vắng mặt được đo. Chưa đánh giá đúng từng thuộc tính con; dùng tham chiếu tự động và cùng bước đọc tệp. |
| Xếp hạng và baseline | 1,50 | 1,40 | Mục 5.4; ba baseline, Spearman, Kendall, nDCG@5 và Precision@5 theo từng JD. Cần lưu ý điểm hòa và giới hạn baseline SBERT. |
| Ablation và độ nhạy | 1,50 | 1,35 | Mục 5.5 và A.2; sáu bộ trọng số, hệ số tin cậy, điểm thưởng và semantic toàn cục. Chưa quét ngưỡng nhận cặp/phân loại; one_to_one vẫn giới hạn ở nhánh kỹ năng. |
| Đánh giá tính giải thích | 1,00 | 0,25 | Mục 5.6 có 32 cặp và ví dụ. Nhãn hiện do luật tạo, chưa hoàn thành yêu cầu cho người kiểm tra. |
| Diễn giải và kết luận | 1,00 | 0,95 | Giới hạn kết luận theo dữ liệu; công khai việc bỏ job_fit làm chỉ số tăng; không khẳng định thắng mọi chỉ số. |
| Tiếng Việt, tài liệu, trình bày | 1,00 | 0,85 | Có dữ liệu tiếng Việt, gộp từ ghép, bảng phân công và thêm nguồn. Tài liệu tiếng Việt hiện chủ yếu về NLP nền tảng; vẫn cần làm gọn một số đoạn dài. |
| **Tổng** | **10,00** | **8,40** | Điểm tự chấm với trọng số giả định. |

### Prompt 3: phản biện thực nghiệm nghiêm

> Đánh giá mức đáng tin cậy của kết luận thực nghiệm. Kiểm tra tính độc lập của dữ liệu đánh giá và nguồn nhãn, nguy cơ điều chỉnh trên cùng tập dữ liệu, tính công bằng của baseline, phạm vi ablation, quan hệ giữa chỉ số và kết luận, mức độ tái lập. Không coi kết quả trích xuất 100% tự nó là bằng chứng sai; kiểm tra cách xây tham chiếu và độ đa dạng của dữ liệu. Tách hạn chế phương pháp khỏi cáo buộc sai phạm; không suy ra tác giả không chấm người chỉ vì có điểm tham chiếu bằng luật. Rubric: lý thuyết/câu hỏi 1,5; phương pháp 2; thiết kế đánh giá 2,5; phân tích 2; tái lập 1; trình bày 1.

Tự chấm: 1,2 + 1,6 + 1,7 + 1,5 + 1,0 + 0,9 = **7,9/10**.
Kịch bản này đòi hỏi độ chặt gần phản biện nghiên cứu; không được xem các yêu cầu thêm đó là rubric chính thức của môn học.

### Prompt 4: sản phẩm và kỹ thuật

> Chấm bài tập lớn theo khả năng giải quyết bài toán, kiến trúc, mức hoàn thiện triển khai, xử lý tình huống, truy vết giải thích và thực nghiệm tái lập. Rubric: hoàn thiện sản phẩm 3; kỹ thuật/phương pháp 2,5; kiểm thử/tái lập 2; đánh giá chất lượng 1,5; trình bày 1. Phân biệt sản phẩm có xuất bằng chứng với bằng chứng đã được người xác nhận đúng. Không cho điểm đánh giá người nếu mới có luật tự động.

Tự chấm: 2,85 + 2,25 + 1,90 + 1,10 + 0,90 = **9,0/10**.

## Điều gì thực sự còn cản mức 8,5 khi chấm chặt?

1. **Kiểm tra 32 cặp bằng chứng bằng người:** yêu cầu rõ trong nhận xét cũ và hiện chưa có kết quả tương ứng. Có thể dùng lại chính 32 cặp đã trích. Người đánh giá cần ghi nhãn, lý do, phạm vi chứng minh và các trường hợp chỉ chứng minh một phần. Không mặc định giữ con số 30/32.
2. **Nguồn nhãn và chuẩn so sánh:** mô tả cụ thể cách hai thành viên sử dụng điểm tham chiếu, thang 1–5; phân biệt người tự chấm, người duyệt nhãn có sẵn và chấm mù. Chỉ mô tả đúng quy trình thực tế đã xảy ra.
3. **Kiểm tra ngưỡng:** các hệ số tin cậy đã được bổ sung, nhưng chưa quét ngưỡng Cosine/RapidFuzz hoặc ngưỡng phù hợp một phần. Đây là điểm có thể củng cố thêm bằng thực nghiệm tự động, không cần giả danh người.

Hoàn thành đánh giá bằng người với hồ sơ chứng cứ rõ ràng có thể nâng mục tính giải thích trong rubric 2. Nếu các mục còn lại giữ nguyên và mục này đạt 0,8–1,0 thay cho 0,25, tổng tự chấm sẽ là **8,95–9,15**. Đây là phép tính điều kiện của rubric trên, không phải lời hứa điểm của giảng viên.

Không cần kết quả bằng chứng đúng 100% để có một đánh giá tốt: chỉ ra lỗi, phân loại nguyên nhân và giới hạn kết luận cũng là chất lượng phân tích. Rút bỏ đoạn hạn chế hoặc chuyển nhãn tự động thành nhãn người không hoàn thành yêu cầu thực nghiệm.

## Trạng thái bản báo cáo

Bản mới đã cải thiện thực chất nhờ kiểm tra nội dung trường, 480 tình huống vắng mặt và phép tắt semantic toàn cục. Mốc 8,5 là khả thi ở rubric học phần cân đối, nhưng chưa được bảo vệ vững ở mọi rubric nghiêm. Không có cơ sở để cam kết mọi prompt sẽ cho 8,5–10; cũng không thể kết luận đã đạt 9,5–10 chỉ từ số trang, số bảng hoặc kết quả tự chấm.
