## Serpapi
Register and get an API from [Serpapi](https://serpapi.com/)

## Enable Two-Factor Authentication (2FA)

### Enable Two-Factor Authentication (2FA):
* Go to your Google Account Security settings.
* Under the "Signing in to Google" section, click 2-Step Verification and follow the steps to enable it.
*Generate an App Password:

### After enabling 2FA, go back to the "Security" page.
* Under the "Signing in to Google" section, click App Passwords.
* Select an app (e.g., "Mail") and a device (e.g., "Other" or "Python Script").
* Click Generate to create a 16-character app password.

## Create a Config File
Create a config file and fill information for paper crawling and email sending, including the serpapi key and 16-character email password

## Crawl, Filter then Send
Run:
```
python crawl.py --config config.yaml
# launch filter.html to fill author-email information and filter irrelevant papers
# write a email template, like email_template/template_judge.txt
python send.py --config config.yaml
```