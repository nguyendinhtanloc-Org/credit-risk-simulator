# PROPOSAL DỰ ÁN DA #2 (v3.1 — FINALIZED): FINTECH CREDIT RISK, VINTAGE ANALYSIS & SCORECARD SIMULATOR

**Tên đề tài:** *Phân tích rủi ro tín dụng theo lứa giải ngân (Vintage Analysis), xây dựng thang điểm tín dụng WoE/IV Scorecard chuẩn ngân hàng (Out-of-Time Validation) và công cụ mô phỏng lợi nhuận ròng (What-if Profit Simulator có Cost of Funds).*

- **Mục tiêu:** Dự án Data Analyst chuyên sâu mảng **Banking / Fintech / Risk & Finance Analytics** (Techcombank, VPBank, MB, MoMo, Home Credit, Kredivo, FE Credit).
- **Nguyên tắc thiết kế (Principal DA / Banking Risk Standard):**
  - **Chống Right-Censoring Bias:** Chỉ tính tỷ lệ vỡ nợ cuối cùng trên các khoản vay đã đáo hạn hoàn toàn (`Fully Paid` / `Charged Off`) theo cửa sổ đáo hạn chuẩn của từng kỳ hạn (`36m` vs `60m`), tách riêng và đối soát tường minh nhóm `Current` chưa kết thúc kỳ hạn.
  - **Chống Post-Origination Data Leakage:** Loại tuyệt đối mọi biến phát sinh *sau* thời điểm giải ngân (`total_pymnt`, `recoveries`, `last_pymnt_amnt`, `out_prncp`...) khỏi mô hình chấm điểm thông qua **Leakage Firewall** (`config/features.yaml` + unit test `pytest`).
  - **Pure Application Scorecard + Benchmark:** Xây dựng thang điểm độc lập chỉ từ hồ sơ khách hàng (không dựa vào `grade`/`int_rate` nội bộ của Lending Club), đồng thời đối chiếu Benchmark với `grade` của Lending Club.
  - **Chuẩn Tài chính Ngân hàng:** Tính **Net Profit** sau khi trừ **Cost of Funds theo dư nợ bình quân (Amortizing Duration)** và **OpEx**, tách riêng kỳ hạn **`36 months` vs `60 months`** (quy về **Annualized ROI**).
  - **Chuẩn Kiểm định Ngân hàng:** Dùng **Out-of-Time (OOT) Validation** kèm **KS Statistic, Gini (AUC), và PSI (Population Stability Index)** — không dùng `train_test_split` ngẫu nhiên.
- **Stack gọn sạch, không over-engineering (macOS, \$0):** **Python (`venv`) + DuckDB SQL + Polars + `statsmodels`/`scikit-learn` + Streamlit Interactive What-if Simulator (deploy miễn phí trên Streamlit Community Cloud)**. *(Không dùng `dbt` hay `Makefile`.)*
- **Thời lượng thực hiện:** 3 tuần (15 ngày làm việc, solo).

---

## 1. BỐI CẢNH & BÀI TOÁN KINH DOANH

Ngân hàng/công ty tài chính tiêu dùng không tìm cách đưa nợ xấu về 0% (vì sẽ từ chối luôn khách tốt và mất nguồn thu lãi), mà phải tìm **điểm cắt phê duyệt (Credit Score Cutoff) tối ưu hóa lợi nhuận ròng sau chi phí vốn**.

**Câu hỏi điều hành trung tâm (Executive Question):**
> *"Chất lượng tín dụng qua các lứa giải ngân (Vintage) đang cải thiện hay xấu đi? Các yếu tố nào tại thời điểm nộp hồ sơ dự báo rủi ro vỡ nợ mạnh nhất? Và với mức lãi suất huy động (Cost of Funds) hiện tại, ngân hàng nên đặt ngưỡng điểm tín dụng tối thiểu và luật loại trừ nào để tối đa hóa lợi nhuận ròng?"*

### Công thức Tài chính & Chỉ số Rủi ro chuẩn Ngân hàng
- **Net Profit thực tế mỗi khoản vay (đã đáo hạn):**
  $$\text{Net Profit} = \text{total\_pymnt} - \text{loan\_amnt} - \text{Cost of Funds} - \text{OpEx}$$
  - $\text{Cost of Funds} = \text{loan\_amnt} \times \text{CoF\_rate} \times \text{effective\_duration\_years}$
    *(Với khoản vay trả góp đều — amortizing loan, dư nợ giảm dần theo tháng nên $\text{effective\_duration\_years} \approx 0.55 \times \text{actual\_loan\_life\_years}$ tính từ `issue_d` đến `last_pymnt_d`, tách riêng `36m` và `60m` hoặc quy về **Annualized ROI**.)*
  - $\text{OpEx} = \text{loan\_amnt} \times \text{OpEx\_rate}$ *(mặc định `1.0%`, điều chỉnh linh hoạt trên Simulator)*.
- **Loss Given Default (LGD) thực tế:** $\text{LGD} = 1 - \frac{\text{total\_pymnt (defaulted)}}{\text{loan\_amnt (defaulted)}}$ (tính trực tiếp từ dòng tiền thu hồi thật).
- **Bộ 3 chỉ số kiểm định mô hình chuẩn Banking:**
  - **Gini Coefficient:** $\text{Gini} = 2 \times \text{AUC} - 1$ (mục tiêu $\ge 0.35$ trên tập OOT).
  - **KS Statistic (Kolmogorov–Smirnov):** khoảng cách phân tách lớn nhất giữa phân phối Good vs Bad (mục tiêu $\ge 0.25$).
  - **PSI (Population Stability Index):** đo độ trượt phân phối điểm giữa tập Train và OOT — $\text{PSI} < 0.10$ là ổn định, $0.10 - 0.25$ cần theo dõi, $> 0.25$ có drift nghiêm trọng.

---

## 2. NGUỒN DỮ LIỆU THẬT (LOCKED DATASET)

- **Lending Club Loan Data `2007–2020Q3`** (Kaggle — bản công khai mới nhất trước khi Lending Club đóng nền tảng P2P cuối năm 2020, ~2,9 triệu khoản vay):
  - **Cửa sổ Matured (chống Right-Censoring theo mốc snapshot `2020Q3`):**
    - Kỳ hạn **`36 months`**: lấy toàn bộ lứa giải ngân đã đáo hạn **`2012–2017Q3`** (`Train: 2012–2015` → `OOT Test: 2016–2017Q3`).
    - Kỳ hạn **`60 months`**: lấy toàn bộ lứa giải ngân đã đáo hạn **`2012–2015Q3`** (`Train: 2012–2014` → `OOT Test: 2015`).
    - Các khoản vay `2018–2020Q3` (đa số đang `Current`) được ghi nhận đầy đủ trong bảng Audit đầu vào để chứng minh hiện tượng Right-Censoring trước khi lọc.
  - **Biến đầu vào Pure Application Scorecard (Origination-only):** `loan_amnt`, `term`, `annual_inc`, `dti`, `emp_length`, `home_ownership`, `purpose`, `verification_status`, `inq_last_6mths`, `revol_util`, `revol_bal`, `delinq_2yrs`, `open_acc`, `total_acc`, `pub_rec`, `pub_rec_bankruptcies`, `mort_acc`, `fico_range_low`, `fico_range_high`, `earliest_cr_line`.
  - **Biến Benchmark nội bộ Lending Club (chỉ dùng phân tích danh mục & so sánh Benchmark, tách khỏi Pure Scorecard):** `grade`, `sub_grade`, `int_rate`.
  - **Biến kết quả & tài chính (CHỈ dùng để tính Target & Net Profit, CẤM đưa vào model):** `loan_status`, `total_pymnt`, `total_rec_prncp`, `total_rec_int`, `recoveries`, `last_pymnt_d`.

---

## 3. KIẾN TRÚC & WORKFLOW PHÂN TÍCH

```mermaid
flowchart TD
    RAW["1. Lending Club 2007-2020Q3 Raw CSV"] --> AUDIT["2. Data Audit & Leakage Firewall (DuckDB SQL)\n- Lọc Matured Windows (36m: 2012-2017Q3, 60m: 2012-2015Q3)\n- Tách biệt Origination Features vs Post-Origination Columns\n- Đối soát 100% số khoản vay & tổng dư nợ gốc"]
    AUDIT --> VINT["3. Portfolio & Vintage Analysis (DuckDB SQL)\n- Vintage Default Rate & Realized LGD theo quý (36m vs 60m)\n- Risk Matrix 2D (DTI x Income, Grade x Term, Grade x Purpose)\n- Hard Knock-out Rules Impact"]
    AUDIT --> SC["4. Banking Credit Scorecard (Python + Polars)\n- Monotonic WoE & IV Binning (0.02 <= IV <= 0.50)\n- Out-of-Time Split -> Pure Application Scorecard (300-850)\n- Benchmark vs Lending Club Grade\n- Kiểm định: Gini, KS, PSI, Calibration"]
    VINT --> SIM["5. Streamlit Interactive What-if Profit Simulator\n- Thanh trượt: Score Cutoff (300-850), CoF (%), OpEx (%)\n- Biểu đồ Net Profit Curve & Optimal Cutoff\n- Tách riêng 36m vs 60m & Sensitivity Table (+2% CoF)"]
    SC --> SIM
    SIM --> LIVE["6. Live Public URL (Streamlit Cloud — $0)\n+ Methodology Doc & Risk Policy Memo (1 trang)"]
```

---

## 4. CÁC MODULE PHÂN TÍCH CHI TIẾT

### Module 1 — Data Reconciliation, Right-Censoring & Leakage Firewall (`sql/01_audit_reconciliation.sql`)
- Xuất bảng đối soát `data/artifacts/reconciliation_audit.csv`: tổng số khoản vay gốc → loại do ngoài cửa sổ Matured / `Current` / `In Grace Period` → tập `Fully Paid` vs `Charged Off` cuối cùng.
- Khai báo tường minh **Allowlist cột Origination** và **Blocklist cột Post-Origination** trong `config/features.yaml`, kiểm chứng tự động bằng `tests/test_leakage_guard.py`.

### Module 2 — Vintage Analysis & Risk Matrix (`sql/02_vintage_analysis.sql`, `sql/03_risk_matrix_knockout.sql`)
- Phân tích **Vintage Default Rate & Realized LGD** theo từng quý giải ngân (`issue_d`), tách riêng **`36 months` và `60 months`**.
- Dựng **Risk Matrix 2 chiều** (`DTI Bucket × Annual Income Tier`, `Grade × Term`, `Grade × Purpose`) chỉ ra tối thiểu 3 phân khúc có **Net Profit âm sau Cost of Funds**.
- Thiết kế & định lượng tác động tài chính của **3 Hard Knock-out Rules**.

### Module 3 — WoE/IV Credit Scorecard & Out-of-Time Validation (`src/risk/woe_iv.py`, `src/risk/scorecard.py`, `src/risk/validation.py`)
- Tính **Weight of Evidence (WoE)** và **Information Value (IV)** với Monotonic Binning (giữ `0.02 <= IV <= 0.50`, cảnh báo leakage nếu `IV > 0.50`).
- Huấn luyện **Pure Application Logistic Regression Scorecard** và quy đổi tuyến tính ra **thang điểm tín dụng 300–850** (minh bạch từng điểm cộng/trừ như CIC/FICO), kèm Benchmark so sánh với `grade` của Lending Club.
- Kiểm định trên tập **Out-of-Time (OOT)** bằng **Gini**, **KS Statistic**, **PSI** và **Calibration theo Decile**.

### Module 4 — Streamlit What-if Profit Simulator & Policy Memo (`app/simulator.py`, `docs/risk_policy_memo.md`)
- Web app tương tác public URL cho phép điều chỉnh:
  - **Credit Score Cutoff** (`450 → 750` điểm)
  - **Cost of Funds (%)** (`3% → 10%/năm`) & **OpEx (%)** (`0% → 3%`)
  - **Kỳ hạn vay** (`36 months` / `60 months` / `All`) & bật/tắt **Hard Knock-out Rules**
- Hiển thị tức thì: `Approval Rate`, `Default Rate`, `Realized LGD`, `Total Net Profit`, `Annualized ROI`, và **đường cong Net Profit theo Cutoff** đánh dấu rõ **Optimal Cutoff**.
- Kèm **Methodology Document** (`docs/methodology.md`) và **Risk Policy Recommendation Memo** (`docs/risk_policy_memo.md`, 1 trang) có bảng độ nhạy khi Cost of Funds tăng thêm `+2%`.

---

## 5. LỘ TRÌNH THỰC HIỆN (3 TUẦN — 15 NGÀY)

| Tuần | Trọng tâm công việc | Tiêu chí vượt Gate |
| :---: | :--- | :--- |
| **Tuần 1** | Dựng môi trường `venv`, tải Lending Club `2007–2020Q3`, viết DuckDB SQL audit (chống Right-Censoring & Leakage), tính Vintage Curve (`36m` vs `60m`), Realized LGD & Risk Matrix. | Bảng đối soát khớp 100% dư nợ; xác định rõ tối thiểu 3 phân khúc lỗ sau Cost of Funds; `pytest` tầng Data & Finance xanh 100%. |
| **Tuần 2** | Xây dựng Pure Application WoE/IV + Logistic Credit Scorecard (`300–850` điểm) + Benchmark với Lending Club `grade`, kiểm định OOT (`Gini`, `KS`, `PSI`, Calibration), hoàn thiện `docs/methodology.md`. | Tập OOT đạt `Gini >= 0.35`, `KS >= 0.25`, `PSI < 0.10`; 0 cột leakage; toàn bộ `pytest` xanh 100%. |
| **Tuần 3** | Dựng **Streamlit What-if Profit Simulator** (thanh trượt CoF, OpEx, Cutoff & tách 36m/60m), viết **Risk Policy Memo 1 trang**, bật GitHub Actions CI & deploy Live URL. | Link Streamlit chạy mượt `< 2s`, CI badge xanh, README & tài liệu đầy đủ sẵn sàng đưa vào CV. |

---

## 6. CÂU HỎI PHỎNG VẤN BANKING / FINTECH DA THƯỜNG GẶP TỪ DỰ ÁN NÀY

1. *"Tại sao em phải loại bỏ các khoản vay `Current` và tách riêng cửa sổ đáo hạn `36m` vs `60m` khi tính Default Rate?"* (**Right-Censoring Bias**).
2. *"Tại sao em không đưa `grade` và `int_rate` vào Pure Application Scorecard?"* (Tránh phụ thuộc / học lại mô hình nội bộ của bên thứ ba; tách bạch chấm điểm độc lập và dùng `grade` làm Benchmark).
3. *"Tại sao em dùng Out-of-Time Validation kèm PSI thay vì chia train/test ngẫu nhiên?"* (Kiểm tra độ bền mô hình theo thời gian & phát hiện population/feature drift).
4. *"Khi lãi suất huy động (Cost of Funds) tăng thêm 2%, điểm cắt Score Cutoff tối ưu của ngân hàng sẽ dịch chuyển theo chiều nào?"* (Tăng Cutoff / siết chuẩn duyệt chặt hơn vì biên lãi ròng mỏng đi — chứng minh trực tiếp trên Simulator).
