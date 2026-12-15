# Methodology & Technical Evidence

Tài liệu này ghi nhận toàn bộ cơ sở phương pháp luận, công thức toán học và quy chuẩn kiểm định Banking Risk được áp dụng trong dự án **Fintech Credit Risk, Vintage Analysis & Scorecard Simulator**.

---

## 1. Chống Right-Censoring Bias (Matured Loan Windows)

- **Vấn đề:** Dữ liệu khoản vay có mốc chụp (snapshot date) cố định (`2020-09-30` cho bản Lending Club `2007–2020Q3`). Các khoản vay giải ngân gần mốc snapshot vẫn đang ở trạng thái `Current`.
  - Nếu gộp `Current` vào nhóm `Good`: đánh giá thấp tỷ lệ vỡ nợ thực tế (vì nhiều khoản `Current` sẽ vỡ nợ sau mốc snapshot).
  - Nếu chỉ bỏ `Current` nhưng giữ lại các lứa giải ngân chưa đáo hạn: các khoản vỡ nợ sớm (`Charged Off`) được ghi nhận hết trong khi các khoản tốt vẫn đang trả góp bị loại ra → **thổi phồng giả tạo Default Rate** (đặc biệt nghiêm trọng với kỳ hạn `60 months`).
- **Giải pháp chuẩn Banking:**
  - Chỉ giữ các lứa giải ngân có thời điểm đáo hạn theo hợp đồng $\le$ snapshot date (`2020-09-30`):
    - **`36 months`:** `issue_d` từ `2012-01-01` đến `2017-09-30` (`Train: 2012–2015`, `OOT Test: 2016–2017Q3`).
    - **`60 months`:** `issue_d` từ `2012-01-01` đến `2015-09-30` (`Train: 2012–2014`, `OOT Test: 2015Q1–2015Q3`).
  - Toàn bộ số lượng và dư nợ gốc bị loại theo từng lý do được ghi nhận minh bạch trong `data/artifacts/reconciliation_audit.csv`.

---

## 2. Chống Post-Origination Data Leakage (Leakage Firewall)

- **Nguyên tắc:** Tại thời điểm ra quyết định phê duyệt khoản vay (Origination), ngân hàng **không biết** bất kỳ dòng tiền hay trạng thái trả nợ nào phát sinh về sau (`total_pymnt`, `recoveries`, `last_pymnt_amnt`, `out_prncp`, `last_fico_range_high`...).
- **Cơ chế bảo vệ 2 lớp:**
  1. Khai báo cứng `origination_allowlist` và `post_origination_blocklist` tại `config/features.yaml`.
  2. Kiểm tra tự động trong `src/data/leakage_guard.py` và unit test `tests/test_leakage_guard.py` chạy trên GitHub Actions CI.

---

## 3. Pure Application Scorecard vs Lending Club Benchmark

- **Lý do loại `grade`, `sub_grade`, `int_rate` khỏi Pure Application Scorecard:** Các biến này là *đầu ra của mô hình định giá & chấm điểm nội bộ Lending Club*. Đưa chúng vào mô hình sẽ khiến Scorecard học lại quyết định của bên thứ ba thay vì đánh giá độc lập hồ sơ khách hàng.
- **Cách chứng minh:** Huấn luyện **Pure Application Scorecard** hoàn toàn độc lập từ biến hồ sơ khách hàng, sau đó đối chiếu trực tiếp Gini/KS với `grade` của Lending Club (Benchmark) trên cùng tập OOT.

---

## 4. WoE / IV & Quy đổi Thang điểm 300–850 (Chuẩn Siddiqi / Basel)

- **Weight of Evidence (WoE)** cho mỗi bin $i$:
  $$\text{WoE}_i = \ln\left(\frac{\% \text{Good}_i}{\% \text{Bad}_i}\right)$$
- **Information Value (IV)** của một biến:
  $$\text{IV} = \sum_{i} \left(\% \text{Good}_i - \% \text{Bad}_i\right) \times \text{WoE}_i$$
  - Giữ các biến có $0.02 \le \text{IV} \le 0.50$; tự động cảnh báo kiểm tra leakage nếu $\text{IV} > 0.50$.
  - Yêu cầu **Monotonic Binning** (WoE biến thiên đơn điệu theo logic kinh tế, tách riêng bin `Missing`).
- **Quy đổi điểm tuyến tính (PDO — Points to Double the Odds):**
  $$\text{Factor} = \frac{\text{PDO}}{\ln(2)}, \quad \text{Offset} = \text{BaseScore} - \text{Factor} \times \ln(\text{BaseOdds})$$
  $$\text{Score} = \text{Offset} + \text{Factor} \times \ln(\text{Predicted Good/Bad Odds})$$

---

## 5. Công thức Tài chính Ngân hàng (Net Profit, CoF, LGD, Annualized ROI)

- **Realized Loss Given Default (LGD)** (trên nhóm Defaulted):
  $$\text{LGD} = 1 - \frac{\sum \text{total\_pymnt}_{\text{default}}}{\sum \text{loan\_amnt}_{\text{default}}}$$
- **Cost of Funds (Amortizing Loan):** Do khoản vay trả góp đều có dư nợ gốc giảm dần theo tháng, chi phí vốn được tính theo thời gian chiếm dụng vốn hiệu dụng:
  $$\text{effective\_duration\_years} = 0.55 \times \text{actual\_loan\_life\_years}$$
  $$\text{Cost of Funds} = \text{loan\_amnt} \times \text{CoF\_rate} \times \text{effective\_duration\_years}$$
- **OpEx:** $\text{OpEx} = \text{loan\_amnt} \times \text{OpEx\_rate}$ (mặc định `1.0%`, điều chỉnh linh hoạt trong Simulator).
- **Net Profit & Annualized ROI:**
  $$\text{Net Profit} = \text{total\_pymnt} - \text{loan\_amnt} - \text{Cost of Funds} - \text{OpEx}$$
  $$\text{Annualized ROI} = \frac{\sum \text{Net Profit}}{\sum (\text{loan\_amnt} \times \text{effective\_duration\_years})}$$

---

## 6. Chuẩn Kiểm định Out-of-Time (OOT)

| Chỉ số | Công thức / Ý nghĩa | Ngưỡng Gate (Banking Standard) |
| :--- | :--- | :--- |
| **Gini** | $2 \times \text{AUC} - 1$ (năng lực phân tách rủi ro) | $\ge 0.35$ |
| **KS Statistic** | $\max_s \lvert \text{CDF}_{\text{Bad}}(s) - \text{CDF}_{\text{Good}}(s) \rvert$ | $\ge 0.25$ |
| **PSI** | $\sum_b (A_b - E_b) \ln(A_b / E_b)$ (độ ổn định phân phối Train vs OOT) | $< 0.10$ (ổn định), $0.10\text{–}0.25$ (theo dõi), $> 0.25$ (drift) |

*(Bảng kết quả thực tế sẽ được cập nhật tự động sau khi hoàn thành Module 3 ở Tuần 2.)*
