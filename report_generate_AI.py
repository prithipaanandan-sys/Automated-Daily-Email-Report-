from datetime import datetime, timedelta
import time
import pandas as pd
import schedule
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from google import genai  # Import Gemini SDK
import os
from dotenv import load_dotenv

load_dotenv()

sender_email = "prithipaa813@gmail.com"
receiver_email = "prithipaanandan@gmail.com"
smtp_server = "smtp.gmail.com"
smtp_port = 587
sender_password = "moiu jsya hgkt mdmf"

# Initialize Gemini Client (Make sure GEMINI_API_KEY is set in your environment variables)
client = genai.Client(api_key='GEMINI_API_KEY')


def report_generation_auto():
    # 1. create CSV file
    report_csv = pd.read_csv("supplier_data.csv")

    # Today date and Yesterday date 
    today_date = datetime.now().strftime("%d.%m.%Y")
    yesterday_date = (datetime.now() - timedelta(days=1)).strftime("%d.%m.%Y")

    report_csv["Report_Date"] = today_date

    # Current day summary
    current_summary = (
        report_csv.groupby(["Report_Date", "Supplier", "Status"])
        .agg(Product_Count=("Product", "count"))
        .reset_index()
    )

    # 2. History file read 
    try:
        history_df = pd.read_csv("supplier_history_report.csv")
        history_df = history_df[history_df["Report_Date"] != today_date]
        combined_summary = pd.concat([history_df, current_summary])
    except FileNotFoundError:
        combined_summary = current_summary

    # we save the History 
    combined_summary.to_csv("supplier_history_report.csv", index=False)

    # 3. PIVOT TABLE: Dates changes into columns 
    pivot_df = combined_summary.pivot_table(
        index=["Supplier", "Status"],
        columns="Report_Date",
        values="Product_Count",
        fill_value=0,
    ).reset_index()

    cols_to_keep = ["Supplier", "Status"]
    if yesterday_date in pivot_df.columns:
        cols_to_keep.append(yesterday_date)
    if today_date in pivot_df.columns:
        cols_to_keep.append(today_date)

    if len(cols_to_keep) > 2:
        pivot_df = pivot_df[cols_to_keep]

    return pivot_df


# Function  generate the LLM insights based on date columns
def generate_llm_insights(pivot_df):
    try:
        data_string = pivot_df.to_string(index=False)

        prompt = f"""
You are an expert Supply Chain and Inventory Data Analyst.

Analyze the following supplier status comparison report across different dates:

{data_string}

Generate a concise executive summary with exactly 4 numbered key insights.

STRICT FORMAT:

1. Trend Analysis
Give a short and easy-to-understand explanation of the major increases,
decreases, spikes, or drops in the data. Mention important dates or numbers
when useful.

2. Critical Supplier Status
Give a short explanation of the supplier statuses that need attention.
Clearly explain why the status is important based on the data.

3. Key Business Insight
Give a short explanation of what the observed supplier trends mean for
warehouse operations, inventory availability, or supply chain performance.

4. Recommended Action
Give a short and practical action that the supply chain team can take
based on the observed data.

IMPORTANT RULES:

- Every topic MUST contain understandable content.
- Each topic should contain approximately 1-3 short sentences.
- Use simple and professional language.
- Use exactly four numbered sections: 1., 2., 3., 4.
- Do NOT use bold formatting.
- Do NOT use asterisks (*) anywhere in the response.
- Do NOT use bullet points.
- Do NOT use hyphens (-) as bullets.
- Leave one blank line between each numbered topic.
- Do not repeat the same information.
- Mention specific dates, counts, or percentages when useful.
- Do not invent information that is not present in the data.
- If no significant change is found, clearly state that no significant change was observed.
- Return ONLY the four numbered insights.

Example:

1. Trend Analysis

Supplier approvals increased from 120 to 145, but later dropped to 110. This indicates a noticeable change in supplier performance across the reporting dates.

2. Critical Supplier Status

Delayed suppliers increased from 5 to 20. This needs attention because continued supplier delays may affect inventory availability.

3. Key Business Insight

The rise in delayed suppliers may create pressure on warehouse stock levels. Monitoring supplier performance can help reduce potential inventory shortages.

4. Recommended Action

Review the suppliers with increasing delays and follow up on pending deliveries. Prioritize suppliers linked to critical inventory items.
"""

        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt
        )

        return response.text

    except Exception as e:
        print(f"Warning: AI Insights skipped due to server error: {e}")
        return (
            "1. Status Notice\n\n"
            "AI insights are temporarily unavailable. "
            "Please refer to the supplier status table below."
        )


def generate_html_table(pivot_df):
    today_str = datetime.now().strftime("%d.%m.%Y")
    date_columns = [
        col for col in pivot_df.columns if col not in ["Supplier", "Status"]
    ]

    # Get LLM insights
    ai_insights = generate_llm_insights(pivot_df)

    html = f"""
        <html>
        <head>
        <meta charset="UTF-8">
        </head>
        <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6; padding: 20px;">
        
        <!-- Report Title -->
        <div style="text-align: center; font-weight: bold; font-size: 24px; color: #2c3e50; margin-bottom: 25px;">
            Report as on {today_str}
        </div>
        
        <!-- Data Table with Inline CSS for Borders and Box -->
        <table style="border-collapse: collapse; width: 100%; margin-top: 15px; margin-bottom: 25px; background-color: #fff; border: 1px solid #d3d3d3;"> 
        <tr>
            <th style="border: 1px solid #d3d3d3; padding: 12px; text-align: left; padding-left: 20px; font-size: 14px; background-color: #2c3e50; color: #ffffff; font-weight: bold;">Supplier</th>
            <th style="border: 1px solid #d3d3d3; padding: 12px; text-align: left; padding-left: 20px; font-size: 14px; background-color: #2c3e50; color: #ffffff; font-weight: bold;">Status</th>
    """

    for date_col in date_columns:
        html += f'<th style="border: 1px solid #d3d3d3; padding: 12px; text-align: center; font-size: 14px; background-color: #2c3e50; color: #ffffff; font-weight: bold;">{date_col}</th>'

    html += "</tr>"

    for _, row in pivot_df.iterrows():
        html += f"""
            <tr>
                <td style="border: 1px solid #d3d3d3; padding: 12px; text-align: left; padding-left: 20px; font-size: 14px; font-weight: 500;">{row['Supplier']}</td>
                <td style="border: 1px solid #d3d3d3; padding: 12px; text-align: left; padding-left: 20px; font-size: 14px; font-weight: 500;">{row['Status']}</td>
        """
        for date_col in date_columns:
            html += f'<td style="border: 1px solid #d3d3d3; padding: 12px; text-align: center; font-size: 14px;">{row[date_col]}</td>'

        html += "</tr>"

    html += f"""
        </table>

        <!-- Key Insights Section with Box Styling -->
        <div style="background-color: #f4f6f7; padding: 20px; margin-top: 25px; border-left: 6px solid #2980b9; border-radius: 6px;">
            <h3 style="margin-top: 0; color: #2c3e50; font-size: 18px; margin-bottom: 12px;">Key Insights</h3>
            <div style="font-size: 14px; color: #444;font-weight: bold; line-height: 1.6;">
                {ai_insights.replace(chr(10), '<br>')}
            </div>
        </div>

        </body>
        </html>
    """
    return html

# Email send Process
def report_generation_email_send():
    pivot_df = report_generation_auto()
    html_content = generate_html_table(pivot_df)

    today = datetime.now().strftime("%d-%b-%y")
    message = MIMEMultipart()
    message["From"] = sender_email
    message["To"] = receiver_email
    message["Subject"] = f"Supplier Daily Comparison Report with AI Insights - {today}"
    message.attach(MIMEText(html_content, "html"))

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, receiver_email, message.as_string())
        server.quit()
        print(
            "Success: Comparison report with AI insights email sent successfully!"
        )
    except Exception as e:
        print(f"Error: Report email is {e}")

# schdule every day
schedule.every().day.at("08:00").do(report_generation_email_send)


if __name__ == "__main__":
    print("Scheduler is running. Waiting for 8:00 AM daily trigger to send the report...")
while True:
    schedule.run_pending()
    time.sleep(1)