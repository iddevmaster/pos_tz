"""ตั้งค่าเปิด/ปิดช่องเซ็นในใบเสนอราคา (ผู้เสนอราคา / ผู้จัดการ / ผู้อนุมัติสั่งซื้อ)"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0008_internal_memo_all_groups'),
    ]

    operations = [
        migrations.AddField(
            model_name='bill_setting',
            name='is_show_sig_quoter',
            field=models.IntegerField(default=1),
        ),
        migrations.AddField(
            model_name='bill_setting',
            name='is_show_sig_manager',
            field=models.IntegerField(default=1),
        ),
        migrations.AddField(
            model_name='bill_setting',
            name='is_show_sig_approver',
            field=models.IntegerField(default=1),
        ),
    ]
