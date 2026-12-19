"""ตั้งค่าเปิด/ปิดตำแหน่งและวันที่ ในช่องเซ็นใบเสนอราคา"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0009_bill_setting_quotation_signatures'),
    ]

    operations = [
        migrations.AddField(
            model_name='bill_setting',
            name='is_show_sig_quoter_title',
            field=models.IntegerField(default=1),
        ),
        migrations.AddField(
            model_name='bill_setting',
            name='is_show_sig_manager_title',
            field=models.IntegerField(default=1),
        ),
        migrations.AddField(
            model_name='bill_setting',
            name='is_show_sig_approver_title',
            field=models.IntegerField(default=1),
        ),
        migrations.AddField(
            model_name='bill_setting',
            name='is_show_sig_quoter_date',
            field=models.IntegerField(default=1),
        ),
        migrations.AddField(
            model_name='bill_setting',
            name='is_show_sig_manager_date',
            field=models.IntegerField(default=1),
        ),
        migrations.AddField(
            model_name='bill_setting',
            name='is_show_sig_approver_date',
            field=models.IntegerField(default=1),
        ),
    ]
