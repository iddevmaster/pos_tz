import csv
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db.models import Case, Count, F, FloatField, Max, Sum, When
from django.db.models.functions import TruncDate
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .. import ecount
from ..constant import defaultTitle
from ..functions import checkpermi, dateTimeNow
from ..models import (
    category_program_permission,
    ecount_api_setting,
    register_payment_items,
    transfer_data_item_log,
    transfer_data_log,
    user_detail,
    user_group,
)

DAILY_SALES_ROUTE = 'transfer-data/daily-sales'
ECOUNT_SETTING_ROUTE = 'settings/ecount-api'
ECOUNT_LOGIN_FIELDS = ('login_url', 'com_code', 'user_id', 'lan_type', 'zone')
# ลูกค้า พนักงาน คลัง และโปรเจกต์ใน Ecount ที่ใช้กับเอกสารขายเงินสดรายวัน
ECOUNT_SALE_DEFAULTS = {
    'CUST': 'C1826',
    'EMP_CD': '00012',
    'WH_CD': '00018',
    'PJT_CD': 'TZ260001',
}
# รายการขายตัวอย่างสำหรับปุ่มทดสอบส่ง API
ECOUNT_TEST_SALE = {
    'UPLOAD_SER_NO': '1',
    **ECOUNT_SALE_DEFAULTS,
    'PROD_CD': '1100052',
    'QTY': '1',
    'PRICE': '100',
    'USER_PRICE_VAT': '',
    'SUPPLY_AMT': '100',
    'SUPPLY_AMT_F': '',
    'VAT_AMT': '7',
    'REMARKS': 'ทดสอบ',
}
# Item code ในระบบ -> รหัสสินค้า (PROD_CD) ใน Ecount ที่ไม่ตรงกัน (ไม่มีใน map ใช้ Item code เดิม)
ECOUNT_PROD_CD_MAP = {}


def _ecount_sale_list(sale_date, rows):
    """แปลงยอดเงินสดของวันเป็น SaleList ของ Ecount: 1 เอกสารต่อวัน (UPLOAD_SER_NO เดียวกัน) 1 บรรทัดต่อ Item code"""
    # Ecount (บริษัทตั้งค่าภาษาไทย) รับ IO_DATE เป็น DD/MM/YYYY ปี พ.ศ. เท่านั้น
    # YYYYMMDD, YYYY-MM-DD หรือปี ค.ศ. จะตอบ "วันที่-ลำดับ(รูปแบบ)"
    io_date = {'IO_DATE': f'{sale_date:%d/%m}/{sale_date.year + 543}'}
    sale_list = []
    for row in rows:
        supply = round(row['total'] or 0, 2)  # มูลค่าก่อน VAT
        sale_list.append({'BulkDatas': {
            'UPLOAD_SER_NO': '1',
            **io_date,
            **ECOUNT_SALE_DEFAULTS,
            'PROD_CD': ECOUNT_PROD_CD_MAP.get(row['rpi_code'], row['rpi_code']),
            # Ecount บังคับชื่อสินค้าเมื่อ PROD_CD ไม่มีในทะเบียนสินค้า ("ชื่อสินค้า (จำเป็นต้องใช้)")
            'PROD_DES': (row['rpi_name'] or row['rpi_code'] or '').strip()[:100],
            'QTY': '1',
            'PRICE': f'{supply:.2f}',
            'USER_PRICE_VAT': '',
            'SUPPLY_AMT': f'{supply:.2f}',
            'SUPPLY_AMT_F': '',
            'VAT_AMT': f"{round(row['vat'] or 0, 2):.2f}",
            'REMARKS': f"ยอดเงินสด {sale_date:%d/%m/%Y} {row['rpi_code']} {row['total_bill']} ใบเสร็จ",
        }})
    return sale_list


def _ecount_result(payload):
    """คืน (ok, message) จาก response ของ SaveSale"""
    data = payload.get('Data') if isinstance(payload, dict) else None
    data = data if isinstance(data, dict) else {}
    if not data:
        return False, f'Ecount ไม่รับข้อมูล: {payload}'
    ok = bool(data.get('SuccessCnt')) and not data.get('FailCnt')
    message = f"Ecount ตอบกลับ สำเร็จ {data.get('SuccessCnt', 0)} รายการ ล้มเหลว {data.get('FailCnt', 0)} รายการ"
    if data.get('SlipNos'):
        message += f" เลขเอกสาร {', '.join(map(str, data['SlipNos']))}"
    if not ok:
        errors = [
            err.get('Message') or err.get('TotalError') or str(err)
            for detail in data.get('ResultDetails') or [] if isinstance(detail, dict)
            for err in (detail.get('Errors') or [{'TotalError': detail.get('TotalError')}]) if isinstance(err, dict)
        ]
        errors = [e for e in errors if e]
        if errors:
            message += ': ' + ' | '.join(errors)
    return ok, message


def _item_logs(module, sale_date):
    return {
        log.rpi_code: log
        for log in transfer_data_item_log.objects.filter(
            module=module, sale_date=sale_date
        ).select_related('sent_by')
    }


def _item_sent(row, log):
    """รายการนี้ส่งไป Ecount แล้วด้วยยอดเท่าปัจจุบัน"""
    return log is not None and log.amount == round(row['result'] or 0, 2)


def _send_rows(module, sale_date, rows):
    """ส่งรายการไป Ecount เป็นเอกสารเดียว คืน (sent, message)"""
    setting = ecount_api_setting.objects.filter(module=module).first()
    if setting is None:
        return False, 'กรุณาบันทึกการตั้งค่า API Ecount ก่อน'
    try:
        payload, _ = ecount.save_sale(setting, _ecount_sale_list(sale_date, rows))
        return _ecount_result(payload)
    except ecount.EcountError as error:
        return False, f'{error} {error.payload or ""}'.strip()


def _log_items(module, sale_date, rows, user):
    for row in rows:
        transfer_data_item_log.objects.update_or_create(
            module=module,
            sale_date=sale_date,
            rpi_code=row['rpi_code'],
            defaults={
                'amount': round(row['result'] or 0, 2),
                'sent_by': user,
                'sent_at': dateTimeNow(),
            },
        )


def _log_day(module, sale_date, rows, user):
    transfer_data_log.objects.update_or_create(
        module=module,
        sale_date=sale_date,
        defaults={
            'amount': _day_total(rows),
            'sent_by': user,
            'sent_at': dateTimeNow(),
        },
    )


def send_daily_sales(module, sale_date, user=None):
    """ส่งยอดเงินสดของวันไป Ecount เฉพาะรายการที่ยังไม่ได้ส่งทีละรายการ (หรือยอดเปลี่ยนหลังส่ง)
    บันทึกว่าส่งแล้วเฉพาะเมื่อ Ecount ตอบสำเร็จ คืน (sent, message, rows)"""
    rows = _daily_sales(module, sale_date, sale_date)
    if not rows:
        return False, 'ไม่มียอดขายเงินสดของวันนี้', rows
    logs = _item_logs(module, sale_date)
    pending = [row for row in rows if not _item_sent(row, logs.get(row['rpi_code']))]
    skipped = [row['rpi_code'] for row in rows if row not in pending]
    if not pending:
        _log_day(module, sale_date, rows, user)
        return True, 'ทุกรายการส่งไป Ecount ทีละรายการไว้แล้ว บันทึกสถานะทั้งวันเป็นส่งแล้ว', rows
    sent, message = _send_rows(module, sale_date, pending)
    if skipped:
        message += f" (ข้ามรายการที่ส่งไว้แล้ว: {', '.join(skipped)})"
    if sent:
        _log_items(module, sale_date, pending, user)
        _log_day(module, sale_date, rows, user)
    return sent, message, rows


def send_daily_sales_item(module, sale_date, rpi_code, user=None):
    """ส่งเฉพาะรายการ Item code เดียวของวันไป Ecount คืน (sent, message)
    ถ้าส่งครบทุกรายการของวันแล้ว บันทึกสถานะทั้งวันเป็นส่งแล้วด้วย"""
    rows = _daily_sales(module, sale_date, sale_date)
    row = next((r for r in rows if r['rpi_code'] == rpi_code), None)
    if row is None:
        return False, f'ไม่พบยอดขายเงินสดของ {rpi_code} วันที่ {sale_date:%d/%m/%Y}'
    logs = _item_logs(module, sale_date)
    day_log = transfer_data_log.objects.filter(module=module, sale_date=sale_date).first()
    if _item_sent(row, logs.get(rpi_code)) or (day_log is not None and day_log.amount == _day_total(rows)):
        return False, f'{rpi_code} ส่งไป Ecount แล้ว ไม่ส่งซ้ำ'
    sent, message = _send_rows(module, sale_date, [row])
    message = f'{rpi_code}: {message}'
    if sent:
        _log_items(module, sale_date, [row], user)
        logs = _item_logs(module, sale_date)
        if all(_item_sent(r, logs.get(r['rpi_code'])) for r in rows):
            _log_day(module, sale_date, rows, user)
            message += ' (ส่งครบทุกรายการของวันแล้ว)'
    return sent, message


def _get_cm_id(request):
    try:
        return user_detail.objects.get(user_id=request.user.id).cm_id
    except user_detail.DoesNotExist:
        return 0


def _base_context(cm_id):
    groups = category_program_permission.objects.filter(cm_id=cm_id).values(
        'group_value', 'group_label'
    ).annotate(dcount=Count('group_value')).order_by('group_label')
    menu = []
    for group in groups:
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=group['group_value']
        ).order_by('page_label')
        menu.append({**group, 'children': children})
    return {'title': defaultTitle, 'listMenuPermission': menu}


def _parse_date(value):
    try:
        return datetime.strptime(value or '', '%Y-%m-%d').date()
    except ValueError:
        return date.today()


def _selected_date(request):
    """วันที่ที่เลือกดู (filter รายวัน) รองรับลิงก์เก่าที่ส่ง start มา ไม่ส่งมาใช้วันนี้"""
    return _parse_date(request.GET.get('date') or request.GET.get('start'))


def _daily_sales(module, start, end):
    """ยอดเงินสดที่รับจริงต่อวัน แยกตาม Item code ใช้เกณฑ์เดียวกับรายงานใบเสร็จ (เฉพาะบิลเงินสดที่ไม่ถูกยกเลิก นับตามวันที่ออกใบเสร็จ)"""
    # Deposit เก็บราคาเต็มไว้ใน rpi_price_result เงินที่รับจริงอยู่ใน rpi_price_pay ส่วนประเภทอื่นอยู่ใน rpi_pay
    received = Case(
        When(type_payment='Deposit', then=F('rpi_price_pay')),
        default=F('rpi_pay'),
        output_field=FloatField(),
    )
    rows = list(
        register_payment_items.objects.filter(
            rp__active=1,
            rp__status_bill='Y',
            rp__register__pay_type=1,
            rp__register__module=module,
            rp__crt_date__date__gte=start,
            rp__crt_date__date__lte=end,
        )
        .annotate(sale_date=TruncDate('rp__crt_date'))
        .values('sale_date', 'rpi_code')
        .annotate(
            rpi_name=Max('rpi_name'),
            total_bill=Count('rp_id', distinct=True),
            dis=Sum('rpi_price_discount'),
            vat=Sum('rpi_price_vat'),
            result=Sum(received),
        )
        .order_by('sale_date', 'rpi_code')
    )
    for row in rows:
        row['total'] = (row['result'] or 0) - (row['vat'] or 0)
    return rows


def _day_total(rows):
    return round(sum(row['result'] or 0 for row in rows), 2)


def _with_transfer_status(day, log):
    day['log'] = log
    # ยอดเปลี่ยนหลังส่ง เช่น มีใบเสร็จเพิ่มหรือยกเลิกบิล ต้องส่งใหม่
    day['changed'] = log is not None and log.amount != day['subtotal']
    return day


def _group_by_day(module, rows):
    days = []
    for row in rows:
        if not days or days[-1]['sale_date'] != row['sale_date']:
            days.append({'sale_date': row['sale_date'], 'rows': []})
        days[-1]['rows'].append(row)
    logs = {
        log.sale_date: log
        for log in transfer_data_log.objects.filter(
            module=module, sale_date__in=[day['sale_date'] for day in days]
        ).select_related('sent_by')
    }
    for day in days:
        day['subtotal'] = _day_total(day['rows'])
        _with_transfer_status(day, logs.get(day['sale_date']))
        item_logs = _item_logs(module, day['sale_date'])
        for row in day['rows']:
            row['log'] = item_logs.get(row['rpi_code'])
            row['sent'] = _item_sent(row, row['log'])
            row['changed'] = row['log'] is not None and not row['sent']
    return days


def _today_status(module):
    today = date.today()
    rows = _daily_sales(module, today, today)
    log = transfer_data_log.objects.filter(
        module=module, sale_date=today
    ).select_related('sent_by').first()
    return _with_transfer_status(
        {'sale_date': today, 'has_sales': bool(rows), 'subtotal': _day_total(rows)}, log
    )


@login_required(login_url='/login')
def daily_sales(request):
    cm_id = _get_cm_id(request)
    if not checkpermi(DAILY_SALES_ROUTE, cm_id):
        return render(request, '403.html', status=403)
    try:
        module = user_group.objects.get(user=request.user.id).module
    except user_group.DoesNotExist:
        return render(request, '404.html')

    sale_date = _selected_date(request)
    days = _group_by_day(module, _daily_sales(module, sale_date, sale_date))
    context = _base_context(cm_id)
    context.update({
        'days': days,
        'today_status': _today_status(module),
        'total_sum': sum(day['subtotal'] for day in days),
        'date': sale_date.isoformat(),
        'prev_date': (sale_date - timedelta(days=1)).isoformat(),
        'next_date': (sale_date + timedelta(days=1)).isoformat(),
        'is_today': sale_date >= date.today(),
    })
    return render(request, 'transfer_data/daily_sales.html', context)


@login_required(login_url='/login')
def daily_sales_export(request):
    if not checkpermi(DAILY_SALES_ROUTE, _get_cm_id(request)):
        return render(request, '403.html', status=403)
    try:
        module = user_group.objects.get(user=request.user.id).module
    except user_group.DoesNotExist:
        return render(request, '404.html')

    sale_date = _selected_date(request)
    rows = _daily_sales(module, sale_date, sale_date)

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = (
        f'attachment; filename="daily_sales_{sale_date:%Y%m%d}.csv"'
    )
    # BOM ให้ Excel เปิดภาษาไทยได้ถูกต้อง
    response.write('﻿')
    writer = csv.writer(response)
    writer.writerow([
        'วันที่', 'Item code', 'หลักสูตร', 'จำนวนใบเสร็จ',
        'มูลค่าก่อน VAT', 'ส่วนลด', 'ภาษีมูลค่าเพิ่ม', 'ยอดเงินสดรับ',
    ])
    for row in rows:
        writer.writerow([
            row['sale_date'].isoformat(),
            row['rpi_code'],
            row['rpi_name'],
            row['total_bill'],
            f"{row['total'] or 0:.2f}",
            f"{row['dis'] or 0:.2f}",
            f"{row['vat'] or 0:.2f}",
            f"{row['result'] or 0:.2f}",
        ])
    return response


@login_required(login_url='/login')
@require_POST
def daily_sales_mark(request):
    if not checkpermi(DAILY_SALES_ROUTE, _get_cm_id(request)):
        return render(request, '403.html', status=403)
    try:
        module = user_group.objects.get(user=request.user.id).module
    except user_group.DoesNotExist:
        return render(request, '404.html')

    sale_date = _parse_date(request.POST.get('sale_date'))
    if request.POST.get('action') == 'cancel':
        transfer_data_log.objects.filter(module=module, sale_date=sale_date).delete()
        transfer_data_item_log.objects.filter(module=module, sale_date=sale_date).delete()
    else:
        log = transfer_data_log.objects.filter(module=module, sale_date=sale_date).first()
        current_total = _day_total(_daily_sales(module, sale_date, sale_date))
        if log is not None and log.amount == current_total:
            # หน้าที่เปิดค้างไว้ก่อน cronjob ส่ง ปุ่มยังเป็น "ส่ง Ecount" กันส่งซ้ำ (ส่งใหม่ได้เฉพาะเมื่อยอดเปลี่ยน)
            by = log.sent_by.get_full_name() if log.sent_by else 'ระบบอัตโนมัติ'
            messages.info(
                request,
                f'วันที่ {sale_date:%d/%m/%Y} ส่งไป Ecount แล้วโดย {by} เมื่อ {log.sent_at:%d/%m/%Y %H:%M} ไม่ส่งซ้ำ',
            )
        else:
            sent, message, _ = send_daily_sales(module, sale_date, request.user)
            (messages.success if sent else messages.error)(request, message)
    query = urlencode({'date': request.POST.get('date', '')})
    return redirect(f'/transfer-data/daily-sales?{query}')


@login_required(login_url='/login')
@require_POST
def daily_sales_item_send(request):
    """ส่งไป Ecount ทีละรายการ (Item code) หรือยกเลิกสถานะส่งแล้วของรายการนั้น"""
    if not checkpermi(DAILY_SALES_ROUTE, _get_cm_id(request)):
        return render(request, '403.html', status=403)
    try:
        module = user_group.objects.get(user=request.user.id).module
    except user_group.DoesNotExist:
        return render(request, '404.html')

    sale_date = _parse_date(request.POST.get('sale_date'))
    rpi_code = request.POST.get('rpi_code', '')
    if request.POST.get('action') == 'cancel':
        transfer_data_item_log.objects.filter(module=module, sale_date=sale_date, rpi_code=rpi_code).delete()
        # รายการไม่ครบแล้ว สถานะทั้งวันต้องกลับเป็นยังไม่ส่ง
        transfer_data_log.objects.filter(module=module, sale_date=sale_date).delete()
    else:
        sent, message = send_daily_sales_item(module, sale_date, rpi_code, request.user)
        (messages.success if sent else messages.error)(request, message)
    query = urlencode({'date': request.POST.get('date', '')})
    return redirect(f'/transfer-data/daily-sales?{query}')


@login_required(login_url='/login')
@require_POST
def daily_sales_test_send(request):
    """ทดสอบส่งรายการขายตัวอย่าง 1 รายการไป Ecount แสดง request/response ไม่บันทึกสถานะการส่ง"""
    if not checkpermi(DAILY_SALES_ROUTE, _get_cm_id(request)):
        return JsonResponse({'ok': False, 'message': 'ไม่มีสิทธิ์ใช้งาน'}, status=403)
    try:
        module = user_group.objects.get(user=request.user.id).module
    except user_group.DoesNotExist:
        return JsonResponse({'ok': False, 'message': 'ไม่พบ module ของผู้ใช้'}, status=404)

    sale_list = [{'BulkDatas': ECOUNT_TEST_SALE}]
    result = {'ok': False, 'request': {'SaleList': sale_list}, 'response': None}
    setting = ecount_api_setting.objects.filter(module=module).first()
    if setting is None:
        return JsonResponse({**result, 'message': 'กรุณาบันทึกการตั้งค่า API Ecount ก่อน'})
    try:
        payload, relogged = ecount.save_sale(setting, sale_list)
    except ecount.EcountError as error:
        return JsonResponse({**result, 'message': str(error), 'response': error.payload})
    data = payload.get('Data') if isinstance(payload, dict) else None
    data = data if isinstance(data, dict) else {}
    ok = bool(data.get('SuccessCnt')) and not data.get('FailCnt')
    message = (
        f"Ecount ตอบกลับ สำเร็จ {data.get('SuccessCnt', 0)} รายการ ล้มเหลว {data.get('FailCnt', 0)} รายการ"
        if data else 'Ecount ไม่รับข้อมูล ดูรายละเอียดใน response'
    )
    if relogged:
        message = 'ขอ Session ใหม่จาก Ecount แล้วส่งซ้ำ: ' + message
    return JsonResponse({**result, 'ok': ok, 'message': message, 'response': payload})


def _clean_ecount_setting(api_url, tax, login_values):
    errors = {}
    try:
        URLValidator(schemes=['https'])(api_url)
    except ValidationError:
        errors['api_url'] = 'กรุณากรอก URL ที่ขึ้นต้นด้วย https://'
    if len(api_url) > 255:
        errors['api_url'] = 'URL ยาวเกิน 255 ตัวอักษร'
    if login_values['login_url']:
        try:
            URLValidator(schemes=['https'])(login_values['login_url'])
        except ValidationError:
            errors['login_url'] = 'กรุณากรอก URL ที่ขึ้นต้นด้วย https://'
    for field, value in login_values.items():
        if len(value) > ecount_api_setting._meta.get_field(field).max_length:
            errors[field] = 'ข้อมูลยาวเกินกำหนด'
    try:
        tax_value = round(Decimal(tax), 2)
        if not 0 <= tax_value <= 100:
            raise InvalidOperation
    except InvalidOperation:
        tax_value = None
        errors['tax'] = 'กรุณากรอกภาษีเป็นตัวเลข 0 ถึง 100'
    return tax_value, errors


@login_required(login_url='/login')
def ecount_api_setting_form(request):
    cm_id = _get_cm_id(request)
    if not request.user.is_staff or not checkpermi(ECOUNT_SETTING_ROUTE, cm_id):
        return render(request, '403.html', status=403)
    try:
        module = user_group.objects.get(user=request.user.id).module
    except user_group.DoesNotExist:
        return render(request, '404.html')

    setting = ecount_api_setting.objects.filter(module=module).first()
    api_url = setting.api_url if setting else ''
    tax = setting.tax if setting else ecount_api_setting._meta.get_field('tax').default
    cert_key = setting.api_cert_key if setting else ''
    token = setting.token if setting else ''
    login_values = {
        field: getattr(setting, field) if setting else ecount_api_setting._meta.get_field(field).default
        for field in ECOUNT_LOGIN_FIELDS
    }
    errors = {}

    if request.method == 'POST':
        api_url = request.POST.get('api_url', '').strip()
        tax = request.POST.get('tax', '').strip()
        login_values = {field: request.POST.get(field, '').strip() for field in ECOUNT_LOGIN_FIELDS}
        login_values['lan_type'] = login_values['lan_type'] or 'th-TH'
        cert_key = request.POST.get('api_cert_key', '').strip()
        token = request.POST.get('token', '').strip()
        tax_value, errors = _clean_ecount_setting(api_url, tax, login_values)
        if len(cert_key) > ecount_api_setting._meta.get_field('api_cert_key').max_length:
            errors['api_cert_key'] = 'ข้อมูลยาวเกินกำหนด'
        if not errors:
            values = {
                'api_url': api_url,
                'tax': tax_value,
                'updated_by': request.user,
                'upd_date': dateTimeNow(),
                'api_cert_key': cert_key,
                'token': token,
                **login_values,
            }
            ecount_api_setting.objects.update_or_create(module=module, defaults=values)
            messages.success(request, 'บันทึกการตั้งค่า API Ecount เรียบร้อยแล้ว')
            return redirect('ecount_api_setting_form')

    context = _base_context(cm_id)
    context.update({
        'api_url': api_url,
        'tax': tax,
        'token': token,
        'api_cert_key': cert_key,
        'setting': setting,
        'errors': errors,
        **login_values,
    })
    return render(request, 'settingdes/ecount_api_form.html', context)


@login_required(login_url='/login')
@require_POST
def ecount_api_login(request):
    if not request.user.is_staff or not checkpermi(ECOUNT_SETTING_ROUTE, _get_cm_id(request)):
        return render(request, '403.html', status=403)
    try:
        module = user_group.objects.get(user=request.user.id).module
    except user_group.DoesNotExist:
        return render(request, '404.html')

    setting = ecount_api_setting.objects.filter(module=module).first()
    if setting is None:
        return JsonResponse({'ok': False, 'message': 'กรุณาบันทึกการตั้งค่า API Ecount ก่อน', 'response': None})
    try:
        setting.token, payload = ecount.login(setting)
    except ecount.EcountError as error:
        return JsonResponse({'ok': False, 'message': str(error), 'response': error.payload})
    setting.updated_by = request.user
    setting.upd_date = dateTimeNow()
    setting.save(update_fields=['token', 'updated_by', 'upd_date'])
    return JsonResponse({'ok': True, 'message': 'ขอ Session จาก Ecount สำเร็จ', 'response': payload})
