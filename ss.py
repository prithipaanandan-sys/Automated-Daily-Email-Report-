from datetime import datetime, timedelta
import time
import pandas as pd
import schedule
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

sender_email = "prithipaa813@gmail.com"
receiver_email = "prithipaanandan@gmail.com"
smtp_server = "smtp.gmail.com"
smtp_port = 587
sender_password = "moiu jsya hgkt mdmf"


def report_generation_auto():
  # 1. Current CSV file-a read panrom
  report_csv = pd.read_csv("supplier_data.csv")

  # Today date and Yesterday date compute panrom
  today_date = datetime.now().strftime("%d.%m.%Y")
  yesterday_date = (datetime.now() - timedelta(days=1)).strftime("%d.%m.%Y")

  report_csv["Report_Date"] = today_date

  # Current day summary
  current_summary = (
      report_csv.groupby(["Report_Date", "Supplier", "Status"])
      .agg(Product_Count=("Product", "count"))
      .reset_index()
  )

  # 2. History file iruntha read panrom
  try:
    history_df = pd.read_csv("supplier_history_report.csv")
    # Today date already iruntha remove panrom 
    history_df = history_df[history_df["Report_Date"] != today_date]
    combined_summary = pd.concat([history_df, current_summary])
  except FileNotFoundError:
    combined_summary = current_summary

  # History-a save panrom
  combined_summary.to_csv("supplier_history_report.csv", index=False)

  # 3.after - PIVOT TABLE: Dates-a columns-ah maathrom
  pivot_df = combined_summary.pivot_table(
      index=["Supplier", "Status"],
      columns="Report_Date",
      values="Product_Count",
      fill_value=0,
  ).reset_index()

#  yesterday and today colm haa set pannum
  cols_to_keep = ["Supplier", "Status"]
  if yesterday_date in pivot_df.columns:
    cols_to_keep.append(yesterday_date)
  if today_date in pivot_df.columns:
    cols_to_keep.append(today_date)

  # Oru vela yesterday date innum history-la illana, irukra available date columns-a eduthukum
  if len(cols_to_keep) > 2:
    pivot_df = pivot_df[cols_to_keep]

  return pivot_df


def generate_html_table(pivot_df):
  today_str = datetime.now().strftime("%d.%m.%Y")

  date_columns = [
      col for col in pivot_df.columns if col not in ["Supplier", "Status"]
  ]

  html = f"""
        <html>
        <head>
        <style>
            body {{ font-family: Arial, sans-serif; color: #333; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 15px; background-color: #fff; }}
            th, td {{ border: 1px solid #d3d3d3; padding: 10px; text-align: center; font-size: 14px; }}
            th {{ background-color: #e9ecef; color: #333; }}
            .report-title {{ background-color: #f8f9fa; padding: 10px; text-align: center; font-weight: bold; border: 1px solid #d3d3d3; font-size: 16px; }}
            td:first-child, td:nth-child(2) {{ text-align: left; font-weight: 500; }}
        </style>
        </head>
        <body>
        <div class="report-title">Report as on {today_str}</div>
        <table> 
        <tr>
            <th>Supplier</th>
            <th>Status</th>
    """

  # Dynamic date headers 
  for date_col in date_columns:
    html += f"<th>{date_col}</th>"

  html += "</tr>"

  # Table rows add panrom
  for _, row in pivot_df.iterrows():
    html += f"""
            <tr>
                <td>{row['Supplier']}</td>
                <td>{row['Status']}</td>
    """
    for date_col in date_columns:
      html += f"<td>{row[date_col]}</td>"

    html += "</tr>"

  html += """
        </table>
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
  message["Subject"] = f"Supplier Daily Comparison Report - {today}"
  message.attach(MIMEText(html_content, "html"))

  try:
    server = smtplib.SMTP(smtp_server, smtp_port)
    server.starttls()
    server.login(sender_email, sender_password)
    server.sendmail(sender_email, receiver_email, message.as_string())
    server.quit()
    print("Success: Comparison report email sent successfully!")
  except Exception as e:
    print(f"Error: Report email is {e}")


if __name__ == "__main__":
  report_generation_email_send()