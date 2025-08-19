import mysql.connector
import pandas as pd
from mysql.connector import Error
from datetime import datetime

from datetime import timedelta

now = datetime.now()
one_week_ago = now - timedelta(days=7)


page_source_ids = [
    1, 2, 3, 4
]

page_names = {
    1: "fillin1",
    2: "fillin2",
    3: "fillin3",
    4: "fillin4"
}

def format_duration(td):
    if pd.isnull(td):
        return "-"
    days = td.days
    hours, rem = divmod(td.seconds, 3600)
    minutes = rem // 60
    return f"{days} gün, {hours} saat, {minutes} dakika" if days > 0 else f"{hours} saat, {minutes} dakika"


try:
    conn = mysql.connector.connect(
        host="",
        user="",
        password="",
        database=""
    )
    cursor = conn.cursor()

    format_strings = ','.join(['%s'] * len(page_source_ids))
    query = f"""
        SELECT 
            c.id,
            c.parent_comment,
        p.page_source_id,
        c.text,
        c.created_at,
        u.commentator
        FROM comments c
        JOIN pages p ON c.page_id = p.id
        JOIN users u ON c.user_id = u.id
        WHERE p.page_source_id IN ({format_strings})
        ORDER BY p.page_source_id, c.created_at

    """
    cursor.execute(query, page_source_ids)
    rows = cursor.fetchall()

    df = pd.DataFrame(rows, columns=["id", "parent_comment", "page_source_id", "text", "created_at", "commentator"])

    df["created_at"] = pd.to_datetime(df["created_at"])
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["page_name"] = df["page_source_id"].map(page_names)

    df_last_week = df[df["created_at"] >= one_week_ago]


#-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------#

    stats = []

    for page_id in sorted(df["page_source_id"].unique()):
        page_df = df[df["page_source_id"] == page_id]  
        last_week_df = df_last_week[df_last_week["page_source_id"] == page_id]

        page_id = int(page_id)

        total_comments = len(page_df[page_df["commentator"] != 1])

        total_comments_last_week = len(last_week_df[last_week_df["commentator"] != 1])

        instructor_replies = page_df[(page_df["parent_comment"].notnull()) & (page_df["commentator"] == 1)]
        parents_with_replies = instructor_replies["parent_comment"].unique()
        num_answered = len(parents_with_replies)

        instructor_replies_last_week = last_week_df[(last_week_df["parent_comment"].notnull()) & (last_week_df["commentator"] == 1)]
        parents_with_replies_last_week = instructor_replies_last_week["parent_comment"].unique()
        num_answered_last_week = len(parents_with_replies_last_week)

        candidate_unanswered = page_df[
            (page_df["commentator"] != 1) &
            (~page_df["id"].isin(parents_with_replies))
        ]

        filtered = candidate_unanswered[
            ~candidate_unanswered["text"].str.contains("teşekkür|iyi çalış|:\\)|:", case=False, na=False)
        ]


        final_unanswered = []

        for _, row in filtered.iterrows():
            comment_id = row["id"]

            child_replies = page_df[
                (page_df["parent_comment"] == comment_id) &
                (page_df["commentator"] != 1)
            ]

            if not child_replies.empty:
                if any("?" not in str(txt) for txt in child_replies["text"]):
                    continue 

            final_unanswered.append(row)

        unanswered = pd.DataFrame(final_unanswered)

        num_unanswered = len(unanswered)

        candidate_unanswered_last_week = last_week_df[
            (last_week_df["commentator"] != 1) &
            (~last_week_df["id"].isin(parents_with_replies_last_week))
        ]


        filtered_last_week = candidate_unanswered_last_week[
            ~candidate_unanswered_last_week["text"].str.contains("teşekkür|iyi çalış|:\\)|:", case=False, na=False)
        ]

        final_unanswered_last_week = []

        for _, row in filtered_last_week.iterrows():
            comment_id = row["id"]


            child_replies = last_week_df[
                (last_week_df["parent_comment"] == comment_id) &
                (last_week_df["commentator"] != 1)
            ]

            if not child_replies.empty:
                if any("?" not in str(txt) for txt in child_replies["text"]):
                    continue  

            final_unanswered_last_week.append(row)

        unanswered_last_week = pd.DataFrame(final_unanswered_last_week)
        num_unanswered_last_week = len(unanswered_last_week)


        response_times = []
        for parent_id in parents_with_replies:
            parent_row = page_df[page_df["id"] == parent_id]
            child_rows = page_df[(page_df["parent_comment"] == parent_id) & (page_df["commentator"] == 1)]

            if not parent_row.empty and not child_rows.empty:
                parent_time = parent_row.iloc[0]["created_at"]
                first_reply_time = child_rows["created_at"].min()
                delay = (first_reply_time - parent_time).total_seconds()
                response_times.append(delay)

        if response_times:
            avg_response = pd.to_timedelta(sum(response_times) / len(response_times), unit="s")
        else:
            avg_response = pd.NaT

        response_times_last_week = []
        for parent_id in parents_with_replies_last_week:
            parent_row = page_df[page_df["id"] == parent_id]
            child_rows = last_week_df[(last_week_df["parent_comment"] == parent_id) & (last_week_df["commentator"] == 1)]

            if not parent_row.empty and not child_rows.empty:
                parent_time = parent_row.iloc[0]["created_at"]
                first_reply_time = child_rows["created_at"].min()
                delay = (first_reply_time - parent_time).total_seconds()
                response_times_last_week.append(delay)

        if response_times_last_week:
            avg_response_last_week = pd.to_timedelta(sum(response_times_last_week) / len(response_times_last_week), unit="s")
        else:
            avg_response_last_week = pd.NaT


        stats.append({
            "Page Source ID": page_id,
            "Page Name": page_names.get(page_id),
            "KAÇ YORUM GELMİŞ": total_comments,
            "KAÇ YORUMA CEVAP VERİLMİŞ": num_answered,
            "KAÇ YORUM CEVAP ALMAMIŞ": num_unanswered, 
            "ORTALAMA CEVAP VERME SÜRESİ": format_duration(avg_response),
            "GEÇEN HAFTA\nKAÇ YORUM GELMİŞ": total_comments_last_week,
            "GEÇEN HAFTA\nKAÇ YORUMA CEVAP\nVERİLMİŞ": num_answered_last_week,
            "GEÇEN HAFTA\nKAÇ YORUM CEVAP ALMAMIŞ": num_unanswered_last_week,
            "GEÇEN HAFTA\nORTALAMA CEVAP\nVERME SÜRESİ": format_duration(avg_response_last_week),
        })

    stats_df = pd.DataFrame(stats)

    total_pages = len(stats_df)
    total_comments_all = stats_df["KAÇ YORUM GELMİŞ"].sum()
    total_answered_all = stats_df["KAÇ YORUMA CEVAP VERİLMİŞ"].sum()
    total_uns_all = stats_df["KAÇ YORUM CEVAP ALMAMIŞ"].sum()

    all_response_times = []

    for page_id in df["page_source_id"].unique():
        page_df = df[df["page_source_id"] == page_id]

        instructor_replies = page_df[(page_df["parent_comment"].notnull()) & (page_df["commentator"] == 1)]
        parents_with_replies = instructor_replies["parent_comment"].unique()

        for parent_id in parents_with_replies:
            parent_row = page_df[page_df["id"] == parent_id]
            if parent_row.empty:
                continue
            parent_time = parent_row.iloc[0]["created_at"]

            reply_times = page_df[(page_df["parent_comment"] == parent_id) & (page_df["commentator"] == 1)]["created_at"]
            if reply_times.empty:
                continue
            first_reply_time = reply_times.min()
            all_response_times.append((first_reply_time - parent_time).total_seconds())

    if all_response_times:
        overall_avg_delay = pd.to_timedelta(sum(all_response_times) / len(all_response_times), unit="s")
    else:
        overall_avg_delay = pd.NaT


    summary_row = pd.DataFrame([{
        "Page Source ID": "",
        "Page Name": "TOPLAM",
        "KAÇ YORUM GELMİŞ": total_comments_all,
        "KAÇ YORUMA CEVAP VERİLMİŞ": total_answered_all,
        "KAÇ YORUM CEVAP ALMAMIŞ": total_uns_all, 
        "ORTALAMA CEVAP VERME SÜRESİ": format_duration(overall_avg_delay),
        "GEÇEN HAFTA\nKAÇ YORUM GELMİŞ": stats_df["GEÇEN HAFTA\nKAÇ YORUM GELMİŞ"].sum(),
        "GEÇEN HAFTA\nKAÇ YORUMA CEVAP\nVERİLMİŞ": stats_df["GEÇEN HAFTA\nKAÇ YORUMA CEVAP\nVERİLMİŞ"].sum(),
        "GEÇEN HAFTA\nKAÇ YORUM CEVAP ALMAMIŞ": stats_df["GEÇEN HAFTA\nKAÇ YORUM CEVAP ALMAMIŞ"].sum(),
        "GEÇEN HAFTA\nORTALAMA CEVAP\nVERME SÜRESİ": "", 
    }])

    stats_df = pd.concat([stats_df, summary_row], ignore_index=True)



#-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------#

    answered = df[df["id"].isin(
        df[(df["parent_comment"].notnull()) & (df["commentator"] == 1)]["parent_comment"].unique()
    )]

    answered = answered.sort_values("created_at", ascending=False).head(3)

    latest_3_data = []

    for _, row in answered.iterrows():
        comment_id = row["id"]
        question_text = row["text"]
        question_time = row["created_at"]

        replies = df[(df["parent_comment"] == comment_id) & (df["commentator"] == 1)]
        if not replies.empty:
            first_reply = replies.sort_values("created_at").iloc[0]
            reply_text = first_reply["text"]
            reply_time = first_reply["created_at"]
            delay = reply_time - question_time

            latest_3_data.append({
                "Soru ID": comment_id,
                "Soru Metni": question_text,
                "Soru Tarihi": question_time,
                "İlk Cevap Metni": reply_text,
                "Cevap Tarihi": reply_time,
                "Cevaplama Süresi": format_duration(delay)
            })


    avg_delay = pd.to_timedelta(
        sum([(r["Cevap Tarihi"] - r["Soru Tarihi"]).total_seconds() for r in latest_3_data]) / len(latest_3_data),
        unit="s"
    ) if latest_3_data else pd.NaT

    latest_df = pd.DataFrame(latest_3_data)
    summary_row = pd.DataFrame([{
        "Soru ID": "",
        "Soru Metni": "",
        "Soru Tarihi": "",
        "İlk Cevap Metni": "",
        "Cevap Tarihi": "ORTALAMA",
        "Cevaplama Süresi": format_duration(avg_delay)
    }])

    final_df = pd.concat([latest_df, summary_row], ignore_index=True)



#-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------#


    with pd.ExcelWriter("35.xlsx", engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="All Comments", index=False)
        stats_df.to_excel(writer, sheet_name="Stats", index=False)
        final_df.to_excel(writer, sheet_name="Latest 3 Answered", index=False)


#-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------#

    print("✅ Yaşasın")

except Error as e:
    print("❌", e)

finally:
    if cursor:
        cursor.close()
    if conn:
        conn.close()

