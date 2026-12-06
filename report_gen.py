import pandas as pd
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
# from email.mime.base import MIMEBase
from datetime import datetime
import schedule
import time

sender_email='prithipaa813@gmail.com'
receiver_email='prithipaanandan@gmail.com'
smtp_server='smtp.gmail.com'
smtp_port=587
# sender password-ku
#   1. we create an password [in chrome-myaccount.google.com/apppasswords]
#   2. appname= any name [Reportscript], 
#   3. they give an 16 letter password and copy paste in sender password.
sender_password='moiu jsya hgkt mdmf'


def report_generation_auto():
    # upload csv file
    report_csv=pd.read_csv('supplier_data.csv')
    summary = report_csv.groupby(['Supplier', 'Status']).agg(
        Product_Count=('Product', 'count'),
        Service_Count=('Service', 'count')
    ).reset_index()
    return summary


def generate_html_table(summary_report):
    today=datetime.now().strftime('%d-%b-%y')

    html=f"""

        <html>
        <body>
        <h2> Daily Supplier Report - {today} </h2>
        <table> <tr>
            <th>Supplier</th>
            <th>Status</th>
            <th>Product</th>
            <th>Service</th>
        </tr>
"""
    for _,row in summary_report.iterrows():
        html +=f"""
            <tr>
                <td>{row['Supplier']}</td>
                <td>{row['Status']}</td>
                <td>{row['Product_Count']}</td>
                <td>{row['Service_Count']}</td>
            </tr>
"""

    html +="""
        </table>
        </body>
        </html>
"""
    return html

# Email send Process
def report_generation_email_send():
    # data process
    summary_df=report_generation_auto()

    # html table generate
    html_content=generate_html_table(summary_df)

    # email message setup process
    today=datetime.now().strftime('%d-%b-%y')
    message=MIMEMultipart()
    message['From']=sender_email
    message['To']=receiver_email
    message['Subject']=f'Daily Supplier Report - {today}'
    message.attach(MIMEText(html_content,'html'))

    # send the email
    try:
        server=smtplib.SMTP(smtp_server,smtp_port)
        server.starttls()
        server.login(sender_email,sender_password)
        server.sendmail(sender_email,receiver_email,message.as_string())
        server.quit()
        print('Success: Report email sent successfully')
    except Exception as e:
        print(f'Error: Report email is {e}')

if __name__=='__main__':
# this one we use for every time send the mail
    # schedule.every(1).minutes.do(report_generation_email_send)
    # while True:
    #     schedule.run_pending()
    #     time.sleep(1)

#  one time send the mail
    report_generation_email_send()