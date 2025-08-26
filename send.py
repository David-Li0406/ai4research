import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import json
import yaml
import argparse

def send_email(sender_email, sender_password, recipient_email, subject, body):
    try:
        # Set up the email components
        message = MIMEMultipart()
        message['From'] = sender_email
        message['To'] = recipient_email
        message['Subject'] = subject

        # Attach the email body
        message.attach(MIMEText(body, 'html'))

        # Connect to the SMTP server
        smtp_server = 'smtp.gmail.com'
        smtp_port = 587
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            # Start TLS encryption
            server.starttls()

            # Log in to the email account
            server.login(sender_email, sender_password)

            # Send the email
            server.send_message(message)
            print("Email sent successfully!")

    except Exception as e:
        print(f"Failed to send email. Error: {e}")


def main():
    parser = argparse.ArgumentParser(description="Read a YAML file.")
    parser.add_argument("--config", help="path to the config file")
    args = parser.parse_args()

    with open(args.config, 'r') as f:
        config = yaml.safe_load(f)

    # load email template
    template = ""
    with open(config["template_file"]) as f:
        for line in f.readlines():
            template += line.strip() + "\n"

    # load email address we previously sent to
    sent_email = []
    with open("sent_email_users.txt") as f:
        for line in f.readlines():
            sent_email.append(line.strip())
    
    # send email for each paper
    config_name = config["config_name"]
    from_date = config["from_date"].strftime('%Y-%m-%d')
    to_date = config["to_date"].strftime('%Y-%m-%d')
    paper_list_file = "crawled_data/processed/to_connect_{}_{}_{}_selected.json".format(config_name, from_date, to_date)
    paper_list = json.load(open(paper_list_file, encoding="utf8"))
    for item in paper_list:
        if config["config_name"] == "judge":
            email_body = template.format(item["author"].strip(), item["title"], config["github"], config["website"])
        elif config["config_name"] == "synthesis":
            email_body = template.format(item["author"].strip(), item["title"], config["github"], config["paper_url"])
        # print(config["email"], config["password"], item["email"], config["title"], email_body)
        # exit()
        if item["email"].strip() in sent_email:
            print("already sent to {} before".format(item["email"].strip()))
            continue
        send_email(config["email"], config["password"], item["email"].strip(), config["title"].strip(), email_body)


if __name__ == "__main__":
    main()