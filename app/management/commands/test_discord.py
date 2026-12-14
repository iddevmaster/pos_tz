from datetime import datetime

from django.core.management.base import BaseCommand

from app.management.commands.auto_withdraw_com import send_discord


class Command(BaseCommand):
    help = 'ทดสอบส่งข้อความเข้า Discord webhook (ไม่ทำอะไรกับข้อมูล)'

    def add_arguments(self, parser):
        parser.add_argument('--text', default='', help='ข้อความที่จะส่ง')

    def handle(self, *args, **options):
        now = datetime.now()
        text = options['text'] or f'🔔 **ทดสอบ cron job** ส่งเมื่อ {now:%Y-%m-%d %H:%M:%S}'
        if send_discord(text):
            self.stdout.write(f'{now:%Y-%m-%d %H:%M:%S}: ส่ง Discord สำเร็จ')
        else:
            self.stderr.write(f'{now:%Y-%m-%d %H:%M:%S}: ส่ง Discord ไม่สำเร็จ (ยังไม่ได้ตั้ง DISCORD_WEBHOOK_URL หรือเชื่อมต่อไม่ได้)')
