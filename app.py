
import sqlite3
import pandas as pd
import gradio as gr
from datetime import date, datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from io import BytesIO
import qrcode
import hashlib
import os
from dotenv import load_dotenv

load_dotenv()

# PDF generation (optional)
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

EMAIL_ADDRESS = os.getenv("EMAIL")
EMAIL_PASSWORD = os.getenv("EMAIL_PASS")

def get_location_label(slot_code):
    slot_code = str(slot_code).upper()
    if slot_code.startswith('F-') or slot_code.startswith('F-L'):
        return "MAIN BLOCK "
    if slot_code.startswith('P-') or slot_code.startswith('P-L'):
        return "INFRONT OF CHAVARA HALL"
    if slot_code.startswith('S-') or slot_code.startswith('S-L'):
        return "RSET GROUNDT(STUDENT)"
    if slot_code.startswith('O-') or slot_code.startswith('O-L'):
        return "RSET GROUND(OTHERS)"
    return "-"

def generate_unique_hash(reservation_id, uid):
    data = f"{reservation_id}-{uid}-{datetime.now().timestamp()}"
    return hashlib.sha256(data.encode()).hexdigest()

def generate_pdf_with_qr(reservation_info, qr_img):
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(72, 750, "Parking Slot Reservation")
        c.setFont("Helvetica", 11)
        y = 720
        for key, val in reservation_info.items():
            c.drawString(72, y, f"{key}: {val}")
            y -= 18
            if y < 120:
                c.showPage()
                y = 750
        qr_buffer = BytesIO()
        qr_img.save(qr_buffer, format="PNG")
        qr_buffer.seek(0)
        c.drawImage(qr_buffer, 400, 550, width=150, height=150)
        c.showPage()
        c.save()
        buffer.seek(0)
        return buffer
    except Exception as e:
        print("PDF generation failed:", e)
        return None

def send_cancellation_email(to_email, name):
    """Send simplified cancellation email without QR or reservation table"""
    try:
        msg = MIMEMultipart()
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = to_email
        msg["Subject"] = "❌ Parking Reservation Cancelled - Parking System"

        html_content = f"""
        <html>
            <body style="font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color:#f8f9fa; padding:24px;">
                <div style="max-width:600px; margin:auto; background-color:#fff; padding:30px; border-radius:12px;
                            box-shadow: 0 4px 12px rgba(0,0,0,0.12); color:#212529;">
                    <div style="display:flex; align-items:center; gap:14px; margin-bottom:20px;">
                        <div style="width:56px;height:56px;border-radius:12px;background:#dc3545;color:white;display:flex;
                                    align-items:center;justify-content:center;font-weight:700;font-size:22px; user-select:none;">❌</div>
                        <div>
                            <h2 style="margin:0; font-weight:700; color:#dc3545;">Reservation Cancelled</h2>
                            <p style="margin-top:4px; font-size:14px; color:#6c757d;">Parking Slot Management System</p>
                        </div>
                    </div>
                    <hr style="border:none; border-top:1px solid #dee2e6; margin:24px 0;">
                    <p style="font-size:16px; margin:12px 0 16px;">
                        Hello <strong style="color:#212529;">{name}</strong>,
                    </p>
                    <p style="font-size:15px; color:#495057; margin-bottom:24px;">
                        Your parking slot reservation has been successfully cancelled. The slot is now available for other users.
                    </p>
                    <div style="background-color:#fff3cd; border-left:4px solid #ffc107; padding:16px; border-radius:8px; margin:24px 0;">
                        <p style="margin:0; font-size:14px; color:#856404;">
                            <strong>Note:</strong> If you need to reserve a parking slot again, please make a new reservation through the system.
                        </p>
                    </div>
                    <p style="font-size:13px; color:#adb5bd; margin-top:36px; user-select:none;">
                        This is an automated email — please do not reply.
                    </p>
                </div>
            </body>
        </html>
        """
        msg.attach(MIMEText(html_content, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.send_message(msg)
    except Exception as e:
        print("Cancellation email sending failed:", e)

def send_email_with_qr_pdf(to_email, subject, reservation_info, qr_data, pdf_buffer=None):
    try:
        msg = MIMEMultipart()
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = to_email
        msg["Subject"] = subject
        c.execute("SELECT location FROM ParkingSlots WHERE slot_id=?", (reservation_info.get('SlotID'),))
        slot_location_raw = c.fetchone()
        slot_location = slot_location_raw[0] if slot_location_raw else ''
        loc_label = get_location_label(slot_location)
        google_maps_url = "https://maps.app.goo.gl/xWzD9bx28WQ38fbm8"
        is_other = loc_label == "RSET GROUND(OTHERS)"

        google_map_row = f"""
        <tr>
            <td style="padding:10px; border:1px solid #dee2e6;"><strong>Google Map</strong></td>
            <td style="padding:10px; border:1px solid #dee2e6;">
                <a href="{google_maps_url}" target="_blank" style="color:#0a58ca; text-decoration:none;">📍 View in Google Maps</a>
            </td>
        </tr>
        """ if is_other else ""

        html_content = f"""
        <html>
            <body style="font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color:#f8f9fa; padding:24px;">
                <div style="max-width:700px; margin:auto; background-color:#fff; padding:30px; border-radius:12px;
                            box-shadow: 0 4px 12px rgba(0,0,0,0.12); color:#212529;">
                    <div style="display:flex; align-items:center; gap:14px; margin-bottom:20px;">
                        <div style="width:56px;height:56px;border-radius:12px;background:#0d6efd;color:white;display:flex;
                                    align-items:center;justify-content:center;font-weight:700;font-size:22px; user-select:none;">PS</div>
                        <div>
                            <h2 style="margin:0; font-weight:700; color:#0d6efd;">Parking Slot Management System</h2>
                            <p style="margin-top:4px; font-size:14px; color:#6c757d;">Reservation Confirmation</p>
                        </div>
                    </div>
                    <hr style="border:none; border-top:1px solid #dee2e6; margin:24px 0;">
                    <p style="font-size:16px; margin:12px 0 16px;">
                        Hello <strong style="color:#212529;">{reservation_info.get('Name','Valued User')}</strong>,
                    </p>
                    <p style="font-size:15px; color:#495057; margin-bottom:24px;">
                        Your reservation has been confirmed. Please keep this email for your records.
                    </p>
                    <table style="width:100%; border-collapse:collapse; font-size:15px; color:#212529;">
                        <tr>
                            <td style="padding:12px; border:1px solid #dee2e6; width:38%; font-weight:600;">Reservation ID</td>
                            <td style="padding:12px; border:1px solid #dee2e6;">{reservation_info.get('ReservationID','-')}</td>
                        </tr>
                        <tr style="background-color:#f1f3f5;">
                            <td style="padding:12px; border:1px solid #dee2e6; font-weight:600;">UID</td>
                            <td style="padding:12px; border:1px solid #dee2e6;">{reservation_info.get('UID','-')}</td>
                        </tr>
                        <tr>
                            <td style="padding:12px; border:1px solid #dee2e6; font-weight:600;">Role</td>
                            <td style="padding:12px; border:1px solid #dee2e6;">{reservation_info.get('Role','-')}</td>
                        </tr>
                        <tr style="background-color:#f1f3f5;">
                            <td style="padding:12px; border:1px solid #dee2e6; font-weight:600;">Slot ID</td>
                            <td style="padding:12px; border:1px solid #dee2e6;">{reservation_info.get('SlotID','-')}</td>
                        </tr>
                        <tr>
                            <td style="padding:12px; border:1px solid #dee2e6; font-weight:600;">Location</td>
                            <td style="padding:12px; border:1px solid #dee2e6;">{loc_label}</td>
                        </tr>
                        {google_map_row}
                        <tr style="background-color:#f1f3f5;">
                            <td style="padding:12px; border:1px solid #dee2e6; font-weight:600;">Date</td>
                            <td style="padding:12px; border:1px solid #dee2e6;">{reservation_info.get('Date','-')}</td>
                        </tr>
                        <tr>
                            <td style="padding:12px; border:1px solid #dee2e6; font-weight:600;">Time</td>
                            <td style="padding:12px; border:1px solid #dee2e6;">{reservation_info.get('Time','-')}</td>
                        </tr>
                    </table>
                    <div style="display:flex; gap:20px; align-items:center; margin-top:28px;">
                        <div style="flex:1;">
                            <p style="margin:0; font-size:14px; color:#495057;">
                                Present the QR code attached to this email for entry. You may also print the attached PDF for your convenience.
                            </p>
                        </div>
                        <div style="width:140px; text-align:center; background:#e9ecef; border-radius:12px; padding:12px;">
                            <div style="font-size:13px; color:#6c757d; margin-bottom:6px;">Slot Reference</div>
                            <div style="font-weight:700; font-size:18px; color:#212529;">{reservation_info.get('SlotID','-')}</div>
                        </div>
                    </div>
                    <p style="font-size:13px; color:#adb5bd; margin-top:36px; user-select:none;">This is an automated email — please do not reply.</p>
                </div>
            </body>
        </html>
        """
        msg.attach(MIMEText(html_content, "html"))
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(qr_data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        qr_buffer = BytesIO()
        img.save(qr_buffer, format="PNG")
        qr_buffer.seek(0)
        msg.attach(MIMEImage(qr_buffer.read(), name="ReservationQR.png"))
        if pdf_buffer:
            try:
                from email.mime.application import MIMEApplication
                pdf_attachment = MIMEApplication(pdf_buffer.read(), _subtype="pdf")
                pdf_attachment.add_header('Content-Disposition', 'attachment', filename="Reservation.pdf")
                msg.attach(pdf_attachment)
            except Exception as e:
                print("Attaching PDF failed:", e)
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.send_message(msg)
    except Exception as e:
        print("Email sending failed:", e)

conn = conn = sqlite3.connect("parking.db", check_same_thread=False)
c = conn.cursor()
c.execute("CREATE TABLE UIDVerification(uid TEXT PRIMARY KEY, role TEXT)")
uids = [(f"t{i:03}", "Faculty") for i in range(1, 201)] + \
       [(f"p{i:03}", "Parent") for i in range(1, 301)] + \
       [(f"s{i:03}", "Student") for i in range(1, 501)]
c.executemany("INSERT INTO UIDVerification(uid, role) VALUES (?, ?)", uids)
c.execute("""CREATE TABLE Users(
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT UNIQUE,
    name TEXT,
    role TEXT,
    email TEXT
)""")
c.execute("""CREATE TABLE ParkingSlots(
    slot_id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_type TEXT,
    status TEXT,
    location TEXT
)""")
c.execute("""CREATE TABLE Reservations(
    res_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    slot_id INTEGER,
    date TEXT,
    time TEXT
)""")
c.execute("""CREATE TABLE WaitingList(
    wait_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    role TEXT,
    date TEXT,
    time TEXT
)""")
for i in range(1, 1001):
    if i <= 200:
        c.execute("INSERT INTO ParkingSlots(slot_type, status, location) VALUES('Faculty','Available', ?)", (f"F-L{i}",))
    elif i <= 500:
        c.execute("INSERT INTO ParkingSlots(slot_type, status, location) VALUES('Parent','Available', ?)", (f"P-L{i-200}",))
    else:
        c.execute("INSERT INTO ParkingSlots(slot_type, status, location) VALUES('Student','Available', ?)", (f"S-L{i-500}",))
for i in range(1, 21):
    c.execute("INSERT INTO ParkingSlots(slot_type, status, location) VALUES('Other','Available', ?)", (f"O-L{i}",))
conn.commit()

def display_slots_grid(clickable=True):
    c.execute("SELECT slot_id, status, slot_type, location FROM ParkingSlots ORDER BY slot_id")
    slots = c.fetchall()
    html = """
    <style>
        .section-container {
            margin-bottom: 30px;
        }
        .section-title {
            font-weight: 700;
            color: #0d6efd;
            margin-bottom: 12px;
            font-size: 18px;
            user-select: none;
        }
        .slots-scroll {
            display: grid;
            grid-auto-flow: column;
            grid-template-rows: repeat(3, 66px);
            gap: 10px;
            overflow-x: auto;
            padding: 12px;
            border: 1.5px solid #ced4da;
            border-radius: 12px;
            background-color: #ffffff;
            box-shadow: 0 2px 8px rgb(13 110 253 / 0.1);
            scrollbar-width: thin;
            scrollbar-color: #0d6efd #e9ecef;
        }
        .slots-scroll::-webkit-scrollbar {
            height: 10px;
        }
        .slots-scroll::-webkit-scrollbar-track {
            background: #e9ecef;
            border-radius: 10px;
        }
        .slots-scroll::-webkit-scrollbar-thumb {
            background-color: #0d6efd;
            border-radius: 10px;
            border: 2px solid #e9ecef;
        }
        .slot {
            width: 56px;
            height: 56px;
            text-align: center;
            font-size: 11px;
            color: white;
            border-radius: 12px;
            padding: 8px 6px;
            font-weight: 700;
            cursor: pointer;
            user-select: none;
            box-shadow: 0 4px 14px rgb(13 110 253 / 0.15);
            transition: transform 0.18s ease-in-out, box-shadow 0.18s ease-in-out;
            display: flex;
            flex-direction: column;
            justify-content: center;
            gap: 5px;
            background-color: var(--slot-color, #6c757d);
        }
        .slot:hover {
            transform: scale(1.2);
            box-shadow: 0 8px 22px rgb(13 110 253 / 0.3);
        }
        .slot-status-reserved {
            background-color: #dc3545 !important;
            box-shadow: 0 4px 14px rgb(220 53 69 / 0.3) !important;
        }
        .slot-label {
            font-size: 9px;
            line-height: 1;
            color: rgba(255,255,255,0.9);
            user-select: none;
        }
    </style>
    """
    role_colors = {
        "Faculty": "#0d6efd",
        "Parent": "#fd7e14",
        "Student": "#198754",
        "Other": "#6c757d"
    }
    for role, title in [("Faculty", "Faculty Section"), ("Parent", "Parent Section"),
                        ("Student", "Student Section"), ("Other", "Other Section")]:
        html += f"<div class='section-container'>"
        html += f"<div class='section-title'>{title}</div>"
        html += f"<div class='slots-scroll'>"
        for s in slots:
            if s[2] == role:
                status_class = "slot-status-reserved" if s[1] == "Reserved" else ""
                color = role_colors.get(role, "#6c757d")
                loc_label = get_location_label(s[3])
                slot_info = f"SlotID: {s[0]}\\nType: {s[2]}\\nStatus: {s[1]}\\nLocation: {loc_label}"
                click_attr = f"onclick=\"alert('{slot_info}')\"" if clickable else ""
                html += f"<div class='slot {status_class}' style='--slot-color: {color};' {click_attr}>"
                html += f"<div>{s[0]}</div><div class='slot-label'>{loc_label}</div></div>"
        html += "</div></div>"
    return html

def view_reservations():
    c.execute("""
        SELECT r.res_id, u.uid, u.name, u.role, p.slot_id, p.slot_type, p.location, r.date, r.time
        FROM Reservations r
        JOIN Users u ON r.user_id = u.user_id
        JOIN ParkingSlots p ON r.slot_id = p.slot_id
        ORDER BY r.res_id
    """)
    rows = c.fetchall()
    cols = ["ID", "UID", "Name", "Role", "Slot", "Section", "Location", "Date", "Time"]
    df = pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)
    if not df.empty:
        df["Location"] = df["Location"].map(get_location_label)
    return df

def view_waiting_list():
    c.execute("""
        SELECT w.wait_id, u.uid, u.name, u.role, w.date, w.time
        FROM WaitingList w
        JOIN Users u ON w.user_id = u.user_id
        ORDER BY w.wait_id
    """)
    rows = c.fetchall()
    cols = ["WaitID", "UID", "Name", "Role", "Date", "Time"]
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)

def reserve_slot(uid, name, role, email, d, t):
    uid = (uid or "").strip()
    name = (name or "").strip()
    role = (role or "").strip()
    email = (email or "").strip()
    d = d or str(date.today())
    t = t.strip() if t else datetime.now().strftime("%H:%M:%S")
    if role != "Other":
        if not uid or not name:
            return "⚠️ UID and Name are required"
        c.execute("SELECT role FROM UIDVerification WHERE uid=?", (uid,))
        rv = c.fetchone()
        if not rv:
            return "❌ Invalid UID"
        if rv[0] != role:
            return "❌ UID role mismatch"
    else:
        if not name:
            return "⚠️ Name is required for 'Other' role"
    if email:
        c.execute("""
            SELECT r.res_id FROM Reservations r
            JOIN Users u ON r.user_id = u.user_id
            WHERE u.email = ?
        """, (email,))
        if c.fetchone():
            return "❌ Email already has an active reservation"
    c.execute("SELECT user_id FROM Users WHERE uid=?", (uid,))
    u = c.fetchone()
    if u:
        user_id = u[0]
        c.execute("SELECT res_id FROM Reservations WHERE user_id=?", (user_id,))
        if c.fetchone():
            return "❌ User already has an active reservation"
    else:
        c.execute("INSERT INTO Users(uid, name, role, email) VALUES (?, ?, ?, ?)", (uid if role != "Other" else None, name, role, email))
        user_id = c.lastrowid
        conn.commit()
    if role == "Other":
        c.execute("SELECT slot_id FROM ParkingSlots WHERE status='Available' AND slot_type='Other' ORDER BY slot_id LIMIT 1")
    else:
        c.execute("SELECT slot_id FROM ParkingSlots WHERE status='Available' AND slot_type=? ORDER BY slot_id LIMIT 1", (role,))
    s = c.fetchone()
    if s:
        slot_id = s[0]
        c.execute("INSERT INTO Reservations(user_id, slot_id, date, time) VALUES (?, ?, ?, ?)", (user_id, slot_id, d, t))
        res_id = c.lastrowid
        c.execute("UPDATE ParkingSlots SET status='Reserved' WHERE slot_id=?", (slot_id,))

        # Get slot location for QR code
        c.execute("SELECT location FROM ParkingSlots WHERE slot_id=?", (slot_id,))
        slot_location_raw = c.fetchone()
        slot_location = slot_location_raw[0] if slot_location_raw else ''
        loc_label = get_location_label(slot_location)

        conn.commit()
        qr_hash = generate_unique_hash(res_id, uid if uid else "NoUID")

        # UPDATED: Enhanced QR data with all reservation details for direct viewing
        qr_data = f"""PARKING RESERVATION
━━━━━━━━━━━━━━━━━━━━
Reservation ID: {res_id}
UID: {uid if uid else 'N/A'}
Name: {name}
Role: {role}
Slot ID: {slot_id}
Location: {loc_label}
Date: {d}
Time: {t}
━━━━━━━━━━━━━━━━━━━━
Hash: {qr_hash[:16]}"""

        qr_img = qrcode.make(qr_data)
        reservation_info = {
            "ReservationID": res_id,
            "UID": uid if uid else "N/A",
            "Name": name,
            "Role": role,
            "SlotID": slot_id,
            "Date": d,
            "Time": t
        }
        pdf_buffer = generate_pdf_with_qr(reservation_info, qr_img)
        if email:
            send_email_with_qr_pdf(email, "✅ Parking Slot Reserved - Parking System", reservation_info, qr_data, pdf_buffer)
        return "✅ Reservation successful — Email with QR & PDF sent (if email valid)"
    else:
        c.execute("INSERT INTO WaitingList(user_id, role, date, time) VALUES (?, ?, ?, ?)", (user_id, role, d, t))
        conn.commit()
        if email:
            info = {"Name": name, "Role": role, "Date": d, "Time": t}
            send_email_with_qr_pdf(email, "ℹ️ Added to Waiting List - Parking System", info, f"WaitingListUID:{uid if uid else 'NoUID'}", None)
        return "ℹ️ No slots available — added to waiting list (Email sent if provided)"

def cancel_reservation(res_id):
    try:
        res_id = int(res_id)
    except Exception:
        return "⚠️ Invalid reservation ID", view_reservations(), view_waiting_list()
    c.execute("SELECT slot_id, user_id FROM Reservations WHERE res_id=?", (res_id,))
    r = c.fetchone()
    if not r:
        return "❌ Reservation not found", view_reservations(), view_waiting_list()
    slot_id, user_id = r
    c.execute("SELECT name, email, uid FROM Users WHERE user_id=?", (user_id,))
    uinfo = c.fetchone()
    name, email, uid = uinfo if uinfo else ("User", None, "unknown")
    c.execute("DELETE FROM Reservations WHERE res_id=?", (res_id,))
    c.execute("UPDATE ParkingSlots SET status='Available' WHERE slot_id=?", (slot_id,))
    conn.commit()

    # UPDATED: Send simplified cancellation email
    if email:
        send_cancellation_email(email, name)

    c.execute("SELECT wait_id, user_id, role, date, time FROM WaitingList ORDER BY wait_id LIMIT 1")
    w = c.fetchone()
    if w:
        wait_id, w_user_id, w_role, w_date, w_time = w
        c.execute("INSERT INTO Reservations(user_id, slot_id, date, time) VALUES (?, ?, ?, ?)",
                  (w_user_id, slot_id, w_date, w_time))
        new_res_id = c.lastrowid
        c.execute("UPDATE ParkingSlots SET status='Reserved' WHERE slot_id=?", (slot_id,))
        c.execute("DELETE FROM WaitingList WHERE wait_id=?", (wait_id,))

        # Get slot location for promoted user
        c.execute("SELECT location FROM ParkingSlots WHERE slot_id=?", (slot_id,))
        slot_location_raw = c.fetchone()
        slot_location = slot_location_raw[0] if slot_location_raw else ''
        loc_label = get_location_label(slot_location)

        conn.commit()
        c.execute("SELECT name, email, uid FROM Users WHERE user_id=?", (w_user_id,))
        w_name, w_email, w_uid = c.fetchone()
        qr_hash = generate_unique_hash(new_res_id, w_uid)

        # UPDATED: Enhanced QR data for promoted user
        qr_data = f"""PARKING RESERVATION
━━━━━━━━━━━━━━━━━━━━
Reservation ID: {new_res_id}
UID: {w_uid}
Name: {w_name}
Role: {w_role}
Slot ID: {slot_id}
Location: {loc_label}
Date: {w_date}
Time: {w_time}
━━━━━━━━━━━━━━━━━━━━
Hash: {qr_hash[:16]}"""

        qr_img = qrcode.make(qr_data)
        reservation_info = {
            "ReservationID": new_res_id,
            "UID": w_uid,
            "Name": w_name,
            "Role": w_role,
            "SlotID": slot_id,
            "Date": w_date,
            "Time": w_time
        }
        pdf_buffer = generate_pdf_with_qr(reservation_info, qr_img)
        if w_email:
            send_email_with_qr_pdf(w_email, "✅ Waiting List Promotion - Reservation Confirmed", reservation_info, qr_data, pdf_buffer)
    return "✅ Reservation cancelled. Waiting list promoted if applicable.", view_reservations(), view_waiting_list()

css_styles = """
<style>
    body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8f9fa; }
    .gradio-container { max-width: 960px; margin: auto; padding: 24px; }
    h2, h4 { color: #0d6efd; font-weight: 700; }
    .gr-button {
        background: #0d6efd;
        color: white;
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: 700;
        font-size: 16px;
        box-shadow: 0 4px 12px rgba(13, 110, 253, 0.3);
        transition: background-color 0.3s ease;
    }
    .gr-button:hover {
        background-color: #084dca;
        box-shadow: 0 6px 18px rgba(8, 77, 202, 0.45);
    }
    .gr-textbox, .gr-dropdown, .gr-datatable {
        border-radius: 10px;
        border: 1.8px solid #ced4da;
        padding: 10px 14px;
        font-size: 15px;
        transition: border-color 0.3s ease, box-shadow 0.3s ease;
        color: #495057;
    }
    .gr-textbox:focus, .gr-dropdown:focus {
        border-color: #0d6efd !important;
        box-shadow: 0 0 10px rgba(13, 110, 253, 0.3);
        outline: none;
        color: #212529;
    }
    .gr-datatable th {
        background-color: #0d6efd;
        color: white;
        font-weight: 700;
        font-size: 15px;
    }
    /* Enlarge system message textbox in Reserve Slot tab */
    #system-message-reserve textarea {
        min-height: 110px;
        font-size: 16px;
        font-weight: 600;
        color: #212529;
        background-color: #e9f1ff;
    }
</style>
"""

with gr.Blocks(css=css_styles) as demo:
    gr.Markdown("<h2>🚗 Parking Slot Manager</h2>")
    with gr.Tab("Reserve Slot"):
        with gr.Row():
            with gr.Column(scale=1):
                uid_in = gr.Textbox(label="UID", placeholder="e.g., t001 / p001 / s001")
                name_in = gr.Textbox(label="Name")
                role_in = gr.Dropdown(["Faculty", "Parent", "Student", "Other"], label="Role", value="Student")
                email_in = gr.Textbox(label="Email", placeholder="Enter a valid email")
                date_in = gr.Textbox(label="Date", value=str(date.today()))
                time_in = gr.Textbox(label="Time (leave blank for current time)", placeholder="HH:MM:SS")
                reserve_btn = gr.Button("Reserve Slot")
                msg = gr.Textbox(label="System Message", interactive=False, elem_id="system-message-reserve")
        reserve_btn.click(reserve_slot, inputs=[uid_in, name_in, role_in, email_in, date_in, time_in],
                          outputs=[msg])
    with gr.Tab("Cancel Reservation"):
        with gr.Row():
            with gr.Column(scale=2):
                cancel_id = gr.Textbox(label="Reservation ID", placeholder="Enter reservation id to cancel")
                cancel_btn = gr.Button("Cancel Reservation")
                cancel_msg = gr.Textbox(label="System Message", interactive=False)
            with gr.Column(scale=3):
                res_df_c = gr.Dataframe(headers=["ID", "UID", "Name", "Role", "Slot", "Section", "Location", "Date", "Time"], interactive=False)
                wait_df_c = gr.Dataframe(headers=["WaitID", "UID", "Name", "Role", "Date", "Time"], interactive=False)
        cancel_btn.click(cancel_reservation, inputs=[cancel_id],
                         outputs=[cancel_msg, res_df_c, wait_df_c])
    with gr.Tab("View Slot Map"):
        with gr.Row():
            refresh_slot_btn = gr.Button("Refresh Slot Map")
        slot_html_v = gr.HTML(value=display_slots_grid())
        refresh_slot_btn.click(lambda: display_slots_grid(), inputs=[], outputs=[slot_html_v])
    with gr.Tab("View Reservations"):
        with gr.Row():
            refresh_res_btn = gr.Button("Refresh Reservations")
        res_df_v = gr.Dataframe(headers=["ID", "UID", "Name", "Role", "Slot", "Section", "Location", "Date", "Time"], interactive=False)
        refresh_res_btn.click(lambda: view_reservations(), [], [res_df_v])
    with gr.Tab("Waiting List"):
        with gr.Row():
            refresh_wait_btn = gr.Button("Refresh Waiting List")
        wait_df_v = gr.Dataframe(headers=["WaitID", "UID", "Name", "Role", "Date", "Time"], interactive=False)
        refresh_wait_btn.click(lambda: view_waiting_list(), [], [wait_df_v])

demo.launch()