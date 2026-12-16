# ==================================================
# 00. 匯入模組
# ==================================================

import pandas as pd
import sqlite3
import re
from datetime import datetime
import json


# ==================================================
# 01. 共用函式定義
# ==================================================

# STD-03 日期標準化函式
def clean_date(value):

    # 如果原本就是空值
    if pd.isna(value):
        return None

    value = str(value).strip()

    # 民國年轉換為西元年
    if re.fullmatch(r"\d{3}[/.]\d{1,2}[/.]\d{1,2}", value):
        parts = re.split(r"[/.]", value)
        year = int(parts[0]) + 1911
        value = f"{year}/{parts[1]}/{parts[2]}"

    # 嘗試不同的日期格式
    formats = [
        "%Y/%m/%d",
        "%Y-%m-%d",
        "%Y%m%d"
    ]

    for fmt in formats:
        try:
            date = datetime.strptime(value, fmt)
            return date.strftime("%Y-%m-%d")
        except ValueError:
            continue

    # 所有格式皆無法解析
    return None

# STD-04 性別標準化函式
def clean_gender(value):
    if pd.isna(value):
        return "U"

    value = str(value).strip().lower()

    if value in ["m", "男", "1", "male"]:
        return "M"
    elif value in ["f", "女", "2", "female"]:
        return "F"
    else:
        return "U"

# STD-05 城市標準化函式
def clean_city(value):
    if pd.isna(value):
        return "未知"

    value = str(value).strip().lower()

    city_map = {
        "台北": "臺北市",
        "台北市": "臺北市",
        "臺北市": "臺北市",
        "taipei": "臺北市",
        "tpe": "臺北市",

        "新北": "新北市",
        "新北市": "新北市",
        "new taipei": "新北市",

        "桃園": "桃園市",
        "桃園市": "桃園市",
        "taoyuan": "桃園市",

        "台中": "臺中市",
        "台中市": "臺中市",
        "臺中市": "臺中市",
        "taichung": "臺中市",

        "台南": "臺南市",
        "台南市": "臺南市",
        "臺南市": "臺南市",
        "tainan": "臺南市",

        "高雄": "高雄市",
        "高雄市": "高雄市",
        "kaohsiung": "高雄市"
    }

    return city_map.get(value, "未知")

# 會員等級標準化函式
def clean_member_level(value):
    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    level_map = {
        "一般": "一般",
        "silver": "銀卡",
        "銀卡": "銀卡",
        "gold": "金卡",
        "金卡": "金卡"
    }

    return level_map.get(value, None)

# 會員去重識別鍵
def get_member_key(row):

    # 優先使用有效手機
    if pd.notna(row["phone"]):
        return "phone:" + row["phone"]

    # 沒有有效手機時，使用有效 Email
    elif pd.notna(row["email"]):
        return "email:" + row["email"]

    # 兩者都沒有，使用原始列索引避免去重
    else:
        return "row:" + str(row.name)

# ==================================================
# 1-1 資料盤點
# ==================================================

# ---------- CRM 會員資料 ----------

print("\n===== CRM 會員資料盤點 =====")

# 讀取 CRM 會員資料
df = pd.read_csv("level1/crm_members.csv", dtype=str)

# 查看前五筆資料
print(df.head())

# 查看所有欄位名稱
print("欄位名稱：", df.columns.tolist())

# 查看資料筆數
print("資料筆數：", len(df))

# 查看欄位數量
print("欄位數量：", len(df.columns))

# 查看資料基本資訊
df.info()


# ---------- SQLite 門市資料 ----------

print("\n===== 門市資料盤點 =====")

# 建立 SQLite 資料庫連線
conn = sqlite3.connect("level1/pos.db")

# 讀取 stores 資料表
stores = pd.read_sql_query("SELECT * FROM stores", conn)

# 關閉資料庫連線
conn.close()

# 查看前五筆資料
print(stores.head())

# 查看所有欄位名稱
print("欄位名稱：", stores.columns.tolist())

# 查看資料筆數
print("資料筆數：", len(stores))

# 查看欄位數量
print("欄位數量：", len(stores.columns))

# 查看資料基本資訊
stores.info()


# ==================================================
# 1-2 資料剖析
# ==================================================

print("\n===== 1-2 資料剖析 =====")


# ---------- Q1 原始資料筆數 ----------

q1 = len(df)

print("Q1 原始資料筆數：", q1)


# ---------- Q2 完全相同的重複列 ----------

q2 = df.duplicated().sum()

print("Q2 重複列數量：", q2)

# 移除完全相同的重複列
df = df.drop_duplicates()

print("去重後資料筆數：", len(df))


# ---------- 空值數與空值率 ----------

# 計算各欄位空值數
null_count = df.isna().sum()

# 計算各欄位空值率
null_rate = (df.isna().mean() * 100).round(2)

# 整理成表格
null_report = pd.DataFrame({
    "空值數": null_count,
    "空值率(%)": null_rate
})

print("\n===== 空值統計 =====")
print(null_report)


# ---------- 原始值統計 ----------

print("\n===== 原始值統計 =====")

print("性別：", df["gender"].unique())
print("城市：", df["city"].unique())
print("會員等級：", df["member_level"].unique())


# ---------- Q3 Email 格式驗證 ----------

# 去除前後空白並轉為小寫
email_clean = df["email"].str.strip().str.lower()

# STD-02 Email 格式標準
email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

# 找出有值但格式無效的 Email
invalid_email = (
    email_clean.notna()
    & ~email_clean.str.fullmatch(email_pattern, na=False)
)

q3 = invalid_email.sum()

print("\n===== Email 格式驗證 =====")
print("Q3 無效 Email 筆數：", q3)


# ---------- Q4 手機格式驗證 ----------

# 移除所有非數字字元
phone_clean = df["phone"].str.replace(r"\D", "", regex=True)

# 將開頭的 886 替換為 0
phone_clean = phone_clean.str.replace(r"^886", "0", regex=True)

# STD-01 手機格式標準
phone_pattern = r"^09[0-9]{8}$"

# 找出有值但格式無效的手機
invalid_phone = (
    df["phone"].notna()
    & ~phone_clean.str.fullmatch(phone_pattern, na=False)
)

q4 = invalid_phone.sum()

print("\n===== 手機格式驗證 =====")
print("Q4 無效手機筆數：", q4)


# ---------- Q5 生日格式驗證 ----------

# 套用日期標準化函式
birthday_clean = df["birthday"].apply(clean_date)

# 找出有值但無法解析的生日
invalid_birthday = (
    df["birthday"].notna()
    & birthday_clean.isna()
)

q5 = invalid_birthday.sum()

print("\n===== 生日格式驗證 =====")
print("Q5 無效生日筆數：", q5)


# ---------- Q6 入會日期檢查 ----------

# 套用日期標準化函式
join_date_clean = df["join_date"].apply(clean_date)

# 資料匯出日期
export_date = pd.Timestamp("2026-11-30")

# 將標準化後的日期轉為日期型別
join_dates = pd.to_datetime(join_date_clean)

# 找出晚於匯出日的資料
invalid_join_date = join_dates > export_date

q6 = invalid_join_date.sum()

print("\n===== 入會日期檢查 =====")
print("Q6 入會日晚於匯出日：", q6)

# ==================================================
# 1-3 標準化與去重
# ==================================================

print("\n===== 1-3 標準化與去重 =====")

# 複製會員資料，保留原始資料剖析結果
df_clean = df.copy()

# STD-01 手機標準化
df_clean["phone"] = phone_clean.mask(invalid_phone)

# STD-02 Email 標準化
df_clean["email"] = email_clean.mask(invalid_email)

# STD-03 日期標準化
df_clean["birthday"] = birthday_clean
df_clean["join_date"] = join_date_clean

# STD-04 性別標準化
df_clean["gender"] = df_clean["gender"].apply(clean_gender)

# STD-05 城市標準化
df_clean["city"] = df_clean["city"].apply(clean_city)

# 會員等級標準化
df_clean["member_level"] = df_clean["member_level"].apply(
    clean_member_level
)

# 查看標準化結果
print("\n===== 標準化結果 =====")
print(df_clean.head())

print("性別：", df_clean["gender"].unique())
print("城市：", df_clean["city"].unique())
print("會員等級：", df_clean["member_level"].unique())

print("目前資料筆數：", len(df_clean))

# ---------- Q7 同一人重複註冊去重 ----------

# 建立會員去重識別鍵
df_clean["dedup_key"] = df_clean.apply(
    get_member_key, axis=1
)

# 依照入會日期、會員編號排序
df_clean = df_clean.sort_values(
    by=["join_date", "member_id"],
    ascending=True
)

# 記錄去重前筆數
before_count = len(df_clean)

# 依照會員識別鍵去重
df_final = df_clean.drop_duplicates(
    subset=["dedup_key"],
    keep="first"
)

# 移除暫時使用的識別鍵欄位
df_final = df_final.drop(columns=["dedup_key"])

# Q7 最終會員數
q7 = len(df_final)

print("\n===== 會員去重結果 =====")
print("去重前會員數：", before_count)
print("移除重複註冊會員數：", before_count - q7)
print("Q7 最終會員數：", q7)

# ---------- 輸出乾淨的會員資料 ----------

df_final.to_csv(
    "work/crm_members_clean.csv",
    index=False,
    encoding="utf-8-sig"
)

print("乾淨的會員資料已輸出")

# ==================================================
# 1-5 簡單分析
# ==================================================

print("\n===== 1-5 簡單分析 =====")


# ---------- 各城市會員數 ----------

member_count = df_final.groupby("city").size().reset_index(
    name="會員數"
)

print("\n===== 各城市會員數 =====")
print(member_count)


# ---------- 各城市營業中門市數 ----------

# 複製門市資料
stores_clean = stores.copy()

# 統一門市城市名稱
stores_clean["city"] = stores_clean["city"].apply(clean_city)

# 篩選營業中門市
open_stores = stores_clean[stores_clean["status"] == "OPEN"]

# 統計各城市營業中門市數
store_count = open_stores.groupby("city").size().reset_index(
    name="營業中門市數"
)

print("\n===== 各城市營業中門市數 =====")
print(store_count)


# ---------- 合併統計結果 ----------

analysis = pd.merge(
    member_count,
    store_count,
    on="city",
    how="outer"
)

# 將空值補為 0，並轉為整數
analysis["會員數"] = analysis["會員數"].fillna(0).astype(int)

analysis["營業中門市數"] = analysis["營業中門市數"].fillna(0).astype(int)

# 計算每店平均會員數
analysis["每店平均會員數"] = (
    analysis["會員數"]
    / analysis["營業中門市數"].replace(0, float("nan"))
).round(1)

# 修改城市欄位名稱
analysis = analysis.rename(columns={"city": "城市"})

print("\n===== 各城市分析結果 =====")
print(analysis)


# ---------- Q8 臺北市會員數 ----------

q8 = analysis.loc[
    analysis["城市"] == "臺北市", "會員數"
].iloc[0]

print("\nQ8 臺北市會員數：", q8)


# ---------- Q9 高雄市每店平均會員數 ----------

q9 = analysis.loc[
    analysis["城市"] == "高雄市", "每店平均會員數"
].iloc[0]

print("Q9 高雄市每店平均會員數：", q9)

# ==================================================
# 02. 答案彙整與輸出
# ==================================================

answers = {
    "Q1": int(q1),
    "Q2": int(q2),
    "Q3": int(q3),
    "Q4": int(q4),
    "Q5": int(q5),
    "Q6": int(q6),
    "Q7": int(q7),
    "Q8": int(q8),
    "Q9": float(q9)
}

# 輸出 JSON 答案檔案
with open("work/answers_level1.json", "w", encoding="utf-8") as f:
    json.dump(answers, f, ensure_ascii=False, indent=4)

print("\n===== 答案彙整 =====")
print(answers)
print("answers_level1.json 已成功輸出")