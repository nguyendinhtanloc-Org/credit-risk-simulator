# Data Dictionary — Lending Club (2007–2020Q3)

Tài liệu mô tả các trường dữ liệu sử dụng trong dự án, phân loại rõ theo **Leakage Firewall** (`config/features.yaml`).

## 1. Origination-Only Features (Đầu vào Pure Application Scorecard)

| Cột | Kiểu | Mô tả | Ghi chú xử lý |
| :--- | :--- | :--- | :--- |
| `loan_amnt` | Numeric | Số tiền vay được phê duyệt (USD) | Dùng tính Net Profit & làm feature |
| `term` | Categorical | Kỳ hạn vay (`36 months` / `60 months`) | Chuyển sang số tháng (`36` / `60`) |
| `annual_inc` | Numeric | Thu nhập hàng năm khách hàng khai báo (USD) | Xử lý outlier cực đoan khi binning |
| `dti` | Numeric | Tỷ lệ nợ trên thu nhập (Debt-to-Income, %) | Lọc/capping giá trị âm hoặc bất thường |
| `emp_length` | Categorical | Thâm niên công tác (`< 1 year` → `10+ years`) | Tách riêng bin `Missing` |
| `home_ownership` | Categorical | Tình trạng nhà ở (`RENT`, `MORTGAGE`, `OWN`, ...) | Gom nhóm hiếm (`ANY`, `NONE`, `OTHER`) |
| `purpose` | Categorical | Mục đích vay (`debt_consolidation`, `credit_card`, ...) | Dùng cho Risk Matrix & Scorecard |
| `verification_status` | Categorical | Trạng thái xác minh thu nhập | `Verified`, `Source Verified`, `Not Verified` |
| `inq_last_6mths` | Numeric | Số lượt tra cứu tín dụng trong 6 tháng gần nhất | Tín hiệu hành vi tìm vay gấp |
| `revol_util` | Numeric | Tỷ lệ sử dụng hạn mức thẻ tín dụng (%) | Chuyển chuỗi `%` sang float |
| `revol_bal` | Numeric | Tổng dư nợ thẻ tín dụng đang quay vòng (USD) | — |
| `delinq_2yrs` | Numeric | Số lần trễ hạn $\ge 30$ ngày trong 2 năm qua | — |
| `open_acc` | Numeric | Số tài khoản tín dụng đang mở | — |
| `total_acc` | Numeric | Tổng số tài khoản tín dụng trong lịch sử | — |
| `pub_rec` | Numeric | Số bản ghi bất lợi công khai (public derogatory records) | — |
| `pub_rec_bankruptcies` | Numeric | Số lần phá sản được ghi nhận | — |
| `mort_acc` | Numeric | Số tài khoản vay thế chấp nhà | — |
| `fico_range_low` / `high` | Numeric | Điểm FICO tại thời điểm nộp hồ sơ | Tính `fico_avg = (low + high) / 2` |
| `earliest_cr_line` | Date | Tháng mở tài khoản tín dụng đầu tiên | Tính `credit_history_months` tại `issue_d` |

## 2. Internal Benchmark Columns (KHÔNG đưa vào Pure Scorecard)

| Cột | Mô tả | Mục đích sử dụng |
| :--- | :--- | :--- |
| `grade` / `sub_grade` | Hạng tín dụng nội bộ Lending Club (`A` → `G`) | Portfolio Risk Matrix & Benchmark so sánh Gini |
| `int_rate` | Lãi suất khoản vay (%) | Phân tích biên lãi & định giá rủi ro |
| `installment` | Số tiền trả góp hàng tháng (USD) | Đối soát dòng tiền |

## 3. Target & Post-Origination Cashflow Columns (CẤM đưa vào Model)

| Cột | Mô tả | Mục đích sử dụng |
| :--- | :--- | :--- |
| `loan_status` | Trạng thái cuối cùng (`Fully Paid` = 0, `Charged Off`/`Default` = 1) | Tạo biến mục tiêu `is_default` |
| `total_pymnt` | Tổng tiền khách hàng đã thanh toán đến mốc snapshot (USD) | Tính `Net Profit` và `Realized LGD` |
| `total_rec_prncp` | Tổng tiền gốc đã thu hồi (USD) | Đối soát dòng tiền |
| `total_rec_int` | Tổng tiền lãi đã thu hồi (USD) | Đối soát dòng tiền |
| `recoveries` | Tiền thu hồi sau khi đã xóa nợ / Charged Off (USD) | Phân tích thu hồi nợ xấu |
| `last_pymnt_d` | Tháng thanh toán gần nhất | Tính `actual_loan_life_years` cho Cost of Funds |
