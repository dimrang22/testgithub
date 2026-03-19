import smtplib
import dns.resolver
import os
import random
import string
import time
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from concurrent.futures import ThreadPoolExecutor

# --- الإعدادات ---
DELAY_BETWEEN_EMAILS = 0.001 
MAX_THREADS = 50 

def generate_random_string(match):
    """ وظيفية لتوليد النصوص العشوائية بناءً على التاغ """
    min_len = int(match.group(1))
    max_len = int(match.group(2))
    types = match.group(3)
    
    length = random.randint(min_len, max_len)
    chars = ""
    if 'a' in types: chars += string.ascii_lowercase
    if 'A' in types: chars += string.ascii_uppercase
    if 'N' in types: chars += string.digits
    
    return ''.join(random.choice(chars) for _ in range(length))

def process_placeholders(text, domain):
    """ تعويض [domain] والتاغات العشوائية """
    # تعويض الدومين
    text = text.replace("[domain]", domain)
    # تعويض التاغات العشوائية مثل [4_4_aAN]
    pattern = r'\[(\d+)_(\d+)_([aAN]+)\]'
    text = re.sub(pattern, generate_random_string, text)
    return text

def get_mx_server(email):
    domain = email.split('@')[-1]
    try:
        answers = dns.resolver.resolve(domain, 'MX')
        mx = str(sorted(answers, key=lambda r: r.preference)[0].exchange).strip('.')
        return mx
    except:
        return None

def parse_headers(header_content, domain):
    """ تحويل ملف الهيدر إلى ديكشنري ومعالجة التاغات """
    headers = {}
    lines = header_content.splitlines()
    for line in lines:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip()] = process_placeholders(value.strip(), domain)
    return headers

def send_one_email(recipient, domain, html_template, header_template):
    recipient = recipient.strip()
    if not recipient: return
    
    mx_server = get_mx_server(recipient)
    if not mx_server:
        print(f"[-] {recipient} : No MX.")
        return

    # معالجة الهيدرز والمحتوى لكل إيميل بوحدو
    headers = parse_headers(header_template, domain)
    content = process_placeholders(html_template, domain)

    msg = MIMEMultipart()
    
    # إدخال الهيدرز في الرسالة
    for key, value in headers.items():
        if key.lower() == 'subject':
            msg['Subject'] = value
        elif key.lower() == 'from':
            msg['From'] = value
        elif key.lower() == 'to':
            msg['To'] = recipient
        else:
            msg[key] = value

    # إذا لم يوجد To في الهيدر نضعه تلقائياً
    if 'To' not in msg: msg['To'] = recipient

    msg.attach(MIMEText(content, 'html', 'utf-8'))

    try:
        with smtplib.SMTP(mx_server, 25, timeout=10) as server:
            server.ehlo(domain)
            server.sendmail(headers.get('From', f"info@{domain}"), [recipient], msg.as_string())
            print(f"[+] Sent -> {recipient} | Domain: {domain}")
    except Exception as e:
        print(f"[!] Error {recipient}: {str(e)}")

def main():
    # التأكد من وجود الملفات
    files = ['data.txt', 'domain.txt', 'email.html', 'header']
    for f in files:
        if not os.path.exists(f):
            print(f"❌ File missing: {f}")
            return

    with open('data.txt', 'r') as f:
        recipients = [line.strip() for line in f if line.strip()]
    with open('domain.txt', 'r') as f:
        domains = [line.strip() for line in f if line.strip()]
    with open('email.html', 'r', encoding='utf-8') as f:
        html_template = f.read()
    with open('header', 'r', encoding='utf-8') as f:
        header_template = f.read()

    print(f"🚀 Starting Turbo Send with Headers & Randomizer...")

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        for i in range(len(recipients)):
            recipient = recipients[i]
            # اختيار دومين عشوائي من القائمة
            domain = random.choice(domains)
            
            executor.submit(send_one_email, recipient, domain, html_template, header_template)
            time.sleep(DELAY_BETWEEN_EMAILS)

    print("\n✅ Finished.")

if __name__ == "__main__":
    main()