from email.message import EmailMessage
import logging
import os
import smtplib
import ssl

from utils.clock import utc_now


class NotificationService:
    def __init__(self, *, smtp_factory=smtplib.SMTP):
        self.notifications = []
        self.smtp_factory = smtp_factory

    def send_email(self, to, subject, body):
        host = os.environ.get("TASK_MANAGER_SMTP_HOST")
        user = os.environ.get("TASK_MANAGER_SMTP_USER")
        password = os.environ.get("TASK_MANAGER_SMTP_PASSWORD")
        if not all((host, user, password)):
            return False
        try:
            port = int(os.environ.get("TASK_MANAGER_SMTP_PORT", "587"))
            message = EmailMessage()
            message["From"] = user
            message["To"] = to
            message["Subject"] = subject
            message.set_content(body)
            with self.smtp_factory(host, port, timeout=5) as server:
                server.starttls(context=ssl.create_default_context())
                server.login(user, password)
                server.send_message(message)
        except (OSError, ValueError, smtplib.SMTPException):
            logging.getLogger(__name__).warning("Falha no envio de notificação")
            return False
        return True

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
                f"Prioridade: {task.priority}\nStatus: {task.status}")
        self.send_email(user.email, subject, body)
        self.notifications.append({"type": "task_assigned", "user_id": user.id,
                                   "task_id": task.id, "timestamp": utc_now()})

    def notify_task_overdue(self, user, task):
        subject = f"Task atrasada: {task.title}"
        body = f"Olá {user.name},\n\nA task '{task.title}' está atrasada!\n\nData limite: {task.due_date}"
        self.send_email(user.email, subject, body)

    def get_notifications(self, user_id):
        return [notification for notification in self.notifications if notification["user_id"] == user_id]
